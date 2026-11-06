"""Rough API cost model for the LexRoute-PH study (all of M0 + full scale).

Every number is an assumption stated here; change one and rerun.
Prices: USD per 1M tokens (input, output), read 2026-11-06. Thinking tokens are billed as output.
"""

PRICES = {  # (input, output, source)
    "Claude Sonnet 5.5": (2.00, 10.00, "Anthropic, official"),
    "GPT-6.1 Sol": (2.00, 10.00, "OpenAI, official"),
    "GPT-6 Luna": (0.10, 0.50, "OpenAI, official"),
    "DeepSeek V4 Pro": (1.42, 2.83, "OpenRouter, Alibaba Cloud host (range 0.90-1.91 / 1.50-3.83)"),
    "Qwen 3.5 397B": (0.39, 2.34, "OpenRouter, Alibaba Cloud host (range up to 0.75 / 4.50)"),
    "Gemma 4 31B (hosted)": (0.15, 0.40, "OpenRouter, typical host"),
    "GLM 5.2 (writer option)": (1.40, 4.40, "Z.ai, official"),
}

# Tokens per call: (input, visible output, thinking). "central" and "high" scenarios.
CALLS = {
    "central": {
        "answer": (2500, 400, 1000),
        "aux": (400, 150, 400),  # R2 rewrite or R3 decompose
        "stage_a": (2000, 400, 1000),
        "stage_b": (400, 80, 500),
        "check": (1800, 200, 800),
        "judge": (3500, 300, 1000),
        "support": (800, 50, 300),
    },
    "high": {
        "answer": (3000, 700, 3000),
        "aux": (500, 200, 1000),
        "stage_a": (2500, 500, 2500),
        "stage_b": (500, 120, 1500),
        "check": (2200, 250, 2000),
        "judge": (4000, 400, 2500),
        "support": (1000, 80, 800),
    },
}

# Workload (counts of calls), from the runbooks.
SEEDS_M0, SEEDS_FULL, REGEN = 55, 400, 1.5
WRITER = {  # per seed: stage A, 2 x stage B, answerability, necessity (2/3 of seeds x 2 units)
    "stage_a": 1,
    "stage_b": 2,
    "check": 1 + 2 / 3 * 2,
}
PILOT_ANSWERS = 100  # P4.3: R1 on ~50 dev seeds x 2 languages, per candidate
GEN_AFTER_PILOT = {  # winner only: (answers, aux calls)
    "M0.1 C1-C5, 110 questions": (550, 220),
    "P5.1 C2-C4 on train, 480 questions": (1440, 960),
    "Dev: abstention, tau, validity (C2-C7, 120 questions)": (720, 360),
    "P6.3 test C0-C7, 200 questions": (1600, 500),
}
JUDGE = {  # (judge calls, support calls)
    "P4.4 calibration: 120 answers x 5 candidates": (600, 0),
    "P5.1 correctness labels": (1440, 0),
    "Dev": (720, 0),
    "P7 test: correctness + faithfulness + relevance; support x3": (4800, 4800),
}


def cost(model, kind, n, scen):
    pin, pout, _ = PRICES[model]
    i, o, t = CALLS[scen][kind]
    return n * (i * pin + (o + t) * pout) / 1e6


def main():
    for scen in ("central", "high"):
        print(f"\n=== Scenario: {scen} ===")
        print("Generator candidates: pilot cost (100 answers) | rest of study if it wins")
        for m in PRICES:
            if "writer" in m:
                continue
            pilot = cost(m, "answer", PILOT_ANSWERS, scen)
            rest = sum(
                cost(m, "answer", a, scen) + cost(m, "aux", x, scen)
                for a, x in GEN_AFTER_PILOT.values()
            )
            print(f"  {m:24s} ${pilot:7.2f} | ${rest:8.2f}")
        for w in ("GLM 5.2 (writer option)", "Claude Sonnet 5.5"):
            n_seeds = (SEEDS_M0 + SEEDS_FULL) * REGEN
            c = sum(cost(w, k, n_seeds * per, scen) for k, per in WRITER.items())
            print(f"Question writer, {w}: ${c:.2f}  ({n_seeds:.0f} seed attempts)")
        for j in ("GPT-6.1 Sol", "Qwen 3.5 397B"):
            c = sum(
                cost(j, "judge", a, scen) + cost(j, "support", s, scen) for a, s in JUDGE.values()
            )
            print(f"Judge at {j} prices: ${c:.2f}")
        pilot_all = sum(
            cost(m, "answer", PILOT_ANSWERS, scen)
            for m in ("Claude Sonnet 5.5", "GPT-6.1 Sol", "DeepSeek V4 Pro", "Qwen 3.5 397B")
        )
        print(f"Pilot, all 4 API candidates together: ${pilot_all:.2f}")


if __name__ == "__main__":
    main()
