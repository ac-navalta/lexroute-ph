"""Routers (Build specs: Rule router; Configs and defaults; Design: Router; P3.8, P5).

Built so far: the route each condition takes, and the rule router (C5). The learned routers
(C6, C7), silver labels and tau arrive at P5; `require_runnable` refuses them until then.
"""

from __future__ import annotations

from dataclasses import dataclass

from lexroute.config import Config
from lexroute.features import QueryFeatures

# Build specs: Rule router. Fixed before any run; changed only at P4, on dev.
COMPLEX_CONNECTIVES = 2
COMPLEX_TOKENS = 30
TAGALOG_MAX_RATIO = 0.30  # the low and mid code-switch bands


@dataclass(frozen=True)
class Choice:
    code: str  # the route code that runs: R1, R2, R3, or none (C0: no retrieval)
    logged: str  # the run log's `route`: none for C0 and C1 (no router chose a route)
    confidence: float | None = None  # learned routers only (P5)
    rule: str = ""  # why, in words (the demo shows it)


def rule_route(f: QueryFeatures) -> Choice:
    """C5 (Build specs: Rule router): complex -> R3; mostly Tagalog -> R2; else R1."""
    if f.n_connectives >= COMPLEX_CONNECTIVES or f.n_tokens >= COMPLEX_TOKENS:
        why = f"complex: {f.n_connectives} connectives, {f.n_tokens} words"
        return Choice("R3", "R3", rule=why)
    if f.lang == "fil" and f.cs_ratio <= TAGALOG_MAX_RATIO:
        return Choice("R2", "R2", rule=f"mostly Tagalog: ratio {f.cs_ratio:.2f}")
    why = "English" if f.lang == "en" else f"heavy code-switching: ratio {f.cs_ratio:.2f}"
    return Choice("R1", "R1", rule=why)


def choose(cfg: Config, f: QueryFeatures | None) -> Choice:
    """The route a condition takes for one question."""
    if cfg.retrieval.mode == "off":
        return Choice("none", "none", rule="closed book")
    if cfg.retrieval.mode == "dense_only":
        return Choice("R1", "none", rule="conventional RAG: dense on the question")
    r = cfg.router
    if r.type == "fixed":
        return Choice(r.fixed_route, r.fixed_route, rule=f"always {r.fixed_route}")  # type: ignore[arg-type]
    if r.type == "rules":
        if f is None:
            raise ValueError("the rule router needs the query features")
        return rule_route(f)
    raise ValueError(f"router.type '{r.type}' is not built yet (learned routers: P5)")
