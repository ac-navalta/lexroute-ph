# RS-11: The P3.9 smoke run on Colab (C0–C5, three answering models, 10 M0 questions)

| | |
| --- | --- |
| **Step** | P3.9 (Smoke run), at M0 scale; with step 6 it is also the Colab half of the M0 code gate |
| **Produces** | On Drive: 18 run logs `runs/C<n>_m0_<date>_<commit>.jsonl` (6 conditions × 3 models) and their 18 rows in `runs/registry.csv`; on the laptop, `scores/retrieval_v0-p3.9.csv` and `scores/citations_v0-p3.9.csv` (kept on Drive, not committed: smoke numbers are not results). The registry is committed (step 7) |
| **Who** | Cedric, or any member with Colab Pro (a G4 runtime) and a Hugging Face account |
| **Time** | About 30–45 minutes per model, so 1.5–2.5 hours in all, in three sessions. These are estimates, not yet measured: download 55–65 GB (5–10 min), load the model (3–8 min), then 60 answers and about 20 helper calls one at a time (15–25 min). Record the real times in your report |
| **Cost** | Colab compute units only; no paid API |
| **Written for** | Tag `m0-p3.9` (see *Before you start*) |
| **You need** | The v0c corpus and indexes (RS-02, RS-03) and questions `v0b` (RS-05b, RS-06) on Drive; a Hugging Face read token; a G4 runtime, or an A100 80 GB at tag `m0-p3.9b` (at `m0-p3.9` Gemma does not fit an A100: see *Gemma at m0-p3.9b*) |

## What this run does

It runs the whole online path for the first time with real models: for each question, the
features, the route, the search, the context and the answer. Six conditions, C0 to C5, run
on the same 10 M0 questions: the first five PASS seeds of `v0b` in seed order, each in English
and in Filipino. Each condition is its own run with its own registry row and log, and the model
loads once for all six. You run it three times, once per answering model.

Nothing here is a thesis result. The run shows that every condition works on real data, that each
model follows the answer contract, and how long and how many tokens an answer takes. The
M0.1 decoding rule and the P4.3 answer gates read these numbers later.

## Before you start

### The tag

The notebook installs the code at a tag. On your laptop, after the Session 5 PR is merged:

```powershell
git checkout main
```

```powershell
git pull
```

```powershell
git tag m0-p3.9
```

```powershell
git push origin m0-p3.9
```

### Drive

The folder `lexroute-ph/` on Drive must hold, at the same paths as the repository:

- `data/questions_v0b.jsonl`: the final copy from RS-06/RS-07. Check its SHA-256 against your RS-07 report.
- `data/statutes_v0c.jsonl`, `data/decisions_v0c.jsonl`, `data/graph_v0c.json` (RS-02).
- `index/bm25_v0c/` (copy it from your laptop's `index\bm25_v0c\`) and `index/dense_v0c/` (already on Drive from RS-03).
- `configs/`, copied fresh from the repository at the tag. It must have `m0.yaml` (new) and `models.yaml`. Replace the old copy: the generator settings changed in Session 5.
- `runs/registry.csv`, copied from the repository (it has the P0.3 dummy row). Every run adds its row here.

### Hugging Face

1. Make a **read** token at huggingface.co → Settings → Access Tokens.
2. Open each model's page (`google/gemma-4-31B-it`, `aisingapore/Qwen-SEA-LION-v4.5-27B-IT`, `Qwen/Qwen3.6-27B`). If a page asks you to accept a licence, accept it with the same account. Gemma's does.
3. In Colab's sidebar → **Secrets** (key icon), add `HF_TOKEN` with the token and switch on notebook access. (`GH_TOKEN` too, if the repository is private.)

## Steps

### 1. Open the notebook

In Colab, **File → Open notebook → GitHub**, paste `ac-navalta/lexroute-ph`, pick `notebooks/colab_run.ipynb`. **Runtime → Change runtime type** → the G4 GPU.

### 2. Run cells 1–5

**Expect:**

- Cell 4 prints the GPU, for example `NVIDIA RTX PRO 6000 Blackwell Server Edition, 97887 MiB`, then the disk line, then `lexroute 0.1.0 at m0-p3.9 <commit>`. **Check the tag before going on.** The `Avail` column of the disk line must show at least 80 GB; if not, use a fresh runtime.
- Cell 5 prints `HF_TOKEN is set`, never the token.

Installing the `gpu` extra (vLLM 0.32.0 and its own PyTorch) takes 3–6 minutes.

### 3. Rehearse with the stub (2–3 minutes, no model)

In cell 2, set `BACKEND = "stub"` and `LIMIT = 2`, run cell 2, then cell 6. This loads only bge-m3 for the search, and the stub writes FAKE answers, so it checks every data path before you spend time on a model.

**Expect** six short runs. The first one prints:

```
created runs/registry.csv
C0_m0_20261114_1a2b3c4: C0, 2 questions (0 already done) -> runs/C0_m0_20261114_1a2b3c4.jsonl
 ✓ S0001-EN  0 s  none; 0 searches; 141 tokens; saved
 ✓ S0001-FIL  0 s  none; 0 searches; 141 tokens; saved
C0_m0_20261114_1a2b3c4: done; 2 of 2 answered
  answers cut off at the cap: 0 of 2; abstained 0; seconds per question: mean 0.0, max 0.0; 2 model calls; tokens in 256, out 34, thinking 0
```

You won't see `created runs/registry.csv` if you copied the registry to Drive. That's right. Your seed IDs, commit and token counts will differ. The other five runs look the same, except for the route and the number of searches: C1 shows `none; 1 search`, C2 `R1; 2 searches`, C3 `R2; 3 searches`, C4 `R3; 4 searches` or `5 searches` (the stub's two sub-queries, plus the links list when there are links), and C5 any of these.

These six rows say `backend stub; overlay configs/m0.yaml` in the registry's `notes`. The score commands leave them out, so they never mix with real runs.

If you see `lexroute run: …`, it names the problem, and nothing was registered. For example, `the BM25 index index/bm25_v0c is version v0b, but the config's corpus is v0c` means the wrong index folder; `data/graph_v0c.json not found` means a file is missing from Drive. Fix it and rerun cell 6.

### 4. The real run, first model

> **Predict first (Q1):** how many model calls will C3's summary line show for 10 questions? And C2's?

In cell 2, set `BACKEND = "vllm"`, `LIMIT = 10`, `MODEL = "gemma-4-31b"`. Run cell 2, then cell 6.

**Expect:** first the model download and vLLM's loading messages (several minutes, many lines), then the same shape as the rehearsal. The numbers below only show the shape; yours will differ:

```
C2_m0_20261114_1a2b3c4: C2, 10 questions (0 already done) -> runs/C2_m0_20261114_1a2b3c4.jsonl
 ✓ S0001-EN  14 s  R1; 2 searches; 2,914 tokens; saved
 ⠴ S0001-FIL  answering… ━━━━━━━  1/10  10% • 0:00:14 • about 2 min left
…
C2_m0_20261114_1a2b3c4: done; 10 of 10 answered
  answers cut off at the cap: 0 of 10; abstained 0; seconds per question: mean 13.2, max 21.0; 10 model calls; tokens in 27,410, out 3,105, thinking 0
```

The run IDs end in `_2` (and `_3`, `_4` for the next models): an ID is condition, split, date and commit, so a run on the same day at the same tag as an earlier one (the rehearsal) gets the next number. The `generator` column tells the models apart.

**Write down each run's summary line**: it holds the numbers P3.9 records. `abstained 0` is expected, because the abstention threshold is not set until P4.5.

If a question fails, it shows a red ✗ with the reason, and the run carries on; the run ends `failed; 9 of 10 answered, 1 to retry with --resume <run_id>`. See *If Colab stops or a question fails*.

### 5. The other two models, each in a fresh runtime

**Runtime → Disconnect and delete runtime**, then reconnect to a new G4 runtime. Run cells 1–5 again. In cell 2, set `MODEL = "sea-lion-v4.5-27b"` (keep `BACKEND = "vllm"`, `LIMIT = 10`) and run cells 2 and 6. Then do the same for `MODEL = "qwen-3.6-27b"`.

A fresh runtime clears the last model from the disk; there isn't room for all three.

### 5b. Gemma at m0-p3.9b, and the Qwen check (added 2026-11-13)

On 2026-11-13 Gemma stopped at load on an A100 80 GB (`13.76 GiB KV cache is needed, which is larger than the available KV cache memory (9.56 GiB)`), and no G4 was free. Tag `m0-p3.9b` lowers the vLLM context length from 16,384 to 8,192 tokens (Build specs, *Every tunable number*); nothing else changes. SEA-LION's and Qwen's runs stay at `m0-p3.9`.

Keep the tab open and the laptop awake until the last summary line. In cell 2, set `TAG = "m0-p3.9b"`, then run cells 1–5. Cell 4 must show `lexroute 0.1.0 at m0-p3.9b <commit>`.

**Gemma.** In cell 2, set `MODEL = "gemma-4-31b"` (keep `BACKEND = "vllm"`, `LIMIT = 10`) and run cell 2. Change the last line of cell 6 to the line below, so the screen is also saved on Drive, then run it:

```python
!lexroute {COMMAND} 2>&1 | tee rs11_{MODEL}_screen.txt
```

**Expect** `Using max model len 8192`, then `Available KV cache memory:` about 9.5 GiB and `Maximum concurrency for 8,192 tokens per request:` above 1x, then six runs as in step 4. The run IDs carry the new commit.

**The Qwen check (2 questions, C2 only).** It tests whether the shorter context length changes an answer. (Run 2026-11-13: the English answer's token total matched; the Filipino one did not, 2,331 against 2,294. Greedy answers can differ between separate model loads or engine settings; see Evidence, *vLLM context length*.) Paste this into a new cell after Gemma's C5 summary and run it:

```python
COMMAND = (
    "run --config configs/c2.yaml --split m0 --step P3.9 --overlay configs/m0.yaml "
    "--model qwen-3.6-27b --backend vllm --limit 2"
)
!lexroute {COMMAND} 2>&1 | tee rs11_qwen-check_screen.txt
```

**Expect** one run of 2 questions (S0001-EN, S0001-FIL). Its two answers are compared, character for character, with the same two in Qwen's `m0-p3.9` C2 log, from the logs, not by eye. A difference is a finding to record, not a failure. Then **Runtime → Disconnect and delete runtime**.

### 5c. Gemma again at m0-p3.9c (added 2026-11-13)

At `m0-p3.9b`, Gemma answered C0–C2 but failed every question that needed a helper call: all of C3 and C4, and the 5 C5 questions routed to R2 or R3 (`rewrite_v1: no valid reply after 3 tries (invalid JSON: Expecting value: line 1 column 1 (char 0))`). Tag `m0-p3.9c` reads a helper reply as JSON after removing a wrapping code fence (Build specs, *Route mechanics*), and a reply that still fails now shows how it starts. Run all six conditions again, so all of Gemma's rows share one tag. The `m0-p3.9b` Gemma rows stay in the registry as the record (C0–C2 `done`, C3–C5 `failed`); don't resume them.

In cell 2, set `TAG = "m0-p3.9c"` and `MODEL = "gemma-4-31b"` (keep `BACKEND = "vllm"`, `LIMIT = 10`), then run cells 1–5. Cell 4 must show `lexroute 0.1.0 at m0-p3.9c <commit>`. Run cell 6 with the `tee` line from step 5b.

**Expect** six runs that end `done; 10 of 10 answered`, with **20 model calls** for C3 and for C4 (one helper and one answer per question). More than 20 means some replies needed a retry: note them. A red line that ends `reply starts '…'` shows what Gemma wrote: copy it whole.

Score Gemma with `--runs`, naming its six `m0-p3.9c` run IDs, beside SEA-LION's and Qwen's (step 6), so the `m0-p3.9b` rows are not counted.

### 6. Score the logs (on your laptop, no GPU)

> **Predict first (Q2):** how many rows will `retrieval_v0-p3.9.csv` have?

Copy the Drive folder `runs/` (the registry and the 24 logs, the six stub ones included) into your laptop's `runs\`. Then, in the repository:

```powershell
uv run lexroute score retrieval --version v0-p3.9
```

```powershell
uv run lexroute score citations --version v0-p3.9
```

**Expect:**

```
wrote scores\retrieval_v0-p3.9.csv: 150 rows from 15 runs (C1_m0_…, …); sha256 …
wrote scores\citations_v0-p3.9.csv: 180 rows from 18 runs (C0_m0_…, …); sha256 …
```

Both commands read every log line with the run-log schema, so they also prove every log is valid. A line that isn't stops the command with `line N: not a run-log line`. The six stub runs and the P0.3 dummy row are left out.

To read the answers, one run at a time (put any run IDs from the registry after the `-`):

```powershell
@'
import json, sys
from collections import Counter

for run_id in sys.argv[1:]:
    latest = {}
    for raw in open(f"runs/{run_id}.jsonl", encoding="utf-8"):
        line = json.loads(raw)
        latest[line["question_id"]] = line
    routes = Counter(x["route"] for x in latest.values())
    print(f"== {run_id}: {len(latest)} questions; routes {dict(routes)}")
    for x in latest.values():
        given = {u.split(":")[0].split("#")[0] for u in x["context_units"]}
        stray = [c for c in x["citations"] if c not in given]
        ends = (x["answer"] or "").rstrip().endswith(("legal advice.", "legal na payo."))
        cut = any(c["finish_reason"] == "length" for c in x["llm_calls"] if c["purpose"] == "answer")
        print(f"-- {x['question_id']} {x['route']}: cites {x['citations']}"
              f"{' NOT IN CONTEXT ' + str(stray) if stray else ''}; disclaimer {'yes' if ends else 'NO'}"
              f"{'; CUT OFF' if cut else ''}; {x['total_ms'] / 1000:.1f} s")
        print("   " + (x["answer"] or "").replace("\n", " ")[:300])
'@ | uv run python - C2_m0_20261114_1a2b3c4
```

**Expect**, per question, a line like `-- S0001-FIL R1: cites ['CC-1673']; disclaimer yes; 14.2 s` and the start of the answer. On the stub rehearsal it prints `FAKE STUB answer based on the source [CC-…]`.

### 7. Commit the registry

```powershell
git switch -c rs-11-smoke-run
```

```powershell
git add runs/registry.csv
```

```powershell
git commit -m "P3.9: smoke-run registry rows (RS-11)"
```

```powershell
git push -u origin rs-11-smoke-run
```

Open a PR. The logs and the score files stay on Drive. Never commit `runs/*.jsonl` or `scores/`.

## If Colab stops or a question fails

The log is saved after every question, so nothing finished is lost. Rerun cells 1–5 and look up the stopped run's ID in the last lines cell 6 printed (or in `runs/registry.csv` on Drive: its status is `running` or `failed`). In cell 2, replace the four `COMMAND = (…)` lines with that one condition and `--resume`, for example:

```python
COMMAND = (
    f"run --config configs/c3.yaml --split m0 --step P3.9 --overlay configs/m0.yaml "
    f"--model {MODEL} --backend {BACKEND} --limit {LIMIT} --resume C3_m0_20261114_1a2b3c4"
)
```

Run cells 2 and 6. It prints `C3_…: C3, 10 questions (6 already done)` and does only the rest. A question that failed is tried again; its failed line stays in the log as a record. Then run the conditions that never started, with their own `--config` lines and no `--resume`.

## Checks

1. **Registry:** 18 real rows (6 per model) with status `done`, `n_questions` 10, `step` P3.9, `code_tag` `m0-p3.9`, `hardware` your GPU's name, `notes` `overlay configs/m0.yaml`. `generator_version` is the weights' commit as loaded (40 hex characters), or `unpinned` if it couldn't be read. Both are fine at P3.9, and models are pinned at P4.6.
2. **Every log is valid:** both score commands in step 6 wrote their files.
3. **The answer contract**, read in 5 answers per model (step 6's printout), English and Filipino:
   - It cites in square brackets, and only IDs it was given: no `NOT IN CONTEXT`.
   - It ends with the disclaimer line in the question's language: `disclaimer yes`.
   - A Filipino question gets a Filipino answer.
   - It doesn't loop (the same sentence again and again).
   - C0 (closed book) answers from memory or starts `INSUFFICIENT:`, and cites an article only when it seems sure.
4. **Cut off and thinking:** in every summary line, `thinking 0` (thinking is off), and note `answers cut off at the cap`. Any cut-off answer is a finding to record: the M0.1 decoding rule switches decoding if more than 2% of M0-run answers loop or hit the cap.
5. **Time:** record each run's mean and max seconds per question. That is the GPU-seconds per question that P3.9 asks for.
6. **Routes:** in the printout, C1 shows `none`, C2 `R1`, C3 `R2`, C4 `R3`, and C5 a mix.
7. **The `unverified` label:** most M0 articles reach the model labelled `(statute, unverified)`, because the corpus hasn't verified them (Build specs, *Answer contract*). Note any answer that says an article may not be in force or can't be relied on because of that label. It is a known effect, not a failure, but we need to know how often it happens.

## If something doesn't match

Stop and file a Run report if:

- cell 4 shows another tag;
- vLLM can't load a model (paste the last 20 lines of the error: the model may need a newer vLLM than 0.32.0);
- a run is still `failed` after one `--resume`;
- `thinking` is above 0 in any summary;
- more than 1 answer in 10 cites an ID not in its context, or lacks the disclaimer;
- a score command stops with `not a run-log line`.

## Report

**Issues → New issue → Run report.**

- The tag and commit from cell 4, and the GPU line, for each of the three sessions.
- The 18 summary lines (step 4 and 5).
- The real time per model: download and load, then the six runs.
- The two `wrote scores…` lines with their SHA-256.
- The seven checks, with the answer IDs behind any finding.
- The PR link for the registry.

## Answers

<details><summary>Q1</summary>

C3: 20 calls, one rewrite and one answer per question, more if a rewrite reply was not valid JSON and was retried. C2: 10, the answers only. R1 makes no helper call. C4 also shows about 20 (one decomposition plus one answer). C5's count depends on how many questions the rule sends to R2 or R3.
</details>

<details><summary>Q2</summary>

150: 3 models × 5 conditions (C1–C5) × 10 questions. C0 retrieves nothing, so it has no retrieval rows. The citations file has 180, because C0's answers can still cite.
</details>
