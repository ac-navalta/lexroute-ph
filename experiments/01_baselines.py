"""RQ2 baselines: conventional RAG and the always-X fixed strategies."""

import argparse

from lexroute.utils.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/experiments/baselines.yaml")
    cfg = load_config(parser.parse_args().config)
    print(f"Running experiment: {cfg['name']}")
    raise NotImplementedError("Load eval set, run each pipeline, save to results/runs/.")


if __name__ == "__main__":
    main()
