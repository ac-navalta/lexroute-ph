"""Dense index (Build specs: Dense index; P1.6), on CPU with a fake encoder.

The real bge-m3 build runs on Colab; its test is tests/integration/test_dense_gpu.py
(marked `gpu` and `network`). Here a deterministic bag-of-words encoder stands in,
so the file format, loading, search order and the known-item plumbing run in CI.
"""

import hashlib
import importlib.util
import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from lexroute.index import Unit, dense, staging_dir
from lexroute.index.bm25 import tokenize
from lexroute.index.dense import DenseIndex, check_embeddings
from lexroute.index.sanity import draw_sample, run_check

DIM = 256


class FakeEncoder:
    """Hashed bag of tokens, L2-normalized. Stable across runs and OSes (no hash())."""

    def encode(self, texts):
        out = np.zeros((len(texts), DIM), dtype=np.float32)
        for i, text in enumerate(texts):
            for tok in tokenize(text):
                out[i, int(hashlib.sha256(tok.encode()).hexdigest(), 16) % DIM] += 1
            if not out[i].any():
                out[i, 0] = 1
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    def info(self):
        return {"embedder": "fake-bag-of-words", "revision": "none", "dim": DIM, "gpu": "none"}


def _units(corpus_small):
    statutes, passages = corpus_small
    return [Unit(s.unit_id, s.cite_id, "statute", s.text) for s in statutes] + [
        Unit(p.unit_id, p.cite_id, "decision", p.text) for p in passages
    ]


def _build(tmp_path, units, name="dense_vt"):
    out = staging_dir(tmp_path / name)
    src = [{"file": "statutes_vt.jsonl", "lines": 30, "sha256": "0" * 64}]
    meta = dense.write(units, FakeEncoder(), out, "vt", src, with_faiss=False)
    return out, meta


def test_files_and_meta(tmp_path, corpus_small):
    units = _units(corpus_small)
    out, meta = _build(tmp_path, units)
    assert sorted(p.name for p in out.iterdir()) == ["embeddings.npy", "meta.json", "units.jsonl"]
    emb = np.load(out / "embeddings.npy")
    assert emb.shape == (40, DIM) and emb.dtype == np.dtype("<f4")
    assert np.allclose(np.linalg.norm(emb, axis=1), 1.0, atol=1e-6)
    on_disk = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert on_disk == meta
    assert meta["format"] == dense.FORMAT and meta["n_units"] == 40
    assert meta["embedder"] == "fake-bag-of-words" and meta["sources"][0]["lines"] == 30
    first = json.loads((out / "units.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert first == {"cite_id": "CC-9001", "type": "statute", "unit_id": "CC-9001"}
    assert b"\r" not in (out / "units.jsonl").read_bytes()


def test_load_and_search(tmp_path, corpus_small):
    units = _units(corpus_small)
    out, _ = _build(tmp_path, units)
    idx = DenseIndex.load(out)
    assert len(idx) == 40 and idx.unit_ids == [u.unit_id for u in units]
    hits = idx.search(FakeEncoder().encode([units[7].text])[0], k=3)
    assert hits[0].unit_id == units[7].unit_id and hits[0].score == pytest.approx(1.0)
    assert len(hits) == 3 and hits[0].score >= hits[1].score >= hits[2].score


def test_ties_break_by_unit_id():
    emb = np.array([[1, 0], [1, 0], [0, 1]], dtype="<f4")
    idx = DenseIndex(["CC-9003", "CC-9001", "CC-9002"], ["CC-9003", "CC-9001", "CC-9002"], emb)
    hits = idx.search(np.array([1, 0], dtype="<f4"))
    assert [h.unit_id for h in hits] == ["CC-9001", "CC-9003", "CC-9002"]


def test_known_item_check_with_the_fake_encoder(tmp_path, corpus_small):
    out, _ = _build(tmp_path, _units(corpus_small))
    idx, enc = DenseIndex.load(out), FakeEncoder()
    sample = draw_sample(*corpus_small, per_stratum=4, seed=2026)
    res = run_check(
        sample.items, lambda q, d: [h.unit_id for h in idx.search(enc.encode([q])[0], d)]
    )
    assert len(res) == 30 and all(o.passed for o in res)


def test_bad_embeddings_are_refused():
    with pytest.raises(ValueError, match="shape"):
        check_embeddings(np.ones((2, 4), dtype="<f4") / 2, 3)
    with pytest.raises(ValueError, match="not L2-normalized"):
        check_embeddings(np.ones((2, 4), dtype="<f4"), 2)
    ok = check_embeddings(np.eye(2, dtype=np.float64), 2)
    assert ok.dtype == np.dtype("<f4")


def test_load_refuses_other_formats_and_bad_counts(tmp_path, corpus_small):
    out, meta = _build(tmp_path, _units(corpus_small))
    (out / "meta.json").write_text(json.dumps({**meta, "n_units": 39}), encoding="utf-8")
    with pytest.raises(ValueError, match="do not match"):
        DenseIndex.load(out)
    (out / "meta.json").write_text(json.dumps({**meta, "format": "x"}), encoding="utf-8")
    with pytest.raises(ValueError, match="not a lexroute-dense-v1 index"):
        DenseIndex.load(out)


# Where a dense build can run --------------------------------------------------------


def _fake_specs(monkeypatch, present):
    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name, *a: (
            (object() if name in present else None)
            if name in ("torch", "sentence_transformers", "faiss")
            else real(name, *a)
        ),
    )


def test_no_extra_means_no_dense_build(monkeypatch):
    _fake_specs(monkeypatch, present=set())
    assert not dense.extra_installed() and not dense.cuda_available()
    assert "the `dense` extra" in dense.why_unavailable()


@pytest.mark.parametrize("gpu", [True, False])
def test_extra_with_and_without_a_gpu(monkeypatch, gpu):
    _fake_specs(monkeypatch, present={"torch", "sentence_transformers", "faiss"})
    fake_torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: gpu))
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    assert dense.extra_installed() and dense.cuda_available() is gpu
    assert dense.why_unavailable() == (None if gpu else "no CUDA GPU")
