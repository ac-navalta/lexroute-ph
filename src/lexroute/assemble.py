"""Fuse, deduplicate, budget, label and abstain (Build specs: Reciprocal rank fusion;
Context assembly and abstention; P3.2, P3.5, P4.5).

RRF scores are kept as exact fractions so ties are true ties (float sums depend
on addition order) and every rerun from the raw logs gives identical rankings.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from lexroute.schemas import DecisionPassage, RetrievedItem, StatuteUnit

RRF_K = 60
Unit = StatuteUnit | DecisionPassage


@dataclass(frozen=True)
class Fused:
    unit_id: str
    score: Fraction
    best_rank: int
    lists: tuple[str, ...]


@dataclass(frozen=True)
class ContextEntry:
    unit_id: str
    cite_id: str
    type: str
    label: str  # validity for statutes ("in force", "repealed"), segment for decisions
    text: str
    score: Fraction

    def render(self) -> str:
        """`[cite_id] (statute, in force) text` or `[cite_id] (decision, ruling) text`."""
        return f"[{self.cite_id}] ({self.type}, {self.label}) {self.text}"


@dataclass(frozen=True)
class Assembly:
    entries: tuple[ContextEntry, ...]
    evidence_score: float
    abstained: bool

    @property
    def context_units(self) -> list[str]:
        return [e.unit_id for e in self.entries]

    def render(self) -> str:
        return "\n".join(e.render() for e in self.entries)


# Fusion ---------------------------------------------------------------------


def _top_k_unique(ranked: Sequence[str], k: int) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for uid in ranked:
        if uid not in seen:
            seen.add(uid)
            out.append(uid)
            if len(out) == k:
                break
    return out


def rrf(lists: Mapping[str, Sequence[str]], per_list_k: int = 20, k: int = RRF_K) -> list[Fused]:
    """Reciprocal rank fusion.

    1. From each list keep the top `per_list_k` units (first occurrence), ranked from 1.
    2. Fused score = sum over the lists containing the unit of 1 / (k + rank).
    3. Order by score, then best single rank, then unit_id.
    """
    if per_list_k < 1:
        raise ValueError("per_list_k must be at least 1")
    score: dict[str, Fraction] = defaultdict(Fraction)
    best: dict[str, int] = {}
    where: dict[str, list[str]] = defaultdict(list)
    for name, ranked in lists.items():
        for rank, uid in enumerate(_top_k_unique(ranked, per_list_k), start=1):
            score[uid] += Fraction(1, k + rank)
            best[uid] = min(best.get(uid, rank), rank)
            where[uid].append(name)
    fused = [Fused(u, score[u], best[u], tuple(where[u])) for u in score]
    fused.sort(key=lambda f: (-f.score, f.best_rank, f.unit_id))
    return fused


def lists_from_retrieved(items: Iterable[RetrievedItem]) -> dict[str, list[str]]:
    """Rebuild each ranked list from run-log `retrieved` items, in rank order."""
    grouped: dict[str, list[RetrievedItem]] = defaultdict(list)
    for it in items:
        grouped[it.list_].append(it)
    return {
        name: [it.unit_id for it in sorted(group, key=lambda it: (it.rank, it.unit_id))]
        for name, group in grouped.items()
    }


def evidence_score(fused: Sequence[Fused], n_lists: int, k: int = RRF_K) -> float:
    """Top fused score / the highest score possible (n_lists x 1/(k+1)); 0 if nothing."""
    if not fused or n_lists < 1:
        return 0.0
    return float(fused[0].score / (n_lists * Fraction(1, k + 1)))


# Assembly -------------------------------------------------------------------


def _label(unit: Unit) -> str:
    if isinstance(unit, StatuteUnit):
        return unit.validity.replace("_", " ")
    return unit.segment


def assemble(
    fused: Sequence[Fused],
    units: Mapping[str, Unit],
    *,
    n_lists: int,
    articles: int = 5,
    passages: int = 3,
    threshold: float | None = None,
    k: int = RRF_K,
) -> Assembly:
    """Fill the budget from the fused ranking, label each unit, and decide abstention.

    Articles (statute units) and passages (decision units) fill their budgets
    separately, best first; the result is ordered strongest first. Repealed
    articles stay in, labelled. Below `threshold` the assembler abstains and the
    generator is not called (threshold None = never abstain; provisional in M0).
    """
    if articles < 0 or passages < 0:
        raise ValueError("budget sizes cannot be negative")
    ev = evidence_score(fused, n_lists, k)
    if threshold is not None and ev < threshold:
        return Assembly(entries=(), evidence_score=ev, abstained=True)

    room = {"statute": articles, "decision": passages}
    chosen: list[ContextEntry] = []
    for f in fused:  # already strongest first
        if not any(room.values()):
            break
        unit = units.get(f.unit_id)
        if unit is None:
            raise KeyError(f"fused unit {f.unit_id} is not in the corpus")
        if room[unit.type] == 0:
            continue
        room[unit.type] -= 1
        chosen.append(
            ContextEntry(
                unit_id=unit.unit_id,
                cite_id=unit.cite_id,
                type=unit.type,
                label=_label(unit),
                text=unit.text,
                score=f.score,
            )
        )
    return Assembly(entries=tuple(chosen), evidence_score=ev, abstained=False)
