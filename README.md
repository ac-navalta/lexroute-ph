# LexRoute-PH

**Language- and complexity-aware adaptive RAG for Philippine civil law QA in English and Filipino.**

LexRoute-PH is a query router for retrieval-augmented generation (RAG) over Philippine civil law. It analyzes each question's complexity and language (English or Filipino), then picks a retrieval strategy: single-step retrieval, query translation/rewriting, or multi-step retrieval. The project compares routing against conventional RAG and fixed-strategy baselines on answer correctness, retrieval accuracy, faithfulness and citation validity, along with latency and token cost.

> Undergraduate thesis project, BS Computer Science, University of the Cordilleras.
> Team: Calimlim, Leander Keith A. · Estrella, Eriza Cheyenne B. · Navalta, Anthony Cedric B.

## Repository layout

The full layout, schemas, configs and commands are in [`docs/Build-specs.md`](docs/Build-specs.md).
Progress against the M0 acceptance checklist is in [`docs/PROGRESS.md`](docs/PROGRESS.md).

```
configs/          base.yaml plus one small file per condition (c0.yaml … c8.yaml)
prompts/          versioned prompt templates
src/lexroute/     the package; one command-line entry point, `lexroute`
tests/            unit/, integration/, fixtures/
notebooks/        thin Colab notebooks: install at a git tag, call one command
docs/             specs, runbooks, design, testing, evidence
data/ index/ runs/  git-ignored (except runs/registry.csv); mirrored to Google Drive
```

## Setup

Needs Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                 # create .venv and install pinned dependencies from uv.lock
cp .env.example .env    # then fill in keys; never commit .env
```

The dense index (bge-m3, P1.6) needs a GPU and the optional `dense` extra (sentence-transformers, faiss-cpu). It is built on Colab with `notebooks/colab_index.ipynb`; laptops and CI don't install it.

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
