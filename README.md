# LexRoute-PH

**Language- and complexity-aware adaptive RAG for Philippine civil law QA in English and Filipino.**

LexRoute-PH is a query router for retrieval-augmented generation (RAG) over Philippine civil law. It analyzes each question's complexity and language (English or Filipino), then picks a retrieval strategy: single-step retrieval, query translation/rewriting, or multi-step retrieval. The project compares routing against conventional RAG and fixed-strategy baselines on answer correctness, retrieval accuracy, faithfulness and citation validity, along with latency and token cost.

> Undergraduate thesis project, BS Computer Science, University of the Cordilleras.
> Team: Calimlim, Leander Keith A. · Estrella, Eriza Cheyenne B. · Navalta, Anthony Cedric B.

## Repository layout

```
configs/          YAML configs (models, retrieval, one file per experiment)
data/             raw → processed → indexes, plus eval sets (gitignored)
src/lexroute/
  scraper/        download statutes, IRRs and SC decisions
  ingestion/      clean, chunk, embed, index
  retrieval/      shared retriever (+ reranker)
  generation/     LLM client and prompts
  pipelines/      conventional, single-step, translate, multi-step, adaptive
  router/         complexity + language features → strategy policy
  evaluation/     answer/retrieval metrics and cost accounting
  utils/          config loading, logging
experiments/      one runnable script per research question
results/          run outputs (runs/) and figures for the paper
notebooks/        exploration only, no core logic
tests/            unit tests
docs/             decision log, literature notes
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # add ,scrape and/or ,rag as needed
cp .env.example .env               # then fill in your API keys
```

## Workflow

```bash
make scrape      # 1. collect source documents into data/raw
make index       # 2. clean, chunk, embed into data/indexes
make baselines   # 3. run conventional + fixed-strategy baselines
make test
```

Every pipeline implements the same interface (`src/lexroute/pipelines/base.py`), so experiments can loop over all of them and compare results fairly.

## Research questions (draft)

1. How large is the performance gap between English and Filipino queries over an English-language civil law corpus?
2. Does adaptive routing beat conventional RAG and fixed-strategy baselines on accuracy and faithfulness?
3. Does adding language features to a complexity-only router improve results?
4. What is the accuracy–cost trade-off, including router overhead?

## Contributing

One branch per component (`scraper`, `baseline-rag`, `router`, ...), merged into `main` through pull requests. Never commit `.env` or anything under `data/` except small samples.
