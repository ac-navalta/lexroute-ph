# Model selection: working notes (2026-11-06)

**Status: working notes, not decisions.** Nothing here changes the spec. The method and the decision
rules go into `docs/Design.md`, `docs/Evidence.md` and the runbooks only after the user approves them.

These notes back the planning of *which models play which role* (generator, regional pair,
question writer, judges) and *how the final choice is proven with our own pilots*. The next session
starts from `NEXT-SESSION-PROMPT.md`.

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
