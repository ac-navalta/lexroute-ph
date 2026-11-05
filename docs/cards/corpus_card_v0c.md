# Corpus card: v0c

Runbook step P1.7 (Build specs: *Corpus data card*). Written by `lexroute card corpus --version v0c` on 2026-11-05 with lexroute 0.1.0 at `56b5984`, from this version's output files only.

## Files

| File | Bytes | Lines | SHA-256 |
| --- | ---: | ---: | --- |
| `data/sources.csv` | 522 | 3 | 39cfdda6fae44eca3e4d425a2cdd5d5423af0808c4b4852ee863aa4bdaad07c3 |
| `data/statutes_v0c.jsonl` | 1,833,142 | 2,270 | 819c4675b554b65a5075f5dabd3f99ab5be95f2bf8170d0380d3d96f21ba4204 |
| `data/scrape_log_v0c.csv` | 56,138 | 295 | d313735dce86e076e37eada11bd7fddd557eca335cfa9a15075651f1d4d204fd |
| `data/decisions_meta_v0c.jsonl` | 1,751,232 | 293 | effff2427319daac8febd79dfb673b05cb36bab24e43fb23380f938f6a1983f4 |
| `data/decisions_v0c.jsonl` | 10,586,819 | 7,900 | 9716cda7ac0a57c9086290d3cee9c72953d7edb5265256ef6dfa005d2b7acd44 |
| `data/graph_v0c.json` | 26,918 | 1,885 | a497273b8dde36492bdb6fdfe7b813849c5b1abbaa859aa82d75d0cd19764cfc |

## Sources

| Source | Law | URL | Retrieved | SHA-256 |
| --- | --- | --- | --- | --- |
| lawphil-ra386 | CC | https://lawphil.net/statutes/repacts/ra1949/ra_386_1949.html | 2026-11-03T17:56:39Z | e4357e2e1c13… |
| lawphil-eo209 | EO209 | https://lawphil.net/executive/execord/eo1987/eo_209_1987.html | 2026-11-03T17:56:43Z | 73f6c4968d48… |

Decision pages: 293 saved from www.lawphil.net, fetched between 2026-11-03T17:57:09Z and 2026-11-03T18:37:32Z (`retrieved_at` of each decision; a page saved by an earlier version keeps its first fetch time).

## Counts by source

| Source | Units | Notes |
| --- | ---: | --- |
| Statute units, CC | 2,270 | 2,270 articles; 0 split parts |
| Decision passages | 7,900 | from 293 decisions |
| **All units** | 10,170 | what the indexes hold |

## Statutes by book and validity

| Book | Units | `amended` | `repealed` | `unverified` |
| --- | ---: | ---: | ---: | ---: |
| CC preliminary (no book) | 36 | 0 | 0 | 36 |
| CC Book I | 377 | 0 | 269 | 108 |
| CC Book II | 298 | 0 | 0 | 298 |
| CC Book III | 444 | 1 | 0 | 443 |
| CC Book IV | 1,096 | 0 | 0 | 1,096 |
| CC final (no book) | 19 | 0 | 0 | 19 |
| **All** | 2,270 | 1 | 269 | 2,000 |

Validity status: **first pass** (Build specs: *First-pass statute validity*): the source's own notes and the Family Code's repealing clause. Every other article is `unverified`; the full check is done at full scale.

Validity notes:

- `amended` (1): As amended by PD No. 1755, Dec. 24, 1980.
- `repealed` (269): Repealed by the Family Code (EO 209), Art. 253 (Titles III, IV, V, VI, VIII, IX, XI, XV of Book I)

## Decisions

- **Date window:** decisions dated 2025-01-14 to 2026-08-26; the last date is the end of this version's coverage.
- **By year:** 2025: 242; 2026: 51.
- **By division:** third: 113; second: 77; en_banc: 55; first: 48.
- **Fallback rate:** 17.4% (51 of 293 decisions).

**Tags** (P1.5)

| Tag | Decisions | Share |
| --- | ---: | ---: |
| Cites at least one Civil Code article (`civil_relevance` > 0) | 79 | 27.0% |
| Criminal caption (`criminal_caption`) | 56 | 19.1% |
| Segmented by heading cues (`segmentation: cues`) | 242 | 82.6% |
| Fallback segmentation (`segmentation: fallback`) | 51 | 17.4% |

**By month**

| Month | Decisions |
| --- | ---: |
| 2025-01 | 29 |
| 2025-02 | 42 |
| 2025-03 | 12 |
| 2025-04 | 51 |
| 2025-05 | 29 |
| 2025-06 | 1 |
| 2025-07 | 29 |
| 2025-08 | 20 |
| 2025-09 | 7 |
| 2025-10 | 10 |
| 2025-11 | 9 |
| 2025-12 | 3 |
| 2026-01 | 3 |
| 2026-02 | 34 |
| 2026-04 | 10 |
| 2026-08 | 4 |

**Passages by segment**

| Segment | Passages | Share |
| --- | ---: | ---: |
| facts | 1,303 | 16.5% |
| issues | 221 | 2.8% |
| ruling | 4,107 | 52.0% |
| other | 2,269 | 28.7% |

Words per passage: min 2, median 211, max 453, mean 194.7. 237 passages are under 50 words.

## Citing decisions per Code book

A decision counts once in each book it cites, so the books add up to more than the total.

| Book | Citing decisions | Articles cited |
| --- | ---: | ---: |
| CC preliminary (no book) | 9 | 12 |
| CC Book I | 5 | 10 |
| CC Book II | 9 | 25 |
| CC Book III | 15 | 20 |
| CC Book IV | 57 | 102 |
| CC final (no book) | 0 | 0 |
| **Any book** | 79 | 169 |

Other laws cited by decisions: ROC70: 2 decisions.

**Citation graph** (`graph_v0c.json`): 169 articles cited by 79 decisions (240 article–decision links); 226 articles with cross-references.

## Indexes

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `index/bm25_v0c/meta.json` | 550 | 4c6d9f974b017d83ee560b0e33c684b78923206db42963bca1bbe5155ea21a10 |
| `index/bm25_v0c/postings.jsonl` | 8,234,763 | ee40e9011a4baf77045960dd5f9a22d0966d1b85dba71d5a409e883b8c260b8c |
| `index/bm25_v0c/units.jsonl` | 836,256 | fa4dbc1061fd8e1a15e33cc589f302295295c6106c1e5b9ca3e20a4ab62ec403 |

The known-item check is in `docs/cards/sanity_queries_v0c.md`.

## Known gaps

**Scrape log: not fetched**

| G.R. | Status | HTTP | Attempts | URL |
| --- | --- | --- | --- | --- |
| GR-278101 | failed | 404 | 2 | https://www.lawphil.net/judjuris/juri2025/jul2025/gr_278101_2025.html |

**Listed on the month pages but not collected**

Read offline from `data/raw/decisions` (the shared copies: this version has no listing snapshot of its own, because its crawl predates per-version listings or it was re-parsed from another version's pages), rows dated 2025-01-14 to 2026-08-26 (the span of the rows in the scrape log; the crawl window itself is not recorded): 302 G.R. rows with an HTML page, 1 of them listed more than once (gr_276682_2025.html ×2).

G.R. rows the current code cannot read (not fetched): 2

- https://www.lawphil.net/judjuris/juri2025/feb2025/feb2025.html: G.R. No. 235870/235877/235922-27 February 5, 2025 Adriano A. Arcelo vs. People Of The Philippines/Rosa Anna Duavit-Santiago vs. People Of The Philippi
- https://www.lawphil.net/judjuris/juri2025/jul2025/jul2025.html: G.R. No. 278353/278359 July 25, 2025 Sara Z. Duterte, In Her Capacity As The Vice President Of The Philippines vs. House Of Representatives, Represent

Rows with no HTML page yet (a PDF only; not fetched): 3

| G.R. | Date | Link |
| --- | --- | --- |
| GR-261757 | 2026-01-29 | https://www.lawphil.net/judjuris/juri2026/jan2026/gr_261757_2026.html |
| GR-278353 | 2025-01-28 | https://www.lawphil.net/judjuris/juri2026/jan2026/gr_278353_2025.html |
| GR-279413 | 2026-01-14 | https://www.lawphil.net/judjuris/juri2026/jan2026/gr_279413_2026.html |

Rows the current code reads but this version's scrape log does not have: 7

| G.R. | Date | URL |
| --- | --- | --- |
| GR-E-02219 | 2025-09-30 | https://www.lawphil.net/judjuris/juri2025/sep2025/gr_02219_2025.html |
| GR-E-01837 | 2025-11-03 | https://www.lawphil.net/judjuris/juri2025/nov2025/gr_01837_2025.html |
| GR-276233 | 2025-12-03 | https://www.lawphil.net/judjuris/juri2025/dec2025/gr_274778_2025.html |
| GR-E-02159 | 2026-02-26 | https://www.lawphil.net/judjuris/juri2026/feb2026/gr_e02159_2026.html |
| GR-E-02865 | 2026-02-18 | https://www.lawphil.net/judjuris/juri2026/feb2026/gr_e-02865_2026.html |
| GR-E-02172 | 2026-02-09 | https://www.lawphil.net/judjuris/juri2026/feb2026/gr_e-02172_2026.html |
| GR-E-00411 | 2026-08-12 | https://www.lawphil.net/judjuris/juri2026/aug2026/gr_e-00411_2026.html |

**Re-parse with the current code** (lexroute at `56b5984`)

The 293 saved pages were parsed again in memory and compared with `decisions_meta_v0c.jsonl` and `decisions_v0c.jsonl`. Nothing was written; the version stays as built.

- Parse failures: 0.
- Decisions only in the file: none; only in the re-parse: none.
- Decisions whose metadata would change: 0.
- Passages that would change: 0 of 7,900, in 0 decisions.
- New passage IDs in the re-parse: 0.

## Team notes

Copied verbatim from `docs/cards/corpus_notes_v0c.md`.

These notes record the team's decisions about v0c. The card copies them in; every number above them is computed from the files.

- **What v0c is.** v0b's saved pages re-parsed with the fixed parser (`lexroute ingest decisions --version v0c --pages-from v0b`), with no new crawl (user decision, 2026-11-05). The decision pages, the Civil Code and Family Code pages and the scrape log are v0b's; only the parsing differs. v0c replaces v0b as the M0 corpus. v0b is kept as built.
- **What changed from v0b**, all from fixes made after v0b was built (PROGRESS, 2026-11-03 to 2026-11-05):
  - Inside the Court's ruling, a heading that matches no cue (an issue number, a "G.R. No. …" line in a consolidated case, a quoted rule's caption) stays `ruling`; a heading that is only a numeral or letter keeps the current segment. In v0b, such headings turned the rest of the ruling `other`, sometimes including the Court's own disposition.
  - "Proceedings before the Court" is the Supreme Court's own proceedings, so its passages are `other`, not `facts`.
  - Every G.R. line of a consolidated case counts in `all_gr_numbers`, and the G.R. lines stay out of the caption. The first printed G.R. number is the `cite_id`: v0b's `GR-266039` is `GR-260233` here.
  - Citation and title regex fixes from the 2026-11-05 code review.
- **Statutes are unchanged.** `statutes_v0c.jsonl` should be byte-identical to `statutes_v0b.jsonl`: the statute parser's output did not change.
- **Carried over from v0b:**
  - 2026 is partial on LawPhil (January, February, April and August when v0b was crawled), and June 2025 lists one decision.
  - GR-278101 returned HTTP 404 twice: a dead link on LawPhil.
  - Rows with no HTML page (`nya`) were not fetched.
  - The six letter-prefixed G.R. rows (GR-E-01837, GR-E-02219, GR-E-02159, GR-E-02865, GR-E-02172, GR-E-00411) were skipped by the v0b crawl, so v0c doesn't have them either. They wait for the v1 crawl.
  - **Open:** whether to drop or flag the fallback decisions (about 17%) for M0.

## Review (P1.7: done when all three members have looked it over)

- [ ] Calimlim, Leander Keith A.
- [ ] Estrella, Eriza Cheyenne B.
- [ ] Navalta, Anthony Cedric B.
