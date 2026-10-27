"""Retrieval metrics computed against gold provision/decision IDs."""

from __future__ import annotations


def recall_at_k(retrieved_ids: list[str], gold_ids: list[str], k: int) -> float:
    if not gold_ids:
        return 0.0
    hits = set(retrieved_ids[:k]) & set(gold_ids)
    return len(hits) / len(set(gold_ids))


def mrr(retrieved_ids: list[str], gold_ids: list[str]) -> float:
    gold = set(gold_ids)
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in gold:
            return 1.0 / rank
    return 0.0
