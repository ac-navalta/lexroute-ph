# RS-04: Plan the M0-scale questions on your laptop

| | |
| --- | --- |
| **Step** | P2.1 (Plan the generation sample), at M0 scale |
| **Produces** | `data/generation_plan_v0.csv` and `data/questions_v0.jsonl` on your laptop (not committed; copied to Drive in step 6) |
| **Who** | Cedric (the Questions lead's run). Any member can repeat it to check the fingerprints |
| **Time** | About 20 minutes. The command takes seconds; most of the time is checking by eye |
| **Written for** | `main` with the merge that adds `questions plan` (Session 4, 2026-11-06) or later |
| **You need** | The v0c corpus from RS-02 in `data\`: `statutes_v0c.jsonl`, `decisions_meta_v0c.jsonl`, `decisions_v0c.jsonl`, `graph_v0c.json`; and `index\bm25_v0c\` (for the out-of-scope check). No internet is used |

## What this run does

It draws the 55 seeds of the M0 question set from v0c: 50 in scope and 5 out of scope. A seed is the plan for one English-and-Filipino question pair: its level, its source article(s), its persona, its question type, its Filipino target band and its writer. Nothing is generated yet; Stage A and B come in RS-05.

The rules are fixed in Build specs (*M0 seed grid*, *M0 Code books*, *Personas*, *Out-of-scope topics*):

- L1 / L2 / L3 = 17 / 17 / 16 seeds, from Books IV, III and II.
- Each level spread over the three bands, and over the books by quota.
- Writers alternating within each level × band × book cell (25 / 25), plus 5 out-of-scope seeds (3 / 2).
- A different primary article for every seed.
- The same random seed (2026) always gives the same files, byte for byte.

Seed IDs are numbered in a shuffled order, so an ID says nothing about its writer (raters stay blind).

## Steps

Open PowerShell in your `lexroute-ph` folder (`cd "C:\Users\My PC\Thesis\lexroute-ph"`; the quotes matter because of the space). Then `git checkout main`, `git pull`, `uv sync`.

### 1. Dry run

> **Predict first (Q1):** the corpus card says Book II has 9 citing decisions and 25 articles cited. The plan needs 3 Book II L3 seeds, each with its own article. Can it fall short?

```powershell
uv run lexroute questions plan --version v0 --corpus v0c --n 50 --books IV,III,II --writers glm-5.2,minimax-m3 --dry-run
```

**Expect** (the numbers marked *N* are new; every other number must be exactly as shown):

```
corpus v0c; books IV, III, II; writers glm-5.2, minimax-m3; seed 2026
eligible articles (not repealed, 20+ words): Book IV N, Book III N, Book II N
pool L1: IV N, III N, II N
pool L2: IV N, III N, II N
pool L3: IV N, III N, II N
seeds: 55 (50 in scope + 5 out of scope)
  L1: 17  books IV 7 / III 5 / II 5  bands low 6 / mid 6 / high 5
  L2: 17  books IV 7 / III 5 / II 5  bands low 6 / mid 5 / high 6
  L3: 16  books IV 10 / III 3 / II 3  bands low 5 / mid 6 / high 5
writers: glm-5.2 25 + 3 out of scope, minimax-m3 25 + 2 out of scope
question types: definition 13, permission 13, procedure 12, consequence 12
personas: IV borrower N; IV buyer N; …; II neighbour N
L3 decisions: cues N, fallback N
shortfall: none
out-of-scope topics, top 5 BM25 hits (a reviewer confirms none governs them):
  <topic>: CC-… (score), GR-…:ruling:… (score), …
  … (five topics)
would write data\generation_plan_v0.csv
would write data\questions_v0.jsonl
```

- A line `(N article-decision links left out: no passage of the decision cites the article)` may appear under the pools. That's expected: a decision can cite an article only in a footnote that no passage carries (D6).
- `L3 decisions: cues N, fallback N` is the number D3 asked for: how many L3 seeds use a decision whose passages were labelled by the fallback rule. Write it in your report.
- **If you see `SHORTFALL: …` instead of `shortfall: none`, stop and report it.** The plan still works (it takes what exists), but the M0 grid changes, and that is a team decision.

### 2. The real run

```powershell
uv run lexroute questions plan --version v0 --corpus v0c --n 50 --books IV,III,II --writers glm-5.2,minimax-m3
```

**Expect:** the same lines as step 1, ending with:

```
wrote data\generation_plan_v0.csv (sha256 <64 hex characters>)
wrote data\questions_v0.jsonl (sha256 <64 hex characters>)
```

Copy both fingerprints into your report. Running the command a second time must fail with `already exists; versions are never overwritten`.

### 3. Same seed, same files

This proves the draw is reproducible. It writes a throwaway copy, `v0r`, then deletes it.

```powershell
uv run lexroute questions plan --version v0r --corpus v0c --n 50 --books IV,III,II --writers glm-5.2,minimax-m3
```

```powershell
(Get-FileHash data\generation_plan_v0.csv).Hash -eq (Get-FileHash data\generation_plan_v0r.csv).Hash
```

```powershell
(Get-FileHash data\questions_v0.jsonl).Hash -eq (Get-FileHash data\questions_v0r.jsonl).Hash
```

**Expect:** `True` twice. Then delete the copy (only the `v0r` files):

```powershell
Remove-Item data\generation_plan_v0r.csv, data\questions_v0r.jsonl
```

### 4. Look at the plan

Open `data\generation_plan_v0.csv` in VS Code (or Excel: *Data → From Text/CSV*). Columns: `seed_id, writer, level, source_units, primary_article, persona, question_type, book, topic, fil_band_target, out_of_scope, segmentation`. A FAKE example row:

```
S0007,minimax-m3,L3,CC-9001;GR-000001,CC-9001,tenant,permission,IV,,mid,false,cues
```

## Checks

1. **L3 pairs are real links.** Pick 3 L3 rows. For each, search the `GR-…` ID in `data\decisions_meta_v0c.jsonl` (Ctrl+F). *Right if* its `cites` list contains the row's `CC-…` article.
2. **L2 pairs are real cross-references.** Pick 2 L2 rows. Search `"unit_id": "CC-…"` (the primary article) in `data\statutes_v0c.jsonl`. *Right if* its `cross_refs` contains the second article.
3. **Personas fit the article.** Pick 3 Book IV rows and look up each primary article's `title` in `statutes_v0c.jsonl`. *Right if* Title VIII (Lease) has tenant or landlord, Title VI (Sales) buyer or seller, Title XI (Loan) borrower or lender, and other titles any Book IV persona.
4. **Out-of-scope hits govern nothing.** Read the five topics' top hits from step 1 (look up a few IDs). *Right if* none of them actually rules on the topic. A hit that only shares a word ("renewal" of a lease) is fine.
5. **No two rows share a primary article.** In Excel, sort by `primary_article`. *Right if* no value repeats (blank for the 5 out-of-scope rows).

## If something doesn't match

Stop and file a Run report if:

- a count marked "exactly" in step 1 differs;
- a `SHORTFALL` line appears;
- step 3 prints `False`;
- an L3 decision doesn't cite its article, or an L2 pair isn't a cross-reference.

## Report

**Issues → New issue → Run report.**

- Paste the screen output of step 2.
- Give both fingerprints, the `True`/`True` from step 3, and the five checks (ok or what you saw).

Then copy `data\generation_plan_v0.csv` and `data\questions_v0.jsonl` to the Drive folder `lexroute-ph/data/`.

## Answers

<details><summary>Q1</summary>

It can, but it is unlikely. The plan needs 3 Book II articles that each have a citing decision with a passage that cites them. The card's 25 cited Book II articles leave plenty of room. The draw also prefers decisions not used yet, so the 3 seeds usually come from 3 different decisions. A shortfall would mean that most Book II citations sit only in footnotes no passage carries.
</details>
