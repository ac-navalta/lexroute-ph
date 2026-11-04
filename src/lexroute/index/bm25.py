"""BM25 over every unit of a corpus version (Build specs: BM25 index; P1.6).

Okapi BM25 with Lucene's IDF, which is never negative:

    idf(t)        = ln(1 + (N - df + 0.5) / (df + 0.5))
    score(t, u)   = idf(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
    score(q, u)   = the sum over the distinct query terms found in u

The index stores only counts (term frequencies, unit lengths), so k1 and b are
applied when a query is scored (`retrieval.bm25_k1`, `retrieval.bm25_b`) and
tuning them never needs a rebuild. Files hold integers only, sorted, with no
timestamps, so the same corpus gives byte-identical files on any OS.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from lexroute.index import Unit, dump_json, jsonl_line, units_lines, write_lines, write_text

FORMAT = "lexroute-bm25-v1"
TOKENIZER = "casefold, runs of letters and digits ([^\\W_]+)"
STOPWORD_LIST = "lucene-english-33"
# Lucene's EnglishAnalyzer stopwords (Elasticsearch's `_english_` list), 33 words.
STOPWORDS = frozenset(
    "a an and are as at be but by for if in into is it no not of on or such "
    "that the their then there these they this to was will with".split()
)
META, UNITS, POSTINGS = "meta.json", "units.jsonl", "postings.jsonl"

_TOKEN = re.compile(r"[^\W_]+")


def tokenize(text: str) -> list[str]:
    """Casefold, split into runs of letters and digits, drop the stopwords."""
    return [t for t in _TOKEN.findall(text.casefold()) if t not in STOPWORDS]


def idf(n_docs: int, df: int) -> float:
    return math.log(1 + (n_docs - df + 0.5) / (df + 0.5))


# Build ------------------------------------------------------------------------


@dataclass
class Bm25Build:
    units: list[Unit]
    lengths: list[int]
    postings: dict[str, list[list[int]]]  # term -> [[unit position, tf], ...] by position

    @property
    def total_length(self) -> int:
        return sum(self.lengths)


def build(units: Sequence[Unit]) -> Bm25Build:
    postings: dict[str, list[list[int]]] = {}
    lengths: list[int] = []
    for pos, u in enumerate(units):
        tokens = tokenize(u.text)
        lengths.append(len(tokens))
        for term, tf in Counter(tokens).items():
            postings.setdefault(term, []).append([pos, tf])
    return Bm25Build(list(units), lengths, postings)


def write(b: Bm25Build, out_dir: Path, version: str, sources: list[dict[str, Any]]) -> None:
    """Write the three index files into an existing, empty directory."""
    meta = {
        "format": FORMAT,
        "version": version,
        "tokenizer": TOKENIZER,
        "stopwords": STOPWORD_LIST,
        "n_units": len(b.units),
        "n_terms": len(b.postings),
        "total_length": b.total_length,
        "sources": sources,
    }
    write_text(out_dir / META, dump_json(meta))
    write_lines(out_dir / UNITS, units_lines(b.units, b.lengths))
    write_lines(
        out_dir / POSTINGS,
        (
            jsonl_line({"term": t, "df": len(b.postings[t]), "postings": b.postings[t]})
            for t in sorted(b.postings)
        ),
    )


# Search -----------------------------------------------------------------------


@dataclass(frozen=True)
class Hit:
    unit_id: str
    cite_id: str
    score: float


class Bm25Index:
    """A loaded BM25 index. `search` scores with the k1 and b it is given."""

    def __init__(
        self,
        unit_ids: list[str],
        cite_ids: list[str],
        lengths: list[int],
        postings: dict[str, tuple[np.ndarray, np.ndarray]],
        meta: dict[str, Any] | None = None,
    ):
        self.unit_ids = unit_ids
        self.cite_ids = cite_ids
        self.meta = meta or {}
        self.n = len(unit_ids)
        self.lengths = np.asarray(lengths, dtype=np.float64)
        self.avgdl = float(self.lengths.sum()) / self.n if self.n else 0.0
        self.postings = postings
        order = sorted(range(self.n), key=lambda i: unit_ids[i])
        self._uid_rank = np.empty(self.n, dtype=np.int64)
        self._uid_rank[order] = np.arange(self.n)

    def __len__(self) -> int:
        return self.n

    @classmethod
    def from_build(cls, b: Bm25Build) -> Bm25Index:
        post = {
            t: (
                np.array([p for p, _ in ps], dtype=np.int64),
                np.array([tf for _, tf in ps], dtype=np.float64),
            )
            for t, ps in b.postings.items()
        }
        return cls([u.unit_id for u in b.units], [u.cite_id for u in b.units], b.lengths, post)

    @classmethod
    def load(cls, directory: Path) -> Bm25Index:
        meta = json.loads((directory / META).read_text(encoding="utf-8"))
        if meta.get("format") != FORMAT:
            raise ValueError(f"{directory}: not a {FORMAT} index (format {meta.get('format')!r})")
        unit_ids, cite_ids, lengths = [], [], []
        with open(directory / UNITS, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                unit_ids.append(rec["unit_id"])
                cite_ids.append(rec["cite_id"])
                lengths.append(rec["length"])
        post: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        with open(directory / POSTINGS, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                arr = np.asarray(rec["postings"], dtype=np.int64).reshape(-1, 2)
                post[rec["term"]] = (arr[:, 0], arr[:, 1].astype(np.float64))
        if len(unit_ids) != meta["n_units"] or len(post) != meta["n_terms"]:
            raise ValueError(f"{directory}: file counts do not match meta.json")
        return cls(unit_ids, cite_ids, lengths, post, meta)

    def scores(self, query: str, k1: float, b: float) -> tuple[np.ndarray, np.ndarray]:
        """(score per unit, mask of units containing at least one query term)."""
        if k1 < 0 or not 0 <= b <= 1:
            raise ValueError(f"need k1 >= 0 and 0 <= b <= 1 (got k1={k1}, b={b})")
        scores = np.zeros(self.n, dtype=np.float64)
        found = np.zeros(self.n, dtype=bool)
        for term in dict.fromkeys(tokenize(query)):  # distinct terms, in query order
            if term not in self.postings:
                continue
            docs, tf = self.postings[term]
            norm = k1 * (1 - b + b * self.lengths[docs] / self.avgdl)
            scores[docs] += idf(self.n, len(docs)) * (tf * (k1 + 1) / (tf + norm))
            found[docs] = True
        return scores, found

    def search(self, query: str, k1: float, b: float, k: int = 100) -> list[Hit]:
        """The top k units: highest score first, ties by unit_id."""
        scores, found = self.scores(query, k1, b)
        idx = np.flatnonzero(found)
        order = idx[np.lexsort((self._uid_rank[idx], -scores[idx]))][:k]
        return [Hit(self.unit_ids[i], self.cite_ids[i], float(scores[i])) for i in order]
