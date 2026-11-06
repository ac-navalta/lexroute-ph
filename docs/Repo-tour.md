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
| `.env` | Secret API keys, once we use paid models | Only on the machine that needs it |

## 2. The assembly line

Almost every code file belongs to one station:

| Station | What happens | Code | Status |
| --- | --- | --- | --- |
| 1 Download | Fetch LawPhil pages politely and save copies | `scrape/` | ✅ |
| 2 Cut into cards | Turn pages into article cards and labelled decision passages | `ingest/` | ✅ |
| 3 Index | Build keyword and meaning search over the cards | `index/` | ✅ |
| 4 Answer | Read the question, pick a route (R1/R2/R3), search, write a cited answer | `features.py`, `routes/`, `router.py`, `generate.py` | 🔲 mostly not built |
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
| `.env.example` | ⚙️ | Empty template naming the secret keys the project will need |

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
| `cards/corpus_card_v0c.md` | 👥 | The M0 library's ID card: counts, months, gaps, fingerprints. Your Methodology's corpus description. Written by RS-02; needs all three members' review (RG-01) |
| `cards/corpus_card_v0b.md` | ✅ | The card of v0b, kept as written; compare it with v0c's to see what the parser fixes changed |
| `cards/corpus_notes_v0b.md`, `corpus_notes_v0c.md` | ✅ | The team's notes on each version, copied word for word into its card. v0c's says what v0c is and what changed |
| `cards/sanity_queries_v0b.md` | ✅ | The indexes' self-test report for v0b: keyword 40 of 40, meaning 40 of 40. v0c's is written by RS-02 and RS-03 |
| `img/` | ✅ | Diagrams: phase map, spiral model, system architecture |
| `notes/model-selection/` | ✅ | The evidence behind Design's *How the models are chosen* (decided 2026-11-06): a SEA-HELM Filipino leaderboard snapshot, the tally of its 24 filter views, and the price, power and cost scripts (`method_numbers.py` reproduces every number in that section). Start with its `README.md` |

### `configs/`: one settings file per experiment condition

| File | | What it is |
| --- | --- | --- |
| `base.yaml` | ✅ | Defaults every condition shares: keep 20 results per search, give the AI at most 5 articles and 3 passages, temperature 0 so answers repeat, random seed 2026 |
| `c0.yaml` … `c8.yaml` | ✅ | Only what differs. C0 no search (closed book); C1 plain meaning search (standard baseline); C2/C3/C4 always route R1/R2/R3; C5 hand-written rule router; C6 learned router, complexity only; **C7 learned router, complexity + language: the proposed system**; C8 perfect router, computed from C2–C4. They load today; they run once station 4 exists |

### `src/lexroute/`: the program (one command, `lexroute`)

| File | | What it is |
| --- | --- | --- |
| `cli.py` | ✅ | The menu of commands (`uv run lexroute --help`). Unbuilt ones answer "not implemented yet" |
| `config.py` | ✅ | Reads `base.yaml` + a condition file, merges them, refuses misspelled settings, fingerprints the result for the run log |
| `schemas.py` | ✅ | The blank forms for every record: article card, passage card, question, run-log line, score row. Missing or extra fields are rejected |
| `io.py` | ✅ | Reads and writes files with two locks: never overwrite a data version; refuse to open `test_` files |
| `registry.py` | ✅ | Keeps the run logbook `runs/registry.csv`: every run gets a row before it starts |
| `cards.py` | ✅ | Writes the corpus card |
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
| `llm/stub.py` | ✅ | A fake AI for tests: fixed replies, no internet, no cost |
| `eval/retrieval.py` | ✅ | Station 5. Did the right article show up, and how high? (Recall@k, nDCG, MRR) |
| `eval/citations.py` | ✅ | For each `[CC-1673]` in an answer: exists? in force? among the cards given? supports the sentence? |
| `eval/stats.py` | ✅ | Significance tests from the Design doc: McNemar, Holm, bootstrap, the English–Filipino gap (H3) |
| other `__init__.py` | ⚙️ | Mark folders as parts of the package |

### `tests/`: 600+ automatic checks run on every push

| File | | What it is |
| --- | --- | --- |
| `unit/` | ✅ | About 20 files, one per module, each with small hand-made inputs and hand-worked answers |
| `integration/` | ✅ | Whole commands end to end on saved pages: scrape → cut → index → card. The GPU test is skipped on CI |
| `conftest.py` | ✅ | Blocks all internet during tests and gives each test a throwaway folder (added after the accidental live crawl) |
| `fixtures/raw/` | ✅ | Real LawPhil pages saved byte for byte: Civil Code, Family Code, 14 decisions, 8 listing pages |
| `fixtures/golden/cc_1673.json` | ✅ | The answer key for Article 1673's card |
| `fixtures/corpus_small.jsonl` | ✅ | A fake mini-library (30 articles, 10 passages, nonsense words marked FAKE) for testing search without real law |

### `notebooks/`: thin Colab notebooks

| File | | What it is |
| --- | --- | --- |
| `colab_index.ipynb` | ✅ | Built and checked the meaning index on Colab |
| `colab_template.ipynb` | 👥 | Starter for future Colab jobs. Someone still has to run it once and see the GPU name (a P0 gate item) |

### `runs/`

| File | | What it is |
| --- | --- | --- |
| `registry.csv` | ✅ | The run logbook, the only `runs/` file on GitHub. One dummy row so far; real rows start with the M0 run |

### Not built yet (station 4 and the questions)

| Planned | Step |
| --- | --- |
| `questions/`: plan, Stage A, Stage B, automatic checks, code-switch counter, shared sheet | P2 |
| `features.py`: a question's language, code-switch ratio, complexity | P3.1 |
| `routes/r1.py`, `r2.py`, `r3.py`: the three search routes | P3.2–P3.4 |
| `router.py`: rule router now; learned routers C6/C7 at full scale | P3.8, P5 |
| `generate.py`, `prompts/`: the answer writer and its prompt files | P3.6 |
| `llm/vllm_backend.py`, `llm/api_backend.py`: real model connections | P3.6 |
| `eval/answers.py`, `judge.py`, `cost.py`: grading answers and cost | P3.7, P7 |
| `notebooks/colab_generate`, `colab_run` | P3.9, M0.1, P4 |
| `configs/models.yaml`, `llm/families.py`: every model's family and roles, and the check that no family plays two roles | P2 (Session 4) |
| `eval/pilot.py`, `questions/report.py`: the pilot decision rules and the M0-scale writer report | P2.4a, M0.3, P4.3–P4.4 |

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
| Question set | `questions/`, the shared sheet | 🔲 |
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
- **Configs:** does `configs/c7.yaml` describe the system the thesis says it does?
- **Colab runs:** before the last cell, does the printed tag match the one in the settings cell?
