"""The retrieval routes (Build specs: Route mechanics; Design: Retrieval routes; P3.2-P3.4).

Shared by every route:

* `Searcher`: BM25 and dense search over one corpus, with the config's `retrieval` settings.
  It refuses a setup that can't run as configured (no index for the mode, a reranker before
  P4.2, a dense index built by another embedder) before any search is made.
* `RankedList` and `RouteResult`: every ranked list before fusion (the run log's
  `retrieved`), the fused ranking, the number of retrieval operations, and any LLM calls the
  route made (R2, R3).

A route returns units to rank; it never writes the generator's context. `assemble.py` builds
the context from corpus units only (Design: generated text is a search aid only).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from lexroute.assemble import Fused, rrf
from lexroute.config import RetrievalCfg, check_reranker
from lexroute.index.bm25 import Bm25Index
from lexroute.index.dense import DenseIndex, Encoder, check_embeddings
from lexroute.llm import LLMBackend, call_json
from lexroute.questions import fill, load_prompt
from lexroute.schemas import LlmCall, RetrievedItem


class RouteError(ValueError):
    """A route can't run as configured, or was given inconsistent inputs."""


@dataclass(frozen=True)
class RankedList:
    """One ranked list before fusion: unit IDs best first, with the score that ranked them."""

    name: str  # bm25, dense, rewrite, hyde, sub1, links, ... (Build specs: Run log line)
    unit_ids: tuple[str, ...]
    scores: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.unit_ids) != len(self.scores):
            raise RouteError(
                f"list {self.name}: {len(self.unit_ids)} IDs, {len(self.scores)} scores"
            )
        if len(set(self.unit_ids)) != len(self.unit_ids):
            raise RouteError(f"list {self.name}: a unit appears twice")

    def items(self) -> list[RetrievedItem]:
        """The run log's `retrieved` items for this list, ranked from 1."""
        return [
            RetrievedItem(unit_id=u, score=s, rank=r, list=self.name)
            for r, (u, s) in enumerate(zip(self.unit_ids, self.scores, strict=True), start=1)
        ]


@dataclass
class RouteResult:
    route: str  # R1, R2 or R3: the code that ran (C1 logs `none`; the run decides that)
    lists: tuple[RankedList, ...]
    fused: list[Fused]
    retrieval_ops: int
    llm_calls: list[LlmCall] = field(default_factory=list)
    # The generated search text, by name (`rewrite`, `hyde`, `sub1`, ...): a search aid only,
    # kept for the log and the demo. It never reaches the generator's context.
    queries: dict[str, str] = field(default_factory=dict)

    @property
    def n_lists(self) -> int:
        """The number of lists fused: the evidence score's denominator (`assemble`)."""
        return len(self.lists)

    def list_ids(self, name: str) -> list[str]:
        for lst in self.lists:
            if lst.name == name:
                return list(lst.unit_ids)
        raise KeyError(f"no list named {name} (lists: {', '.join(x.name for x in self.lists)})")

    def retrieved(self) -> list[RetrievedItem]:
        return [item for lst in self.lists for item in lst.items()]


class Searcher:
    """BM25 and dense search with the config's `retrieval` settings (Build specs: Route
    mechanics). Each list keeps the top `per_list_k` units; fusion is RRF with `rrf_k`."""

    def __init__(
        self,
        retrieval: RetrievalCfg,
        *,
        bm25: Bm25Index | None = None,
        dense: DenseIndex | None = None,
        encoder: Encoder | None = None,
    ):
        check_reranker(retrieval)
        if retrieval.mode == "off":
            raise RouteError("retrieval.mode is 'off' (C0): there is nothing to search")
        if retrieval.mode == "hybrid" and bm25 is None:
            raise RouteError("retrieval.mode 'hybrid' needs the BM25 index")
        if dense is None or encoder is None:
            raise RouteError(
                f"retrieval.mode '{retrieval.mode}' needs the dense index and an encoder"
            )
        built_by = dense.meta.get("embedder")
        encodes_with = encoder.info().get("embedder")
        if built_by and encodes_with and built_by != encodes_with:
            raise RouteError(
                f"the dense index was built by {built_by}, but queries would be encoded by "
                f"{encodes_with}; use the same embedder"
            )
        self.cfg = retrieval
        self.mode = retrieval.mode
        self._bm25 = bm25 if retrieval.mode == "hybrid" else None
        self._dense = dense
        self._encoder = encoder

    @property
    def k(self) -> int:
        return self.cfg.per_list_k

    def bm25_list(self, query: str, name: str = "bm25") -> RankedList:
        if self._bm25 is None:
            raise RouteError(f"no BM25 search in retrieval.mode '{self.mode}'")
        hits = self._bm25.search(query, self.cfg.bm25_k1, self.cfg.bm25_b, k=self.k)
        return RankedList(name, tuple(h.unit_id for h in hits), tuple(h.score for h in hits))

    def encode(self, text: str) -> np.ndarray:
        """The query vector. The last text's vector is kept, so R3 (which searches with a
        sub-query, then ranks linked passages by the same vector) encodes it once."""
        last = getattr(self, "_last", None)
        if last is not None and last[0] == text:
            return last[1]
        vec = check_embeddings(self._encoder.encode([text]), 1)[0]  # type: ignore[union-attr]
        dim = self._dense.emb.shape[1]  # type: ignore[union-attr]
        if vec.shape[0] != dim:
            raise RouteError(f"the encoder gives {vec.shape[0]} numbers, the index has {dim}")
        self._last = (text, vec)
        return vec

    def dense_list(self, query: str, name: str = "dense") -> RankedList:
        hits = self._dense.search(self.encode(query), k=self.k)  # type: ignore[union-attr]
        return RankedList(name, tuple(h.unit_id for h in hits), tuple(h.score for h in hits))

    def similarity(self, vec: np.ndarray, unit_ids: Sequence[str]) -> dict[str, float]:
        """Dense similarity of a query vector to given units (those in the dense index)."""
        if not hasattr(self, "_rows"):
            self._rows = {u: i for i, u in enumerate(self._dense.unit_ids)}  # type: ignore[union-attr]
        emb = self._dense.emb  # type: ignore[union-attr]
        return {u: float(emb[self._rows[u]] @ vec) for u in unit_ids if u in self._rows}

    def fuse(self, lists: Sequence[RankedList]) -> list[Fused]:
        names = [x.name for x in lists]
        if len(set(names)) != len(names):
            raise RouteError(f"two lists share a name: {', '.join(names)}")
        return rrf({x.name: x.unit_ids for x in lists}, per_list_k=self.k, k=self.cfg.rrf_k)


# The routes' own LLM calls ------------------------------------------------------------


def prompt_name(path: str) -> str:
    """`prompts/rewrite_v1.txt` -> `rewrite_v1` (the config names prompt files by path)."""
    return Path(path).stem


def json_call(
    llm: LLMBackend,
    purpose: str,
    prompt_path: str,
    calls: list[LlmCall],
    check: Callable[[Any], bool],
    *,
    thinking: bool = False,
    **values: str,
) -> Any:
    """Fill a JSON prompt, call it through `llm/` (retried at most twice on a bad reply), and
    log every call as an `llm_calls` entry. A reply still bad after the retries raises
    `LLMError`: the question fails and is retried on resume; no route falls back to another."""
    name = prompt_name(prompt_path)
    llm.thinking = thinking
    data, responses = call_json(llm, name, fill(load_prompt(name), **values), check)
    calls.extend(
        LlmCall(
            purpose=purpose,
            model=r.model,
            provider=r.provider,
            prompt_version=name,
            tokens_in=r.tokens_in,
            tokens_out=r.tokens_out,
            tokens_thinking=r.tokens_thinking,
            latency_ms=r.latency_ms,
            finish_reason=r.finish_reason,
        )
        for r in responses
    )
    return data


def nonempty_text(key: str) -> Callable[[Any], bool]:
    """A reply check: a JSON object whose `key` is a non-empty string."""
    return lambda d: isinstance(d, dict) and isinstance(d.get(key), str) and bool(d[key].strip())
