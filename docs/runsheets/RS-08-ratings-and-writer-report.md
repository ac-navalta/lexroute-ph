# RS-08: Pull the blind ratings and write the writer report (gate G2a)

| | |
| --- | --- |
| **Step** | P2.4a (Writer and band check), steps 2–4 |
| **Produces** | `review.ratings` and the settled review values in `data/questions_v0b.jsonl`; `docs/cards/writer_check_v0b.md` (committed) |
| **Who** | Cedric, after all three members have rated with RG-03 |
| **Time** | About 15 minutes, plus a second short rating round if some ratings disagree |
| **Written for** | `main` with Session 4 merged, or later |
| **You need** | RS-07 done; the three members' Review reports from RG-03 |

## What this run does

It reads the three `rate_` tabs back into the seed file and settles each seed:

- **Naturalness, per language:** reject if the raters agree it's a reject; otherwise fix if any rater said fix, or pass.
- **Equivalence:** settled when both raters give the same answer.
- **Disagreements** (on a reject, or on equivalence) go to the third member, and the majority of three settles them.

Then it applies the writer rule MS2, fixed before any seed was generated. A writer is used if it clears all five bars:

| Bar | Must be |
| --- | --- |
| Seeds passing all six checks on the first try | ≥ 60% |
| Tries per accepted seed | ≤ 2.0 |
| Filipino questions in their band within two tries | ≥ 80% |
| Rejected as unnatural, in each language | ≤ 15% |
| Pairs equivalent | ≥ 85% |

The first three bars come from the checks (RS-06), the last two from the ratings.

## Steps

`cd "C:\Users\My PC\Thesis\lexroute-ph"`, `git checkout main`, `git pull`, `uv sync --extra sheets`.

**For the `v0d` rerun, change every `v0b` below to `v0d`** (RS-10, *After this sheet*), and check that `.env`'s `LEXROUTE_SHEET_ID` is the `v0d` sheet's ID. A command with the wrong version or the wrong sheet now stops with `… may point to another version's sheet; nothing written` instead of writing.

### 1. Pull the ratings

```powershell
uv run lexroute sheet pull --version v0b --tab rate --raters CN,LC,EE
```

**Expect:**

```
N seeds changed
waiting for ratings: 0
need a settling vote: K (S00..., S00...): run `sheet push --tab rate` to add them
```

- **If `waiting for ratings` is not 0,** it lists the seeds whose two ratings aren't both complete. Ask the member to finish, then pull again.
- **If a cell isn't a dropdown value** (say `ok` instead of `pass`), the pull stops with the tab and row, and writes nothing. Fix that cell and pull again.

### 2. If K > 0: the settling round

```powershell
uv run lexroute sheet push --version v0b --tab rate --raters CN,LC,EE
```

This adds each disputed seed at the end of the third member's tab, still blind. When they've rated those rows, pull again (step 1). **Expect** `need a settling vote: 0`.

### 3. The writer report

```powershell
uv run lexroute questions report --version v0b --by writer
```

**Expect** one block for the one writer of `v0b` (GLM 5.2, decided 2026-11-10), then the decision, then the file:

```
glm-5.2:
  First-try pass (>= 60%): N% (clears)
  Tries per accepted seed (<= 2.0): N (clears)
  Filipino in band within two tries (>= 80%): N% (clears)
  Rejected as unnatural, each language (<= 15%): EN N%, FIL N% (clears)
  Pairs equivalent (>= 85%): N% (clears)
<the decision>
wrote docs\cards\writer_check_v0b.md
```

Each bar ends with `(clears)` or `(MISSES)`. With one writer, the decision is one of three:

- `glm-5.2 clears all five bars: it writes the full-scale seeds. It is the only writer in this version, so any second writer must clear the same bars on its own seeds before it writes any.`
- `glm-5.2 misses a bar: revise the Stage A and B prompts once (new _v2 files), rerun on 20 new seeds, and the team decides.`
- `Not decided yet: N of M accepted seeds still need settled ratings, or a check has not run.` This means a step above is unfinished.

### 4. The band cut-offs (P2.4a step 4)

Open `docs\cards\writer_check_v0b.md`, section *Band hits by target band*.

- **Keep 0.10 and 0.30** if the writer hits every band within two tries and no band is nearly empty.
- **Otherwise** the team adjusts the cut-offs once, records why, and Build specs changes first.

Write the team's band decision in the report.

### 5. Commit the report and back up the file

```powershell
git switch -c rs-08-writer-check-v0b
```

```powershell
git add docs/cards/writer_check_v0b.md
```

```powershell
git commit -m "P2.4a: M0-scale writer check (RS-08)"
```

```powershell
git push -u origin rs-08-writer-check-v0b
```

Open a PR, and copy `data\questions_v0b.jsonl` to Drive.

## Checks

1. *Right if* the report's *Seeds / accepted / rated* row adds up: rated = accepted (the PASS seeds) for the writer.
2. Pick one seed that needed a settling vote. Find it in `data\questions_v0b.jsonl`. *Right if* `review.ratings` has three entries and `review.naturalness` and `review.equivalent` match the majority.
3. Recompute one bar by hand from the check report (RS-06): the first-try pass for one writer, as PASS-on-try-1 ÷ that writer's seeds. *Right if* it matches the writer report.
4. *Right if* the *How lenient* section says `Not measured: glm-5.2 is the only writer, so there is no other writer's vote to compare its own with.` With two writers it would show how often each passed its own seed where the other failed it. That comparison is what `v0b` gives up, and the report's first paragraph says so.

## If something doesn't match

Stop and file a Run report if:

- the report says `Not decided yet` after steps 1–2 finished;
- check 1, 2 or 3 fails.

## Report

**Issues → New issue → Run report.**

- The output of steps 1–3.
- The decision, and the team's band decision with its reason.
- The PR link.

Gate G2a is ticked when the writer decision and the band decision are recorded (Runbook, P2.4a).
