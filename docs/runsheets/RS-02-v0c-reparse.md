# RS-02: Build v0c, the corrected M0 corpus, on your laptop

| | |
| --- | --- |
| **Steps** | P1.2, P1.4, P1.5 (re-parse), P1.6 (keyword index and its check), P1.7 (corpus card) |
| **Produces** | `data/*_v0c.*` and `index/bm25_v0c/` on your laptop (not committed); `docs/cards/corpus_card_v0c.md` and `docs/cards/sanity_queries_v0c.md` (committed, step 9) |
| **Who** | Cedric (the Data lead's run). Any member can repeat it to check the fingerprints |
| **Time** | About 15 minutes. Every command takes seconds; most of the time is looking |
| **Written for** | `main` with the merge that adds `--pages-from` (2026-11-05) or later |
| **You need** | RS-01 steps 1–4 done: v0b unpacked into `data\` and its two files checked. No internet is used |

> **Rerun note (2026-11-05).** If you ran step 5 before the *quoted-text* rule was merged and
> got `passed 39 of 40` with a miss on `GR-262376:ruling:2`, delete
> `docs\cards\sanity_queries_v0c.md` (it was never committed), `git pull` on `main`, and run
> step 5 again. Your data, your keyword index and your corpus card stay as they are: the rule
> only changes which 40 cards are drawn for the test.

## What this run does

v0b has known parser bugs. The worst: headings inside the Court's ruling switched the rest of
the ruling to `other`, and one decision got the wrong G.R. number. The code is fixed. This run
**re-parses the same 293 saved pages** with the fixed code into a new version, **v0c**, and
leaves v0b untouched. Nothing is downloaded, so the fixes are the only difference between the
two. v0c becomes the M0 corpus.

The run goes through Stations 2 and 3 of the [repo tour](../Repo-tour.md): cut into cards
(steps 1–3), then index (steps 4–5), then write the card (step 6).

## Steps

Open a terminal in your `lexroute-ph` folder. First `git checkout main`, `git pull`, `uv sync`.

### 1. Statutes

```powershell
uv run lexroute ingest statutes --version v0c
```

**Expect:** `wrote 2270 units to data\statutes_v0c.jsonl; validity {'unverified': 2000, 'repealed': 269, 'amended': 1}`

```powershell
(Get-FileHash data\statutes_v0c.jsonl).Hash.ToLower() -eq "819c4675b554b65a5075f5dabd3f99ab5be95f2bf8170d0380d3d96f21ba4204"
```

**Expect:** `True`. That's v0b's fingerprint: the statute parser didn't change, so the file must
be identical.

### 2. Decisions, from v0b's saved pages

> **Predict first (Q1):** this command reads v0b's list of pages instead of crawling LawPhil.
> Should the number of decisions change? Should the number of passages?

```powershell
uv run lexroute ingest decisions --version v0c --pages-from v0b
```

**Expect** two lines:

```
pages from v0b: copied data\scrape_log_v0b.csv (N rows) to data\scrape_log_v0c.csv
293 decisions, P passages; fallback rate F; 0 duplicates skipped; 0 failed to parse
```

- `N` is the number of rows in v0b's crawl log: 293 fetched pages plus the failed GR-278101,
  so about 295.
- `P` is a little under v0b's 7,920. Where a ruling's sub-headings were splitting it into
  `ruling` and `other` pieces, the pieces now join up.
- `F` should be at or very near v0b's 17.4%. The fixes target headings inside rulings, not
  whether a decision has cue headings at all; the 14 saved pages kept the same rate. Note any
  difference in your report, but it isn't a reason to stop.
- **293 decisions, 0 failed to parse, 0 duplicates skipped** must hold exactly.

### 3. Citation links

```powershell
uv run lexroute ingest links --version v0c
```

**Expect:** `wrote data\graph_v0c.json: A articles cited by decisions, 226 articles with cross-references`.
226 must match v0b (it comes from the statutes). `A` was 152 in v0b; a small change is possible
from the citation fixes.

### 4. Keyword index

```powershell
uv run lexroute index build --version v0c --part bm25
```

**Expect:** `corpus v0c: 2,270 statute units + P decision passages = U units`, then
`bm25: wrote index\bm25_v0c: U entries for U units (OK); …` and three fingerprints. These are new
numbers, so there's nothing to match yet; your Run report records them.

### 5. The index self-test

```powershell
uv run lexroute index sanity --version v0c
```

**Expect:**

```
wrote docs\cards\sanity_queries_v0c.md: added Sample, BM25
sample: 40 units from 10 strata
BM25: U entries for U units; passed 40 of 40; check passed
```

The meaning index's sections are added later, on Colab (RS-03).

### 6. The corpus card

```powershell
uv run lexroute card corpus --version v0c
```

**Expect:** `wrote docs\cards\corpus_card_v0c.md`.

### 7. Compare v0b with v0c, side by side

In VS Code's file list, right-click `docs\cards\corpus_card_v0b.md` → **Select for Compare**,
then right-click `corpus_card_v0c.md` → **Compare with Selected**. Changed lines are
highlighted. Then:

- **Statutes** (*Files* and *Statutes by book and validity*): `statutes_v0c.jsonl` has v0b's
  fingerprint, and the table is identical.
- **Decisions:** 293, the same date window, the same divisions; fallback at or near 17.4%.
- **Passages by segment:** `ruling` goes **up** and `other` goes **down**. That's the main fix.
  Note both numbers.
- **Re-parse section:** "Passages that would change: 0". v0c was built with today's code.
  (v0b's card lists 7 there.)
- **Team notes:** copied from `corpus_notes_v0c.md`, starting "What v0c is".

> **Q2:** `facts` goes down slightly too. Which fix does that?

### 8. Spot-check the bug from RS-01

Open `data\decisions_v0c.jsonl` (Alt+Z for word wrap):

- Search `GR-266039`. **Expect:** no results. The wrong number is gone.
- Search `GR-260233:ruling:72`. **Expect:** the passage starting "In addition, he is ORDERED to
  PAY…", now labelled `ruling`. In v0b it was `GR-266039:other:59`.

### 9. Commit the two cards

These two files are the run's record and go into the repository. Everything under `data\` and
`index\` stays out.

```powershell
git switch -c rs-02-v0c
git add docs/cards/corpus_card_v0c.md docs/cards/sanity_queries_v0c.md
git status
```

**Expect:** `git status` lists exactly those two files under *Changes to be committed*, and
nothing under `data/` or `index/`.

```powershell
git commit -m "P1.7: v0c corpus card and BM25 sanity report (RS-02)"
git push -u origin rs-02-v0c
```

Then open the pull request GitHub offers, and link it in your Run report.

## Checks

- [ ] Step 1: 2,270 units and the fingerprint check prints `True`.
- [ ] Step 2: 293 decisions, 0 failed, 0 duplicates; fallback at or near 17.4%; `P` a little under 7,920.
- [ ] Step 3: 226 articles with cross-references.
- [ ] Step 5: BM25 passed 40 of 40.
- [ ] Step 7: `ruling` up and `other` down against v0b; statutes identical; re-parse shows 0.
- [ ] Step 8: no `GR-266039`; `GR-260233:ruling:72` holds the Court's order.
- [ ] Step 9: only the two card files were committed.

## If something doesn't match

Stop. Don't delete or redo anything: versions are never overwritten, so a rerun of a finished
step will refuse anyway. Open a Run report with the full screen output of the step that went
wrong. A failure here would mean a page parses differently than on the saved test pages, and we
need to see which one.

## Report

**Issues → New issue → Run report**, sheet `RS-02`. Paste the output of steps 1–6, the two
segment counts from step 7 (v0b and v0c), the three fingerprints from step 4, the link to your
pull request, and your answers to Q1 and Q2.

## Answers

<details>
<summary>Open after you've answered</summary>

**Q1.** The decisions stay at 293: same pages, and the fixes didn't make any page fail or
become a duplicate. The passages change. A passage never crosses a segment boundary, so when a
wrongly switched `other` stretch becomes `ruling` again, it joins the `ruling` text around it
and fewer, fuller passages come out.

**Q2.** "Proceedings before the Court" is the Supreme Court's own proceedings, not the lower
courts', so the fixed parser labels it `other` instead of `facts`. In v0b that was 7 passages
in 4 decisions.

</details>
