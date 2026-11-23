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
    # Plain progress lines, whatever terminal or FORCE_COLOR the test run has.
    monkeypatch.setenv("LEXROUTE_PLAIN", "1")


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


class FakeEncoder:
    """A stand-in for bge-m3 in CPU tests: a hashed bag of BM25 tokens, L2-normalized.
    The same on every run and OS (sha256, not hash())."""

    dim = 256

    def encode(self, texts):
        import hashlib

        import numpy as np

        from lexroute.index.bm25 import tokenize

        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            for tok in tokenize(text):
                out[i, int(hashlib.sha256(tok.encode()).hexdigest(), 16) % self.dim] += 1
            if not out[i].any():
                out[i, 0] = 1
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    def info(self):
        return {"embedder": "fake-bag-of-words", "revision": "none", "dim": self.dim, "gpu": "none"}


@pytest.fixture
def fake_encoder():
    """The FakeEncoder class (subclass it to break it on purpose)."""
    return FakeEncoder


# A FAKE corpus big enough for the M0 seed grid (Session 4) --------------------------------

_FAKE_SYLLABLES = "ka lo mi nu pe ri sa to vu ze ba di fo gu he".split()


def _fake_words(rng, n):
    return " ".join(
        "".join(rng.choice(_FAKE_SYLLABLES) for _ in range(rng.randint(2, 3))) for _ in range(n)
    )


def build_plan_corpus():
    """(statutes, metas, passages, graph): FAKE articles CC-9101... in Books IV (40 articles),
    III (25) and II (25), each with a Title; cross-references to the next article; 30 FAKE
    decisions GR-000101... citing them, with ruling and facts passages. Generated, not law."""
    import datetime as dt
    import random

    from lexroute.ingest.citations import build_graph
    from lexroute.schemas import DecisionMeta, DecisionPassage, StatuteUnit

    rng = random.Random(7)
    prov = dict(
        source_url="https://example.invalid/fake",
        retrieved_at="2026-01-01T00:00:00Z",
        source_sha256="0" * 64,
    )
    layout = [
        ("IV", ["VI", "VIII", "XI", "I"], 40),
        ("III", ["III", "IV", "V"], 25),
        ("II", ["II", "III", "VII"], 25),
        ("I", ["I"], 5),
    ]
    statutes, by_book = [], {}
    num = 9100
    for book, titles, n in layout:
        for k in range(n):
            num += 1
            cid = f"CC-{num}"
            short = k == n - 1
            text = _fake_words(rng, 6 if short else rng.randint(24, 40)) + ". (FAKE TEXT, NOT LAW.)"
            refs = [f"CC-{num + 1}"] if k % 2 == 0 and k < n - 2 else []
            statutes.append(
                StatuteUnit(
                    unit_id=cid,
                    cite_id=cid,
                    law="CC",
                    article=str(num),
                    book=book,
                    title=titles[k % len(titles)],
                    text=text,
                    cross_refs=refs,
                    validity="repealed" if k == 3 else "unverified",
                    **prov,
                )
            )
            by_book.setdefault(book, []).append(cid)
    metas, passages = [], []
    plan = [("IV", 18), ("III", 6), ("II", 6)]
    gr = 100
    for book, n in plan:
        for k in range(n):
            gr += 1
            gid = f"GR-{gr:06d}"
            pool = [c for i, c in enumerate(by_book[book]) if i not in (3, len(by_book[book]) - 1)]
            cites = sorted(rng.sample(pool, 2))
            seg = "fallback" if k % 5 == 0 else "cues"
            metas.append(
                DecisionMeta(
                    cite_id=gid,
                    all_gr_numbers=[gid],
                    date=dt.date(2025, 1, 1 + k % 28),
                    division="first",
                    ponente="FAKE, J.",
                    caption=f"FAKE v. FAKE {gr}",
                    criminal_caption=False,
                    civil_relevance=2,
                    cites=cites,
                    segmentation=seg,
                    **prov,
                )
            )
            passages.append(
                DecisionPassage(
                    unit_id=f"{gid}:facts:1",
                    cite_id=gid,
                    segment="facts",
                    part=1,
                    text=_fake_words(rng, 30) + " (FAKE.)",
                    cites=[],
                )
            )
            passages.append(
                DecisionPassage(
                    unit_id=f"{gid}:ruling:1",
                    cite_id=gid,
                    segment="other" if seg == "fallback" else "ruling",
                    part=1,
                    text=_fake_words(rng, 40) + " (FAKE.)",
                    cites=cites,
                )
            )
    return statutes, metas, passages, build_graph(statutes, metas)


def write_plan_corpus(data_dir: Path, version: str):
    from lexroute import io

    statutes, metas, passages, graph = build_plan_corpus()
    io.write_jsonl(data_dir / f"statutes_{version}.jsonl", statutes)
    io.write_jsonl(data_dir / f"decisions_meta_{version}.jsonl", metas)
    io.write_jsonl(data_dir / f"decisions_{version}.jsonl", passages)
    io.write_json(data_dir / f"graph_{version}.json", graph)
    return statutes, metas, passages, graph


@pytest.fixture
def plan_corpus():
    return build_plan_corpus()


REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def repo_configs(tmp_path):
    """Copy the repo's configs/ into the test's working directory (commands read them there)."""
    import shutil

    shutil.copytree(REPO / "configs", tmp_path / "configs")
    return tmp_path / "configs"


# Route tests (P3.2-P3.4): the fixture corpus indexed in memory ---------------------------


def build_route_corpus():
    """The fixture corpus with an in-memory BM25 index and a FakeEncoder dense index:
    {"units", "records", "bm25", "dense", "enc"}. Records are the schema objects by unit_id."""
    from lexroute.index import passage_unit, statute_unit
    from lexroute.index.bm25 import Bm25Index, build
    from lexroute.index.dense import DenseIndex

    statutes, passages = load_corpus_small()
    units = [statute_unit(s) for s in statutes] + [passage_unit(p) for p in passages]
    enc = FakeEncoder()
    emb = enc.encode([u.text for u in units])
    return {
        "units": units,
        "records": {r.unit_id: r for r in [*statutes, *passages]},
        "bm25": Bm25Index.from_build(build(units)),
        "dense": DenseIndex(
            [u.unit_id for u in units], [u.cite_id for u in units], emb, enc.info()
        ),
        "enc": enc,
    }


CONFIGS = Path(__file__).resolve().parents[1] / "configs"


def route_searcher(corpus, config="c2", **retrieval):
    """A Searcher on `build_route_corpus()` with configs/<config>.yaml's retrieval settings."""
    from lexroute.config import load_config
    from lexroute.routes import Searcher

    cfg = load_config(CONFIGS / f"{config}.yaml").config.retrieval.model_copy(update=retrieval)
    return Searcher(cfg, bm25=corpus["bm25"], dense=corpus["dense"], encoder=corpus["enc"])


# A stand-in `vllm` module for the vLLM backend's CPU tests (P3.6) -------------------------


@pytest.fixture
def fake_vllm(monkeypatch):
    """Installs a fake `vllm` module: `SamplingParams` keeps its keywords, and `Engine` (an
    `LLM` stand-in) records each chat call and replies with set text. Its tokenizer counts
    words. Yields the module, so tests build `fake_vllm.Engine(text=..., n_out=...)`."""
    import sys
    import types

    mod = types.ModuleType("vllm")
    mod.__version__ = "0.0-fake"

    class SamplingParams:
        def __init__(self, **kw):
            self.kw = kw

    class Tokenizer:
        def encode(self, text, add_special_tokens=False):
            return text.split()

    class Engine:
        def __init__(self, text="FAKE answer.", n_out=3, finish_reason="stop", n_in=5):
            self.text, self.n_out, self.finish, self.n_in = text, n_out, finish_reason, n_in
            self.calls = []

        def get_tokenizer(self):
            return Tokenizer()

        def chat(self, messages, sampling_params=None, chat_template_kwargs=None, use_tqdm=True):
            self.calls.append({
                "messages": messages, "params": sampling_params,
                "chat_template_kwargs": chat_template_kwargs, "use_tqdm": use_tqdm,
            })  # fmt: skip
            # A batch (a list of conversations) gets one output per conversation.
            n = len(messages) if messages and isinstance(messages[0], list) else 1
            out = types.SimpleNamespace(
                text=self.text, token_ids=list(range(self.n_out)), finish_reason=self.finish
            )
            one = types.SimpleNamespace(outputs=[out], prompt_token_ids=list(range(self.n_in)))
            return [one] * n

    mod.SamplingParams = SamplingParams
    mod.LLM = Engine
    mod.Engine = Engine
    monkeypatch.setitem(sys.modules, "vllm", mod)
    return mod


# A whole run workspace on the fixture data (P3.8): `lexroute run` with the stub ------------

FIXTURES = Path(__file__).resolve().parent / "fixtures"
RUN_VERSION = "vt"


def build_run_workspace(root: Path, monkeypatch) -> Path:
    """data/ (corpus, graph, questions as version `vt`), index/bm25_vt and index/dense_vt
    (FakeEncoder), and an overlay file; `pipeline.make_encoder` gives the FakeEncoder.
    Returns the overlay's path. Run from `root` (the test's own folder)."""
    import shutil

    from lexroute import cli, io, pipeline
    from lexroute.index import Unit, publish, staging_dir
    from lexroute.index import dense as dense_mod
    from lexroute.schemas import CitationGraph

    shutil.copytree(CONFIGS, root / "configs")  # as on Colab: configs/ beside data/ and index/
    data = root / "data"
    write_corpus_small(data, RUN_VERSION)
    statutes, passages = load_corpus_small()
    a2d: dict[str, list[str]] = {}
    for p in passages:
        for a in p.cites:
            a2d.setdefault(a, [])
            if p.cite_id not in a2d[a]:
                a2d[a].append(p.cite_id)
    io.write_json(data / f"graph_{RUN_VERSION}.json", CitationGraph(article_to_decisions=a2d))
    shutil.copy(FIXTURES / "questions_small.jsonl", data / f"questions_{RUN_VERSION}.jsonl")
    assert cli.main(["index", "build", "--version", RUN_VERSION, "--part", "bm25"]) == 0
    units = [Unit(x.unit_id, x.cite_id, "statute", x.text) for x in statutes] + [
        Unit(x.unit_id, x.cite_id, "decision", x.text) for x in passages
    ]
    final = root / "index" / f"dense_{RUN_VERSION}"
    tmp = staging_dir(final)
    dense_mod.write(units, FakeEncoder(), tmp, RUN_VERSION, [], with_faiss=False)
    publish(tmp, final)
    monkeypatch.setattr(pipeline, "make_encoder", lambda name: FakeEncoder())
    overlay = root / "overlay_vt.yaml"
    overlay.write_text(
        f"corpus_version: {RUN_VERSION}\nquestions_version: {RUN_VERSION}\n"
        f"index:\n  bm25: index/bm25_{RUN_VERSION}\n  dense: index/dense_{RUN_VERSION}\n"
        "  embedder: fake-bag-of-words\n",
        encoding="utf-8",
    )
    return overlay
