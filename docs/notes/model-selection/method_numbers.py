# ruff: noqa: E501  (working-notes script: long report lines)
"""Numbers behind Design, *How the models are chosen* (2026-11-06): power, pilot margins, costs.

Run from this folder: `python method_numbers.py`.

Power: McNemar normal approximation (Connor 1987 form), solved for the detectable difference d:
  n = (z_a*sqrt(p) + z_b*sqrt(p - d^2))^2 / d^2, with a design effect (1 + rho) for 2 questions per seed.
H3 (difference-in-differences, per seed): Var(D) = 2 p (1 - rho), SE = sqrt(Var/n_seeds).
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cost_model as m  # noqa: E402

Z = {0.05: 1.959964, 0.025: 2.241403, 0.0125: 2.497705}
ZB = 0.841621  # 80% power


def mdd_mcnemar(n_pairs, p, alpha, deff=1.0):
    n_eff = n_pairs / deff
    za = Z[alpha]
    lo, hi = 1e-4, math.sqrt(p) - 1e-6
    for _ in range(100):
        d = (lo + hi) / 2
        need = (za * math.sqrt(p) + ZB * math.sqrt(p - d * d)) ** 2 / (d * d)
        if need > n_eff:
            lo = d
        else:
            hi = d
    return d


def seeds_needed(d, p, alpha, rho):
    za = Z[alpha]
    nq = (za * math.sqrt(p) + ZB * math.sqrt(p - d * d)) ** 2 / (d * d) * (1 + rho)
    return nq / 2


def mdd_did(n_seeds, p, rho, alpha=0.05):
    return (Z[alpha] + ZB) * math.sqrt(2 * p * (1 - rho) / n_seeds)


print("H1 detectable difference (points), alpha 0.025 (Holm, 2 comparisons), 80% power")
print("seeds  p_d   rho=0   rho=0.3  rho=0.5   | FIL-only (H4), alpha .05, rho n/a")
for s in (100, 150, 200):
    for p in (0.10, 0.15, 0.20, 0.25):
        row = [100 * mdd_mcnemar(2 * s, p, 0.025, 1 + r) for r in (0, 0.3, 0.5)]
        fil = 100 * mdd_mcnemar(s, p, 0.05)
        print(f"{s:5d} {p:5.2f}  " + "  ".join(f"{x:6.1f}" for x in row) + f"   | {fil:5.1f}")
print()
print("H3 gap-change detectable (points), alpha 0.05, 80% power")
for s in (100, 150, 200):
    print(
        f"{s:5d} "
        + "  ".join(
            f"p={p:.2f}: " + "/".join(f"{100 * mdd_did(s, p, r):4.1f}" for r in (0, 0.3, 0.5))
            for p in (0.15, 0.25)
        )
        + "   (rho 0 / 0.3 / 0.5)"
    )
print()
print("Seeds needed for H1 to detect 8 points (alpha .025, 80%):")
for p in (0.10, 0.15, 0.20, 0.25):
    print(
        f"  p_d={p:.2f}: "
        + "  ".join(f"rho {r}: {seeds_needed(0.08, p, 0.025, r):4.0f}" for r in (0, 0.3, 0.5))
    )

print()
print("Pilot paired-difference 95% half-width, 114 in-scope dev questions:")
for p in (0.15, 0.25, 0.35):
    print(
        f"  p_d={p:.2f}: +/- {100 * 1.96 * math.sqrt(p / 114) / 1:.1f} points (questions treated independent)"
    )
print()
print(
    "kappa 95% half-width, n=120, p_o .85, p_e .5:",
    round(1.96 * math.sqrt(0.85 * 0.15 / (120 * 0.25)), 3),
)
print(
    "kappa 95% half-width, n=200, p_o .80, p_e .55:",
    round(1.96 * math.sqrt(0.80 * 0.20 / (200 * 0.45**2)), 3),
)
print(
    "pass-rate 95% half-width, 27 seeds at 70%:", round(100 * 1.96 * math.sqrt(0.7 * 0.3 / 27), 1)
)
print(
    "pass-rate 95% half-width, 18 seeds at 70%:", round(100 * 1.96 * math.sqrt(0.7 * 0.3 / 18), 1)
)

# ---------------- costs ----------------
PHP = 63.0  # pesos per US$: the ECB rate on 2026-11-06 was 63.02 (it was assumed 58 before)
m.PRICES.update(
    {
        "MiniMax M3": (0.30, 1.20, ""),
        "Gemini 3.8 Flash 2027": (1.50, 7.50, ""),
        "LOCAL": (0, 0, ""),
        # Official page read 2026-11-06: peak rate; off-peak is half.
        "DeepSeek V4 Pro": (1.32, 3.96, "DeepSeek official, peak"),
    }
)
for s in ("central", "high"):
    m.CALLS[s]["relevance"] = {"central": (900, 50, 300), "high": (1100, 80, 800)}[s]


def tok(kind, n, s):
    i, o, t = m.CALLS[s][kind]
    return n * i, n * (o + t)


def g4h(calls, s, prefill=12000, decode=1800, loads=0):
    tin = sum(tok(k, n, s)[0] for k, n in calls)
    tout = sum(tok(k, n, s)[1] for k, n in calls)
    return tin / prefill / 3600 + tout / decode / 3600 + 0.25 * loads


def writer_cost(model, seeds, s):
    return sum(m.cost(model, k, seeds * m.REGEN * p, s) for k, p in m.WRITER.items())


print()
for s in ("central", "high"):
    print(f"=== costs, {s} token profile ===")
    # Writer bake-off, M0: 55 seeds split 2 ways (or 3 with Muse), plus cross-checks by every writer
    bake2 = writer_cost("GLM 5.2 (writer option)", 27.5, s) + writer_cost("MiniMax M3", 27.5, s)
    xchk = m.cost("GLM 5.2 (writer option)", "check", 55 * 2.33 * 1.5, s) + m.cost(
        "MiniMax M3", "check", 55 * 2.33 * 1.5, s
    )
    print(
        f"  bake-off API (2 writers, all-writer cross-checks): ${bake2 + xchk:.2f} = PHP {PHP * (bake2 + xchk):.0f}"
    )
    muse_h = g4h(
        [("stage_a", 18 * 1.5), ("stage_b", 36 * 1.5), ("check", 55 * 2.33 * 1.5)], s, loads=1
    )
    print(f"  adding Muse Glimmer as a third writer: ~{muse_h:.2f} G4-h (one Colab session)")
    # Full-scale writers (400 seeds + regenerations), half each, cross-checked by the other writer
    full = writer_cost("GLM 5.2 (writer option)", 200, s) + writer_cost("MiniMax M3", 200, s)
    print(f"  full-scale writers (400 seeds, half each): ${full:.2f} = PHP {PHP * full:.0f}")
    # M0.1: Gemma C1-C5 (110 q) + rerun C2 + Gemma thinking-off C2 + SEA-LION & Qwen C2 (both modes)
    ans = 5 * 110 + 110 + 110 + 4 * 110
    m01 = g4h([("answer", ans), ("aux", 0.35 * ans)], s, loads=3)
    jud = g4h([("judge", 2 * ans)], s, loads=2)
    print(
        f"  M0.1 generation ~{m01:.2f} G4-h; two provisional local judges ~{jud:.2f} G4-h; answers {ans}"
    )
    # P4.3: 6 local arms x 120 dev questions under R1 + Gemini reference
    arms = 6 * 120
    p43 = g4h([("answer", arms)], s, loads=3)
    gem = m.cost("Gemini 3.8 Flash 2027", "answer", 120, s)
    print(
        f"  P4.3 local arms ~{p43:.2f} G4-h; Gemini 3.8 Flash reference ${gem:.2f} = PHP {PHP * gem:.0f}"
    )
    # P4.4: 3 judges on all 840 pilot answers (2 local, 1 hosted)
    p44l = g4h([("judge", 2 * 840)], s, loads=2)
    p44h = m.cost("DeepSeek V4 Pro", "judge", 840, s)
    print(
        f"  P4.4 local judges ~{p44l:.2f} G4-h; DeepSeek V4 Pro ${p44h:.2f} = PHP {PHP * p44h:.0f}"
    )
    # Relevance check: 3 labelers x 200 pairs
    rel = m.cost("DeepSeek V4 Pro", "relevance", 200, s)
    relh = g4h([("relevance", 400)], s)
    print(f"  relevance check: hosted ${rel:.2f}; local ~{relh:.2f} G4-h")
    # Test: per 50 seeds, 3 pipelines x 8 conditions x 100 questions
    a50 = 3 * 8 * 100
    t50 = g4h([("answer", a50), ("aux", 0.35 * a50), ("judge", 2 * a50), ("support", 3 * a50)], s)
    t50h = m.cost("DeepSeek V4 Pro", "judge", a50, s)
    print(
        f"  each extra 50 test seeds: ~{t50:.2f} G4-h; hosted judge (if kept) ${t50h:.2f} = PHP {PHP * t50h:.0f}"
    )
    # Rerun 25% of test seeds, main pipeline, 8 conditions
    for seeds in (150, 200):
        rr = int(0.25 * seeds) * 2 * 8
        print(
            f"  rerun 25% of {seeds} seeds (main, C0-C7): {rr} answers, ~{g4h([('answer', rr), ('aux', 0.35 * rr), ('judge', 2 * rr)], s):.2f} G4-h"
        )
    # Hosted judge for the whole study (O1 keeps it)
    n_corr = 120 + 1440 + 720 + 3 * 8 * 400
    n_fr = 2 * int(0.25 * 3 * 8 * 400)
    hj = m.cost("DeepSeek V4 Pro", "judge", n_corr + n_fr, s)
    print(f"  hosted judge, whole study (200 test seeds): ${hj:.0f} = PHP {PHP * hj:,.0f}")
