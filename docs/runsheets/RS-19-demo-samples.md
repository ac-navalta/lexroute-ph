# RS-19: The demo's built-in samples: draw them once, then rehearse them on the demo page

| | |
| --- | --- |
| **Step** | Demo (no runbook step); for the defence. Build specs: demo, *Built-in samples* |
| **Produces** | `data/demo_samples_m0.jsonl`: up to 12 stored M0 answers, each under C1 and C5, with every score. On the laptop and Drive, never in git |
| **Who** | The pipeline lead (step 1 on the laptop); any member with Colab for the rehearsal (step 3) |
| **Time** | 5 minutes to draw. The rehearsal is about 20 minutes, most of it the model loading |
| **Cost** | Step 1: none (no GPU, no model). Step 3: a Colab GPU session, as in RS-14 |
| **Written for** | `main` after the PR that adds this sheet is merged (`sample demo` and `demo --samples` are new there) |
| **You need** | On the laptop, RS-15 done (`scores\retrieval_m0.csv`, `scores\citations_m0.csv`, `scores\cost_m0.csv`, the M0.1 logs in `runs\`, the corpus and questions in `data\`) and RS-17 done (the judge's `scores\answers_m0.csv` and `scores\judge_calls_m0.jsonl` copied back from the cloud). RS-16's settled copy is optional: with it, the samples from the dry run's 40 answers also show the members' grade |

## What this run does

The defence shows every metric on a few built-in samples, and the panel may also type its own
questions (user, 2026-11-29). This sheet draws those samples **by rule, not by hand**:

- the cells are C5's route (R1, R2, R3) × the question's language, and each cell gets 2 questions;
- the questions come from every in-scope M0 question whose seed has both answers graded by the judge under C1 and C5;
- the pool is shuffled with the project seed (2026);
- every grade is kept, right or wrong.

Each sample keeps everything:

- the stored answer;
- its route and sources;
- recall at 5 and at 10;
- each citation's check;
- each answer point with the judge's verdict;
- legally wrong;
- the judge's grade, and the members' grade where there is one;
- the tokens used.

The file is written once and never overwritten. On the demo page the samples are buttons. One
opens at once, from the file; *Run again live* asks the same question again on the GPU and says
whether the new answer is the same as the stored one.

## Steps

### 1. Draw the samples (laptop)

> **Predict first (Q1):** how many samples will the *R2 · English* cell get, and why?

```powershell
uv run lexroute sample demo --version m0 --step M0.1 --model gemma-4-31b --dry-run
```

**Expect:**

```
would read runs/registry.csv, the M0.1 logs of C1, C5 and the m0 score files; write data/demo_samples_m0.jsonl
```

```powershell
uv run lexroute sample demo --version m0 --step M0.1 --model gemma-4-31b
```

**Expect** two lines of this shape. The counts here are from the rehearsal on fake data, not yours:

```
wrote data/demo_samples_m0.jsonl: 6 samples (R1 · English 2, R1 · Filipino 0, R2 · English 0, R2 · Filipino 2, R3 · English 1, R3 · Filipino 1) from gemma-4-31b, conditions C1, C5; sha256 837b1ee9…
cells with too few questions: R1 · Filipino 0 of 2; R2 · English 0 of 2; R3 · English 1 of 2; R3 · Filipino 1 of 2
```

With the M0 data, expect up to 12 samples, and *R2 · English 0 of 2* on the second line (Q1).

Why `--model gemma-4-31b`: the demo notebook runs Gemma, and *Run again live* is offered only
when the demo runs the model the sample came from. Without `--model`, the command takes the
model with the most judged seeds; at M0 all three tie, so it would take the first that ran.

If it stops with `not scored yet: … missing`, the line names the score files that aren't in
`scores\`: finish RS-15 or copy RS-17's files back first.

If it stops with `the citations score file differs from the corpus on this machine`, the
`citations_m0.csv` in `scores\` was made from another corpus copy: run RS-15's
`score citations` again on this laptop, then draw again.

### 2. Look at it, then copy it to Drive (laptop)

```powershell
(Get-Content data\demo_samples_m0.jsonl).Count
```

**Expect** twice the number of samples (one line for C1, one for C5).

Check one sample by eye against its source:

```powershell
Get-Content data\demo_samples_m0.jsonl -First 2 | ForEach-Object { $x = $_ | ConvertFrom-Json; "$($x.sample) $($x.condition) $($x.run_id) $($x.question_id) route $($x.stages.router.route) judge $($x.scores.correct_judge)" }
```

**Expect** two lines, `S01 C1 …` and `S01 C5 …`, with the same question ID. Open that C5 run's
log (`runs\<run_id>.jsonl`), find the line with that `question_id`, and check that its `route`
and `answer` are the ones in the sample.

Copy the file to Drive's `lexroute-ph/data/`:

```powershell
Copy-Item data\demo_samples_m0.jsonl "G:\My Drive\lexroute-ph\data\"
```

(Use your own Drive letter if it isn't `G:`.)

### 3. Rehearse on the demo page (Colab)

Follow [RS-14](RS-14-live-demo-page.md), with two settings changed in the notebook's cell 2:

```python
CONDITIONS = ["c1", "c5"]
SAMPLES = "data/demo_samples_m0.jsonl"
```

`MODEL` stays `"gemma-4-31b"`. A rehearsal without a GPU can use `BACKEND = "stub"` (see
*Checks*, item 4).

When the page opens:

1. **The empty page** lists *Built-in samples, with every score*, with the draw rule under the
   heading, and one button per sample (`S01`, the route, the language), above RS-14's six examples.
2. **Open a sample.** It appears at once, no waiting. Each condition shows *Stored result · run …*,
   then the usual steps, answer and sources, then a **Scores** box:
   - recall at 5 and at 10;
   - each citation's check;
   - the answer points with the judge's verdict on each;
   - legally wrong;
   - the judge's grade, the people's grade, and the tokens.
3. **Run again live.** It answers the same question on the GPU. At the top of each condition's
   new answer: *Same as the stored answer*, or *Differs from the stored answer from character N*.
4. **Type a question of your own.** Its Scores box shows the citation checks and *No answer key:
   recall and the grade need a checked answer key, which only the study's questions have.*

## Checks

1. Step 1 wrote the file, and the cells it names add up to the sample count.
2. The sample checked by eye (step 2) has the route and answer of its run log line.
3. Every sample on the page shows its Scores box, and its grade matches `scores\answers_m0.csv`
   for that run and question (pick one to check).
4. *Run again live* gives *Same* or *Differs from character N* for each condition. Either is a
   finding to note, not a failure:
   - M0.1 found greedy decoding repeats itself almost always, not always (Gemma: 114 of 116);
   - M0.1 ran on a different GPU, and a different GPU can change the low-order arithmetic;
   - with `BACKEND = "stub"` every answer differs from character 1, since the stub isn't Gemma.
5. A typed question shows *No answer key* and no grade.
6. No error on the page; the Colab cell's log (`demo_web.log`) ends without a traceback.

## If something doesn't match

Stop and report it, pasting what the screen showed:

- Step 1 stops with an error other than the two above.
- The checked sample's route or answer differs from its run log line (the rebuild is wrong).
- A sample's buttons or Scores box are missing on the page, or the page shows an error.
- *Run again live* is missing, and the line under the sample says why, but the model and index
  are the ones the sample names.

## Report

Open a *Run report* with: the commit (`git log --oneline -1`); step 1's lines; check 2's two
lines; for each sample you re-ran, *Same* or *Differs from character N*; the GPU the
rehearsal ran on; and your answer to Q1.

## Answers

<details>
<summary>Q1</summary>

**0.** The rule router sends a question to R2 only when it reads it as Tagalog with a
code-switch ratio of 0.30 or less (Build specs, Rule router), so an English question never takes
R2. The cell is kept so the draw rule stays the same for every route and language, and the
command says that the cell is empty instead of hiding it.

</details>
