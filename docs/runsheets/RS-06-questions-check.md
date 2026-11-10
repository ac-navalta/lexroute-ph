# RS-06: Check the M0-scale questions on Colab (and regenerate what fails)

| | |
| --- | --- |
| **Step** | P2.4 (Run the automatic checks), at M0 scale. `v0b` has one writer, so GLM 5.2 checks its own seeds (`--checker own`, decided 2026-11-10) |
| **Produces** | The `checks` fields in `data/questions_v0b.jsonl` (on Drive); `docs/cards/check_report_v0b.md` (committed, step 6) |
| **Who** | Cedric, or any member with Colab and the Z.ai API key |
| **Time** | First round about 45 minutes: install 3 min, bge-m3 download and load 2 min, then 119 check calls in 38 min on 2026-11-10 (GLM thinks before every call, so an L2 or L3 seed takes 1–4 minutes). Later rounds are shorter: only regenerated seeds get new LLM calls. Usually 2–3 rounds |
| **Cost** | First round about ₱60 (US$0.95): 119 calls, tokens in 50,522, out 18,303, thinking 180,759 on 2026-11-10, at Z.ai's 2026-11-06 prices. Thinking is most of it. Later rounds cost in proportion to the seeds regenerated |
| **Written for** | Tag `m0-p2.4e` (see *Before you start*) |
| **You need** | [RS-05b](RS-05b-questions-v0b-one-writer.md) done and its `v0b` files on Drive; Colab with a GPU; the Z.ai API key |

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

The plan was for the **other** writer to run the LLM checks, so no writer passes its own work. `v0b` has one writer: MiniMax M3 could not be paid for, so GLM 5.2 wrote every seed (decided 2026-11-10). There is no other writer to ask, so GLM checks its own seeds (`--checker own`). A model tends to go easy on its own work, so answerability and necessity may pass more often here than they should. The check report says so in its first paragraph, and the two blind raters (RG-03) are the independent check.

Each seed gets a status:

- **PASS:** every check passed.
- **REGENERATE:** a check failed. A failed answerability redoes Stage A and B; any other failure redoes Stage B only.
- **RELABEL:** necessity failed, so the seed becomes L1 on the one article that was enough.
- **DROP:** still failing on the third try, or only the court decision was enough.

## Before you start

The notebook installs the code at a tag. It must be `m0-p2.4e`, which adds the one-writer version (`questions reassign` and `check --checker own`, 2026-11-10) on top of `m0-p2.4d` (the cut-off guard and full error messages). Leave `m0-p2.4`, `m0-p2.4b`, `m0-p2.4c` and `m0-p2.4d` as they are: a tag is never moved or reused. On your laptop, after that change is merged:

```powershell
git checkout main
```

```powershell
git pull
```

```powershell
git tag m0-p2.4e
```

```powershell
git push origin m0-p2.4e
```

On Drive, the folder `lexroute-ph/` must hold, at the same paths as the repository:

- `data/questions_v0b.jsonl` and `data/qgen_calls_v0b.jsonl`, the latest from RS-05b. Check the SHA-256 matches your RS-05b report.
- `data/statutes_v0c.jsonl` and `data/decisions_v0c.jsonl`.
- `index/bm25_v0c/` (optional: it gives the out-of-scope hits in the report).
- `configs/` copied from the repository at the tag, with the writers' `api_model` and `base_url` filled in.

In Colab's sidebar → **Secrets** (key icon), add `ZAI_API_KEY` and switch on notebook access. No OpenRouter key is needed: `v0b` has no MiniMax seeds. (`GH_TOKEN` too, if the repository is private.)

## Steps

### 1. Open the notebook

In Colab, **File → Open notebook → GitHub**, paste `ac-navalta/lexroute-ph`, pick `notebooks/colab_questions.ipynb`. Choose a GPU runtime (**Runtime → Change runtime type**). In cell 2, check `TAG = "m0-p2.4e"` and `VERSION = "v0b"`.

### 2. Run cells 1–5

**Expect:**

- cell 4 prints the GPU name, then `lexroute 0.1.0 at m0-p2.4e <commit>`. **Check the tag before going on.**
- cell 5 prints `ZAI_API_KEY is set`, never the key itself.

### 3. Run cell 6, the check

> **Predict first (Q1):** about how many check calls does one L3 seed cost with `--checker own`?

**Expect**, first the plan:

```
check: 55 of 55 seeds to check; this run: 55; LLM checks for 50 (checker own, backend api)
```

There are 50 seeds with LLM checks, because out-of-scope seeds have none. Then one line per finished seed, with a moving bar under it for the seed being checked (Colab shows the bar, as a terminal does; your times will differ):

```
 ✓ S0001 (glm-5.2)  5 s  band mid (hit); votes in
 ✓ S0002 (glm-5.2)  42 s  band low (hit); votes in
 ⠴ S0003 (glm-5.2)  checking… ━━━━━━━  2/55   4% • 0:00:47 • about 40 min left
```

`band low (hit)` names the band the counter measured; `hit` means it is the seed's target, `miss` that it isn't (the seed will be regenerated, Stage B only). A seed whose vote call failed shows a red ✗ with `a vote call failed (rerun to retry it)`, and the run carries on. The time left is the bar's own estimate from the seeds so far; it shrinks once the run reaches the L1 seeds, which need one call. After the last seed, `near-duplicates: comparing every pair of questions ...` (a minute or two on the GPU), then:

```
checked 55; 0 left. Status: PASS N, REGENERATE N, RELABEL N, DROP N, not checked 0
  glm-5.2: PASS N, REGENERATE N, RELABEL N, DROP N
calls and tokens this run:
  glm-5.2: N calls; tokens in N, out N, thinking N
wrote docs/cards/check_report_v0b.md
```

Only `glm-5.2` appears. A `minimax-m3` line means the wrong version is on Drive: stop and report. If you see `error: this version has one writer (glm-5.2), so no other writer can run the checks; use --checker own`, cell 2's `COMMAND` is missing `--checker own`. If a call fails three times you'll see `LLM check failed: S00NN: …`. That seed stays unchecked (`not checked 1`). Rerun cell 6: it only redoes what's missing.

### 4. Regenerate, then check again (repeat until nothing is left to redo)

**If REGENERATE is 0 and RELABEL is 0, skip to step 5.** Otherwise:

1. **RELABEL only:** rerun cell 6. A relabelled seed needs no new generation; the next check decides it.
2. **REGENERATE:**
   - Copy `data/questions_v0b.jsonl` and `data/qgen_calls_v0b.jsonl` from Drive back to your laptop's `data\`. The check changed them, so use these copies, not your old ones.
   - On the laptop:

     ```powershell
     uv run lexroute questions stage-a --version v0b
     ```

     ```powershell
     uv run lexroute questions stage-b --version v0b
     ```

     Stage A redoes only the seeds whose answerability failed; Stage B redoes every REGENERATE seed. Each prints `… N of 55 seeds to do …`.
   - Copy both files back to Drive and rerun cell 6.

The file moves one way at a time: laptop → Drive → Colab → Drive → laptop. Never edit it in two places at once. Each seed has at most 3 tries, then it is DROP, so this ends after at most two rounds of regeneration.

### 5. Look at the report

Open `docs/cards/check_report_v0b.md` on Drive. Its first paragraph says `This version has one writer, so the LLM checks that count are glm-5.2's own`. It has:

- the status and pass rate per writer;
- the target × measured band table;
- L3 seeds by fallback or cues segmentation (D3);
- near-duplicate pairs;
- relabels and drops;
- the top-10% overlap questions;
- the out-of-scope questions with their top BM25 hits.

### 6. Commit the report

Copy `check_report_v0b.md` into the repository's `docs\cards\`, then:

```powershell
git switch -c rs-06-check-v0b
```

```powershell
git add docs/cards/check_report_v0b.md
```

```powershell
git commit -m "P2.4: M0-scale check report (RS-06)"
```

```powershell
git push -u origin rs-06-check-v0b
```

Open a PR. Copy the final `data/questions_v0b.jsonl` to your laptop too, because RS-07 pushes it to the sheet.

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

Three: 1 answerability call with all its sources, then up to 2 necessity calls (the article alone, then the decision's passages alone). An L1 seed costs 1 (answerability only), an out-of-scope seed none. So about 115 calls in all (the first round on 2026-11-10 made 119: a reply that fails the format check is retried): 17 L1 seeds × 1 and 33 L2 and L3 seeds × 3. Necessity stops early when the first source alone is enough. With two writers and `--checker all` it would have been twice that, because each writer would also check the other's seeds.
</details>
