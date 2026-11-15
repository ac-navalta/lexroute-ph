"""Stats helpers checked against worked examples (target: 95% coverage)."""

import math

import pytest

from lexroute.eval.stats import (
    Outcome,
    bootstrap_gap,
    bootstrap_seeds,
    gap,
    holm,
    holm_reject,
    mcnemar,
    mcnemar_pairs,
)

# McNemar --------------------------------------------------------------------


def test_mcnemar_exact_hand_computed():
    # n = 7 discordant: p = 2 * (C(7,0) + C(7,1)) / 2^7 = 2 * 8 / 128 = 0.125
    r = mcnemar(1, 6)
    assert r.method == "exact" and r.statistic is None
    assert r.p_value == 0.125
    assert mcnemar(6, 1).p_value == 0.125  # symmetric


def test_mcnemar_exact_edges():
    assert mcnemar(0, 0).p_value == 1.0
    assert mcnemar(3, 3).p_value == 1.0  # capped at 1
    # n = 24 stays exact: b = 0, c = 24 -> p = 2 / 2^24
    assert mcnemar(0, 24).p_value == 2 / 2**24
    assert mcnemar(0, 24).method == "exact"


def test_mcnemar_chi2_agresti_presidential_approval():
    # Agresti, Categorical Data Analysis: 794 / 150 / 86 / 570; discordant b = 150, c = 86.
    # Without correction: (150 - 86)^2 / 236 = 4096 / 236 = 17.356
    plain = mcnemar(150, 86, correction=False)
    assert plain.method == "chi2"
    assert plain.statistic == pytest.approx(4096 / 236)
    assert plain.statistic == pytest.approx(17.36, abs=0.01)
    assert plain.p_value == pytest.approx(3.1e-5, rel=0.05)
    # With continuity correction: (64 - 1)^2 / 236 = 3969 / 236 = 16.818
    corrected = mcnemar(150, 86)
    assert corrected.statistic == pytest.approx(3969 / 236)
    # chi2(1) survival = erfc(sqrt(x / 2))
    assert corrected.p_value == pytest.approx(math.erfc(math.sqrt(3969 / 236 / 2)))


def test_mcnemar_chi2_threshold_and_equal_counts():
    assert mcnemar(13, 12).method == "chi2"  # n = 25
    r = mcnemar(13, 12)
    assert r.statistic == 0.0 and r.p_value == 1.0  # |1| - 1 = 0


def test_mcnemar_pairs_counts_discordant():
    first = [True, True, False, False, True]
    second = [True, False, True, True, False]
    r = mcnemar_pairs(first, second)
    assert (r.b, r.c) == (2, 2)
    with pytest.raises(ValueError):
        mcnemar_pairs([True], [])
    with pytest.raises(ValueError):
        mcnemar(-1, 2)


# Holm -----------------------------------------------------------------------


def test_holm_hand_computed():
    # Sorted: 0.005*4 = 0.02, 0.01*3 = 0.03, 0.03*2 = 0.06, 0.04*1 = 0.04 -> raised to 0.06
    adj = holm([0.01, 0.04, 0.03, 0.005])
    assert adj == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm_reject([0.01, 0.04, 0.03, 0.005]) == [True, False, False, True]


def test_holm_caps_at_one_and_edges():
    assert holm([0.5, 0.6]) == [1.0, 1.0]
    assert holm([]) == []
    assert holm([0.04]) == [0.04]
    with pytest.raises(ValueError):
        holm([1.5])


# Bootstrap ------------------------------------------------------------------


def _mean(xs):
    return sum(xs) / len(xs)


def test_bootstrap_constant_data():
    r = bootstrap_seeds({"S0001": 2.0, "S0002": 2.0}, _mean, n_resamples=200)
    assert (r.estimate, r.low, r.high, r.n_resamples) == (2.0, 2.0, 2.0, 200)


def test_bootstrap_two_seeds_percentiles():
    # Resample means are 0, 0.5, 1 with probability 1/4, 1/2, 1/4:
    # the 2.5% and 97.5% quantiles are 0 and 1.
    r = bootstrap_seeds({"S0001": 0.0, "S0002": 1.0}, _mean)
    assert r.estimate == 0.5 and (r.low, r.high) == (0.0, 1.0)


def test_bootstrap_is_deterministic_with_its_seed():
    groups = {f"S{i:04d}": float(i % 3) for i in range(30)}
    a = bootstrap_seeds(groups, _mean, n_resamples=500)
    b = bootstrap_seeds(dict(reversed(list(groups.items()))), _mean, n_resamples=500)
    assert a == b  # same seed, order of the mapping does not matter
    assert a.low < a.estimate < a.high


def test_bootstrap_bad_arguments():
    with pytest.raises(ValueError):
        bootstrap_seeds({}, _mean)
    with pytest.raises(ValueError):
        bootstrap_seeds({"S0001": 1.0}, _mean, alpha=0)
    with pytest.raises(ValueError):
        bootstrap_seeds({"S0001": 1.0}, _mean, n_resamples=0)


# The H3 gap -----------------------------------------------------------------


def _outcomes(table):
    return [Outcome(s, c, lang, v) for s, c, lang, v in table]


def test_gap_hand_computed():
    rows = _outcomes(
        [
            ("S0001", "C1", "EN", 1), ("S0001", "C1", "FIL", 0),
            ("S0002", "C1", "EN", 1), ("S0002", "C1", "FIL", 1),
            ("S0001", "C7", "EN", 1), ("S0001", "C7", "FIL", 1),
            ("S0002", "C7", "EN", 0), ("S0002", "C7", "FIL", 1),
        ]
    )  # fmt: skip
    # C1: EN 1.0 - FIL 0.5 = 0.5. C7: EN 0.5 - FIL 1.0 = -0.5. Gap = 0.5 - (-0.5) = 1.0
    assert gap(rows) == 1.0
    with pytest.raises(ValueError, match="no outcomes"):
        gap(rows, proposed="C5")


def test_bootstrap_gap_moves_both_languages_together():
    # Under C1 every seed has EN right, FIL wrong (EN - FIL = 1). Under C7, EN and FIL
    # are equal within each seed but differ across seeds. Resampling seeds keeps the
    # pairs, so every resample's gap is exactly 1; resampling questions would not.
    rows = []
    for i in range(20):
        sid, v = f"S{i:04d}", float(i % 2)
        rows += _outcomes(
            [
                (sid, "C1", "EN", 1),
                (sid, "C1", "FIL", 0),
                (sid, "C7", "EN", v),
                (sid, "C7", "FIL", v),
            ]
        )
    r = bootstrap_gap(rows, n_resamples=300)
    assert (r.estimate, r.low, r.high) == (1.0, 1.0, 1.0)


def test_bootstrap_gap_needs_complete_seeds():
    rows = _outcomes(
        [("S0001", "C1", "EN", 1), ("S0001", "C1", "FIL", 0), ("S0001", "C7", "EN", 1)]
    )
    with pytest.raises(ValueError, match="S0001 is missing"):
        bootstrap_gap(rows, n_resamples=10)


# Agreement and intervals (2026-11-15) ------------------------------------------------------


def test_cohen_kappa_hand_computed():
    """50 items: both yes 20, A yes / B no 5, A no / B yes 10, both no 15.
    Observed agreement 35/50 = 0.70. A says yes 25/50, B says yes 30/50, so chance agreement
    is 0.5 x 0.6 + 0.5 x 0.4 = 0.50. Kappa = (0.70 - 0.50) / (1 - 0.50) = 0.40."""
    from lexroute.eval.stats import cohen_kappa

    a = ["y"] * 20 + ["y"] * 5 + ["n"] * 10 + ["n"] * 15
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert cohen_kappa(a, b) == pytest.approx(0.40)
    assert cohen_kappa(a, a) == pytest.approx(1.0)
    # Three labels: 2 of 4 agree; chance = 0.5*0.25 + 0.25*0.5 + 0.25*0.25 = 0.3125.
    k = cohen_kappa(["p", "p", "f", "r"], ["p", "f", "f", "r"])
    assert k == pytest.approx((0.75 - 0.3125) / (1 - 0.3125))


def test_cohen_kappa_undefined_cases():
    from lexroute.eval.stats import cohen_kappa

    assert cohen_kappa([], []) is None
    assert cohen_kappa(["y", "y"], ["y", "y"]) is None  # one label only: chance agreement is 1
    with pytest.raises(ValueError, match="same items"):
        cohen_kappa(["y"], ["y", "n"])


def test_wilson_interval_hand_computed():
    """15 of 20 at z = 1.96: centre (0.75 + 3.8416/40) / (1 + 3.8416/20) = 0.7097;
    half-width 1.96 x sqrt(0.75 x 0.25 / 20 + 3.8416 / 1600) / 1.19208 = 0.1784."""
    from lexroute.eval.stats import wilson

    low, high = wilson(15, 20)
    assert (low, high) == pytest.approx((0.5313, 0.8881), abs=5e-4)
    assert wilson(18, 19) == pytest.approx((0.7536, 0.9906), abs=5e-4)
    assert wilson(0, 10)[0] == 0.0 and wilson(10, 10)[1] == pytest.approx(1.0)
    assert wilson(0, 0) is None
    with pytest.raises(ValueError):
        wilson(3, 2)
