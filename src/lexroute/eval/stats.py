"""Statistics helpers (Build specs: Statistics; Design: paired comparisons; P6.1, P8).

* McNemar's test on paired correct/incorrect outcomes: exact (two-sided binomial)
  when there are fewer than 25 discordant pairs, otherwise chi-square with one
  degree of freedom and continuity correction.
* Cohen's kappa for two raters, and the Wilson interval for a share (rater agreement
  and the writer bars now; the judge and relevance checks at P4.4).
* Holm step-down correction of a family of p-values.
* Bootstrap that resamples **seeds**, not questions, so both language versions
  of a seed always move together (10,000 resamples, percentile intervals).
* The H3 gap: (EN - FIL) under C1 minus (EN - FIL) under C7.

The mixed-effects model (H5) belongs to P8.4 and is not here yet.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TypeVar

import numpy as np

EXACT_BELOW = 25
N_RESAMPLES = 10_000
SEED = 2026

T = TypeVar("T")


# McNemar --------------------------------------------------------------------


@dataclass(frozen=True)
class McNemarResult:
    b: int  # first system right, second wrong
    c: int  # first system wrong, second right
    statistic: float | None  # chi-square; None for the exact test
    p_value: float
    method: str  # "exact" or "chi2"


def mcnemar(b: int, c: int, correction: bool = True) -> McNemarResult:
    if b < 0 or c < 0:
        raise ValueError("discordant counts cannot be negative")
    n = b + c
    if n < EXACT_BELOW:
        tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n
        return McNemarResult(b, c, None, min(1.0, 2 * tail), "exact")
    diff = abs(b - c) - (1 if correction else 0)
    stat = max(diff, 0) ** 2 / n
    return McNemarResult(b, c, stat, math.erfc(math.sqrt(stat / 2)), "chi2")


def mcnemar_pairs(first: Sequence[bool], second: Sequence[bool]) -> McNemarResult:
    """McNemar's test from two aligned lists of per-question correctness."""
    if len(first) != len(second):
        raise ValueError("paired outcomes must have the same length")
    b = sum(1 for x, y in zip(first, second, strict=True) if x and not y)
    c = sum(1 for x, y in zip(first, second, strict=True) if y and not x)
    return mcnemar(b, c)


# Agreement and intervals ----------------------------------------------------


def cohen_kappa(first: Sequence[T], second: Sequence[T]) -> float | None:
    """Cohen's kappa between two raters' labels on the same items: (observed agreement -
    agreement expected by chance) / (1 - agreement expected by chance), where chance comes
    from each rater's own label shares. None when it is undefined: no items, or both raters
    gave one and the same label to everything (chance agreement is then 1)."""
    if len(first) != len(second):
        raise ValueError("both raters must label the same items")
    n = len(first)
    if n == 0:
        return None
    observed = sum(a == b for a, b in zip(first, second, strict=True)) / n
    labels = set(first) | set(second)
    expected = sum((list(first).count(x) / n) * (list(second).count(x) / n) for x in labels)
    if math.isclose(expected, 1.0):
        return None
    return (observed - expected) / (1 - expected)


def wilson(successes: int, n: int, z: float = 1.959964) -> tuple[float, float] | None:
    """The Wilson score interval for a share (95% by default): the range of true shares that
    `successes` out of `n` is compatible with. It stays inside 0-1 and is sound for small
    `n`, unlike the plain +/- interval. None when n is 0."""
    if n < 0 or not 0 <= successes <= n:
        raise ValueError("need 0 <= successes <= n")
    if n == 0:
        return None
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


# Holm -----------------------------------------------------------------------


def holm(p_values: Sequence[float]) -> list[float]:
    """Holm-adjusted p-values, in the input order."""
    m = len(p_values)
    if any(not 0 <= p <= 1 for p in p_values):
        raise ValueError("p-values must lie in [0, 1]")
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 0.0
    for step, i in enumerate(order):
        running = max(running, min(1.0, (m - step) * p_values[i]))
        adjusted[i] = running
    return adjusted


def holm_reject(p_values: Sequence[float], alpha: float = 0.05) -> list[bool]:
    return [p <= alpha for p in holm(p_values)]


# Seed bootstrap -------------------------------------------------------------


@dataclass(frozen=True)
class BootstrapResult:
    estimate: float
    low: float
    high: float
    n_resamples: int


def bootstrap_seeds(
    groups: Mapping[str, T],
    stat: Callable[[list[T]], float],
    n_resamples: int = N_RESAMPLES,
    alpha: float = 0.05,
    seed: int = SEED,
) -> BootstrapResult:
    """Percentile bootstrap that draws seed groups with replacement.

    `groups` maps seed_id to everything measured on that seed (both languages,
    every condition). `stat` turns a list of groups into one number.
    """
    if not groups:
        raise ValueError("no seeds to resample")
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    if n_resamples < 1:
        raise ValueError("n_resamples must be at least 1")
    keys = sorted(groups)
    items = [groups[k] for k in keys]
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(items), size=(n_resamples, len(items)))
    values = np.array([stat([items[i] for i in row]) for row in draws])
    low, high = np.quantile(values, [alpha / 2, 1 - alpha / 2])
    return BootstrapResult(float(stat(items)), float(low), float(high), n_resamples)


# The H3 gap -----------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    seed_id: str
    condition: str
    lang: str  # EN or FIL
    value: float  # e.g. 1.0 correct / 0.0 wrong, or a recall


def _cell_means(outcomes: Iterable[Outcome]) -> dict[tuple[str, str], float]:
    sums: dict[tuple[str, str], list[float]] = defaultdict(list)
    for o in outcomes:
        sums[(o.condition, o.lang)].append(o.value)
    return {k: sum(v) / len(v) for k, v in sums.items()}


def gap(outcomes: Iterable[Outcome], baseline: str = "C1", proposed: str = "C7") -> float:
    """(EN - FIL) under `baseline` minus (EN - FIL) under `proposed`."""
    m = _cell_means(outcomes)
    need = [(c, lang) for c in (baseline, proposed) for lang in ("EN", "FIL")]
    missing = [k for k in need if k not in m]
    if missing:
        raise ValueError(f"no outcomes for {missing}")
    return (m[(baseline, "EN")] - m[(baseline, "FIL")]) - (
        m[(proposed, "EN")] - m[(proposed, "FIL")]
    )


def group_by_seed(outcomes: Iterable[Outcome]) -> dict[str, list[Outcome]]:
    groups: dict[str, list[Outcome]] = defaultdict(list)
    for o in outcomes:
        groups[o.seed_id].append(o)
    return dict(groups)


def bootstrap_gap(
    outcomes: Iterable[Outcome],
    baseline: str = "C1",
    proposed: str = "C7",
    n_resamples: int = N_RESAMPLES,
    alpha: float = 0.05,
    seed: int = SEED,
) -> BootstrapResult:
    """Bootstrap the H3 gap by resampling seeds. Every seed must have all four cells."""
    groups = group_by_seed(outcomes)
    need = {(c, lang) for c in (baseline, proposed) for lang in ("EN", "FIL")}
    for sid, rows in groups.items():
        have = {(o.condition, o.lang) for o in rows}
        if not need <= have:
            raise ValueError(f"seed {sid} is missing {sorted(need - have)}")
    return bootstrap_seeds(
        groups,
        lambda gs: gap((o for g in gs for o in g), baseline, proposed),
        n_resamples=n_resamples,
        alpha=alpha,
        seed=seed,
    )
