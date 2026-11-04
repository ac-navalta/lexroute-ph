"""Safety net for every test (CLAUDE.md hard rules 1 and 2).

* **No network.** Opening any socket fails unless the test is marked `network`
  (CI skips those). This stops a test from ever starting a live scrape.
* **No writes into the repo's data/.** Every test runs with its own temporary
  directory as the working directory, so commands that default to `data/`,
  `runs/` or `index/` write there instead.
"""

import json
import socket
from pathlib import Path

import pytest


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def _no_network(request, monkeypatch):
    if request.node.get_closest_marker("network"):
        return

    def refuse(*args, **kwargs):
        raise NetworkBlocked("network access is blocked in tests (mark the test `network`)")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture(autouse=True)
def _isolated_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


# The FAKE fixture corpus (Testing: about 30 articles and 10 decision passages) ----

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_corpus_small():
    """(statute units, decision passages) from tests/fixtures/corpus_small.jsonl."""
    from lexroute.schemas import DecisionPassage, StatuteUnit

    statutes, passages = [], []
    for line in (FIXTURES / "corpus_small.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if rec["type"] == "statute":
            statutes.append(StatuteUnit.model_validate(rec))
        else:
            passages.append(DecisionPassage.model_validate(rec))
    return statutes, passages


@pytest.fixture
def corpus_small():
    return load_corpus_small()


def write_corpus_small(data_dir: Path, version: str) -> list[Path]:
    """Write the fixture corpus as data/statutes_<v>.jsonl and data/decisions_<v>.jsonl."""
    from lexroute import io

    statutes, passages = load_corpus_small()
    return [
        io.write_jsonl(data_dir / f"statutes_{version}.jsonl", statutes),
        io.write_jsonl(data_dir / f"decisions_{version}.jsonl", passages),
    ]


@pytest.fixture
def make_corpus():
    """`make_corpus(data_dir, version)` writes the fixture corpus as that version."""
    return write_corpus_small
