# RS-05b: Move the M0-scale questions to `v0b`, with GLM 5.2 as the only writer

| | |
| --- | --- |
| **Steps** | P2.1 (a new version with one writer), then P2.2 and P2.3 (Stage A and B) for the 27 seeds MiniMax M3 was going to write, at M0 scale |
| **Produces** | `data/generation_plan_v0b.csv`, `data/questions_v0b.jsonl` and `data/qgen_calls_v0b.jsonl` (none committed; copied to Drive at the end). The `v0` files are not changed |
| **Who** | Cedric. The calls cost money, so only one person runs them |
| **Time** | About 45 minutes: 27 Stage A calls and 54 Stage B calls, each a few seconds to a minute |
| **Cost** | About what GLM's first 28 seeds cost in RS-05 (the Z.ai console shows it). Step 5 checks it on 2 seeds before you spend the rest |
| **Written for** | `main` with the 2026-11-10 PR merged (`questions reassign`); `git pull` after it merges |
| **You need** | RS-05 done for GLM: `data\generation_plan_v0.csv`, `data\questions_v0.jsonl` and `data\qgen_calls_v0.jsonl` on your laptop, with GLM's 28 seeds through Stage A and B; the Z.ai API key with credit. No OpenRouter key |

## What this run does

The plan was two writers, half the seeds each. OpenRouter, the only route to MiniMax M3 the team can pay for, has declined every card since 2026-11-07, so on 2026-11-10 the team decided that GLM 5.2 writes all 55 M0 seeds (Design, *At M0 scale, one writer*).

A data version is never changed once written, so this makes a new one, `v0b`, in two parts:

- **`questions reassign`** reads `v0` and writes `v0b`. The 28 seeds GLM already wrote are **kept**: copied whole, with their call-log lines. The 27 seeds that were MiniMax's are **reassigned**: same seed ID, articles, persona, level and band, but the writer is now GLM and the seed is empty again. No call is made, so this part costs nothing.
- **Stage A and B** then run on `v0b`. Only the 27 empty seeds are to do.

`v0` stays on your laptop and on Drive as the archive: GLM's 28 seeds, and MiniMax's 27 with Stage A only. They are the start of MiniMax's own check if it becomes reachable later.

## Steps

Open PowerShell in your folder (`cd "C:\Users\My PC\Thesis\lexroute-ph"`), then `git checkout main`, `git pull`, `uv sync`.

### 1. Write down `v0`'s fingerprint

```powershell
(Get-FileHash data\questions_v0.jsonl).Hash
```

Copy the result into your notes. Step 3 must leave it the same. If `v0` isn't on Drive yet, copy `data\generation_plan_v0.csv`, `data\questions_v0.jsonl` and `data\qgen_calls_v0.jsonl` to the Drive folder `lexroute-ph/data/` now.

### 2. Dry run

> **Predict first (Q1):** GLM made one Stage A call and two Stage B calls for each of its 28 seeds. If none needed a retry, how many call-log lines will be copied into `v0b`?

```powershell
uv run lexroute questions reassign --from v0 --to v0b --writer glm-5.2 --dry-run
```

**Expect** (the two call-log numbers can be higher: a retried call adds a line):

```
reassign v0 -> v0b: every seed's writer becomes glm-5.2
  kept as they are: 28 seeds (glm-5.2: Stage A 28, Stage B 28)
  to write again:   27 seeds (were minimax-m3 27; their Stage A and questions are not copied)
  call log: 84 of 112 lines copied (the kept seeds' calls)
would write data\generation_plan_v0b.csv
would write data\questions_v0b.jsonl
would write data\qgen_calls_v0b.jsonl
```

**Stop and report** if the first two counts are not 28 / 28 / 28 and 27. `Stage B 26`, for example, means two of GLM's seeds have no questions yet: finish RS-05's Stage B for GLM first (`uv run lexroute questions stage-b --version v0 --writer glm-5.2`).

### 3. Make `v0b`

```powershell
uv run lexroute questions reassign --from v0 --to v0b --writer glm-5.2
```

**Expect** the same four lines, then:

```
wrote data\generation_plan_v0b.csv (sha256 …)
wrote data\questions_v0b.jsonl (sha256 …)
wrote data\qgen_calls_v0b.jsonl (sha256 …)
v0 is unchanged
```

The command compares `v0`'s fingerprints before and after, and prints `v0 is unchanged` only if they match. Confirm it yourself: run step 1's command again and compare with your note.

If you run the command a second time, it refuses with `… already exists; versions are never overwritten`. That is the rule working, not a fault.

### 4. Stage A, dry run

```powershell
uv run lexroute questions stage-a --version v0b --dry-run
```

**Expect:**

```
Stage A: 27 of 55 seeds to do (glm-5.2 27); this run: 27; backend api
would update data\questions_v0b.jsonl and append to data\qgen_calls_v0b.jsonl
```

No `minimax-m3` appears anywhere from here on. If it does, stop and report.

### 5. The first 2 seeds, and the cost check

```powershell
uv run lexroute questions stage-a --version v0b --limit 2
```

**Expect** (your token numbers will differ; the progress lines are as in RS-05):

```
Stage A: 27 of 55 seeds to do (glm-5.2 27); this run: 2; backend api
Stage A: 2 done, 0 failed, 25 left; saved data\questions_v0b.jsonl
calls and tokens this run:
  glm-5.2: 2 calls; tokens in 1,612, out 410, thinking 2,034
```

**Work out the cost of those calls,** as in RS-05 step 4:

₱ = (tokens in × 1.40 + (out + thinking) × 4.40) ÷ 1,000,000 × 63

Use the prices on Z.ai's page today (US$1.40 in / $4.40 out per million tokens on 2026-11-06). With the example above, that is ₱0.82 for 2 calls.

- **Continue** if one Stage A call costs under about ₱1.
- **Stop and report** if it is far above that.

### 6. The rest of Stage A

```powershell
uv run lexroute questions stage-a --version v0b
```

**Expect:** `Stage A: 25 of 55 seeds to do (glm-5.2 25); …`, then `Stage A: 25 done, 0 failed, 0 left; saved data\questions_v0b.jsonl` and one tokens line, for `glm-5.2`.

- **If a seed fails,** you'll see `S00NN: no usable reply after 3 tries (<why>)`. The other seeds are saved. Run the same command again: it does only what is missing. If the same seed fails again, report it with the reason.
- **If it stops** with `stopped: …`, the finished seeds are saved. A stop that says `the reply was cut off at the 16,384-token limit` is new since 2026-11-09: report it with the whole line.

### 7. Stage B: 2 seeds, then the rest

```powershell
uv run lexroute questions stage-b --version v0b --limit 2
```

```powershell
uv run lexroute questions stage-b --version v0b
```

**Expect:** `Stage B: 27 of 55 seeds to do (glm-5.2 27); this run: 2; …` and `Stage B: 2 done, 0 failed, 25 left`, then `Stage B: 25 done, 0 failed, 0 left`, each with its tokens line. Stage B makes 2 calls per seed, so the last run shows `glm-5.2: 50 calls`.

## Checks

1. **Every seed is GLM's.** Both counts must match:

   ```powershell
   (Select-String -Path data\questions_v0b.jsonl -Pattern '"writer": "glm-5.2"').Count
   ```

   ```powershell
   (Select-String -Path data\questions_v0b.jsonl -Pattern '"writer": "minimax-m3"').Count
   ```

   *Right if* the first prints `55` and the second `0`.
2. **A kept seed is the same as in `v0`.** Open `data\questions_v0b.jsonl` (Alt+Z wraps lines) and find a seed whose `history` ends with `kept from v0 in v0b (writer glm-5.2)`. Find the same `seed_id` in `data\questions_v0.jsonl`. *Right if* the situation and both questions are word for word the same.
3. **A reassigned seed is new.** Find a seed whose `history` holds `reassigned from minimax-m3 to glm-5.2 (v0 to v0b)`. *Right if* its `spec.source_units`, `persona` and `fil_band_target` are the same as in `v0`, its situation is different from `v0`'s, and every entry in its `provenance.calls` says `"model": "glm-5.2"`.
4. **Read 5 of the 27 new seeds,** one of them out of scope, against RS-05's five checks (plain situation with no legal terms; the English question uses only the situation's facts; the Filipino reads like a person typed it; the persona fits; an out-of-scope seed says it falls outside the sources).
5. **`v0` is unchanged:** step 1's fingerprint, taken again, matches your note.

## If something doesn't match

Stop and file a Run report if:

- step 2's counts are not 28 kept and 27 to write again;
- step 3 does not end with `v0 is unchanged`, or `v0`'s fingerprint differs;
- `minimax-m3` shows in any Stage A or Stage B line;
- the cost in step 5 is far above the estimate;
- a seed fails twice in a row.

## Report

**Issues → New issue → Run report.**

- The commit you ran (`git rev-parse --short HEAD`).
- The screen output of steps 2, 3 and 5–7, with every tokens line, and your cost calculation.
- The five checks.

Then copy `data\generation_plan_v0b.csv`, `data\questions_v0b.jsonl` and `data\qgen_calls_v0b.jsonl` to the Drive folder `lexroute-ph/data/`. Note the SHA-256 of `questions_v0b.jsonl` (`(Get-FileHash data\questions_v0b.jsonl).Hash`): RS-06 starts from exactly that file.

## Answers

<details><summary>Q1</summary>

28 × 3 = 84. Only the kept seeds' lines are copied. MiniMax's lines (27 Stage A calls, plus the one refused for lack of credit) stay in `v0`'s log, which is why the second number is larger. `v0b`'s log then grows by 27 + 54 = 81 lines in steps 5–7, to 165 if nothing is retried.
</details>
