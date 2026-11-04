# Corpus card: v0b

Runbook step P1.7 (Build specs: *Corpus data card*). Written by `lexroute card corpus --version v0b` on 2026-11-04 with lexroute 0.1.0 at `4801690`, from this version's output files only.

## Files

| File | Bytes | Lines | SHA-256 |
| --- | ---: | ---: | --- |
| `data/sources.csv` | 522 | 3 | 39cfdda6fae44eca3e4d425a2cdd5d5423af0808c4b4852ee863aa4bdaad07c3 |
| `data/statutes_v0b.jsonl` | 1,833,142 | 2,270 | 819c4675b554b65a5075f5dabd3f99ab5be95f2bf8170d0380d3d96f21ba4204 |
| `data/scrape_log_v0b.csv` | 56,138 | 295 | d313735dce86e076e37eada11bd7fddd557eca335cfa9a15075651f1d4d204fd |
| `data/decisions_meta_v0b.jsonl` | 1,750,912 | 293 | 9f7ddc98e41fded54927dc89ad40c340fa3f4e21f131863b33c5fc0787dcbb9d |
| `data/decisions_v0b.jsonl` | 10,587,896 | 7,920 | 8fe784dbcef46954905533983895930af3545b44005775b0a3ca15954130f8d4 |
| `data/graph_v0b.json` | 25,665 | 1,801 | 19c35eac0167df2456dcf9914258900055550e3feb1038dfce9253965a061806 |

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
| Decision passages | 7,920 | from 293 decisions |
| **All units** | 10,190 | what the indexes hold |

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
| Cites at least one Civil Code article (`civil_relevance` > 0) | 78 | 26.6% |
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
| facts | 1,308 | 16.5% |
| issues | 217 | 2.7% |
| ruling | 3,495 | 44.1% |
| other | 2,900 | 36.6% |

Words per passage: min 2, median 210, max 453, mean 194.2. 248 passages are under 50 words.

## Citing decisions per Code book

A decision counts once in each book it cites, so the books add up to more than the total.

| Book | Citing decisions | Articles cited |
| --- | ---: | ---: |
| CC preliminary (no book) | 9 | 12 |
| CC Book I | 5 | 10 |
| CC Book II | 8 | 13 |
| CC Book III | 15 | 20 |
| CC Book IV | 56 | 97 |
| CC final (no book) | 0 | 0 |
| **Any book** | 78 | 152 |

Other laws cited by decisions: ROC70: 2 decisions.

**Citation graph** (`graph_v0b.json`): 152 articles cited by 78 decisions (216 article–decision links); 226 articles with cross-references.

## Indexes

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `index/bm25_v0b/meta.json` | 550 | 025b40c3faba9eb588f4ac2ee1c38efe536332a3e403fb12b2f8d0ac155d7567 |
| `index/bm25_v0b/postings.jsonl` | 8,236,612 | f97a7725d620204575d7f9db501295850a6bb8e962badb13ea5a4965b6ec589b |
| `index/bm25_v0b/units.jsonl` | 837,300 | 60ef8a6955b7a0fe4d3fac0cecca6d66f620b52d5fa9e703ed4c5ca689735826 |

The known-item check is in `docs/cards/sanity_queries_v0b.md`.

## Known gaps

**Scrape log: not fetched**

| G.R. | Status | HTTP | Attempts | URL |
| --- | --- | --- | --- | --- |
| GR-278101 | failed | 404 | 2 | https://www.lawphil.net/judjuris/juri2025/jul2025/gr_278101_2025.html |

**Listed on the month pages but not collected**

Read offline from `data/raw/decisions` (the shared copies: this version predates per-version listings, so they are the pages its crawl read), rows dated 2025-01-14 to 2026-08-26 (the span of the rows in the scrape log; the crawl window itself is not recorded): 301 G.R. rows with an HTML page, 1 of them listed more than once (gr_276682_2025.html ×2).

Rows with no HTML page yet (a PDF only; not fetched): 3

| G.R. | Date | Link |
| --- | --- | --- |
| GR-261757 | 2026-01-29 | https://www.lawphil.net/judjuris/juri2026/jan2026/gr_261757_2026.html |
| GR-278353 | 2025-01-28 | https://www.lawphil.net/judjuris/juri2026/jan2026/gr_278353_2025.html |
| GR-279413 | 2026-01-14 | https://www.lawphil.net/judjuris/juri2026/jan2026/gr_279413_2026.html |

Rows the current code reads but this version's scrape log does not have: 6

| G.R. | Date | URL |
| --- | --- | --- |
| GR-E-02219 | 2025-09-30 | https://www.lawphil.net/judjuris/juri2025/sep2025/gr_02219_2025.html |
| GR-E-01837 | 2025-11-03 | https://www.lawphil.net/judjuris/juri2025/nov2025/gr_01837_2025.html |
| GR-E-02159 | 2026-02-26 | https://www.lawphil.net/judjuris/juri2026/feb2026/gr_e02159_2026.html |
| GR-E-02865 | 2026-02-18 | https://www.lawphil.net/judjuris/juri2026/feb2026/gr_e-02865_2026.html |
| GR-E-02172 | 2026-02-09 | https://www.lawphil.net/judjuris/juri2026/feb2026/gr_e-02172_2026.html |
| GR-E-00411 | 2026-08-12 | https://www.lawphil.net/judjuris/juri2026/aug2026/gr_e-00411_2026.html |

**Re-parse with the current code** (lexroute at `4801690`)

The 293 saved pages were parsed again in memory and compared with `decisions_meta_v0b.jsonl` and `decisions_v0b.jsonl`. Nothing was written; the version stays as built.

- Parse failures: 0.
- Decisions only in the file: none; only in the re-parse: none.
- Decisions whose metadata would change: 0.
- Passages that would change: 7 of 7,920, in 4 decisions: GR-248583 (1), GR-255564 (2), GR-257827 (3), GR-269730 (1).
- New passage IDs in the re-parse: 5: GR-248583 (1), GR-255564 (2), GR-257827 (1), GR-269730 (1).

## Team notes

Copied verbatim from `docs/cards/corpus_notes_v0b.md`.

These notes record the team's decisions about v0b. The card copies them in; every number above them is computed from the files.

- **M0 corpus.** v0b is the M0 corpus (user, 2026-11-03). It holds the whole Civil Code and the decisions LawPhil lists for 2025 and 2026, which is wider than the runbook's "one full year". RA 9653 and Rule 70 are not in M0; they wait for full scale (user, 2026-11-04).
- **2026 is partial.** LawPhil's 2026 year page lists only January, February, April and August, and June 2025 lists one decision. The last decision date above is where this version's coverage ends.
- **GR-278101** returned HTTP 404 in both the v0 and the v0b runs, so it is a dead link on LawPhil.
- **Rows with no HTML page** (`<a class=nya …>`) were not fetched. LawPhil lists GR-278353 on its January 2026 page but dates it 2025-01-28.
- **Letter-prefixed G.R. numbers.** The v0b crawl skipped them, because `gr_numbers()` did not accept a letter prefix yet; the code accepts it from commit `45f3de2`.
  - GR-E-01837 (*Co vs. People*, 2025-11-03): v0b stays the M0 corpus without it, and the full-scale v1 crawl picks it up (user, 2026-11-03).
  - **Open:** this card also finds GR-E-02219, GR-E-02159, GR-E-02865, GR-E-02172 and GR-E-00411, skipped for the same reason. PROGRESS counted only GR-E-01837. No decision yet; the obvious one is the same as for GR-E-01837.
- **Re-parse differences.** The 7 passages that would change are the "Proceedings Before the Court" relabelling (`facts` → `other`) made after v0b was built (pre-merge review, 2026-11-03/04). v0b is kept as built.
- **Fallback segmentation** (17.4%): whether to drop or flag fallback decisions for M0 is still open.

## Review (P1.7: done when all three members have looked it over)

- [ ] Calimlim, Leander Keith A.
- [ ] Estrella, Eriza Cheyenne B.
- [ ] Navalta, Anthony Cedric B.
