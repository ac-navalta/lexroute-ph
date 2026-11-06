# Model selection: working notes (2026-11-06)

**Status: decided 2026-11-06.** The method and the decision rules are now in `docs/Design.md`
(*How the models are chosen*), `docs/Evidence.md` and the runbooks. These files are the evidence
behind them. The final form (same day) has no selection pilots: the three generators are a
co-equal set. `method_numbers.py` still reproduces the power and cost numbers; its P4.3
"arms" and Gemini lines belong to the earlier plan.

Model cards and prices checked live on 2026-11-06: SEA-LION v4.5 (base Qwen3.6-27B, distilled from
Qwen3.5-397B, MIT); Muse Glimmer 30B (`meta-models/Muse-Glimmer-30B`, Apache 2.0, distilled from
Meta's Muse Spark, LLM-as-a-judge listed as an intended use; reasoning set by level, not switched
off); Gemma 4 31B and Qwen 3.6 27B (both Apache 2.0, recommend sampling at temperature 1.0 in
thinking mode, no thinking-token budget); DeepSeek V4 Pro $1.32 / $3.96 per 1M tokens at peak,
half off-peak; MiniMax M3 $0.30 / $1.20 ("permanent 50% off"); GLM 5.2 $1.40 / $4.40.

These notes back the planning of *which models play which role* (generator, regional pair,
question writer, judges) and *how the final choice is proven with our own pilots*. `NEXT-SESSION-PROMPT.md` started the
2026-11-06 planning session and is kept as its record.

## Files

| File | What it is |
| --- | --- |
| `NEXT-SESSION-PROMPT.md` | The prompt that starts the next planning session |
| `model_selection_evidence.md` | The 24-view tally and the quality-vs-price table, as printed by the scripts |
| `seahelm_tl_24views.json` | Raw rows of the SEA-HELM Filipino (TL) leaderboard, dated 2026-09-18, read 2026-11-06: every combination of model size (<10B, <200B, All) and the three include-filters (closed-weights, non-reasoning variants, quantized SEA-LION), with all models selected. 24 views, 24 to 113 models each |
| `seahelm_tl_open_2026-09-18.md` | The first read of the same leaderboard: open models only, all sizes |
| `tally.py` | Per view: the leader, the models statistically tied with it (95% CIs overlap), the top 5 |
| `pareto.py` | Cost per 1,000 answers and the frontier (models no other model is both better and cheaper than) |
| `cost_model.py` | The whole-study API cost model: every assumption (tokens per call, workload counts, prices) is a named number at the top |
| `redesign_cost.py` | Cost of the "findings-first" mixed design (200 test seeds, closed replication, judge panel) |
| `open_designs.py` | API dollars and G4-hours for the open designs O1, O2 and O1 plus a closed replication |
| `method_numbers.py` | The numbers in Design's *How the models are chosen*: power (with within-seed correlation), pilot margins of error, and the cost of each pilot. DeepSeek at its official peak price |

Run any script from this folder: `python tally.py` (the cost scripts need `PYTHONPATH=.` on some
shells, because they import `cost_model`).

## Caveats

- Scores are one snapshot (2026-09-18). The newest API versions (Claude Sonnet 5.5, GPT-6.1 Sol,
  GPT-6 Luna, Claude Haiku 5.5) are not in it.
- Prices were read on 2026-11-06. Official pages: OpenAI, Anthropic, Google, Z.ai. DeepSeek V4 Pro,
  Qwen 3.5 397B, MiniMax M3 and Gemma 4 31B (hosted) come from OpenRouter provider listings. The
  Gemini 3.1 Pro price came from a summary of the page and is unverified. Gemini 3.8 Flash doubles
  on 2027-01-01; the scripts use the 2027 price.
- The token profile per call (2,500 in; 400 visible + 1,000 thinking out per answer) is an
  assumption. M0.1 measures the real one.
- The power table assumes 15–25% discordant pairs; M0.1 measures the real rate.
- G4-hours assume batched vLLM (about 12,000 prefill and 1,800 output tokens per second).
- Colab compute-unit prices could not be read without signing in.
