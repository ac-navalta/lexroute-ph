"""Open-model designs vs the mixed design. API dollars + rough G4-hours (batched vLLM)."""

import cost_model as m

m.PRICES.update(
    {
        "MiniMax M3": (0.30, 1.20, ""),
        "GPT 5.6 Sol": (4, 20, ""),
        "Sonnet 5": (2, 10, ""),
        "LOCAL": (0, 0, ""),
    }
)
m.CALLS["central"]["relevance"] = (900, 50, 300)
m.CALLS["high"]["relevance"] = (1100, 80, 800)
SEEDS, TQ = 555, 400


def writer(x, share, s):
    return sum(m.cost(x, k, SEEDS * m.REGEN * share * p, s) for k, p in m.WRITER.items())


def tokens(kind, n, s):
    i, o, t = m.CALLS[s][kind]
    return n * i, n * (o + t)


# Workload (calls)
main_answers = 550 + 1440 + 720 + 8 * TQ  # M0 + train + dev + test C0-C7 (Gemma)
arm_answers = 8 * TQ  # each regional arm: test C0-C7
aux = 0.35  # rewrite/decompose calls per answer
n_corr = 120 + 1440 + 720 + 3 * 8 * TQ  # calibration + train + dev + 3 pipelines on test
n_fr = 2 * int(0.25 * 3 * 8 * TQ)  # faithfulness + relevance on a 25% sample
n_sup = 3 * 3 * 8 * TQ  # citation support, 3 per test answer
n_rel = 30 * TQ  # pooled relevance labels


def gpu_hours(calls_by_kind, s, prefill=12000, decode=1800):
    tin = sum(tokens(k, n, s)[0] for k, n in calls_by_kind)
    tout = sum(tokens(k, n, s)[1] for k, n in calls_by_kind)
    return tin / prefill / 3600 + tout / decode / 3600


designs = {
    "O1 Open (local pipelines; hosted open writers + one hosted open judge)": dict(
        api=lambda s: (
            writer("GLM 5.2 (writer option)", 0.5, s)
            + writer("MiniMax M3", 0.5, s)
            + m.cost("DeepSeek V4 Pro", "judge", n_corr, s)
            + m.cost("DeepSeek V4 Pro", "judge", n_fr, s)
        ),
        local=lambda s: [
            ("answer", main_answers + 2 * arm_answers),
            ("aux", aux * (main_answers + 2 * arm_answers)),
            ("judge", 2 * n_corr),
            ("support", n_sup),
            ("relevance", n_rel),
        ],
    ),
    "O2 Fully local (everything on the G4)": dict(
        api=lambda s: 0.0,
        local=lambda s: [
            ("answer", main_answers + 2 * arm_answers),
            ("aux", aux * (main_answers + 2 * arm_answers)),
            ("stage_a", SEEDS * m.REGEN),
            ("stage_b", 2 * SEEDS * m.REGEN),
            ("check", 2.33 * SEEDS * m.REGEN),
            ("judge", 3 * n_corr + n_fr),
            ("support", n_sup),
            ("relevance", n_rel),
        ],
    ),
    "O1 + closed frontier replication (GPT 5.6 Sol, test C1/C2/C6/C7)": dict(
        api=lambda s: (
            writer("GLM 5.2 (writer option)", 0.5, s)
            + writer("MiniMax M3", 0.5, s)
            + m.cost("DeepSeek V4 Pro", "judge", n_corr + 4 * TQ, s)
            + m.cost("DeepSeek V4 Pro", "judge", n_fr, s)
            + m.cost("GPT 5.6 Sol", "answer", 4 * TQ, s)
            + m.cost("GPT 5.6 Sol", "aux", 600, s)
        ),
        local=lambda s: [
            ("answer", main_answers + 2 * arm_answers),
            ("aux", aux * (main_answers + 2 * arm_answers)),
            ("judge", 2 * (n_corr + 4 * TQ)),
            ("support", n_sup + 3 * 4 * TQ),
            ("relevance", n_rel),
        ],
    ),
}
for name, dsg in designs.items():
    c, h = dsg["api"]("central"), dsg["api"]("high")
    gc, gh = gpu_hours(dsg["local"]("central"), "central"), gpu_hours(dsg["local"]("high"), "high")
    print(
        f"{name}\n   API ${c:6.0f} central / ${h:6.0f} high;  "
        f"G4 compute ~{gc:4.1f} h central / {gh:4.1f} h high (+ ~0.25 h per model load)"
    )
