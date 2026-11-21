# RS-12b: The M0 run on Colab (M0.1): C0–C5 × three models on every M0 question, then a C2 rerun

**This is the only sheet to follow for the M0 run.** It continues [RS-12](RS-12-m0-run.md), whose part 1 (the answer v2 check) was done on 2026-11-14 and is not repeated. Everything RS-12 said about parts 2 and 3 is written here, up to date, so you don't need to read RS-12.

| | |
| --- | --- |
| **Step** | M0.1 (the M0 run and the C2 rerun) |
| **Produces** | On Drive, per model: 12 run logs (C0–C5 on `v0b`, then C0–C5 on `v0d`) and 2 rerun logs (C2 on `v0b` and `v0d`), `runs/C<n>_m0_<date>_<commit>[_k].jsonl`, each with its manifest `runs/<run_id>.manifest.json` and its row in `runs/registry.csv`. Plus one 2-question load check run. The registry is committed at the end |
| **Who** | Cedric, or any member with Colab Pro and a Hugging Face account |
| **Time** | About 3–3.5 h per model, in one session: 10 min download, 10 min load, part 2 about 2 h 25 min (696 answers at about 12 s each, measured on an A100), part 3 about 30 min with its new load. Session 1 adds about 15 min for the load check. Three sessions, **one at a time** |
| **Cost** | Colab compute units only; no paid API |
| **Written for** | Tag **`m0-m0.1d`** = commit `eea62b5` (tagged 2026-11-19) |
| **You need** | On Drive, everything RS-12 part 1 used (it is all still there): the v0c corpus and both indexes, `data/questions_v0b.jsonl`, `data/questions_v0d.jsonl`, `configs/` and `runs/registry.csv`. A Hugging Face read token in Colab's Secrets. **An A100 80 GB runtime for every session** |

## What this run does

**Part 2** is the M0 run: every condition C0–C5 answers every M0 question with every model. The questions are `v0b`'s 39 PASS seeds (78 questions, out-of-scope included) and `v0d`'s 19 PASS seeds (38 questions): 116 in all. One command per model runs all twelve (6 conditions × 2 question versions) in one model load.

**Part 3** reruns C2 on all 116 questions **in a new command**, so the model loads afresh. Within one load, greedy answers repeat exactly (RS-11), so only a fresh load shows how often an answer changes between runs (the run-to-run flip rate, measured at M0.2).

Nothing here is a thesis result. M0.2 scores these logs; M0.3 sets the test size and budget from them.

## Before you start

**Three rules for every session:**

1. **A100 80 GB only, for all three models** (changed 2026-11-21: was G4 only, but Colab kept giving no G4). From tag `m0-m0.1d`, every model starts with the same vLLM settings on any GPU (256 sequences, 8,192 tokens per step; Build specs, *Every tunable number*). But a G4 and an A100 differ in speed, and the last bits of their arithmetic can differ, so all three models must run on the same GPU type to be compared. All three have already loaded on an A100 80 GB (RS-11, RS-12 part 1), so the M0 run uses it. **Not a G4, and not an A100 40 GB** (the models don't fit): if Colab offers either, disconnect and try again later.
2. **One session at a time.** Never two Colab sessions on the Drive folder at once, not even for different models: Drive shows one session's files to the other late, and they can take the same run ID.
3. **Keep the tab open and the laptop awake.** If Colab stops, nothing finished is lost (*If Colab stops or a question fails*).

**The tag** is made (2026-11-19). To confirm it, on the laptop:

```powershell
git show --no-patch --oneline m0-m0.1d
```

**Expect** `eea62b5 Merge pull request #60 from ac-navalta/ac-navalta/serene-darwin-dgkgom`.

**Drive:** no config changed since RS-12 part 1, so don't replace `configs/`. Keep `runs/registry.csv` as it is: every run adds its row.

**Predict first:** how many summary lines will part 2 print for one model?

## Steps

The order: session 1 is SEA-LION (the load check, then parts 2 and 3); session 2 is Gemma; session 3 is Qwen. Starting with SEA-LION means that if the check fails, nothing else has been spent.

### 1. Open the notebook (start of every session)

1. Colab → **File → Open notebook → GitHub**, repository `ac-navalta/lexroute-ph`, file `notebooks/colab_run.ipynb`.
2. **Runtime → Change runtime type → A100 GPU.** If Colab offers a choice of memory, pick the high-RAM / 80 GB option.
3. **Replace all of cell 6** with these two lines, so the screen is also saved on Drive:

   ```python
   %cd {WORKDIR}
   !lexroute {COMMAND} 2>&1 | tee rs12b_{MODEL}_{PART}_screen.txt
   ```

4. **Replace all of cell 2** with the block for this step (each step below gives the whole cell), then run cells 1–5.

**Expect** from cell 4:

```
NVIDIA A100-SXM4-80GB, 81920 MiB
<the disk line: name, size, used, free, use%, />
lexroute 0.1.0 at m0-m0.1d eea62b5a63fb871669d4736a109abecac61fe129
```

The first line must name the A100 with about 80,000 MiB (`A100-SXM4-40GB, 40960 MiB` is the 40 GB card: disconnect and try again), and the third must show `m0-m0.1d eea62b5…`. The disk line's free space (its fourth column) must be at least 80G; if not, **Runtime → Disconnect and delete runtime** and start again.

### 2. The load check (session 1 only, about 15 min)

This checks that the model loads at this tag on this GPU and runs with the fixed engine limits, before hours are spent.

Cell 2:

```python
# 2. Settings: TAG must be a git tag, never a branch; one model per runtime
REPO = "ac-navalta/lexroute-ph"
TAG = "m0-m0.1d"
MODEL = "sea-lion-v4.5-27b"
PART = "loadcheck"
COMMAND = (
    "run --config configs/c2.yaml --split m0 --step load-check "
    f"--overlay configs/m0.yaml --model {MODEL} --backend vllm --limit 2"
)
```

Run cells 1–6.

**Expect:** vLLM's loading messages with no `Error`, then:

```
C2_m0_<date>_eea62b5: C2, 2 questions (0 already done) -> runs/C2_m0_<date>_eea62b5.jsonl
[1/2] S0001-EN answering ...
[1/2] S0001-EN done in … s; R1; 2 searches; … tokens; saved; under a minute left
[2/2] S0001-FIL answering ...
[2/2] S0001-FIL done in … s; R1; 2 searches; … tokens; saved
C2_m0_<date>_eea62b5: done; 2 of 2 answered
  answers cut off at the cap: 0 of 2; abstained 0; seconds per question: mean …, max …; 2 model calls; tokens in …, out …, thinking 0
```

If a run with that date and commit is already in the registry, the ID ends in `_2` or later.

Then add a new cell under cell 6, put the run ID from the `done` line into it, and run it:

```python
!python -c "import json; m = json.load(open('runs/C2_m0_<date>_eea62b5.manifest.json'))['model']; print(m['max_model_len'], m['max_num_seqs'], m['max_num_batched_tokens'])"
```

**Expect** `8192 256 8192`.

Its registry row says `step` `load-check`, so it is never taken for M0 data. If the model doesn't load, or the line differs, **stop here and report** (copy the last 20 lines, from the first `Error` or `Traceback`).

### 3. Part 2: the M0 run (every session)

In the same runtime (session 1) or a fresh one (sessions 2 and 3), cell 2:

```python
# 2. Settings: TAG must be a git tag, never a branch; one model per runtime
REPO = "ac-navalta/lexroute-ph"
TAG = "m0-m0.1d"
MODEL = "sea-lion-v4.5-27b"  # session 2: "gemma-4-31b"; session 3: "qwen-3.6-27b"
PART = "main"
CONFIGS = " ".join(f"--config configs/c{n}.yaml" for n in range(0, 6))
COMMAND = (
    f"run {CONFIGS} --split m0 --step M0.1 "
    f"--overlay configs/m0.yaml --overlay configs/m0d.yaml --model {MODEL} --backend vllm"
)
```

Run cell 2, then cell 6 (in a fresh runtime, cells 1–6). No `--limit`: every PASS question.

**Expect** twelve runs, C0–C5 on `v0b` (78 questions each), then C0–C5 on `v0d` (38 each):

```
C0_m0_<date>_eea62b5: C0, 78 questions (0 already done) -> …
…
C0_m0_<date>_eea62b5: done; 78 of 78 answered
  answers cut off at the cap: 0 of 78; …; 78 model calls; …; thinking 0
…
C0_m0_<date>_eea62b5_2: C0, 38 questions (0 already done) -> …
…
C5_m0_<date>_eea62b5_2: done; 38 of 38 answered
```

The `_k` endings depend on what the registry already holds for that date and commit, so yours may carry later numbers. C3 and C4 show twice as many model calls as questions (one helper call and one answer each), a few more if a helper reply needed a retry: that is a retry that worked. **Write down all twelve summary lines**, and the clock time of the first line and of the last summary line.

### 4. Part 3: the C2 rerun (same session, straight after part 2)

Cell 2: keep `REPO`, `TAG` and `MODEL`, and replace the rest with:

```python
PART = "rerun"
COMMAND = (
    "run --config configs/c2.yaml --split m0 --step M0.1 "
    f"--overlay configs/m0.yaml --overlay configs/m0d.yaml --model {MODEL} --backend vllm"
)
```

Run cells 2 and 6. It is a new command, so the model loads again (about 10 minutes): that is the point. **Expect** two runs, `78 of 78` and `38 of 38`, with new `_k` run IDs.

Then **Runtime → Disconnect and delete runtime**, and file the session's Run report (*Report*).

### 5. After all three sessions: commit the registry

On the laptop, copy Drive's `runs/registry.csv` over the repository's, then:

```powershell
git fetch origin
```

```powershell
git switch -c rs-12b-m0-run origin/main
```

```powershell
git add runs/registry.csv
```

```powershell
git commit -m "M0.1: M0 run registry rows (RS-12b)"
```

```powershell
git push -u origin rs-12b-m0-run
```

Claude opens the PR. Logs stay on Drive.

## If Colab stops or a question fails

Nothing finished is lost: the log is saved after every question. Find the stopped run's ID in the last screen lines, or in Drive's `runs/registry.csv` (status `running` or `failed`). `--resume` takes one config and one overlay, so use the run's own. For example, for a stopped C3 run on `v0d`, cell 2 (keep `REPO`, `TAG`, `MODEL`):

```python
PART = "resume"
COMMAND = (
    "run --config configs/c3.yaml --split m0 --step M0.1 --overlay configs/m0d.yaml "
    f"--model {MODEL} --backend vllm --resume C3_m0_<date>_eea62b5_2"
)
```

Run cells 1–6. It prints `… (N already done)` and does only the rest. Then start the runs that never began, each with its own `--config` and `--overlay` lines and no `--resume`.

- `--resume` refuses if anything changed since the run started (the manifest check, for example a replaced questions file). That refusal is the check working: start a new run instead.
- A run stopped with **Runtime → Interrupt** shows `failed` in the registry; `--resume` continues it.
- A run that stops at once with `… exists, but the registry has no run …` means two sessions overlapped: wait a few minutes for Drive, check `runs/registry.csv`, and start again.
- A red line ending `reply starts '…'` shows what the model wrote: copy it whole.

## Checks

1. **The load check.** No `Error` at load; `done; 2 of 2 answered`; `8192 256 8192`.
2. **One GPU type.** Every M0.1 row's `hardware` in the registry is `NVIDIA A100-SXM4-80GB`.
3. **Part 2.** Twelve `done` runs per model: 78 and 38 questions; `thinking 0`; `questions_version` `v0b` for the first six and `v0d` for the next six; `step` M0.1; `notes` names the overlay; a `.manifest.json` beside each log on Drive.
4. **Part 3.** Two `done` runs per model (C2, 78 and 38).
5. **Cut off.** Note every `answers cut off at the cap` above 0. Claude reads the logs for looping; if more than 2% of a model's part-2 answers loop or hit the cap, decoding switches for M0 and part 2 reruns with the model card's sampling (MS4).
6. **Time.** Load time and part 2's time per session, from the screen.

## If something doesn't match

Stop and report, with the lines copied whole, if: the GPU isn't the A100 80 GB; cell 4 doesn't show `m0-m0.1d eea62b5…`; the load check fails; a run is still `failed` after one `--resume`; or a summary line shows fewer answered than questions.

## Report

**Issues → New issue → Run report**, one per session:

- the three cell 4 lines;
- session 1: the load check's `done` line and its `8192 256 8192` line;
- the twelve part 2 summary lines and the two part 3 lines;
- the load time, and the clock times of part 2's first and last lines;
- anything red, copied whole.

## Answers

<details>
<summary>How many summary lines will part 2 print for one model?</summary>

Twelve: six conditions (C0–C5) × two question versions (`v0b`, then `v0d`). Each summary line is followed by its detail line (cut off, abstained, time, calls, tokens).

</details>
