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
| `CLAUDE.local.md`, `.mcp.json` | One person's Claude Code setup: local rules (the AWS Agent Toolkit block and our AWS notes) and the MCP servers it connects to (`aws-mcp`, with the AWS profile name). Personal, per machine | That person's laptop |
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
| `runs/<run_id>.jsonl` | One line per question per run: the features, the route, every search list, the cards given to the model, the answer, its citations, tokens and time (from the smoke run, RS-11). Only `runs/registry.csv` goes to GitHub | Drive (written on Colab); copied to the laptop to score |
| `scores/retrieval_v0-p3.9.csv`, `scores/citations_v0-p3.9.csv` | The smoke run's score files (RS-11 step 6): checks that the logs are valid, not thesis results | Laptop; Drive |
| `data/grading_m0.csv`, `data/grading_m0_key.csv`, `data/grading_m0_<initials>.csv`, `data/grading_m0_settled.csv` | The M0 judge dry run (RS-16, RG-06): 40 shuffled answers that name no system or model; the private key (only the pipeline lead opens it); each grader's filled copy; the agreed grades | Laptop; Drive |
| `scores/answers_m0.csv`, `scores/judge_calls_m0.jsonl` | The judge's grade of every M0 answer, and every judge prompt and reply (the log `score answers` resumes from) | Cloud GPU, then Drive and the laptop |
| `scores/retrieval_m0.csv`, `scores/citations_m0.csv`, `scores/cost_m0.csv`, `scores/m0_readings_m0.md` | The M0 run's score files and the M0.2 readings, rebuilt from them by `report m0` (RS-15). Design evidence for the M0 gate, not thesis results | Laptop; Drive |
| `data/demo_samples_m0.jsonl` | The demo's built-in samples (RS-19): up to 12 stored M0 answers drawn by rule, each under C1 and C5 with every score. Read by the demo page, never written by it | Laptop; Drive for Colab |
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
| 4 Answer | Read the question, pick a route (R1/R2/R3), search, write a cited answer | `features.py`, `routes/`, `router.py`, `generate.py`, `pipeline.py` | ✅ code (Session 5); 👥 the first real run is RS-11 |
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
| `CLAUDE.md` | ✅ | Instructions for Claude Code: the hard rules (no internet unless allowed, never overwrite data, never open test questions, no invented law), the working agreement (briefs before building, run sheets, review outputs not diffs), and the rules for two sessions at once (one branch per task from GitHub's `main`, who owns which files) |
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
| `Risk-register.md` | ✅ | The risk register (2026-11-15): every open risk with its owner, what is done about it, its next review date and its status; read at every gate |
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
| `base.yaml` | ✅ | Defaults every condition shares: keep 20 results per search, give the AI at most 5 articles and 3 passages, the answering model (Gemma 4 31B unless `run --model` says otherwise), thinking off, greedy decoding (the same answer every time), random seed 2026 |
| `m0.yaml` | ✅ | The M0-scale data names (corpus v0c, questions v0b, the v0c indexes), merged in by `run --overlay configs/m0.yaml`. It may set only data names, never how a condition works |
| `m0d.yaml` | ✅ | The same for questions v0d (the M0 rerun's seeds). M0.1 gives both: `--overlay configs/m0.yaml --overlay configs/m0d.yaml` runs every condition on both question versions in one model load |
| `models.yaml` | ✅ | Every AI model the study may call: its family, its roles (answering, writing, judging), its licence, and for the hosted writers the API details to copy from the provider's page (RS-05 step 1). The code refuses a job where one family would play two roles |
| `c0.yaml` … `c8.yaml` | ✅ | Only what differs. C0 no search (closed book); C1 plain meaning search (standard baseline); C2/C3/C4 always route R1/R2/R3; C5 hand-written rule router; C6 learned router, complexity only; **C7 learned router, complexity + language: the proposed system**; C8 perfect router, computed from C2–C4. C0–C5 run today (`lexroute run`); C6 and C7 wait for their routers (P5) |

### `prompts/`: what the AI models are told

| File | | What it is |
| --- | --- | --- |
| `qgen_a_v1.txt` | ✅ | Stage A: read the law, write a lay situation, the legal issue and 2–4 answer points; avoid the banned terms |
| `qgen_oos_v1.txt` | ✅ | Stage A for the five out-of-scope seeds: a situation about the topic (passport, licence, …), no law |
| `qgen_b_en_v1.txt`, `qgen_b_fil_v1.txt` | ✅ | Stage B: the English question, then the Filipino one at its band, from the situation alone |
| `qgen_a_v2.txt`, `qgen_oos_v2.txt`, `qgen_b_en_v2.txt`, `qgen_b_fil_v2.txt` | ✅ | Prompt set v2 (from questions `v0d`): Stage A also writes a brief (`ask`, 2–3 `key_facts`), and both Stage B calls get it so the two versions ask the same thing. A seed's `provenance.prompts` says which set it uses |
| `check_v1.txt` | ✅ | The answerability and necessity check: do these sources alone support each answer point? |
| `check_v2.txt` | ✅ | The same check for prompt set v3 (2026-11-15): the same words, but the code shows the answer points without their source IDs, so the checker can't read the answer off a tag |
| `rewrite_v1.txt` | ✅ | Route R2: rewrite the question as a short English legal search query (*paalisin* → "eject the lessee"). A search aid only |
| `hyde_v1.txt` | ✅ | Route R2, off by default: write a made-up passage in the style of a Civil Code article, to search with. Never shown to the answering model |
| `decompose_v1.txt` | ✅ | Route R3: split the question into at most 3 English search queries |
| `answer_v1.txt` | ✅ | The answer contract used in the P3.9 smoke run (kept as the record): use only the sources given, cite each claim as `[CC-1673]`, say `INSUFFICIENT:` when the sources don't cover it, answer in the question's language, end with the not-legal-advice line |
| `answer_closed_v1.txt` | ✅ | C0's version: no sources; answer from the model's own knowledge and cite only when sure |
| `judge_v1.txt` | ✅ | The judge's prompt (P4.4, P7.6; M0.2 from 2026-11-23): each rubric point covered, partial or missing, and whether anything is legally wrong, as JSON |
| `answer_v2.txt`, `answer_closed_v2.txt` | ✅ | The answer contract from M0.1 on: the same rules, except that an English question gets an English answer, the closing line is given in English and in Filipino, and the citation example is a form (`[CC-<article number>]`), not a real ID |

Each file is the matching block in Build specs, word for word (a test checks it), and ships inside the installed package so Colab has it. A prompt used in a real run is never edited; a change is a new `_v2` file.

### `src/lexroute/`: the program (one command, `lexroute`)

| File | | What it is |
| --- | --- | --- |
| `cli.py` | ✅ | The menu of commands (`uv run lexroute --help`). Unbuilt ones answer "not implemented yet" |
| `config.py` | ✅ | Reads `base.yaml` + a condition file, merges them, refuses misspelled settings, fingerprints the result for the run log |
| `schemas.py` | ✅ | The blank forms for every record: article card, passage card, question, run-log line, score row. Missing or extra fields are rejected |
| `io.py` | ✅ | Reads and writes files with two locks: never overwrite a data version; refuse to open `test_` files |
| `manifest.py` | ✅ | Writes each run's manifest, `runs/<run_id>.manifest.json` (2026-11-15): the code, the installed packages, the prompts and the data files' fingerprints, so a number can be traced to its exact inputs and a resumed run can't mix versions |
| `registry.py` | ✅ | Keeps the run logbook `runs/registry.csv`: every run gets a row before it starts |
| `cards.py` | ✅ | Writes the corpus card |
| `progress.py` | ✅ | What you see while a long command runs: a moving bar with a tick or cross per item and the time left, also on Colab; or plain lines in a log (`LEXROUTE_PLAIN=1` forces plain) |
| `pipeline.py` | ✅ | Station 4 end to end (P3.8): one question through features, route, search, context and answer, returning all of it (a demo can call it the same way); and `lexroute run`, which does that for every question, saves a log line after each, registers the run, and picks up where it stopped (`--resume`) |
| `demo.py` | ✅ | The live demo (`lexroute demo`, 2026-11-14): type a question and see each stage, from its language and route to the answer and its citations. Calls `pipeline.py`, so it shows exactly what the runs do; writes nothing. On screen (RS-13), or as a web page with `--web` (RS-14), served by Python's own web server |
| `demo_page.html` | ✅ | The demo's web page (redesigned 2026-11-19): this session's questions listed on the left; each question as a section with the three routes (the chosen one filled), the reason, the steps, the answer with each citation checked, the top 5 sources beside it, and *All numbers*; a question box at the bottom. One file, no build step |
| `demo_samples.py` | ✅ | The demo's built-in samples (2026-11-29). `lexroute sample demo` draws a few scored answers from a step's runs by a fixed rule (2 per route and language, project seed) and writes them once to `data/demo_samples_<version>.jsonl`, each with every score. Rebuilds each stored answer from its run log line, so it looks exactly like a live one on the page |
| `router.py` | ✅ | Which route each condition takes, and C5's hand-written rule (P3.8): a complex question (2+ connectives or 30+ words) → R3; mostly Tagalog → R2; otherwise R1. The learned routers come at P5 |
| `generate.py` | ✅ | The answer writer (P3.6): fills the answer prompt with the context and the question, sends it through `llm/`, ends every reply with the disclaimer in the question's language (whatever line the model wrote), reads the citations, and gives the fixed "sources don't cover this" reply without asking the model when the evidence is too weak. Also the run log: a line is written whole and saved before the next question |
| `features.py` | ✅ | Start of station 4 (P3.1). Turns a question into numbers for the router, with no AI call: its language, how English it is (the code-switch ratio), length, clauses, connectives (*if*, *kung*), legal words from a glossary, an article or G.R. number, the question type (*paano kung* = what if), and a quick test search (do the keyword and meaning searches agree?). Rules and word lists in CONVENTIONS, *Router features* |
| `routes/__init__.py` | ✅ | What every route shares (P3.2): the searcher (keyword and meaning search with the settings in the config file), which refuses a setup that can't work, such as a reranker before P4.2 or a meaning index built by a different model; and the result every route returns: each ranked list, the merged ranking, and how many searches it took |
| `routes/r1.py` | ✅ | Route R1 (P3.2): keyword search and meaning search on the question as written, merged by RRF. C1 (conventional RAG) runs this same code with the meaning search only |
| `routes/r2.py` | ✅ | Route R2, the bridge (P3.3): the model rewrites the question in English legal words, then both searches run on the rewrite and the meaning search on the question too. The rewrite is only for searching: the answering model sees corpus cards, never the rewrite |
| `routes/r3.py` | ✅ | Route R3, multi-step (P3.4): up to 3 English sub-questions, both searches for each, then one hop along the citation links (an article → the decisions citing it; a decision → the articles it cites) |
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
| `llm/vllm_backend.py` | ✅ | The door to the open answering models on Colab (P3.6): loads the model once, asks one question at a time, greedy or the model card's sampling, thinking off, keeps an answer that hits the length cap and says so. Tested in CI against a stand-in; the real check runs on Colab |
| `llm/families.py` | ✅ | The role-family rule in code: reads `models.yaml` and stops a job before any call if a family would play two roles |
| `questions/plan.py` | ✅ | P2.1. Draws the 55 seeds on the M0 grid: levels, bands, books, personas by Title, the writers alternating, the five out-of-scope topics. Same seed, same files (RS-04) |
| `questions/reassign.py` | ✅ | P2.1. Makes a new question version with one writer from an older one, without changing the older one: that writer's seeds are kept whole, the others are emptied to be written again (RS-05b) |
| `questions/stage_a.py` | ✅ | P2.2. Gives each seed's writer its sources and banned terms (the article's most distinctive words, by TF-IDF); checks the reply |
| `questions/stage_b.py` | ✅ | P2.3. Asks for the English and the Filipino question from the situation alone, never the law (CLAUDE.md rule 7) |
| `questions/writers.py` | ✅ | One backend per writer, every call logged, the other writer as checker, resume after a stop |
| `questions/checks.py` | ✅ | P2.4. The six checks and each seed's status: PASS, REGENERATE, RELABEL or DROP. The other writer runs the LLM checks, or the seed's own writer in a one-writer version (RS-06) |
| `questions/words.py` | ✅ | The code-switch hand check (2026-11-15): writes Filipino questions one word per row with the counter's tag, and scores a hand-tagged copy (review guide RG-04) |
| `questions/codeswitch.py` | ✅ | Counts English vs Tagalog words in a Filipino question: the band (low / mid / high). Rules in CONVENTIONS |
| `questions/overlap.py` | ✅ | How much of a question copies its source's words (ROUGE-L); flags the top 10% |
| `questions/report.py` | ✅ | The check report and the writer report: the five bars and the decision the MS2 rule gives (RS-08) |
| `questions/sheet.py` | ✅ | `sheet push` / `sheet pull`: the JSONL ↔ the Google Sheet, with the blind rating tabs (RS-07, RS-08) |
| `eval/retrieval.py` | ✅ | Station 5. Did the right article show up, and how high? (Recall@k, nDCG, MRR) |
| `eval/citations.py` | ✅ | For each `[CC-1673]` in an answer: exists? in force? among the cards given? supports the sentence? |
| `eval/scoring.py` | ✅ | `score retrieval`, `score citations` (P3.7) and `score cost` (M0.2): the score files from the run logs, rescoring each search from what the log saved. Leaves out the dummy row and stub rehearsals unless named |
| `eval/readings.py` | ✅ | `report m0` (M0.2): the readings the M0 gate decides on, as tables from the score files and logs. So far: Recall under C1 and C2 by language and level, a check that C1 and C2 found the same for every model, how often an answer said the sources don't cover the question, each condition's cost per question with C3 and C4 as ratios to C2, the routes the rule router chose and why, whether C5's answers repeat the fixed routes' answers from the same model load, and the MS4 loop check with its decision |
| `eval/grading.py` | ✅ | The M0 judge dry run (`sample grading --split m0`): draws 40 answers by level and model, writes the blind sheet and the private key, and reads the graders' copies back for `report m0` (their κ, minutes, the answers to settle) |
| `eval/judge.py` | ✅ | `score answers` (M0.2): the judge (Muse Glimmer 30B) grades every answer against its seed's points with `judge_v1`, in batches, writing every call to a log it resumes from; then `scores/answers_m0.csv` with the settled human grade beside the judge's for the dry-run answers. Built and tested with the stub; the real run is on a cloud GPU |
| `eval/stats.py` | ✅ | Significance tests from the Design doc: McNemar, Holm, bootstrap, the English–Filipino gap (H3) |
| other `__init__.py` | ⚙️ | Mark folders as parts of the package |

### `tests/`: 1,090+ automatic checks run on every push

| File | | What it is |
| --- | --- | --- |
| `unit/` | ✅ | About 20 files, one per module, each with small hand-made inputs and hand-worked answers |
| `integration/` | ✅ | Whole commands end to end on saved pages: scrape → cut → index → card. The GPU test is skipped on CI |
| `conftest.py` | ✅ | Blocks all internet during tests and gives each test a throwaway folder (added after the accidental live crawl). Also builds a FAKE library big enough for the M0 question grid (90 articles, 30 decisions) |
| `fixtures/raw/` | ✅ | Real LawPhil pages saved byte for byte: Civil Code, Family Code, 14 decisions, 8 listing pages |
| `fixtures/golden/cc_1673.json` | ✅ | The answer key for Article 1673's card |
| `unit/test_features.py` | ✅ | The router features on FAKE Filipino and English questions: *i-evict* and *nag-file* count as English, *nang/ng* and the enclitics as Tagalog, *paano kung* is a consequence, the glossary's size and its left-out persona words, and the quick-search numbers worked by hand |
| `unit/test_routes.py`, `integration/test_routes_r1.py` | ✅ | Route R1 on the fake library: each fixture question finds the card it was made from first; lists are at most 20 long with no repeats; C1's ranking is exactly the meaning-search ranking; the refusals (reranker, wrong index, missing index) |
| `integration/test_routes_r2.py`, `test_routes_r3.py` | ✅ | R2: the rewrite and HyDE text never reach the context (marker words), and a Tagalog-shaped question finds its card only through the rewrite. R3: at most 3 sub-questions, one hop, the iteration cap, links worked out by hand |
| `integration/test_run.py` | ✅ | `lexroute run` for C0–C5 end to end on the fake library with the stub (the CI half of the M0 code gate), then both score files; a run stopped at question 4, mid-write, resumes with nothing missing or twice; a failed question is recorded and retried |
| `integration/test_demo.py` | ✅ | `lexroute demo` on the fake library with the stub: the C0, C1 and C5 screens line by line, typed questions, a failed question that doesn't stop the demo, and that nothing is written |
| `integration/test_demo_samples.py` | ✅ | The built-in samples end to end: stub runs of C1 and C5, scored and judged, `sample demo`, then the page: every score shown, a stored answer identical to the live one, *Run again live* (same, differs from character N, or why it can't), refusals |
| `integration/test_demo_web.py` | ✅ | The web page's server on the fake library with the stub: the page and `/health`, each stage's data worked by hand for C0, C1 and C5, a failed condition, an unexpected error, bad requests, and that tests may reach only the local server |
| `unit/test_generate.py`, `test_vllm_backend.py`, `test_router.py`, `test_eval_scoring.py`, `test_eval_readings.py`, `test_eval_grading.py`, `test_eval_judge.py`, `test_demo_draw.py`; `integration/test_vllm_gpu.py` | ✅ | The answer writer, the run log, the vLLM backend against a stand-in, the rule router at its exact edges, the score files, the M0.2 readings, the dry run's κ and the demo samples' draw worked by hand. The GPU test runs on Colab only |
| `unit/test_questions_*.py`, `test_codeswitch.py`, `test_families.py`, `test_api_backend.py` | ✅ | The question code: the M0 grid, the no-provision-text proof (rule 7), every check and status, the code-switch fixtures (*i-evict*, *magfile*, *isang*, …), the sheet against a fake sheet, the API backend against a fake connection |
| `fixtures/corpus_small.jsonl` | ✅ | A fake mini-library (30 articles, 10 passages, nonsense words marked FAKE) for testing search without real law |
| `fixtures/questions_small.jsonl` | ✅ | Six FAKE seeds on that library for `lexroute run`: simple, complex, mostly Tagalog, out of scope, and two that a run must skip (a dropped seed and a train seed) |

### `notebooks/`: thin Colab notebooks

| File | | What it is |
| --- | --- | --- |
| `colab_index.ipynb` | ✅ | Built and checked the meaning index on Colab |
| `colab_questions.ipynb` | ✅ | Runs the six question checks on Colab (bge-m3 on the GPU, the writer's key from Colab's Secrets): RS-06 |
| `colab_demo.ipynb` | ✅ | The live demo on Colab: starts `lexroute demo --web` in the background, waits for the model, then opens the page through Colab's own link (RS-14; the one approved exception to one command per notebook). Cell 8 is the text demo, as a backup (RS-13) |
| `colab_run.ipynb` | ✅ | One `lexroute run` per session on Colab, with one answering model: the P3.9 smoke run (RS-11) and the M0 run (RS-12 part 1; RS-12b, which gives the whole cell 2 for each step) |
| `colab_template.ipynb` | 👥 | Starter for future Colab jobs. Someone still has to run it once and see the GPU name (a P0 gate item) |

### `tools/`

| File | | What it is |
| --- | --- | --- |
| `gpu_survey.py` | ✅ | The AWS GPU survey (2026-11-30): for every Region the account can use, each machine with at least 75,000 MiB per GPU, the zones that offer it, its on-demand price and the last day's spot prices, sorted by price, written to `gpu_survey.csv`. Read-only: it starts nothing and costs nothing. Run by hand with the AWS CLI signed in (`python tools/gpu_survey.py --profile lexroute-ph`); its first run chose the RTX PRO 6000 in `us-east-1` (Evidence, *GPU provider for full scale*). Tested offline (`tests/unit/test_gpu_survey.py`) |

### `runs/`

| File | | What it is |
| --- | --- | --- |
| `registry.csv` | ✅ | The run logbook, the only `runs/` file on GitHub: the P0.3 dummy, the smoke run's rows (RS-11), then the M0 run's (RS-12, RS-12b) |

### Not built yet (station 4 and the questions)

| Planned | Step |
| --- | --- |
| `router.py`: the learned routers C6/C7, silver labels, τ | P5 |
| `eval/answers.py`: the RAGAs scores (faithfulness, relevance) and the P7.6 correction | P7 |
| `notebooks/colab_generate` | M0.1, P4 |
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
| Router and routes (the core contribution) | `features.py`, `routes/`, `router.py`, `pipeline.py` | ✅ code and rule router; learned routers 🔲 (P5) |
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
- **The code-switch counter:** tag words by hand with review guide [RG-04](review-guides/RG-04-code-switch-words.md).
- **Citation links:** check 30 links and read 10 decisions with review guide [RG-05](review-guides/RG-05-citation-links.md).
- **Configs:** does `configs/c7.yaml` describe the system the thesis says it does?
- **Colab runs:** before the last cell, does the printed tag match the one in the settings cell?
