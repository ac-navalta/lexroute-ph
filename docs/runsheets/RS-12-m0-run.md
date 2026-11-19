# RS-12: The M0 run on Colab (M0.1): answer v2 check, then C1–C5 × three models on every M0 question

| | |
| --- | --- |
| **Step** | Part 1 closes gate G3 (`gate-P3`); parts 2 and 3 are M0.1 (the M0 run and the C2 rerun) |
| **Parts 2 and 3 moved** | **Follow [RS-12b](RS-12b-m0-run.md) for parts 2 and 3** (2026-11-19): it is the one up-to-date sheet for them (tag `m0-m0.1d`, all three models on a G4). Part 1 below is done (2026-11-14) and kept as the record |
| **Produces** | On Drive: run logs `runs/C<n>_m0_<date>_<commit>[_k].jsonl` and their rows in `runs/registry.csv`. Part 1: 2 runs per model (C0, C2; 10 questions). Part 2: 12 runs per model (C0–C5 on `v0b`, then on `v0d`), each with its manifest `runs/<run_id>.manifest.json`. Part 3: 2 runs per model (C2 again on `v0b` and `v0d`). The registry is committed at the end |
| **Who** | Cedric, or any member with Colab Pro and a Hugging Face account |
| **Time** | On an A100 (RS-11's speeds): part 1 about 15 min per model (about 45 min for all three in one runtime); part 2 about 2 h 25 min per model (696 answers at about 12 s: C0 adds 116); part 3 about 30 min per model, load included. About 10 hours in all: plan three or four sessions, **one at a time** (never two sessions on the Drive folder at once) |
| **Cost** | Colab compute units only; no paid API |
| **Written for** | Tag `m0-m0.1` (see *Before you start*). **Parts 2 and 3: tag `m0-m0.1b`** (added 2026-11-14, after part 1: the generator now writes the closing disclaimer) |
| **You need** | Everything RS-11 needed on Drive, plus `data/questions_v0d.jsonl` and the new `configs/` |

## What this run does

**Part 1** checks the new answer prompt (`answer_v2`) before spending hours on it: 10 questions, C0 and C2, each model. Under v1, Gemma answered 29 of 30 English questions in Filipino, and SEA-LION and Qwen ended every Filipino answer with the English line (RS-11, ac-navalta/lexroute-ph#48). Part 1 passes when, for each model, every English question gets an English answer, at least 9 of 10 Filipino answers end with `Ito ay impormasyong legal, hindi legal na payo.`, and no answer copies `[CC-<article number>]`. It closes gate G3.

**Part 2** is the M0 run: every condition C1–C5 answers every M0 question with every model. The questions are `v0b`'s 39 PASS seeds (78 questions, out-of-scope included) and `v0d`'s 19 PASS seeds (38 questions): 116 in all. One command per model runs all ten (5 conditions × 2 question versions) in one model load.

**Part 3** reruns C2 on all 116 questions **in a new command**, so the model loads afresh. Within one load, greedy answers repeat exactly (RS-11), so only a fresh load can show how often an answer changes between runs (the run-to-run flip rate, measured at M0.2).

Nothing here is a thesis result. M0.2 scores these logs; M0.3 sets the test size and budget from them.

## Part 1 on two GPU types

Part 1 ran at tag `m0-m0.1` with Gemma on a G4 and SEA-LION and Qwen on an A100 (SEA-LION would not start on the G4 then). It is not repeated (user, 2026-11-19): it was a pass/fail check of the prompt for each model, its numbers are not compared between models, and its disclaimer check no longer applies (the generator now writes that line).

## Before you start

### The tag

The run sheet's PR is merged; Claude names the merge commit when it asks for the tag. On your laptop (or in a laptop Claude session), tag that exact commit:

```powershell
git fetch origin
```

```powershell
git tag m0-m0.1 <merge commit>
```

```powershell
git push origin m0-m0.1
```

### Drive

The folder `lexroute-ph/` on Drive holds what RS-11 used, plus:

- `data/questions_v0d.jsonl`: the final copy from RS-08 (after the settling round). Take its fingerprint on the laptop with `(Get-FileHash data\questions_v0d.jsonl).Hash` and write it in your report.
- `configs/`: **replace the whole folder** with a fresh copy from the repository at the tag. It has the new `m0d.yaml`, and `base.yaml` and `c0.yaml` now name the v2 answer prompts.
- `runs/registry.csv`: the one on Drive already has RS-11's 32 rows. Keep it; every run adds its row.

## Steps

### 1. Open the notebook and set the tag

As in RS-11: open `notebooks/colab_run.ipynb` from GitHub, pick an A100 or G4 runtime, and in cell 2 set `TAG = "m0-m0.1"`. Run cells 1–5. Cell 4 must show `lexroute 0.1.0 at m0-m0.1 <commit>`.

Change the last line of cell 6 to save the screen on Drive:

```python
!lexroute {COMMAND} 2>&1 | tee rs12_{MODEL}_{PART}_screen.txt
```

and add `PART = "check"` (later `"main"`, `"rerun"`) to cell 2.

**Keep the tab open and the laptop awake for the whole session.** If Colab stops, nothing finished is lost; see *If Colab stops*.

### 2. Part 1: the answer v2 check (all three models, one runtime)

In cell 2, replace the `COMMAND = (…)` lines with:

```python
PART = "check"
COMMAND = (
    "run --config configs/c0.yaml --config configs/c2.yaml --split m0 --step P3.9 "
    f"--overlay configs/m0.yaml --model {MODEL} --backend vllm --limit 10"
)
```

Set `MODEL = "gemma-4-31b"`, run cells 2 and 6. Then `MODEL = "sea-lion-v4.5-27b"`, cells 2 and 6; then `MODEL = "qwen-3.6-27b"`, cells 2 and 6. Each is about 10 minutes of loading and 4 minutes of answers.

**Expect**, per model, two runs shaped like RS-11's:

```
C0_m0_<date>_<commit>: C0, 10 questions (0 already done) -> runs/C0_m0_<date>_<commit>.jsonl
…
C0_m0_<date>_<commit>: done; 10 of 10 answered
  answers cut off at the cap: 0 of 10; abstained 0; seconds per question: mean …; 10 model calls; tokens in …, out …, thinking 0
C2_m0_<date>_<commit>: C2, 10 questions (0 already done) -> …
…
C2_m0_<date>_<commit>: done; 10 of 10 answered
```

The second and third models' run IDs end in `_2` and `_3`.

**Then stop and report.** Claude reads the six logs from Drive (or a laptop session runs the check in *Checks*, part 1) and says whether v2 passes. Part 2 starts only after it does.

### 3. Parts 2 and 3

Moved to [RS-12b](RS-12b-m0-run.md).

## Checks

1. **Part 1 (gate G3).** For each model, in its C0 and C2 logs: English questions answered in English 10 of 10; Filipino answers ending with `Ito ay impormasyong legal, hindi legal na payo.` at least 9 of 10; no `[CC-<article number>]` in any answer; `thinking 0`.
Parts 2 and 3: see RS-12b.

## Report

**Issues → New issue → Run report**, one per session or one at the end:

- the tag and commit from cell 4, and the GPU line, for each session (all part 2 and 3 sessions on one GPU type);
- the G4 check's two lines (*Check first: SEA-LION on a G4*);
- the summary lines (part 1: 6; part 2: 36; part 3: 6);
- `questions_v0d.jsonl`'s fingerprint;
- load and run times;
- anything red, copied whole.
