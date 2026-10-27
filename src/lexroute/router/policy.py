"""Routing policies: map query features to a strategy name.

The fixed policies double as the "always X" baselines, and
ComplexityOnlyPolicy is the ablation against the full language-aware router.
"""

from __future__ import annotations

from dataclasses import dataclass

from lexroute.router.complexity import estimate_complexity
from lexroute.router.language import detect_language

STRATEGIES = ("single_step", "translate", "multi_step")


@dataclass
class QueryFeatures:
    language: str    # 'en' | 'fil' | 'mixed'
    complexity: str  # 'simple' | 'complex'


def extract_features(query: str) -> QueryFeatures:
    return QueryFeatures(
        language=detect_language(query),
        complexity=estimate_complexity(query),
    )


class RoutingPolicy:
    name = "base"

    def choose(self, features: QueryFeatures) -> str:
        raise NotImplementedError


class FixedPolicy(RoutingPolicy):
    """Always pick the same strategy (baseline)."""

    def __init__(self, strategy: str):
        assert strategy in STRATEGIES, strategy
        self.strategy = strategy
        self.name = f"always_{strategy}"

    def choose(self, features: QueryFeatures) -> str:
        return self.strategy


class ComplexityOnlyPolicy(RoutingPolicy):
    """Ablation: ignores language."""

    name = "complexity_only"

    def choose(self, features: QueryFeatures) -> str:
        return "multi_step" if features.complexity == "complex" else "single_step"


class LanguageAwarePolicy(RoutingPolicy):
    """Proposed router: complexity + language.

    Initial rule table; may later be replaced by a learned policy.
    """

    name = "language_aware"

    def choose(self, features: QueryFeatures) -> str:
        if features.complexity == "complex":
            return "multi_step"
        if features.language in ("fil", "mixed"):
            return "translate"
        return "single_step"
