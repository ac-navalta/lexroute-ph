# LexRoute-PH: guidance for Claude Code

## What this project is

An undergraduate CS thesis (University of the Cordilleras). LexRoute-PH is an adaptive
retrieval-augmented generation (RAG) system for Philippine civil-law questions asked in
English or natural Filipino/Taglish, answered from English sources (the Civil Code, a few
special laws, and Supreme Court decisions). A router reads each question's complexity and
language, then picks one of three retrieval routes:

- R1 single-step hybrid (BM25 + bge-m3, fused with RRF)
- R2 cross-lingual bridge (rewrite into English legal terms, optional HyDE)
- R3 multi-step (up to 3 English sub-queries, plus article-decision citation links)

The study compares nine conditions (C0-C8) on a synthetic, human-checked bilingual question set.

## Where the truth lives

| File | What it is |
| --- | --- |
| `docs/Build-specs.md` | **The contract.** File layout, schemas, configs and defaults, prompt templates, algorithms, commands, code acceptance checklist |
| `docs/Runbook-M0.md` | The record of how the v0 corpus was built (no longer the live view) |
| `docs/Runbook-Full-scale.md` | The steps (IDs like P1.2) for the whole study, run first at M0 scale, then at full scale; the only live runbook |
| `docs/Runbook.md` | How to read the runbook, phase map, roles, rules |
| `docs/Testing.md` | Test levels, per-module tests, coverage targets, validity checks |
| `docs/Design.md` | Why the system is built this way |
| `docs/Evidence.md` | Decision log and references |
| `docs/PROGRESS.md` | Which acceptance-checklist items are done (you maintain this) |
| `docs/Risk-register.md` | Every open risk: owner, mitigation, next review, status (read it at every gate; add a dated line when a risk changes) |
| `docs/Repo-tour.md` | Every file in plain words; how GitHub, Drive and Colab fit (you keep it current) |
| `docs/Getting-started.md` | One-time setup for a team member without Claude Code |
| `docs/runsheets/` | `RS-NN` sheets: exact steps for each real run, for any team member |
| `docs/review-guides/` | `RG-NN` guides: checklists for human review jobs |

If code needs a name, field, file, command or metric that differs from `docs/Build-specs.md`,
stop and ask. The spec changes first, then the code.

## Hard rules

1. **No live network actions unless the user says so in this session:** no scraping real
   sites, no paid API calls, no model downloads. Build and test scrapers against saved HTML
   fixtures in `tests/fixtures/`.
2. **Data safety.** Never write into `data/raw/` except through the scrapers, never overwrite
   an existing data version, and never commit `data/`, `index/`, `runs/` (except
   `runs/registry.csv`), `.env` or any key.
3. **All LLM calls go through `src/lexroute/llm/`.** Tests use the stub backend. CI runs on
   CPU with no network; mark anything else `gpu` or `network`.
4. **The test split is sealed.** No code path may read `test_*` files for tuning, pilots or
   router training. Add guards that refuse it.
5. **No invented law.** Fixtures use clearly fake placeholders (e.g. `GR-000001`, short
   made-up article text marked as fake) unless the user supplies real text.
6. **Notebooks stay thin:** install the package at a git tag, then call one `lexroute` command.
7. **Stage B prompts never receive provision text.** Keep the test that proves it.

## Environment

- Python 3.11+, uv (commit `uv.lock`), ruff, pytest + pytest-cov, GitHub Actions.
- The user's laptop has a 4 GB GPU: no local LLM inference. Heavy runs happen on Colab
  (G4 RTX PRO 6000, sometimes an A100 fallback).
- Everyday commands: `uv sync`, `uv run pytest`, `uv run ruff check .`, `uv run lexroute --help`.

## How to work

1. At the start of a session, read `CLAUDE.md`, the relevant sections of
   `docs/Build-specs.md`, and `docs/PROGRESS.md`. Then propose a short plan and wait for a go.
2. Work in small commits. Each message starts with the runbook step ID, e.g.
   `P3.5: RRF fusion and budget`.
3. Write tests alongside code. `eval/` and `assemble.py` need 95% coverage, with
   hand-computed expected values.
4. For small internal choices the spec doesn't cover, pick the simplest option and mention it
   in the commit message. For anything that changes a schema, file name, command, prompt or
   metric, ask first.
5. Before finishing a session, make sure ruff and pytest pass, tick finished items in
   `docs/PROGRESS.md`, and summarize what was done, what's next, and any open questions.

## Working agreement (2026-11-05)

The user steers, decides and checks outputs; Claude builds. The user must understand every
result well enough to defend it to the panel.

1. **Brief before building.** Before a step, say in plain words what goes in, what comes out,
   the rule, and how a person would notice it's wrong, with a sample of the expected output.
   The user approves the expectation.
2. **Claude iterates on fixtures; the user does the real run.** Claude writes and tests code
   against saved pages and fake data. A run that produces real thesis data (a scrape, a data
   version, an index, question generation, a model run) is run by the user on their laptop or
   on Colab, from a run sheet: the exact commands, the expected time, the expected screen
   output and files, and things to check by eye. The user reports what they got. Claude runs
   it instead only when the user asks.
   - **Run sheets are written as we build, for the whole team.** Two of the three members
     don't use Claude Code. When a step that produces real data is built, save its run sheet
     in `docs/runsheets/` (format in `docs/runsheets/README.md`) in the same PR, before the
     real run. Test every command in it on fixtures first, and give the expected output as
     it will actually print.
   - **Every human check gets a review guide** in `docs/review-guides/`, with the known
     issues listed so reviewers don't re-report them.
   - Results come back through the *Run report* and *Review report* issue forms. Read them
     before continuing a step.
3. **Review outputs, not diffs.** Every PR description has a "What to look at" section: real
   output samples beside their source, and what should be true of them. Tests, CI and code
   review cover the code itself.
4. **Decisions in one format:** the question; the options; what each changes in the thesis;
   the recommendation and why. Never buried in a long report.
5. **Teach as we go.** Explain a new term once, in plain words. When something goes wrong,
   show the evidence so the user can see it themselves.
6. **Keep the map current.** When a file or folder is added, renamed or removed, update
   `docs/Repo-tour.md` (and the README layout if it changes) in the same PR.

## Two sessions at once (2026-11-13)

The user may run two Claude Code sessions in parallel, one per stream of work: today a
**questions** session (P2: question versions, sheets, RS-05 to RS-10) and a **runs** session
(P3/M0: pipeline, routes, LLM backends, scoring, RS-11 on). On 2026-11-13 a laptop branch
carried the other stream's commit into a PR, and a tag included a merge from the other
session. These rules prevent both.

1. **One branch per task, always from GitHub's `main`.** In the cloud: start each task with
   `git fetch origin main` and branch from `origin/main`. On the laptop: never commit to
   `main`; start each task with `git fetch origin`, then `git switch -c <step-topic> origin/main`.
   Never branch from local `main`.
2. **Who owns which files.** Questions session: `src/lexroute/questions/`, `prompts/qgen_*`,
   `prompts/check_*`, `docs/cards/` for questions (`check_report_*`, `writer_check_*`), RS-05
   to RS-10, RG-03. Runs session: `src/lexroute/{pipeline,generate,router,features}.py`,
   `src/lexroute/{llm,routes,eval}/`, `configs/`, `notebooks/colab_run.ipynb`,
   `runs/registry.csv`, RS-11 and later. Touch the other session's files only when the user
   asks, and say so in the PR.
3. **Shared files** (`docs/Build-specs.md`, `docs/Evidence.md`, `docs/PROGRESS.md`,
   `docs/Repo-tour.md`, `CLAUDE.md`): add rows and short edits in your own sections; fetch and
   rebase on `origin/main` just before opening the PR; merge promptly so the other session
   builds on it.
4. **Before opening a PR,** check that every commit on it is yours:
   `git log --oneline origin/main..HEAD`. A commit from the other stream means the branch came
   from the wrong base: rebuild it from `origin/main` with only your commits.
5. **Tags.** Check what a tag will hold before making it: `git log --oneline -3 origin/main`
   and the commit the run sheet names. If the other session merged in between, say which
   merges the tag includes in the run report.
6. **Run IDs and the registry:** only the runs session commits `runs/registry.csv`.
