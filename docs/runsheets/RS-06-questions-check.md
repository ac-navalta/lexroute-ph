# RS-06: Check the M0-scale questions on Colab (and regenerate what fails)

| | |
| --- | --- |
| **Step** | P2.4 (Run the automatic checks), at M0 scale with both writers checking (`--checker all`, P2.4a) |
| **Produces** | The `checks` fields in `data/questions_v0.jsonl` (on Drive); `docs/cards/check_report_v0.md` (committed, step 6) |
| **Who** | Cedric, or any member with Colab and the two API keys |
| **Time** | About 30–45 minutes per round: install 3 min, bge-m3 load 2 min, then about 230 check calls. Usually 2–3 rounds |
| **Cost** | Part of RS-05's ₱210–400 estimate |
| **Written for** | Tag `m0-p2.4d` (see *Before you start*) |
| **You need** | RS-05 done and its files on Drive; Colab with a GPU; the two API keys |

## What this run does

It runs the six automatic checks on every seed:

| Check | Passes when | How |
| --- | --- | --- |
| Banned terms | Neither question uses the article's banned terms | Word match |
| Language ID | The English reads as English, the Filipino as Tagalog | lingua |
| Band match | The Filipino's code-switch ratio is in its target band | The counter (CONVENTIONS) |
| Near-duplicate | No other question is ≥ 0.90 similar | bge-m3, on the GPU |
| Answerability | All the seed's sources together support every answer point | An LLM check |
| Necessity (L2, L3) | No single source on its own supports every point | An LLM check, once per source |

The LLM checks are run by the **other** writer, and that verdict counts. With `--checker all` the seed's own writer is also asked, for the record, so the writer report can show how lenient each is with its own work.

Each seed gets a status:

- **PASS:** every check passed.
- **REGENERATE:** a check failed. A failed answerability redoes Stage A and B; any other failure redoes Stage B only.
- **RELABEL:** necessity failed, so the seed becomes L1 on the one article that was enough.
- **DROP:** still failing on the third try, or only the court decision was enough.

## Before you start

The notebook installs the code at a tag. It must be `m0-p2.4d`, which adds two fixes (2026-11-09) on top of `m0-p2.4c` (the progress lines): a check call whose reply was cut off at the token limit stops the run instead of being used, and a provider's error message is shown in full. Leave `m0-p2.4`, `m0-p2.4b` and `m0-p2.4c` as they are: a tag is never moved or reused. On your laptop, after that change is merged:

```powershell
git checkout main
```

```powershell
git pull
```

```powershell
git tag m0-p2.4d
```

```powershell
git push origin m0-p2.4d
```

On Drive, the folder `lexroute-ph/` must hold, at the same paths as the repository:

- `data/questions_v0.jsonl` and `data/qgen_calls_v0.jsonl`, the latest from RS-05. Check the SHA-256 matches your RS-05 report.
- `data/statutes_v0c.jsonl` and `data/decisions_v0c.jsonl`.
- `index/bm25_v0c/` (optional: it gives the out-of-scope hits in the report).
- `configs/` copied from the repository at the tag, with the writers' `api_model` and `base_url` filled in.

In Colab's sidebar → **Secrets** (key icon), add `ZAI_API_KEY` and `OPENROUTER_API_KEY` (MiniMax M3 goes through OpenRouter) and switch on notebook access. (`GH_TOKEN` too, if the repository is private.)

## Steps

### 1. Open the notebook

In Colab, **File → Open notebook → GitHub**, paste `ac-navalta/lexroute-ph`, pick `notebooks/colab_questions.ipynb`. Choose a GPU runtime (**Runtime → Change runtime type**). In cell 2, check `TAG = "m0-p2.4d"`.

### 2. Run cells 1–5

**Expect:**

- cell 4 prints the GPU name, then `lexroute 0.1.0 at m0-p2.4d <commit>`. **Check the tag before going on.**
- cell 5 prints `ZAI_API_KEY is set` and `OPENROUTER_API_KEY is set`, never the keys themselves.

### 3. Run cell 6, the check

> **Predict first (Q1):** about how many check calls does one L3 seed cost with `--checker all`?

**Expect**, first the plan:

```
check: 55 of 55 seeds to check; this run: 55; LLM checks for 50 (checker all, backend api)
```

There are 50 seeds with LLM checks, because out-of-scope seeds have none. Then two lines per seed, so you can see it working (Colab shows plain lines, not a bar; your times will differ):

```
[1/55] S0001 (glm-5.2) checking ...
[1/55] S0001 (glm-5.2) done in 34 s; band mid (hit); votes in; about 30 min left
[2/55] S0002 (minimax-m3) checking ...
```

A seed whose vote call failed shows a line like `[2/55] S0002 (minimax-m3) FAILED in 41 s: band low (hit); a vote call failed (rerun to retry it); about 33 min left`, and the run carries on. After the last seed, `near-duplicates: comparing every pair of questions ...` (a minute or two on the GPU), then:

```
checked 55; 0 left. Status: PASS N, REGENERATE N, RELABEL N, DROP N, not checked 0
  glm-5.2: PASS N, REGENERATE N, RELABEL N, DROP N
  minimax-m3: PASS N, REGENERATE N, RELABEL N, DROP N
calls and tokens this run:
  glm-5.2: N calls; tokens in N, out N, thinking N
  minimax-m3: N calls; tokens in N, out N, thinking N
wrote docs/cards/check_report_v0.md
```

Each writer makes the same number of calls, because each checks both writers' seeds. If a call fails three times you'll see `LLM check failed: S00NN: …`. That seed stays unchecked (`not checked 1`). Rerun cell 6: it only redoes what's missing.

### 4. Regenerate, then check again (repeat until nothing is left to redo)

**If REGENERATE is 0 and RELABEL is 0, skip to step 5.** Otherwise:

1. **RELABEL only:** rerun cell 6. A relabelled seed needs no new generation; the next check decides it.
2. **REGENERATE:**
   - Copy `data/questions_v0.jsonl` and `data/qgen_calls_v0.jsonl` from Drive back to your laptop's `data\`. The check changed them, so use these copies, not your old ones.
   - On the laptop:

     ```powershell
     uv run lexroute questions stage-a --version v0
     ```

     ```powershell
     uv run lexroute questions stage-b --version v0
     ```

     Stage A redoes only the seeds whose answerability failed; Stage B redoes every REGENERATE seed. Each prints `… N of 55 seeds to do …`.
   - Copy both files back to Drive and rerun cell 6.

The file moves one way at a time: laptop → Drive → Colab → Drive → laptop. Never edit it in two places at once. Each seed has at most 3 tries, then it is DROP, so this ends after at most two rounds of regeneration.

### 5. Look at the report

Open `docs/cards/check_report_v0.md` on Drive. It has:

- the status and pass rate per writer;
- the target × measured band table;
- L3 seeds by fallback or cues segmentation (D3);
- near-duplicate pairs;
- relabels and drops;
- the top-10% overlap questions;
- the out-of-scope questions with their top BM25 hits.

### 6. Commit the report

Copy `check_report_v0.md` into the repository's `docs\cards\`, then:

```powershell
git switch -c rs-06-check-v0
```

```powershell
git add docs/cards/check_report_v0.md
```

```powershell
git commit -m "P2.4: M0-scale check report (RS-06)"
```

```powershell
git push -u origin rs-06-check-v0
```

Open a PR. Copy the final `data/questions_v0.jsonl` to your laptop too, because RS-07 pushes it to the sheet.

## Checks

1. **Hand-count 3 Filipino questions** (one per target band) with the rules in CONVENTIONS, *Code-switch counting*:
   - skip names and numbers;
   - *ba, na, pa, po, ng, nang, may, at* are Tagalog;
   - *i-*/*mag-* + an English word is English;
   - common English words (*deposit*, *okay*) are English.

   *Right if* your English ÷ (English + Tagalog) gives the same band as `questions.FIL.cs_band`. Small differences in the ratio are fine; a different band is a finding.
2. **Not everything passes, and not nothing.** *Right if* PASS after the first round is somewhere between about a third and nine tenths. All PASS or almost none points to a broken check.
3. **Necessity relabels less than half** of the L2 and L3 seeds (the RELABEL count against 33). More than half means the L2/L3 pairs don't really need both sources, a finding for the plan.
4. **Overlap:** read the top-10% questions in the report. *Right if* none copies a phrase from its article. (Filipino overlap is low by nature.)
5. **Out of scope:** *Right if* none of the top BM25 hits governs the question's topic.

## If something doesn't match

Stop and file a Run report if:

- cell 4 shows another tag;
- a band you hand-counted differs;
- check 2 or 3 fails;
- the same seed's LLM check fails twice.

## Report

**Issues → New issue → Run report.**

- The tag and commit from cell 4.
- Each round's status lines and tokens lines.
- The five checks, with your three hand counts.
- The PR link for the report.

## Answers

<details><summary>Q1</summary>

Six. Per writer: 1 answerability call with all its sources, then up to 2 necessity calls (the article alone, then the decision's passages alone). With `--checker all` both writers do this: 2 × 3 = 6. An L1 seed costs 2 (answerability only), an out-of-scope seed none. So about 230 calls in all. Necessity stops early when the first source alone is enough.
</details>
