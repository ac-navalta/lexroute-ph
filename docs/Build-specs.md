# Build specs

## How to use these specs

The Runbook says *what to do next*. This tab says *exactly what to build*: file shapes, field names, settings, prompts and commands. Whoever writes the code, a group member or Claude Code, should be able to build each piece from here without guessing.

**How to read the values**

- **default:** a starting value. Change it only in the pilot step named beside it (usually P4), and record the change in the pilot report.
- **frozen:** locked at a gate. Changing it reopens that gate.
- **proposed:** our best guess; confirm it at M0 scale or in the P4 pilots.

**Rules for anyone writing code**

1. Every file, field and command name in this tab is the contract. If code needs a different name, change this tab first, then the code.
2. Every spec names the runbook step it serves, e.g. *(P2.4)*. Put the step ID in the commit message.
3. Nothing here contains real data. Example values (article numbers, G.R. numbers, scores) only show the shape.

## Repository layout and conventions

One Python package, `lexroute`, with one command-line entry point, `lexroute`. Notebooks only install the package and call commands; all logic lives in `src/`. *(P0.1, P0.2)*

```
lexroute-ph/
  pyproject.toml          package metadata, dependencies, the `lexroute` command
  uv.lock                 pinned dependencies
  README.md               setup steps and the everyday commands
  CONVENTIONS.md          IDs, versions, code-switch counting rules (P0.2)
  ETHICS.md               sources, rate limits, disclaimer text (P0.5)
  .env.example            names of the environment variables (no values): API keys, the sheet's key file and ID
  .github/
    workflows/ci.yml      CI on Linux and Windows: ruff check and format, pytest without gpu/network, coverage gate
    ISSUE_TEMPLATE/       run-report.md, review-report.md (the forms team members file)
  docs/                   this doc, exported as Markdown
    cards/                corpus cards and index sanity reports, committed (P1.6, P1.7)
    Getting-started.md    one-time setup for a team member: Git, uv, VS Code, Drive, Colab
    Repo-tour.md          every file in plain words; how GitHub, Drive and Colab fit together
    Risk-register.md      every open risk: owner, mitigation, next review date, status
    runsheets/            RS-NN-<name>.md: exact steps for one real run, written before it runs
    review-guides/        RG-NN-<name>.md: checklists for human review jobs
  configs/
    base.yaml             shared defaults (see Configs and defaults)
    models.yaml           every model the study may call: family, roles, pinned revision
    c0.yaml … c8.yaml     one per condition; only what differs from base
    m0.yaml               the M0-scale data versions, for `run --overlay` (P3.9, M0.1)
    m0d.yaml              the same with questions v0d (the M0 rerun's seeds), for M0.1
    frozen_v1.yaml        written at P4.6
  prompts/                one versioned text file per prompt (see Prompt templates)
  src/lexroute/
    cli.py                the `lexroute` command and its subcommands
    config.py             load and validate YAML configs
    schemas.py            one record type per file shape in this tab
    io.py                 JSONL read/write, SHA-256 hashing, data-card helpers, the test seal
    registry.py           run IDs and registry rows
    manifest.py           the run manifest: code, packages, prompts, model entry and data fingerprints of a run
    scrape/               statutes.py  decisions.py  cache.py
    ingest/               articles.py  segments.py  citations.py  validity.py
    index/                bm25.py  dense.py  graph.py  sanity.py
    cards.py              the corpus data card (P1.7)
    progress.py           progress on screen for long loops (see Tooling)
    features.py           language, code-switch ratio, complexity, probe
    router.py             rule router, silver labels, training, threshold
    routes/               r1.py  r2.py  r3.py
    assemble.py           fuse, deduplicate, budget, abstain
    llm/                  base.py  vllm_backend.py  api_backend.py  stub.py  families.py
    generate.py           prompt contract, checkpointing, logging
    pipeline.py           one question through the five stages; `run` and a demo both call it
    demo.py               the live demo: type a question, see each stage (calls pipeline.py)
    demo_page.html        the demo's web page (`demo --web`)
    demo_samples.py       the demo's built-in samples: `sample demo` draws them; the page shows them
    questions/            plan.py  stage_a.py  stage_b.py  checks.py  report.py
                          overlap.py  codeswitch.py  words.py  split.py  sheet.py
    eval/                 retrieval.py  citations.py  answers.py
                          judge.py  stats.py  cost.py  scoring.py (the score files from run logs)
                          readings.py (the M0.2 readings, `report m0`)
                          grading.py (the M0 judge dry run's sheet and its read-back)
  notebooks/              colab_template, colab_index, colab_questions, colab_generate, colab_run,
                          colab_demo
  tools/                  gpu_survey.py (every AWS Region's GPU machines and prices; read-only; by hand)
  tests/
    unit/  integration/
    fixtures/             corpus_small.jsonl, questions_small.jsonl, golden/
  data/                   git-ignored; mirrored to Google Drive
  runs/                   git-ignored except registry.csv
```

**Tooling**

| Need | Choice |
| --- | --- |
| Python | 3.11 or newer |
| Environment and lockfile | uv (`uv.lock` committed) |
| Lint and format | ruff |
| Tests | pytest + pytest-cov; tests needing a GPU or the network are marked `gpu` or `network` and skipped in CI |
| CI | GitHub Actions on every push, on Linux and Windows: `ruff check`, then pytest without the `gpu` and `network` markers. Python 3.11 on both; Linux also runs the tests on Python 3.13, the version Colab had when the dense index was built (added 2026-11-15). Coverage gates: 95% on `eval/` and `assemble.py`, 90% over the whole package |
| Versions on Colab | The notebooks install with pip at a git tag, and pip does not read `uv.lock`. So: the two packages whose own data decide a measured value are pinned exactly in `pyproject.toml` (`wordfreq==3.1.1`, `lingua-language-detector==2.1.1`: the code-switch ratio and the language check), vLLM is pinned exactly in the `gpu` extra, and every run writes the versions it really used into its manifest (*Run manifest*; added 2026-11-15) |
| Configs | YAML, validated on load; a bad key stops the run |
| Dense index (Colab only) | The optional extra `dense` (sentence-transformers, faiss-cpu): `pip install "lexroute[dense] @ git+…"`. CI never installs it, so torch stays out of CI |
| Command line | one `lexroute` command with subcommands (see Commands by step) |
| Screen output | `rich` (MIT): long loops (`questions stage-a`, `stage-b`, `check`, `scrape decisions`, and later `run`, `score`, `judge`) use `progress.py`. On a live terminal, a tick or cross per finished item and a moving line with the count, the time so far and an estimate of the time left (the mean time of the finished items × the items left). Colab's `!lexroute` counts as a live terminal and shows the bar (seen 2026-11-10). Anywhere else (a log, the tests), or with `LEXROUTE_PLAIN=1`, two plain lines per item: `[7/26] S0008 (glm-5.2) working ...`, then `… done in 21 s; saved; about 9 min left` or `… FAILED in 21 s: <why>`. Screen only: no data file depends on it |

**Conventions**

- **Every LLM call goes through `llm/`.** One interface, three backends: vLLM, API, and a stub that returns fixed text for tests.
- **No secrets in git.** API keys come from environment variables named in `.env.example`.
- **Versions are never overwritten.** Every command that writes data takes a `--version` and refuses to write over an existing one.
- **Runs register first.** Every run command adds its registry row before it starts, then updates the status when it ends.
- **Raw is read-only.** Nothing writes into `data/raw/` except the scrapers, and they only add files.
- **Commit messages start with the step ID**, e.g. `P1.2: parse article headings`.
- **Run sheets before real runs.** Every step that produces real data (a scrape, a data version, an index, question generation, a model run) gets a run sheet in `docs/runsheets/` before it runs, written so a team member without Claude Code can follow it alone. Sheets are numbered `RS-01`, `RS-02`, … in the order they are written; a number is never reused, and a changed procedure gets a new sheet. A sheet that continues an earlier one at the same point in the run order takes that sheet's number plus a letter (`RS-05b` continues `RS-05`; decided 2026-11-10), so the list reads in the order the runs happen. Each sheet names the step ID, the git tag or commit it was written for, the commands, the expected screen output and files (with SHA-256 where known), and what to check by eye. Results are reported with the *Run report* issue form.
- **Review guides for human checks.** Every human review job (a card sign-off, a by-eye spot check, question review) gets a guide in `docs/review-guides/` (`RG-01`, `RG-02`, …): what to look at, what counts as right, the known issues not to re-report, and where to record the result (the *Review report* issue form, or the boxes the guide names).

## Corpus schemas

Every corpus file is JSONL: one record per line, UTF-8, fields exactly as named here. *(P1.2–P1.6)*

**Statute unit**: `data/statutes_vN.jsonl`, one line per article (or article part)

| Field | Type | Example | Notes |
| --- | --- | --- | --- |
| `unit_id` | string | `CC-1673`, `CC-1673#p2` | `#pN` only when a long article is split |
| `cite_id` | string | `CC-1673` | What answers cite; parts share their article's `cite_id` |
| `type` | string | `statute` |  |
| `law` | string | `CC`, `RA9653`, `ROC70` | Short code of the source law |
| `article` | string | `1673` | A string, so suffixes like `1673-A` work |
| `part` | int or null | `2` | Paragraph number when split |
| `book`, `title`, `chapter`, `section` | string or null | `IV`, `VII`, `II`, null | Position in the law's hierarchy |
| `heading` | string or null |  | The article's caption, if any |
| `text` | string |  | The exact source text, cleaned (see P1.2); never paraphrased |
| `cross_refs` | list of `cite_id` | `["CC-1670", "CC-1687"]` | Found by regex |
| `validity` | string | `in_force` | `in_force`, `amended`, `repealed` or `unverified` |
| `validity_note` | string or null | `Repealed by the Family Code` | The reason, with the repealing law |
| `source_url`, `retrieved_at`, `source_sha256` | strings |  | Provenance |

**Decision metadata**: `data/decisions_meta_vN.jsonl`, one line per decision

| Field | Type | Example | Notes |
| --- | --- | --- | --- |
| `cite_id` | string | `GR-123456` | The primary G.R. number, normalized; a letter prefix is kept (`G.R. No. E-01837` → `GR-E-01837`) |
| `all_gr_numbers` | list | `["GR-123456", "GR-123789"]` | Consolidated cases |
| `date` | ISO date | `2025-03-14` | Promulgation date |
| `division` | string | `en_banc` | `en_banc`, `first`, `second`, `third` |
| `ponente`, `caption` | strings |  | As printed |
| `criminal_caption` | bool | `false` | True when the caption reads "People of the Philippines v." |
| `civil_relevance` | int | `4` | Count of Civil Code citations in text and footnotes |
| `cites` | list of `cite_id` | `["CC-1673"]` | Every statute the decision cites |
| `segmentation` | string | `cues` | `cues` or `fallback` |
| `footnotes` | list of strings |  | Kept apart from passage text; used for citation links |
| `source_url`, `retrieved_at`, `source_sha256` | strings |  | Provenance |

**Decision passage**: `data/decisions_vN.jsonl`, one line per passage

| Field | Type | Example | Notes |
| --- | --- | --- | --- |
| `unit_id` | string | `GR-123456:ruling:3` | decision : segment : part |
| `cite_id` | string | `GR-123456` | What answers cite |
| `type` | string | `decision` |  |
| `segment` | string | `ruling` | `facts`, `issues`, `ruling` or `other` |
| `part` | int | `3` | Order within the segment |
| `text` | string |  | The exact passage text |
| `cites` | list of `cite_id` |  | Statutes cited in this passage or its footnotes |

**Citation graph**: `data/graph_vN.json`

```
{
  "article_to_decisions": { "CC-1673": ["GR-123456", "GR-130001"] },
  "decision_to_articles": { "GR-123456": ["CC-1673", "ROC70-2"] },
  "cross_refs":           { "CC-1670": ["CC-1682", "CC-1687"] }
}
```

**Which citations become links** (`ingest/citations.py`; P1.5). A Civil Code article counts when the Code is named next to it: "Article 1673 of the (New) Civil Code", "Arts. 1670 and 1687 of the Civil Code", "Article 1673, Civil Code", "Civil Code, Article 1673", ranges and lists, and from 2026-11-15 the short form "NCC" wherever "Civil Code" may stand ("Art. 1191, NCC"; the regex found none of these before, and it is the usual form in footnotes). A corpus version built before that date keeps its links; the change reaches the next ingest (v1). Left out on purpose, because the sentence before would have to be read: "Article 1456 of the same Code", "Article 448 thereof", and an article named in a later sentence than the Code. How many links are right and how many are missed is measured, not assumed: review guide RG-05 checks 30 links (precision) and reads 10 decisions for the links the regex missed (recall), as Runbook P1.5 requires.

**Provenance logs**

| File | Columns |
| --- | --- |
| `data/sources.csv` | source\_id, law, url, retrieved\_at, raw\_path, sha256 |
| `data/scrape_log_vN.csv` | gr\_number, url, status (`ok`, `failed`, `skipped_robots`), http\_code, attempts, fetched\_at, raw\_path |

**Cleaning rules** (P1.2, P1.4)

- Normalize Unicode (NFC) and whitespace.
- Rejoin words split by end-of-line hyphens.
- Drop page headers, footers and page numbers.
- Move decision footnotes into `footnotes`.
- Never reword, summarize or "fix" legal text. Log suspected OCR errors in the data card instead.

## Question and run schemas

**Seed record**: `data/questions_vN.jsonl` (and the split files), one line per seed. Each seed holds both language versions. *(P2)*

| Field | Type | Values or example | Filled at |
| --- | --- | --- | --- |
| `seed_id` | string | `S0142` | P2.1 |
| `split` | string | `train`, `dev`, `test`, or `m0` (M0 scale; a carried-over seed becomes `train`) | P2.5 |
| `spec.writer` | string | `glm-5.2`, a key in `configs/models.yaml` | P2.1; changes only when a seed is rewritten by the other writer, or when `questions reassign` starts a new version with one writer |
| `out_of_scope` | bool | `false` | P2.1 |
| `spec.level` | string | `L1`, `L2`, `L3` | P2.1; may change at P2.4 |
| `spec.source_units` | list of `cite_id` | `["CC-1670", "CC-1687"]` | P2.1 |
| `spec.primary_article` | `cite_id` or null | `CC-1670` | P2.1; drives the split |
| `spec.persona`, `spec.question_type`, `spec.book` | strings | `tenant`, `permission`, `IV` | P2.1; `book` is null for out-of-scope seeds |
| `spec.topic` | string or null | `passport renewal` | P2.1; out-of-scope seeds only (their `level` is `L1` and is not counted in the level quotas) |
| `spec.fil_band_target` | string | `low`, `mid`, `high` | P2.1 |
| `stage_a.situation`, `stage_a.legal_issue` | strings |  | P2.2 |
| `stage_a.ask`, `stage_a.key_facts` | string; list of strings | `"Can my landlord keep my deposit?"`; 2–3 short phrases, e.g. `["the crack was there before I moved in"]` | P2.2, prompt set `v2` only (null and empty in `v1`). The brief both Stage B calls receive: what the person wants to know, and the facts every question must mention (added 2026-11-12) |
| `stage_a.answer_points` | list of `{point, source}` | 2–4 points, e.g. `{"point": "...", "source": "CC-1670"}` | P2.2; `source` is the `cite_id` the point rests on (`null` for the out-of-scope point). In the sheet: `point [CC-1670]; point [CC-1687]` |
| `stage_a.banned_terms` | list of strings | `["lessee", "implied new lease"]` | P2.2 |
| `questions.EN.question_id`, `questions.EN.text` | strings | `S0142-EN` | P2.3 |
| `questions.FIL.question_id`, `questions.FIL.text` | strings | `S0142-FIL` | P2.3; may be edited at P2.6 |
| `questions.FIL.generated` | string | | P2.3; the text Stage B wrote, kept unchanged when a reviewer edits `text` (the sheet's hidden `fil_generated`) |
| `questions.FIL.cs_ratio`, `questions.FIL.cs_band` | float, string | `0.07`, `low` | P2.4 |
| `checks.*` | see below |  | P2.4 |
| `review.naturalness` | string | `pass`, `fix`, `reject` | P2.6 |
| `review.equivalent` | bool |  | P2.6 |
| `review.edited`, `review.reviewer`, `review.notes` |  |  | P2.6 |
| `review.ratings` | list of `{rater, naturalness_en, naturalness_fil, equivalent, minutes, notes}` | one entry per rater; two raters at M0 scale (a third where they disagree), one elsewhere | P2.6; `review.naturalness` and `review.equivalent` hold the settled values (see *The question sheet*) |
| `gold.statutes` | list of `cite_id` |  | P2.1: every statute among `spec.source_units`, whatever its law (a decision is not statute gold; until 2026-11-15 the code kept only IDs starting `CC-`, which would have dropped a special law's sections); validated at P2.8 on test |
| `gold.decisions` | list of `cite_id` |  | P7.2 (test only) |
| `reference.answer`, `reference.rubric_points`, `reference.signed_off` |  |  | P2.9 (test only) |
| `provenance` | object | `corpus_version` (e.g. `v0c`, set by `questions plan --corpus`; later commands refuse other corpus files); `prompts` (the prompt set, `v1`, `v2` or `v3`, set by `questions plan --prompts`; `v1` when absent); `planned_after` (the earlier version named by `questions plan --after`, e.g. `v0b`; null otherwise); `segmentation` (L3: the decision's `cues` or `fallback`); `stage_a_units` (the `unit_id`s Stage A read); `try` (the generation try the current Stage A and B output belongs to, from 1); `calls`: a list of `{at, step, model, provider, prompt_version, try, tokens_in, tokens_out, tokens_thinking}` | every step |
| `history` | list | `{at, step, change}` | every change |

The `checks` object holds `banned_terms_ok`, `necessity` (`pass`, `fail` or `n/a`), `answerable`, `near_duplicate_of` (a seed ID or null), `language_ok`, `band_match`, `overlap_en`, `overlap_fil`, `overlap_top10`, and `status` (`PASS`, `REGENERATE`, `RELABEL` or `DROP`). `llm_votes` is a list of `{checker, try, answerable, necessity, sufficient_unit}`: the verdict comes from the other writer; the seed's own writer is also run at M0 scale and recorded, to show how lenient each writer is with its own work. In a version with one writer (`check --checker own`), the verdict is the seed's own writer's vote, and the check report says so. `sufficient_unit` is the single unit that covered every answer point when necessity fails. `by_try` is a list of `{try, status, failed, band_match, fil_sha256}`, one entry per generation try, written by that try's first check so it describes the writer's own output (a recheck after a reviewer's edit updates `status` and the check fields, not `by_try`): `failed` lists the checks that failed, and `fil_sha256` is the hash of the Filipino text that was checked. The writer report (P2.4a) reads it. `checked_fil_sha256` is the hash of the Filipino text the check fields describe; `check --changed-only` rechecks the seeds whose text differs from it.

**Generation call log**: `data/qgen_calls_vN.jsonl`, one line per LLM call in P2.2–P2.4, appended as calls are made: `at`, `seed_id`, `step` (`stage_a`, `stage_b_en`, `stage_b_fil`, `check`), `model`, `provider`, `prompt_version`, `try`, `prompt`, `reply`, `tokens_in`, `tokens_out`, `tokens_thinking`, `latency_ms`, `error`. It is the full record of every prompt and reply; `provenance.calls` keeps the counts.

**Run log line**: `runs/<run_id>.jsonl`, one line per question per run *(P3.6, P3.9, P4.3, P5.1, P6.3)*

| Field | Example | Notes |
| --- | --- | --- |
| `run_id`, `condition`, `split` | `C7_test_20261215_a1b2c3d`, `C7`, `test` |  |
| `question_id`, `seed_id`, `lang` | `S0142-FIL`, `S0142`, `FIL` |  |
| `question` | the question's text | The text the run asked, word for word (added 2026-11-15; null in older logs). A version's seed file is rewritten by `check` and `sheet pull`, so the log line, not the file, says what an answer was written to. `score answers` (P7.6) grades against this text, and the score commands print how many questions were edited in the seed file after their run |
| `route`, `router_confidence` | `R3`, `0.71` | `none` for C0 and C1, where no router chooses a route (C1 runs R1's code in dense-only mode; decided 2026-11-13); `router_confidence` is null for every condition without a learned router |
| `retrieved` | list of `{unit_id, score, rank, list}` | Every ranked list before fusion, labelled by source (`bm25`, `dense`, `rewrite_bm25`, `rewrite_dense`, `hyde`, `sub1_bm25`, `sub1_dense`, …, `links`; *Route mechanics*, List names) |
| `context_units` | list of `unit_id` | What the generator saw, in order |
| `features` | `{"lang": "fil", "cs_ratio": 0.33, …}` or null | The router features by their *Router features* names: the query features for every condition except C0; the probe fields only when the router computed them (C6, C7), null otherwise (added 2026-11-13) |
| `queries` | `{"rewrite": "…"}` | The generated search text by name (`rewrite`, `hyde`, `sub1`…); empty for R1, C0 and C1. A record of what was searched; it never reached the generator (added 2026-11-13) |
| `abstained` | `false` |  |
| `answer`, `citations` | text, list of `cite_id` | `citations` parsed from the answer |
| `llm_calls` | list of `{purpose, model, provider, prompt_version, tokens_in, tokens_out, tokens_thinking, latency_ms, finish_reason}` | `purpose` is `rewrite`, `hyde`, `decompose` or `answer`; `provider` is `vllm` or the API host; `finish_reason` is `stop`, or `length` when cut off at the token cap (added 2026-11-13), for helper calls as well as answers (until 2026-11-15 a helper call always logged `stop`). One entry per call, so a retried helper call shows as two or three entries with the same `purpose` |
| `retrieval_ops`, `router_ms`, `total_ms` | integers | `retrieval_ops` counts every search the question cost: the route's lists, plus a learned router's probe (two searches) when the router did not pick R1. When it picks R1 the probe's lists are R1's lists and are searched once (2026-11-15) |
| `hardware` | `NVIDIA RTX PRO 6000` or an API model ID | Read at run start |
| `error` | null | Filled if the question failed; failed lines are retried, never dropped |

**Registry row**: `runs/registry.csv` *(P0.3)*

Run IDs are condition\_split\_date\_commit, e.g. `C3_m0_20261110_a1b2c3d`. Resuming a run keeps its ID. A new run whose ID is already in the registry gets `_2`, `_3`, … (e.g. `C3_m0_20261110_a1b2c3d_2`).

Columns: run\_id, condition, split, step, code\_tag, config\_path, config\_sha256, corpus\_version, questions\_version, index\_version, generator, generator\_version, judge, judge\_version, hardware, started, finished, status (`planned`, `running`, `done`, `failed`), n\_questions, notes.

**Run manifest**: `runs/<run_id>.manifest.json`, written once when a run registers *(added 2026-11-15; P3.9 onward)*

The registry row names a config hash and data *versions*. The manifest records what those leave out, so a number can be traced to its exact inputs and a resumed run stays one run:

| Key | Holds |
| --- | --- |
| `code` | `tag`, `commit` (40 characters) and `dirty` (true when tracked files of a checkout had uncommitted changes; the row's `code_tag` then ends in `-dirty`) |
| `python`, `platform`, `packages` | The Python version, the platform line and every installed package with its version. The Colab notebooks install with pip, which does not read `uv.lock`, so this is the record of what a run really used |
| `config` | `path`, `sha256` (the row's), `overlay` |
| `prompts` | For `answer`, `rewrite`, `hyde`, `decompose`: the prompt's name and the SHA-256 of its text as loaded |
| `model` | The key, the backend, the revision, the model's whole `configs/models.yaml` entry (its `sampling` values and IDs are not in the config hash), the vLLM context length and the vLLM engine limits (`max_num_seqs`, `max_num_batched_tokens`; added 2026-11-19) |
| `data` | Path and SHA-256 of the questions file and, for a condition that searches, the statutes, decisions and graph files and both indexes' `meta.json` |

`run --resume` builds the same facts again and refuses when `code`, `config`, `prompts`, `model` or `data` differ, naming what changed. Packages, platform and hardware may differ (a resumed Colab session is a new machine; each log line names its hardware). A run registered before 2026-11-15 has no manifest: it resumes with a printed note. The manifest is never rewritten.

**Score files**: `scores/`, one row per run per question *(P7)*

| File | Columns |
| --- | --- |
| `retrieval_vN.csv` | run\_id, question\_id, condition, lang, cs\_band, level, recall\_at\_5, recall\_at\_10, ndcg\_at\_10, mrr |
| `citations_vN.csv` | run\_id, question\_id, n\_cited, n\_exist, n\_in\_force, n\_in\_context, n\_supported, precision, recall |
| `answers_vN.csv` | run\_id, question\_id, points\_covered, points\_total, legally\_wrong, correct\_judge, correct\_human (blank unless sampled), faithfulness, relevance |
| `language_vN.csv` | run\_id, question\_id, answer\_lang, expected\_lang, match |
| `cost_vN.csv` | run\_id, question\_id, tokens\_in, tokens\_out, llm\_calls, retrieval\_ops, router\_ms, total\_ms, gpu\_seconds, pesos |

## The question sheet

P2 happens in one shared Google Sheet. Commands fill most columns; people fill the review columns with dropdowns. The JSONL files stay the source of truth: the sheet is just where people work. *(P2.1–P2.9, P7)*

**One sheet per version, checked** (added 2026-11-13). Each questions version has its own sheet. Before writing, `sheet push` refuses a tab that already holds seed IDs not in the version being pushed: `LEXROUTE_SHEET_ID` then points at another version's sheet, and writing would replace that version's rows and ratings. A sheet that can't be opened gives one line saying what to check (the ID, the duplicate-line pitfall, sharing with the service account).

**Tabs**

| Tab | Who works in it | When |
| --- | --- | --- |
| `questions` | Commands; everyone reads | P2.1–P2.5 |
| `review` | The three group members, each in their own filter view | P2.6 |
| `legal_test` | The law students and the lawyer (test rows only) | P2.8–P2.9 |
| `pooling` | The law students | P7.2 |
| `grading` | The law students, blind to condition | P4.4 (calibration), P7.5 |
| `rate_<initials>` | One group member each, M0 scale only | P2.4a |

**Columns of `questions` and `review`**

| Group | Columns | Filled by |
| --- | --- | --- |
| Spec | seed\_id, writer, level, source\_units, primary\_article, persona, question\_type, book, topic, fil\_band\_target, out\_of\_scope | `lexroute questions plan` |
| Stage A | situation, legal\_issue, answer\_points, banned\_terms; in a version whose seeds use prompt set `v2`, also ask and key\_facts after situation (a `v1` version's sheet keeps the header it was first pushed with) | `lexroute questions stage-a` |
| Stage B | en\_text, fil\_text, fil\_generated (hidden copy) | `lexroute questions stage-b` |
| Checks | banned\_terms\_ok, necessity, answerable, near\_duplicate\_of, language\_ok, cs\_ratio, cs\_band, band\_match, overlap\_en, overlap\_fil, overlap\_top10, status | `lexroute questions check` |
| Split | split | `lexroute questions split` |
| Review | naturalness (dropdown: pass / fix / reject), equivalent (dropdown: yes / no), reviewer, notes | People |

**M0-scale rating tabs** (P2.4a). Each M0-scale seed is rated by two of the three members, each in their own `rate_<initials>` tab (`rate_CN`, `rate_LC`, `rate_EE`), so no rater sees another's answers. Columns: seed\_id, en\_text, fil\_text, naturalness\_en, naturalness\_fil (pass / fix / reject), equivalent (yes / no), minutes, notes.

- **Blind.** The tabs show no writer, level, band, book, persona or situation. Each tab lists its rows in its own shuffled order (seed 2026 and the tab name). `questions plan` numbers seeds in a shuffled order, so a seed ID says nothing about its writer.
- **Who rates what.** `sheet push --tab rate --raters CN,LC,EE` gives each seed whose status is `PASS` (its questions are final) to a pair of raters, cycling through the three pairs over each writer's seeds in seed-ID order, so each member rates about a third of each writer's seeds. Seed IDs are shuffled, so the levels spread evenly too, and a seed keeps its raters even if it is relabelled. Existing rows keep their place and their ratings; new rows are added at the end. A rating cell that is blank in the sheet but already pulled into the seed file is filled from the seed file, so a tab that lost its ratings gets them back (added 2026-11-13).
- **Settling.** For each seed, naturalness is settled per language and equivalence once. Two raters agree on a reject when both or neither say reject; they agree on equivalence when they give the same answer. Where they disagree, the next `sheet push --tab rate` adds the seed to the third member's tab, and the majority of the three settles it. A non-reject settles as `fix` if any of its raters said fix, otherwise `pass`. `review.naturalness` is the worse of the two languages' settled values; `review.equivalent` is the settled equivalence; `review.reviewer` lists the raters (`CN+LC`).
- `sheet pull --tab rate --raters CN,LC,EE` collects the three `rate_*` tabs into `review.ratings`, then prints the seeds still waiting for a rating or a settling vote. A cell that is not one of the dropdown values stops the pull, with its tab and row, and nothing is written.

**Colour rules**

- A failing check cell turns red.
- `overlap_top10` turns yellow, meaning "look at this one".
- `status` = PASS turns green.

**Sync rules**

1. `lexroute sheet push --version v0` writes the JSONL into the sheet; `lexroute sheet pull --version v0` reads the sheet back into the JSONL. The sheet is named by `LEXROUTE_SHEET_ID` and reached with a Google service account whose key file is named by `LEXROUTE_SHEETS_KEY_FILE` (outside the repo). The client is the optional extra `sheets` (gspread); tests use a fake client.
2. Commands write only their own columns. They never touch the review columns.
3. People edit only the review columns and `fil_text`. On pull, a `fil_text` that differs from `fil_generated` sets `review.edited`, and the row's checks are rerun (`questions check --changed-only`). Pushing twice in a row changes nothing.
4. After P2.5, the test rows' generation columns are protected (a Sheets protected range). After P2.7, the whole test set is read-only.

**Columns of `legal_test`** (P2.8–P2.9)

- seed\_id; en\_text; fil\_text
- the gold articles' text, pasted in full beside them
- the annotator's add/remove note
- adjudication (lawyer)
- draft answer; rubric points
- sign-off (checkbox)

**Columns of `pooling`** (P7.2)

question\_id, question text, unit\_id, unit text, relevant (yes / no), annotator, notes. Each row is one pooled unit for one question.

**Columns of `grading`** (P7.5)

- answer\_id: a random ID. The answer-to-condition key stays in a file only the pipeline lead opens.
- question text, answer text, reference answer
- one column per rubric point: covered / partial / missing
- legally\_wrong (yes / no), grader, notes

## Configs and defaults

One shared `configs/base.yaml`, plus one small file per condition that changes only what differs. Every condition file sets `condition` (e.g. `condition: C3`), so the condition is part of the config's content and its hash, never inferred from a file name. `c8.yaml` sets only `condition: C8`; `lexroute run` refuses it, since C8 is derived by `lexroute oracle`. A config is validated on load, and its SHA-256 goes into the registry row. *(P3.8, P4.6, P5.5)*

**`configs/base.yaml`**

```
condition: null                 # C0 … C8; each condition file sets it; a run refuses null
corpus_version: v1
questions_version: v1
seed: 2026                      # frozen at P0.2

index:
  bm25: index/bm25_v1
  dense: index/dense_v1
  embedder: BAAI/bge-m3         # default; P4.1

retrieval:
  mode: hybrid                  # hybrid | dense_only | off
  per_list_k: 20                # default; candidates kept from each ranked list
  rrf_k: 60                     # fixed (Cormack et al., 2009)
  reranker: off                 # default; P4.2
  bm25_k1: 1.2                  # default; P4.2 (Robertson and Zaragoza, 2009)
  bm25_b: 0.75                  # default; P4.2

budget:
  articles: 5                   # default; P4.2
  passages: 3                   # default; P4.2

r2:
  hyde: off                     # default; P4.2
r3:
  max_subqueries: 3             # frozen
  link_hops: 1                  # frozen
  decisions_per_article: 2      # default; P4.2
  link_window: 10               # default; links start from each sub-query's fused top 10; P4.2
  max_iterations: 1             # default 1, at most 3; P4.2

abstain:
  threshold: null               # null = never abstain; any other value is refused until P4.5 (Context assembly, item 6)

router:
  type: none                    # none | fixed | rules | learned
  fixed_route: null             # R1 | R2 | R3 when type = fixed
  features: [complexity, language]
  model_path: null              # a template with {model}, e.g. routers/{model}/router_c7_v1; one router per generator
  tau: null                     # a map from generator key to τ; P5.4

generator:
  backend: vllm                 # vllm | api | stub
  model: gemma-4-31b            # a key in configs/models.yaml; `run --model` sets each of the three generators
  revision: null                # weights hash or dated API version, pinned at P4.6
  thinking: off                 # off | on; frozen off (Design, How the models are chosen)
  decoding: greedy              # greedy (temperature 0) | model_card (the card's sampling, seed per question); checked at P3.9
  max_output_tokens: 700        # the visible answer; with thinking on, P4.3 raises the cap to cover thinking
  aux_thinking: off             # rewrite, decompose, HyDE calls; frozen

prompts:
  answer: prompts/answer_v2.txt
  rewrite: prompts/rewrite_v1.txt
  hyde: prompts/hyde_v1.txt
  decompose: prompts/decompose_v1.txt
```

**`configs/models.yaml`**: every model the study may call, with its family and the roles it may play. Every LLM call names a key from this file, and `llm/families.py` checks it. *(P2, P3.6, P4.3, P4.4, P7)*

```
gemma-4-31b:        {hf_id: google/gemma-4-31B-it, family: Google, roles: [answering], licence: apache-2.0}
sea-lion-v4.5-27b:  {hf_id: aisingapore/Qwen-SEA-LION-v4.5-27B-IT, family: Alibaba, roles: [answering], licence: mit}
qwen-3.6-27b:       {hf_id: Qwen/Qwen3.6-27B, family: Alibaba, roles: [answering], licence: apache-2.0}
glm-5.2:            {api: zai, family: Z.ai, roles: [writing], api_model: glm-5.2, base_url: https://api.z.ai/api/paas/v4, key_env: ZAI_API_KEY, thinking: on, request_extra: {thinking: {type: enabled}}, max_output_tokens: 16384}
minimax-m3:         {api: openrouter, family: MiniMax, roles: [writing], api_model: minimax/minimax-m3, base_url: https://openrouter.ai/api/v1, key_env: OPENROUTER_API_KEY, thinking: on, request_extra: {provider: {order: [minimax], allow_fallbacks: false, require_parameters: true}, reasoning: {effort: max}}, served_by: MiniMax, max_output_tokens: 16384}
muse-glimmer-30b:   {hf_id: meta-models/Muse-Glimmer-30B, family: Meta, roles: [judging], licence: apache-2.0, max_output_tokens: 4096,
                     sampling: {temperature: 1.0, top_p: 0.95, top_k: 64}, system_prompt: "Reasoning strength: high"}
gpt-oss-120b:       {hf_id: openai/gpt-oss-120b, family: OpenAI, roles: [judging], licence: apache-2.0}
deepseek-v4-pro:    {api: deepseek, family: DeepSeek, roles: [judging], api_model: null, base_url: null, key_env: DEEPSEEK_API_KEY}
```

- `sampling` (optional, answering models): the model card's sampling values (`temperature`, `top_p`, `top_k`, …), copied by a person with the date read; used only when `generator.decoding` is `model_card` (added 2026-11-13).
- `revision` (a weights commit or a dated API version) is added when a model is pinned (P4.6 for answering and judging; before M0-scale generation for writers).
- Hosted models use the official API: `base_url` is the provider's OpenAI-compatible chat endpoint, `api_model` the provider's model ID, and `key_env` the environment variable that holds the key (from `.env`, never git). Both are copied from the provider's own documentation page and stay null until then; the API backend refuses a model whose `api_model` or `base_url` is null. `request_extra` (optional) holds any extra request fields the provider's page gives, such as its switch for thinking; `max_output_tokens` covers the visible reply and the thinking. The reply's `<think>` block, if any, and one surrounding code fence are removed before the JSON is read; OpenAI-style usage counts thinking inside `completion_tokens`, so `tokens_out` is logged without it when the provider reports `completion_tokens_details.reasoning_tokens`. Z.ai's documentation doesn't list that field (read 2026-11-06), but its replies carry it (RS-05's first two GLM calls, 2026-11-07: 2,381 thinking tokens), and OpenRouter's documentation lists it (read 2026-11-07); when it is absent, `tokens_thinking` is 0 and `tokens_out` is the whole completion, thinking included, so `tokens_out + tokens_thinking` is always the billed output. A reply whose `finish_reason` is `length` was cut off at `max_output_tokens`: the backend stops the run with that call's token counts in the error, so no cut-off reply is used (added 2026-11-09). The writers' values were copied from the providers' pages on 2026-11-06 (the URLs are in `configs/models.yaml`). Both thinking switches let the model decide how much to think (Z.ai `enabled`, MiniMax `adaptive`); reasoning effort stays at each provider's default. If a model is only reachable through OpenRouter, the provider is pinned (`provider.order` with fallbacks off), and every call logs the provider. **Exception, MiniMax M3 (decided 2026-11-07):** it goes through OpenRouter, pinned to MiniMax as the provider, because MiniMax's own API needs a US$25 minimum top-up the team cannot make now (OpenRouter's is $5). It is the same model at the same price, served by MiniMax itself. `served_by: MiniMax` makes the backend refuse any reply whose reported provider is not MiniMax, or that names none, and the log records `openrouter.ai/<provider>`. Through OpenRouter, thinking is `reasoning: {effort: max}`, matching GLM 5.2's default effort (decided 2026-11-07). MiniMax's own documentation says effort levels apply to MiniMax-M3.1-Flash only, so plain M3 may simply think adaptively whatever the level.
- **Writers think** (`thinking: on`, decided 2026-11-06): one setting for both writers and every writer call (Stage A, Stage B, the checks), so the writer comparison doesn't mix models with settings. Temperature is left at the provider's default, so a regeneration can differ from the first try. Every call logs `tokens_thinking`.
- **Family check:** a job refuses to start if a model is used outside its `roles`, or if two roles in the study share a family. The check reads the whole file, so adding a model with a clashing family fails before anything runs.

**What each condition overrides**

| Condition | Overrides |
| --- | --- |
| C0 closed-book | `retrieval.mode: off`; `prompts.answer: prompts/answer_closed_v2.txt` |
| C1 conventional | `retrieval.mode: dense_only`; question used as written; no fusion, no routing |
| C2 always R1 | `router.type: fixed`, `fixed_route: R1` |
| C3 always R2 | `router.type: fixed`, `fixed_route: R2` |
| C4 always R3 | `router.type: fixed`, `fixed_route: R3` |
| C5 rule router | `router.type: rules` |
| C6 complexity router | `router.type: learned`, `features: [complexity]`, `model_path` and `tau` (per generator) set at P5.5 |
| C7 proposed | `router.type: learned`, `features: [complexity, language]`, `model_path` and `tau` (per generator) set at P5.5 |
| C8 oracle | No run. Derived from C2–C4 at P7.8 |

**Every tunable number in one place**

| Parameter | Value | Status | Where it is set |
| --- | --- | --- | --- |
| Random seed | 2026 | frozen | P0.2 |
| Seeds per split | 240 / 60 / 150–200; out-of-scope about 5% | frozen; test size set at the M0 gate | P2.1, M0.3 |
| M0 scale | 50 in-scope seeds + 5 out-of-scope on v0c; M0 seeds carry to train only if their gold is unchanged in v1 | frozen | P2.1, P2.5 |
| M0 seed grid | levels L1 / L2 / L3 = 17 / 17 / 16; Filipino target bands low / mid / high within each level: L1 6 / 6 / 5, L2 6 / 5 / 6, L3 5 / 6 / 5 (totals 17 / 17 / 16); writers alternate within each cell (25 / 25); out-of-scope bands 2 / 2 / 1, writers 3 / 2 (the first writer in `--writers` gets 3); question types definition, permission, procedure, consequence rotated over the in-scope seeds, 13 / 13 / 12 / 12 (D5, 2026-11-06: `other` stays a router feature, not a generation target) | frozen | P2.1 |
| M0 writer (2026-11-10) | Questions `v0b`: GLM 5.2 writes all 55 M0 seeds and runs its own LLM checks (`--checker own`). OpenRouter declined every card from 2026-11-07, so MiniMax M3 could not be paid for. `v0` (GLM's 28 seeds with Stage A and B; MiniMax's 27 with Stage A only) is kept unchanged as the archive. `questions reassign` makes `v0b` from it: GLM's 28 seeds kept, the other 27 written again by GLM. MiniMax M3 must clear the writer bars on its own seeds before it writes any full-scale seed. **2026-11-13:** GLM 5.2 cleared all five bars on the `v0d` rerun (prompt set v2) and is qualified; MiniMax M3 has until full-scale P2.1 to qualify on its own 20 seeds with prompt set v2, checked by GLM (the commands for that are specified before it runs) | decided | P2.1–P2.4a |
| Level mix | a third per level in every split (train, dev, test), fixed before any data; never changed from route results | frozen | P2.1, P2.5 |
| M0 Code books (D1) | Book IV (Obligations and Contracts), Book III (Different Modes of Acquiring Ownership: succession, donation), Book II (Property, Ownership and Its Modifications). Seeds per book: L1 7 / 5 / 5, L2 7 / 5 / 5, L3 10 / 3 / 3 (IV / III / II), totals 24 / 13 / 13; a different primary article for every seed. Reason: the v0c card counts citing decisions per book as IV 57, III 15, II 9, preliminary title 9, Book I 5; Book I is mostly repealed (269 of 377 articles) | default | P2.1 (M0 scale) |
| Personas (D5) | Chosen by the primary article's Title, so a persona always fits its article. Book IV: Title VI (Sales) buyer, seller · Title VIII (Lease) tenant, landlord · Title XI (Loan) borrower, lender · any other Title: small-business owner, tenant, landlord, buyer, seller, borrower, lender. Book II: Title II (Ownership) landowner · Title III (Co-ownership) co-owner · Titles VII and VIII (Easements, Nuisance) neighbour · any other Title: neighbour, landowner, co-owner, farmer. Book III: Title III (Donation) gift recipient · Title IV (Succession) relative of someone who died, widow or widower · Title V (Prescription) long-time occupant · any other Title: the four Book III personas. The plan rotates through the list for each Title. A persona is never a legal role word (*Banned terms*), and a seed's persona words are never among its banned terms | default | P2.1 |
| Out-of-scope topics (D7, M0 scale) | passport renewal (traveller), driver's licence renewal (driver), voter registration (first-time voter), barangay clearance (job applicant), national ID registration (resident): topics nothing in v0c governs. v0c holds labour, tax and criminal decisions (214 of 293 cite no Civil Code article; 56 have criminal captions), so Design's examples would make abstention arguable. `questions plan` prints each topic's top 5 BM25 hits for the reviewer. Full scale: open | default | P2.1 |
| M0 rerun (P2.4a, 2026-11-12) | Questions `v0d` (there is no questions `v0c`: the name was skipped so it can't be confused with corpus `v0c`): 20 new in-scope seeds on corpus v0c with prompt set `v2`, one writer (GLM 5.2, `--checker own`), no out-of-scope seeds. Levels L1 / L2 / L3 = 7 / 7 / 6; bands low / mid / high within each level: L1 3 / 2 / 2, L2 2 / 3 / 2, L3 2 / 2 / 2 (totals 7 / 7 / 6); books IV / III / II: L1 3 / 2 / 2, L2 3 / 2 / 2, L3 4 / 1 / 1 (totals 10 / 5 / 5); question types rotated, 5 / 5 / 5 / 5. No primary article of `v0b` is drawn; seed IDs continue after `v0b`'s (S0056–S0075). Rated blind by two members each, with the same five bars | decided | P2.4a |
| L3 quote filter | a passage repeating 12 or more consecutive words of the primary article is not given to Stage A (prompt set `v2`) | default | P2.1; confirmed by the M0 rerun |
| Stage A source-run guard | `situation`, `ask` and each key fact may not repeat 8 or more consecutive words of a source (prompt set `v2`) | default | P2.2; confirmed by the M0 rerun |
| Generation tries | at most 3 per seed (the first try and two regenerations); a seed still failing after its third try is `DROP` | default | P2.4 |
| Writer bars | first-try pass ≥ 60%; tries ≤ 2.0; band hit ≥ 80%; rejected ≤ 15% per language; equivalent ≥ 85% | frozen | P2.4a |
| Test size rule | the smallest size in steps of 25 seeds at which H1 detects an 8-point gain (Holm α 0.025, 80% power), from the M0 run's numbers; 150 ≤ size ≤ 200 | frozen | M0.3 |
| Code-switch bands | low < 0.10 ≤ mid ≤ 0.30 < high. Kept at M0 scale (2026-11-11): every band hit within two tries (95 / 79 / 88%), none nearly empty, and the four mid misses split two above, two below | confirmed | P2.4a; frozen at P6.1 |
| Code-switch word rules (D4) | Tagalog margin 1.0 Zipf; English floor 2.5 Zipf; lingua confidence 0.80 | default | confirmed at M0 scale (P2.4a) |
| Near-duplicate similarity | 0.90 (bge-m3 cosine) | proposed | confirmed at M0 scale |
| Overlap flag | top 10% by ROUGE-L | frozen | P2.4 |
| Train/dev review sample | 20% | frozen | P2.6 |
| Annotator calibration | 10 items | frozen | P2.8 |
| Double annotation | 20% | frozen | P2.8, P7.2 |
| Lawyer spot-check | 10% of single-annotated items | frozen | P2.8 |
| BM25 k1 / b | 1.2 / 0.75 | default | P4.2; applied at query time, so no rebuild |
| Known-item index check | 4 units per stratum (v0), 8 (v1); 12-word queries; units of 36+ words; pass at top 5 | default | P1.6 |
| Candidates per ranked list | 20 | default | P4.2 |
| RRF constant | 60 | fixed | Cormack et al. (2009) |
| Context budget | 5 articles + 3 passages | default | P4.2 |
| Reranker, HyDE | off | default | P4.2 |
| R3 sub-queries / hops / iterations | 3 / 1 / 1 (≤ 3) | frozen / frozen / default | P4.2 |
| Decisions added per article | 2 | default | P4.2 |
| R3 link window | each sub-query's fused top 10 | default | P4.2 |
| Abstention threshold | provisional | default | P4.5 |
| Router τ | none; one value per generator | tuned | P5.4 |
| Decoding / max output | greedy unless > 2% of M0-run answers loop or hit the cap; 700 answer tokens. **M0.1 (2026-11-23, RS-15): greedy kept**: 0 of 696 answers per generator looped or hit the cap | decided | M0.1; frozen at P4.6 |
| vLLM context length | 8,192 tokens (prompt + answer): the longest P3.9 answer prompt was 2,400 tokens and the longest answer 540 (120 answers, 2026-11-13); 8,192 is the largest round value that fits Gemma 4 31B on an 80 GB A100 (16,384 did not: 13.76 GiB of context memory needed, 9.56 available). Was 16,384 until P3.9 | default | P3.9; checked again at P4.2 if the context budget rises |
| vLLM engine limits | 256 sequences, 8,192 tokens per step (`max_num_seqs`, `max_num_batched_tokens`), the same on every GPU. vLLM's own defaults depend on the GPU: 256 / 8,192 on an A100, 1,024 / 16,384 on a G4, where SEA-LION and Qwen stop at load (`max_num_seqs (1024) exceeds available Mamba cache blocks (616)`, RS-12, 2026-11-14). These are the A100 values, so the A100 runs before 2026-11-19 already ran with them. One question at a time and prompts under 2,400 tokens, so neither limit is reached (added 2026-11-19) | fixed | 2026-11-19 |
| Answer gates | per generator on dev: Filipino answered in Filipino ≥ 95%; cited IDs not in context ≤ 2%; cut off or looping ≤ 2% | frozen | P4.3 |
| Judge calibration set | 120 answers (40 dev questions × 3 generators); shared 30 for the students' κ | frozen | P4.4 |
| Judge output cap | 4,096 tokens (reasoning and reply) for Muse Glimmer 30B | default | M0.2 timing sample (added 2026-11-23) |
| Judge reasoning strength | high (Muse Glimmer 30B's `system_prompt`); medium only by RS-17's rule: when the timing sample estimates more than 4 GPU hours for the M0 answers at high, once, with a new timing sample | decided | 2026-11-23, before any data; frozen with the judge at P4.4 |
| Judge bar and order | students κ ≥ 0.60; judge κ ≥ 0.70 overall, ≥ 0.60 Filipino, Filipino ≥ English − 0.10; tried in order: Muse Glimmer 30B, gpt-oss-120b, the pair, DeepSeek V4 Pro | frozen | P4.4 |
| Relevance-label check | 200 dev pairs; model κ ≥ students' κ − 0.05 and recall ≥ 0.80 | frozen | P4.4 |
| Test rerun | a stratified 25% of test seeds, all three generators, C0–C7 | frozen | P6.3 |
| Cross-validation | 5 folds, grouped by primary article | frozen | P5.3 |
| Pool depth | top 10 per condition | frozen | P7.1 |
| Human grading sample | every answer for 10% of test seeds (stratified by level, band and writer), all conditions and generators | frozen | P7.5 |
| Bootstrap resamples | 10,000 | frozen | P6.1 |
| Significance | α = 0.05, Holm-corrected | frozen | P6.1 |

## Prompt templates

Each prompt is a versioned text file in `prompts/`, copied into the installed package (so Colab has them too); a test checks each file against its block here. `{braces}` are filled by code. Prompts that feed code ask for JSON only, and the code rejects and retries any reply that isn't valid JSON, at most twice. Once a prompt has been used in a registered run, it is never edited: changes go into a new file (`_v2`). These are starting drafts; refine them at M0 scale.

**Prompt sets** (added 2026-11-12). A questions version uses one set of generation prompts, recorded on every seed as `provenance.prompts` (set by `questions plan --prompts`). `stage-a` and `stage-b` load that set's files, and the call log's `prompt_version` names the file used.

| Set | Files | Used by |
| --- | --- | --- |
| `v1` | `qgen_a_v1.txt`, `qgen_oos_v1.txt`, `qgen_b_en_v1.txt`, `qgen_b_fil_v1.txt` | questions `v0`, `v0b` |
| `v2` | `qgen_a_v2.txt`, `qgen_oos_v2.txt`, `qgen_b_en_v2.txt`, `qgen_b_fil_v2.txt` (*Prompt set v2*, below) | questions `v0d` (the P2.4a rerun) |
| `v3` | Set `v2`'s four files, with `check_v2.txt` for the LLM checks (*Necessity and answerability check*, below; added 2026-11-15) | Every question version planned from 2026-11-15, full scale included |

`check_v1.txt` serves sets `v1` and `v2`; set `v3` differs from `v2` only in the check, so everything this tab says about set `v2` (the brief, the banned terms, the L3 passages, the reply checks) holds for `v3` too. Set `v2` also changes three rules in code: the banned terms (*Banned terms*, from set v2), the L3 passages (*What SOURCES holds*) and the checks on a Stage A reply (*Prompt set v2*).

### Stage A: `qgen_a_v1.txt` (P2.2)

```
You help build a test set for a Philippine civil-law question-answering system.

Read the legal sources below. Then imagine one real person in the Philippines
whose everyday situation is governed by them.

PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")
LEVEL: {level}
  L1 = the situation needs only the first source.
  L2 = the situation needs BOTH sources (a rule and its exception, or two linked articles).
  L3 = the situation needs the article AND the court decision.

SOURCES:
{sources}

BANNED TERMS (never use these in the situation, in any language):
{banned_terms}

Write:
1. situation: 2-4 plain sentences of facts, the way the person would tell a friend.
   No legal terms, no article numbers, no quotes from the sources.
2. legal_issue: one sentence naming the legal question (for our team; legal terms allowed).
3. answer_points: 2-4 short points a correct answer must contain, each tied to one
   source ID from SOURCES.

Return only JSON:
{"situation": "...", "legal_issue": "...",
 "answer_points": [{"point": "...", "source": "CC-1670"}]}
```

For out-of-scope seeds, `qgen_oos_v1.txt` keeps the same shape but replaces SOURCES with `TOPIC: {topic}` (at M0 scale, the topics in *Every tunable number*) and asks for no answer points. The code sets one fixed answer point: the answer must say the question falls outside the civil-law sources and point to the right kind of help.

```
You help build a test set for a Philippine civil-law question-answering system.

Imagine one real person in the Philippines with an everyday problem about the
topic below. The problem is about a government process, not about contracts,
property, inheritance or family matters.

PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")
TOPIC: {topic}

Write:
1. situation: 2-4 plain sentences of facts, the way the person would tell a friend.
   No legal terms, no names of laws, no article numbers.
2. legal_issue: one sentence naming what the person needs to know (for our team).

Return only JSON:
{"situation": "...", "legal_issue": "...", "answer_points": []}
```

**What SOURCES holds** (D6). Each source unit as `[cite_id]` and its text: an article's whole text (its parts joined); for an L3 seed's decision, the decision's passages whose `cites` include the primary article, at most 3, `ruling` passages first, then in document order. The plan only draws an article–decision pair that has at least one such passage. `provenance.stage_a_units` lists the passages used.

**From prompt set v2, quoting passages are left out** (added 2026-11-12). A passage that repeats a run of 12 or more consecutive words of the primary article (lowercased words of letters and digits, as in *Banned terms*) quotes the article, so the decision alone would state its rule. Such a passage is not one of the "passages whose `cites` include the primary article" above, and an article–decision pair with no other citing passage is not in the L3 pool. `questions plan --prompts v2` prints how many pairs per book were removed this way. On corpus v0c (counted 2026-11-12): Book IV 152 pairs, 111 left; Book III 23, 15 left; Book II 25, 20 left. Evidence: 7 of `v0b`'s 16 L3 seeds were dropped because the decision alone covered every point; three of their passages repeated 14, 15 and 40 of the article's words (S0054, S0006, S0055), and one repeated a 21-word key sentence (S0002) (RS-08 report, 2026-11-11).

### Stage B, English: `qgen_b_en_v1.txt` (P2.3)

```
Here is a real person's situation. Write the one question they would type into a
legal help chat, in English.

SITUATION: {situation}
PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")

Rules:
- Sound like a layperson: casual, first person, 1-2 sentences, under 40 words.
- Ask about their own situation, using only facts they would mention.
- No legal terms, no article numbers, no "under the Civil Code".

Return only JSON: {"question": "..."}
```

### Stage B, Filipino: `qgen_b_fil_v1.txt` (P2.3)

```
Here is a real person's situation. Write the one question they would type into a
legal help chat, in natural Filipino, the way Filipinos actually chat.

SITUATION: {situation}
PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")
CODE-SWITCHING LEVEL: {band}
  low  = almost all Tagalog; English only where no common Tagalog word exists.
  mid  = mostly Tagalog with some English words mixed in.
  high = heavy Taglish; many English words and phrases inside Tagalog sentences.

Rules:
- Write directly in Filipino. Do not translate from English.
- Casual, first person, 1-2 sentences, under 40 words.
- No legal terms, no article numbers.

Return only JSON: {"question": "..."}
```

The code must never pass provision text into either Stage B prompt. A test checks this.

### Prompt set v2 (P2.4a revision, 2026-11-12)

Made after `v0b` missed two writer bars (first-try pass 53%, equivalent 64%). In 14 of 39 pairs the English and the Filipino kept different facts from the situation, because each Stage B call chose its own (RS-08 report). In set v2, Stage A also writes a brief, `ask` and `key_facts`, and both Stage B calls receive it. They still write separately, so the Filipino is still not a translation.

**Stage A: `qgen_a_v2.txt`**

```
You help build a test set for a Philippine civil-law question-answering system.

Read the legal sources below. Then imagine one real person in the Philippines
whose everyday situation is governed by them.

PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")
LEVEL: {level}
  L1 = the situation needs only the first source.
  L2 = the situation needs BOTH sources (a rule and its exception, or two linked articles).
  L3 = the situation needs the article AND the court decision.

SOURCES:
{sources}

BANNED TERMS (never use these in the situation, the ask or the key facts, in any language):
{banned_terms}

Write:
1. situation: 2-4 plain sentences of facts, the way the person would tell a friend.
   No legal terms, no article numbers, no quotes from the sources.
2. ask: what the person wants to know, in one plain sentence, in their own words.
3. key_facts: the 2-3 facts from the situation that the answer depends on, each a
   short plain phrase. Every question about this situation will mention all of them,
   so leave out background that does not change the answer.
4. legal_issue: one sentence naming the legal question (for our team; legal terms allowed).
5. answer_points: 2-4 short points a correct answer must contain, each tied to one
   source ID from SOURCES.
   - L2: each source gives at least one point that the other source does not state.
   - L3: at least one point says how the court applied the rule to the facts of its
     case, and at least one point comes from the article and states something the
     decision passages do not.

Return only JSON:
{"situation": "...", "ask": "...", "key_facts": ["...", "..."],
 "legal_issue": "...", "answer_points": [{"point": "...", "source": "CC-1670"}]}
```

**Out of scope: `qgen_oos_v2.txt`**

```
You help build a test set for a Philippine civil-law question-answering system.

Imagine one real person in the Philippines with an everyday problem about the
topic below. The problem is about a government process, not about contracts,
property, inheritance or family matters.

PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")
TOPIC: {topic}

Write:
1. situation: 2-4 plain sentences of facts, the way the person would tell a friend.
   No legal terms, no names of laws, no article numbers.
2. ask: what the person wants to know, in one plain sentence, in their own words.
3. key_facts: the 2-3 facts from the situation that the answer depends on, each a
   short plain phrase.
4. legal_issue: one sentence naming what the person needs to know (for our team).

Return only JSON:
{"situation": "...", "ask": "...", "key_facts": ["...", "..."],
 "legal_issue": "...", "answer_points": []}
```

**Checks on a v2 Stage A reply** (a failing reply is retried like invalid JSON, at most twice). Everything the v1 reply must meet, plus:

- `ask` is a non-empty string, and `key_facts` is a list of 2–3 non-empty strings.
- The banned-terms check and the article-reference check that apply to `situation` also apply to `ask` and to each key fact.
- None of `situation`, `ask` or a key fact repeats a run of 8 or more consecutive words of any text in SOURCES. This keeps provision text out of Stage B, which receives all three.
- L2 and L3: the answer points cite at least two different sources.

**Stage B, English: `qgen_b_en_v2.txt`**

```
Here is a real person's situation. Write the one question they would type into a
legal help chat, in English.

SITUATION: {situation}
WHAT THEY WANT TO KNOW: {ask}
FACTS THE QUESTION MUST MENTION:
{key_facts}
PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")

Rules:
- Sound like a layperson: casual, first person, 1-2 sentences, under 40 words.
- Ask what they want to know. Mention every fact in the list, in your own words,
  and no other fact that could change the answer.
- No legal terms, no article numbers, no "under the Civil Code".

Return only JSON: {"question": "..."}
```

**Stage B, Filipino: `qgen_b_fil_v2.txt`**

```
Here is a real person's situation. Write the one question they would type into a
legal help chat, in natural Filipino, the way Filipinos actually chat.

SITUATION: {situation}
WHAT THEY WANT TO KNOW: {ask}
FACTS THE QUESTION MUST MENTION:
{key_facts}
PERSONA: {persona}
QUESTION TYPE: {question_type}
  definition  = what something means or what counts as it ("What counts as ...?")
  permission  = whether someone may or must do something ("Can my landlord ...?", "Do I have to ...?")
  procedure   = how to do something, or what steps to take ("How do I ...?")
  consequence = what happens if something is or isn't done ("What happens if ...?")
CODE-SWITCHING LEVEL: {band}
  low  = almost all Tagalog: at most 1 English word in a 15-word question, and only
         where no common Tagalog word exists.
  mid  = mostly Tagalog with a few English words: about 2 to 4 English words in a
         15-word question.
  high = heavy Taglish: 5 or more English words in a 15-word question, inside
         Tagalog sentences.

Rules:
- Write directly in Filipino. Do not translate from English.
- Casual, first person, 1-2 sentences, under 40 words.
- Ask what they want to know. Mention every fact in the list, in your own words,
  and no other fact that could change the answer.
- No legal terms, no article numbers.

Return only JSON: {"question": "..."}
```

`{key_facts}` is filled as one line per fact, each starting with `- `. The band examples match the cut-offs: 1 English word in 15 is 0.07 (low), 2 to 4 are 0.13 to 0.27 (mid), 5 is 0.33 (high). The rule above holds for set v2 too: no provision text reaches a Stage B prompt. Stage B receives only `situation`, `ask`, `key_facts`, the persona, the question type and the band, and the reply checks keep all three Stage A fields free of source wording.

### Necessity and answerability check: `check_v1.txt` (P2.4)

```
You check whether some legal sources are enough to answer a question.

QUESTION: {question}
SOURCES:
{sources}
REQUIRED POINTS:
{answer_points}

For each required point, decide whether the sources ALONE fully support it.
Return only JSON:
{"points": [{"point": "...", "supported": true}], "all_supported": true}
```

`{answer_points}` is one numbered line per point. Under `check_v1` each line ends with the point's source ID (`1. … [CC-1670]`).

**From prompt set v3: `check_v2.txt`** (added 2026-11-15). The same words; the points are shown **without** their source IDs (`1. …`). Reason: the necessity check shows the checker one source at a time and asks whether it alone supports every point. With the IDs on the points, a checker shown only `[CC-1670]` can see that a point is tagged `[GR-123456]` and call it unsupported without reading anything, so the tag pushes every L2 and L3 seed toward passing necessity. `v0d` passed necessity 13 of 13 with the tags on; that result cannot tell a real need for both sources from the tag. The answerability call drops the IDs too, so both calls judge by what the sources say. Versions made with sets `v1` and `v2` keep `check_v1` and are checked exactly as they were.

```
You check whether some legal sources are enough to answer a question.

QUESTION: {question}
SOURCES:
{sources}
REQUIRED POINTS:
{answer_points}

For each required point, decide whether the sources ALONE fully support it.
Return only JSON:
{"points": [{"point": "...", "supported": true}], "all_supported": true}
```

- **Answerability:** run once with all gold units. `all_supported` must be true.
- **Necessity** (L2/L3): run once per single gold unit. If any single unit gives `all_supported: true`, the seed fails necessity and is relabelled L1.
- Both run on the English question only (the answer points are per seed, not per language), by the other writer; `--checker all` also runs the seed's own writer, for the record. `--checker own` is for a version with one writer only: the seed's own writer gives the verdict, because there is no other writer to ask. `check` refuses `own` when the version has two writers, and refuses `other` and `all` when it has one.

### R2 rewrite: `rewrite_v1.txt` (P3.3)

```
Rewrite the user's question as a short English search query for Philippine
statutes and Supreme Court decisions.
- Translate any Filipino or Taglish into English.
- Replace everyday words with the legal terms a Philippine lawyer would search for
  (e.g. "paalisin" -> "eject the lessee").
- Keep every fact that matters legally; drop greetings and feelings.
- Do not answer the question.

QUESTION: {question}
Return only JSON: {"query": "..."}
```

### R2 HyDE: `hyde_v1.txt` (P3.3, off by default)

```
Write a short passage (60-100 words) in the style of a Philippine Civil Code
article that would answer this question. It is used only for searching and does
not need to be exactly right.

QUESTION: {query}
Return only JSON: {"passage": "..."}
```

### R3 decomposition: `decompose_v1.txt` (P3.4)

```
Split the user's legal question into at most 3 short English search queries.
Each query asks for one rule, exception, procedure or court ruling the answer needs.
If one query is enough, return one.

QUESTION: {question}
Return only JSON: {"subqueries": ["...", "..."]}
```

### Answer contract: `answer_v1.txt` (P3.6)

```
SYSTEM:
You answer questions about Philippine civil law for ordinary people.
1. Use ONLY the sources below. Do not use outside knowledge.
2. After every claim, cite its source in square brackets with the exact ID shown,
   e.g. [CC-1673] or [GR-123456]. Cite only IDs that appear below.
3. If the sources do not answer the question, say so plainly and do not guess.
   Start that reply with "INSUFFICIENT:".
4. Reply in the language of the question. For Filipino or Taglish questions,
   answer in natural Filipino; you may quote the English provision before explaining it.
5. Under 250 words, plain words; explain any legal term you must use.
6. End with this line, in the reply's language:
   "This is legal information, not legal advice."

USER:
SOURCES:
{context}
QUESTION: {question}
```

- Each `{context}` entry is written as `[cite_id] (statute, in force) text` or `[cite_id] (decision, ruling) text`. A statute's label is its corpus `validity` as written (`in force`, `amended`, `repealed`, `unverified`); an M0 article is mostly `unverified`, and the label is not changed to `in force` (decided 2026-11-13).
- **C0 uses `answer_closed_v1.txt`.** It is the same, except rule 1 says to answer from the model's own knowledge, and rule 2 says to cite article numbers only when sure. With no sources, it has no `SOURCES:` block, and rule 4 drops the quoting clause (block below, written 2026-11-13).
- **When the assembler abstains, no LLM is called.** The system returns a fixed "the sources do not cover this" reply in the question's language (the two replies below; the Filipino one is *proposed* until a member agrees it, like the disclaimer in ETHICS.md).
- **Messages** (decided 2026-11-13): a prompt with `SYSTEM:` and `USER:` sections is sent as a system message and a user message (the text after each marker, trimmed); any other prompt is one user message. The model's own chat template decides how a system message is shown.
- **One question at a time** (decided 2026-11-13): the generator answers each question on its own, never in a batch, so each log line's latency is that question's alone. The model is loaded once per `run` command.
- **A cut-off answer is kept** (decided 2026-11-13): unlike the writers (whose cut-off replies stop the run), an answer that reaches `max_output_tokens` is logged with `finish_reason: length`, because the answer gates count such answers (*Every tunable number*, Answer gates).
- **Decoding:** `greedy` is temperature 0. `model_card` uses the model's `sampling` values in `configs/models.yaml`, copied by a person from its model card (null until then; `run` refuses `model_card` for a model without them), with a seed per question: the first 8 hex digits of SHA-256 of `<seed>:<question_id>`, as an integer (decided 2026-11-13).

```
SYSTEM:
You answer questions about Philippine civil law for ordinary people.
1. Answer from your own knowledge of Philippine law. No sources are given.
2. Cite an article as [CC-1673] or a decision as [GR-123456] only when you are sure
   of its number. Never make up an ID.
3. If you do not know the answer, say so plainly and do not guess.
   Start that reply with "INSUFFICIENT:".
4. Reply in the language of the question. For Filipino or Taglish questions,
   answer in natural Filipino.
5. Under 250 words, plain words; explain any legal term you must use.
6. End with this line, in the reply's language:
   "This is legal information, not legal advice."

USER:
QUESTION: {question}
```

**The fixed abstention replies:**

- English: `INSUFFICIENT: The sources available do not cover this question, so it is not answered here. This is legal information, not legal advice.`
- Filipino (*proposed*): `INSUFFICIENT: Hindi sakop ng mga sangguniang hawak ko ang tanong na ito, kaya hindi ko ito masasagot dito. Ito ay impormasyong legal, hindi legal na payo.`

### Answer contract v2: `answer_v2.txt` (M0.1 on)

Used from M0.1 on (decided 2026-11-13, after the P3.9 smoke run, RS-11, ac-navalta/lexroute-ph#48); `answer_v1.txt` and `answer_closed_v1.txt` above stay as the P3.9 record, and every log line names its `prompt_version`. Everything in *Answer contract* above still holds; only three rules change, in both prompts:

- **Rule 2:** the citation example is a form, `[CC-<article number>]`, not a real ID. In P3.9, Qwen copied the old example `[CC-1673]` into two closed-book answers; a copied form is not a valid ID, so it can never count as a citation.
- **Rule 4:** says "answer an English question in English". In P3.9, Gemma answered 29 of 30 English questions in Filipino and SEA-LION 7.
- **Rule 6:** gives the Filipino line, as agreed in ETHICS.md. In P3.9, SEA-LION and Qwen ended every Filipino answer with the English line.

**The closing line is the generator's (decided 2026-11-14, after RS-12 part 1).** Rule 6 stays in both prompts, but the generator makes it hold: after every model reply it removes the reply's own closing line if it is either disclaimer, and then adds the disclaimer in the **question's** language (`EN` or `FIL`), after a blank line. Every reply then ends with exactly one disclaimer, the right one. The abstention replies above already end with theirs and are not touched.

- *Which line counts as the reply's own:* the end of the reply, matched against either disclaimer with any letter case, an optional comma, final full stop or `!`, and any surrounding spaces, `*`, `_`, quotes, dashes, `>` or brackets `( )`. Removed repeatedly, so a reply ending with both lines loses both. Anything else stays as the model wrote it, so a reworded disclaimer stays in the text and the right line is still added after it. The line is removed only when it is a sentence of its own: it opens the reply or a line, or the character before it is not a letter, a digit, a comma or a semicolon. Inside a longer sentence ("Tandaan na ito ay impormasyong legal, hindi legal na payo.") it is the model's wording and stays, since cutting it left "Tandaan na" behind (changed 2026-11-15).
- *Why:* in RS-12 part 1 (`answer_v2`, 10 questions, C0 and C2), Gemma ended 4 of 10 Filipino answers with the English line (7 of 15 in C0–C2), while SEA-LION and Qwen passed (9 of 10). The disclaimer is an ethics safeguard (ETHICS.md), not something the study measures, so it should not depend on the model.
- *What changes downstream:* the run log's `answer` and `citations` are taken from the reply after this step; `llm_calls` keeps the model's own token counts. The language score (P7.7) ignores the closing line, since the generator wrote it. Part 1's logs, written before this step, stay as they are.

```
SYSTEM:
You answer questions about Philippine civil law for ordinary people.
1. Use ONLY the sources below. Do not use outside knowledge.
2. After every claim, cite its source in square brackets with the exact ID shown,
   in the form [CC-<article number>] or [GR-<G.R. number>]. Cite only IDs that
   appear below.
3. If the sources do not answer the question, say so plainly and do not guess.
   Start that reply with "INSUFFICIENT:".
4. Reply in the language of the question: answer an English question in English,
   and a Filipino or Taglish question in natural Filipino; you may quote the English
   provision before explaining it.
5. Under 250 words, plain words; explain any legal term you must use.
6. End with this exact line, in the reply's language.
   English: "This is legal information, not legal advice."
   Filipino: "Ito ay impormasyong legal, hindi legal na payo."

USER:
SOURCES:
{context}
QUESTION: {question}
```

**C0 v2: `answer_closed_v2.txt`**

```
SYSTEM:
You answer questions about Philippine civil law for ordinary people.
1. Answer from your own knowledge of Philippine law. No sources are given.
2. Cite an article as [CC-<article number>] or a decision as [GR-<G.R. number>]
   only when you are sure of its number. Never make up an ID.
3. If you do not know the answer, say so plainly and do not guess.
   Start that reply with "INSUFFICIENT:".
4. Reply in the language of the question: answer an English question in English,
   and a Filipino or Taglish question in natural Filipino.
5. Under 250 words, plain words; explain any legal term you must use.
6. End with this exact line, in the reply's language.
   English: "This is legal information, not legal advice."
   Filipino: "Ito ay impormasyong legal, hindi legal na payo."

USER:
QUESTION: {question}
```

### Judge: `judge_v1.txt` (P4.4, P7.6)

```
You grade an answer to a Philippine civil-law question against a lawyer's rubric.

QUESTION: {question}
REFERENCE ANSWER: {reference}
RUBRIC POINTS:
{numbered_points}
ANSWER TO GRADE:
{answer}

For each rubric point decide: covered (stated correctly), partial (mentioned but
incomplete or vague), or missing. Then decide whether the answer states anything
legally wrong or contradicts the reference. Judge meaning, not wording. Language
does not matter: a correct Filipino answer counts the same as a correct English one.

Return only JSON:
{"points": [{"n": 1, "verdict": "covered"}], "legally_wrong": false,
 "reason": "one sentence"}
```

An answer is **correct** when every point is `covered` and `legally_wrong` is false.

### Citation support: `support_v1.txt` (P7.4)

```
CLAIM: {claim_sentence}
SOURCE [{cite_id}]: {source_text}
Does the source support the claim? Return only JSON: {"supported": true}
```

### Relevance label: `relevance_v1.txt` (P4.4, P7.2)

```
You judge whether a passage from a Philippine Supreme Court decision helps answer
a question about Philippine civil law.

QUESTION: {question}
PASSAGE [{unit_id}]: {passage}

Relevant means the passage states a rule, an interpretation or a holding that a
lawyer would use to answer this question. A passage that only mentions the same
topic is not relevant. The question may be in English, Filipino or Taglish.

Return only JSON: {"relevant": true, "reason": "one sentence"}
```

## Algorithms, step by step

Plain-language recipes for every non-obvious computation. Each names the module that implements it and the step that uses it.

### Code-switch ratio (`questions/codeswitch.py`, `features.py`; P2.4, P3.1)

Decided 2026-11-06 (D4, option B′). The word lists are wordfreq 3.1.1's Filipino (`fil`) and English (`en`) frequency lists; a **Zipf score** is a word's frequency on a log scale (7 is *the*, 3 is uncommon, 1.0 apart is about ten times as common). Sources, licences and the hand lists are in `CONVENTIONS.md`.

1. Split the question into words: runs of letters, keeping hyphenated words whole (*i-evict*). Numbers, peso amounts and unit IDs contain digits and are skipped. A capitalised word without a hyphen that doesn't start a sentence is a name (or an acronym) and is skipped, except the English pronoun *I*. Stage B questions rarely name anyone, and common Filipino names are frequent in the Filipino list, so a frequency test can't tell them apart.
2. Tag each word (lower-cased), taking the first rule that applies:
   1. **Homograph list → Tagalog.** A short hand list of Tagalog words that are also English words (*may, para, na, pa, ba, po, ako, ko, nang, ng, at, man, …*).
   2. **Clearly Tagalog → Tagalog:** its Filipino Zipf is at least 1.0 above its English Zipf. This runs before the affix rule, so *isang* (i + sang), *ibig*, *ilang* and *pala* stay Tagalog.
   3. **Affixed English stem → English:** a Tagalog prefix (*i, ipa, ipag, mag, nag, ma, na, pa, mang, maka, naka, pinag, mai, nai*), then an optional hyphen, an optional repeated syllable of 1–3 letters with a hyphen (*nagfa-file*, *mag-a-apply*), then a stem whose English Zipf is at least 2.5 and which rule 2 doesn't call Tagalog: *i-evict*, *magfile*.
   4. **English:** its English Zipf is at least its Filipino Zipf and at least 2.5. The rule is lopsided on purpose: the Filipino list is built from Taglish text, so English words Filipinos use often (*security*, *file*, *okay*) score nearly as high in Filipino as in English. Of the 1,523 frequent Filipino-list words (Zipf ≥ 4) within 1.0 of English, nearly all are English; the Tagalog ones are on the homograph list.
   5. **A hyphenated word** not caught above counts as English or Tagalog when its parts agree (*araw-araw*); otherwise it goes to rule 6.
   6. **Otherwise:** language ID (lingua, English vs Tagalog only) on the single word; at confidence 0.80 or more it counts as that language, below that it is *unknown* and left out.
3. ratio = English ÷ (English + Tagalog). A question with no counted words has no ratio, and its band doesn't match.
4. Band: low below 0.10, mid 0.10–0.30, high above 0.30.

**The hand check** (`questions/words.py`; added 2026-11-15). The counter sets each Filipino question's band, is the router's `cs_ratio`, and is the variable H5 analyses, yet only the fixture words below tested it. `lexroute questions words --version V --n 50` writes `data/cs_words_V.csv`: 50 PASS seeds' Filipino questions (drawn with the project seed), one word per row, with the counter's tag (`EN`, `TL`, `UNK`, or `skip` for a number or a name), the rule that gave it, and an empty `hand` column. Two members each fill their own copy with `EN` or `TL` (review guide RG-04), and `--score <copy>` prints, for the words the person tagged: the share on which the counter agrees, with its 95% interval and Cohen's κ; how many questions get the same band from the hand tags; and each word and band that differs. The thesis reports these numbers as the counter's measured accuracy. Nothing in the counter changes because of them without a new decision.

**Language ID check** (the `language_ok` check): lingua on the whole question, English vs Tagalog only. The English question must read as English and the Filipino one as Tagalog. An English-framed mix (*"Can I file a case kasi …"*) reads as English, so it fails as a Filipino question.

**Fixtures** (`tests/unit/test_codeswitch.py`): *i-evict*, *magfile*, *nagfa-file* → English; *nang*, *ng*, *ba*, *na*, *pa*, *po*, *may* → Tagalog; the traps *isang*, *ibig*, *ilang*, *pala* → Tagalog; *security*, *okay* → English; the FAKE sample *"Pwede ba nilang i-deduct sa security deposit ko yung repair ng pader kahit luma na talaga yung crack?"* → 5 English ÷ 18 = 0.28, mid.

### Banned terms (`questions/stage_a.py`; P2.2)

1. Treat every Civil Code article as one document. Compute TF-IDF over word unigrams and bigrams, with stopwords removed.
2. For each article, take its 8 highest-scoring terms, plus any term in its heading, plus any legal role word it contains (from a fixed list: lessor, lessee, vendor, vendee, obligor, obligee, heir, donor, donee, mortgagor, mortgagee, bailor, bailee, depositor, depositary, usufructuary, testator, devisee, legatee, pledgor, pledgee). A term made only of the seed's persona words (*tenant*, *landlord*) is never banned for that seed, because Stage B is given the persona.
3. For L2 and L3 seeds, take the union across the seed's articles. A decision is not one of the TF-IDF documents, so it adds no terms.
4. **The check:** a case-insensitive match of any banned term (or its simple plural) in the question fails it.

**From prompt set v2** (added 2026-11-12), a banned term is either one of the fixed legal words below or a term of two or more words:

1. TF-IDF as in item 1, but each article's 8 highest-scoring terms are taken from its **two-word terms** only.
2. From the heading: the whole heading and its two-word terms, not its single words.
3. Single words come only from two fixed lists, and only when the article contains them:
   - the legal role words in item 2;
   - legal terms of art: usufruct, easement, servitude, novation, rescission, accretion, alluvion, avulsion, solidary, legitime, collation, antichresis, subrogation, quasi-delict, laches.
4. Items 3 and 4 above (the union across articles, the check) are unchanged, and so is the persona rule in item 2.

Why: `v0b`'s list caught everyday words that a lay question can hardly avoid. S0007 (a canal flooded a neighbour's field) failed on *damage*, *fault* and *negligence*. S0016 (a contractor built a shed) failed on *materials*, *built*, *land*, *owner* and *value* (RS-06 report, 2026-11-10). The overlap check (ROUGE-L, top 10% read by a person) still catches copied wording.

### The generation loop (`questions/`; P2.1–P2.4)

**The seed file.** `questions plan` writes `data/questions_vN.jsonl` and `data/generation_plan_vN.csv` once; it refuses if either exists. Stage A, Stage B, `check` and `sheet pull` then fill their own fields in that version's seed file, each rewriting the file whole (written to a temporary file, then swapped in, after every seed, so a killed command loses nothing) and adding a `history` entry to each seed it changes. A command never changes another command's fields. A fix that changes data already written goes into a new version.

**A new version with one writer (`questions reassign --from vA --to vB --writer KEY`).** It reads version A's plan, seed file and call log and writes version B's; version A is never changed, and the command refuses if any of version B's three files exists, if a seed in version A has been checked (a status or a vote), or if `KEY` may not write (the family check). Every seed keeps its `seed_id`, `spec` (except `writer`), `gold`, `provenance.corpus_version`, `segmentation` and `stage_a_units`. A seed whose writer is already `KEY` is **kept**: copied whole, with its Stage A, questions, `provenance.calls` and history. A seed with any other writer is **reassigned**: `spec.writer` becomes `KEY`, its Stage A, questions, checks and review are left empty, `provenance.try` is 1 and `provenance.calls` is empty, so `stage-a` writes it afresh. Every seed gets a `history` entry (step `P2.1`) saying which of the two happened and from which version. Version B's call log holds the kept seeds' lines, copied unchanged and in order; the reassigned seeds' earlier calls stay only in version A's log. Version B's plan is the same rows with the new writer.

**Which seeds each command works on.**

- `stage-a`: seeds with no Stage A output, and `REGENERATE` seeds whose answerability failed.
- `stage-b`: seeds with Stage A output and no questions, and every `REGENERATE` seed.
- A regenerated seed's `provenance.try` goes up by one (once per round), and its calls are logged with that try.
- `check`: every seed with both questions that is not `DROP` (with `--changed-only`, only those whose Filipino text differs from the text last checked). LLM checks run only where the current try has no votes yet, so a recheck after a sheet edit makes no LLM call.

**Status** (first match wins):

1. `DROP`: the seed is already `DROP`; or it would be `REGENERATE` on its third try; or necessity fails and only a decision covered every point.
2. `RELABEL`: necessity fails. The seed becomes L1 with the single article that covered every point as its only source unit (its answer points now cite it), and its next check decides it.
3. `REGENERATE`: any of banned terms, language ID, band match, near-duplicate or answerability fails. A failed answerability redoes Stage A and B; any other failure redoes Stage B only.
4. `PASS`: every check passes.

**Near-duplicate.** Each language separately: bge-m3 cosine of every pair of questions not `DROP`; at 0.90 or more, the seed with the higher ID gets `near_duplicate_of`.

**What became of each level and band** (added 2026-11-15). The check report counts, for each planned level (a relabelled seed counts under the level the plan gave it) and each target band: seeds, PASS, relabelled to L1, DROP and the share dropped. A level that loses many seeds is thinner than planned, and the survivors are the ones the writer found easy (`v0b` dropped 7 of its 16 L3 seeds), so the losses are reported with the results. At full scale a dropped seed is replaced by a new seed in the same level × band × book cell (Runbook P2.4).

**Out-of-scope seeds.** No banned terms, necessity `n/a`, answerability not run (null), no overlap. The check report lists each one's top 5 BM25 hits for the reviewer (P2.4 item 3; R1 itself is built in Session 5).

### Overlap (`questions/overlap.py`; P2.4)

1. Lowercase both texts, tokenize, and drop stopwords.
2. Overlap = the length of the longest common subsequence between the question and its source text (the SOURCES text Stage A read), divided by the question's token count (ROUGE-L, measured against the question). Tokens are the BM25 tokens with the BM25 stopwords dropped.
3. Flag the top 10% separately for English and for Filipino. Filipino questions overlap little with English sources by nature, so they need their own top 10%.

### Reciprocal rank fusion (`assemble.py`; P3.2)

1. From each ranked list, keep the top `per_list_k` units, ranked from 1.
2. Each unit's fused score = the sum, over the lists containing it, of 1 ÷ (60 + rank).
3. Break ties by the unit's best single rank, then by `unit_id`.

### First-pass statute validity (`ingest/validity.py`; P1.2)

1. **The source's own notes.** An article whose text carries "(As amended by …)" is `amended`, with that note as `validity_note`.
2. **The Family Code.** The repealing clause of the Family Code (EO 209; Art. 253 as printed on LawPhil) lists the repealed Titles of Book I of the Civil Code. The list is read from the saved Family Code page, never typed in by hand. Every Civil Code article in those Titles is `repealed`, and the note names the clause.
3. Every other article stays `unverified`. Partial repeals ("inconsistent herewith") are left for the full-scale check.

### Decision segmentation (`ingest/segments.py`; P1.4)

1. **Main decisions only.** Separate opinions (concurring, dissenting) are separate pages and are not collected.
2. **Body.** The body runs from the ponente line ("NAME, J.:") to the final "SO ORDERED". The footnotes after the `Footnotes` heading go into `footnotes`, and their markers are removed from the passage text.
3. **Cues: headings.** A heading is a short centred line (at most 12 words, not ending in a full stop) that matches a cue. Centred only, because transcript lines such as "COURT:" are also short:
   - "antecedent", "facts", "factual", "the case", or "ruling/decision/proceedings of the" a lower court or agency (RTC, MTC, MeTC, MTCC, CA, Sandiganbayan, CSC, NLRC, …) → **facts**
   - "issue" → **issues**
   - "ruling of the Court", "our ruling", "the Court's ruling", "ruling" alone → **ruling**. "The Court" is the Supreme Court, so "Ruling of the Supreme Court" counts, and "Decision of the Court" or "Proceedings before the Court" is not a lower court. A curly apostrophe (’) counts as an apostrophe.
   - any other heading, such as the parties' arguments → **other**, with two exceptions (2026-11-05):
     - inside the Court's ruling (after a **ruling** heading), a heading that matches no cue is a sub-heading of the ruling (an issue taken up, one case of a consolidated decision, a quoted rule's caption) and stays **ruling**, so the Court's disposition is always **ruling**;
     - a heading that is only a roman numeral, a letter or a number ("I", "II", "A", "1") numbers items and keeps the current segment.
4. **"WHEREFORE" alone is not a cue,** because decisions quote lower-court dispositions that also start with it.
5. **Fallback.** A decision with no facts, issues or ruling heading has segmentation `fallback`. All of its text is `other`, except the Court's own disposition, which is `ruling`. The disposition runs from the last paragraph starting "WHEREFORE" or "ACCORDINGLY" before "SO ORDERED".
6. **Passages.** Each segment is cut into passages of about 250 words (default; confirmed on v0), breaking only between paragraphs and never splitting one. Parts are numbered from 1 within each segment.

### BM25 index (`index/bm25.py`; P1.6)

1. **Units.** One index over every statute unit and decision passage of a version, in file order: statutes, then passages. A statute's indexed text is its `heading` (if any) followed by its `text`; a passage's is its `text`.
2. **Tokens.** Casefold, split into runs of letters and digits (`[^\W_]+`, so "1673-A" gives `1673`, `a`), and drop the 33 English stopwords of Lucene's `EnglishAnalyzer` (Elasticsearch's `_english_` list). No stemming. Queries are tokenized the same way.
3. **Score** (Okapi BM25 with Lucene's IDF). For each distinct query term t in a unit: idf(t) × tf × (k1 + 1) ÷ (tf + k1 × (1 − b + b × dl ÷ avgdl)), where idf(t) = ln(1 + (N − df + 0.5) ÷ (df + 0.5)), dl is the unit's token count and avgdl the mean over the index. k1 and b come from `retrieval.bm25_k1` and `retrieval.bm25_b` when the query is scored, so tuning them needs no rebuild.
4. **Ranking.** Highest score first; ties by `unit_id`. Units containing no query term are not returned.
5. **Files** in `index/bm25_vN/`: UTF-8, `\n` line endings, integers only and no timestamps, so a rebuild is byte-identical on Windows and Linux.
   - `meta.json`: format, version, tokenizer, stopword list, unit count, total tokens, and each corpus file's name, line count and SHA-256
   - `units.jsonl`: one line per unit in index order: `unit_id`, `cite_id`, `type`, `length` (tokens)
   - `postings.jsonl`: one line per term, sorted by term: `term`, `df`, `postings` (a list of `[unit position, tf]`)

### Dense index (`index/dense.py`; P1.6, on Colab)

1. **Units and text** as for BM25, in the same order.
2. **Embedding.** `index.embedder` (bge-m3) through sentence-transformers: the dense output, L2-normalized, float32. Queries get no instruction prefix (bge-m3 needs none).
3. **Files** in `index/dense_vN/`:
   - `embeddings.npy`: little-endian float32, one row per unit
   - `faiss.index`: exact inner-product search (`IndexFlatIP`) over the same rows
   - `units.jsonl`: as for BM25, without `length`
   - `meta.json`: embedder and its revision, dimension, maximum sequence length, package versions, the GPU name, and the corpus files' hashes
4. **Not byte-reproducible.** GPU arithmetic differs between GPU types (G4, A100), so a rebuild may differ in the last bits. Its hashes are recorded, and `meta.json` names the GPU.
5. **Search.** Inner product with the normalized query embedding, highest first; ties by `unit_id`.

### Known-item index check (`index/sanity.py`; P1.6)

The index check uses no hand-written questions (the question set is fully synthetic; see Design). Each sampled unit is searched with its own text and must come back at or near the top. This checks that every unit is indexed, findable and mapped back to the right ID.

1. **Strata.**
   - Statute units by law and book. Each book is a stratum. Units with no book before a law's first book form its "preliminary" stratum (the Civil Code's Preliminary Title), and those after its last book its "final" stratum (transitional and repealing articles). A law with no books is one stratum.
   - Decision passages by segment: facts, issues, ruling, other.
2. **Eligible units.** All three of:
   - at least 36 words (three times the query length; words split on whitespace);
   - an opening (the first 12 words, casefolded) that no unit with a different `cite_id` shares;
   - an opening that is not **quoted text**: its BM25 tokens (*BM25 index*, item 2), as one unbroken run, occur in fewer than 5 units' tokens of other `cite_id`s, and there are at least 2 of them. Five is the BM25 pass bar: an opening that five other sources contain word for word can't be a fair top-5 item. A statute quoted by one to four decisions stays eligible. (Added 2026-11-05: on v0c, `GR-262376:ruling:2` opened with the elements of trafficking in persons, quoted in other decisions too, and ranked 12th. The index was right; the item was unfair.)
3. **Sample.** `--per-stratum` units from each stratum (4 for v0, 8 for v1), drawn with one `random.Random(seed)`, `seed` from base.yaml (2026). Strata are taken in name order, and candidates sorted by `unit_id`. A stratum with fewer eligible units gives all of them.
4. **Queries.**
   - Both indexes are searched with the unit's first 12 words, as printed.
   - The dense index is also searched with the unit's whole indexed text (*self-retrieval*).
5. **Score.** Take the top 100 units, map them to `cite_id` keeping first occurrences (as in *Retrieval metrics*), and find the unit's own `cite_id`.
6. **Pass bar, per index.**
   - **BM25:** the first-12-words query ranks the unit 5 or better.
   - **Dense:** the whole-text query ranks the unit first. This shows that every row of the index is its own unit's embedding.
   - For the dense index, the first-12-words results are a diagnostic, not the pass bar. An opening that says little about its unit ("The issues to be resolved in this case are: First, whether the…") can be found by its exact words but not by its meaning. On v0b, dense passed 33 of 40 on first words (changed 2026-11-04; see PROGRESS).
7. **Done when** each index holds exactly one entry per corpus unit, in corpus order, and every sampled unit clears its index's pass bar. A miss is reported with its rank (or "not in the top 100") and is never redrawn.
8. **Report:** `docs/cards/sanity_queries_vN.md`.
   - It holds the sample (unit, stratum, words, query), then one section per check: *BM25*, *Dense* (first 12 words) and *Dense self-retrieval*. Each section lists every unit's rank and top 5 `cite_id`s.
   - Running it again adds only the sections that are missing, such as the dense ones from Colab. Sections already written are kept as they are and not recomputed. It refuses if the preamble or the sample would differ. A report written under an older eligibility rule is kept as written; rerunning it after a rule change may refuse, because the sample would differ (v0b's report predates the quoted-text rule).

### Corpus data card (`cards.py`; P1.7)

`docs/cards/corpus_card_vN.md` is written once, from the version's output files only:

- **Files:** name, bytes, lines and SHA-256 of every corpus file, and of the index files if they exist.
- **Counts by source, book and tag.** The tags are the P1.5 tags: decisions citing at least one Civil Code article (`civil_relevance` > 0), `criminal_caption`, and `segmentation`. Also statutes by validity, passages by segment, and decisions by year, month and division.
- **Dates:** the first and last decision date, so a partial year is visible.
- **The fallback rate and validity status** (first pass or verified).
- **Citing decisions per Code book** (a decision can count in several), and decisions citing each other law.
- **Known gaps:**
  - scrape-log rows that failed
  - month-page rows with no HTML page, and G.R. rows listed but not in the scrape log (both read from the version's saved listing pages under `data/raw/decisions/_listings/vN/`; v0 and v0b predate that folder, so their card reads the shared copies the crawl saved; v0c, re-parsed from v0b's pages, reads the same copies)
  - passages that a re-parse of the saved pages with the current code would change (in memory; nothing is written)
- **Team notes:** if `docs/cards/corpus_notes_vN.md` exists, it is copied in verbatim. It records the team's decisions about the gaps.

### Route mechanics (`routes/`; P3.2–P3.4)

- **R1 lists:** BM25 on the question; dense on the question. Each list keeps its top `retrieval.per_list_k` units, ranked from 1, and the two are fused by RRF. Two retrieval operations.
- **C1 lists** (`retrieval.mode: dense_only`): dense on the question only, through R1's code: no BM25 list and nothing to fuse with. RRF over one list keeps that list's order exactly, so C1's ranking is the dense ranking, and the evidence score has one list in its denominator. One retrieval operation (decided 2026-11-13).
- **Reranker:** `retrieval.reranker` accepts only `off` until P4.2 names a reranker model. Any other value stops `run` before it registers the run (decided 2026-11-13).
- **Dense search** encodes the query with the same embedder that built the dense index; a route refuses an index whose `meta.json` names a different embedder from its encoder.
- **R2 lists:** BM25 on the rewrite; dense on the rewrite; dense on the HyDE passage (if on); dense on the original question. Three retrieval operations, four with HyDE.
  - The rewrite is one call to `rewrite_v1.txt` with the question; HyDE (when `r2.hyde` is on) is one call to `hyde_v1.txt`, whose `{query}` is the **rewrite**, so the passage is written from the English legal query (decided 2026-11-13).
  - The rewrite, decompose and HyDE calls are made by the run's own generator (the model being tested, role `answering`), with `generator.aux_thinking`.
  - A reply is read as JSON after removing any `<think>` block and one code fence that wraps the whole reply (```` ``` ```` or ```` ```json ````), as for the writers. When the last try still fails, the error ends with the first 80 characters of that reply (decided 2026-11-13, P3.9: Gemma 4 31B failed every rewrite and decompose call at the first character).
  - **The first JSON object counts** (changed 2026-11-15, for the helper calls and the writers alike). If the cleaned reply is not JSON as a whole, the first complete JSON object in it is read, and text before or after it is ignored: a sentence before the object, a note after it, a fence on one line, or a fence followed by a remark. The reply's shape is still checked. Measured before the change: of six ordinary reply shapes, the reader accepted two.
  - **A retry can differ from the reply that failed** (changed 2026-11-15). With greedy decoding a retry of the same prompt gives the same reply, so the two retries were wasted and a resumed question failed the same way (RS-11: Gemma failed 25 of 25, three tries in about 3 s each). The first try is unchanged. A retry (the second and third try) samples: the model card's `sampling` values when `configs/models.yaml` has them, otherwise temperature 1.0, which is the model's own probabilities with nothing chosen by us; its seed is the question's seed (the first 8 hex digits of SHA-256 of `<seed>:<question_id>`, as for `model_card` decoding) plus the try number, so a rerun retries the same way. The answer call is never retried and is never affected. A run in which no reply was bad is identical to before.
  - If a reply is still not valid JSON of the right shape after two retries, the question fails (`error` in its log line) and is retried on resume. A route never falls back to another route's lists, so a C3 question can't silently become a C2 question (decided 2026-11-13).
- **List names** (the `list` of each `retrieved` item; decided 2026-11-13): every ranked list a route fuses has its own name. R1: `bm25`, `dense`. R2: `rewrite_bm25`, `rewrite_dense`, `hyde`, and `dense` for the original question. R3: `sub1_bm25`, `sub1_dense`, `sub2_bm25`, … per sub-query, and `links`. `dense` always means dense on the question as written.
- **R3:**
  1. Run the R1 lists for each sub-query.
  2. **Link expansion.** For each article in the fused top results, add up to `decisions_per_article` citing decisions, using each one's best passage by dense similarity to the sub-query. For each decision passage, add the articles it cites.
  3. **Links list.** Linked units enter fusion as an extra list called `links`, ranked by their parent's rank.

  In detail (decided 2026-11-13, P3.4):
  - **Sub-queries:** one call to `decompose_v1.txt`. Blank and repeated sub-queries (ignoring case and spacing) are dropped, and the first `r3.max_subqueries` (3) are kept; a reply with none left is a bad reply (retried, then the question fails).
  - **The fused top results** are each sub-query's own fused top `r3.link_window` units (default 10), from its two lists. Each sub-query links from its own window, using its own query vector.
  - **Article → decisions** comes from `data/graph_vN.json` (`article_to_decisions`, P1.5). When more decisions cite an article than `decisions_per_article`, the ones whose best passage is most similar to the sub-query are kept (ties by `cite_id`).
  - **Passage → articles** comes from the passage's own `cites`, in order. An article split into parts adds every part, in order. A cited article that is not in the corpus is skipped.
  - **The `links` list** is ordered by the parent's rank in its sub-query's fused ranking, then by sub-query, then by the order the parent gave (decisions by similarity, articles as cited), then by `unit_id`. A unit linked twice keeps its first place. Each item's logged `score` is its parent's fused score. With no linked unit, there is no `links` list, so the evidence score's denominator counts only lists that exist. Like every list, it is cut to `retrieval.per_list_k` before it is logged (changed 2026-11-15): fusion always cut it there, but the log held it whole, so a rescore from the log fused a ranking the run never had.
  - **One hop only:** a linked unit is never expanded again. `r3.link_hops: 0` turns linking off.
  - **Iterations:** `r3.max_iterations` above 1 is refused until a later step specifies what a second round does; P4.2 decides whether to pilot it. The cap stays at 3.
  - **Retrieval operations** = the number of ranked lists (two per sub-query, plus `links`), as in R1 and R2.

### Context assembly and abstention (`assemble.py`; P3.5, P4.5)

1. Rank fused units, then fill the budget separately: the best articles up to `budget.articles`, the best passages up to `budget.passages`.
2. Order them strongest first. Label each with its `cite_id`, type and validity. Repealed articles stay in, labelled *repealed*, so the generator can say so.
3. **Evidence score** = the top unit's fused score ÷ the highest score possible for that route (the number of lists × 1/61).
4. If the evidence score is below `abstain.threshold`, abstain without calling the generator.
5. **Tuning at P4.5:** first agree the most in-scope questions you will tolerate refusing. Then pick the threshold that catches the most out-of-scope questions within that limit.
6. **Open for P4.5 (found 2026-11-13, P3.2):** the evidence score reads ranks only. With one list (C1) the top unit is always rank 1, so the score is 1 for every question and C1 can never abstain; with two lists it is also 1 whenever both put the same unit first, however weak the match. P4.5 decides whether that stands (a test pins the current behaviour).
7. **The score does not mean the same in every route (found 2026-11-15).** Its denominator is the number of lists the route fuses. Take the same best case in each route, a unit ranked first by both lists of one query (fused 2 ÷ 61): R1 fuses 2 lists, score 1.00; R2 fuses 3, score 0.67; R3 with three sub-queries and links fuses 7, score 0.29, because different sub-queries are meant to find different units. One threshold would therefore abstain by route, not by evidence, and conditions would differ in abstention for a reason that has nothing to do with retrieval quality. Until P4.5 chooses a score that means the same in every route (the candidates are written down there before any dev number is read), `abstain.threshold` accepts only null, and `run` and `demo` refuse any other value before registering anything. The evidence score of a logged question can be rebuilt from its `retrieved` lists, so P4.5 needs no new runs to compare candidates.

### Router features (`features.py`; P3.1)

| Feature | Meaning |
| --- | --- |
| `lang` | `en` or `fil`, by language ID on the whole question (never the question's label) |
| `cs_ratio` | code-switch ratio, English ÷ (English + Tagalog), for every question, so about 1 for English; with no counted words, 1 for `en` and 0 for `fil` (decided 2026-11-12) |
| `n_tokens`, `n_clauses`, `n_connectives` | length and structure |
| `n_legal_terms`, `has_article_ref` | glossary hits (the 36 fixed words of *Banned terms* plus 74 everyday Civil Code words in English and Filipino; decided 2026-11-12); explicit article or G.R. number |
| `qtype_*` | one-hot question type: definition, permission, procedure, consequence, other |
| `probe_top1`, `probe_gap12` | top fused score of a cheap hybrid probe; gap between ranks 1 and 2 |
| `probe_agree` | overlap of the BM25 and dense top-10 IDs (Jaccard) |
| `probe_decision_share`, `probe_n_laws` | share of decisions in the top 10; number of distinct laws in the top 10 |

The C6 router uses every feature except `lang` and `cs_ratio`. C7 uses all of them.

The counting rules, word lists, question-type cues and the glossary are in `CONVENTIONS.md` (*Router features*). The probe is R1's two lists (BM25 and dense on the question as written, each cut to `retrieval.per_list_k`), fused with RRF. `features.py` computes the probe features from those lists; the search itself is R1's (P3.2).

### Rule router (`router.py`; P3.8, C5)

Decided 2026-11-13, before any run; written down so it is never tuned on results. It reads only query features (no probe), so C5 adds no searches.

1. **Complex → R3:** `n_connectives` ≥ 2, or `n_tokens` ≥ 30. Two connectives mean two conditions or two asks; 30 words is twice the 15-word question the Stage B prompts describe.
2. **Otherwise, mostly Tagalog → R2:** `lang` is `fil` and `cs_ratio` ≤ 0.30 (the low and mid bands).
3. **Otherwise → R1:** English, or heavy code-switching (`cs_ratio` above 0.30), whose English legal words may already match the sources (Design, *Router*, expected policy).

`router_confidence` is null. The thresholds are frozen with the rule; any change happens only at P4, on dev, and is recorded in the pilot report.

### Silver labels and router training (`router.py`; P5.2–P5.4)

Everything below runs once per generator: each generator's silver labels come from its own train runs, and it gets its own C6 and C7 routers and its own τ.


1. **Cost order:** R1, then R2, then R3, confirmed by the mean measured cost on train.
2. **For each train question and route:**
   - *hit*: any gold statute is in `context_units`
   - *correct*: the judge marks the answer correct
3. **Label** = the first route in cost order with hit and correct. If no route has both, fall back: L1 goes to R1 (English) or R2 (Filipino); L2 and L3 go to R3. Record `label_source` as `outcome` or `fallback`.
4. **Train two models:**
   - logistic regression: multinomial, balanced class weights, C chosen from {0.1, 1, 10} by inner cross-validation
   - random forest: 300 trees, balanced class weights
5. **Evaluate with 5-fold cross-validation, grouped by primary article.** Report macro-F1 and *routing regret* (correctness lost against the oracle, and cost saved against always-R3). Keep the model with lower mean regret; on a tie, keep logistic regression, because it is easier to explain.
6. **Escalation:** when the top class probability is below τ, move to the next route in cost order.

### Split assignment (`questions/split.py`; P2.5)

1. Group seeds by `primary_article`. Each out-of-scope seed is its own group. Carried-over M0 seeds go to train, and so does every group that contains one.
2. Shuffle the groups with the fixed seed.
3. Assign each group to the split that is furthest below its target within the group's stratum (level × band).
4. Check that each split is within ±5% of its target. If not, reshuffle with the next seed and record the seed used.

### Retrieval metrics (`eval/retrieval.py`; P3.7, P7.3)

1. **The ranking scored** is the fused ranking, recomputed with RRF from the run log's `retrieved` lists (not `context_units`, which the budget caps below 10), with every list cut where the run cut it. That width is read from the line itself: the length of its longest search list (every list but `links`). A search list is cut to `retrieval.per_list_k` when it is made and a dense list always holds exactly that many units, so the longest one is the cut. This matters for logs written before 2026-11-15, which hold R3's `links` list uncut (*Route mechanics*): scored without the cut, a unit sitting low in `links` and in another list gains a score the run never gave it.
2. **Statutes are scored by `cite_id`.** Map each ranked `unit_id` to its `cite_id` (`CC-1673#p2` → `CC-1673`; `GR-123456:ruling:3` → `GR-123456`) and keep only each `cite_id`'s first appearance, so the parts of one split article take one rank, not several. Gold is `gold.statutes`. (Decision gold at P7.2 is pooled by unit; how it is scored is settled there.)
3. Recall@k = gold found in the top k ÷ gold. MRR = 1 ÷ rank of the first gold item (0 if none). nDCG@10 uses binary relevance: DCG = Σ rel_i ÷ log2(i + 1), divided by the DCG of an ideal ranking with min(gold, 10) relevant items first.
4. Questions with no gold (out-of-scope) get blank retrieval metrics.

### Citation checker (`eval/citations.py`; P3.7, P7.4)

1. Find every bracketed ID in the answer that matches a known `cite_id` pattern (`CC-`, `RA…-`, `ROC…-`, `GR-`). Each ID's **claim** is the sentence it is written in. A citation written at the very start of a sentence, straight after the full stop of the sentence before ("… may eject the lessee. \[CC-1673\] Notice …"), belongs to that earlier sentence when it carries no citation of its own; otherwise it stays with the sentence it opens (changed 2026-11-15: the support check was otherwise handed the wrong sentence for every model that puts citations after the full stop).
2. For each ID, record:
   - *exists*: it is in the corpus
   - *in force*: for statutes only; a statute counts as in force unless its `validity` is `repealed` (`amended` and `unverified` count as in force; decisions and unknown IDs get no value)
   - *in context*: it was among the `context_units`
   - *supported*: the `support_v1` prompt passes on the sentence that cites it
3. **Precision** = supported ÷ cited. **Recall** = gold statutes cited ÷ gold statutes.

### Pilot decision rules (`eval/pilot.py`; P2.4a, M0.1, M0.3, P4.3, P4.4)

Each rule is fixed here before its pilot runs (Design, *How the models are chosen*). The code computes the numbers and prints the decision the rule gives; people confirm it in the pilot report.

1. **Writers (P2.4a at M0 scale, `questions report --by writer`).** For each writer, over its own seeds: first-try pass rate (all six checks, LLM checks by the other writer); tries per accepted seed; share of Filipino questions in their target band within two tries; share rejected as unnatural (the settled rating), per language; share of pairs equivalent. A writer is used if it meets all five bars (≥ 60%, ≤ 2.0, ≥ 80%, ≤ 15%, ≥ 85%). In a version with one writer, the LLM checks are its own (`--checker own`), the report says so, and the decision reads: the writer clears all five bars and writes the full-scale seeds, or it misses one and the prompts are revised once and rerun on 20 new seeds. **The rerun** (a version planned with `--after`, e.g. `v0d`; added 2026-11-12) is reported on the same five bars, over its own seeds only, and the decision reads `rerun of v0b with prompt set v2: glm-5.2 clears all five bars` or `... misses <the bars>`, then `the team decides (P2.4a step 3); the rule allows no second revision`. The report's first paragraph names the earlier version and the prompt set. It also gives, for comparison with `v0b` only, a strict equivalence: the share of seeds settled *yes* where no rater's note starts with `background only:` (RG-03 asks raters to mark a *yes* whose versions differ only in background). The bar uses the settled value. The card also shows how much the batch can tell (added 2026-11-15): each share with its count and 95% Wilson interval (15 of 20 is 53% to 89%), and how far each seed's first two raters agreed before any settling vote, as the share of seeds on which they gave the same judgment and as Cohen's κ, per pair of raters and over all pairs. The decision still applies the bars to the shares, as fixed before the data.
2. **Decoding (M0.1).** Share of M0-run answers that hit the token cap or repeat a 20-token span three times, per generator. Temperature 0 is kept if every generator's share is ≤ 2%.
2a. **Test size (M0.3).** From the M0 run, with the dry-run judge: p = the share of questions where C1 and C2 disagree on correctness (and C1 vs C5, the larger is used); ρ = the correlation between a seed's English and Filipino disagreement. Seeds needed = (z_α √p + z_β √(p − d²))² ⁄ d² × (1 + ρ) ⁄ 2, with d = 0.08, z_α for α 0.025, z_β for 80% power (Connor, 1987); round up to a multiple of 25, then clamp to 150–200.
3. **Answer gates (P4.3).** Per generator, on the dev answer round: share of Filipino questions answered in Filipino (≥ 95%); share of answers citing an ID not in their context (≤ 2%); share cut off or looping (≤ 2%). A failed gate is reported with its examples; it never swaps a generator out. Also: C1's English − Filipino correctness gap across the three generators, with its CI, for the H3 decision.
4. **Judge (P4.4).** Cohen's κ on correct/incorrect between the two students on their shared answers; κ between each candidate and the settled human grade, overall, on English and on Filipino. A candidate passes at κ ≥ 0.70 overall, ≥ 0.60 on Filipino, and Filipino κ ≥ English κ − 0.10, provided the students reached κ ≥ 0.60. Candidates are tried in a fixed order, and the first that passes is the judge: Muse Glimmer 30B; gpt-oss-120b; the pair (correct only if both say so); DeepSeek V4 Pro.
5. **Relevance labels (P4.4).** κ between the students; κ between the model and the settled label; the model's recall of human-relevant passages. The model labels test pools if its κ ≥ the students' κ − 0.05 and its recall ≥ 0.80.

Every κ is reported with a bootstrap 95% CI (resampling questions), so the margin of error is visible.

### Pooling and judge correction (`eval/`; P7.1, P7.6)

- **Pool** = for each test question, the union of the top 10 fused units from every condition C1–C7 (C0 retrieves nothing).
- **Prediction-powered correction of a rate:** corrected rate = the judge's rate on all answers + the mean of (human − judge) on the human-graded sample. Get its confidence interval by bootstrapping.

### Statistics (`eval/stats.py`; P8)

- **McNemar's test:** exact (binomial) when there are fewer than 25 discordant pairs.
- **Agreement and shares:** Cohen's κ for two raters (`cohen_kappa`), and the Wilson score interval for a share of a small sample (`wilson`), both in `eval/stats.py` with hand-computed tests (added 2026-11-15; used by the writer report now, by the judge and relevance checks at P4.4).
- **Bootstrap:** 10,000 resamples, drawing **seeds** (not questions), so both language versions, and all three generators' answers, move together.
- **Across generators (primary test):** for each hypothesis, the paired difference in correctness is averaged over the three generators within each resample; the 95% CI and p-value come from that bootstrap. Each generator's own McNemar or Wilcoxon result is reported beside it as a consistency check.
- **Gap (H3):** in each resample, compute (EN − FIL) under C1 minus (EN − FIL) under C7.
- **Mixed model (H5):** logistic, with a random intercept per seed (statsmodels, or lme4 in R).

## Commands by runbook step

Every runbook step that touches data has one command. They all follow the same rules:

- Each accepts `--dry-run`, which shows what it would read and write.
- Long commands resume from their checkpoint.
- Every command that writes data takes `--version`.

Versions below show `v0` (M0 scale); full scale uses `v1`.

**Setup and corpus**

| Step | Command | Writes |
| --- | --- | --- |
| P0.3 | `lexroute registry init` (`--dummy` also adds one complete test row: condition `C0`, split `m0`, step `P0.3`, notes `dummy`) | `runs/registry.csv` |
| P1.1 | `lexroute scrape statutes --version v0` | `data/raw/statutes/`, `data/sources.csv` |
| P1.2 | `lexroute ingest statutes --version v0` | `data/statutes_v0.jsonl` |
| P1.3 | `lexroute scrape decisions --from <date> --to <date> --version v0` | `data/raw/decisions/` (decision pages, shared by every version), `data/raw/decisions/_listings/v0/` (the index, year and month pages as this version saw them), `data/scrape_log_v0.csv` |
| P1.4 | `lexroute ingest decisions --version v0 [--pages-from <version>]` | `data/decisions_meta_v0.jsonl`, `data/decisions_v0.jsonl`; with `--pages-from`, also `data/scrape_log_v0.csv` |
| P1.5 | `lexroute ingest links --version v0` | `data/graph_v0.json`, the `cites` fields |
| P1.6 | `lexroute index build --version v0 [--part bm25\|dense\|all]` (BM25 on a laptop, dense on Colab) | `index/bm25_v0/`, `index/dense_v0/` |
| P1.6 | `lexroute index sanity --version v0 [--per-stratum 4] [--config configs/base.yaml]` | `docs/cards/sanity_queries_v0.md` |
| P1.7 | `lexroute card corpus --version v0` | `docs/cards/corpus_card_v0.md` |

`ingest decisions --pages-from <version>` re-parses another version's saved decision pages with the current code, without contacting any site. It reads `data/scrape_log_<version>.csv` and copies it byte for byte to the new version's `data/scrape_log_<new>.csv`, so the new version lists the same pages and its card reads the same log. It refuses when the source log is missing, when the new version already has a scrape log, or when both versions are the same. A version made this way is never crawled into: `scrape decisions` refuses it, because it has no listing snapshot of its own. Use it to apply parser fixes to an existing corpus (v0b → v0c, 2026-11-05). `ingest statutes` and `ingest links` need no option, because they already read only shared or same-version files.

`index build` with `--part all` (the default) builds each part that is missing. BM25 builds anywhere. Dense builds only with a CUDA GPU and the `dense` extra; otherwise it is skipped with a note. An existing part is never rebuilt: `all` skips it, and naming it with `--part` is an error. So is `--part dense` without a GPU. The dense part reads `index.embedder` from `--config` (default `configs/base.yaml`).

**Questions**

| Step | Command | Writes |
| --- | --- | --- |
| P2.1 | `lexroute questions plan --version v0 --corpus v0c --n 50 --books IV,III,II --writers glm-5.2,minimax-m3` | `data/generation_plan_v0.csv`, `data/questions_v0.jsonl` with the spec fields (writers alternate within level × band × Code book, seed 2026). Prints the counts per level, band, book, writer, type and persona, the pool sizes and any shortfall, the L3 seeds' segmentation, each out-of-scope topic's top 5 BM25 hits, and both files' SHA-256 |
| P2.1 | `lexroute questions plan --version v0d --corpus v0c --n 20 --books IV,III,II --writers glm-5.2 --after v0b --prompts v2` | The M0 rerun (P2.4a; *Every tunable number*, M0 rerun): the same two files for `v0d`. `--after vA` reads version A's seed file (and its plan file, if there, for the primary articles as first drawn, before any relabel), draws no primary article it used, prefers L3 decisions it did not use, and numbers the new seeds after its highest seed ID (still in a shuffled order). `--n 20` uses the rerun grid and `--n 50` the M0 grid; at M0 scale any other `--n` is refused. One key in `--writers` gives every seed that writer. `--prompts v1\|v2\|v3` (default `v1`) sets `provenance.prompts`; with `v2` or `v3` the L3 pool leaves out quoting passages, and the summary prints the pairs removed per book. New versions use `v3` |
| P2.1 | `lexroute questions reassign --from v0 --to v0b --writer glm-5.2` | `data/generation_plan_v0b.csv`, `data/questions_v0b.jsonl`, `data/qgen_calls_v0b.jsonl`: version `v0b` with one writer, made from `v0` without changing it (*The generation loop*, *A new version with one writer*). Prints how many seeds were kept and how many are to be written again, the call-log lines copied, and the three files' SHA-256. `--dry-run` prints the counts and writes nothing |
| P2.2 | `lexroute questions stage-a --version v0 [--backend api\|stub] [--limit N] [--writer KEY]` | `stage_a` fields; `data/qgen_calls_v0.jsonl`. `--backend stub` rehearses with the stub writers (no network); `--limit N` does at most N seeds, and a rerun resumes. `--writer KEY` does only that writer's seeds (`spec.writer`), counts `--limit` within them, and builds only that writer's backend, so the other writer's key is not needed; it prints how many seeds were left for the other writer (`not run: minimax-m3 27 (another --writer)`). A key that is not one of the seeds' writers is refused. Without it, both writers (decided 2026-11-07, so GLM's seeds can run while MiniMax's route is not paid). Progress per seed as in *Tooling*, Screen output; a seed's line says `saved` only after it is saved |
| P2.3 | `lexroute questions stage-b --version v0 [--backend api\|stub] [--limit N] [--writer KEY]` | `questions` fields. `--writer` and the progress lines as in `stage-a` |
| P2.4 | `lexroute questions check --version v0 [--checker other\|all\|own] [--changed-only] [--backend api\|stub] [--limit N]` | `checks` fields, `docs/cards/check_report_v0.md`. Needs bge-m3 for the near-duplicate check, so it runs on Colab. `--checker own` for a version with one writer (`v0b`) |
| P2.4a | `lexroute questions report --version v0 --by writer` | `docs/cards/writer_check_v0.md`: each bar, each writer's value, the decision the rule gives |
| P2.4a | `lexroute questions words --version v0 [--n 50] [--score FILE]` | `data/cs_words_v0.csv` for the code-switch hand check (*Code-switch ratio*, The hand check); `--score` prints the agreement of a hand-tagged copy and writes nothing |
| P2.4–P2.9 | `lexroute sheet push --version v0 [--tab questions\|review\|rate] [--raters CN,LC,EE]` / `lexroute sheet pull --version v0 --tab review\|rate` | The sheet ↔ the JSONL (`--raters` with `--tab rate`) |
| P2.5 | `lexroute questions carry --from v0 --to v1` | carries each M0 seed whose gold units are byte-identical in v1 into `questions_v1` (split `train`), and lists the dropped ones with the reason |
| P2.5 | `lexroute questions split --version v1` | `split` field |
| P2.6 | People review in the sheet, then `lexroute sheet pull` and `lexroute questions check --changed-only` | `review` fields |
| P2.7 | `lexroute questions seal --version v1` | `train_v1`, `dev_v1`, `test_v1`, `questions_card_v1.md`, the test hash |

**Runs, pilots and router**

| Step | Command | Writes |
| --- | --- | --- |
| P3.9, M0.1, P5.1, P6.3 | `lexroute run --config configs/c2.yaml [--config …] --split m0 --step P3.9 [--overlay configs/m0.yaml [--overlay …]] [--model <key>] [--backend vllm\|api\|stub] [--limit N] [--resume RUN_ID] [--sample-seeds 0.25]` | `runs/<run_id>.jsonl`, a registry row per config. `--model` picks the generator (each condition runs with all three); `--sample-seeds` runs a stratified share of seeds (the P6.3 rerun; refused until then) |
| P4.1–P4.5 | `lexroute pilot embedder` / `retrieval` / `generator` / `judge` / `relevance` / `abstain --split dev` | Sections of `pilot_report.md`, each ending with the decision its rule gives |
| P4.6 | `lexroute freeze --out configs/frozen_v1.yaml` | The frozen config |
| P5.2 | `lexroute router labels --runs <run_ids>` (one generator's three train runs) | `silver_labels_<model>_v1.csv` |
| P5.3 | `lexroute router train --model <key> --features complexity` (C6), then `--features complexity,language` (C7) | `router_c6_<model>_v1`, `router_c7_<model>_v1`, the CV table |
| P5.4 | `lexroute router tune-tau --model <key> --split dev` | τ per generator, written into `c6.yaml` and `c7.yaml` |
| P6.2 | `lexroute validity --split dev` | `validity_report.md` |
| P6.4 | `lexroute check-runs --split test` | The run-check section |
| Demo (no step) | `lexroute demo [--config configs/c5.yaml [--config …]] [--overlay configs/m0.yaml] [--model <key>] [--backend vllm\|api\|stub] [--question "…" [--question …]] [--web [--port 8000] [--samples data/demo_samples_<version>.jsonl]]` | Nothing: screen only, or a web page with `--web` |
| Demo (no step) | `lexroute sample demo --version <v> --step <step> [--per-cell 2] [--conditions C1,C5] [--model <key>]` | `data/demo_samples_<v>.jsonl`: the demo's built-in samples (added 2026-11-29) |

`run` (decided 2026-11-13, P3.8):

- **Several configs, one model load.** `--config` may be given more than once; each config is its own run, with its own run ID, registry row and log, in the order given. The generator loads once for the command, so the six smoke-run conditions don't load a 31B model six times.
- **`--overlay`** merges a data file over each config: it may set only `corpus_version`, `questions_version` and `index`, and is part of the config hash. `configs/m0.yaml` holds the M0-scale versions (corpus `v0c`, questions `v0b`, `index/bm25_v0c`, `index/dense_v0c`). A condition file still decides everything else. `--overlay` may be given more than once (decided 2026-11-13, M0.1): every `--config` then runs once per overlay, all configs with the first overlay and then with the next, in the same model load, each its own run. `configs/m0d.yaml` is `m0.yaml` with questions `v0d`, so M0.1 covers both M0 question versions (`v0b`'s 39 PASS seeds and `v0d`'s accepted ones; seed IDs don't overlap).
- **`--step`** (required) is the registry row's step, e.g. `P3.9` or `M0.1`.
- **The questions** are the seeds of `--split` whose `checks.status` is `PASS`, out-of-scope seeds included, in seed-ID order, English then Filipino. `--limit N` keeps the first N questions in that order (the P3.9 smoke run uses 10). The `test` split is refused until P6, since it is sealed.
- **The data must agree:** the BM25 and dense indexes must both name the config's `corpus_version`, and the dense index's embedder must be `index.embedder`; otherwise nothing is registered.
- **A rerun is its own command** (decided 2026-11-13, M0.1 step 2): the C2 rerun that measures run-to-run flips is a separate `run`, so the model loads afresh. Within one load, greedy answers repeat character for character (RS-11, C5 against the fixed routes), so a rerun inside the same load would always show no flips; across loads they can differ (Evidence, *vLLM context length*).
- **`--resume RUN_ID`** continues a registered run with its ID and log; the config's hash must match the registry row's, and the run's manifest must still hold: the same code commit, prompt texts, model entry and data files (*Run manifest*; added 2026-11-15, so one log never mixes two versions of the code or of the questions). It takes one `--config` and at most one `--overlay` (the run's own). Questions whose latest log line has no error are skipped; failed ones are run again.
- **A run that is stopped** by hand, or by an error outside one question, is marked `failed` (not every question has a line), so its row never stays `running` for good; `--resume` continues it. Only a process killed outright leaves `running` (changed 2026-11-15).
- **One session at a time on a Drive folder** (added 2026-11-15). The registry is one file and Drive shows another session's writes late, so two Colab sessions on the same folder can pick the same run ID or drop each other's rows. Runs are started one session at a time. As a net, a new run refuses to start when the log file of the ID it would take already exists without a registry row.
- **`--backend`** overrides `generator.backend`; a stub run says `backend stub` in the row's notes, so a rehearsal is never mistaken for a model run.
- **At the end of each run** it prints (screen only) the numbers P3.9 records: answers cut off at the cap, abstentions, seconds per question (mean and max), model calls, and tokens in, out and thinking.
- **Each question:** the query features (not for C0); the route (C0 none; C1 R1's code in dense-only mode, logged `none`; C2–C4 fixed; C5 the rule router); the route's lists; context assembly; the answer. A question that fails (a bad reply after retries, a search error) gets a line with `error` and the run goes on; the row is `done` when every question has a line without an error, `failed` otherwise.
- **Registry row:** `code_tag` is the exact git tag of the commit if there is one, else the commit; `index_version` is the indexes' version (`none` for C0); `generator_version` is `revision`, or the weights' commit as loaded, or `unpinned`; `hardware` is the GPU name, or `cpu` for a stub run.

`demo` (decided 2026-11-14: the live proof-of-concept demo):

- **What it is.** The panel types a question and sees each stage as it happens. It calls `Pipeline.answer` (`pipeline.py`), the same code `run` uses, with a condition file and an overlay, so the demo shows exactly what the runs measured. The model and the indexes load once; then each question is answered in turn.
- **Questions** come from `--question` (repeatable; the command answers them and ends), or, without it, from the keyboard: a `Question:` prompt, one question per line, until an empty line, `quit` or end of input. Colab's `!lexroute demo` shows an input box for the prompt.
  A blank line comes before each answer and before the closing `Demo ended after N questions.`
- **Defaults:** `--config configs/c5.yaml` (the rule router: the adaptive system as built), `--overlay configs/m0.yaml`, the generator in the config (`--model` overrides it). `--config` may be given more than once (e.g. `c1` and `c5`): each question is answered under each config in that order, with one model load.
- **Language** of the question is `features.detect_lang` (English or Filipino); it picks the abstention reply's language. No question ID is read; each question gets `demo-<n>` for the sampling seed.
- **It writes nothing.** No registry row, no run log, no data file: a demo answer is never thesis data. It reads no questions file, so it cannot touch the sealed test split.
- **A failed question** (a bad reply after retries, a search error) prints `failed: <why>` and the demo goes on to the next question.
- **The screen, per question and config** (plain text, so it reads the same in Colab and PowerShell):

```
== C5 · gemma-4-31b ==================================================
Question   Pwede bang paalisin ng may-ari ang umuupa kung hindi pa tapos ang kontrata?
Language   Filipino · code-switch ratio 0.12 · 14 words · 1 connective (kung) · type permission (pwede)
Router     R2 · mostly Tagalog: ratio 0.12
Searched   rewrite: lessor eject lessee before expiry of lease period
           (generated search text: a search aid only; the answer never sees it)
Found      4 lists (bm25, dense, rewrite_bm25, rewrite_dense); top 5 after fusion:
           1  CC-1673      statute   Art. 1673. The lessor may judicially eject the…
              found by bm25 #2, dense #1
           2  …
Context    3 statutes, 2 decision passages · evidence 0.71
Answer     (14.2 s)
           …the answer, wrapped and indented…
Citations  CC-1673 in context · GR-000001 NOT in context
Cost       2 LLM calls · 4 searches · router 3 ms · total 15.8 s
```

  C0 shows `Router     none · closed book: no search` and no Searched, Found or Context lines; C1 shows `R1 · conventional RAG: dense on the question`. An abstention shows `Context    … · evidence 0.08: below the threshold, so it abstains (no model call)`. The Found line lists the top 5 fused units, each with the first 50 characters of its text and, on the line below, its rank in each list that found it.
- **`--web`** (decided 2026-11-14, user: the demo is shown as a web page). Instead of reading questions from the keyboard, the command serves one page on `127.0.0.1:<port>` (default 8000) with Python's own web server, and answers each question typed there. Same `Demo`, same model load, same rules: it writes nothing and reads no questions file. The page is a research assistant (decided 2026-11-19, user: "redo the interface of the demo, start from scratch"; direction D, the clean standard, chosen from four sketches; it replaces the chat of 2026-11-14): a top bar (the name, what is running, *New chat*); on wide screens a list of this session's questions on the left, each with its route per condition, that jumps to the question and marks the one in view; the questions, one section each, newest last; and a question box at the bottom (Enter sends, Shift+Enter is a new line). An empty page explains the three routes and the router's rules in one line each and shows the six example questions of RS-14 as buttons. Each question is a heading, with the language read under it (the code-switch ratio, words and connectives). Each condition's reply shows the three routes with the chosen one filled (`R1`/`R2`/`R3`; C0 shows *No search (closed book)*), its name and the reason as a plain sentence ("because the question is mostly Tagalog (ratio 0.00)"; C0 and C1: "this condition has no router"); then the steps, always shown: what it searched with (the generated text, marked as a search aid, or the question as written), *Gave the model N articles and M decision passages* with the evidence score (or the abstention), and the time with the number of model calls; then the answer with each citation marked as given to the model or not, and one line counting them; beside it (under it on a narrow screen) the top 5 sources the search found, each marked when the answer cites it, with the lists that found it; and *All numbers*, closed until clicked (question type, the router's exact reason, lists searched, evidence, model calls, searches, router time, total time). A citation that is among the top 5 links to it. Only the routes have colour (R1 navy, R2 gold, R3 teal), plus red for a citation not given to the model. While a question is answered its section shows the seconds so far. A line under the box says each question is answered on its own: the page keeps no memory between questions. Everything the model writes is shown as text, never as HTML. With more than one `--config`, each condition gets its own column in every question's section. Questions are answered one at a time; a question sent while another is being answered waits. A failed question shows its error on the page. `GET /` is the page, `POST /ask` takes `{"question": "…"}` and returns the stages as JSON, `GET /health` returns `{"ready": true, "conditions": […], "model": "…", "corpus": "…"}`. On Colab the page is opened through Colab's own port link (`google.colab.output.serve_kernel_port_as_window`), so there is no public address; the notebook starts `lexroute demo --web` in the background and opens the link in a second cell (an approved exception to the one-command notebook rule, for `colab_demo` only).

**Built-in samples** (decided 2026-11-29, user: the defence shows every metric on built-in samples, and the panel may also type a question or a follow-up). The demo runs one model on one GPU (an H100 80 GB); the judge is not loaded beside it.

1. **The file.** `lexroute sample demo` writes `data/demo_samples_<version>.jsonl` once (never overwritten), from scored runs only. It reads the registry rows of `--step` (as in *The M0.2 readings*, item 1), their run logs, and the score files of that version: `retrieval_<v>.csv`, `citations_<v>.csv`, `cost_<v>.csv`, `answers_<v>.csv` and the judge's call log `judge_calls_<v>.jsonl` (each point's verdict). It refuses when any of these is missing, and it reads seeds with `io.read_unsealed_seeds`. It checks each answer's citations again against this machine's corpus, and refuses when the counts differ from `citations_<v>.csv` (a score file made from another corpus). When a condition has a rerun in the step, its first run is used. A test-split run has score files only after P7 (*Score files*), so test answers can be samples only after P7.
2. **The draw, not a pick.** The pool is every in-scope seed whose English and Filipino answers have a judge grade under every `--conditions` condition (default C1 and C5) for one generator. The cells are C5's route (R1, R2, R3) × the language of the question C5 answered. Take `--per-cell` seeds per cell (default 2; 12 at most). Within each cell, sort the pool by question version and seed ID, shuffle it with the project seed (2026) and take the first. One generator is used: `--model`, or by default the one with the most judged seeds. A cell with too few seeds is filled as far as it goes, and the command says so. Whatever each sample's grade is, it is kept. The file records the rule and the seed, and the page shows the rule, so nobody can say the samples were chosen to look good.
3. **A line per sample and condition** (C5's line last):
   - who and what: `sample` (`S01`…), `question_id`, `seed_id`, `questions_version`, `lang`, `level`, `route` (C5's), `question` (as the run logged it), `condition`, `run_id`, `generator`, `index_version`, `code_tag`;
   - how it was drawn: `draw` (the rule in words) and `draw_seed`;
   - `log`: the run log line as logged;
   - `stages`: the page's stages, rebuilt from the log line by `demo_samples.rebuild`. The lists are as logged, fused as the run fused them, and the context units are as logged, so a stored answer looks exactly like a live one;
   - `scores`: `recall_at_5`, `recall_at_10`, `citations` (`id`, `exists`, `in_context` each), `points` (the seed's answer points, no source IDs), `points_verdicts` (the judge's, in point order), `legally_wrong`, `correct_judge`, `correct_human`, `tokens_in`, `tokens_out` (thinking included).

   `correct_human` comes from `answers_<v>.csv`, or else from the settled copy through the key (as `report m0` reads them), so it is filled only where the grading files are: the laptop. It is null for an answer outside the dry run's 40.
4. **On the page** (`--web --samples <file>`): the empty page shows the samples as buttons (`S01 · R2 · Filipino`) above RS-14's six examples. A sample opens at once, from the file, in the same layout as a live answer, headed *Stored result · run <run_id>*. It adds a **Scores** box under each condition's answer:
   - Recall@5 and @10;
   - every citation's checks;
   - the answer points, each with the judge's verdict;
   - *legally wrong*: yes or no;
   - the judge's grade (correct or not);
   - the people's grade, where there is one.
5. **Run again live.** A button under a stored result answers the same question again, live, with the loaded model, and shows the new answer as a new section below the stored one. At the top of each condition's answer, one line: *Same as the stored answer*, or *Differs from character N* (`first_difference`, as in *The M0.2 readings*, item 7). The Scores box stays with the stored answer, marked *graded on the stored answer*. Greedy decoding usually repeats itself, but not always (M0.1: Gemma repeated 114 of 116 answers within one load), so the page reports what happened instead of promising a match. The button appears only when the loaded condition, generator and `index_version` match the sample's run. Otherwise it is replaced by one line saying which of them differs.
6. **A typed question or follow-up** is answered live, as before: route and reason, sources, answer, each citation's checks, any abstention, time, model calls and tokens. Its Scores box shows the citation checks and, in place of the rest: *No answer key: recall and the grade need a checked answer key, which only the study's questions have.* No grade is invented for it. Each question is still answered on its own, as the line under the box says: a follow-up is a new question.
7. **It still writes nothing.** The samples file is read, never written, by `demo`; a live answer is not thesis data. `POST /ask` takes an optional `"sample": "S01"` to re-run a sample: it asks the sample's question with the language and question ID its run used, and each condition's reply gets `compare` (`{"same": true}`, `{"same": false, "from": N}` or `{"why": "…"}`). `GET /samples` returns the rule and every sample with its stored stages, `scores`, `stored` (run ID, code tag) and `rerun` (null, or why it can't be asked again here). `GET /health` adds `"samples": N`. A citation in any answer's stages also says whether it `exists` in the loaded corpus (null when no corpus is loaded, as for C0). `--samples` needs `--web`; the Colab notebook takes it as `SAMPLES`.

**Scoring and analysis**

| Step | Command | Writes |
| --- | --- | --- |
| P7.1 | `lexroute pool --split test` | `pools_v1.jsonl`, the sheet's `pooling` tab |
| P7.3, M0.2 | `lexroute score retrieval [--version v1] [--runs <run_ids> \| --step <step>]` | `scores/retrieval_v1.csv` (M0.2: `--version m0 --step M0.1`, `scores/retrieval_m0.csv`) |
| P7.4, M0.2 | `lexroute score citations [--version v1] [--runs <run_ids> \| --step <step>]` | `scores/citations_v1.csv` (M0.2: `scores/citations_m0.csv`) |
| M0.2 | `lexroute report m0 [--version m0] [--step M0.1]` | `scores/m0_readings_m0.md`: the M0.2 readings (*The M0.2 readings*) |
| M0.2 | `lexroute sample grading --split m0 --version m0 [--step M0.1] [--seeds 10] [--conditions C1,C5]` | `data/grading_m0.csv` (the blind sheet) and `data/grading_m0_key.csv` (the private key): *The M0 judge dry run* (added 2026-11-23) |
| P7.5 | `lexroute sample grading --frac 0.10` | The sheet's `grading` tab, a private key file (10% of test seeds, as in *Every tunable number*; the command's default read 0.15 until 2026-11-15) |
| M0.2 | `lexroute score answers --version m0 [--step M0.1] [--judge muse-glimmer-30b] [--backend vllm\|stub] [--batch 64] [--limit N]` | `scores/answers_m0.csv` and the call log `scores/judge_calls_m0.jsonl` (*Judge scoring at M0*, added 2026-11-23) |
| P7.6 | `lexroute score answers` | `scores/answers_v1.csv`, `judge_agreement_v1.md` |
| P7.7 | `lexroute score language`, `score abstention`, `score cost` | The matching score files |
| M0.2 | `lexroute score cost [--version m0] [--runs <run_ids> \| --step M0.1]` | `scores/cost_m0.csv` (built 2026-11-22; same run choice as `score retrieval`) |
| P7.8 | `lexroute oracle` | C8 rows in every score file |
| P8.1–P8.6 | `lexroute analyze main`, `router`, `gap`, `codeswitch`, `robustness`, `errors` | `tables/`, `figures/` |
| Any table | `lexroute reproduce --table <n>` | Rescores from the raw logs and compares |

`score retrieval` and `score citations` (decided 2026-11-13, built for the M0 code gate):

- **Which runs:** `--runs` (comma-separated run IDs); or `--step` (added 2026-11-22, M0.2), every such row below whose `step` is that step (`--step M0.1` takes the M0 run and its reruns and leaves out the load check, RS-11 and RS-12 part 1); `--runs` and `--step` together are refused. By default every registry row with status `done` whose split is not `test` (the test split's runs are scored at P7, when the seal allows it), leaving out the P0.3 dummy row (`notes: dummy`) and stub rehearsals (`notes` starting `backend stub`), which are scored only when named. Each run's log is read as its latest line per question; a run whose latest line for any question has an error is refused, since it is not `done`.
- **The seeds** come from the row's `questions_version`: `level` from `spec.level`, `cs_band` from the Filipino question (blank for English), gold from `gold.statutes`. Out-of-scope seeds have no gold, so their metrics are blank (*Retrieval metrics*).
- **Retrieval** is rescored from the logged lists (RRF with the fixed constant 60, each list at the width the run fused it, *Retrieval metrics* item 1, so the ranking is the one the run fused). C0 retrieves nothing and gets no rows.
- **Seeds are read with the test rows withheld** (`io.read_unsealed_seeds`; added 2026-11-15): the unsplit `questions_vN.jsonl` also holds the test seeds, so every reader outside question generation loads it this way, and a test in CI fails if a new module reads seeds directly.
- **Citations** use the row's `corpus_version` for existence and validity; `n_supported` and `precision` stay blank until the support check (P7.4).
- **Cost** (`score cost`, added 2026-11-22, M0.2): one row per run per question, C0 included, from the log line alone. `tokens_in` and `tokens_out` are summed over every entry of `llm_calls`, retried calls included; `tokens_out` counts each call's `tokens_out + tokens_thinking`, the output a provider bills (every M0 run has 0 thinking tokens). `llm_calls` is the number of entries; `retrieval_ops`, `router_ms` and `total_ms` are the line's. `gpu_seconds` = `total_ms` ÷ 1000: one question at a time on one GPU, so the question's wall time is its GPU time. `pesos` stays blank until M0.3 sets a rate per GPU hour.
- Like every command that writes data, each refuses to write over an existing version's file.
- `run` writes `overlay <file>` in the row's `notes` when an overlay was used, so a score can be traced to the data versions.

### The M0 judge dry run (`eval/grading.py`; M0.2 step 2, added 2026-11-23)

Two members grade the same 40 answers with the rubric, blind to condition and generator, so the P4.4 machinery is tried on real answers (Runbook M0.2 step 2). Decided by the user, 2026-11-23.

1. **The sample** (`sample grading --split m0`): the M0 run's main runs (as in *The M0.2 readings*, item 1). The pool is every in-scope seed of the main runs' question versions that has both questions answered under every `--conditions` condition by every generator. Draw `--seeds` seeds (default 10) by level, a third each with the remainder going to L1 first (10 → L1 4, L2 3, L3 3): within each level, the pool sorted by question version and seed ID, shuffled with the project seed (2026), the first ones taken. The chosen seeds, in level order then draw order, are given the generators in turn, in the order they first ran (10 → SEA-LION 4, Gemma 3, Qwen 3). Each seed gives its English and Filipino answers under each condition (default C1 and C5): 40 answers.
2. **The rubric and reference** at M0 are the seed's Stage A answer points (there is no P2.9 reference at M0): `reference` lists them numbered (`1. … 2. …`), and `point_1` … `point_4` hold them one per column, **without** their source IDs (as `check_v2`: a grader judges meaning, not whether an ID was cited). A seed with more than 4 points is refused.
3. **The sheet** `data/grading_<version>.csv`, shuffled with the project seed, columns: `answer_id` (6 random hex characters, unique), `question` (the text the run logged), `answer`, `reference`, `point_1`–`point_4`, `grade_1`–`grade_4` (empty; `covered`, `partial` or `missing` for each point that has text), `legally_wrong` (empty; `yes` or `no`), `minutes` (empty; minutes spent on this answer), `grader`, `notes`. Nothing in it names a condition, a generator, a run or a seed. **The key** `data/grading_<version>_key.csv`: `answer_id`, `run_id`, `question_id`, `seed_id`, `questions_version`, `lang`, `condition`, `generator`, `level`, `n_points`. Only the pipeline lead opens it. Neither file is ever overwritten. `--split` other than `m0` keeps P7.5's form (not built yet).
4. **Grading** (review guide RG-06): each member fills their own copy, saved as `data/grading_<version>_<initials>.csv` (lower-case letters). An answer is **correct** when every point is `covered` and `legally_wrong` is `no` (*Judge* prompt). Where the two members' correct/incorrect differ, they settle it together and save a full copy with the agreed grades as `data/grading_<version>_settled.csv`; a third member decides what they cannot agree on.
5. **The read-back** (`report m0`, *The M0.2 readings* item 8).

### Judge scoring at M0 (`eval/judge.py`; M0.2 steps 2–3, added 2026-11-23)

The judge grades every M0 answer, so M0.2 step 3 (disagreement, flips, the gap) and the headroom and route-mix readings have grades, and its grades on the 40 dry-run answers are compared with the members' settled grade. Decided by the user, 2026-11-23.

1. **Which answers:** every log line of the step's runs (main runs and reruns, as in *The M0.2 readings* item 1), C0 included: 2,436 at M0. `--limit N` takes the first N in registry order (the timing sample; give it its own `--version`).
2. **The prompt** is `prompts/judge_v1.txt` (*Judge*), filled with the question as the run logged it, the answer, and the seed's Stage A answer points **without their source IDs**, as `RUBRIC POINTS` (`1. …`, one per line) and as `REFERENCE ANSWER` (the same points on one line, `1. … 2. …`): at M0 there is no reference answer (P2.9 is test only).
3. **A valid reply** is a JSON object with `points`, a list holding exactly one `{"n", "verdict"}` for each rubric point (`n` 1 to the number of points, `verdict` `covered`, `partial` or `missing`), and `legally_wrong` true or false. `points_covered` = the points `covered`; `correct_judge` = every point `covered` and `legally_wrong` false. A reply cut off at the cap is not valid. **Where the verdict is read** (changed 2026-12-02, user): Muse Glimmer writes its reasoning first, as plain text that can hold a JSON template ("We need format: {…}"), then `assistant to=user` and its answer. The verdict is read from the text after the **last** `to=user` (the first JSON object there); a reply without that marker gives its **last** valid verdict. Before, the first JSON object in the reply was read: on the RS-17 timing sample (2026-12-02) that was the template, so 33 of 64 answers were left out after three tries and 5 of the 31 recorded verdicts were the template's, not Muse's; read the new way, all 145 replies were valid.
4. **Decoding and reasoning:** the judge entry's model-card `sampling` values with a seed fixed per answer (from the run ID and question ID), and its `system_prompt`, the system message the model card asks for, sent ahead of `judge_v1` as a separate message (`SYSTEM:` … `USER:`, *Answer contract*, Messages); both are copied into `configs/models.yaml` with the date read. Muse Glimmer 30B (card read 2026-11-23): temperature 1.0, top_p 0.95, top_k 64, and `Reasoning strength: high` (the card's levels are low, medium, high and xhigh, set by that line, with high or xhigh recommended for complex problem solving; high was fixed before any data, user, 2026-11-23). The system message is part of every logged prompt and its SHA-256, so a run never resumes at another level. `score answers` refuses a judge entry with no `sampling`. Output cap: the entry's `max_output_tokens`, 4,096 for Muse Glimmer 30B (*default*; confirmed by the timing sample), since reasoning comes before the JSON.
5. **Batches:** answers are judged `--batch` at a time (default 64) in one vLLM call; a batch's invalid replies are retried twice more as a batch (each retry samples with a new seed, like a helper retry). An answer still invalid after its third try is left out of the score file and listed, and the run goes on. Calls are not timed one by one: each call's `latency_ms` is its batch's wall time ÷ the batch's size.
6. **The call log** `scores/judge_calls_<version>.jsonl` gets one line per call, written after each batch: `run_id`, `question_id`, `try`, `model`, `prompt_version`, `prompt_sha256`, `prompt`, `reply`, `tokens_in`, `tokens_out`, `tokens_thinking`, `latency_ms`, `finish_reason`, `verdict` (the reply as read, or null), `final` (true on the call that settles the answer). Running the command again resumes: answers with a `final` line are skipped. It refuses to resume when the judge model or the prompt's SHA-256 differs from the log's.
7. **The score file** `scores/answers_<version>.csv` (*Score files*) is written once every answer has a `final` line, and never overwritten: `correct_human` holds the settled grade for the 40 dry-run answers when `data/grading_<version>_key.csv` and `data/grading_<version>_settled.csv` are on the machine that scores, and is blank elsewhere. At M0 the judge runs on a rented cloud machine, which gets no grading file (ETHICS.md, *Cloud GPU providers*: no reviewer's data goes onto a machine), so `correct_human` is blank there and the comparison is made on the laptop by `report m0` (item 9 of *The M0.2 readings*), which joins the judge's grades to the settled copy through the key; `faithfulness` and `relevance` stay blank at M0 (RAGAs, P7.6).
8. **On screen** at the end: answers graded and left out (with their IDs), model calls, mean tokens in, out and thinking per call, and wall seconds per answer, the number the GPU-hours estimate uses.

`configs/models.yaml` entries may carry `system_prompt` (a system message the model card asks for; added 2026-11-23). Only the judge sends it; no answering model has one, so their calls are unchanged.

### The M0.2 readings (`eval/readings.py`; M0.2, added 2026-11-22)

`lexroute report m0` reads the registry, the M0.1 logs and the score files of one `--version` (default `m0`), and writes `scores/m0_readings_<version>.md`, printing the same text. It is a report rebuilt from those files, not data: it is written again each time it runs, and each section appears once its score file exists (the retrieval reading needs `scores/retrieval_<version>.csv`; later sections are added as M0.2's pieces are built).

1. **The runs:** registry rows with status `done`, split `m0` and `step` equal to `--step` (default `M0.1`), leaving out the dummy row and stub rehearsals. A **main run** is the first such row, in registry order, for each condition, generator and `questions_version`; any later row for the same three is a **rerun** (the C2 reruns of part 3). Readings use main runs only; reruns are used for the run-to-run flips (step 3).
2. **Retrieval reading** (from `retrieval_<version>.csv`, main runs, in-scope questions only, i.e. rows with a Recall value):
   - Recall@5 and Recall@10 of gold statutes under C1 and C2, by language (EN, FIL) and level (L1, L2, L3, and all), as the mean over questions, one column pair per generator, with n.
   - Recall@5 over all in-scope questions for every condition C1–C5, by generator.
   - **The identity check:** C1 and C2 search with the question as written, so their scores must be the same for every generator, question by question. The report prints, for C1 and for C2, how many questions have the same Recall@5, Recall@10, nDCG@10 and MRR under all three generators, and names any that differ.
3. **The "sources do not cover it" share** (from the main runs' logs): per condition and generator, the share of in-scope answers whose text starts with `INSUFFICIENT:` (after leading spaces), and, beside it, how many out-of-scope answers do.
4. **Cost reading** (from `cost_<version>.csv`, added 2026-11-22): per generator and condition, over **every** question of its main runs (out-of-scope included: the system pays for each question it is asked), the mean per question of seconds (`total_ms` ÷ 1000), model calls, retrieval operations, tokens in and tokens out. For C2, C3 and C4 each mean is also given as a **ratio of means** to C2's (H2's cost unit is mean seconds per question; a mean of per-question ratios would weight the questions that are short under C2). Beside it, per generator, C2's mean seconds in its main runs and in its reruns, pooled over question versions, to show how much timing moves between two identical runs. The means are the same numbers the end-of-run summary line prints, pooled over the two question versions by their question counts.
5. **The rule router** (from the C5 main runs' logs, added 2026-11-22): for each generator, C5's routes counted as R1 / R2 / R3 by the question's language, Filipino split by its seed's `cs_band` (English has no band), then by level; whether all generators chose the same route for every question (the rule reads only the question, so they must); why each R3 was chosen (2 or more connectives only, 30 or more words only, or both); the rule applied again to each line's logged `features`, which must give the logged route for every question; and how many Filipino questions the router read as English (`features.lang` `en`), which sends them past rule 2.
6. **Do answers repeat within one load** (from the logs, added 2026-11-22): each C5 main-run answer against the answer of the fixed-route main run of the same generator and question version that took the same route (R1 → C2, R2 → C3, R3 → C4), which ran in the same model load. Two answers are the same when their texts are identical, character for character. Per generator: how many are identical, and for each that is not, its route and the first character where the texts differ; for an R1 answer, also whether it is identical to C2's rerun (a fresh load).
7. **Decoding (MS4)** (from the main runs' logs, every condition, C0 included; added 2026-11-22; closes *Pilot decision rules* 2 at M0.1): an answer **loops** when some span of 20 consecutive words occurs 3 or more times in it without overlapping; words are the answer text split on white space, compared as written (case and punctuation kept; a stand-in for the rule's 20 tokens, decided by the user, since counting a model's tokens needs its tokenizer). An answer **hit the cap** when its `answer` call ended with `finish_reason` `length`. Per generator: answers, loops, cap hits, and the share that did either; up to 5 looping answers, each with its repeated span and count, to read by eye; the decision: `every generator ≤ 2%: keep temperature 0 (greedy)`, or `<generators> over 2%: switch to each model card's sampling settings with a fixed seed per question, and rerun (MS4)`. Beside it, for information only, how many answers repeat a 10-word span 3 or more times; it decides nothing.
8. **Judge dry run: the members** (added 2026-11-23; from `data/grading_<version>_key.csv` and the members' copies, *The M0 judge dry run*): a copy whose grades are not filled in or not valid (a grade outside `covered` / `partial` / `missing` for a point with text, `legally_wrong` other than `yes` / `no`, `minutes` not a number above 0, an `answer_id` not in the key) is refused with the first problems listed. Per member: answers graded, the share correct, the mean minutes per answer. Per pair of members: the share of answers on which they agree on correct/incorrect, and Cohen's κ, overall, on English and on Filipino, each with a bootstrap 95% interval that draws seeds (10,000 resamples, the project seed; resamples where κ is undefined are left out of the interval, and the count left out is printed); the answer IDs they disagree on, to settle; and how many more answers differ in some point grade while agreeing on correct. With the settled copy: whether it settles every disagreement, and its share correct. Muse's κ against the settled grade is added with the judge (P7.6 at M0 scale).
9. **Judge dry run: the judge** (added 2026-11-23; from `scores/answers_<version>.csv`, the key and the settled copy): on the 40 dry-run answers, the judge's share correct, and Cohen's κ between the judge and the settled grade, overall, on English and on Filipino, with the seed bootstrap of item 8; beside them the P4.4 bars (κ ≥ 0.70 overall, ≥ 0.60 on Filipino, Filipino ≥ English − 0.10), read here as a first look, not as the P4.4 decision.

Shares are printed with their count (`31% (36/116)`). Means are rounded to two decimals (seconds to one, tokens to whole numbers).

## Code acceptance checklist

Formerly the *M0 acceptance checklist*. The code is ready for the M0-scale real runs (the M0 questions, the P3.9 smoke run, then the M0 run) when every box below is ticked. Build in this order. Each block is a sensible size for one coding session, and each ends with CI green.

**Session 1: skeleton** (P0.1–P0.3)

- [ ] `uv sync` installs everything, and `lexroute --help` lists every subcommand in *Commands by runbook step*. Unbuilt commands exit with "not implemented yet".
- [ ] CI runs ruff and pytest on every push, and passes.
- [ ] `schemas.py` defines every record in the two schema sections, with a write-then-read test for each.
- [ ] Config loading merges `base.yaml` with a condition file and rejects unknown keys with a clear message.
- [ ] `lexroute registry init` works, and a dummy run writes a complete row.
- [ ] `llm/stub.py` returns fixed, valid JSON for every prompt name.

**Session 2: scoring and fusion first** (P3.5, P3.7)

- [ ] RRF, context assembly, budget and abstention, with hand-computed tests.
- [ ] Retrieval metrics, the citation checker and the stats helpers, with hand-computed tests.
- [ ] Coverage of 95% on `eval/` and `assemble.py`.

**Session 3: corpus** (P1)

- [ ] The statute parser, tested on saved copies of the source pages, with golden files (Art. 1673 whole; cross-references; first-pass validity flags).
- [ ] The decision scraper, with cache, rate limit and a robots.txt check, tested offline on 3 saved pages. Live scraping runs only when a person starts it.
- [ ] The segmenter (with fallback), the citation regex and the graph builder.
- [ ] A BM25 build on CPU. The dense build runs on Colab, and its test is marked `gpu`.

**Session 4: questions** (P2.1–P2.4, P2.6)

- [ ] `questions plan`, `stage-a`, `stage-b` and `check`, tested with the stub LLM.
- [ ] The code-switch counter, with the Filipino fixtures (*i-evict*, *magfile*, *nang/ng*, enclitics).
- [ ] A test proving no provision text ever reaches a Stage B prompt.
- [ ] `sheet push` and `sheet pull`, tested against a fake sheet client.
- [ ] A writer per seed (`questions plan --writers`), each seed's calls sent to its writer, and cross-checks (`check --checker other|all`), tested with two stub writers.
- [ ] A version with one writer: `questions reassign`, `check --checker own` and the one-writer writer report, tested with stub writers (added 2026-11-10).
- [ ] The hosted API backend for the writers, with the provider pinned and logged on every call (moved up from Session 5).
- [ ] `configs/models.yaml` and the family check, with a test that a clashing family stops a job before any call.
- [ ] M0-scale rating tabs (`rate_<initials>`, writer hidden, shuffled) and `questions report --by writer`.
- [ ] Prompt set `v2` (added 2026-11-12): `questions plan --after --prompts`, the rerun grid and the L3 quote filter; Stage A's `ask` and `key_facts` with the v2 reply checks; the v2 banned terms; Stage B v2 receiving the brief; the sheet's two new Stage A columns; the rerun's report decision. Tested with stub writers, including the provision-text test for set v2 and a set-v1 seed still built exactly as before.

**Session 5: runs** (P3.1–P3.4, P3.6, P3.8–P3.9, M0.1)

- [ ] Features, routes R1–R3, the rule router, and configs `c0.yaml`–`c5.yaml`.
- [ ] The generator wrapper, with vLLM, API and stub backends, the `thinking`, `decoding` and `aux_thinking` settings, and `tokens_thinking` in every log line.
- [ ] A test where a run is killed mid-way and resumes with nothing missing or duplicated.
- [ ] `lexroute run` end to end on the fixture corpus with the stub.
- [ ] `lexroute demo` on the fixture corpus with the stub (added 2026-11-14): each stage on screen for C0, C1 and C5, `--question` and keyboard input, a failed question doesn't stop it, and nothing is written.
- [ ] `lexroute sample demo` and `demo --web --samples` on fixtures with the stub (added 2026-11-29): the draw is the same every time and keeps every grade, a missing score file is refused, a stored sample shows every score, *Run again live* reports same or the first difference (and is withheld when the run doesn't match what is loaded), a typed question shows *No answer key*, and nothing is written.

**M0 code gate**

- [ ] **In CI**, on the fixture corpus with the stub LLM: `lexroute run` for C1–C5 writes schema-valid logs, and `score retrieval` and `score citations` produce their score files.
- [ ] **On Colab**, the same commands run on the real v0c corpus and the M0 questions with the three generators (the P3.9 smoke run at M0 scale).

**Not yet:** pilots (P4), learned routers (P5), judge scoring and PPI (P7.6) and analysis (P8). Their commands may stay as stubs until after the M0 code gate.

**Always left to people:** starting live scraping, choosing models, contacting reviewers, and anything that sends data outside the project.
