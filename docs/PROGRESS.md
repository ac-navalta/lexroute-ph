# Progress against the code acceptance checklist

This mirrors *Code acceptance checklist* (until 2026-11-06, the *M0 acceptance checklist*) in [`Build-specs.md`](Build-specs.md). Tick an item only when it's done and CI is green. Notes give the commit or the file that proves it.

## Session 1: skeleton (P0.1–P0.3)

- [x] `uv sync` installs everything, and `lexroute --help` lists every subcommand in *Commands by runbook step*. Unbuilt commands exit with "not implemented yet".
  `src/lexroute/cli.py`; `tests/unit/test_cli.py` checks the command table against the spec list.
- [x] CI runs ruff and pytest on every push, and passes.
  `.github/workflows/ci.yml` (Python 3.11 on Linux and Windows, `ruff check`, `ruff format --check`, pytest without `gpu`/`network`; the coverage gate runs on Linux).
- [x] `schemas.py` defines every record in the two schema sections, with a write-then-read test for each.
  `tests/unit/test_schemas.py` (14 record types: corpus, seed, run log, registry, 5 score files).
- [x] Config loading merges `base.yaml` with a condition file and rejects unknown keys with a clear message.
  `src/lexroute/config.py`, `configs/base.yaml`, `configs/c0.yaml`–`c8.yaml`.
- [x] `lexroute registry init` works, and a dummy run writes a complete row.
  `lexroute registry init --dummy`; the committed `runs/registry.csv` holds the G0 row.
- [x] `llm/stub.py` returns fixed, valid JSON for every prompt name.
  `tests/unit/test_llm.py` checks each JSON prompt's keys; the answer prompts return cited prose.

## Session 2: scoring and fusion first (P3.5, P3.7)

- [x] RRF, context assembly, budget and abstention, with hand-computed tests.
  `src/lexroute/assemble.py`, `tests/unit/test_assemble.py`.
- [x] Retrieval metrics, the citation checker and the stats helpers, with hand-computed tests.
  `src/lexroute/eval/{retrieval,citations,stats}.py`.
- [x] Coverage of 95% on `eval/` and `assemble.py`.
  100% line and branch coverage; CI fails below 95%.

## Session 3: corpus (P1)

Team decisions (2026-11-03):
- Sources are LawPhil: the Civil Code at `lawphil.net/statutes/repacts/ra1949/ra_386_1949.html`, and decisions crawled from `www.lawphil.net/judjuris/judjuris.html`.
- M0 decisions cover **2025 and 2026**, which is wider than the runbook's "one full year". 2026 is partial, so the corpus card must record the end date.
- Saved source pages are committed in full under `tests/fixtures/`, as public government works.
- **Blocked:** this cloud environment's network policy refuses `lawphil.net` and `www.lawphil.net`. Add both under Allowed domains, then the fixture pages can be fetched.
- **RA 9653 and Rule 70 are not in M0** (user, 2026-11-04). v0b, the Civil Code plus the 2025–2026 decisions, is the corpus M0 indexes. Both laws wait for full scale.

Done so far:
- `scrape/cache.py`: robots first, at most 1 request per 5 s per host (a longer Crawl-delay wins), an add-only raw cache, one retry with backoff. Tested offline with a fake client.
- Network access was granted and the fixtures are saved in `tests/fixtures/raw/`: 10 requests, robots.txt included. Neither LawPhil host serves a robots.txt.
- `ingest/articles.py`: the Civil Code page parses into all 2,270 articles with their hierarchy and cross-references. The Art. 1673 golden file is `tests/fixtures/golden/cc_1673.json`.
  - First-pass validity comes from the page's own notes. Only Art. 1146 has one (amended by PD 1755).

- Wired commands: `scrape statutes`, `scrape decisions`, `ingest statutes`, `ingest decisions`, `ingest links`. They are tested offline with a fixture client and `--dry-run`.

**Incident (2026-11-03).** When the scrape commands were wired into the CLI, an older CLI test still expected every command except `registry init` to be unbuilt, so it ran `scrape decisions` for real.
- With network access on, that test started a live crawl: about 26 requests, rate-limited to 5 s, covering the indexes, January 2025 and 21 decisions. It also ran `ingest statutes`.
- It was stopped within minutes. Nothing was committed.
- The files it wrote under `data/` were moved out of the repo, so `v0` is untouched for the real run.
- **Fix:** `tests/conftest.py` now blocks every socket in tests unless the test is marked `network`, and runs each test in a temporary directory. `tests/unit/test_safety_net.py` proves both.

Findings on decision pages (from the three fixtures):
- **Header:** division, a G.R. line (bracketed or not; `No.` or `Nos. 262727-28`), the caption, then "D E C I S I O N" and the ponente. CSS classes vary between pages.
- **Section headings vary:** "Antecedents", "Issues" and "Ruling of the Court"; "The Antecedents" through "The Ruling of the Court"; or bare Roman numerals "I", "II" with no cue words, which needs the fallback.
- **"WHEREFORE" also opens quoted lower-court rulings** (block quotes), not just the Court's own disposition. One decision ends with "ACCORDINGLY" instead.
- **Footnotes** follow a `Footnotes` heading. Markers are `<nt>N</nt>`. Body text also uses the footnote CSS class for quoted provisions.
- **Separate opinions** (concurring or dissenting) are separate pages.

### v0 build (2026-11-03): superseded by v0b because of two parser problems

Live run on 2026-11-03, 17:56–18:23 UTC, authorized by the user for this session. Only `lawphil.net` and `www.lawphil.net` were contacted, through the project's `Fetcher`. The LawPhil terms of use were read by Anthony Cedric Navalta (ETHICS.md).

**Statutes** (`scrape statutes`, `ingest statutes`): 2,270 units. Validity: 2,000 `unverified`, 269 `repealed`, 1 `amended`. Both live pages are byte-identical to the committed fixtures.

**Decisions** (`scrape decisions --from 2025-01-01 --to 2026-12-31`):
- **Listed and fetched:** the month pages yielded 288 G.R. main-decision URLs (289 rows; one URL is listed twice).
  - 287 `ok`.
  - 1 `failed` with HTTP 404 on both tries: `GR-278101` (Jul 2025).
- **Actual window:** decisions dated 2025-01-14 to 2026-08-26.
  - The 2025 year page lists all 12 months. **June 2025 lists only one decision** on LawPhil itself.
  - The 2026 year page lists only **January, February, April and August**. March, May–July and September–December are not on LawPhil.
- **Listing bug (not yet fixed): 10 G.R. rows were skipped and never logged.**
  - 7 have date typos on LawPhil's month pages: `April 2,2025`, `July 7,2025`, `August 6 , 2025`, `August 4 , 2025`, `November 3,2025` (×2), `February 3,2026`. `strptime` rejects them, so the row is skipped silently.
  - 3 (January 2026) have `<a class=nya xref=…>` instead of `href`. These seem to be LawPhil's "not yet available" marker: there is no HTML page yet, only a PDF.

**Ingest** (`ingest decisions`, `ingest links`):
- **Parsed:** 208 decisions; 0 duplicates skipped.
- **79 pages failed to parse (27.5% of 287). Parser problem, not fixed.** Grouped by the spaced title line found in the page:

  | Count | Error | What the page has |
  | --- | --- | --- |
  | 68 | no 'D E C I S I O N' line | A second LawPhil layout: an unspaced `DECISION`/`RESOLUTION` line, the ponente split over two lines (`SINGH,` / `J.:`; `LEONEN, SA` / `J.:`), sometimes a table of contents above the header. E.g. `gr_248932_2025`, `gr_268658_2026` |
  | 3 | no 'D E C I S I O N' line | Has the spaced title; something else in the header. E.g. `gr_260983_2025`, `gr_258705_2025`, `gr_252875_2025` |
  | 4 | no G.R. line found | `gr_259051_2025`, `gr_260038_2025`, `gr_259589_2025`, `gr_259337_2025` |
  | 2 | no division line before the G.R. line | `R E S O L U T I O N` pages: `gr_222448_2025`, `gr_255602_2025` |
  | 2 | no ponente line | `gr_223845_2025` (resolution), `gr_260640_2025` |

  All four August 2026 decisions failed, so the parsed decisions end at 2026-04-22.
- **Parsed decisions by year:** 182 from 2025 and 26 from 2026. Divisions: 74 third, 58 second, 39 en banc, 37 first. 43 criminal captions.
- **Segmentation:** 177 `cues`, 31 `fallback`, so the **fallback rate is 14.9%**.
- **Passages:** 5,700 (ruling 2,463, other 2,137, facts 945, issues 155).
  - Words per passage: min 2, median 210, max 453 (mean 194.3).
  - 177 passages are under 50 words: mostly one-line issue statements and short dispositions.
- **Civil relevance:** 51 of the 208 parsed decisions cite at least one Civil Code article. Citing decisions per Code book (a decision can count in several):

  | Book | Citing decisions |
  | --- | --- |
  | Preliminary Title (no book) | 8 |
  | I | 4 |
  | II | 5 |
  | III | 11 |
  | IV | 35 |

  Two decisions cite Rule 70 (`ROC70`).
- **Graph:** 114 Civil Code articles cited by decisions; 226 articles with cross-references.

**SHA-256 of v0 outputs**

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `data/sources.csv` | 522 | `39cfdda6fae44eca3e4d425a2cdd5d5423af0808c4b4852ee863aa4bdaad07c3` |
| `data/statutes_v0.jsonl` | 1,833,142 | `819c4675b554b65a5075f5dabd3f99ab5be95f2bf8170d0380d3d96f21ba4204` |
| `data/scrape_log_v0.csv` | 54,992 | `972a3ca37681e6683d1f7aa0af38b0daee54b9a6fec4c2f5c08bf89a0bc2663a` |
| `data/decisions_meta_v0.jsonl` | 1,226,712 | `681d5e7d71bc55ed4002d6251ed7a280c01b7634fc49877df6fef70d65e87a11` |
| `data/decisions_v0.jsonl` | 7,613,061 | `e8c7d0923d0d77fe6423bfef20f940d370f5d7d562e1b000b1111bb078012a2e` |
| `data/graph_v0.json` | 22,017 | `fb11ec3f90efde739cc6a94b5f2a39e6fd5752ea6b97d6674c85b80f6387d263` |

v0 is kept as it is. Archive: `corpus_v0_2026-11-03.tar.gz` (all of `data/`, 6.9 MB, SHA-256 `0379f3da85e11e1e974b3931842bdbe7c7c0171e53af3314c65857fe84a9c185`), on the team Drive: https://drive.google.com/drive/u/0/folders/1-JFeLGgLRNrMnFp2IR5esSu7WhDdwa-K

### v0b build (2026-11-03): the M0 corpus

The user chose the name `v0b` (CONVENTIONS.md keeps `v1` for full scale).

**What was fixed** (commits `4549561`, `5096390`; each fix is tested on a page copied byte for byte from the v0 cache):
- **Decision header variants:** plain `DECISION`/`RESOLUTION` titles, a title with a note, a title after the ponente or none at all, `(Formerly UDK …)` in the G.R. line, `SPECIAL THIRD DIVISION` (recorded as `third`), and `ACTING C.J.` ponentes.
- **Dates:** typed as `April 2,2025` or `August 6 , 2025`, in both the listing and the header.
- **Rows without an HTML page:** `nya` rows are reported by `scrape decisions` instead of being dropped silently.
- **Provenance:** a cache hit now reports when the page was saved, so `retrieved_at` is the real fetch time.

Re-parsing the 287 v0 pages gave 0 failures, and the 208 decisions that parsed in v0 came out byte-identical.

**Live requests:** 9, at 18:36:51–18:37:33 UTC: robots.txt, the 6 decisions the date typos had hidden, and `GR-278101` again (HTTP 404 twice). Everything else came from the v0 cache, including the index, year and month pages saved between 17:56 and 18:22.

**Statutes:** `statutes_v0b.jsonl` is byte-identical to `statutes_v0.jsonl`: 2,270 units; 2,000 `unverified`, 269 `repealed`, 1 `amended`.

**Decisions**
- **Listed:** 294 G.R. URLs with an HTML page (295 rows; one URL is listed twice).
  - 293 `ok`.
  - 1 `failed`: `GR-278101` (Jul 2025), HTTP 404 in both runs, so a dead link on LawPhil.
- **Not fetched:**
  - 3 rows listed without an HTML page (`nya`): `GR-261757` (2026-01-29), `GR-279413` (2026-01-14), and `GR-278353`. LawPhil lists `GR-278353` on the January 2026 page but dates it 2025-01-28.
  - 1 row still skipped: `G.R. No. E-01837` (2025-11-03, *Co vs. People*). Its number has a letter prefix that `gr_numbers()` did not accept. The user chose `GR-E-01837` as its `cite_id`; the code accepts it from commit `45f3de2`. **Decision (user, 2026-11-03): v0b stays the M0 corpus without it; the full-scale v1 crawl picks it up.**
- **Actual date window:** 2025-01-14 to 2026-08-26.
  - 2026 has only January, February, April and August on LawPhil.
  - June 2025 lists one decision.
- **Per month (parsed):**

  | Month | Decisions |
  | --- | --- |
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

**Ingest**
- **Parsed:** 293 decisions (242 from 2025, 51 from 2026). **0 parse failures**, 0 duplicates skipped.
- **Divisions:** 113 third, 77 second, 55 en banc, 48 first. 56 criminal captions.
- **Segmentation:** 242 `cues`, 51 `fallback`, so the **fallback rate is 17.4%**. The 18 new fallbacks were checked by hand: their headings are bare Roman numerals, statute titles or "Criminal Case No." lines, with no facts/issues/ruling cue, so the fallback is correct under the spec.
- **Passages:** 7,920 (ruling 3,495, other 2,900, facts 1,308, issues 217).
  - Words per passage: min 2, median 210, max 453 (mean 194.2).
  - 248 passages are under 50 words: one-line issues and short dispositions.
- **Civil relevance:** **78 of 293** decisions cite at least one Civil Code article (64 from 2025, 14 from 2026). Citing decisions per Code book (a decision can count in several):

  | Book | Citing decisions |
  | --- | --- |
  | Preliminary Title (Arts. 1–36, no book) | 9 |
  | I | 5 |
  | II | 8 |
  | III | 15 |
  | IV | 56 |

  Three decisions cite Rule 70.
- **Graph:** 152 Civil Code articles cited by decisions; 226 articles with cross-references.

**SHA-256 of v0b outputs**

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `data/sources.csv` (shared, unchanged) | 522 | `39cfdda6fae44eca3e4d425a2cdd5d5423af0808c4b4852ee863aa4bdaad07c3` |
| `data/statutes_v0b.jsonl` | 1,833,142 | `819c4675b554b65a5075f5dabd3f99ab5be95f2bf8170d0380d3d96f21ba4204` |
| `data/scrape_log_v0b.csv` | 56,138 | `d313735dce86e076e37eada11bd7fddd557eca335cfa9a15075651f1d4d204fd` |
| `data/decisions_meta_v0b.jsonl` | 1,750,912 | `9f7ddc98e41fded54927dc89ad40c340fa3f4e21f131863b33c5fc0787dcbb9d` |
| `data/decisions_v0b.jsonl` | 10,587,896 | `8fe784dbcef46954905533983895930af3545b44005775b0a3ca15954130f8d4` |
| `data/graph_v0b.json` | 25,665 | `19c35eac0167df2456dcf9914258900055550e3feb1038dfce9253965a061806` |

**Archive:** `corpus_v0b_2026-11-03.tar.gz`: all of `data/` (v0 and v0b, plus the raw cache; 325 files, 314 of them in `raw/`), 10.7 MB, SHA-256 `322ed10227092622e78f7c9518241dd2a2d2895aca49a51b63746f784a9fb65e`. Uploaded by the user to the same Drive folder (2026-11-03).

**Changes in code after v0b (pre-merge review, 2026-11-03/04).** v0b is kept as built. Re-parsing its pages with the current code (in memory, nothing written) gives the same decisions, citations, `civil_relevance`, Code-book counts and segmentation.
- **What differs:** 7 of the 7,920 passages, in 4 decisions (GR-248583, GR-257827, GR-255564, GR-269730).
- **Why:** each has a "Proceedings Before the Court" heading. That means the Supreme Court's own proceedings, so the passages under it are now `other` instead of `facts`.
- **Knock-on in GR-257827:** that section now joins the `other` passages around it, so two passages' text and numbering change.
- **Correction:** commit `70a9afe` describes this as five passages of GR-248583; that undercounts.

**Changes in code after v0b (PR #2 review, 2026-11-04): decision headers (commit `08fcbd5`).** v0b is kept as built.
- **Consolidated cases.** A header can have further G.R. lines between the caption parts: `[G.R. No. 257940]`, `G.R. No. 238852`, `[G.R. No. 239542 and G.R. Nos. 239554-61]`, or `[G.R. No. 259593 (FORMERLY UDK No. 17265)]`. Only the first was parsed; the rest went into the caption and were missing from `all_gr_numbers`. Now every one counts, and the G.R. lines stay out of the caption.
- **Two numbers in the first G.R. line.** `G.R. No. 260233 and G.R. No. 266039, August 12, 2025` made the regex skip to the second number. That gave the `cite_id` GR-266039, not the first printed number, GR-260233 (the number LawPhil's listing and page URL use). Found while fixing the above.
- **Title regex.** Now only `DECISION` or `RESOLUTION`, spaced or plain, with an optional note in parentheses.
- **Effect on v0b.** Measured in memory by comparing re-parses before and after the fix; nothing was written.
  - 15 decisions: the caption loses its G.R. lines.
  - 13 of them gain numbers in `all_gr_numbers`: GR-221065, GR-222312, GR-232323, GR-238846, GR-239523 (11 → 32), GR-249407, GR-253395, GR-256021, GR-257827, GR-260233, GR-263632, GR-269249, GR-273446. GR-263878 and GR-239152 already had theirs.
  - 1 `cite_id` changes: GR-266039 → GR-260233. That decision's 92 passage IDs change; their text does not.
  - No passage text changes, no new duplicates, no parse failures. The narrower title regex changes nothing.
- **Tests:** four pages copied byte for byte from the v0b crawl cache: `gr_238846`, `gr_222312`, `gr_257827`, `gr_260233`.

**Corrections to the v0b record above** (found by the corpus card, 2026-11-04; the files are unchanged):
- **Rule 70:** 2 decisions cite a Rule 70 section, not 3: GR-236333 and GR-268123 (`ROC70-1`, `ROC70-16`). Two more mention "Rule 70" without a section (GR-260415, GR-269921), which the citation regex doesn't link. v0's figure was also too high: its files have 1 (GR-236333), not 2.
- **Letter-prefixed rows:** the v0b crawl skipped 6, not 1: GR-E-01837, GR-E-02219, GR-E-02159, GR-E-02865, GR-E-02172 and GR-E-00411. So LawPhil lists 300 G.R. URLs with an HTML page in the window, not 294. The decision about GR-E-01837 covers only that one.

**Open:**
- Whether to drop or flag the 18% of fallback decisions for M0.
- The five other letter-prefixed rows (GR-E-02219, GR-E-02159, GR-E-02865, GR-E-02172, GR-E-00411): left for v1 like GR-E-01837?
- ~~Whether the P1.4 header fixes (15 captions, 13 `all_gr_numbers`, 1 `cite_id`) and the earlier 7-passage relabelling should go into a new version before M0 runs, or wait for v1.~~ **Decided (user, 2026-11-05):** a new version now, **v0c**, re-parsed from v0b's saved pages with no new crawl. See *v0c* below.
- ~~What should the dense index's pass criterion be?~~ **Decided (user, 2026-11-04):** whole-text self-retrieval at rank 1; the first-12-words results stay as a diagnostic.

### P1.6 and P1.7 on v0b (2026-11-04)

No network requests, model downloads or LLM calls. The archive `corpus_v0b_2026-11-03.tar.gz` (SHA-256 checked) was unpacked into `data/`, and the six v0b files matched the table above.

**BM25 index** (`lexroute index build --version v0b`):
- **Size:** 10,190 entries for 10,190 units (2,270 statute units + 7,920 decision passages), 29,099 terms, 1,089,382 tokens.
- **Time:** 2.2 s on the cloud container's CPU. A second build in a scratch folder gave byte-identical files.

  | File | Bytes | SHA-256 |
  | --- | --- | --- |
  | `index/bm25_v0b/meta.json` | 550 | `025b40c3faba9eb588f4ac2ee1c38efe536332a3e403fb12b2f8d0ac155d7567` |
  | `index/bm25_v0b/postings.jsonl` | 8,236,612 | `f97a7725d620204575d7f9db501295850a6bb8e962badb13ea5a4965b6ec589b` |
  | `index/bm25_v0b/units.jsonl` | 837,300 | `60ef8a6955b7a0fe4d3fac0cecca6d66f620b52d5fa9e703ed4c5ca689735826` |

**Known-item check** (`lexroute index sanity --version v0b`, in `docs/cards/sanity_queries_v0b.md`):
- **Sample:** 40 units from 10 strata, 4 each: six Code-book groups and four decision segments.
- **Result:** 40 of 40 pass. 38 rank first. CC-239 ranks 2nd, behind the neighbouring family-home article CC-245. GR-271304:other:1 ranks 4th; its opening is a near-boilerplate "This Court resolves the Verified Petition under Rule 65…".
- **Dense sections:** added from Colab (below).

**Dense index** (`notebooks/colab_index.ipynb` at tag `m0-p1.6`, first run: `index build --version v0b --part dense`, 2026-11-04):
- **Size:** 10,190 entries for 10,190 units (OK), `BAAI/bge-m3`, dimension 1024.
- **Hardware:** NVIDIA RTX PRO 6000 Blackwell Server Edition (Colab G4), Python 3.13.
- **Time:** 69.3 s, of which embedding took 42 s (319 batches of 32). The model download is not included.
- **Recorded in `meta.json`:** bge-m3 revision `5617a9f61b028005a4858fdac845db406aefb181`, max sequence length 8192, normalized, on `cuda:0`. Versions: sentence-transformers 5.7.0, torch 2.11.0+cu130, faiss 1.15.1.
- GPU arithmetic differs between GPU types, so a rebuild on an A100 may not give these exact bytes (Build specs: *Dense index*).

**Dense known-item check** (second Colab run, `index sanity --version v0b`; in `docs/cards/sanity_queries_v0b.md`):
- **Size:** 10,190 entries for 10,190 units, with the unit IDs in corpus order: OK.
- **Result:** **33 of 40 pass**, so the check is **not passed**. The BM25 section was kept byte for byte.
- **The 7 misses:**
  - CC-468: not in the top 100
  - CC-2196: rank 6
  - GR-238846:issues:1: not in the top 100
  - GR-269981:issues:1: rank 10
  - GR-260170:other:10: rank 35
  - GR-271304:other:1: rank 32
  - GR-259337:ruling:21: not in the top 100
- **Probably not an index bug.**
  - 31 of the 33 passes are rank-1 exact hits, with sensible neighbours (CC-664 → CC-666, CC-662, CC-667, CC-665). Rows out of line with unit IDs would make almost every query miss.
  - The misses are openings that say little about their unit: "The rules under this Title are without prejudice to…", "The issues to be resolved in this case are: First, whether the…", "From these judicial precepts, it is clear that…", "Stripped of unnecessary verbiage…". The mean IDF of the query words is 3.09 for the misses and 3.82 for the passes. Six of the seven misses are among the nine queries with the most common words; the seventh is a stock phrase.
  - BM25 finds all 40 by their exact rare words. A dense model matches meaning, and these openings carry little of it. A first-words query is a lexical test.
- **Not yet run:** the fixture test marked `gpu` (`tests/integration/test_dense_gpu.py`).

**Dense self-retrieval: the dense pass bar** (third Colab run, `index sanity --version v0b` at tag `m0-p1.6b`, 2026-11-04):
- **Result: 40 of 40 pass.** Every sampled unit's whole text finds its own row first, with similarity 1.0000. The check passes, so **P1.6 is done for v0b**: BM25 40 of 40 on first words, dense 40 of 40 on self-retrieval.
- The run added only the *Dense self-retrieval* section. The first 176 lines of `docs/cards/sanity_queries_v0b.md` (preamble, Sample, BM25, Dense) stayed byte-identical.
- **The first try ran the old code.** A Colab runtime left over from the earlier runs still had `lexroute 0.1.0` from `m0-p1.6`. Both tags carry that version number, so pip skipped the reinstall. A fresh runtime fixed it. Fixed in the notebooks: they now uninstall `lexroute` first and print the installed tag and commit.
- That stale run also re-ran the first-words Dense check and got exactly the same 33 of 40, so the dense search gives the same answers on a rerun.

  | File | Bytes | SHA-256 |
  | --- | --- | --- |
  | `index/dense_v0b/embeddings.npy` | 41,738,368 | `28ee7ec298d10b7fdbf292a1bddb4d5142a189a2e1211cbf2d6c485f67bcafda` |
  | `index/dense_v0b/faiss.index` | 41,738,285 | `c8824cb02f4f8fb327ba83628f963e31d992465225885970a5b2820a4ddffb8d` |
  | `index/dense_v0b/meta.json` | 741 | `d235ed115b79097ce7c3b6274567f517c9b399fea72fbd48df8a5249d0c7a76b` |
  | `index/dense_v0b/units.jsonl` | 708,660 | `12b6fa55f37ff6739da845decc84df06dc2054dd959f4521838f870f0645041d` |

  `embeddings.npy` is 10,190 × 1,024 × 4 bytes plus its 128-byte header. The index stays on the team Drive, never in git.

**Corpus card** (`lexroute card corpus --version v0b`, in `docs/cards/corpus_card_v0b.md`):
- Written at `4801690`, before the P1.4 fixes, so its re-parse section shows only the 7 relabelled passages.
- The team's notes on the gaps are in `docs/cards/corpus_notes_v0b.md`.
- **Waiting for:** review by all three members.

**Still to do for P1 in M0:**
- [x] Tag `m0-p1.6` on `main` after the merge (at `4bbda80`, the merge of PR #5).
- [x] First Colab run: `index build --part dense` (above).
- [x] Second Colab run: `index sanity` (above). Dense: 33 of 40, not passed.
- [x] Decide the dense index's pass criterion: whole-text self-retrieval (user, 2026-11-04).
- [x] Tag `m0-p1.6b` on `main` (at `1587384`, the merge of PR #6), then run `notebooks/colab_index.ipynb` with `COMMAND = SANITY`: Dense self-retrieval 40 of 40 (above).
- [x] Notebooks (`colab_index` and `colab_template`): uninstall `lexroute` before installing it, and print the tag and commit pip installed (never the URL, which can hold the `GH_TOKEN`). Only the notebook cells change, so `colab_index` stays on tag `m0-p1.6b`. `tests/unit/test_notebooks.py` checks both lines in every notebook.
- [ ] All three members review the M0 corpus card, now `docs/cards/corpus_card_v0c.md` (the boxes at its end), following review guide `docs/review-guides/RG-01-corpus-card.md`.
- [x] Decide whether a centred heading that matches no cue keeps the current segment inside the Court's ruling, instead of switching to `other`. Found in the 2026-11-05 code review: issue numbers ("I", "II"), "G.R. No. …" sub-headings and quoted rule captions ("RULE 10 Freeze Order") relabelled the rest of the ruling, so GR-222312 and GR-260233 labelled their own disposition `other`. **Decided (user, 2026-11-05):** inside the Court's ruling such a heading stays `ruling`, and a heading that is only a numeral or letter keeps the current segment (Build specs updated first). On the saved pages: GR-260233 `ruling` passages 19 → 72, GR-222312 7 → 36, GR-238846 gains its post-ruling passages, and GR-257827's two issues are `issues`; the other 10 decisions are unchanged. v0b stays as built; a new version picks this up.

**Code review fixes (2026-11-05).** A max-effort review of PRs #2–#7 led to fixes in the citation regex, G.R. number parsing, the title regex, `ingest statutes` (needs the Family Code row), `--version` checks in the ingest commands, `scrape decisions` (never adds to v0/v0b; reports unreadable rows; retries a cut-off response), the card's known gaps and the `index sanity` exit status. The 14 saved decisions parse exactly as before. v0b stays as built.

### v0c (2026-11-05): the M0 corpus, v0b re-parsed with the fixed parser

**Decision (user, 2026-11-05):** v0c replaces v0b as the M0 corpus. It is v0b's saved pages parsed again with the current code (`lexroute ingest decisions --version v0c --pages-from v0b`), with no request to LawPhil, so the parser fixes are its only difference from v0b. A new crawl was rejected: it would mix the fixes with LawPhil's changes since 2026-11-03, and the v1 crawl does that job. v0b stays as built.

- **Code:** `--pages-from` on `ingest decisions` (Build specs, *Commands by runbook step*): it copies the source version's scrape log to the new version and parses the same pages. Tested offline, including that it never contacts a site.
- **Statutes:** the v0b-era code (`1e59f03`) and the current code give byte-identical statute units on the saved Civil Code and Family Code pages, so `statutes_v0c.jsonl` should have v0b's fingerprint (`819c4675…`).
- **Rehearsal on the 14 saved decisions** (v0b-era code vs current code, in a scratch folder): 14 decisions both times, 0 failures, fallback unchanged; passages 449 → 446, `ruling` 157 → 248, `other` 214 → 121, `facts` 68 → 67, `issues` 10 → 10.
  - GR-260233 (v0b: GR-266039): `cite_id` corrected, 2 G.R. numbers, caption cleaned, `ruling` 19 → 72; the Court's order is `GR-260233:ruling:72` (v0b: `GR-266039:other:59`).
  - GR-222312: 4 G.R. numbers, caption, `ruling` 7 → 36. GR-238846: 3 G.R. numbers, caption, `ruling` 13 → 22. GR-257827: 4 G.R. numbers, caption, its one "Proceedings before the Court" passage leaves `facts`.
  - The other 10 decisions are identical.
  - Correction: RG-02 (PR #9) listed GR-257827's numbered issues as `other` in v0b. The rehearsal shows they are `issues` in v0b too; that bug existed only between v0b and the 2026-11-05 fix. RG-02 now reviews v0c.
- **Team notes:** `docs/cards/corpus_notes_v0c.md`.
- **Real runs (by the user, from run sheets):**
  - [x] RS-02 on the laptop: v0c statutes, decisions, links, the BM25 index and its check, and `corpus_card_v0c.md` (PR #12).
  - [x] RS-03 on Colab: the v0c dense index and its self-retrieval check (branch `rs-03-v0c-dense`).
- Review guides RG-01 and RG-02 now target v0c.
- **RS-02, first run (user, laptop, 2026-11-05):** the BM25 index has 10,170 entries (2,270 statute units + 7,900 passages, down from v0b's 7,920 as expected). The known-item check gave **39 of 40, not passed**: `GR-262376:ruling:2` (decision ruling, 223 words) ranked 12th.
  - Its query was `(2) The means used which include "threat or use of force, or`: the second element of trafficking in persons (RA 9208 as amended), quoted verbatim. The top 5 were five other decisions (GR-234512, GR-272974, GR-278327, GR-273990, GR-256452).
  - The user searched `decisions_v0c.jsonl` for the whole quoted element: 7 matches. So the index was right and the item was unfair: its words belong to a statute that many decisions quote.
  - v0b never drew it: v0c has more `ruling` passages, so the seeded draw picked different units.
  - **Fix (user decision, 2026-11-05):** a unit whose opening, as BM25 tokens, occurs unbroken in 5 or more units of other `cite_id`s is not eligible (Build specs, *Known-item index check*, item 2). Five matches the pass bar; a statute quoted by one to four decisions stays eligible. Loosening the bar was rejected because it would weaken the check, and so was leaving it as an explained miss, because P1.6 would stay unpassed.
  - That first report was never committed; the user deleted it and reran RS-02 from step 5.
- **RS-02 done (user, laptop, 2026-11-05; PR #12).** `corpus_card_v0c.md` and `sanity_queries_v0c.md` are on `main`.
  - Statutes byte-identical to v0b (`819c4675…`); scrape log a copy of v0b's (`d313735d…`).
  - 293 decisions, 0 parse failures, 0 duplicates, fallback 17.4% (as v0b).
  - Passages 7,920 → 7,900: `ruling` 3,495 → 4,107, `other` 2,900 → 2,269, `facts` 1,308 → 1,303, `issues` 217 → 221.
  - Decisions citing the Civil Code 78 → 79; articles cited 152 → 169 (the citation fixes).
  - BM25 index: 10,170 entries (`meta.json` `4c6d9f97…`, `postings.jsonl` `ee40e901…`, `units.jsonl` `fa4dbc10…`). Known-item check under the quoted-text rule: **40 of 40, passed**.
  - Re-parse section: 0 changes.
- **New gaps the v0c card found, for the v1 crawl:**
  - GR-276233 (2025-12-03), listed on LawPhil's December 2025 page with the page `gr_274778_2025.html`: readable by the current code, never logged by the v0b crawl.
  - Two rows the current code can't read, because their G.R. numbers are separated by slashes: "G.R. No. 235870/235877/235922-27" (February 2025) and "G.R. No. 278353/278359" (July 2025).
- **Tag `m0-p1.6c`** on `96c21a2` (the merge of PR #12) is needed for RS-03, so Colab draws the same sample as RS-02's report. This session can't push tags, so the user creates it.
  - [x] Tag `m0-p1.6c` pushed by the user (annotated; it points at `96c21a2`).
  - [x] RS-03 on Colab.
- **RS-03 done (user, Colab, 2026-11-05).** Notebook `colab_index.ipynb` from `main`, code at tag `m0-p1.6c`.
  - The first try failed at install: the settings cell said `m0-p1.6bc`, a tag that doesn't exist. With the tag corrected, it ran.
  - **Dense index:** 10,170 entries for 10,170 units (OK). Colab cleared the build cell's output, so the user recomputed the fingerprints from the files on Drive (`sha256sum`, same day):

    | File | SHA-256 |
    | --- | --- |
    | `index/dense_v0c/embeddings.npy` | `fa0032514c35199cc319d83c57cf858e98f01ba329ddc1c5885169bc1961e489` |
    | `index/dense_v0c/faiss.index` | `13bee530a6c56e635b346bd5c8776cae54886712c3f009b0fb2450445e317c19` |
    | `index/dense_v0c/meta.json` | `a36f75beefc3fbf4f32cd4db77f68a141d8ea928173f57430397eb5a01430c1c` |
    | `index/dense_v0c/units.jsonl` | `85e4fdfe360900ac24f81edde94fd6c7f52e460552f0bec0d2056946bd353aaf` |

    `meta.json` records the model revision, GPU and library versions. The index stays on Drive, never in git.
  - **Self-test** (added to `sanity_queries_v0c.md`, which only gained lines): BM25 kept as written (passed); **Dense self-retrieval 40 of 40, passed**.
  - **Dense first 12 words (diagnostic): 35 of 40** (v0b: 33). Misses: CC-468 (not in the top 100), CC-2196 (rank 6), GR-238846:issues:1 (rank 85), GR-262831:issues:1 (rank 6), GR-265395:other:9 (rank 24). Every one opens with a stock or backward-referring phrase ("If it cannot be determined by the rule given in the preceding…", "This Court resolves the following issues…", "By the same token…"); the first three also missed on v0b.
  - **P1.6 is done for v0c:** BM25 40 of 40 on first words, dense 40 of 40 on self-retrieval.
- **Open (code review, 2026-11-05):** the card's listing-gap check finds a re-parsed version's listings only through the shared cache. That works for v0c (v0b's listings are shared), but a future re-parse of a corpus with per-version listings (v1 → v1b) would get "Not checked". Fix before that happens: record the source version and read its listing snapshot.



- [x] The statute parser, tested on saved copies of the source pages, with golden files (Art. 1673 whole; cross-references; first-pass validity flags).
  `ingest/articles.py`, `ingest/validity.py`.
- [x] The decision scraper, with cache, rate limit and a robots.txt check, tested offline on 3 saved pages. Live scraping runs only when a person starts it.
  `scrape/{cache,statutes,decisions}.py`; `tests/integration/test_scrape_ingest.py`.
- [x] The segmenter (with fallback), the citation regex and the graph builder.
  `ingest/{segments,citations}.py`.
- [x] A BM25 build on CPU. The dense build runs on Colab, and its test is marked `gpu`.
  `index/{bm25,sanity,dense}.py`; hand-computed BM25 scores in `tests/unit/test_index_bm25.py`; the dense test `tests/integration/test_dense_gpu.py` is marked `gpu` and `network`. Built and checked on v0b (above). The dense build ran on Colab (G4) and passes its check: self-retrieval 40 of 40 (first words, a diagnostic: 33 of 40).

## Session 4: questions (P2.1–P2.4, P2.6)

Built 2026-11-06 on branch `claude/hopeful-ride-01hryp`, after the decision brief (every recommendation accepted: `docs/notes/session-4/SESSION-4-DECISIONS.md`). Everything is tested with stub writers and fake clients only; no live call was made.

- [x] `questions plan`, `stage-a`, `stage-b` and `check`, tested with the stub LLM.
  `questions/plan.py`, `stage_a.py`, `stage_b.py`, `checks.py`, `writers.py`; `tests/unit/test_questions_plan.py`, `test_questions_stages.py`, `test_questions_checks.py`, on a generated FAKE corpus sized for the M0 grid (`tests/conftest.py`). The grid's counts are met exactly; the same seed gives byte-identical files.
- [x] The code-switch counter, with the Filipino fixtures (*i-evict*, *magfile*, *nang/ng*, enclitics).
  `questions/codeswitch.py` (rule B′, D4); `tests/unit/test_codeswitch.py`: also the traps *isang*, *ibig*, *ilang*, *pala*, and the brief's sample question at 5 ÷ 18 = 0.28 (mid).
- [x] A test proving no provision text ever reaches a Stage B prompt.
  `test_no_provision_text_reaches_stage_b`: a stub copies the whole SOURCES block into the legal issue and answer points; no 8-word run of any source, no `cite_id`, no legal-issue or answer-point text reaches any of the 110 Stage B prompts. Checked to fail when Stage B is made to leak.
- [x] `sheet push` and `sheet pull`, tested against a fake sheet client.
  `questions/sheet.py` (`FakeSheet`; `GspreadClient` behind the optional extra `sheets`, first used live in RS-07); `tests/unit/test_questions_sheet.py`.
- [x] A writer per seed, each seed's calls sent to its writer, and cross-checks (`check --checker other|all`), tested with two stub writers.
- [x] A version with one writer: `questions reassign`, `check --checker own` and the one-writer writer report, tested with stub writers (added 2026-11-10).
- [x] The hosted API backend for the writers, with the provider pinned and logged (moved up from Session 5).
  `llm/api_backend.py`, tested with a fake transport (`tests/unit/test_api_backend.py`). It refuses a writer whose `api_model` or `base_url` is still null: **these come from the providers' pages (RS-05 step 1)**.
- [x] `configs/models.yaml` and the family check (`llm/families.py`).
  `tests/unit/test_families.py`: a clashing family stops a job before any call.
- [x] M0-scale rating tabs and `questions report --by writer`; run sheets and review guide for the M0-scale questions (P2.4a).
  `questions/report.py`; run sheets RS-04 (plan), RS-05 (Stage A and B), RS-06 (check, Colab, `notebooks/colab_questions.ipynb`), RS-07 (sheet setup), RS-08 (ratings and writer report); review guide RG-03 (blind rating). Every command in them was rehearsed on the FAKE corpus; the expected output is as printed.
  - [ ] `questions carry`: left as a stub until full-scale P2.5, as agreed.
- [x] Open from the Session 4 brief, settle first: D4 (the code-switch counter's frequency rule), D1, D3, D5–D9.
  Settled 2026-11-06: every recommendation accepted (`docs/notes/session-4/SESSION-4-DECISIONS.md`); D4 is option B′.

**Writers' API details read live (2026-11-06, user approved; documentation and terms pages only, no API call):**

- **Z.ai:** `glm-5.2` at `https://api.z.ai/api/paas/v4`; thinking `{"type": "enabled"}` (the default: GLM-5.2 decides per request how much to think); `reasoning_effort` default `max`; the reasoning comes back in `reasoning_content`. Usage lists `prompt_tokens` and `completion_tokens` but documents no reasoning-token count. Terms: API content is not used to improve services "unless you explicitly agree"; no retention period stated; operator in Singapore.
- **MiniMax:** `MiniMax-M3` at `https://api.minimax.io/v1`; thinking on unless disabled (`{"type": "adaptive"}`); `reasoning_split: true` puts the reasoning in `reasoning_content`; temperature ignored (always 1); `max_tokens` counts thinking. Price $0.30 / $1.20 per million (the "permanent 50% off" rate, under 512k input). The newer `MiniMax-M3.1-Flash` is a different model and is not used. Its terms and privacy pages render only in a browser. They were read on 2026-11-07 with a headless browser (user approved), from the versions effective 2026-03-30: MiniMax "may use the input and generated content to … develop, and improve our Services", with no opt-out; no retention period; data stored in the United States; operator Nanonoble Pte. Ltd., Singapore. The user accepted it on 2026-11-07 (option A: keep both writers and record it; the alternatives were GLM writing every seed, or asking MiniMax for a no-training agreement). ETHICS.md and Design record it.
- **Changes:** `configs/models.yaml` filled in, with `request_extra` and `max_output_tokens: 16384` for both writers (so a long think doesn't cut off the JSON reply); ETHICS.md Z.ai row filled; RS-05 step 1 is now a check.

**RS-04 done (2026-11-07, Cedric's laptop, commit `aa07b50`; Run report [ac-navalta/lexroute-ph#20](https://github.com/ac-navalta/lexroute-ph/issues/20)).** Every fixed count matched; no shortfall; same seed, same files; L3 decisions: cues 14, fallback 2 (the D3 number). Pools: L1 IV 996 / III 390 / II 276; L2 216 / 49 / 18; L3 152 / 23 / 25.

| File | SHA-256 |
| --- | --- |
| `data/generation_plan_v0.csv` | `cf363862c1af19ead4fdaf5e27e033fa1a572c98e67841e6688bb74b68096c14` |
| `data/questions_v0.jsonl` (as planned, before Stage A) | `33eb10403c62cbc797becdff77a16e6db058672d0c7ef0f522320e7a63e0e6a3` |

Follow-ups from the report: confirm that GR-260219 and GR-279436 (the top out-of-scope hits) don't govern their topics (**done 2026-11-07, Cedric: checked, the five topics stay**); spot-check Book III and II personas.

**Hold (2026-11-07, Cedric):** RS-05 waits until MiniMax's route is paid, so both writers generate together; `--writer` stays available.

**MiniMax through OpenRouter (2026-11-07, user decision).** MiniMax's API needs a US$25 minimum top-up; its M Plan covers only M3.1-Flash. So `minimax-m3` now goes through OpenRouter (`minimax/minimax-m3`, $5 minimum, same price), pinned to the MiniMax provider with fallbacks off and `require_parameters`; the backend refuses a reply that names any other provider (`served_by`). OpenRouter pages read 2026-11-07 (model page, provider routing, reasoning tokens, FAQ, pricing, privacy and logging, terms). Z.ai's Coding Plan is ruled out by its terms; its pay-as-you-go minimum is on the billing page only.

**One writer at a time (2026-11-07).** `questions stage-a` and `stage-b` take `--writer KEY`: only that writer's seeds, and only its key needed (Build specs, Commands; RS-05 *One writer at a time*; tests in `test_questions_stages.py`). MiniMax's route: Cedric retries OpenRouter later; DeepInfra is the next option, after a one-call check that M3 thinks there (SESSION-4-DECISIONS, *Later decisions*).

**Progress on screen (2026-11-07, user request).** `progress.py` (`rich`): a moving bar with a ✓ or ✗ per item and the time left on a live terminal, plain lines on Colab, in logs and tests, or with `LEXROUTE_PLAIN=1`. Used by `questions stage-a`, `stage-b`, `check` and `scrape decisions` (which now reads all listing pages before fetching, so the total is known). RS-06 moves to tag `m0-p2.4c` for it. Also: peso figures at ₱63 per US$; Z.ai does report thinking tokens.

**Run fixes (2026-11-09).** From the MiniMax Stage A run: the API backend shows a provider's error message in full (it cut at 300 characters), and a reply cut off at `max_output_tokens` (`finish_reason` `length`) stops the run with its token counts (Build specs, Models). RS-05's top-up cost corrected to US$6.50 ($5 + $0.80 fee + $0.70 VAT). Recording `finish_reason` in the call log was set aside (a schema change; the guard covers it). RS-06 and the notebook move to tag `m0-p2.4d`.

**One writer at M0 scale (2026-11-10, user decision).** OpenRouter declined every card from 2026-11-07 and support did not answer, so GLM 5.2 writes all 55 M0 seeds in a new questions version, `v0b`; `v0` (GLM's 28 seeds, MiniMax's 27 with Stage A only) is kept unchanged. `questions reassign --from v0 --to v0b --writer glm-5.2` keeps GLM's seeds whole with their call-log lines and empties the other 27 (`questions/reassign.py`, `test_questions_reassign.py`). `check --checker own` lets the one writer give the verdict; the check report and the writer report say so, and the writer rule's decision covers one writer. Spec first: Build specs, Design (*At M0 scale, one writer*), Evidence, Runbook. Run sheets: RS-05b (new), RS-06 to RS-08 and RG-03 moved to `v0b`; the notebook to tag `m0-p2.4e`. Stated costs: no cross-check at M0 scale, and MiniMax M3 is not qualified; it must clear the writer bars on its own seeds before it writes at full scale. `questions plan` still needs two writers, so a one-writer full-scale plan would need a spec change first.

**Next (the user's real runs, in order):** RS-05b (make `v0b`, then Stage A and B for the 27 reassigned seeds); tag `m0-p2.4e` after this merge (never move a tag) and RS-06 with `--checker own`; RS-07; RG-03 (all three members); RS-08, which ticks gate G2a. Still open: about US$0.12 owed to OpenRouter for MiniMax's Stage A calls.

**Writer check (2026-11-11, RS-07 and RS-08; reports ac-navalta/lexroute-ph#31 and ac-navalta/lexroute-ph#32).** 39 PASS seeds rated blind, two raters each, with one settling round of 15. GLM 5.2 missed first-try pass (53%) and equivalence (64%); band cut-offs kept. Team decisions (2026-11-12): prompt set `v2` (a shared brief from Stage A, banned terms limited to legal and multi-word terms, an L3 quote filter and an L3 answer-point rule), RG-03 examples, and a 20-seed rerun as questions `v0d`. The raters' fix suggestions in `notes` are applied in the sheet after the rerun decision. Spec first: this PR (Build specs, Runbook P2.2–P2.4a, Design, Evidence, RG-03); code, the `_v2` prompt files and the run sheets follow.

- [x] Prompt set `v2` and `questions plan --after --prompts` (Build specs, *Code acceptance checklist*, Session 4), 2026-11-12: the four `_v2` prompt files; `StageA.ask`, `key_facts`, `provenance.prompts`, `planned_after`; the v2 reply checks and banned terms (`stage_a.py`); the brief into Stage B (`stage_b.py`); the rerun grid, `--after`, one writer and the L3 quote filter (`plan.py`); the brief's sheet columns, only in a v2 version (`sheet.py`); the rerun decision and strict equivalence (`report.py`). Tests in `test_questions_plan.py`, `test_questions_stages.py` (including rule 7 for set v2), `test_questions_sheet.py`, `test_questions_checks.py`, `test_prompts.py`.
- [x] Run sheet RS-10 (plan, Stage A and B for `v0d`), its commands and scripts tested on the fake corpus; its *After this sheet* table lists what changes in RS-06 to RS-08 for `v0d`. The questions notebook moves to tag `m0-p2.4f` and `VERSION = "v0d"`.
- [x] The rerun: `v0d` planned, generated, checked, rated (RG-03), reported; the team's decision; gate G2a (2026-11-13). Reports: RS-10 ac-navalta/lexroute-ph#36, RS-06 ac-navalta/lexroute-ph#37, RS-08 (see its run report). GLM 5.2 with prompt set v2 clears all five bars (first-try 75%, tries 1.21, band 100%, rejected 5% / 5%, equivalent 95%). Decision: GLM 5.2 qualified; MiniMax M3 may qualify until full-scale P2.1 starts (20 seeds, prompt set v2, checked by GLM), otherwise GLM writes every full-scale seed.
- [ ] Before full-scale P2.1: MiniMax M3's qualification (a paid route to it; then a spec and code change so GLM checks MiniMax's seeds), or the record that it did not qualify.
- [ ] Tag `gate-G2a` on the commit that merges this.

**Next:** commit `docs/cards/writer_check_v0d.md` (RS-08 step 5) and do RS-06's check 4 (the overlap read); tag `gate-G2a`. Gate G2a is passed (2026-11-13); M0 continues with P3 (Session 5) and the M0 run.

## Session 5: runs (P3.1–P3.4, P3.6, P3.8–P3.9, M0.1)

Built 2026-11-12 and 2026-11-13 on branch `claude/trusting-babbage-t510ft` (ac-navalta/lexroute-ph#39), one commit pair per step (the spec first, then the code). Every recommended decision was accepted by the user, checked before it was written down, and recorded in Build specs, Evidence and the spec-change table below. Tested with the stub LLM, a stand-in vLLM and the FakeEncoder only; no model was loaded and no paid call was made.

- [x] Features, routes R1–R3, the rule router, and configs `c0.yaml`–`c5.yaml`.
  - [x] P3.1 features (2026-11-12): `features.py` (language, code-switch ratio for every question, tokens, clauses, connectives, glossary hits, article references, question-type cues, probe features from R1's two lists) and `tests/unit/test_features.py` (100% coverage). Rules in CONVENTIONS, *Router features*. The glossary's everyday words wait for the team's boxes in CONVENTIONS.
  - [x] P3.2 route R1 (2026-11-13): `routes/__init__.py` (`Searcher`, `RankedList`, `RouteResult`) and `routes/r1.py`; C1 runs R1's code with the dense list only, and logs route `none`; the reranker accepts only `off` until P4.2 (also checked by `require_runnable`). `tests/unit/test_routes.py` and `tests/integration/test_routes_r1.py`, 100% coverage of `routes/`.
    - Open for P4.5: the rank-based evidence score is 1 for every C1 question, so C1 never abstains (Build specs, *Context assembly and abstention*, item 6; pinned by `test_c1_evidence_score_is_always_1`).
  - [x] P3.3 route R2 (2026-11-13): `routes/r2.py`, `prompts/rewrite_v1.txt`, `prompts/hyde_v1.txt`; `tests/integration/test_routes_r2.py` proves no rewrite or HyDE text reaches the context (marker words), and that a Tagalog-shaped question finds its article only through the rewrite.
  - [x] P3.4 route R3 (2026-11-13): `routes/r3.py`, `prompts/decompose_v1.txt`, `r3.link_window`; tests for the 3-sub-query cap, one hop, the iteration cap (above 1 refused until specified) and hand-computed links.
  - [x] P3.8 rule router and configs (2026-11-13): `router.py` (C5: 2+ connectives or 30+ words → R3; Filipino with ratio ≤ 0.30 → R2; else R1), `configs/m0.yaml`, `generator.*` and `router.tau` as Build specs has them.
- [x] The generator wrapper, with vLLM, API and stub backends, the `thinking`, `decoding` and `aux_thinking` settings, and `tokens_thinking` in every log line (2026-11-13): `generate.py`, `llm/vllm_backend.py` (CPU tests against a stand-in; `tests/integration/test_vllm_gpu.py` marked `gpu`), `prompts/answer_v1.txt`, `prompts/answer_closed_v1.txt`, the `gpu` extra (vLLM 0.32.0).
- [x] A test where a run is killed mid-way and resumes with nothing missing or duplicated (2026-11-13): `test_killed_run_resumes_with_nothing_missing_or_duplicated` stops a C5 run at question 4, adds a torn last line, and resumes it to exactly the 8 questions in order.
- [x] `lexroute demo` on the fixture corpus with the stub (2026-11-14): `demo.py`, `notebooks/colab_demo.ipynb`, `tests/integration/test_demo.py` (C0, C1 and C5 screens; `--question` and typed input; a failed question doesn't stop it; nothing written). Run sheet [RS-13](runsheets/RS-13-live-demo.md); rehearsed on Colab at `m0-demo1` (user, 2026-11-14: all fine; no Run report filed). Now the backup to RS-14.
- [x] `lexroute demo --web`, the demo as a web page (2026-11-14): `demo.py` (`stages`, `make_server`), `demo_page.html`, `tests/integration/test_demo_web.py` (99% coverage of `demo.py` with the screen tests), `notebooks/colab_demo.ipynb` (background start, Colab's link, the text demo as cell 8; the exception written into `test_notebooks.py`). Run sheet [RS-14](runsheets/RS-14-live-demo-page.md).
  - [x] RS-14 rehearsed on Colab (2026-11-14; A100, `gemma-4-31b`, tag `m0-demo2` = `baefeac`; Run report ac-navalta/lexroute-ph#55, filed by Claude from the user's account): about 10 minutes to `ready`; Colab's link opened the page; the trace for all six example questions matched RS-14 step 4; no citation outside the context; English answered in English and Filipino in Filipino; the out-of-scope question answered `INSUFFICIENT:`.
  - [x] The page as a chat (2026-11-14, user: "usual chatbot style, simple, clean, minimalist"): `demo_page.html`, Build specs, RS-14 updated (same cells and commands; tag `m0-demo3`).
  - [x] The page redesigned (2026-11-19, user: "redo the interface of the demo … start from scratch"; direction D, the clean standard): `demo_page.html` rewritten, Build specs, RS-14 updated (same cells and commands; tag `m0-demo4`), `colab_demo.ipynb` tag.
  - [ ] Screenshots of the six example questions, taken at the next rehearsal: the backup if no GPU is free on presentation day (none were taken on 2026-11-14).
- [x] The demo on AWS (2026-12-02, user: no Colab units for the 2026-12-03 demo; option B, C1 and C5 with Gemma): run sheet [RS-20](runsheets/RS-20-demo-aws.md). Rehearsed live on 2026-12-02 (Ohio spot `g7e.4xlarge`, six questions covering R1, R2, R3 and out of scope; screenshots kept). On 2026-12-03 the stopped spot machine couldn't restart (no spot capacity), so the demo used the screenshots. Everything was then deleted: the spot request, the machine, its volume, the image and its snapshot. Run report [ac-navalta/lexroute-ph#106](https://github.com/ac-navalta/lexroute-ph/issues/106) (filed by Claude at the user's request). Lesson for the defense: on-demand with a capacity reservation and a ready image, not spot; a defense-day run sheet is to be written.
- [x] `lexroute sample demo` and `demo --web --samples`, the built-in samples (2026-11-29; spec approved by the user the same day): `demo_samples.py` (the draw, the rebuild of a stored answer from its log line), `demo.py` (`GET /samples`, *Run again live* with `compare`, `exists` on each citation), `demo_page.html` (sample buttons, the Scores box, *No answer key*), `colab_demo` (`SAMPLES`), `tests/unit/test_demo_draw.py`, `tests/integration/test_demo_samples.py` (99% coverage of `demo.py` and `demo_samples.py`). Run sheet [RS-19](runsheets/RS-19-demo-samples.md).
  - [x] RS-19 step 1 (2026-12-28, by Claude at the user's request, on the real M0.1 logs): `data/demo_samples_m0.jsonl`, 10 samples, SHA-256 `ff8e9be6…3c26dd9`, copied to Drive. C5 is judged correct on 2 of the 10 (S01, S06), C1 on none.
  - [ ] RS-19, the rest: rehearsed on Colab.
- [x] The demo's examples moved to Book IV (2026-12-28, user: the adviser narrowed the scope to Obligations and Contracts): the two inheritance cards became two loan-interest cards (still R3), `tests/unit/test_demo_examples.py` checks each card's route, RS-14 and `colab_demo` name tag `m0-demo6`.
  - [ ] Run sheet [RS-21](runsheets/RS-21-defense-day-demo.md), the pre-defense demo of 2027-01-04 and its backups: written, not run yet.
- [x] `lexroute run` end to end on the fixture corpus with the stub (2026-11-13): `pipeline.py` and `tests/integration/test_run.py` (C0–C5 from one command; each condition's route and lists; resume; failed questions; the refusals). `tests/fixtures/questions_small.jsonl`.
- [x] P3.9 smoke run (2026-11-13): `notebooks/colab_run.ipynb` and run sheet [RS-11](runsheets/RS-11-smoke-run.md); run on Colab (A100 80 GB, no G4 free) with SEA-LION and Qwen at `m0-p3.9` and Gemma at `m0-p3.9c`, 18 runs `done`; Run report ac-navalta/lexroute-ph#48. Two fixes on the way, each with its own tag: vLLM context length 8,192 (ac-navalta/lexroute-ph#42, `m0-p3.9b`) and helper replies read after removing a code fence (ac-navalta/lexroute-ph#44, `m0-p3.9c`).
  - Open for M0.1: `answer_v2` (decided (b) in RS-11): the Filipino disclaimer line in rule 6, "answer an English question in English" in rule 4 (Gemma 29 of 30 English questions answered in Filipino, SEA-LION 7), and an example ID in rule 2 that is not a real article (Qwen copied `[CC-1673]` twice in C0).
- [x] RS-12 part 1, the `answer_v2` check (2026-11-14; Gemma on a G4, SEA-LION and Qwen on an A100; tag `m0-m0.1`): English questions in English 10/10 for all three; Filipino disclaimer Gemma 6/10, SEA-LION 9/10, Qwen 9/10; no copied example; no citation outside the context. Gemma's runs were C0–C5 (the command wasn't replaced), so it has four extra runs. **Decision (user): the generator writes the closing line** (Build specs, *Answer contract v2*); parts 2 and 3 run at the tag with that step. On the G4, SEA-LION would not start (`max_num_seqs (1024) exceeds available Mamba cache blocks (616)`): vLLM picks larger defaults on the G4, so SEA-LION and Qwen run on an A100 (user's choice; a `max_num_seqs` cap is the fix if a G4 is ever the only GPU).
- [x] Same vLLM engine limits on every GPU (2026-11-19, user: "each model runs on whatever GPU I use"): `llm/vllm_backend.py` sets `max_num_seqs` 256 and `max_num_batched_tokens` 8,192 (the A100 defaults) instead of vLLM's GPU-dependent ones; the run manifest records both; `test_engine_limits_are_fixed_and_match_build_specs`. Build specs *Every tunable number*, Evidence, R13, RS-12 (tag `m0-m0.1d`, a 2-question SEA-LION check on a G4 first, all three models on one GPU type) and RS-14 updated.
  - [ ] The G4 check run by the user (RS-12b step 2).
- [x] RS-12b (2026-11-19, user: "one source of truth"): parts 2 and 3 of RS-12 rewritten as one sheet to follow from top to bottom (G4 only, the G4 check first with `--step G4-check`, the whole of cell 2 for each step); RS-12 keeps part 1 as the record. Part 1 ran on two GPU types (Gemma on a G4, SEA-LION and Qwen on an A100) and is not repeated (user): a pass/fail prompt check, not compared between models.
- Open, for M0.1: whether the M0 run takes `v0d`'s seeds as well as `v0b`'s once they are rated (`configs/m0.yaml` has `v0b` only).
- Open, for P4.5: the rank-based evidence score is 1 for every C1 question, so C1 never abstains (Build specs, *Context assembly and abstention*, item 6; pinned by `test_c1_evidence_score_is_always_1`).

## M0 code gate

- [x] **In CI**, on the fixture corpus with the stub LLM: `lexroute run` for C1–C5 writes schema-valid logs, and `score retrieval` and `score citations` produce their score files (`test_m0_code_gate_ci_half`, 2026-11-13).
- [x] **On Colab**, the same commands run on the real v0c corpus and the M0 questions with the three generators (the P3.9 smoke run at M0 scale): RS-11 (2026-11-13; `score retrieval` 150 rows and `score citations` 180 rows from the 18 runs; ac-navalta/lexroute-ph#48).

## M0.2: score and dry-run the checks (started 2026-11-22)

The runs session's plan, agreed with the user on 2026-11-22: every piece that needs no GPU first, then the judge, built on fixtures, then one cloud GPU session for it.

- [x] **1. Retrieval and citation scores, and the retrieval reading** (2026-11-22): `score retrieval` and `score citations` take `--step` (`--step M0.1` picks the 42 M0 runs); `lexroute report m0` writes `scores/m0_readings_m0.md` (`eval/readings.py`: Recall under C1 and C2 by language and level, Recall@5 for C1–C5, the identity check, the `INSUFFICIENT:` shares). Run sheet RS-15, tested on fake data.
- [x] **2. `score cost` and the cost reading** (2026-11-22): `scores/cost_m0.csv` (one row per answer, C0 included; `tokens_out` with thinking; `gpu_seconds` = `total_ms` ÷ 1000; `pesos` blank until M0.3) and the *Cost* section of `report m0` (means over all 116 questions, ratio of means to C2 for C2–C4, C2's main run against its rerun). Added to RS-15, with the values the run reports imply.
- [x] **3. The rule router's routes and the within-one-load check** (2026-11-22): `report m0` sections *The rule router (C5)* (routes by language, Filipino band and level; agreement across generators; why each R3; the rule re-applied to the logged features; Filipino questions read as English) and *Do answers repeat within one load?* (identical text against the same route's fixed run; first differing character; R1 against C2's rerun). An integration test reads logs written by `run`. Added to RS-15.
  - [x] Evidence, *vLLM context length*, corrected (2026-11-23) from RS-15's repeat section: Gemma 114 of 116 identical within one load; S0070-EN's C5 answer matches C2's fresh-load rerun.
- [x] **4. The MS4 loop check** (2026-11-22): `report m0` section *Decoding (MS4)*: a 20-word span 3+ times without overlap (words as written, a stand-in for tokens), the answer call cut at its cap, the share per model, up to 5 loops shown, and the decision the rule gives; a 10-word count for information. Added to RS-15.
  - [x] M0.1's decoding setting recorded (2026-11-23): greedy kept, 0 of 696 answers per generator looped or hit the cap (Build specs, *Every tunable number*).
- [x] RS-15 run on the real M0.1 logs (2026-11-23, by Claude at the user's request, from Drive): retrieval 2,088 rows, cost 2,436, from 42 runs; every check passed (identity 106 of 106 for C1 and C2; cost matches the run reports; router 18 / 10 / 88 for every model). Risk register R2 and R4 updated.
  - [x] `score citations` (RS-15 step 3), run by Cedric on the laptop on 2026-11-28 (the decisions file is over the Drive connector's 10 MB limit, so it couldn't be fetched in the cloud session): `scores/citations_m0.csv`, 2,436 rows from 42 runs, SHA-256 `ecaa3e9d…466d878e`, on Drive. Under C1–C5 every cited ID exists and 99–100% were among the sources given; closed book (C0), SEA-LION and Qwen cite a few IDs not in the corpus (4% and 1%); gold-statute recall 0.23–0.38 with search, 0.04–0.07 closed book (ac-navalta/lexroute-ph#71).
- [x] **5. The 40-answer dry-run sheet** (2026-11-23): `sample grading --split m0` (`eval/grading.py`: 10 in-scope seeds 4 / 3 / 3 by level from `v0b` and `v0d`, models rotated 4 / 3 / 3, English and Filipino under C1 and C5; the blind CSV and the private key; points without source IDs); `report m0` section *Judge dry run: the members* (share correct, minutes, κ overall / EN / FIL with a seed bootstrap interval, the answers to settle, the settled copy). Review guide RG-06, run sheet RS-16, tested on fake data.
  - [x] RS-16 step 1, the draw (2026-11-23, by Claude at the user's request, on the real M0.1 logs): `data/grading_m0.csv`, 40 answers from 10 seeds (SEA-LION 4, Gemma 3, Qwen 3; 20 EN, 20 FIL; 20 C1, 20 C5), SHA-256 `f02d04a6…175f71c`, on Drive in `lexroute-ph/data/`; nothing outside the answer text names a run, model or source ID. The key, `grading_m0_key.csv` (SHA-256 `91f38de7…6473a522a`), is in a separate Drive folder, `lexroute-ph-private` (not shared; inherited permissions off), for the pipeline lead only.
  - [x] Two members graded (RG-06), the 9 splits were settled, and `report m0` was run (2026-12-26; Run report [ac-navalta/lexroute-ph#108](https://github.com/ac-navalta/lexroute-ph/issues/108)): members' κ 0.06 (−0.14 to 0.36), settled 6 of 40 correct; Muse agrees with the settled copy on 37 of 40, κ 0.63 (0.00 to 1.00). The pipeline lead settled all 9 alone (holidays), and two of `lc`'s minutes are estimates.
    - [ ] Still to add to #108: the graders' Review reports and `lc`'s two real minutes.
  - [x] RG-06 made clearer from the dry run (2026-12-28): one meaning of `legally_wrong`, the same as `prompts/judge_v1.txt`; `partial` and `missing` with examples. For the law students' guide too.
- [x] **6. `score answers` (the judge)** (2026-11-23), on fixtures with the stub: `eval/judge.py` (`judge_v1` with the points as reference and rubric, without source IDs; a strict reply check; three tries; batches of 64 through one vLLM call; a call log to resume from, refused on a changed judge or prompt; an answer still invalid after three tries left out and listed; `correct_human` from the settled copy); `report m0` section *Judge dry run: the judge* (κ against the settled grade, P4.4's bars as a first look); `prompts/judge_v1.txt`; `system_prompt` in `models.yaml`; Muse's output cap 4,096.
  - [x] Muse Glimmer 30B's model card read (2026-11-23, by Claude at the user's request): `sampling` temperature 1.0, top_p 0.95, top_k 64; `system_prompt` `Reasoning strength: high` (user's choice). The card doesn't say reasoning can't be switched off, as the 2026-11-06 notes below did; it names no minimum vLLM version (ours is 0.32.0: RS-17's first GPU step checks the load).
- [x] **7a. The judge's cloud run sheet RS-17** (2026-11-23): AWS `g7e.2xlarge` (spot if the quota allows, persistent, stop on interruption), install at `m0-m0.2a`, only the logs, question files and `models.yaml` copied in (no grading file: ETHICS.md), a 64-answer timing sample with its replies read by eye, the stop rule (≤ 5.9 s per answer, i.e. ≤ 4 GPU hours for the 2,436 answers; medium once if high is over), the full run, results back, shutdown with checks. Every `lexroute` command rehearsed with the stub; the AWS steps can't be tested here.
  - [x] Run sheet RS-18 (2026-11-28): the one-time AWS setup before RS-17 (MFA, the credit, a region offering `g7e.2xlarge`, the budget alert, the quota requests, key pair `lexroute-judge`, security group `lexroute-ssh`, the AMI, the terms check, an optional test login, the GitHub read-only token). RS-17 now uses its key pair and security group. Untested from here: Claude Code can't open the AWS console.
  - [x] RS-18 gains step 0 (2026-11-28): the thesis runs in its own AWS project, `lexroute-ph`, separate from *Escape Velocity* (user); stop if the US$200 credit doesn't cover it. RS-17 launches inside it.
  - [x] The card changed to the H100 80 GB (2026-11-29, user): the AWS account is held to Sydney, where the RTX PRO 6000 isn't offered; RS-18 asks for the P quota (16 vCPUs) and RS-17 uses `p5.4xlarge`. Evidence, Risk register R13 and ETHICS.md updated; Google Cloud on a teammate's trial.
  - [x] The card changed back to the RTX PRO 6000 (2026-11-30, user): AWS's advanced features activated (credit kept), the Region policy edited, and a survey of all 17 Regions (`tools/gpu_survey.py`) chose `g7e.4xlarge` in `us-east-1` (US$4.00/h on demand; `us-east-2` the backup). RS-18 asks for the G and VT quota (16 vCPUs) in both Regions; RS-17 uses `g7e.4xlarge`. Evidence, Risk register R13 and ETHICS.md updated.
  - [x] The pipeline lead ran RS-18 (2026-11-30; Run report [ac-navalta/lexroute-ph#99](https://github.com/ac-navalta/lexroute-ph/issues/99), filed by Claude at the user's request): project `lexroute-ph` with the US$200 credit (expiry October 2027), MFA on the project and the management account, budget `lexroute-monthly`, the G and VT quota (16 vCPUs, on-demand and spot) requested in `us-east-1` and `us-east-2` (all four *CASE_OPENED*), key pair `lexroute-judge` and security group `lexroute-ssh` in `us-east-1`, image `ami-0ba1ac2e319bff082` (Base, Ubuntu 24.04; fallback `ami-099ae918357a6f964`), the terms agreed by all three members, the test login worked and nothing is left running. Region policy narrowed to Sydney, `us-east-1`, `us-east-2`, `us-west-2`. Open: the quota decisions (a comment on #99).
  - [x] The judge's verdict reader fixed (2026-12-02, user: option A with B as fallback): RS-17's first timing sample (tag `m0-m0.2a`, Ohio spot `g7e.4xlarge`, RTX PRO 6000 confirmed) left 33 of 64 out because the reader took the JSON template in Muse's plain-text reasoning; `judge.read_verdict` now reads after the last `to=user`, else the last valid verdict. Build specs item 3, Evidence, RS-17 (tag `m0-m0.2b`, timing sample `m0-timing2`), RS-20; tests in `test_eval_judge.py` (judge module 100%).
  - [x] The user ran RS-17 (2026-12-02; Run report [ac-navalta/lexroute-ph#104](https://github.com/ac-navalta/lexroute-ph/issues/104), filed by Claude at the user's request): Ohio spot `g7e.4xlarge` (RTX PRO 6000; `us-east-1` had no on-demand capacity), tag `m0-m0.2b` after the reader fix; timing sample `m0-timing2` 0 of 64 left out at 2.78 s; full run `m0` 2,436 graded, 0 left out, 2.39 s per answer (1 h 37 min, about US$3.70). Muse's correct share: C0 7%, C1–C5 9–12% (C3 highest); legally wrong C0 67%, C1–C5 28–36%; not yet checked against people (RS-16, then `report m0`). Machine kept for the demo (RS-20); its shutdown is reported there.
- [ ] 7b. With the judge's grades: M0.2 step 3 (disagreement C1 vs C2 and C1 vs C5, English–Filipino flip-together, the run-to-run flip rate, C1's language gap), the headroom reading and the route mix (step 6).

## Review fixes (2026-11-15)

A review of the whole study on 2026-11-14 and 2026-11-15 (the research design, and the code end to end) found 20 flaws in the research plan and 24 in the code and process. The user asked for all of them to be fixed in one pass, with the authority to change the spec. Built on branch `claude/lucid-tesla-y0slam` from `origin/main`, spec first, then code, in seven commits. It touches both streams' files (CLAUDE.md, *Two sessions at once*), as asked. No live call, no model, no data: everything is tested on fixtures and the stub. 1,223 tests pass (1,156 before); coverage 98%.

**The reasons, the evidence and the alternatives rejected are in Evidence, *Review fixes (2026-11-15)*: 28 rows, and 4 for what was left alone.**

Code (each with tests):

- [x] Retrieval is rescored at the width the run fused; R3 cuts its `links` list before logging (`eval/retrieval.py`, `eval/scoring.py`, `routes/r3.py`).
- [x] A reply is read by its first JSON object; a retry samples, so it is not a repeat of the failed reply (`llm/base.py`, `llm/vllm_backend.py`).
- [x] A citation after the full stop belongs to the sentence before it (`eval/citations.py`).
- [x] The run manifest; `--resume` refused when the code, a prompt, the model entry or a data file changed; `-dirty` in the code tag (`manifest.py`, `pipeline.py`, `registry.py`).
- [x] The question's text in every log line; `score` reports questions edited since their run (`schemas.py`, `eval/scoring.py`).
- [x] A stopped run is marked `failed`; a new run refuses a log file the registry does not know; the end-of-run count reads the log once (`pipeline.py`).
- [x] The test seal on rows: `io.read_unsealed_seeds`, and a test that fails if a module reads seeds directly.
- [x] `abstain.threshold` refused until P4.5 (`config.py`); the evidence score's ceilings pinned by a test.
- [x] A learned router's probe is searched once and counted; helper calls keep `finish_reason`; a query is encoded once.
- [x] The closing disclaimer is removed only when it is a sentence of its own (`generate.py`).
- [x] Prompt set v3: `check_v2`, required points without their source IDs (`questions/`, `prompts/check_v2.txt`).
- [x] Statute gold is every statute source unit, whatever its law (`questions/plan.py`).
- [x] The writer card: intervals and rater agreement; the check report: losses by planned level and band (`questions/report.py`, `eval/stats.py`: `cohen_kappa`, `wilson`).
- [x] `lexroute questions words`: the code-switch hand check (`questions/words.py`).
- [x] Citation links read "NCC"; pages are cached whole or not at all (`ingest/citations.py`, `scrape/cache.py`).
- [x] `wordfreq` and `lingua` pinned exactly; CI also runs Python 3.13 on Linux and gates overall coverage at 90%.

The plan (Design, Runbook, Build specs):

- [x] H1 is the confirmatory family (two comparisons, Holm); its metric is correctness. H2 is a non-inferiority claim with a margin of 8 points (*proposed*) and one cost unit, mean seconds per question. H4 is an estimate with its CI. The human-sample correction is a bias check beside the judge-label tests. A family-balanced estimate sits beside each pooled one.
- [x] The M0 run includes C0; the M0 gate reads retrieval recall, the oracle's lead, the cost ratios and C5's route mix.
- [x] Dev holds at least 10 out-of-scope seeds; P4 keeps a default unless a candidate beats it by more than the paired half-width; P4.5 chooses the evidence score first.
- [x] Before full-scale P2.1: the lawyer's validity pass, the code-switch hand check (RG-04), the citation-link check (RG-05). At P2.4 dropped seeds are replaced in their cell; at P2.8 the lawyer marks whether each L3 question needs its decision.
- [x] Design, *Limits a reader should know*: what L3 measures, which seeds survive, who judged naturalness, the level in the wording, whether the law is current.
- [x] `docs/Risk-register.md` (21 risks, each with an owner, a mitigation, a review date and a status); ETHICS.md: the people who review and grade, and how AI assistance was used; review guides RG-04 and RG-05.

**Decisions taken for the team in this pass (veto any; each is one row in Evidence):** H4 becomes an estimate; H2's margin is 8 points and its cost unit seconds; H1 alone is confirmatory; the PPI correction is a bias check; retries sample at temperature 1.0; the run ID keeps its form and sessions run one at a time; the rule router is left as frozen.

**Not done, on purpose:** a licence and `CITATION` file (the owners' choice); real questions (reverses a locked decision; listed as open); a type checker (its own change); fetch-time sidecars in the page cache. Not built yet, as before: the full-scale question plan, `split`, `seal` and `carry` (P2 at full scale).

**Next, in order (the user's real runs and checks):**

1. Merge this branch; tag the merge commit **`m0-m0.1c`** (never move `m0-m0.1b`). RS-12 parts 2 and 3 run at `m0-m0.1c`, with C0 added (the sheet is updated).
2. Send the reviewer requests (P0.4): the lawyer and two law students. It is the most urgent open risk (Risk register, R1).
3. RG-04 (two members, about 2 hours each) and RG-05 (one member, about 2 hours), each with a Review report.
4. At the M0 gate: read the four M0.2 readings and confirm or change the proposed margins.
5. Ask the lawyer for the validity pass before full-scale P2.1; check the university's requirement for annotators (ETHICS.md).

## Not in the checklist, still open from P0 (Gate G0)

- [x] Team kit for members without Claude Code (2026-11-05): `docs/Getting-started.md`, `docs/Repo-tour.md`, run sheet RS-01 (rebuild the v0b keyword index and match its fingerprints), review guides RG-01 (corpus card) and RG-02 (passage labels on 20 decisions), and the *Run report* / *Review report* issue forms. CLAUDE.md has the matching *Working agreement*.
  - [ ] Each member runs RS-01 and files a Run report.

- [x] `notebooks/colab_template.ipynb` (P0.1) is written and kept thin by `tests/unit/test_notebooks.py`.
  - [ ] Someone runs it once on Colab and sees the GPU name printed. This needs the `gate-P0` tag (or temporarily set `TAG` to a commit hash).
- [x] `CONVENTIONS.md` (P0.2) is drafted. Items marked *proposed* need confirming.
  - [ ] All three members agree (the boxes at the end of the file).
- [x] `ETHICS.md` (P0.5) is drafted.
  - [ ] A person fills in the **TO CHECK** cells (robots.txt and terms for each M0 source) and agrees the Filipino disclaimer.
    Partly done (Anthony Cedric Navalta, 2026-11-07): the rate limit is confirmed against robots.txt, the Filipino disclaimer is agreed, and both hosted-provider rows are confirmed. Still open: the RA 9653 and Rule 70 rows (full scale).
- [ ] Reviewer requests sent (P0.4).
- [ ] Tag `gate-P0`.

## Model selection and the full-scale recalibration (2026-11-06)

**Decisions (user, 2026-11-06, final form).** Design, *How the models are chosen*:

- Generators: Gemma 4 31B, SEA-LION v4.5 27B and Qwen 3.6 27B on the G4, tested as a **co-equal set** ("we tested the architecture with three generators"), thinking off, one router per generator. Each hypothesis is tested once across all three; each generator's estimate is a consistency check.
- **No selection pilots.** Every model is chosen from the literature and benchmark data under the role-family rule, with each choice labelled by its basis (literature, benchmark, model card, our data, engineering judgment), then checked against human judgment before use. This replaced, the same day, an earlier plan with a six-arm generator pilot and a Gemini reference (the user's reasons: the contribution is the architecture; pilots this small mostly measure noise).
- Writers: GLM 5.2 and MiniMax M3, half each, cross-checking; qualified at M0 scale (P2.4a). Muse Glimmer is not a writer.
- Judge: Muse Glimmer 30B on the G4, used if it clears κ ≥ 0.70 (≥ 0.60 on Filipino) against the law students' grades; fallbacks in order gpt-oss-120b, the pair, DeepSeek V4 Pro (hosted).
- No closed-model generator (a limitation); humans grade every answer for 10% of test seeds; no real questions (a limitation).
- **Two passes through one runbook (final form, 2026-11-06).** M0 is a scale, not a separate document: every step runs first at M0 scale on v0c, then at full scale on v1. The M0 pass: about 50 seeds with both writers (P2.4a, gate G2a), the P3.9 smoke run, a C1–C5 run with the three generators plus a rerun (M0.1), scoring and a judge dry run on 40 team-graded answers (M0.2), and a report that sets decoding, the test size (150–200, power rule) and the budget (M0.3, M0 gate). M0 seeds join train only if their gold is byte-identical in v1 (`questions carry`).
- **Level mix and the M0 grid (user, 2026-11-06):** a third per level in every split, fixed now and never changed from route results; M0.2 reports the route mix only. M0 grid: 50 in-scope seeds at 17 / 17 / 16 by level, each level split across the three bands (6 / 6 / 5, 6 / 5 / 6, 5 / 6 / 5), writers alternating within each cell, plus 5 out-of-scope. - **D1 and personas (decided by Claude at the user's request, 2026-11-06; veto either):** M0 uses Books IV, III and II. Their citing decisions in v0c are 57, 15 and 9 (corpus card); Book I is mostly repealed and the preliminary title is general. Seeds per book IV / III / II: L1 7 / 5 / 5, L2 7 / 5 / 5, L3 10 / 3 / 3 (L3 follows where citing decisions exist). Personas by book: IV tenant, landlord, buyer, seller, borrower; III heir, surviving spouse; II landowner, co-owner, neighbour; out-of-scope worker, taxpayer, accused (Build specs, *Every tunable number*). (Earlier the same day the plan briefly had no M0 pass and a fixed 200 test seeds; the user restored the M0 scale.)

**Live checks (2026-11-06, approved by the user).**

- SEA-LION v4.5 (`aisingapore/Qwen-SEA-LION-v4.5-27B-IT`): base Qwen3.6-27B, distilled from Qwen3.5-397B-A17B on SEA-Instruct-2602, MIT. No other company's model named: family Alibaba, no clash.
- Muse Glimmer 30B (`meta-models/Muse-Glimmer-30B`): Apache 2.0 plus Meta's usage policy; distilled from Meta's Muse Spark; lists LLM-as-a-judge as an intended use. Reasoning is set by level (low to xhigh) and can't be switched off. About 60 GB in BF16, so it fits the G4. Whether the download is gated was not visible.
- Gemma 4 31B-it and Qwen3.6-27B: Apache 2.0. Both recommend sampling at temperature 1.0 in thinking mode; neither states a thinking-token budget. Qwen3.6 thinks by default (`enable_thinking: False` switches it off; vLLM ≥ 0.19, `--reasoning-parser qwen3`). Gemma switches with `enable_thinking` or a `<|think|>` system token.
- Prices (official pages): DeepSeek V4 Pro $1.32 / $3.96 per 1M tokens at peak, half off-peak; MiniMax M3 $0.30 / $1.20 ("permanent 50% off"); GLM 5.2 $1.40 / $4.40. The hosted-judge reserve is about ₱5,100–8,800 off-peak (at ₱63 per US$; it was ₱4,700–8,100 at the ₱58 first assumed, corrected 2026-11-07).

**Citations checked live (2026-11-06, user approved):** Zheng et al. (2023), Li et al. (2025, ICLR 2026), Chen et al. (2023), Susanto et al. (2025, SEA-HELM), Verga et al. (2024), Thomas et al. (2023), Upadhyay et al. (2024), Rahmani et al. (2024), Angelopoulos et al. (2023), Landis & Koch (1977), Connor (1987). Evidence lists each with what is still unconfirmed (two end pages; Thomas et al.'s venue; whether Chen et al. has a journal version).

**Still open:** Colab's compute units per hour for the G4 (read in Colab's Resources panel); the decision date window for v1; reviewer commitments (about 12 lawyer hours on test items; two law students from P4); ETHICS.md TO CHECK cells for the v1 sources.

## Spec changes made along the way

| Date | Change | Why |
| --- | --- | --- |
| 2026-11-05 | Build specs, *Decision segmentation* item 3: inside the Court's ruling, a heading that matches no cue stays `ruling`; a heading that is only a numeral or letter keeps the current segment | Code review: sub-headings and issue numbers relabelled the rest of a segment `other`, including the Court's disposition (GR-222312, GR-260233) and the issues of GR-257827. The user approved the recommended rule |
| 2026-11-03 | `stage_a.answer_points` is a list of `{point, source}` | Matches the Stage A prompt; keeps the link from each point to its source for the necessity check |
| 2026-11-03 | `condition` key in configs (null in base; set in each `cN.yaml`); `run` refuses C8 | The condition is part of the config's content and hash, never taken from the file name |
| 2026-11-03 | `registry init --dummy` | Writes the G0 test row with one command |
| 2026-11-03 | Run IDs: a new run that would collide gets `_2`, `_3`; resuming keeps the ID | Same-day reruns (e.g. P6.2) need distinct IDs |
| 2026-11-03 | Citation checker: "in force" means not repealed | M0 validity is mostly `unverified`; see Evidence |
| 2026-11-03 | Retrieval metrics section: fused ranking from logged lists, scored by `cite_id` with first-occurrence dedup | Gold is by `cite_id`; split articles shouldn't take several ranks |
| 2026-11-03 | Decision `cite_id`: a letter prefix is kept (`G.R. No. E-01837` → `GR-E-01837`); also in CONVENTIONS.md, and the citation checker accepts it | Found in the v0 crawl; the user chose the form |
| 2026-11-03 | Decision segmentation cues: "the Court" is the Supreme Court ("Ruling of the Supreme Court" → ruling; "Proceedings before the Court" is not a lower court); a curly apostrophe counts | Pre-merge code review |
| 2026-11-04 | CI runs on Windows as well as Linux | A test that passed on Linux failed on a team member's Windows laptop (a path printed with backslashes); the team works on Windows |
| 2026-11-04 | `scrape decisions` keeps the listing pages (index, year, month) per data version under `data/raw/decisions/_listings/<version>/`; decision pages stay shared and are never fetched twice. ETHICS.md and CONVENTIONS.md say the same | Pre-merge code review: with one shared cache, the v1 crawl would have reused today's listings and missed later decisions. The user chose this design |
| 2026-11-04 | P1.6: an automatic known-item check replaces the hand-written sanity questions (10 in M0, 20 at full scale), in both runbooks, Build specs (*Known-item index check*) and Design | The question set is fully synthetic, with nothing hand-written (user decision); a known item has one right answer, so no judgment call is needed |
| 2026-11-04 | Build specs: the BM25 algorithm and file format; `retrieval.bm25_k1: 1.2` and `retrieval.bm25_b: 0.75` in base.yaml; the dense index format; the `dense` optional extra (sentence-transformers, faiss-cpu) | Build specs left them open; choices proposed and accepted this session (see Evidence, Implementation P1.6–P1.7) |
| 2026-11-04 | Commands: `index build --part bm25\|dense\|all` (dense skipped without a GPU); `index sanity --per-stratum --config`; sanity reports and corpus cards go to `docs/cards/` (committed); new modules `index/sanity.py` and `cards.py`; the optional `docs/cards/corpus_notes_vN.md` | The spec named the files but not where they go; the cards need review by all three members, and `data/` is not in git |
| 2026-11-04 | M0 scope: RA 9653 and Rule 70 are not in M0 (Runbook-M0, Design, Evidence) | User decision; v0b is the M0 corpus |
| 2026-11-04 | CONVENTIONS.md: step tags such as `m0-p1.6` for notebooks that need code before the next gate | `colab_index` needs the dense code before `gate-P1` |
| 2026-11-04 | Known-item check, dense index: the pass bar is whole-text self-retrieval at rank 1, and the first-12-words results are a diagnostic. A rerun of `index sanity` adds only missing sections and never recomputes written ones (Build specs, both runbooks, Design, Evidence) | v0b dense: 33 of 40 on first words, with every miss an opening that says little about its unit; the user chose self-retrieval |
| 2026-11-05 | Build specs, *Known-item index check*, item 2: an opening quoted unbroken in 5 or more units of other `cite_id`s is not eligible | v0c's first check: `GR-262376:ruling:2` opened with a statute's elements quoted in other decisions and ranked 12th (user decision) |
| 2026-11-05 | Build specs, *Commands by runbook step*: `ingest decisions --pages-from <version>` re-parses another version's saved pages and copies its scrape log; CONVENTIONS: a parser fix is a re-parse, not a re-crawl | v0c: the parser fixes applied to v0b's pages with nothing else changed (user decision) |
| 2026-11-06 | Design *How the models are chosen* (new); Evidence rows for models, decoding, writers, judge, relevance labels, test size, human sample, delivery; Build specs: `configs/models.yaml`, seed fields `spec.writer`, `spec.batch`, `review.ratings`, `checks.llm_votes`, `provenance.calls`, log fields `provider` and `tokens_thinking`, generator settings `thinking`, `decoding`, `aux_thinking`, the `relevance_v1.txt` prompt, *Pilot decision rules*, commands `questions report` and `pilot relevance`, new tunable numbers; Full-scale runbook P2.4a and gate G2a, P3.9, P4.3–P4.4 as one round, P6.1, P6.3, P7.2, P7.5, P8.4a; CONVENTIONS *Models* | The model-selection method (user decisions, 2026-11-06) |
| 2026-11-06 | Session 4 decisions (D3–D9, N1–N4): Build specs *Code-switch ratio* (rule B′), *The generation loop* (new), seed fields `spec.topic`, `questions.FIL.generated`, `provenance` keys, `checks.by_try`, `llm_votes` with `try` and `sufficient_unit`, rating `notes`; the call log `qgen_calls_vN.jsonl`; personas by Title; four generated question types; out-of-scope topics; `models.yaml` API fields and `thinking: on`; commands `plan --corpus`, `--backend`/`--limit`, `sheet push/pull --version --tab --raters`; rating tabs and settling; CONVENTIONS code-switch lists; ETHICS provider rows; `.env.example` key names; Design and Runbook P2.1, P2.4a | User decisions, 2026-11-06 (`docs/notes/session-4/SESSION-4-DECISIONS.md`) |
| 2026-11-06 | Build specs, while building Session 4: a capitalised mid-sentence word without a hyphen is skipped as a name (except *I*); each try's `checks.by_try` record is written by its first check (`checked_fil_sha256` tracks rechecks); rating pairs cycle over each writer's seeds in seed-ID order and only PASS seeds go to raters; the third rater settles in their own tab; a decision adds no banned terms; `qgen_oos_v1` prompt text; `request_extra` in `models.yaml`; prompt files ship in the package; `notebooks/colab_questions` | Found while building and rehearsing (commit messages give each reason) |
| 2026-11-07 | Build specs, Commands: `questions stage-a` / `stage-b --writer KEY` | MiniMax's route isn't paid yet; GLM's seeds can run now (user request) |
| 2026-11-07 | Build specs, *Tooling*: `rich` for screen output and `progress.py` (layout); `LEXROUTE_PLAIN=1`; `scrape decisions` reads the listing pages before the first decision page | User request: long runs looked idle |
| 2026-11-06 | M0 becomes a scale inside the one runbook: *At M0 scale* lines, steps M0.1–M0.3 and the M0 gate in `Runbook-Full-scale.md`; `Runbook-M0.md` kept as the record of the v0 corpus; test size 150–200 by the power rule at the M0 gate; command `questions carry`; split `m0` and `gate-M0` kept | The user chose a small pass first (briefly replaced the same day by full scale from the start, then restored) |
| 2026-11-05 | Build specs, *Repository layout* and *Conventions*: `docs/Getting-started.md`, `docs/Repo-tour.md`, `docs/runsheets/` (`RS-NN`), `docs/review-guides/` (`RG-NN`), and the *Run report* / *Review report* issue forms under `.github/ISSUE_TEMPLATE/`. Every real run gets a run sheet before it runs | Two team members don't use Claude Code; they need to run steps, check outputs and record results on their own (user decision). CLAUDE.md has a matching *Working agreement* |
| 2026-11-12 | Build specs: prompt sets (`provenance.prompts`), *Prompt set v2* (Stage A brief `ask` and `key_facts`, its reply checks, Stage B v2, band wording by English words per 15), the v2 banned terms, the L3 quote filter (12 words) and source-run guard (8 words), the M0 rerun grid, `questions plan --after --prompts`, the rerun's report decision and strict equivalence; band cut-offs confirmed. Runbook P2.2–P2.4a and gate G2a; Design (*The brief*); Evidence (*Writer check and prompt set v2*); RG-03 (real examples, `background only:`) | `v0b` missed two writer bars (RS-08, ac-navalta/lexroute-ph#32); team decisions 2026-11-12 |
| 2026-11-12 | Build specs: `provenance.planned_after`; the brief's two sheet columns appear only in a version whose seeds use prompt set `v2`; `--after` also reads version A's plan file for primary articles as first drawn | Found while building set v2: one column layout for every version would break `v0b`'s existing sheet header, and a relabel in RS-06 overwrote a seed's primary article |
| 2026-11-12 | Build specs, *Router features*: `cs_ratio` is the measured ratio for every question (about 1 for English; was "0 for English"), `lang` is read from the text, the glossary is the 36 fixed words plus 74 everyday words, and the rules live in CONVENTIONS (*Router features*, new; also a note on legal terms in the code-switch section). Evidence: two Routing rows | The spec contradicted Testing ("a pure-English question → ratio 1") and left the glossary open; the user accepted both recommendations (Session 5, P3.1 brief) |
| 2026-11-13 | Build specs, *Route mechanics*: R1's lists in full; C1 runs R1's code with the dense list only; the reranker accepts only `off` until P4.2; dense search refuses an index built by another embedder. *Run log line*: `route` is `none` for C0 and C1, and `router_confidence` is null without a learned router. Evidence: three Retrieval rows | P3.2 brief: the spec left C1's code path, its logged route and the reranker before P4.2 open; the user accepted the recommendations and asked for each to be checked and justified |
| 2026-11-13 | Build specs, *Route mechanics*: R2's calls (HyDE writes from the rewrite; the run's generator makes every helper call; a failed reply fails the question, no fallback) and the list names; *Run log line*, `retrieved` names. Evidence: four Retrieval rows | P3.3 recommendations, accepted by the user ("run all recommended decisions") |
| 2026-11-13 | Build specs, *Route mechanics*, R3 in detail (sub-query clean-up and cap, the link window, which citing decisions, article parts, the `links` order and score, one hop, iterations above 1 refused); `r3.link_window: 10` in base.yaml and *Every tunable number*. Evidence: three Retrieval rows | P3.4: the spec left these open; recommendations accepted by the user |
| 2026-11-13 | Build specs, *Answer contract*: the `answer_closed_v1.txt` block, the fixed abstention replies (Filipino proposed), messages from `SYSTEM:`/`USER:`, one question at a time, cut-off answers kept, `model_card` decoding with a seed per question, statute labels as written; `finish_reason` in `llm_calls`; `sampling` in `models.yaml`; the vLLM context length in *Every tunable number*. Evidence: four Generation rows | P3.6: the spec described C0's prompt and the abstention reply but gave no text, and left the rest open; recommendations accepted by the user |
| 2026-11-13 | Build specs: `pipeline.py` and `configs/m0.yaml` in the layout; run-log fields `features` and `queries`; `run` with repeated `--config`, `--overlay`, `--step`, `--backend`, `--limit`, `--resume`, which questions it takes, its data checks and registry fields; *Rule router* (new). Evidence: two Routing and four Generation rows | P3.8: the spec named `run` but not how it finds M0 data, which seeds it takes, how it resumes or how C5 decides; recommendations accepted by the user. Open for M0.1: whether the M0 run also takes `v0d`'s seeds once they are rated |
| 2026-11-13 | Build specs: `score retrieval` and `score citations` (`--runs`, which runs and seeds, rescoring from the logged lists, C0's rows, citations against the row's corpus), `eval/scoring.py` in the layout, `overlay` in the row's notes. Evidence: one Generation row | The CI half of the M0 code gate names both commands; the user accepted building them in Session 5 |
| 2026-11-13 | Build specs, *Every tunable number*: vLLM context length 8,192 (was 16,384); tag `m0-p3.9b`. Evidence: one Generation row. RS-11: an A100 works at `m0-p3.9b`; Gemma's session and the Qwen check | RS-11: Gemma 4 31B did not fit an A100 at 16,384, no G4 was available, and the longest real prompt was 2,400 tokens (user chose option B) |
| 2026-11-13 | Build specs, *Route mechanics*: helper replies are read as JSON after removing any `<think>` block and one wrapping code fence (as for the writers); a final failure shows the reply's first 80 characters; tag `m0-p3.9c`. Evidence: one Generation row. RS-11 step 5b: Gemma's six conditions again at `m0-p3.9c` | RS-11 at `m0-p3.9b`: Gemma failed all 25 questions that needed a rewrite or decompose call at the reply's first character (user chose option A) |
| 2026-11-13 | Runbook P2.4a (the `v0d` result and the decision), gate G2a ticked, P2.1 step 3 (MiniMax's qualification before full-scale P2.1); Design (*At M0 scale, one writer*: outcome); Evidence (writer decision after the rerun); Build specs (*M0 writer* row) | Team decision after the `v0d` rerun |
| 2026-11-13 | Build specs, *Answer contract v2* (new): `answer_v2.txt` and `answer_closed_v2.txt` (rules 2, 4 and 6), configs `base.yaml` and `c0.yaml` point to them; Evidence: one Generation row; `.gitignore` ignores `scores/` | RS-11: the language and disclaimer slips and the copied example ID (user chose option (b)) |
| 2026-11-13 | Build specs, `run`: `--overlay` may be given more than once (every config once per overlay, one model load); `--resume` takes one overlay; a rerun is its own command (fresh load); `configs/m0d.yaml` (questions v0d) in the layout. Evidence: one Generation row. Run sheet RS-12 | M0.1 runs both M0 question versions (`v0b` and `v0d`, 116 questions; user's authority, 2026-11-13) and needs a rerun that can show flips |
| 2026-11-14 | Build specs: `lexroute demo` (Commands by runbook step; the *demo* rules and screen), `demo.py` and `colab_demo` in the layout, a Session 5 checklist item. Evidence: one row. Run sheet RS-13 | The panel requires a live demo of the proof of concept (user, 2026-11-14) |
| 2026-11-14 | Build specs, *Answer contract v2*: the closing line is the generator's (removes the reply's own disclaimer, adds the one in the question's language); Evidence: one row, reversing the 2026-11-13 rejection | RS-12 part 1: Gemma ended 4 of 10 Filipino answers with the English line (user chose option A) |
| 2026-11-14 | Build specs: `demo --web` (the page, its three endpoints, Colab's link, the notebook exception); `demo_page.html` in the layout. Evidence: one row. Run sheet RS-14 | The panel needs a frontend for the live demo (user, 2026-11-14) |
| 2026-11-14 | Build specs, `demo --web`: the page as a chat (top bar, conversation, question box; the route and a plain reason above each answer; steps, sources and numbers under *How it answered*; a note that each question is answered on its own). RS-14 updated | User: "usual chatbot style UI, simple, clean, minimalist" |
| 2026-11-19 | Build specs, `demo --web`: the page redesigned (one section per question; the three routes with the chosen one filled; the steps always shown; sources beside the answer; *All numbers*; this session's questions on the left). Evidence: one row. RS-14 updated, tag `m0-demo4` | User: "redo the interface of the demo, it's just not hitting right"; direction D chosen from four sketches |
| 2026-11-15 | Build specs: *Run manifest* (new); run log `question`, helper `finish_reason`, `retrieval_ops` with the probe; *Route mechanics* (the first JSON object, retries that sample, `links` cut before logging); *Retrieval metrics* item 1 (the run's width); *Context assembly* item 7 and `abstain.threshold` null only; *Citation checker* (the claim's sentence); *Answer contract v2* (own-sentence rule); `run` (resume checks the manifest, a stopped run is `failed`, one session at a time); `sample grading --frac 0.10`; `eval/stats.py` κ and Wilson; `manifest.py` in the layout | The review of 2026-11-14/15, run path (Evidence, *Review fixes*); the user asked for every fix, with authority over the spec |
| 2026-11-15 | Build specs: prompt set `v3` and `check_v2.txt`; `gold.statutes` for every law; *The hand check* and `questions words`; the writer card's intervals and rater agreement; the check report's losses table; *Which citations become links* (NCC); Tooling (Python 3.13 in CI, 90% overall coverage, exact pins) | The same review, questions and corpus |
| 2026-11-15 | Design: H1 confirmatory and its metric; H2 as non-inferiority (8 points, proposed) with seconds as the cost unit; H4 an estimate; the PPI correction's role; the family-balanced estimate; dev's out-of-scope seeds; *Limits a reader should know*; four risks; five open items. Runbook: M0.1 with C0, M0.2's four readings, M0.3 and the M0 gate; P1.2 step 5 (the lawyer's validity pass); P1.5 (RG-05); P2.1 (set v3, 10 out-of-scope seeds in dev); P2.4 step 5; P2.4a (RG-04); P2.8 step 4; P4 (two rules for dev), P4.2, P4.5; P5.3 (grouped by primary article, two leak checks); P6.1; P7.3; P8.2, P8.5, P8.7 | The same review, research plan |
| 2026-11-15 | New files: `docs/Risk-register.md`, review guides RG-04 and RG-05; ETHICS.md (*People who review, annotate and grade*, *How AI assistance was used*); CONVENTIONS (the seal on rows, the manifest, one session at a time, prompt set v3, exact pins); Testing (four validity checks, three module rows); RS-12 (tag `m0-m0.1c`, C0, twelve runs) | The same review, process |
| 2026-11-22 | Build specs: `score retrieval` / `score citations --step`, command `report m0` and *The M0.2 readings* (new), `eval/readings.py` in the layout; Runbook M0.2 output line (`scores/*_m0.csv`, not `scores_m0/`). Evidence: one Evaluation row. Run sheet RS-15 | M0.2 piece 1; the user accepted the three recommendations |
| 2026-11-22 | Build specs: `score cost` built (*score commands*, Cost) and the cost reading (*The M0.2 readings*, item 4). Evidence: one Evaluation row. RS-15 gains the cost step | M0.2 piece 2; the user accepted the four recommendations |
| 2026-11-22 | Build specs, *The M0.2 readings*: items 5 (the rule router) and 6 (repeats within one load). Evidence: one Evaluation row. RS-15 gains their checks | M0.2 piece 3; the user accepted the three recommendations |
| 2026-11-22 | Build specs, *The M0.2 readings*: item 7, Decoding (MS4). Evidence: one Evaluation row. RS-15 gains check 12 | M0.2 piece 4; the user accepted the five recommendations |
| 2026-11-23 | Build specs: *The M0 judge dry run* (new), `sample grading --split m0` (commands), *The M0.2 readings* item 8, `eval/grading.py` in the layout. Evidence: one Evaluation row. Run sheet RS-16, review guide RG-06 | M0.2 piece 5; the user accepted the five recommendations |
| 2026-11-23 | Build specs: *Judge scoring at M0* (new), `score answers` (M0 form), *The M0.2 readings* item 9, `system_prompt` in `models.yaml`, the judge output cap and reasoning strength, `correct_human` and the cloud machine; run sheet RS-17; `prompts/judge_v1.txt`. Evidence: one Evaluation row | M0.2 piece 6; the user accepted the five recommendations |
| 2026-11-29 | Build specs: the demo's *Built-in samples* (new), `sample demo` and `demo --samples` (commands), a checklist item. Evidence: one row | The defence shows every metric on built-in samples, and the panel may type questions (user, 2026-11-29); option A with stored samples on one H100 |

## Small choices made in code (veto any of them)

- A special division ("SPECIAL THIRD DIVISION") is recorded as the division it is drawn from (`third`); the schema has no special divisions.
- Month-page rows with no HTML page (`<a class=nya xref=…>`) get no scrape-log row (the log's status values are unchanged); `scrape decisions` prints them.
- A ponente is recorded as printed, even when LawPhil doubles the title (`LOPEZ, J., J.`).
- G.R. ranges: a short suffix that is not larger than the first number carries ("262799-01" → 262799–262801). If the result would span more than 20 numbers, only the first number is kept, so no G.R. number is ever made up. A letter prefix carries to the bare numbers after it ("E-01837 & 01838").
- The fetcher retries only transient failures (network error, 429, 5xx); a 404 is final for that run. A 401/403 robots.txt means "disallow everything".

- `retrieval.mode: off`, `reranker: off` and `hyde: off`: YAML reads a bare `off` as false, so the loader treats false as "off" (and `hyde` is a bool).
- The config hash is the SHA-256 of the merged config as canonical JSON, so a change to `base.yaml` changes every condition's hash.
- `abstain.threshold: null` means never abstain.
- Citation checker:
  - Decisions get no in-force value.
  - Precision is blank when nothing is cited or support isn't checked.
  - Recall is blank when there is no gold.
- McNemar with 25 or more discordant pairs uses chi-square with continuity correction.
- RRF scores are exact fractions, so ties are real ties.
- BM25 sums over distinct query terms, so a repeated word counts once.
- `index sanity` writes its report, then exits 1 if any index fails the check, or if an index on the machine has no pass-bar result (run now or kept from the report).
- The corpus card replays the listing pages for rows dated within the span of the rows in the scrape log, since the crawl window is not recorded. It also lists the year and month pages for the dates logged (scrape log and decision dates) that are not saved, and lists a failed URL only if no row fetched it.
- Citations: a range ("Articles 1156 to 1162", "1156-1162") gives every article in between, at most 20 as in cross-references (a longer range gives its two ends), and each counts in `civil_relevance`. A paragraph number ("Article 2208 (11)") is skipped. "Civil Code, Article 26 of the Family Code" is not a Civil Code citation.
- A lowercase G.R. letter prefix is stored upper case (`e-01837` → `GR-E-01837`). A G.R. line whose number cannot be read is a parse error, never guessed.
- `scrape decisions` refuses a version whose log has rows but which has no listing snapshot of its own (v0, v0b). A G.R. row it cannot read is printed, and the command exits 1.
- The fixture-corpus dense test needs 80% of known items to pass, because its text is made-up words; the real corpus needs all of them.
- `.gitignore` anchors `/data/` and `/index/` to the repo root. The bare `index/` also hid `src/lexroute/index/`, from git and from ruff.
- Session 4 (questions):
  - **Banned terms:** TF-IDF stopwords are the BM25 list plus common function words and the Code's boilerplate (*shall*, *article*, *thereof*…), and idf = ln((1 + n) / (1 + df)) + 1.
  - **Top 10% overlap:** k = ⌈n / 10⌉, with ties at the cut flagged and zeros never flagged.
  - **Stage B:** a reply over 60 words is retried.
  - **Writer replies:** temperature is the provider's default; a reply's `<think>` block and one surrounding code fence are removed before its JSON is read.
  - **The writer decision** waits for settled ratings of every accepted (PASS) seed; a dropped seed is never rated. Minutes accept a decimal comma.
  - **The check report** is rewritten on every `check` run (a derived card).
  - **The stub writer** follows its prompt (cites the seed's sources, writes Filipino in the asked band, answers checks from the sources it was given) and numbers its questions, so rehearsals behave like a real run.
- Prompt set v2 (2026-11-12): the word-run rules (L3 quote filter, Stage A source-run guard) count lower-cased runs of letters and digits, accented letters included; a one-word heading adds no banned term; a term of art or role word counts when the article has it or its plural; `background only:` is matched at the start of a note, in any case; the stub writer answers both prompt sets with v2's keys (a v1 reply ignores the brief); `questions plan` accepts one writer for either grid.
- Session 5, P3.1 (router features):
  - **Clauses:** the period of a common abbreviation (*Art.*, *No.*, *G.R.*, *e.g.* …) and punctuation between two digits don't split a clause (CONVENTIONS).
  - **Connectives:** *tapos* is left off the Filipino list (as often "finished" as "and then"); *bago* (also "new") stays, a known miss.
  - **Glossary hits:** every occurrence counts; an English entry also hits with *-s* or *-es*; a hyphenated word also hits by its last part (*i-evict* → *evict*); unhyphenated affixed forms (*nagrent*) are a known miss.
  - **Probe:** `probe_agree` compares the raw lists' top 10s (before the `per_list_k` cut); the law of a statute is its `cite_id` before the dash, so the probe needs only `cite_id` and `type` from a unit.
  - **Not changed:** the code-switch counter reads the period inside *G.R.* as a sentence end, so *R* and *No* there are counted as English words. It is P2.4's counter, used unchanged; generated questions rarely contain G.R. numbers.
- Session 5, P3.2 (route R1):
  - **The shared search code** lives in `routes/__init__.py`, so R2 and R3 call the same BM25 and dense search as R1.
  - **A ranked list refuses a repeated unit**, and fusing two lists with one name is refused, so no unit can be counted twice.
  - **The query encoder** must name the same embedder as the dense index's `meta.json` (when both name one), and give vectors of the index's size, normalized.
- Review fixes (2026-11-15):
  - **The run's width** for rescoring is the longest search list of the log line (a dense list always holds exactly `per_list_k` units), so old logs need no config.
  - **The first JSON object** is found by trying each `{` in turn, so braces in prose (`{query}`) are skipped.
  - **A retry's seed** is the question's seed plus the try number; without a question seed, the engine seed plus the try number.
  - **The manifest lists every installed package** (several hundred on Colab), not a chosen few; hardware and packages are not compared on resume.
  - **A leading citation** goes to the sentence before only when that sentence has no citation of its own.
  - **The stub writer's answer points** name their source in words ("resting on CC-9001"), so stub rehearsals give the same verdicts under `check_v1` and `check_v2`.
  - **Rater agreement** uses each seed's first two raters as `review.reviewer` lists them; a settling vote is left out.
  - **`questions words`** takes every accepted Filipino question when a version has fewer than `--n`.
- Session 5, P3.3–P3.9:
  - **Helper-call thinking** is a switch the caller sets on the backend before each call (`LLMBackend.thinking`, and `seed` for model-card sampling), so no backend's call signature changed; the stub and the writers' API backend ignore it.
  - **The vLLM backend** loads with `gpu_memory_utilization` 0.90 and passes `enable_thinking` to the chat template (templates without the switch ignore it). It is pinned to vLLM 0.32.0, the newest release more than two weeks old (2026-11-13).
  - **The run loads the search encoder before the model**, so vLLM sizes its memory around bge-m3.
  - **Outside a git checkout** (Colab runs from the Drive folder), the commit and tag come from pip's install record (`direct_url.json`, only its `vcs_info`, never the URL, which can hold a token). Without that, Colab rows would have said `0000000` (found while rehearsing RS-11).
  - **Score commands** leave out the P0.3 dummy row and stub rehearsals unless they are named with `--runs`; the smoke run's score files are kept on Drive, not committed.
  - **The test workspace** copies `configs/` beside `data/` and `index/`, as on Colab, where the models file is read from `configs/models.yaml` in the working folder.
