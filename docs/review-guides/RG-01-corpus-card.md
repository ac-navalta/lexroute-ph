# RG-01: Review the v0c corpus card

| | |
| --- | --- |
| **Step** | P1.7 (Write the corpus data card). Done when all three members have looked it over |
| **Reviewed** | [`docs/cards/corpus_card_v0c.md`](../cards/corpus_card_v0c.md), the M0 corpus (written by run sheet [RS-02](../runsheets/RS-02-v0c-reparse.md)) |
| **Who** | Each of the three members, separately |
| **Time** | About 45 minutes |
| **You need** | A browser. The card is readable on GitHub; for check 5 you also need the v0c data from [RS-02](../runsheets/RS-02-v0c-reparse.md) |

## Why this check matters

The corpus card is the description of the library in your Methodology chapter: what sources,
which dates, how many articles and decisions, and what's missing. Every number in it was
computed from the files, but a person has to confirm the numbers mean what the card says, and
that the gaps are described honestly. The panel will read these gaps as your limitations.

## What you look at

Open the card on GitHub. Its sections, top to bottom:
- **Files:** the data files with their fingerprints.
- **Sources:** the LawPhil pages used.
- **Counts:** statutes and decisions by book, validity, month and division.
- **Citing decisions per Code book.**
- **Indexes.**
- **Known gaps** and **Team notes:** what's missing and why.

## The checks

1. **Sources.** Open each URL in *Sources*: the Civil Code (RA 386) and the Family Code (EO 209,
   used only for its repealing clause). Decisions come from `www.lawphil.net`.
   *Right if:* each link opens the law the card names.

2. **Date window.** In *Decisions*, find the first and last decision dates and the month table.
   Open LawPhil's [2026 year page](https://www.lawphil.net/judjuris/juri2026/juri2026.html).
   *Right if:* the months the card has for 2026 are the months LawPhil lists (January, February,
   April and August when v0b was built). Also open June 2025: LawPhil listed a single G.R.
   decision, matching the card's 1.
   Two things are not errors. The card is a snapshot of LawPhil on 2026-11-03, so months or
   decisions LawPhil added later are "LawPhil changed", not a card mistake; note them, since
   they matter for the v1 crawl. And the month table counts decisions by their **decision
   date**, while LawPhil groups them by listing page, so a decision listed on one month's page
   but dated in another counts under its date.

3. **Repealed articles.** The card says 269 Civil Code articles are `repealed`, taken from the
   Family Code's repealing clause. Open the Family Code page on LawPhil (EO 209, the second
   link in *Sources*) and read Article 253.
   *Right if:* the Titles of Book I it repeals are the ones the card lists under *Validity
   notes* (III, IV, V, VI, VIII, IX, XI, XV), and all 269 repealed units are in Book I, as the
   *Statutes by book and validity* table shows. Note any article you think is wrongly marked.

4. **Citing decisions.** The card says 78 of 293 decisions cite at least one Civil Code article,
   most of them in Book IV (Obligations and Contracts).
   *Right if:* this matches what you'd expect for Supreme Court decisions. It also tells P2.1
   which Code books the M0 questions should come from. Say whether you agree.

5. **One decision, end to end** (needs the data). Pick any line in
   `data\decisions_meta_v0c.jsonl`, open its `source_url` in a browser, and compare: G.R.
   number, date, division, ponente, and the case title (`caption`).
   *Right if:* all five match the page.

6. **Known gaps.** Read *Known gaps* and *Team notes*.
   *Right if:* each gap is explained clearly enough that a panelist would understand it. Note any
   gap you think is missing, and give your view on the open items: the five other
   letter-prefixed G.R. rows, and the 17.4% fallback decisions.

## Known issues (don't report these as new)

- v0c is v0b's saved pages re-parsed with the fixed parser, so it has the same 293 decisions
  and the same gaps. Its crawl log, `scrape_log_v0c.csv`, is a copy of v0b's, with the same
  fingerprint. That's on purpose: it lists the pages v0c was built from.
- The card's re-parse section shows 0 changes, because v0c was built with today's code. To see
  what the fixes changed, compare with `corpus_card_v0b.md` (RS-02 step 7).
- 2026 is partial on LawPhil itself (March, May–July and September–December are missing there).

## Record

Open **Issues → New issue → Review report**, with guide `RG-01`, and fill in:

| Check | OK? | Notes |
| --- | --- | --- |
| 1 Sources | | |
| 2 Date window | | |
| 3 Repealed articles | | |
| 4 Citing decisions | | |
| 5 One decision (which one?) | | |
| 6 Known gaps; your view on the open items | | |

Once your report is in, your box in the card's *Review* section is ticked with a link to it.
