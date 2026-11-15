"""Citation checker (Build specs: Citation checker; P3.7, P7.4).

For every bracketed ID in an answer that matches a known cite_id pattern
(`CC-`, `RA...-`, `ROC...-`, `GR-`), record whether it exists in the corpus, is
in force (statutes only), was in the context, and is supported by its source.

Choices the spec leaves open (simplest option):
* A bracket may hold several IDs separated by commas or semicolons: `[CC-1, CC-2]`.
* Each distinct ID counts once (first appearance); its claim is the sentence
  where it first appears. A citation written at the very start of a sentence,
  straight after the full stop of the sentence before it ("... may eject the
  lessee. [CC-1673] Notice ..."), belongs to that earlier sentence when it has no
  citation of its own; the prompt asks for a citation after every claim, and
  models put it on either side of the full stop.
* "In force" means a statute that exists and is not `repealed` (`amended` and
  `unverified` count as in force). Decisions and unknown IDs get None.
* Support is checked only when a `support_fn` is given (P7.4); otherwise
  `n_supported` and `precision` are None. Unknown IDs are never supported.
* Precision is None when nothing is cited; recall is None when there is no gold.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from lexroute.eval.retrieval import cite_of
from lexroute.schemas import DecisionPassage, StatuteUnit

CITE_ID = re.compile(r"^(?:(?:CC|RA\d+|ROC\d+)-\d+(?:-[A-Z])?|GR-(?:[A-Z]{1,3}-)?\d+)$")
_BRACKET = re.compile(r"\[([^\[\]]+)\]")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_LEADING = re.compile(r"\s*(?:\[[^\[\]]+\]\s*)+")  # brackets that open a sentence

SupportFn = Callable[[str, str, str], bool]  # (claim_sentence, cite_id, source_text) -> supported


@dataclass(frozen=True)
class Source:
    """What the checker needs to know about one cite_id in the corpus."""

    type: str  # statute | decision
    validity: str | None  # statutes only
    text: str


@dataclass(frozen=True)
class CitationCheck:
    cite_id: str
    claim: str
    exists: bool
    in_force: bool | None
    in_context: bool
    supported: bool | None


@dataclass(frozen=True)
class CitationReport:
    checks: tuple[CitationCheck, ...]
    n_cited: int
    n_exist: int
    n_in_force: int
    n_in_context: int
    n_supported: int | None
    precision: float | None
    recall: float | None

    @property
    def citations(self) -> list[str]:
        return [c.cite_id for c in self.checks]


def build_sources(units: Iterable[StatuteUnit | DecisionPassage]) -> dict[str, Source]:
    """cite_id -> Source. Parts of one article (or passages of one decision) are joined
    in input order; an article's validity comes from its first part."""
    texts: dict[str, list[str]] = {}
    meta: dict[str, tuple[str, str | None]] = {}
    for u in units:
        texts.setdefault(u.cite_id, []).append(u.text)
        meta.setdefault(u.cite_id, (u.type, u.validity if isinstance(u, StatuteUnit) else None))
    return {c: Source(meta[c][0], meta[c][1], "\n".join(t)) for c, t in texts.items()}


def _ids(text: str) -> list[str]:
    """The valid cite_ids inside the brackets of a piece of text, in order."""
    return [
        token.strip()
        for group in _BRACKET.findall(text)
        for token in re.split(r"[,;]", group)
        if CITE_ID.match(token.strip())
    ]


def parse_citations(answer: str) -> list[tuple[str, str]]:
    """(cite_id, claim sentence) for each distinct valid ID, in order of first appearance.

    The claim is the sentence the citation is written in. Brackets that open a sentence
    belong to the sentence before them when that sentence cites nothing itself (see the
    module notes); they are then left out of the claim text of the sentence they open."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(text: str, claim: str) -> None:
        for cid in _ids(text):
            if cid not in seen:
                seen.add(cid)
                out.append((cid, claim))

    earlier: str | None = None  # the sentence before, if it has words and no citation
    for sentence in _SENTENCE_END.split(answer):
        lead = _LEADING.match(sentence)
        head = lead.group(0) if lead and earlier is not None else ""
        rest = sentence[len(head) :].strip()
        if head:
            add(head, earlier)
        add(rest, rest)
        if rest:
            earlier = rest if not _ids(rest) else None
        elif head:
            earlier = None  # the sentence before now has its citation
    return out


def check_citations(
    answer: str,
    sources: Mapping[str, Source],
    context_units: Iterable[str],
    gold_statutes: Iterable[str] = (),
    support_fn: SupportFn | None = None,
) -> CitationReport:
    context_cites = {cite_of(u) for u in context_units}
    checks: list[CitationCheck] = []
    for cid, claim in parse_citations(answer):
        src = sources.get(cid)
        exists = src is not None
        in_force = (src.validity != "repealed") if exists and src.type == "statute" else None
        supported = None
        if support_fn is not None:
            supported = bool(support_fn(claim, cid, src.text)) if exists else False
        checks.append(CitationCheck(cid, claim, exists, in_force, cid in context_cites, supported))

    n_cited = len(checks)
    n_supported = sum(bool(c.supported) for c in checks) if support_fn is not None else None
    precision = n_supported / n_cited if n_supported is not None and n_cited else None
    gold = set(gold_statutes)
    cited = {c.cite_id for c in checks}
    recall = len(gold & cited) / len(gold) if gold else None
    return CitationReport(
        checks=tuple(checks),
        n_cited=n_cited,
        n_exist=sum(c.exists for c in checks),
        n_in_force=sum(c.in_force is True for c in checks),
        n_in_context=sum(c.in_context for c in checks),
        n_supported=n_supported,
        precision=precision,
        recall=recall,
    )
