# Repo tour

Every file in the project, what it's for in plain words, which part of the system it belongs
to, and how GitHub, Google Drive and Colab work together. You don't need to read code to use
this page. Setup steps are in [`Getting-started.md`](Getting-started.md).

**Status marks:** ✅ built and tested · ⚙️ plumbing, safe to ignore · 👥 waiting on a team member ·
🔲 planned in the spec, not built yet.

*Kept current as files are added (CLAUDE.md, Working agreement 6). Last updated 2026-11-05.*

## 1. The project lives in four places

GitHub holds the **instructions**: code and documents. Google Drive holds the **stuff** those
instructions produce: the law cards and the search indexes. Colab is a rented computer with a
strong GPU for the jobs our laptops can't do. It's split this way on purpose: the data is too
big for GitHub, and our laptops' 4 GB GPUs are too small for the AI models.

```mermaid
flowchart LR
    L["Laptops / Claude sessions<br/>write and test code,<br/>follow run sheets"]
    G["GitHub<br/>code, docs, tests,<br/>small records"]
    C["Colab<br/>rented GPU:<br/>meaning index, model runs"]
    D["Google Drive (team)<br/>data/ · index/ · archives · runs/"]
    L -->|push code| G
    G -->|install code at a tag| C
    C <-->|read data, save index| D
    L -->|upload the archive, data and configs| D
    D -.->|reports and fingerprints copied back| G
```

**What is deliberately not on GitHub** (all of it is in `.gitignore`):

| Thing | What it is | Where it lives |
| --- | --- | --- |
| `data/raw/` | Every page downloaded from LawPhil, saved exactly as received | Drive, inside the corpus archive |
| `data/statutes_v0c.jsonl` | 2,270 Civil Code article cards (identical in v0b and v0c) | Laptop; Drive for Colab |
| `data/decisions_meta_v0c.jsonl` | One line per decision (293): G.R. number, date, division, ponente, articles it cites | Laptop |
| `data/decisions_v0c.jsonl` | The decision passage cards, each labelled facts / issues / ruling / other | Laptop; Drive for Colab |
| `data/graph_v0c.json` | The links: which decisions cite which articles | Laptop |
| `data/scrape_log_v0b.csv` | One row per page fetched: when, from where, OK or failed (v0c's is a copy) | Laptop |
| `index/bm25_v0c/`, `index/dense_v0c/` | The keyword index (laptop) and the meaning index (Drive, built on Colab) | Laptop, Drive |
| `corpus_v0b_2026-11-03.tar.gz` | One bundle of v0, v0b and every saved page, so the library can be restored; v0c is rebuilt from it in seconds (RS-02) | Drive `archives/` |
| `data/generation_plan_v0.csv`, `data/questions_v0.jsonl` | The first M0-scale question plan (55 seeds) and seed file, with two writers. Kept unchanged as the archive since 2026-11-10: GLM's 28 seeds with Stage A and B, MiniMax's 27 with Stage A only (RS-04, RS-05) | Laptop; Drive |
| `data/generation_plan_v0b.csv`, `data/questions_v0b.jsonl`, `data/qgen_calls_v0b.jsonl` | The M0-scale questions in use: the same 55 seeds with GLM 5.2 as the only writer, made from `v0` by `questions reassign` (RS-05b). The seed file every later P2 command fills in: checks, ratings (RS-06 to RS-08) | Laptop; Drive for Colab |
| `data/generation_plan_v0d.csv`, `data/questions_v0d.jsonl`, `data/qgen_calls_v0d.jsonl` | The M0 rerun: 20 new seeds (S0056–S0075) written with prompt set v2 after `v0b` missed two writer bars (RS-10). There is no questions `v0c`: the name was skipped so it can't be confused with corpus `v0c` | Laptop; Drive for Colab |
| `data/qgen_calls_v0.jsonl` | Every prompt sent to the two question writers and every reply, with token counts | Laptop; Drive |
| The question sheet | A Google Sheet: the `questions` tab and the three blind `rate_` tabs (RS-07) | Google Drive |
| `.env` | Secret API keys (the two question writers) and the sheet's key file path | Only on the machine that needs it |

## 2. The assembly line

Almost every code file belongs to one station:

| Station | What happens | Code | Status |
| --- | --- | --- | --- |
| 1 Download | Fetch LawPhil pages politely and save copies | `scrape/` | ✅ |
| 2 Cut into cards | Turn pages into article cards and labelled decision passages | `ingest/` | ✅ |
| 3 Index | Build keyword and meaning search over the cards | `index/` | ✅ |
| Q Questions | Plan the seeds, have the AI writers draft situations and questions (at M0 scale one writer, GLM 5.2), check them six ways, rate them blind | `questions/`, `llm/api_backend.py` | ✅ code; runs RS-04 to RS-08 and RS-05b; the rerun RS-10 |
| 4 Answer | Read the question, pick a route (R1/R2/R3), search, write a cited answer | `features.py`, `routes/`, `router.py`, `generate.py` | ⚙️ `features.py` (P3.1) and route R1 (P3.2) built; the rest not yet |
| 5 Grade | Score retrieval and citations; run the statistics | `eval/` | ✅ partly |

### What a card looks like

One line of `data/statutes_v0c.jsonl`, shortened (the full one is
`tests/fixtures/golden/cc_1673.json`):

| Field | Value | Meaning |
| --- | --- | --- |
| `unit_id` | `CC-1673` | The card's name tag |
| `cite_id` | `CC-1673` | What an answer writes to cite it. For decisions, all passages of one decision share it |
| `type`, `law` | `statute`, `CC` | A law; the Civil Code |
| `book` … `section` | `IV`, `VIII`, `2`, `2` | Its address inside the Code |
| `text` | "The lessor may judicially eject the lessee for any of the following causes: …" | The article, word for word |
| `cross_refs` | `CC-1682`, `CC-1687`, `CC-1657` | Articles this one mentions |
| `validity` | `unverified` | No repeal or amendment note found (269 articles are `repealed`) |

A decision passage has `unit_id` like `GR-260233:ruling:3` (decision, label, number), a
`segment` (`facts`, `issues`, `ruling` or `other`), its `text`, and the articles it cites.

## 3. File by file

### Top level

| File | | What it is |
| --- | --- | --- |
| `README.md` | ✅ | The front page on GitHub: what the project is, the team, where to start |
| `CLAUDE.md` | ✅ | Instructions for Claude Code: the hard rules (no internet unless allowed, never overwrite data, never open test questions, no invented law) and the working agreement (briefs before building, run sheets, review outputs not diffs) |
| `CONVENTIONS.md` | 👥 | The naming rulebook: IDs (`CC-1673`, `GR-260233:ruling:3`), versions, run names, tags, how to count code-switching. All three members tick the boxes at the end |
| `ETHICS.md` | 👥 | Sources and terms of use, polite-scraping rules, personal data, the "not legal advice" line. Has TO CHECK cells for a person to fill |
| `pyproject.toml` | ⚙️ | The package's ID card: name, Python version, libraries, the `lexroute` command |
| `uv.lock` | ⚙️ | Exact library versions, so every machine installs the same thing. Never edit by hand |
| `.gitignore` | ⚙️ | What git must never upload: `data/`, `index/`, `.env`, … |
| `.env.example` | ⚙️ | Empty template naming the secret keys: the writers' keys (Z.ai for GLM 5.2; OpenRouter for MiniMax M3), the hosted judge's, the sheet's key file and ID |

### `.github/`

| File | | What it is |
| --- | --- | --- |
| `workflows/ci.yml` | ✅ | The robot: on every push, a fresh Linux and a fresh Windows machine install the project, check code style and run every test. The green tick or red cross on GitHub comes from here. Also fails if the grading code drops below 95% test coverage |
| `ISSUE_TEMPLATE/run-report.md` | ✅ | The form you fill in after following a run sheet |
| `ISSUE_TEMPLATE/review-report.md` | ✅ | The form you fill in after following a review guide |

### `docs/`: the thinking, and most of the thesis text

| File | | What it is |
| --- | --- | --- |
| `Design.md` | ✅ | The **why**: problem, idea, hypotheses H1–H5, conditions C0–C8, metrics, the Spiral model. Closest to thesis chapters 1–3 |
| `Build-specs.md` | ✅ | The **contract**: exact file shapes, settings, prompts, rules and commands. When code and spec disagree, the spec wins and changes first |
| `Runbook.md`, `Runbook-M0.md`, `Runbook-Full-scale.md` | ✅ | The step list (P1.4, P2.3, …) with "done when" checks. Full scale is the only live view: it runs every step first at M0 scale (small, on v0c), then at full scale. `Runbook-M0.md` is the record of how the v0 corpus was built. Read the gate checklists at the end of each phase |
| `Testing.md` | ✅ | Kinds of tests and how much code they must cover |
| `Evidence.md` | ✅ | Decision log and references: why each choice, which paper backs it |
| `PROGRESS.md` | ✅ | The lab notebook: checklist, every number, fingerprint, decision and correction. Detailed on purpose; not meant to be read top to bottom |
| `Getting-started.md` | ✅ | One-time setup for a team member: Git, uv, VS Code, Drive, Colab |
| `Repo-tour.md` | ✅ | This page |
| `runsheets/` | ✅ | Run sheets `RS-NN`: exact steps for each real run, written before it runs. Start with `README.md` |
| `review-guides/` | ✅ | Review guides `RG-NN`: checklists for human checks. Start with `README.md` |
| `cards/check_report_v0b.md`, `cards/writer_check_v0b.md` | 👥 | Written by RS-06 and RS-08: the M0-scale questions' check results, and the writer bars with the decision the rule gives (gate G2a) |
| `cards/corpus_card_v0c.md` | 👥 | The M0 library's ID card: counts, months, gaps, fingerprints. Your Methodology's corpus description. Written by RS-02; needs all three members' review (RG-01) |
| `cards/corpus_card_v0b.md` | ✅ | The card of v0b, kept as written; compare it with v0c's to see what the parser fixes changed |
| `cards/corpus_notes_v0b.md`, `corpus_notes_v0c.md` | ✅ | The team's notes on each version, copied word for word into its card. v0c's says what v0c is and what changed |
| `cards/sanity_queries_v0b.md` | ✅ | The indexes' self-test report for v0b: keyword 40 of 40, meaning 40 of 40. v0c's is written by RS-02 and RS-03 |
| `img/` | ✅ | Diagrams: phase map, spiral model, system architecture |
| `notes/session-4/` | ✅ | The Session 4 decision briefs: the earlier planning brief (D1–D9) and the decisions taken on 2026-11-06, including the code-switch counter's evidence |
| `notes/model-selection/` | ✅ | The evidence behind Design's *How the models are chosen* (decided 2026-11-06): a SEA-HELM Filipino leaderboard snapshot, the tally of its 24 filter views, and the price, power and cost scripts (`method_numbers.py` reproduces every number in that section). Start with its `README.md` |

### `configs/`: one settings file per experiment condition

| File | | What it is |
| --- | --- | --- |
| `base.yaml` | ✅ | Defaults every condition shares: keep 20 results per search, give the AI at most 5 articles and 3 passages, temperature 0 so answers repeat, random seed 2026 |
| `models.yaml` | ✅ | Every AI model the study may call: its family, its roles (answering, writing, judging), its licence, and for the hosted writers the API details to copy from the provider's page (RS-05 step 1). The code refuses a job where one family would play two roles |
| `c0.yaml` … `c8.yaml` | ✅ | Only what differs. C0 no search (closed book); C1 plain meaning search (standard baseline); C2/C3/C4 always route R1/R2/R3; C5 hand-written rule router; C6 learned router, complexity only; **C7 learned router, complexity + language: the proposed system**; C8 perfect router, computed from C2–C4. They load today; they run once station 4 exists |

### `prompts/`: what the AI models are told

| File | | What it is |
| --- | --- | --- |
| `qgen_a_v1.txt` | ✅ | Stage A: read the law, write a lay situation, the legal issue and 2–4 answer points; avoid the banned terms |
| `qgen_oos_v1.txt` | ✅ | Stage A for the five out-of-scope seeds: a situation about the topic (passport, licence, …), no law |
| `qgen_b_en_v1.txt`, `qgen_b_fil_v1.txt` | ✅ | Stage B: the English question, then the Filipino one at its band, from the situation alone |
| `qgen_a_v2.txt`, `qgen_oos_v2.txt`, `qgen_b_en_v2.txt`, `qgen_b_fil_v2.txt` | ✅ | Prompt set v2 (from questions `v0d`): Stage A also writes a brief (`ask`, 2–3 `key_facts`), and both Stage B calls get it so the two versions ask the same thing. A seed's `provenance.prompts` says which set it uses |
| `check_v1.txt` | ✅ | The answerability and necessity check: do these sources alone support each answer point? |

Each file is the matching block in Build specs, word for word (a test checks it), and ships inside the installed package so Colab has it. A prompt used in a real run is never edited; a change is a new `_v2` file.

### `src/lexroute/`: the program (one command, `lexroute`)

| File | | What it is |
| --- | --- | --- |
| `cli.py` | ✅ | The menu of commands (`uv run lexroute --help`). Unbuilt ones answer "not implemented yet" |
| `config.py` | ✅ | Reads `base.yaml` + a condition file, merges them, refuses misspelled settings, fingerprints the result for the run log |
| `schemas.py` | ✅ | The blank forms for every record: article card, passage card, question, run-log line, score row. Missing or extra fields are rejected |
| `io.py` | ✅ | Reads and writes files with two locks: never overwrite a data version; refuse to open `test_` files |
| `registry.py` | ✅ | Keeps the run logbook `runs/registry.csv`: every run gets a row before it starts |
| `cards.py` | ✅ | Writes the corpus card |
| `progress.py` | ✅ | What you see while a long command runs: a moving bar with a tick or cross per item and the time left, also on Colab; or plain lines in a log (`LEXROUTE_PLAIN=1` forces plain) |
| `features.py` | ✅ | Start of station 4 (P3.1). Turns a question into numbers for the router, with no AI call: its language, how English it is (the code-switch ratio), length, clauses, connectives (*if*, *kung*), legal words from a glossary, an article or G.R. number, the question type (*paano kung* = what if), and a quick test search (do the keyword and meaning searches agree?). Rules and word lists in CONVENTIONS, *Router features* |
| `routes/__init__.py` | ✅ | What every route shares (P3.2): the searcher (keyword and meaning search with the settings in the config file), which refuses a setup that can't work, such as a reranker before P4.2 or a meaning index built by a different model; and the result every route returns: each ranked list, the merged ranking, and how many searches it took |
| `routes/r1.py` | ✅ | Route R1 (P3.2): keyword search and meaning search on the question as written, merged by RRF. C1 (conventional RAG) runs this same code with the meaning search only |
| `assemble.py` | ✅ | End of station 4, built early: merges result lists (a card ranked high in several lists rises; "RRF"), removes duplicates, keeps within budget, labels cards `[CC-1673]` for citing, and abstains when evidence is weak |
| `scrape/cache.py` | ✅ | Station 1. The polite downloader: robots.txt first, 5 s between requests, one retry, saves every page, never overwrites |
| `scrape/statutes.py` | ✅ | Downloads the Civil Code and Family Code pages; records them in `sources.csv` |
| `scrape/decisions.py` | ✅ | Walks LawPhil: index → year → month → each decision; logs every one; reports rows it can't read |
| `ingest/articles.py` | ✅ | Station 2. Cuts the Civil Code into 2,270 article cards with their address and cross-references |
| `ingest/validity.py` | ✅ | Marks repealed articles from the Family Code's repealing clause |
| `ingest/segments.py` | ✅ | The biggest parser: reads a decision's header, cuts the body into ~250-word passages and labels them facts / issues / ruling / other (rules in Build specs, *Decision segmentation*; checked by RG-02) |
| `ingest/citations.py` | ✅ | Finds "Article 1673 of the Civil Code" in decisions; builds the decision–article links route R3 will follow |
| `ingest/pages.py` | ⚙️ | Shared text-cleaning helper |
| `index/bm25.py` | ✅ | Station 3. Keyword index: finds cards sharing words with the question; rare words count more. Runs on any laptop (RS-01) |
| `index/dense.py` | ✅ | Meaning index: the bge-m3 model turns each card into 1,024 numbers, so similar ideas get similar numbers even in different words. Needs a GPU, so it runs on Colab |
| `index/sanity.py` | ✅ | Self-test: 40 sampled cards must each find themselves |
| `index/__init__.py` | ⚙️ | Shared helpers for loading cards and writing index files |
| `llm/base.py` | ✅ | The one door to any AI model. Rejects malformed structured replies and asks again, at most twice |
| `llm/stub.py` | ✅ | A fake AI for tests: fixed replies, no internet, no cost. For the question steps it follows its prompt (cites the seed's own sources, writes Filipino in the asked band), so rehearsals behave like a real run |
| `llm/api_backend.py` | ✅ | The door to the hosted writers (GLM 5.2, MiniMax M3): sends a prompt, logs the provider and the thinking tokens, retries when the provider is busy, never prints the key |
| `llm/families.py` | ✅ | The role-family rule in code: reads `models.yaml` and stops a job before any call if a family would play two roles |
| `questions/plan.py` | ✅ | P2.1. Draws the 55 seeds on the M0 grid: levels, bands, books, personas by Title, the writers alternating, the five out-of-scope topics. Same seed, same files (RS-04) |
| `questions/reassign.py` | ✅ | P2.1. Makes a new question version with one writer from an older one, without changing the older one: that writer's seeds are kept whole, the others are emptied to be written again (RS-05b) |
| `questions/stage_a.py` | ✅ | P2.2. Gives each seed's writer its sources and banned terms (the article's most distinctive words, by TF-IDF); checks the reply |
| `questions/stage_b.py` | ✅ | P2.3. Asks for the English and the Filipino question from the situation alone, never the law (CLAUDE.md rule 7) |
| `questions/writers.py` | ✅ | One backend per writer, every call logged, the other writer as checker, resume after a stop |
| `questions/checks.py` | ✅ | P2.4. The six checks and each seed's status: PASS, REGENERATE, RELABEL or DROP. The other writer runs the LLM checks, or the seed's own writer in a one-writer version (RS-06) |
| `questions/codeswitch.py` | ✅ | Counts English vs Tagalog words in a Filipino question: the band (low / mid / high). Rules in CONVENTIONS |
| `questions/overlap.py` | ✅ | How much of a question copies its source's words (ROUGE-L); flags the top 10% |
| `questions/report.py` | ✅ | The check report and the writer report: the five bars and the decision the MS2 rule gives (RS-08) |
| `questions/sheet.py` | ✅ | `sheet push` / `sheet pull`: the JSONL ↔ the Google Sheet, with the blind rating tabs (RS-07, RS-08) |
| `eval/retrieval.py` | ✅ | Station 5. Did the right article show up, and how high? (Recall@k, nDCG, MRR) |
| `eval/citations.py` | ✅ | For each `[CC-1673]` in an answer: exists? in force? among the cards given? supports the sentence? |
| `eval/stats.py` | ✅ | Significance tests from the Design doc: McNemar, Holm, bootstrap, the English–Filipino gap (H3) |
| other `__init__.py` | ⚙️ | Mark folders as parts of the package |

### `tests/`: 990+ automatic checks run on every push

| File | | What it is |
| --- | --- | --- |
| `unit/` | ✅ | About 20 files, one per module, each with small hand-made inputs and hand-worked answers |
| `integration/` | ✅ | Whole commands end to end on saved pages: scrape → cut → index → card. The GPU test is skipped on CI |
| `conftest.py` | ✅ | Blocks all internet during tests and gives each test a throwaway folder (added after the accidental live crawl). Also builds a FAKE library big enough for the M0 question grid (90 articles, 30 decisions) |
| `fixtures/raw/` | ✅ | Real LawPhil pages saved byte for byte: Civil Code, Family Code, 14 decisions, 8 listing pages |
| `fixtures/golden/cc_1673.json` | ✅ | The answer key for Article 1673's card |
| `unit/test_features.py` | ✅ | The router features on FAKE Filipino and English questions: *i-evict* and *nag-file* count as English, *nang/ng* and the enclitics as Tagalog, *paano kung* is a consequence, the glossary's size and its left-out persona words, and the quick-search numbers worked by hand |
| `unit/test_routes.py`, `integration/test_routes_r1.py` | ✅ | Route R1 on the fake library: each fixture question finds the card it was made from first; lists are at most 20 long with no repeats; C1's ranking is exactly the meaning-search ranking; the refusals (reranker, wrong index, missing index) |
| `unit/test_questions_*.py`, `test_codeswitch.py`, `test_families.py`, `test_api_backend.py` | ✅ | The question code: the M0 grid, the no-provision-text proof (rule 7), every check and status, the code-switch fixtures (*i-evict*, *magfile*, *isang*, …), the sheet against a fake sheet, the API backend against a fake connection |
| `fixtures/corpus_small.jsonl` | ✅ | A fake mini-library (30 articles, 10 passages, nonsense words marked FAKE) for testing search without real law |

### `notebooks/`: thin Colab notebooks

| File | | What it is |
| --- | --- | --- |
| `colab_index.ipynb` | ✅ | Built and checked the meaning index on Colab |
| `colab_questions.ipynb` | ✅ | Runs the six question checks on Colab (bge-m3 on the GPU, the writer's key from Colab's Secrets): RS-06 |
| `colab_template.ipynb` | 👥 | Starter for future Colab jobs. Someone still has to run it once and see the GPU name (a P0 gate item) |

### `runs/`

| File | | What it is |
| --- | --- | --- |
| `registry.csv` | ✅ | The run logbook, the only `runs/` file on GitHub. One dummy row so far; real rows start with the M0 run |

### Not built yet (station 4 and the questions)

| Planned | Step |
| --- | --- |
| `routes/r2.py`, `r3.py`: the bridge and multi-step routes | P3.3–P3.4 |
| `router.py`: rule router now; learned routers C6/C7 at full scale | P3.8, P5 |
| `generate.py`: the answer writer (its prompt files join `prompts/`) | P3.6 |
| `llm/vllm_backend.py`: the local model connection on Colab | P3.6 |
| `eval/answers.py`, `judge.py`, `cost.py`: grading answers and cost | P3.7, P7 |
| `notebooks/colab_generate`, `colab_run` | P3.9, M0.1, P4 |
| `eval/pilot.py`: the remaining pilot decision rules | M0.3, P4.3–P4.4 |
| `questions/split.py`, `questions carry`, `seal`: splits, carrying M0 seeds to v1, sealing the test set | P2.5, P2.7 |

## 4. Three ideas that hold it together

- **Versions.** Every data build has a name: v0, v0b, v0c, later v1. A version is never
  overwritten; a fix makes a new one. v0c is v0b's same pages re-parsed with the fixed parser
  (`ingest decisions --pages-from v0b`), so the fixes are its only difference. v0b stays as
  built, for comparison.
- **Tags.** A tag is a permanent bookmark on one exact state of the code, like `m0-p1.6b`. Colab
  always installs from a tag, so we know exactly which code produced a result.
- **Fingerprints.** A SHA-256 hash is a file's fingerprint: change one character and it changes
  completely. `PROGRESS.md` lists them, so anyone can prove a file on Drive is the one that was
  used.

Together they let anyone trace a number in the thesis back to the exact data and code behind it.

## 5. How Drive and Colab fit in: the meaning index, 3–4 November

1. **Claude session, internet allowed by the user:** LawPhil was scraped, the pages were cut
   into cards, and everything was packed into `corpus_v0b_2026-11-03.tar.gz`. Its fingerprint
   went into `PROGRESS.md`.
2. **Drive:** the archive was uploaded to the team folder, so all three members and Colab reach
   the same library.
3. **CPU:** the keyword index was built in 2 seconds and passed its self-test, 40 of 40. Any
   member can repeat this with RS-01.
4. **GitHub:** the meaning-index code was merged and tagged `m0-p1.6`.
5. **Colab (RTX PRO 6000):** `colab_index.ipynb` mounted Drive, installed the code at the tag,
   printed the GPU, and ran `lexroute index build --version v0b --part dense` (69 s). The index
   was saved to Drive.
6. **Colab → GitHub:** the self-test report was copied into `docs/cards/`. The first result was
   33 of 40; the test itself turned out to be the problem (it searched by the first 12 words,
   which measures exact wording). The team chose a better pass bar, the code was retagged
   `m0-p1.6b`, and the rerun passed 40 of 40.
7. **Lesson:** Colab once ran old code because it kept an earlier install. The notebooks now
   reinstall every time and print the tag they installed. Whoever runs a notebook checks that
   line.

Every real run uses the same loop: tag the code on GitHub; Colab reads data and indexes
from Drive, runs the models, writes answer logs to `runs/` on Drive; the registry row and
fingerprints come back to GitHub.

## 6. Where each part lands in the thesis

| Thesis part | Comes from | Status |
| --- | --- | --- |
| Problem, objectives, hypotheses | `docs/Design.md` | ✅ written |
| Development model (Spiral) | `Design.md`, the runbook gates | ✅ written |
| Data sources and ethics | `ETHICS.md`, `scrape/`, `sources.csv` | 👥 TO CHECK cells |
| Corpus construction and description | `ingest/`, `corpus_card_v0c.md`, RG-01, RG-02 | 👥 RS-02, RS-03, then review |
| Retrieval design | `index/`, `assemble.py`, `base.yaml` | ✅ half done |
| Router and routes (the core contribution) | `features.py`, `routes/`, `router.py` | 🔲 |
| Question set | `questions/`, the shared sheet, `check_report_v0b.md`, `writer_check_v0b.md` | ✅ code; 👥 RS-04 to RS-08, RS-05b, RS-10, RG-03 |
| Evaluation metrics and statistics | `eval/`, Design *What we test and how* | ✅ half done |
| Reproducibility and validity | tags, fingerprints, `registry.csv`, CI, tests, run and review reports | ✅ in place |
| Model choices (methodology) | Design *How the models are chosen*, `docs/notes/model-selection/`, then the pilot report | ✅ rules written; pilots 🔲 |
| Results and discussion | P6–P8 only, never the pilots | 🔲 later |
| Limitations | corpus card gaps: missing 2026 months, letter-prefixed G.R. rows, 17% fallback, validity mostly unverified | ✅ recorded |

## 7. Checks anyone can do without reading code

- **CI tick:** every commit on `main` on GitHub should show a green tick.
- **Reproduce a result:** run sheet [RS-01](runsheets/RS-01-bm25-rebuild.md).
- **The corpus card:** review guide [RG-01](review-guides/RG-01-corpus-card.md).
- **Passage labels:** review guide [RG-02](review-guides/RG-02-passage-labels.md).
- **Questions:** rate them blind with review guide [RG-03](review-guides/RG-03-blind-rating.md).
- **Configs:** does `configs/c7.yaml` describe the system the thesis says it does?
- **Colab runs:** before the last cell, does the printed tag match the one in the settings cell?
