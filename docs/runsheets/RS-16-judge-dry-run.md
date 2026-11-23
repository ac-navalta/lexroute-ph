# RS-16: The judge dry run, people's half: draw the 40 answers, grade them, read back κ (M0.2, laptop)

| | |
| --- | --- |
| **Step** | M0.2 step 2 (Judge dry run), the members' half; Muse's half comes with the judge |
| **Produces** | `data/grading_m0.csv` (the blind sheet) and `data/grading_m0_key.csv` (the private key); the members' copies `data/grading_m0_<initials>.csv` and the settled copy `data/grading_m0_settled.csv`; the *Judge dry run: the members* section of `scores/m0_readings_m0.md`. All on the laptop and Drive, none in git |
| **Who** | The pipeline lead (steps 1, 3, 5); two members grade (RG-06); the third settles what they can't agree on |
| **Time** | 10 minutes to draw; about 2 hours of grading per member (RG-06); 20–30 minutes to settle; 5 minutes to read back |
| **Cost** | None. No GPU, no model |
| **Written for** | `main` after the PR that adds this sheet is merged (`sample grading --split m0` is new there) |
| **You need** | RS-15 done on this laptop: the M0.1 logs in `runs\` and `data\questions_v0b.jsonl`, `data\questions_v0d.jsonl` |

## What this run does

It draws 40 answers from the M0 run: 10 in-scope seeds (4 L1, 3 L2, 3 L3), each in English and
Filipino, answered by C1 (dense search only) and C5 (the rule router), with the three models
taking turns by seed. The sheet names no system, model or seed, and the answers are shuffled; a
separate key says which is which. Two members grade the same 40 with the rubric (RG-06), and
`report m0` reads their copies back: each one's share correct and minutes per answer, their
agreement as Cohen's κ (overall, English, Filipino, with a 95% interval), and the answers to
settle. Later, Muse Glimmer 30B grades the same 40 and is compared with the settled grade.

## Steps

### 1. Draw the sample (pipeline lead)

**Done on 2026-11-23** (by Claude Code at the user's request, from the real M0.1 logs): the sheet is in Drive's `lexroute-ph/data/grading_m0.csv`, and the key is in a separate, unshared Drive folder, `lexroute-ph-private/grading_m0_key.csv`. Don't draw again (the command refuses anyway); start at step 2. For step 3, copy the key from `lexroute-ph-private` into the laptop's `data\` folder, never into the shared `lexroute-ph/data/`.

> **Predict first (Q1):** how many answers will come from SEA-LION, Gemma and Qwen?

```powershell
uv run lexroute sample grading --split m0 --version m0 --dry-run
```

**Expect:**

```
would read runs/registry.csv and the M0.1 logs of C1, C5; write data/grading_m0.csv and data/grading_m0_key.csv
```

```powershell
uv run lexroute sample grading --split m0 --version m0
```

**Expect:**

```
wrote data/grading_m0.csv: 40 answers from 10 seeds (sea-lion-v4.5-27b 4, gemma-4-31b 3, qwen-3.6-27b 3 seeds; conditions C1, C5); sha256 …
wrote data/grading_m0_key.csv: the private key (only the pipeline lead opens it)
```

The draw uses the project seed, so it is the same draw every time; it is written once and never
overwritten (a second try stops with `drawn once`).

**Look at the sheet** (open `data\grading_m0.csv` in Excel): 40 rows; the header

```
answer_id,question,answer,reference,point_1,point_2,point_3,point_4,grade_1,grade_2,grade_3,grade_4,legally_wrong,minutes,grader,notes
```

and nothing in any row but the answer text that names C1, C5, a model or a seed ID. The grade,
`legally_wrong`, `minutes` and `grader` columns are empty.

### 2. Hand out the sheet (pipeline lead)

Copy `data\grading_m0.csv` (**not** the key) to Drive's `lexroute-ph/data/`. Send the two graders
RG-06 and the file. Each grader saves their own copy as `grading_m0_<initials>.csv` and grades it
alone.

### 3. Read the grades back (pipeline lead)

> **Predict first (Q2):** do you expect κ to be higher on English or on Filipino answers, and
> why?

When both copies are on Drive, put them in the laptop's `data\` folder, then:

```powershell
uv run lexroute report m0
```

**Expect** the other readings as in RS-15, then a new section. Its shape (fake rehearsal
numbers, not yours):

```
## Judge dry run: the members

Correct = every point covered and nothing legally wrong.

| member | graded | correct | minutes per answer |
| --- | --- | --- | --- |
| acn | 40 | 55% (22/40) | 3.0 |
| jdc | 40 | 55% (22/40) | 2.5 |

**acn and jdc:** agree on correct/incorrect for 36 of 40

| answers | κ | 95% interval | resamples left out |
| --- | --- | --- | --- |
| all | 0.80 | 0.54 to 1.00 | 0 |
| EN | 0.89 | 0.58 to 1.00 | 9 |
| FIL | 0.70 | 0.29 to 1.00 | 0 |

- To settle (4): 731c94, 751b4c, 89be9c, 8eb514
- Agree on correct but differ in a point grade or legally_wrong: 0

No settled copy yet (`data/grading_m0_settled.csv`).
```

If a copy isn't filled in correctly, the command stops and names the rows, e.g.
`row 7 (a1b2c3): grade_2 must be covered, partial or missing`. Send the row list back to that
grader to fix.

### 4. Settle (the two graders, with the third if needed)

Give the graders the *To settle* list. They agree a grade for each, and save the settled copy as
`grading_m0_settled.csv` (RG-06, *Record*). Put it in `data\`.

### 5. Read back again (pipeline lead)

```powershell
uv run lexroute report m0
```

**Expect** the same section, ending with

```
**Settled copy:** 40 answers, correct …% (…/40)
```

Copy all four grading files and `scores\m0_readings_m0.md` to Drive. Keep the key off any shared
folder that the graders use.

## Checks

1. **The draw:** 40 answers from 10 seeds, 4 / 3 / 3 by model; the sheet names no system or
   model.
2. **Both copies read** without a refusal, each with 40 graded.
3. **κ has an interval.** With 40 answers it will be wide (the fake one above spans 0.54 to
   1.00). That width is the point: it shows how much 40 answers can tell. A κ under about 0.6
   means the rubric or RG-06 needs work before the students use it at P4.4.
4. **Minutes per answer** are plausible (1–6). They go into M0.3's human-hours budget.
5. **The settled copy** reads, with 40 answers.

## If something doesn't match

Stop and report it, pasting what the screen showed:

- Step 1 prints other than 40 answers from 10 seeds, or stops with `only N L… seeds have every
  answer`.
- Any cell other than the answer names C1, C5, a model or a seed ID (the sheet isn't blind).
- `report m0` refuses a copy and the grader is sure it is filled in correctly.

## Report

Open a *Run report* with: the commit (`git log --oneline -1`); step 1's two lines; the whole
*Judge dry run: the members* section after step 5; the five checks; your answers to Q1–Q2; and
each grader's Review report number.

## Answers

<details>
<summary>Q1–Q2</summary>

- **Q1: SEA-LION 16, Gemma 12, Qwen 12.** The models take turns by seed in the order they ran
  (SEA-LION, Gemma, Qwen), so 10 seeds give 4 / 3 / 3, and each seed gives 4 answers (English and
  Filipino, under C1 and C5).
- **Q2: no fixed answer.** Graders often agree less on Filipino or Taglish answers (vaguer
  wording, words a grader reads differently), which is why P4.4 has a separate Filipino bar for
  the judge (κ ≥ 0.60). With 20 answers per language the two intervals will overlap a lot, so a
  difference here is a hint, not a finding.

</details>
