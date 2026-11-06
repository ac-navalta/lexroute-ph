# Prompt for the next session: methodology for choosing the model setup

Copy everything below the line into a new Claude Code session on `ac-navalta/lexroute-ph`.

---

I'm Cedric, the student who leads the LexRoute-PH thesis. We work under the "Working agreement" in
CLAUDE.md: you build and iterate; I make decisions, do the real runs from run sheets, and review
outputs. Explain things in plain words. I want to understand and defend every result.

## What this session is for

Finish planning the **methodology for choosing the model setup**: which models play which role
(answering pipelines, a regional comparison, question writers, judges), and **how our own
experiments prove the final choice**. No code yet. End with a short plan for a spec PR that I approve.

## Read first

1. `CLAUDE.md`, `docs/PROGRESS.md` (the v0c section and "Session 4: questions").
2. `docs/Design.md` (hypotheses H1–H5, *Who scores the answers*, *Question set and gold labels*),
   `docs/Evidence.md` (the *Generation and judging* rows), and P2, P4.3–P4.5, P6.1 in
   `docs/Runbook-Full-scale.md` and `docs/Runbook-M0.md`.
3. `docs/notes/model-selection/` (the README first): the leaderboard snapshot, tally, price
   frontier, cost model and design costs from the last session. They are working notes, not decisions.

## Where the last session got to (2026-11-06)

**Evidence gathered**
- FilBench (Miranda et al., 2025) and Batayan (Montalan et al., 2025) give the selection *axes*:
  open vs closed, general vs regional, size. Their models are 2024–25 and superseded.
- The current numbers come from the SEA-HELM Filipino leaderboard (Batayan's home), snapshot dated
  2026-09-18, read in all 24 combinations of size filter and include-filters (113 models, 16 of them
  closed).
- **Gemma 4 31B** (open, fits the Colab G4) is tied with #1 (95% CIs overlap) in all 16 views where
  it appears, and is on the price frontier. Only Gemini 3.8 Flash, Gemini 3.1 Pro Preview and GPT 6
  Astra score higher; all three are tied with it and cost 15–100× more.
- **SEA-LION v4.5 is fine-tuned from Qwen3.6-27B** (official model card, MIT). TL with thinking on:
  75.16 vs base 75.23; with thinking off: 73.28 vs 67.43. That makes a clean matched pair for a
  regional finding.
- Quantized SEA-LION variants lose 0.2–0.9 points (inside the CI). Turning thinking off costs 1.3
  (Gemma 4 31B) to 7.8 (Qwen 3.6 27B) points.
- **Power:** with the planned 100 test seeds, H1 can only detect differences of about 8–11
  correctness points, and Filipino-only tests (H3/H4) 12–15. 200 seeds: 6–8 and 8–11. This assumes
  15–25% discordant pairs.

**The setup I leaned towards ("O1, open"), not yet approved**
- Main pipeline: Gemma 4 31B, thinking on, on the G4, for all conditions and splits.
- Regional pair on the test split: SEA-LION v4.5 and its base Qwen 3.6 27B, both on the G4. It also
  replicates H1–H4 in a second family.
- Question writers: GLM 5.2 and MiniMax M3 (hosted, open weights), half the seeds each.
- Judges, majority of 3: Muse Glimmer 30B and gpt-oss-120b (on the G4), plus DeepSeek V4 Pro
  (hosted). Checked against human grades; PPI correction. Pre-registered rule: drop the hosted judge
  if the local ones clear the agreement bar.
- No model family plays two roles. A fine-tune counts as its base's family; shared instruction data
  also counts.
- 200 test seeds; rerun 25% of test to measure run-to-run variation; humans grade 10% of answers;
  the lawyer signs off a sample.
- About US$160 API (about $20 if the hosted judge is dropped); about 14–28 G4-hours.
- Alternatives costed: O1-L (all judges local, about $20), O2 (fully local, $0, but weaker writer
  and judges), M1 (mixed with a closed GPT 5.6 Sol replication, about $225). The closed replication
  and a thinking-off arm are optional add-ons; my advisor recommended skipping both and listing the
  frontier question as a limitation.

**My latest steer (the most important part)**
I want **our own experiments and numbers** to back each decision, not only the leaderboard. The
proposal on the table is a **two-stage method**: the leaderboard narrows the candidates; our pilots
decide, each with a decision rule written down before it runs:
- **Writer bake-off in M0 P2:** split the ~50 M0 seeds across GLM 5.2, MiniMax M3, and Muse Glimmer
  (G4). Measure check pass rates, regenerations, blind naturalness and pair-equivalence ratings, and
  cost per accepted seed. Seeds from a losing writer are regenerated before they join train.
- **M0.1:** run the local candidates and one rerun, to measure real discordance (redo the power
  table), run-to-run flips and real tokens per question (redo the budget).
- **P4.3** (dev): Gemma 4 31B, SEA-LION v4.5 and Qwen 3.6 27B, each in both thinking modes, plus
  one hosted check. Rule: the cheapest model within the margin of the best; ties go to local.
- **P4.4** (dev): about 120 human-graded answers; judges and the panel scored by agreement (κ).
  Rule: the cheapest judge or panel that clears the bar.
- A small check of model relevance labels against about 200 student labels.
- Pilots never touch the test split; M0 numbers are design evidence, never thesis results.

## What I want from this session

1. Check the two-stage method and tighten it. For each decision: the candidates, the pilot, the
   numbers, the rule (with thresholds I can approve), when it runs, and its cost in pesos and in
   human hours. Present choices in our decision format (question, options, what each changes in the
   thesis, recommendation and why).
2. Settle the open questions: O1 vs O1-L vs O2; the closed replication (yes or no); the thinking-off
   arm; test size (150 vs 200, after M0 numbers); whether to add a small set of real questions
   (needs ethics clearance); the exact definition of "model family".
3. Note what this does to Session 4 (P2 code). For example, the `questions` commands need a writer
   setting per seed, and the review guide needs a blind rating sheet.
4. Draft the spec PR plan: which files change (Design, Evidence, Build-specs, both runbooks,
   CONVENTIONS), and what each change says. Write nothing until I say go.

## Things to know

- Still open from the Session 4 brief (separate from this): D1 (Code books for M0 seeds), D3
  (fallback decisions), D4 (the code-switch counter needs a frequency-comparison rule; wordfreq's
  Filipino list contains many English words), and D5–D9.
- Unverified facts, to check before relying on them: Muse Glimmer 30B's licence and where to
  download it; the Gemini 3.1 Pro price; the DeepSeek and Qwen prices (from OpenRouter, not the
  official pages); whether "Qwen 3.8 Flash Next" is OpenRouter's `qwen3.8-flash`; whether GPT 5.6
  Sol's $4/$20 price is a promotion; Colab compute-unit prices. Citations from memory to verify:
  Verga et al. (2024), Thomas et al. (2024), Upadhyay et al. (2024), the SEA-HELM paper
  (arXiv 2502.14301), Connor (1987).
- Ask me before any live web reading, API call or model download in this session.
- You can't push git tags; give me the commands instead. GitHub calls sometimes time out: check
  whether the thing was created before retrying.
- My laptop is Windows. The repo is at `C:\Users\My PC\Thesis\lexroute-ph` (the path has a space,
  so quote it).
