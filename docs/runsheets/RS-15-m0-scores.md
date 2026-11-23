# RS-15: Score the M0 run (retrieval, citations, cost) and write the M0.2 readings (M0.2, laptop)

| | |
| --- | --- |
| **Step** | M0.2 steps 1 and 4, and three of the four M0.2 readings (*Retrieval*, *Cost*, *The rule router*); also the within-one-load check for Evidence, *vLLM context length*, and M0.1's decoding rule (MS4) |
| **Produces** | On the laptop, and copied to Drive's `lexroute-ph/scores/` (not committed: `scores/` is git-ignored): `scores/retrieval_m0.csv`, `scores/citations_m0.csv`, `scores/cost_m0.csv` and `scores/m0_readings_m0.md` |
| **Who** | Any member with the repository set up (`docs/Getting-started.md`) |
| **Time** | About 30–40 minutes: 5–15 to copy the logs from Drive, under 5 to score, 20 to check by eye. Estimates; record yours |
| **Cost** | None. No GPU, no internet after the copy, no model |
| **Written for** | `main` after the PR that adds this sheet is merged (`score --step`, `score cost` and `report m0` are new there) |
| **You need** | Drive's `lexroute-ph/runs/` folder (the M0.1 logs, ac-navalta/lexroute-ph#63, #64, #66); on the laptop, `data/questions_v0b.jsonl`, `data/questions_v0d.jsonl`, `data/statutes_v0c.jsonl` and `data/decisions_v0c.jsonl`, the same files the M0 run used |

## What this run does

The M0 run (M0.1) wrote one log per condition per model: 36 main runs and 6 C2 reruns, all
step `M0.1`. This sheet scores them on your laptop. **Retrieval:** did the search find each
question's gold articles, and how high? **Citations:** does each cited ID exist, is it in force,
and was it in the sources the model was given? **Cost:** seconds, model calls, searches and
tokens per question. Then it writes two M0.2 readings: Recall@5 and Recall@10 under C1 and C2 by
language and level, with how often an answer said the sources do not cover the question (it
starts `INSUFFICIENT:`); each condition's cost, with C3 and C4 as ratios to C2; the routes the
rule router (C5) chose, by language, band and level, and why; and whether C5's answers are
identical to the fixed route's answers from the same model load; and the decoding rule MS4:
how many answers loop or hit the token cap. Nothing is generated again:
every number comes from the logs.

The M0 gate (M0.3) reads these to decide whether retrieval is good enough to go on, or whether
the retrieval pilot (P4.2) comes first (Risk register, R2), and whether H2's cost claim is a test
or only a description (R4), and whether C5 says enough as a baseline. The repeat check tells
us whether Evidence's claim that greedy answers repeat within one load holds (it didn't for
Gemma's S0070, ac-navalta/lexroute-ph#64).

## Before you start

On the laptop, in the repository:

```powershell
git switch main
```

```powershell
git pull
```

```powershell
uv sync
```

**Expect** `git pull` to bring the merge with this sheet. Check the new command is there:

```powershell
uv run lexroute report m0 --dry-run
```

**Expect:**

```
would read runs/registry.csv, the M0.1 run logs and scores/*_m0.csv; write scores/m0_readings_m0.md
```

If you scored before, make sure `scores\retrieval_m0.csv`, `scores\citations_m0.csv` and
`scores\cost_m0.csv` don't exist yet: score files are never overwritten, so the command would stop.

## Steps

### 1. Copy the logs from Drive

Download Drive's `lexroute-ph/runs/` folder and put its files into the repository's `runs\`
folder (the `.jsonl` logs and the `.manifest.json` files; the registry too).

```powershell
git status --short runs
```

**Expect** no output. The registry on Drive and the one in git (ac-navalta/lexroute-ph#67) are
the same file, so copying it changes nothing. If `runs/registry.csv` shows as modified, stop: the
two copies differ (see *If something doesn't match*). The logs don't show up because git
ignores them.

### 2. Score retrieval

> **Predict first (Q1):** how many rows will `retrieval_m0.csv` have? (C0 searches nothing;
> v0b has 78 questions, v0d 38; three models; the six reruns are scored too.)

```powershell
uv run lexroute score retrieval --version m0 --step M0.1
```

**Expect** one line (run IDs shortened here):

```
wrote scores\retrieval_m0.csv: 2088 rows from 42 runs (C0_m0_20261122_eea62b5, C1_m0_20261122_eea62b5, …, C2_m0_20261122_eea62b5_13); sha256 …
```

`--step M0.1` keeps only the M0 run: the 2-question load check (`C2_m0_20261122_eea62b5`,
step `load-check`), RS-11's runs and RS-12 part 1 are left out. The command reads every log line
with the run-log schema, so it also proves every log is whole. A line that isn't stops it with
`line N: not a run-log line`.

### 3. Score citations

> **Predict first (Q2):** how many rows this time?

```powershell
uv run lexroute score citations --version m0 --step M0.1
```

**Expect:**

```
wrote scores\citations_m0.csv: 2436 rows from 42 runs (C0_m0_20261122_eea62b5, …); sha256 …
```

`n_supported` and `precision` stay blank: the support check needs the judge (later in M0.2).

### 4. Score cost

> **Predict first (Q3):** in the smoke run (RS-11, 10 questions) always-R3 took 25–69% more
> seconds per question than always-R1, with input tokens within 3%. What do you expect C4 ÷ C2
> to be here, per model?

```powershell
uv run lexroute score cost --version m0 --step M0.1
```

**Expect:**

```
wrote scores\cost_m0.csv: 2436 rows from 42 runs (C0_m0_20261122_eea62b5, …); sha256 …
```

One row per answer, C0 included. `gpu_seconds` is the question's seconds; `pesos` stays blank
until M0.3 sets a rate.

### 5. Write the readings

> **Predict first (Q4):** C1 and C2 each ran three times, once per model. Should a question's
> Recall@5 under C2 be the same for SEA-LION, Gemma and Qwen?

```powershell
uv run lexroute report m0
```

**Expect** the report on screen, and the same text in `scores\m0_readings_m0.md`. Its shape
(the numbers here are from the fake rehearsal, not yours):

```
# M0.2 readings (m0)

Rebuilt by `lexroute report m0 --version m0 --step M0.1` from `runs/registry.csv`, the run logs and the score files below. Design evidence, not thesis results.

- Main runs: 36 (sea-lion-v4.5-27b, gemma-4-31b, qwen-3.6-27b; questions v0b, v0d); reruns: 6 (not used in these tables)
- `scores/retrieval_m0.csv` sha256 …
- `scores/cost_m0.csv` sha256 …

## Retrieval

Gold statutes, in-scope questions, main runs only. One Recall@5 / Recall@10 pair per generator (sea-lion-v4.5-27b, gemma-4-31b, qwen-3.6-27b).

| cond | lang | level | n | sea-lion-v4.5-27b R@5 / R@10 | gemma-4-31b R@5 / R@10 | qwen-3.6-27b R@5 / R@10 |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | EN | L1 | 1 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| C1 | EN | L2 | 1 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| C1 | EN | L3 | 0 | – / – | – / – | – / – |
| C1 | EN | all | 2 | 0.50 / 0.50 | 0.50 / 0.50 | 0.50 / 0.50 |
… (16 rows: C1 and C2 × EN and FIL × L1, L2, L3, all)

Recall@5 over all in-scope questions, by condition:

| cond | n | sea-lion-v4.5-27b | gemma-4-31b | qwen-3.6-27b |
| --- | --- | --- | --- | --- |
| C1 | 4 | 0.50 | 0.50 | 0.50 |
… (C1 to C5)

**Identity check** (C1 and C2 search the question as written, so every generator must get the same scores):

- C1: 4 of 4 questions the same under all 3 generators
- C2: 4 of 4 questions the same under all 3 generators

## Answers that say the sources do not cover the question

Answers starting `INSUFFICIENT:`, main runs. In-scope: the share of in-scope questions; out-of-scope: how many of those questions (declining is right there).

| cond | sea-lion-v4.5-27b in-scope | gemma-4-31b in-scope | qwen-3.6-27b in-scope | sea-lion-v4.5-27b out-of-scope | gemma-4-31b out-of-scope | qwen-3.6-27b out-of-scope |
| --- | --- | --- | --- | --- | --- | --- |
| C0 | 0% (0/4) | 0% (0/4) | 0% (0/4) | 2/2 | 2/2 | 2/2 |
… (C0 to C5)

## Cost

Mean per question, main runs, every question (out-of-scope included). For C2, C3 and C4, `×` is the ratio of that mean to C2's. Seconds are the question's wall time (`total_ms`), one question at a time on one GPU.

| model | cond | n | seconds | calls | searches | tokens in | tokens out |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sea-lion-v4.5-27b | C0 | 116 | 12.3 | 1.00 | 0.00 | 265 | 355 |
…

C2 main runs against reruns, mean seconds (timing noise between two identical runs): sea-lion-v4.5-27b … / … · gemma-4-31b … / … · qwen-3.6-27b … / …

wrote scores/m0_readings_m0.md
```

**The cost table should say** what the run reports already showed (ac-navalta/lexroute-ph#63,
#64, #66). These values are computed from their summary lines, which are rounded to 0.1 s, so
seconds may differ by 0.1 and a ratio by 0.01. Calls and tokens must match exactly:

| model | cond | seconds | calls | tokens in | tokens out |
| --- | --- | --- | --- | --- | --- |
| sea-lion | C0 | 12.3 | 1.00 | 265 | 355 |
| sea-lion | C1 | 10.7 | 1.00 | 1,502 | 297 |
| sea-lion | C2 | 10.6 ×1.00 | 1.00 ×1.00 | 1,825 ×1.00 | 293 ×1.00 |
| sea-lion | C3 | 12.1 ×1.14 | 2.00 ×2.00 | 1,883 ×1.03 | 332 ×1.13 |
| sea-lion | C4 | 13.0 ×1.22 | 2.00 ×2.00 | 1,889 ×1.04 | 358 ×1.22 |
| sea-lion | C5 | 12.6 | 1.84 | 1,871 | 349 |
| gemma | C0 | 11.2 | 1.00 | 267 | 269 |
| gemma | C1 | 8.2 | 1.00 | 1,479 | 187 |
| gemma | C2 | 7.5 ×1.00 | 1.00 ×1.00 | 1,781 ×1.00 | 166 ×1.00 |
| gemma | C3 | 11.3 ×1.51 | 2.00 ×2.00 | 1,831 ×1.03 | 258 ×1.55 |
| gemma | C4 | 11.7 ×1.57 | 2.01 ×2.01 | 1,808 ×1.02 | 267 ×1.60 |
| gemma | C5 | 10.9 | 1.85 | 1,807 | 247 |
| qwen | C0 | 14.4 | 1.00 | 265 | 413 |
| qwen | C1 | 11.9 | 1.00 | 1,502 | 330 |
| qwen | C2 | 11.6 ×1.00 | 1.00 ×1.00 | 1,825 ×1.00 | 321 ×1.00 |
| qwen | C3 | 13.2 ×1.13 | 2.00 ×2.00 | 1,849 ×1.01 | 362 ×1.13 |
| qwen | C4 | 14.2 ×1.22 | 2.00 ×2.00 | 1,838 ×1.01 | 391 ×1.22 |
| qwen | C5 | 13.7 | 1.84 | 1,813 | 381 |

The rerun line should read about 10.6 / 10.6 (SEA-LION), 7.5 / 7.6 (Gemma) and 11.6 / 11.6 (Qwen).
Searches have no run-report value: C0 is 0.00, C1 1.00 and C2 2.00 (the keyword and meaning
lists); C3, C4 and C5 search more lists.

After the cost section come the last two (`…` are your numbers):

```
## The rule router (C5)

Routes as R1 / R2 / R3, main runs. Filipino questions by their seed's band; English has none.

| lang | band or level | sea-lion-v4.5-27b | gemma-4-31b | qwen-3.6-27b |
| --- | --- | --- | --- | --- |
| EN | – | … / 0 / … | … / 0 / … | … / 0 / … |
| FIL | low | … | … | … |
| FIL | mid | … | … | … |
| FIL | high | … / 0 / … | … / 0 / … | … / 0 / … |
| all | L1 | … | … | … |
| all | L2 | … | … | … |
| all | L3 | … | … | … |
| all | all | 18 / 10 / 88 | 18 / 10 / 88 | 18 / 10 / 88 |

- Same route under all 3 generators: 116 of 116 questions
- sea-lion-v4.5-27b: why R3: connectives only …, words only …, both …; the rule gives the logged route for 116 of 116; Filipino questions read as English: … of 58
- gemma-4-31b: (the same)
- qwen-3.6-27b: (the same)

## Do answers repeat within one load?

Each C5 answer against the answer of the fixed-route run it matches (R1 → C2, R2 → C3, R3 → C4), same model load. Same means identical text.

- sea-lion-v4.5-27b: … of 116 identical
- gemma-4-31b: … of 116 identical. **Differ:** v0d:S0070-EN (R1, from character …; same as C2's rerun: …); v0d:S0070-FIL (R2, from character …)
- qwen-3.6-27b: 116 of 116 identical
```

Last comes the decoding rule (MS4):

```
## Decoding (MS4)

An answer loops when a span of 20 words (split on white space, as written) occurs 3 or more times without overlapping; it hit the cap when its answer call ended at the token limit (`finish_reason` `length`). Main runs, every condition.

| model | answers | loop | cap | either |
| --- | --- | --- | --- | --- |
| sea-lion-v4.5-27b | 696 | … | 0 | …% (…/696) |
| gemma-4-31b | 696 | … | 0 | …% (…/696) |
| qwen-3.6-27b | 696 | … | 0 | …% (…/696) |

**Decision:** every generator ≤ 2%: keep temperature 0 (greedy)

For information only (decides nothing): answers repeating a 10-word span 3+ times: sea-lion-v4.5-27b …, gemma-4-31b …, qwen-3.6-27b …
```

If any answer loops, up to five per model are listed under the table with the repeated words;
read each one. More than 13 of a model's 696 (2%) changes the decision line to "switch to each
model card's sampling settings … and rerun". That is a finding to report before anything else.

The `all / all` row is the run reports' count: v0b R1 15, R2 7, R3 56 and v0d R1 3, R2 3,
R3 32 (ac-navalta/lexroute-ph#63, #64, #66).

The report is rebuilt each time it runs; running it again is harmless.

### 6. Copy the results to Drive

Copy `scores\retrieval_m0.csv`, `scores\citations_m0.csv`, `scores\cost_m0.csv` and
`scores\m0_readings_m0.md` into Drive's `lexroute-ph/scores/`.

## Checks

1. **Row counts** match steps 2–4: 2,088, 2,436 and 2,436, all from 42 runs.
2. **The identity check reads "N of N questions the same under all 3 generators"** for both
   C1 and C2, with no `**Differ:**`. N is the number of in-scope questions: 116 minus the
   out-of-scope questions (two per out-of-scope seed of `v0b`; `v0d` has none).
3. **The n column adds up:** for each condition and language, the L1, L2 and L3 rows add up
   to the `all` row, and EN `all` + FIL `all` = N.
4. **Out-of-scope rows are blank** in `retrieval_m0.csv`: open it in a spreadsheet, filter
   `question_id` to one out-of-scope seed (in `v0b`, e.g. S0024, voter registration; S0030,
   passport renewal), and see four empty metric cells on each of its rows.
5. **One question by hand:** in `retrieval_m0.csv`, filter `question_id` to `S0001-EN` and
   `condition` to `C2`. Expect six rows (one main run and one rerun per model, both on `v0b`),
   all with the same four numbers: C2 doesn't depend on the model or the load.
6. **The `INSUFFICIENT:` table:** every cell has a count. Out-of-scope answers should mostly
   decline (a model that answers a passport question from the Civil Code is a finding). Note the
   in-scope shares beside RS-11's 26–47% (10 questions).
7. **The cost table matches the run reports** (the table under step 5): calls and tokens
   exactly; seconds within 0.1; each n is 116.
8. **The rerun line:** for each model, C2's two mean seconds within a few tenths of a second.
   That difference is the timing noise; read C3 and C4's extra seconds against it.
9. **The router table:** the `all / all` row reads 18 / 10 / 88 for each model; the EN row
   and the FIL `high` row have 0 in the middle (R2 is only for mostly-Tagalog questions, ratio
   0.30 or less); "Same route under all 3 generators: 116 of 116"; and "the rule gives the
   logged route for 116 of 116" for each model.
10. **Why R3:** connectives only + words only + both = 88 for each model. Note which reason
    dominates: if it's words only, the 30-word line is why C5 so often picks R3.
11. **Repeats:** Qwen 116 of 116 identical (its token totals all matched). Gemma's list includes
    S0070-EN and S0070-FIL. It may name more: token totals can't see two answers of the same
    length that differ, and this check can. SEA-LION: note the count; #63 checked five pairs by
    token totals and all matched.
12. **Decoding:** each model has 696 answers (6 conditions × 116) and cap 0 (every run
    summary said "cut off at the cap: 0"). Read any listed looping answer: is it really the
    model saying the same thing again, or a list that legitimately repeats a long phrase (e.g.
    a disclaimer)? Say which in the report.

## If something doesn't match

Stop and report it, pasting what the screen showed:

- `runs/registry.csv` changed in step 1: the Drive copy and git differ. Don't commit; paste
  `git diff runs/registry.csv`.
- A command stops with `… not found` (a log is missing from the copy), `not a run-log line`,
  `is not done` or `no done runs with step M0.1`.
- A row count other than 2,088 or 2,436, or a run count other than 42.
- The router table's `all / all` row isn't 18 / 10 / 88, a model chose a different route
  from the others, an English or high-band question went to R2, or "the rule gives the logged
  route" is under 116 of 116 (`**differ:**` names the questions).
- **The decision line says "switch … and rerun"**, or a cap count above 0.
- A cost-table call or token mean that differs from the table under step 5 (the score file and
  the run's own summary read the same fields, so they must agree).
- **The identity check shows `**Differ:**`.** This would mean C1 or C2 searched differently for
  different models, which the code should never do. Report the question IDs it names.
- `scores\retrieval_m0.csv exists; scores are never overwritten`: an earlier try is there. Move
  it aside (don't delete it) and say so in the report.

## Report

Open a *Run report* (Issues → New issue → Run report) with:

- The commit you ran (`git log --oneline -1`).
- The four screen outputs (steps 2–5); the whole report from step 5 is fine.
- The twelve checks, each passed or not.
- Your answers to Q1–Q4, and anything that surprised you, especially any Recall@5 under C1 or
  C2 that looks very low for one language or level.
- **For the Evidence fix:** the whole *Do answers repeat within one load?* section, as printed.
- **For M0.1's decoding setting:** the *Decoding (MS4)* section, as printed, and your reading of
  any looping answer it lists.

## Answers

<details>
<summary>Q1–Q4</summary>

- **Q1: 2,088.** C1–C5 have retrieval rows; C0 has none. Main runs: 5 conditions × 3 models ×
  116 questions = 1,740. The six C2 reruns add 3 × 116 = 348.
- **Q2: 2,436.** Citations are checked for C0 as well: 6 × 3 × 116 = 2,088, plus the 348 rerun
  answers.
- **Q3: about 1.2 for SEA-LION and Qwen, about 1.6 for Gemma** (from the run reports: the table
  under step 5). It is the smoke run's range again: twice the model calls, input tokens within
  4%, and the extra seconds are mostly the helper call. Gemma's ratio is larger because its
  answers are short (166 tokens under C2), so one helper call is a bigger share of its time.
- **Q4: Yes, exactly the same.** C1 searches the meaning index with the question as written,
  and C2 adds the keyword index on the same question. Neither asks the model anything before
  searching, so the model can't change what they find. C3 and C4 can differ by model, because
  the model writes their search text (the rewrite, the sub-questions). C5 takes whichever route
  the rule router picks, so it can differ only where it picks R2 or R3.

</details>
