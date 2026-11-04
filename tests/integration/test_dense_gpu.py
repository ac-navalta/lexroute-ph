"""The real dense build (Build specs: Dense index; P1.6). Colab only.

Marked `gpu` (needs CUDA) and `network` (downloads the embedder on first use), so
CI skips it. Run it on Colab after `pip install "lexroute[dense] @ git+...@<tag>"`:

    pytest -m gpu tests/integration/test_dense_gpu.py
"""

import numpy as np
import pytest

from lexroute.index import Unit, dense, staging_dir
from lexroute.index.sanity import draw_sample, run_check

pytestmark = [pytest.mark.gpu, pytest.mark.network]

EMBEDDER = "BAAI/bge-m3"  # base.yaml index.embedder


def test_bge_m3_builds_and_finds_known_items(tmp_path, corpus_small):
    pytest.importorskip("sentence_transformers")
    pytest.importorskip("faiss")
    if dense.why_unavailable():
        pytest.skip(dense.why_unavailable())
    statutes, passages = corpus_small
    units = [Unit(s.unit_id, s.cite_id, "statute", s.text) for s in statutes] + [
        Unit(p.unit_id, p.cite_id, "decision", p.text) for p in passages
    ]
    enc = dense.SentenceTransformerEncoder(EMBEDDER)
    out = staging_dir(tmp_path / "dense_vt")
    meta = dense.write(units, enc, out, "vt", [])
    assert sorted(p.name for p in out.iterdir()) == [
        "embeddings.npy",
        "faiss.index",
        "meta.json",
        "units.jsonl",
    ]
    assert meta["n_units"] == 40 and meta["dim"] == 1024 and meta["gpu"] != "none"

    idx = dense.DenseIndex.load(out)
    emb = np.load(out / "embeddings.npy")
    assert emb.shape == (40, 1024) and np.allclose(np.linalg.norm(emb, axis=1), 1, atol=1e-3)

    # FAISS's exact inner product agrees with the numpy search.
    import faiss

    q = enc.encode([units[3].text])
    _, faiss_ids = faiss.read_index(str(out / "faiss.index")).search(q, 1)
    assert idx.unit_ids[int(faiss_ids[0][0])] == idx.search(q[0], 1)[0].unit_id

    # The fixture text is made-up words, so the bar is lower than the real corpus's.
    sample = draw_sample(statutes, passages, per_stratum=4, seed=2026)
    res = run_check(
        sample.items, lambda t, d: [h.unit_id for h in idx.search(enc.encode([t])[0], d)]
    )
    passed = sum(o.passed for o in res)
    assert passed >= 0.8 * len(res), [(o.item.unit_id, o.rank) for o in res if not o.passed]

    # The dense pass bar: each unit's whole text finds its own row first (self-retrieval).
    text_of = {u.unit_id: u.text for u in units}
    selfr = run_check(
        sample.items,
        lambda t, d: [h.unit_id for h in idx.search(enc.encode([t])[0], d)],
        bar=1,
        query=lambda it: text_of[it.unit_id],
    )
    assert all(o.passed for o in selfr), [(o.item.unit_id, o.rank) for o in selfr if not o.passed]
