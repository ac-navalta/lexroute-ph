# RS-10: The M0 rerun, part 1: plan and write 20 new seeds (`v0d`, prompt set v2)

| | |
| --- | --- |
| **Steps** | P2.4a step 3 (the one prompt revision): P2.1 plan, then P2.2 and P2.3 (Stage A and B) for questions `v0d`, at M0 scale |
| **Produces** | `data/generation_plan_v0d.csv`, `data/questions_v0d.jsonl` and `data/qgen_calls_v0d.jsonl` (none committed; copied to Drive at the end). The `v0b` files are not changed |
| **Who** | Cedric. The calls cost money, so only one person runs them |
| **Time** | About 30 minutes: 20 Stage A calls (10 s to about a minute each) and 40 Stage B calls (10–40 s each) |
| **Cost** | About ₱25: in RS-05b, GLM's Stage A cost about ₱0.75 a call and Stage B about ₱0.20. The v2 prompts are a little longer. Step 5 checks it on 2 seeds before you spend the rest |
| **Written for** | `main` with the prompt set v2 PR merged; `git pull` after it merges |
| **You need** | `data\questions_v0b.jsonl` and `data\generation_plan_v0b.csv` on your laptop (the final copies from RS-06); the v0c corpus files (`statutes_v0c`, `decisions_meta_v0c`, `decisions_v0c`, `graph_v0c`); the Z.ai API key with credit |

## What this run does

`v0b` missed two writer bars (first-try pass 53%, equivalence 64%; ac-navalta/lexroute-ph#32), so the rule allows one prompt revision and a rerun on 20 new seeds. This sheet makes those 20 seeds as a new questions version, **`v0d`** (there is no questions `v0c`; the name was skipped so it can't be confused with corpus `v0c`).

- **`questions plan --after v0b --prompts v2`** draws 20 new seeds from corpus v0c. It reads `v0b` only to skip its primary articles and to number the new seeds after it (S0056–S0075). Nothing is copied from `v0b`. It is offline and costs nothing.
- **Stage A and B** then write the seeds with prompt set v2. The new part is the **brief**: Stage A writes `ask` (what the person wants to know) and 2–3 `key_facts` (the facts the answer depends on), and both Stage B calls get it. The English and the Filipino should now ask the same thing.

After this sheet, `v0d` goes through the same checks, sheet, rating and report as `v0b` (*After this sheet*, below).

## Steps

Open PowerShell in your folder (`cd "C:\Users\My PC\Thesis\lexroute-ph"`), then `git checkout main`, `git pull`, `uv sync`.

### 1. Write down `v0b`'s fingerprint

```powershell
(Get-FileHash data\questions_v0b.jsonl).Hash
```

Copy the result into your notes. Step 3 must leave it the same: the plan only reads `v0b`.

### 2. Dry run

> **Predict first (Q1):** the PR's pool count found 152, 23 and 25 L3 pairs in Books IV, III and II, with 111, 15 and 20 left after the quote filter. How many pairs per book will the plan say it left out?

```powershell
uv run lexroute questions plan --version v0d --corpus v0c --n 20 --books IV,III,II --writers glm-5.2 --after v0b --prompts v2 --dry-run
```

**Expect** (the `personas` and `L3 decisions` lines depend on the draw, so yours will differ from any example; every other count is exact, except as noted):

```
corpus v0c; books IV, III, II; writers glm-5.2; seed 2026; prompt set v2
eligible articles (not repealed, 20+ words): Book IV 996, Book III 390, Book II 276
pool L1: IV 996, III 390, II 276
pool L2: IV 216, III 49, II 18
pool L3: IV 111, III 15, II 20
  (prompt set v2: L3 pairs left out because every citing passage quotes 12+ words of the article: IV 41, III 8, II 5)
after v0b: 50 primary articles not drawn again; seed IDs S0056-S0075
seeds: 20 (20 in scope + 0 out of scope)
  L1: 7  books IV 3 / III 2 / II 2  bands low 3 / mid 2 / high 2
  L2: 7  books IV 3 / III 2 / II 2  bands low 2 / mid 3 / high 2
  L3: 6  books IV 4 / III 1 / II 1  bands low 2 / mid 2 / high 2
writers: glm-5.2 20 + 0 out of scope
question types: definition 5, permission 5, procedure 5, consequence 5
personas: …
L3 decisions: cues …, fallback …
shortfall: none
would write data\generation_plan_v0d.csv
would write data\questions_v0d.jsonl
```

- `eligible articles`, `pool L1` and `pool L2` are the same as in RS-04 (ac-navalta/lexroute-ph#20).
- The `pool L3` and `left out` numbers may differ from the PR's count by one or two. The count split words slightly differently, for example around accented letters.
- `after v0b` can say **51** instead of 50. A seed relabelled in RS-06 changed its primary article, and the plan skips both the old one and the new one.
- There is no out-of-scope line: the rerun has no out-of-scope seeds.

**Stop and report** if any grid line (`seeds`, `L1`–`L3`, `writers`, `question types`) differs, if `shortfall` is not `none`, or if the seed IDs are not S0056–S0075.

### 3. Make the plan

Run the same command without `--dry-run`:

```powershell
uv run lexroute questions plan --version v0d --corpus v0c --n 20 --books IV,III,II --writers glm-5.2 --after v0b --prompts v2
```

**Expect** the same lines, then:

```
wrote data\generation_plan_v0d.csv (sha256 …)
wrote data\questions_v0d.jsonl (sha256 …)
```

Run step 1's command again: the `v0b` fingerprint must match your note.

### 4. Stage A, dry run

```powershell
uv run lexroute questions stage-a --version v0d --dry-run
```

**Expect:**

```
Stage A: 20 of 20 seeds to do (glm-5.2 20); this run: 20; backend api
would update data\questions_v0d.jsonl and append to data\qgen_calls_v0d.jsonl
```

### 5. Stage A on the first 2 seeds, then read their briefs

```powershell
uv run lexroute questions stage-a --version v0d --limit 2
```

**Expect** a moving bar with a ✓ per seed, then:

```
Stage A: 2 done, 0 failed, 18 left; saved data\questions_v0d.jsonl
calls and tokens this run:
  glm-5.2: 2 calls; tokens in …, out …, thinking …
```

Cost check: (tokens in × 1.40 + (out + thinking) × 4.40) ÷ 1,000,000 × 63 = pesos for the 2 calls. **Stop if it's over about ₱2.** A failed seed is retried twice; if it still fails, its reason is printed (for example `key fact 2 repeats 8 or more words of a source`). That means the check caught a copy. Report it, but it's not a fault in itself.

Now read the two briefs. This prints each seed's situation, ask and key facts; it only reads the file:

```powershell
@'
import json
for l in open("data/questions_v0d.jsonl", encoding="utf-8"):
    s = json.loads(l)
    a = s.get("stage_a")
    if not a:
        continue
    q = s.get("questions") or {}
    print(f"\n== {s['seed_id']}  {s['spec']['level']}  band {s['spec']['fil_band_target']}")
    print("SITUATION:", a["situation"])
    print("ASK:      ", a.get("ask"))
    for f in a.get("key_facts") or []:
        print("FACT:     ", f)
    for lang in ("EN", "FIL"):
        if q.get(lang):
            print(f"{lang}:{' ' * (9 - len(lang))}", q[lang]["text"])
'@ | uv run python -
```

**Expect** two blocks like this (made up, FAKE):

```
== S0061  L2  band mid
SITUATION: FAKE: I rented a stall at the market and paid three months ahead. The owner sold the building and the new owner says my lease is over.
ASK:       FAKE: Can the new owner make me leave before my three months are up?
FACT:      FAKE: I paid three months ahead
FACT:      FAKE: the building was sold to a new owner
```

*Right if* the ask is one plain question, every fact is in the situation, and there are no legal words (*lessee*, *usufruct*, article numbers).

### 6. The rest of Stage A

```powershell
uv run lexroute questions stage-a --version v0d
```

**Expect** `Stage A: 18 of 20 seeds to do (glm-5.2 18); this run: 18; backend api`, a bar with 18 ✓, then `Stage A: 18 done, 0 failed, 0 left`.

### 7. Stage B: 2 seeds, then the rest

```powershell
uv run lexroute questions stage-b --version v0d --limit 2
```

**Expect** `Stage B: 2 done, 0 failed, 18 left`, with 4 calls on the tokens line (an English and a Filipino question per seed). Then:

```powershell
uv run lexroute questions stage-b --version v0d
```

**Expect** `Stage B: 18 done, 0 failed, 0 left`, with 36 calls.

### 8. Read three pairs against their briefs

Run step 5's script again. Now each block also ends with an `EN:` and a `FIL:` line. Read **S0056, S0057 and one L3 seed**. **Don't rate them**; RG-03 does that blind later. Only check that the code passed the brief through:

- both questions ask what the `ASK` line asks;
- both mention every `FACT`, in their own words;
- the Filipino is not a word-for-word translation of the English.

Write down which seed IDs you read. Like S0005 in RS-05, you will know those three when you rate, so mark them `already seen in RS-10` in their `notes` cells.

### 9. Copy to Drive

Copy `data\generation_plan_v0d.csv`, `data\questions_v0d.jsonl` and `data\qgen_calls_v0d.jsonl` to the Drive folder `lexroute-ph/data/`. Note the fingerprint of the final seed file in your report:

```powershell
(Get-FileHash data\questions_v0d.jsonl).Hash
```

## Checks

1. *Right if* the `v0b` fingerprint is the same before step 3 and after step 3.
2. *Right if* step 3's grid lines match step 2 exactly.
3. *Right if* none of the 20 primary articles is in `v0b`: the script below prints `0 of 20 v0d seeds reuse a v0b primary article`.
4. *Right if* the two briefs (step 5) and the three pairs (step 8) look as described.

For check 3 (it compares the two plan files' `primary_article` columns and only reads them):

```powershell
@'
import csv
rows = lambda v: list(csv.DictReader(open(f"data/generation_plan_{v}.csv", encoding="utf-8")))
old = {r["primary_article"] for r in rows("v0b") if r["primary_article"]}
both = [r["seed_id"] + " " + r["primary_article"] for r in rows("v0d") if r["primary_article"] in old]
print(f"{len(both)} of {len(rows('v0d'))} v0d seeds reuse a v0b primary article", *both)
'@ | uv run python -
```

## If something doesn't match

Stop and file a Run report if:

- a grid line differs, `shortfall` is not `none`, or the IDs are not S0056–S0075;
- the `v0b` fingerprint changed;
- a Stage A or B call costs much more than the cost check;
- a brief has a legal word or a fact that isn't in its situation, or a question leaves out a key fact (step 8).

## Report

**Issues → New issue → Run report.** Paste the output of steps 2, 5, 6 and 7, the two briefs from step 5, the costs, the final fingerprint and the three seed IDs you read in step 8.

## After this sheet

`v0d` then goes through the same three sheets and the review guide as `v0b`. Follow them as written, with these changes:

| Sheet | Change for `v0d` |
| --- | --- |
| [RS-06](RS-06-questions-check.md) (checks, Colab) | **Tag `m0-p2.4f`**: tag `main` after the prompt set v2 PR merges (`git tag m0-p2.4f`, then `git push origin m0-p2.4f`; never move a tag). The notebook's cell 2 already says `TAG = "m0-p2.4f"` and `VERSION = "v0d"`. Copy the three `v0d` files to Drive first. Every `v0b` in the sheet's commands becomes `v0d`. The counts are 20 seeds, not 55, so a round takes about 10–15 minutes |
| [RS-07](RS-07-question-sheet.md) (sheet and rating tabs) | Make a **new** sheet, `LexRoute-PH questions v0d`, and share it with the same service account. In `.env`, set `LEXROUTE_SHEET_ID` to the new sheet's ID, and keep `v0b`'s ID in a comment line (`# v0b: …`), because `v0b`'s sheet is used again when the fix suggestions are applied. Every `v0b` in the commands becomes `v0d`. The `questions` tab has 20 rows and two more columns, `ask` and `key_facts`, after `situation`. The rating tabs hold only the PASS seeds, two raters each: about 13–14 seeds per member if all 20 pass |
| [RG-03](../review-guides/RG-03-blind-rating.md) (blind rating) | Rate your `rate_` tab in the new sheet. Use RG-03's real examples, and write `background only:` in `notes` for a *yes* whose versions differ only in background |
| [RS-08](RS-08-ratings-and-writer-report.md) (ratings and report) | Every `v0b` becomes `v0d`. The report starts with `glm-5.2:` and the five bars, then a line `for comparison with v0b only: pairs equivalent, strict, …`, then the decision: `rerun of v0b with prompt set v2: glm-5.2 clears all five bars` or `… misses <the bars>`, then `The team decides (P2.4a step 3); the rule allows no second revision.` Step 4 (band cut-offs) is not decided again: the cut-offs were kept on 2026-11-11 |

Gate G2a is ticked when the team has decided after the rerun.

## Answers

<details>
<summary>Q1</summary>

IV 41, III 8, II 5: the pairs before the filter minus the pairs left after it (152 − 111, 23 − 15, 25 − 20). The PR's count also found 51, 12 and 5 pairs **with** a quoting passage. Those are more, because a pair with one quoting passage and one clean passage stays in the pool: Stage A just doesn't get the quoting one.

</details>
