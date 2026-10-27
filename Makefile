.PHONY: install scrape index baselines test lint

install:
	pip install -e ".[dev,scrape,rag]"

scrape:
	python -m lexroute.scraper.run

index:
	python -m lexroute.ingestion.run

baselines:
	python experiments/01_baselines.py --config configs/experiments/baselines.yaml

test:
	pytest -q

lint:
	ruff check src tests experiments
