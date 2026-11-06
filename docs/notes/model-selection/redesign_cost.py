"""Cost of the redesigned study (findings-first). USD; same token profiles as cost_model.py."""

import cost_model as m

m.PRICES.update(
    {
        "Opus 4.8": (5, 25, "Anthropic official"),
        "GPT 5.6 Sol": (4, 20, "OpenAI official"),
        "Gemini 3.8 Flash 2027": (1.5, 7.5, "Google official, 2027"),
        "LOCAL": (0, 0, "G4"),
    }
)
m.CALLS["central"]["relevance"] = (900, 50, 300)
m.CALLS["high"]["relevance"] = (1100, 80, 800)
SEEDS = 55 + 240 + 60 + 200  # M0 + train + dev + test(200)
TEST_Q = 400  # 200 seeds x 2 languages


def writer(model, share, s):
    return sum(m.cost(model, k, SEEDS * m.REGEN * share * p, s) for k, p in m.WRITER.items())


def gen(model, answers, aux, s):
    return m.cost(model, "answer", answers, s) + m.cost(model, "aux", aux, s)


JURY = ["Qwen 3.5 397B", "DeepSeek V4 Pro", "LOCAL"]  # three families, majority vote on correctness
ONE = "Qwen 3.5 397B"  # faithfulness, relevance, citation support, pooling
main_test, repl_test = 8 * TEST_Q, 4 * TEST_Q  # C0-C7 main; C1, C2, C6, C7 replication
for s in ("central", "high"):
    parts = {
        "writers (half Opus 4.8, half GLM 5.2)": writer("Opus 4.8", 0.5, s)
        + writer("GLM 5.2 (writer option)", 0.5, s),
        "pilot (Sol, Gemini 3.8 Flash; Gemma local)": gen("GPT 5.6 Sol", 100, 0, s)
        + gen("Gemini 3.8 Flash 2027", 100, 0, s),
        "main pipeline, Gemma 4 31B (local)": 0.0,
        "replication pipeline, GPT 5.6 Sol (test: C1, C2, C6, C7)": gen(
            "GPT 5.6 Sol", repl_test, 600, s
        ),
        "correctness jury x3 (calibration, train labels, dev, test, replication)": sum(
            m.cost(j, "judge", 120 + 1440 + 720 + main_test + repl_test, s) for j in JURY
        ),
        "faithfulness + relevance (one judge, test + replication)": m.cost(
            ONE, "judge", 2 * (main_test + repl_test), s
        ),
        "citation support (x3 per test answer)": m.cost(
            ONE, "support", 3 * (main_test + repl_test), s
        ),
        "LLM relevance labels for pooling (25 units x 400 questions)": m.cost(
            ONE, "relevance", 25 * TEST_Q, s
        ),
    }
    print(f"\n{s}: total ${sum(parts.values()):.0f}")
    for k, v in parts.items():
        print(f"   {k:70s} ${v:7.2f}")
