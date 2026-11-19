# RS-12: The M0 run on Colab (M0.1): answer v2 check, then C1–C5 × three models on every M0 question

| | |
| --- | --- |
| **Step** | Part 1 closes gate G3 (`gate-P3`); parts 2 and 3 are M0.1 (the M0 run and the C2 rerun) |
| **Changed 2026-11-19** | Parts 2 and 3 now run at tag **`m0-m0.1d`**, and every model runs on a G4 or an A100. Run all three models on **the same GPU type**. See *What changed on 2026-11-19* below |
| **Changed 2026-11-15** | Parts 2 and 3 now ran at tag **`m0-m0.1c`** and part 2 includes **C0** (twelve runs per model, not ten). See *What changed on 2026-11-15* below. Part 1 is done and is not repeated |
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

## What changed on 2026-11-19

Until now, vLLM chose two engine settings itself, from the GPU's memory: how many questions it gets ready to handle at once (`max_num_seqs`) and the most tokens per step (`max_num_batched_tokens`). On an A100 it chose 256 and 8,192; on a G4, 1,024 and 16,384. SEA-LION and Qwen can't start with 1,024 on a G4, and the models didn't all run with the same settings. From tag **`m0-m0.1d`**, the code always sets **256 and 8,192**, the A100 values, on every GPU (Build specs, *Every tunable number*). What you will notice:

- **SEA-LION and Qwen start on a G4.** The `Mamba cache blocks` error is gone.
- **Each manifest records the two settings** under `model`, next to `max_model_len`.
- **Use one GPU type for all three models** in part 2 and part 3, and note it in the report. The settings are now the same, but a G4 and an A100 still differ in speed (so `total_ms` and GPU-seconds only compare within one type), and the last bits of their arithmetic can differ, so an answer can be worded a little differently. If Colab gives you the other type part-way through, stop and report rather than mix types.
- **Earlier runs:** runs on an A100 already used 256 and 8,192. Runs on a G4 before this tag (Gemma's part 1, and any part 2 or 3 run on a G4) did not. If you already ran any of part 2 or part 3 at `m0-m0.1c`, run **all** of parts 2 and 3 again at `m0-m0.1d`, for all three models on one GPU type, so every row compared shares one tag, one GPU type and one set of settings. The old rows stay in the registry as the record: don't resume them. Part 1 is not repeated: it checked a prompt, and its numbers aren't compared.

### Check first: SEA-LION on a G4 (about 15 min)

Before part 2, on a **G4** runtime: in cell 2 set `TAG = "m0-m0.1d"`, `MODEL = "sea-lion-v4.5-27b"`, `PART = "g4check"` and

```python
COMMAND = (
    "run --config configs/c2.yaml --split m0 --step M0.1 "
    f"--overlay configs/m0.yaml --model {MODEL} --backend vllm --limit 2"
)
```

Run cells 1–6. **Expect:** the model loads (no `Mamba cache blocks` line), then `C2_m0_<date>_<commit>: done; 2 of 2 answered`. Then, in a new cell, with the run ID from that line:

```python
!python -c "import json; m = json.load(open('runs/C2_m0_<date>_<commit>.manifest.json'))['model']; print(m['max_model_len'], m['max_num_seqs'], m['max_num_batched_tokens'])"
```

**Expect:** `8192 256 8192`. Put both lines in the report. This 2-question run is a check, not M0 data: M0.2 doesn't score it.

## What changed on 2026-11-15

A review of the whole study led to fixes that change what a run logs, so parts 2 and 3 use a new tag, **`m0-m0.1c`** (the merge commit of the review-fix pull request; Claude names it when it asks for the tag). What you will notice:

- **C0 is in part 2.** It searches nothing, so it adds about 25 minutes per model, and it is the only early reading of what the models already know (Runbook M0.1).
- **Every run writes a manifest** beside its log, `runs/<run_id>.manifest.json`: the code, the installed packages, the prompts and the data files' fingerprints. Don't edit or delete it. `--resume` compares it with what is on the machine and refuses if anything changed (for example, if `data/questions_v0b.jsonl` was replaced since the run started). That refusal is the check working: start a new run instead.
- **A run you stop** (Runtime → Interrupt) shows `failed` in the registry, not `running`. `--resume` continues it as before.
- **One session at a time.** Don't run two Colab sessions on the same Drive folder at once, not even for different models: Drive shows one session's files to the other late, and they can take the same run ID. If a run stops at once with `… exists, but the registry has no run …`, that is this case: wait a few minutes for Drive, check `runs/registry.csv`, and start again.
- **A helper reply that is not clean JSON** is now read if it holds a JSON object, and a retry is no longer a repeat of the same reply. So C3 and C4 may show a few more model calls than twice the questions; that is a retry that worked.
- **Each log line holds the question's text.** Nothing to do; it is what lets a score be checked against the exact question asked.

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

### 3. Part 2: the M0 run (one model per session)

**Part 1 is done (2026-11-14).** Every answer now ends with the disclaimer in the question's language, written by the generator, not the model (Build specs, *Answer contract v2*). So parts 2 and 3 were written for tag `m0-m0.1b`; from 2026-11-15 they ran at `m0-m0.1c`, and **from 2026-11-19 they run at `m0-m0.1d`** (*What changed on 2026-11-19*): in cell 2 set `TAG = "m0-m0.1d"`, and cell 4 must show it. You don't need to replace `configs/` on Drive: no config changed.

**GPU:** from `m0-m0.1d`, all three models run on a G4 or an A100. **Use the same GPU type for all three** (*What changed on 2026-11-19*). (Before that tag, SEA-LION and Qwen stopped on a G4 with `max_num_seqs (1024) exceeds available Mamba cache blocks (616)`, seen 2026-11-14.)

In cell 2:

```python
PART = "main"
CONFIGS = " ".join(f"--config configs/c{n}.yaml" for n in range(0, 6))
COMMAND = (
    f"run {CONFIGS} --split m0 --step M0.1 "
    f"--overlay configs/m0.yaml --overlay configs/m0d.yaml --model {MODEL} --backend vllm"
)
```

No `--limit`: every PASS question. Set `MODEL`, run cells 2 and 6. One model per session; the order doesn't matter.

**Expect** twelve runs, C0–C5 on `v0b` first, then C0–C5 on `v0d`:

```
C0_m0_<date>_<commit>: C0, 78 questions (0 already done) -> …
…
C0_m0_<date>_<commit>: done; 78 of 78 answered
  answers cut off at the cap: 0 of 78; …; 78 model calls; …; thinking 0
…
C0_m0_<date>_<commit>_2: C0, 38 questions (0 already done) -> …
…
C5_m0_<date>_<commit>_2: done; 38 of 38 answered
```

(If the date and commit are the same as an earlier session's, the IDs carry a later `_k`.)

C3 and C4 show twice as many model calls as questions (one helper call and one answer each), more if a helper reply needed a retry. **Write down all twelve summary lines** and the clock time of the first run's first line and the last summary line.

### 4. Part 3: the C2 rerun (same session as part 2 is fine)

After part 2's last summary line, in cell 2:

```python
PART = "rerun"
COMMAND = (
    "run --config configs/c2.yaml --split m0 --step M0.1 "
    f"--overlay configs/m0.yaml --overlay configs/m0d.yaml --model {MODEL} --backend vllm"
)
```

Run cells 2 and 6. This is a new command, so the model loads again (about 10 minutes): that is the point. **Expect** two runs, `78 of 78` and `38 of 38`, with new `_k` run IDs.

Then **Runtime → Disconnect and delete runtime.**

### 5. After all three models: the registry

On the laptop (in a branch from GitHub's `main`, CLAUDE.md *Two sessions at once*), copy Drive's `runs/registry.csv` over the repository's, then:

```powershell
git fetch origin
```

```powershell
git switch -c rs-12-m0-run origin/main
```

```powershell
git add runs/registry.csv
```

```powershell
git commit -m "M0.1: M0 run registry rows (RS-12)"
```

```powershell
git push -u origin rs-12-m0-run
```

Claude opens the PR. Logs stay on Drive.

## If Colab stops or a question fails

As in RS-11: nothing finished is lost. Find the stopped run's ID in the last screen lines or in Drive's `runs/registry.csv` (status `running` or `failed`). `--resume` takes one config and one overlay, so use the run's own (it must be at the same tag as the run, with the same files on Drive):

```python
COMMAND = (
    "run --config configs/c3.yaml --split m0 --step M0.1 --overlay configs/m0d.yaml "
    f"--model {MODEL} --backend vllm --resume C3_m0_<date>_<commit>_2"
)
```

Then start the runs that never began with their own `--config` and `--overlay` lines, without `--resume`. A red line that ends `reply starts '…'` shows what the model wrote: copy it whole.

## Checks

1. **Part 1 (gate G3).** For each model, in its C0 and C2 logs: English questions answered in English 10 of 10; Filipino answers ending with `Ito ay impormasyong legal, hindi legal na payo.` at least 9 of 10; no `[CC-<article number>]` in any answer; `thinking 0`.
2. **Part 2.** Twelve `done` runs per model: 78 and 38 questions; `thinking 0`; the registry's `questions_version` is `v0b` for the first six and `v0d` for the next six; `step` M0.1; `notes` names the overlay; and a `.manifest.json` beside each log on Drive.
3. **Part 3.** Two `done` runs per model (C2, 78 and 38).
4. **Cut off and looping (MS4).** Note every `answers cut off at the cap` above 0. Claude reads the logs for looping. If more than 2% of a model's part-2 answers loop or hit the cap, decoding switches for M0 and part 2 reruns with the model card's sampling (MS4); "loop" is defined before that decision is taken.
5. **Time.** Load time and the six-run time per session, from the screen.
6. **One GPU type.** Every part 2 and 3 run's registry `hardware` names the same GPU type.

## Report

**Issues → New issue → Run report**, one per session or one at the end:

- the tag and commit from cell 4, and the GPU line, for each session (all part 2 and 3 sessions on one GPU type);
- the G4 check's two lines (*Check first: SEA-LION on a G4*);
- the summary lines (part 1: 6; part 2: 36; part 3: 6);
- `questions_v0d.jsonl`'s fingerprint;
- load and run times;
- anything red, copied whole.
