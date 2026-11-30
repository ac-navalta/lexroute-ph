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
| See what's done and what's next | [`docs/PROGRESS.md`](docs/PROGRESS.md) and the gate checklists in [`docs/Runbook-Full-scale.md`](docs/Runbook-Full-scale.md) |

## How the team works

- **Every real run has a run sheet** (`docs/runsheets/RS-NN`), written and tested before the run, so any member can do it and knows what the screen should show.
- **Every human check has a review guide** (`docs/review-guides/RG-NN`), with the known issues listed.
- **Results come back as GitHub issues**, using the *Run report* and *Review report* forms (**Issues → New issue**). They're the record the thesis cites.
- **Pull requests show outputs, not just code:** each has a "What to look at" section with real samples beside their source.

## Repository layout

Top-level folders only; every file is explained in [`docs/Repo-tour.md`](docs/Repo-tour.md). The exact layout, schemas, configs and commands are in [`docs/Build-specs.md`](docs/Build-specs.md), the contract the code follows.

```
configs/        settings: base.yaml, one file per condition, models.yaml (every model and its family), m0.yaml (M0 data versions)
prompts/        the prompt files (Stage A and B, the checks, …), shipped inside the package
src/lexroute/   the program, one command: lexroute
tests/          automatic checks, saved LawPhil pages, a fake mini-library
notebooks/      thin Colab notebooks
tools/          one-off helpers run by hand (the AWS GPU survey)
docs/           design, specs, runbooks, run sheets, review guides, cards, progress
.github/        CI and the report forms
runs/           only registry.csv is committed
data/ index/    not in git; kept on the team Google Drive
```

## Setup

Step by step for Windows, with no coding needed: [`docs/Getting-started.md`](docs/Getting-started.md). In short, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync                 # install Python and the pinned dependencies from uv.lock
uv run pytest           # every test should pass (one GPU test is skipped)
```

The dense index (bge-m3, P1.6) needs a GPU and the optional `dense` extra (sentence-transformers, faiss-cpu). It is built on Colab with `notebooks/colab_index.ipynb`; laptops and CI don't install it. The answering runs (`lexroute run`, P3.9 onward) use the `gpu` extra (the `dense` extra plus vLLM) on Colab with `notebooks/colab_run.ipynb` (RS-11); the live demo (`lexroute demo --web`, a web page) uses the same extra with `notebooks/colab_demo.ipynb` (RS-14; the text demo, RS-13, is its backup). A rehearsal with `--backend stub` needs no model. The question sheet needs the optional `sheets` extra (`uv sync --extra sheets`, RS-07). API keys (the two question writers) and the sheet's key file go in a `.env` file copied from `.env.example`; never commit it.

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
