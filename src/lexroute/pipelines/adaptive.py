"""Adaptive RAG: extract query features, let the policy pick a strategy, run it.

Router overhead (feature extraction time, any extra tokens) is recorded in the
result metadata so the cost analysis includes it.
"""

from __future__ import annotations

import time

from lexroute.pipelines.base import Pipeline, PipelineResult
from lexroute.router.policy import RoutingPolicy, extract_features


class AdaptiveRAG(Pipeline):
    name = "adaptive"

    def __init__(self, strategies: dict[str, Pipeline], policy: RoutingPolicy):
        self.strategies = strategies
        self.policy = policy

    def _run(self, query: str) -> PipelineResult:
        t0 = time.perf_counter()
        features = extract_features(query)
        strategy = self.policy.choose(features)
        router_s = time.perf_counter() - t0

        result = self.strategies[strategy].answer(query)
        result.strategy = f"{self.name}:{strategy}"
        result.metadata.update(
            {"features": features.__dict__, "router_latency_s": router_s}
        )
        return result
