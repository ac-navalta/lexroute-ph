# LexRoute-PH

**Language- and complexity-aware adaptive RAG for Philippine civil law QA in English and Filipino.**

LexRoute-PH is a query router for retrieval-augmented generation (RAG) over Philippine civil law. It analyzes each question's complexity and language (English or Filipino), then picks a retrieval strategy: single-step retrieval, query translation/rewriting, or multi-step retrieval. The project compares routing against conventional RAG and fixed-strategy baselines on answer correctness, retrieval accuracy, faithfulness and citation validity, along with latency and token cost.

> Undergraduate thesis project, BS Computer Science, University of the Cordilleras.
> Team: Calimlim, Leander Keith A. · Estrella, Eriza Cheyenne B. · Navalta, Anthony Cedric B.

## Start here

| If you want to… | Read |
| --- | --- |
| Understand what every file is, and how GitHub, Drive and Colab fit together | [`docs/Repo-tour.md`](docs/Repo-tour.md) |
| Set up your laptop (Git, uv, VS Code, Drive, Colab) | [`docs/Getting-started.md`](docs/Getting-started.md) |
| Run a real step yourself | [`docs/runsheets/`](docs/runsheets/): start with RS-01 |
| Do a human check (card sign-off, label spot check, question review) | [`docs/review-guides/`](docs/review-guides/) |
| Know why the system is built this way | [`docs/Design.md`](docs/Design.md) |
| See what's done and what's next | [`docs/PROGRESS.md`](docs/PROGRESS.md) and the gate checklists in [`docs/Runbook-M0.md`](docs/Runbook-M0.md) |

## How the team works

- **Every real run has a run sheet** (`docs/runsheets/RS-NN`), written and tested before the run, so any member can do it and knows what the screen should show.
- **Every human check has a review guide** (`docs/review-guides/RG-NN`), with the known issues listed.
- **Results come back as GitHub issues**, using the *Run report* and *Review report* forms (**Issues → New issue**). They're the record the thesis cites.
- **Pull requests show outputs, not just code:** each has a "What to look at" section with real samples beside their source.

## Repository layout

Every file is explained in [`docs/Repo-tour.md`](docs/Repo-tour.md). The exact layout, schemas, configs and commands are in [`docs/Build-specs.md`](docs/Build-specs.md), the contract the code follows.

```
configs/          base.yaml plus one small file per condition (c0.yaml … c8.yaml)
src/lexroute/     the package; one command-line entry point, `lexroute`
tests/            unit/, integration/, fixtures/ (saved LawPhil pages, a fake mini-library)
notebooks/        thin Colab notebooks: install at a git tag, call one command
docs/             design, specs, runbooks, testing, evidence, progress
  cards/          corpus cards and index self-test reports
  runsheets/      RS-NN: steps for each real run
  review-guides/  RG-NN: checklists for human checks
.github/          CI, and the Run report / Review report issue forms
runs/registry.csv the run logbook (the rest of runs/ is not committed)
data/ index/      git-ignored; kept on the team Google Drive
prompts/          versioned prompt templates (created at P3)
```

## Setup

Step by step for Windows, with no coding needed: [`docs/Getting-started.md`](docs/Getting-started.md). In short, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync                 # install Python and the pinned dependencies from uv.lock
uv run pytest           # every test should pass (one GPU test is skipped)
```

The dense index (bge-m3, P1.6) needs a GPU and the optional `dense` extra (sentence-transformers, faiss-cpu). It is built on Colab with `notebooks/colab_index.ipynb`; laptops and CI don't install it. API keys, once needed, go in a `.env` file copied from `.env.example`; never commit it.

## Everyday commands

```bash
uv run lexroute --help  # every subcommand, by runbook step
uv run pytest           # tests (CPU, stub LLM, no network)
uv run ruff check .     # lint
uv run ruff format .    # format
```

## Research questions (draft)

1. How large is the performance gap between English and Filipino queries over an English-language civil law corpus?
2. Does adaptive routing beat conventional RAG and fixed-strategy baselines on accuracy and faithfulness?
3. Does adding language features to a complexity-only router improve results?
4. What is the accuracy–cost trade-off, including router overhead?

## Contributing

Commit messages start with the runbook step ID, e.g. `P1.2: parse article headings`. Never commit `.env`, `data/`, `index/` or `runs/` (except `runs/registry.csv`).
