"""Router features (Build specs: Router features; CONVENTIONS: Router features; P3.1).

A question becomes a small set of numbers, with no LLM call; the same text always gives the
same numbers. Two groups:

* **Query features** from the text alone: language, code-switch ratio, length and
  structure, legal vocabulary, an explicit article or G.R. reference, and the question type.
* **Probe features** from one cheap search: R1's BM25 and dense lists on the question as
  written, fused with RRF (`assemble.rrf`). This module takes the two ranked lists; the
  search itself is R1's (`routes/r1.py`, P3.2).

The code-switch ratio is the P2.4 counter (`questions/codeswitch.py`), unchanged.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from lexroute.assemble import RRF_K, rrf
from lexroute.questions.codeswitch import count, language_of, words_of
from lexroute.questions.stage_a import ROLE_WORDS, TERMS_OF_ART

Lang = Literal["en", "fil"]
QType = Literal["definition", "permission", "procedure", "consequence", "other"]
QTYPES: tuple[QType, ...] = ("definition", "permission", "procedure", "consequence", "other")
PROBE_TOP = 10  # the probe's "top 10" (Build specs: Router features)

# CONVENTIONS, Router features: the connective lists.
CONNECTIVES_EN = frozenset(
    "and or but if unless because when while although after before then".split()
)
CONNECTIVES_FIL = frozenset(
    "at o pero ngunit subalit kung kapag pag kasi dahil kahit habang bago pagkatapos saka".split()
)

# CONVENTIONS, Router features: the glossary. The 36 fixed words of Banned terms, plus the
# everyday Civil Code words (English, then Filipino). Persona words are left out on purpose.
GLOSSARY_EN = frozenset(
    """annul breach co-ownership contract damages debt deposit donate donation eject ejectment
    estate evict eviction guarantor guaranty inherit inheritance interest lease liability liable
    loan mortgage nuisance obligation ownership partition payment pledge possession prescription
    property rent rescind sale testament title void voidable warranty""".split()
)
GLOSSARY_FIL = frozenset(
    """ari-arian bayad benta bilihan danyos deposito donasyon garantiya hatian interes isangla
    isinangla kasunduan kontrata magmamana mamana mana minana paalisin pag-aari palayasin pautang
    paupahan pinaalis pinalayas renta sangla sinangla tagapagmana testamento titulo upa
    utang""".split()
)
ENGLISH_TERMS = ROLE_WORDS | TERMS_OF_ART | GLOSSARY_EN  # these also hit with -s / -es
GLOSSARY = ENGLISH_TERMS | GLOSSARY_FIL

# CONVENTIONS, Router features: question-type cues, tried in this order (first match wins).
QTYPE_CUES: tuple[tuple[QType, tuple[str, ...]], ...] = (
    (
        "consequence",
        (
            "what happens", "what will happen", "what would happen", "what if", "consequence",
            "consequences", "mangyayari", "paano kung",
        ),
    ),
    (
        "procedure",
        (
            "how do", "how can", "how should", "how to", "how does", "what should i do",
            "what do i do", "what steps", "steps", "process", "paano", "proseso",
            "dapat kong gawin", "dapat gawin",
        ),
    ),
    (
        "permission",
        (
            "can i", "can we", "can my", "can the", "can a", "can he", "can she", "can they",
            "could i", "may i", "allowed", "is it legal", "entitled", "have the right",
            "right to", "pwede", "puwede", "pwedeng", "puwedeng", "maaari", "karapatan", "bawal",
        ),
    ),
    (
        "definition",
        (
            "what is", "what are", "what does", "what's", "mean", "meaning", "ano ang",
            "ano ba ang", "anong", "ibig sabihin", "kahulugan",
        ),
    ),
)  # fmt: skip

_ARTICLE_REF = (
    re.compile(r"\b(?:arts?\.?|articles?|artikulo)\s*(?:no\.?\s*)?\d+", re.IGNORECASE),
    re.compile(r"\bg\.?\s?r\.?\s*(?:nos?\.?\s*)?[a-z]?-?\d{3,}", re.IGNORECASE),
    re.compile(r"\[[A-Z][A-Z0-9]*-[0-9A-Za-z-]+\]"),
)
# The period of an abbreviation never ends a clause (CONVENTIONS: n_clauses).
_ABBREV = re.compile(
    r"\b(G\.\s?R|Arts?|Nos?|Secs?|Mrs?|Ms|Dr|Atty|Jr|Sr|vs|e\.g|i\.e|etc)\.", re.IGNORECASE
)
# Clause punctuation, except between two digits (1,500 and 1.5 don't split).
_CLAUSE_SPLIT = re.compile(r"(?<!\d)[.?!;,]|[.?!;,](?!\d)")
_HAS_WORD = re.compile(r"[^\W_]")
_CUE_WORD = re.compile(r"[^\W_]+(?:['-][^\W_]+)*")


class _Unit(Protocol):
    """What the probe reads from a unit: `index.Unit`, `StatuteUnit` or `DecisionPassage`."""

    @property
    def cite_id(self) -> str: ...
    @property
    def type(self) -> str: ...


# Query features -------------------------------------------------------------


@dataclass(frozen=True)
class QueryFeatures:
    lang: Lang
    cs_ratio: float
    n_tokens: int
    n_clauses: int
    n_connectives: int
    n_legal_terms: int
    has_article_ref: bool
    qtype: QType
    # What was matched, for a person checking the numbers (and the demo); not features.
    connectives: tuple[str, ...] = ()
    legal_terms: tuple[str, ...] = ()
    qtype_cue: str | None = None


def detect_lang(text: str) -> Lang:
    """lingua on the whole question, English vs Tagalog only (as the `language_ok` check)."""
    tag, _ = language_of(text)
    return "en" if tag == "EN" else "fil"


def cs_ratio(text: str, lang: Lang) -> float:
    """English / (English + Tagalog) for every question; no counted words: 1 (en) or 0 (fil)."""
    ratio = count(text).ratio
    if ratio is None:
        return 1.0 if lang == "en" else 0.0
    return ratio


def n_clauses(text: str) -> int:
    """Pieces with at least one word after splitting at . ? ! ; , (CONVENTIONS)."""
    plain = _ABBREV.sub(lambda m: m.group(1).replace(".", ""), text)
    return sum(bool(_HAS_WORD.search(piece)) for piece in _CLAUSE_SPLIT.split(plain))


def connectives_of(words: Sequence[str], lang: Lang) -> list[str]:
    """Connectives in order; an English question uses only the English list."""
    allowed = CONNECTIVES_EN if lang == "en" else CONNECTIVES_EN | CONNECTIVES_FIL
    return [w for w in words if w in allowed]


def _term(word: str) -> str | None:
    if word in GLOSSARY:
        return word
    for suffix in ("s", "es"):
        stem = word.removesuffix(suffix)
        if stem != word and stem in ENGLISH_TERMS:
            return stem
    return None


def legal_term(word: str) -> str | None:
    """The glossary entry a lower-cased word hits, or None (CONVENTIONS: n_legal_terms).

    A word hits as itself, as an English entry plus -s or -es, or (if hyphenated) by its last
    part: `i-evict` hits `evict`.
    """
    if hit := _term(word):
        return hit
    if "-" in word:
        return _term(word.rsplit("-", 1)[1])
    return None


def has_article_ref(text: str) -> bool:
    return any(p.search(text) for p in _ARTICLE_REF)


def question_type(text: str) -> tuple[QType, str | None]:
    """The first type whose cue appears (whole words, lower-cased), and the cue; else other."""
    plain = " " + " ".join(_CUE_WORD.findall(text.casefold().replace("’", "'"))) + " "
    for qtype, cues in QTYPE_CUES:
        for cue in cues:
            if f" {cue} " in plain:
                return qtype, cue
    return "other", None


def query_features(text: str) -> QueryFeatures:
    if not _HAS_WORD.search(text):
        raise ValueError("a question needs at least one word")
    lang = detect_lang(text)
    words = [w.casefold() for w, _ in words_of(text)]
    conn = connectives_of(words, lang)
    terms = [t for w in words if (t := legal_term(w))]
    qtype, cue = question_type(text)
    return QueryFeatures(
        lang=lang,
        cs_ratio=cs_ratio(text, lang),
        n_tokens=len(words),
        n_clauses=n_clauses(text),
        n_connectives=len(conn),
        n_legal_terms=len(terms),
        has_article_ref=has_article_ref(text),
        qtype=qtype,
        connectives=tuple(conn),
        legal_terms=tuple(terms),
        qtype_cue=cue,
    )


# Probe features -------------------------------------------------------------


@dataclass(frozen=True)
class ProbeFeatures:
    probe_top1: float
    probe_gap12: float
    probe_agree: float
    probe_decision_share: float
    probe_n_laws: int


def _top_unique(ranked: Sequence[str], k: int) -> list[str]:
    return list(dict.fromkeys(ranked))[:k]


def law_code(cite_id: str) -> str:
    """`CC-1673` -> `CC`; `RA9653-9` -> `RA9653`; `ROC70-2` -> `ROC70` (CONVENTIONS)."""
    return cite_id.split("-", 1)[0]


def probe_features(
    bm25: Sequence[str],
    dense: Sequence[str],
    units: Mapping[str, _Unit],
    *,
    per_list_k: int = 20,
    k: int = RRF_K,
) -> ProbeFeatures:
    """Probe features from R1's two ranked lists of unit IDs (CONVENTIONS: Probe features)."""
    fused = rrf({"bm25": bm25, "dense": dense}, per_list_k=per_list_k, k=k)
    top1 = fused[0].score if fused else 0
    top2 = fused[1].score if len(fused) > 1 else 0
    a = set(_top_unique(bm25, PROBE_TOP))
    b = set(_top_unique(dense, PROBE_TOP))
    agree = len(a & b) / len(a | b) if a | b else 0.0
    top = []
    for f in fused[:PROBE_TOP]:
        if f.unit_id not in units:
            raise KeyError(f"probe unit {f.unit_id} is not in the corpus")
        top.append(units[f.unit_id])
    decisions = sum(u.type == "decision" for u in top)
    laws = {law_code(u.cite_id) for u in top if u.type == "statute"}
    return ProbeFeatures(
        probe_top1=float(top1),
        probe_gap12=float(top1 - top2),
        probe_agree=agree,
        probe_decision_share=decisions / len(top) if top else 0.0,
        probe_n_laws=len(laws),
    )


# Both -------------------------------------------------------------------------

FEATURE_NAMES: tuple[str, ...] = (
    "lang",
    "cs_ratio",
    "n_tokens",
    "n_clauses",
    "n_connectives",
    "n_legal_terms",
    "has_article_ref",
    *(f"qtype_{q}" for q in QTYPES),
    "probe_top1",
    "probe_gap12",
    "probe_agree",
    "probe_decision_share",
    "probe_n_laws",
)


@dataclass(frozen=True)
class Features:
    query: QueryFeatures
    probe: ProbeFeatures | None = None

    def as_dict(self) -> dict[str, Any]:
        """The features by their Build specs names; probe fields are None without a probe."""
        q = self.query
        out: dict[str, Any] = {
            "lang": q.lang,
            "cs_ratio": q.cs_ratio,
            "n_tokens": q.n_tokens,
            "n_clauses": q.n_clauses,
            "n_connectives": q.n_connectives,
            "n_legal_terms": q.n_legal_terms,
            "has_article_ref": q.has_article_ref,
        }
        out.update({f"qtype_{t}": int(q.qtype == t) for t in QTYPES})
        p = self.probe
        for name in FEATURE_NAMES[-5:]:
            out[name] = None if p is None else getattr(p, name)
        return out


def features(
    text: str,
    *,
    bm25: Sequence[str] | None = None,
    dense: Sequence[str] | None = None,
    units: Mapping[str, _Unit] | None = None,
    per_list_k: int = 20,
) -> Features:
    """Every feature of one question. Give both probe lists and the units, or none of them."""
    given = [x is not None for x in (bm25, dense, units)]
    if any(given) and not all(given):
        raise ValueError("the probe needs both ranked lists (bm25, dense) and the units")
    probe = None
    if all(given):
        probe = probe_features(bm25, dense, units, per_list_k=per_list_k)  # type: ignore[arg-type]
    return Features(query=query_features(text), probe=probe)
