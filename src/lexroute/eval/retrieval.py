"""Retrieval metrics (Build specs: Retrieval metrics; P3.7, P7.3).

Statutes are scored by `cite_id`: each ranked `unit_id` maps to its `cite_id`,
and only the first appearance of each `cite_id` keeps a rank. The ranking scored
is the fused ranking, recomputed with RRF from the run log's `retrieved` lists.
Questions with no gold get None for every metric.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

from lexroute.assemble import RRF_K, lists_from_retrieved, rrf
from lexroute.schemas import RetrievedItem


def cite_of(unit_id: str) -> str:
    """`CC-1673#p2` -> `CC-1673`; `GR-123456:ruling:3` -> `GR-123456`; `CC-1673` -> itself."""
    return unit_id.split("#", 1)[0].split(":", 1)[0]


def cite_ranking(unit_ids: Iterable[str]) -> list[str]:
    """Map units to cite_ids, keeping each cite_id's first appearance only."""
    seen: set[str] = set()
    out: list[str] = []
    for uid in unit_ids:
        c = cite_of(uid)
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def recall_at_k(ranked: Sequence[str], gold: Iterable[str], k: int) -> float | None:
    """Gold items found in the top k / gold items."""
    g = set(gold)
    if not g:
        return None
    if k < 1:
        raise ValueError("k must be at least 1")
    return len(g & set(ranked[:k])) / len(g)


def mrr(ranked: Sequence[str], gold: Iterable[str]) -> float | None:
    """1 / rank of the first gold item; 0 if none is ranked."""
    g = set(gold)
    if not g:
        return None
    for rank, item in enumerate(ranked, start=1):
        if item in g:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked: Sequence[str], gold: Iterable[str], k: int = 10) -> float | None:
    """Binary-relevance nDCG@k: sum of 1/log2(i+1) over gold hits in the top k,
    divided by the same sum for an ideal ranking with min(|gold|, k) hits first."""
    g = set(gold)
    if not g:
        return None
    if k < 1:
        raise ValueError("k must be at least 1")
    dcg = sum(1.0 / math.log2(i + 1) for i, item in enumerate(ranked[:k], start=1) if item in g)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(g), k) + 1))
    return dcg / ideal


LINKS = "links"  # R3's linked units (Build specs: Route mechanics, List names)


def search_width(retrieved: Iterable[RetrievedItem]) -> int | None:
    """The `per_list_k` a run fused at, read from its logged lists: the length of its longest
    search list. Every search list is cut to `per_list_k` when it is made, and a dense list
    always holds exactly that many units, so the longest one is the cut. Logs written before
    2026-11-15 hold R3's `links` list uncut, although fusion cut it; rescoring cuts it here.
    None when the line has no search list."""
    lengths = [len(ids) for name, ids in lists_from_retrieved(retrieved).items() if name != LINKS]
    return max(lengths) if lengths else None


def fused_cite_ranking(
    retrieved: Iterable[RetrievedItem], per_list_k: int = 20, rrf_k: int = RRF_K
) -> list[str]:
    """The run's fused ranking, rebuilt from its logged lists, at cite_id level."""
    fused = rrf(lists_from_retrieved(retrieved), per_list_k=per_list_k, k=rrf_k)
    return cite_ranking(f.unit_id for f in fused)


def score_question(
    retrieved: Iterable[RetrievedItem],
    gold_statutes: Iterable[str],
    per_list_k: int = 20,
    rrf_k: int = RRF_K,
) -> dict[str, float | None]:
    """The four metric columns of `scores/retrieval_vN.csv` for one run-log line."""
    ranked = fused_cite_ranking(retrieved, per_list_k, rrf_k)
    gold = list(gold_statutes)
    return {
        "recall_at_5": recall_at_k(ranked, gold, 5),
        "recall_at_10": recall_at_k(ranked, gold, 10),
        "ndcg_at_10": ndcg_at_k(ranked, gold, 10),
        "mrr": mrr(ranked, gold),
    }
