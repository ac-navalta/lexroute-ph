"""Aggregate cost metrics across a run: latency, tokens, retrieval operations."""

from __future__ import annotations

from statistics import mean

from lexroute.pipelines.base import PipelineResult


def summarize_cost(results: list[PipelineResult]) -> dict[str, float]:
    if not results:
        return {}
    return {
        "n": len(results),
        "mean_latency_s": mean(r.latency_s for r in results),
        "mean_total_tokens": mean(r.total_tokens for r in results),
        "mean_retrieval_ops": mean(r.retrieval_ops for r in results),
        "mean_router_latency_s": mean(
            r.metadata.get("router_latency_s", 0.0) for r in results
        ),
    }
