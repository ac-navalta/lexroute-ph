"""`lexroute index build` and `index sanity` on the FAKE fixture corpus (P1.6).

Every test runs in its own temporary working directory (tests/conftest.py), so
data/, index/ and docs/cards/ here are throwaway copies.
"""

import shutil
from pathlib import Path

import pytest

from lexroute import cli, io
from lexroute.index import dense

V = "vt"
REPO = Path(__file__).resolve().parents[2]
BM25_FILES = ["meta.json", "postings.jsonl", "units.jsonl"]


@pytest.fixture
def corpus(make_corpus, monkeypatch):
    files = make_corpus(Path("data"), V)
    shutil.copytree(REPO / "configs", Path("configs"))
    # The same result on every machine: this one has no GPU for the dense part.
    monkeypatch.setattr(dense, "why_unavailable", lambda: "no CUDA GPU")
    return files


def _bm25_dir():
    return Path("index") / f"bm25_{V}"


def _report():
    return Path("docs") / "cards" / f"sanity_queries_{V}.md"


def _hashes(directory):
    return {p.name: io.sha256_file(p) for p in sorted(directory.iterdir())}


# index build ----------------------------------------------------------------------


def test_build_dry_run_writes_nothing(corpus, capsys):
    assert cli.main(["index", "build", "--version", V, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert f"bm25: would write {_bm25_dir()}" in out
    assert "dense: would skip: no CUDA GPU; build it on Colab" in out
    assert not Path("index").exists()


def test_build_writes_bm25_and_skips_dense_without_a_gpu(corpus, capsys):
    assert cli.main(["index", "build", "--version", V]) == 0
    out = capsys.readouterr().out
    assert "corpus vt: 30 statute units + 10 decision passages = 40 units" in out
    assert f"bm25: wrote {_bm25_dir()}: 40 entries for 40 units (OK)" in out
    assert "dense: skipped: no CUDA GPU" in out
    assert sorted(p.name for p in _bm25_dir().iterdir()) == BM25_FILES
    for name, sha in _hashes(_bm25_dir()).items():
        assert f"  {name}  " in out and sha in out
    assert not (Path("index") / f"dense_{V}").exists()
    assert not any(p.name.startswith(".") for p in Path("index").iterdir())  # no staging left


def test_rebuild_is_byte_identical_and_lf_only(corpus):
    assert cli.main(["index", "build", "--version", V, "--part", "bm25"]) == 0
    first = _hashes(_bm25_dir())
    for p in _bm25_dir().iterdir():
        assert b"\r" not in p.read_bytes()
    shutil.rmtree(_bm25_dir())
    assert cli.main(["index", "build", "--version", V, "--part", "bm25"]) == 0
    assert _hashes(_bm25_dir()) == first


def test_existing_index_is_never_overwritten(corpus, capsys):
    assert cli.main(["index", "build", "--version", V]) == 0
    before = _hashes(_bm25_dir())
    capsys.readouterr()
    # --part all skips what exists; naming the part is an error.
    assert cli.main(["index", "build", "--version", V]) == 0
    assert "bm25: skipped:" in capsys.readouterr().out
    assert cli.main(["index", "build", "--version", V, "--part", "bm25"]) == 1
    assert "already exists; index versions are never overwritten" in capsys.readouterr().err
    assert _hashes(_bm25_dir()) == before


def test_dense_part_without_a_gpu_is_an_error(corpus, capsys):
    assert cli.main(["index", "build", "--version", V, "--part", "dense"]) == 1
    assert "dense: no CUDA GPU" in capsys.readouterr().err
    assert cli.main(["index", "build", "--version", V, "--part", "dense", "--dry-run"]) == 1


def test_a_partial_build_left_by_a_crash_is_replaced(corpus):
    junk = Path("index") / f".bm25_{V}.partial"
    junk.mkdir(parents=True)
    (junk / "postings.jsonl").write_text("half", encoding="utf-8")
    assert cli.main(["index", "build", "--version", V, "--part", "bm25"]) == 0
    assert not junk.exists() and sorted(p.name for p in _bm25_dir().iterdir()) == BM25_FILES


def test_build_needs_the_corpus_and_a_plain_version(corpus, capsys):
    assert cli.main(["index", "build", "--version", "v9"]) == 1
    assert "statutes_v9.jsonl not found" in capsys.readouterr().err
    assert cli.main(["index", "build", "--version", "../x"]) == 1
    assert "must be a plain name" in capsys.readouterr().err


def test_build_refuses_duplicate_unit_ids(corpus, capsys):
    passages = Path("data") / f"decisions_{V}.jsonl"
    lines = passages.read_text(encoding="utf-8").splitlines(keepends=True)
    passages.write_text("".join(lines + lines[:1]), encoding="utf-8")
    assert cli.main(["index", "build", "--version", V]) == 1
    assert "appears twice" in capsys.readouterr().err
    assert not Path("index").exists() or not _bm25_dir().exists()


# index sanity ---------------------------------------------------------------------


def test_sanity_needs_an_index(corpus, capsys):
    assert cli.main(["index", "sanity", "--version", V, "--dry-run"]) == 1
    assert cli.main(["index", "sanity", "--version", V]) == 1
    assert "run `lexroute index build` first" in capsys.readouterr().err
    assert not _report().exists()


def test_sanity_writes_the_report_and_passes(corpus, capsys):
    assert cli.main(["index", "build", "--version", V]) == 0
    capsys.readouterr()
    assert cli.main(["index", "sanity", "--version", V, "--dry-run"]) == 0
    assert f"would write {_report()}" in capsys.readouterr().out
    assert not _report().exists()

    assert cli.main(["index", "sanity", "--version", V]) == 0
    out = capsys.readouterr().out
    assert f"wrote {_report()}: added Sample, BM25" in out
    assert "sample: 30 units from 10 strata" in out
    assert "BM25: 40 entries for 40 units; passed 30 of 30; check passed" in out
    text = _report().read_text(encoding="utf-8")
    assert text.startswith("# Index sanity check: vt\n")
    assert "## BM25 (`index/bm25_vt`)" in text and "- **Check:** passed." in text
    assert "k1 = 1.2, b = 0.75" in text
    assert b"\r" not in _report().read_bytes()

    # A rerun with the same corpus and settings changes nothing.
    before = _report().read_bytes()
    assert cli.main(["index", "sanity", "--version", V]) == 0
    assert "already holds these results; nothing written" in capsys.readouterr().out
    assert _report().read_bytes() == before


def test_sanity_refuses_to_change_a_written_report(corpus, capsys):
    assert cli.main(["index", "build", "--version", V]) == 0
    assert cli.main(["index", "sanity", "--version", V]) == 0
    before = _report().read_bytes()
    capsys.readouterr()
    assert cli.main(["index", "sanity", "--version", V, "--per-stratum", "2"]) == 1
    assert "nothing written" in capsys.readouterr().err
    other = Path("configs") / "other.yaml"
    other.write_text("retrieval:\n  bm25_k1: 0.9\n", encoding="utf-8")
    assert cli.main(["index", "sanity", "--version", V, "--config", str(other)]) == 1
    assert "would change in: BM25" in capsys.readouterr().err
    assert _report().read_bytes() == before


def test_sanity_reports_a_miss_and_fails(corpus, capsys, monkeypatch):
    from lexroute.index import bm25

    assert cli.main(["index", "build", "--version", V]) == 0
    real = bm25.Bm25Index.search

    def bury_cc_9004(self, query, k1, b, k=100):
        return [h for h in real(self, query, k1, b, k) if h.unit_id != "CC-9004"]

    monkeypatch.setattr(bm25.Bm25Index, "search", bury_cc_9004)
    capsys.readouterr()
    assert cli.main(["index", "sanity", "--version", V]) == 1
    out = capsys.readouterr().out
    assert "passed 29 of 30; check NOT passed" in out
    assert "  miss: CC-9004 (CC Book I): not in the top 100" in out
    assert "- **Check:** NOT passed." in _report().read_text(encoding="utf-8")


def test_sanity_notes_a_dense_index_it_cannot_check(corpus, capsys, monkeypatch):
    assert cli.main(["index", "build", "--version", V]) == 0
    (Path("index") / f"dense_{V}").mkdir()
    monkeypatch.setattr(dense, "extra_installed", lambda: False)
    capsys.readouterr()
    assert cli.main(["index", "sanity", "--version", V]) == 0
    assert "the `dense` extra is not installed; not checked" in capsys.readouterr().out
    assert "## Dense" not in _report().read_text(encoding="utf-8")


def test_sanity_rejects_bad_arguments(corpus, capsys):
    assert cli.main(["index", "sanity", "--version", V, "--per-stratum", "0"]) == 1
    assert cli.main(["index", "build", "--version", V]) == 0
    assert cli.main(["index", "sanity", "--version", V, "--config", "missing.yaml"]) == 1
    assert "config file not found" in capsys.readouterr().err
