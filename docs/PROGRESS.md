# Progress against the M0 acceptance checklist

This mirrors *M0 acceptance checklist for the code* in [`Build-specs.md`](Build-specs.md). Tick an item only when it's done and CI is green. Notes give the commit or the file that proves it.

## Session 1: skeleton (P0.1–P0.3)

- [x] `uv sync` installs everything, and `lexroute --help` lists every subcommand in *Commands by runbook step*. Unbuilt commands exit with "not implemented yet".
  `src/lexroute/cli.py`; `tests/unit/test_cli.py` checks the command table against the spec list.
- [x] CI runs ruff and pytest on every push, and passes.
  `.github/workflows/ci.yml` (Python 3.11, `ruff check`, `ruff format --check`, pytest without `gpu`/`network`).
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

Done so far:
- `scrape/cache.py`: robots first, at most 1 request per 5 s per host (a longer Crawl-delay wins), an add-only raw cache, one retry with backoff. Tested offline with a fake client.
- Network access was granted and the fixtures are saved in `tests/fixtures/raw/`: 10 requests, robots.txt included. Neither LawPhil host serves a robots.txt.
- `ingest/articles.py`: the Civil Code page parses into all 2,270 articles with their hierarchy and cross-references. The Art. 1673 golden file is `tests/fixtures/golden/cc_1673.json`.
  - First-pass validity comes from the page's own notes. Only Art. 1146 has one (amended by PD 1755).
  - The page has **no** Family Code repeal notes, so that rule needs a cited source (open question).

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

### v0 build (2026-11-03): done, but two parser problems found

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

v0 is kept as it is. The fixes (listing dates, the second page layout) go to a new version, with tests on newly saved fixture pages. The name of that version is still to be chosen.



- [x] The statute parser, tested on saved copies of the source pages, with golden files (Art. 1673 whole; cross-references; first-pass validity flags).
  `ingest/articles.py`, `ingest/validity.py`.
- [x] The decision scraper, with cache, rate limit and a robots.txt check, tested offline on 3 saved pages. Live scraping runs only when a person starts it.
  `scrape/{cache,statutes,decisions}.py`; `tests/integration/test_scrape_ingest.py`.
- [x] The segmenter (with fallback), the citation regex and the graph builder.
  `ingest/{segments,citations}.py`.
- [ ] A BM25 build on CPU. The dense build runs on Colab, and its test is marked `gpu`.

## Session 4: questions (P2.1–P2.4, P2.6)

- [ ] `questions plan`, `stage-a`, `stage-b` and `check`, tested with the stub LLM.
- [ ] The code-switch counter, with the Filipino fixtures (*i-evict*, *magfile*, *nang/ng*, enclitics).
- [ ] A test proving no provision text ever reaches a Stage B prompt.
- [ ] `sheet push` and `sheet pull`, tested against a fake sheet client.

## Session 5: runs (P3.1–P3.4, P3.6, P3.8–P3.9, M0.1)

- [ ] Features, routes R1–R3, the rule router, and configs `c0.yaml`–`c5.yaml`. *(The configs already exist and load; their runs don't yet.)*
- [ ] The generator wrapper, with vLLM, API and stub backends. *(The interface and stub are done.)*
- [ ] A test where a run is killed mid-way and resumes with nothing missing or duplicated.
- [ ] `lexroute run` end to end on the fixture corpus with the stub.

## Final M0 code gate

- [ ] **In CI**, on the fixture corpus with the stub LLM: `lexroute run` for C1–C5 writes schema-valid logs, and `score retrieval` and `score citations` produce their score files.
- [ ] **On Colab**, the same commands run on the real v0 corpus and M0 seeds with one real generator.

## Not in the checklist, still open from P0 (Gate G0)

- [x] `notebooks/colab_template.ipynb` (P0.1) is written and kept thin by `tests/unit/test_notebooks.py`.
  - [ ] Someone runs it once on Colab and sees the GPU name printed. This needs the `gate-P0` tag (or temporarily set `TAG` to a commit hash).
- [x] `CONVENTIONS.md` (P0.2) is drafted. Items marked *proposed* need confirming.
  - [ ] All three members agree (the boxes at the end of the file).
- [x] `ETHICS.md` (P0.5) is drafted.
  - [ ] A person fills in the **TO CHECK** cells (robots.txt and terms for each M0 source) and agrees the Filipino disclaimer.
- [ ] Reviewer requests sent (P0.4).
- [ ] Tag `gate-P0`.

## Spec changes made along the way

| Date | Change | Why |
| --- | --- | --- |
| 2026-11-03 | `stage_a.answer_points` is a list of `{point, source}` | Matches the Stage A prompt; keeps the link from each point to its source for the necessity check |
| 2026-11-03 | `condition` key in configs (null in base; set in each `cN.yaml`); `run` refuses C8 | The condition is part of the config's content and hash, never taken from the file name |
| 2026-11-03 | `registry init --dummy` | Writes the G0 test row with one command |
| 2026-11-03 | Run IDs: a new run that would collide gets `_2`, `_3`; resuming keeps the ID | Same-day reruns (e.g. P6.2) need distinct IDs |
| 2026-11-03 | Citation checker: "in force" means not repealed | M0 validity is mostly `unverified`; see Evidence |
| 2026-11-03 | Retrieval metrics section: fused ranking from logged lists, scored by `cite_id` with first-occurrence dedup | Gold is by `cite_id`; split articles shouldn't take several ranks |

## Small choices made in code (veto any of them)

- `retrieval.mode: off`, `reranker: off` and `hyde: off`: YAML reads a bare `off` as false, so the loader treats false as "off" (and `hyde` is a bool).
- The config hash is the SHA-256 of the merged config as canonical JSON, so a change to `base.yaml` changes every condition's hash.
- `abstain.threshold: null` means never abstain.
- Citation checker:
  - Decisions get no in-force value.
  - Precision is blank when nothing is cited or support isn't checked.
  - Recall is blank when there is no gold.
- McNemar with 25 or more discordant pairs uses chi-square with continuity correction.
- RRF scores are exact fractions, so ties are real ties.
