"""The shared route code: Searcher refusals, RankedList and RouteResult (P3.2)."""

from pathlib import Path

import numpy as np
import pytest
from conftest import FakeEncoder

from lexroute.config import ConfigError, load_config, require_runnable
from lexroute.index import Unit
from lexroute.index.bm25 import Bm25Index, build
from lexroute.index.dense import DenseIndex
from lexroute.routes import RankedList, RouteError, RouteResult, Searcher

CONFIGS = Path(__file__).resolve().parents[2] / "configs"

UNITS = [
    Unit("CC-9001", "CC-9001", "statute", "FAKE kidu rupati kupapo"),
    Unit("CC-9002", "CC-9002", "statute", "FAKE kibuko kozu devosa"),
]


def retrieval(config="c2", **update):
    return load_config(CONFIGS / f"{config}.yaml").config.retrieval.model_copy(update=update)


@pytest.fixture
def parts():
    enc = FakeEncoder()
    emb = enc.encode([u.text for u in UNITS])
    dense = DenseIndex([u.unit_id for u in UNITS], [u.cite_id for u in UNITS], emb, enc.info())
    return {"bm25": Bm25Index.from_build(build(UNITS)), "dense": dense, "encoder": enc}


def test_a_working_setup(parts):
    s = Searcher(retrieval(), **parts)
    assert s.mode == "hybrid" and s.k == 20
    assert s.bm25_list("kupapo").unit_ids == ("CC-9001",)  # BM25 lists only matching units
    assert len(s.dense_list("kupapo").unit_ids) == 2  # dense scores every unit


def test_reranker_is_refused_until_p4_2(parts):
    with pytest.raises(ConfigError, match="only 'off' is accepted until P4.2"):
        Searcher(retrieval(reranker="BAAI/bge-reranker-v2-m3"), **parts)


def test_run_refuses_a_reranker_before_registering():
    cfg = load_config(CONFIGS / "c2.yaml").config
    cfg = cfg.model_copy(update={"retrieval": cfg.retrieval.model_copy(update={"reranker": "x"})})
    with pytest.raises(ConfigError, match="until P4.2"):
        require_runnable(cfg)


def test_closed_book_has_nothing_to_search(parts):
    with pytest.raises(RouteError, match="nothing to search"):
        Searcher(retrieval("c0"), **parts)


def test_hybrid_needs_bm25(parts):
    with pytest.raises(RouteError, match="needs the BM25 index"):
        Searcher(retrieval(), dense=parts["dense"], encoder=parts["encoder"])


@pytest.mark.parametrize("missing", ["dense", "encoder"])
def test_dense_needs_the_index_and_an_encoder(parts, missing):
    given = {k: v for k, v in parts.items() if k != missing}
    with pytest.raises(RouteError, match="needs the dense index and an encoder"):
        Searcher(retrieval("c1"), **given)


def test_dense_only_ignores_bm25(parts):
    s = Searcher(retrieval("c1"), **parts)
    with pytest.raises(RouteError, match="no BM25 search"):
        s.bm25_list("kupapo")


def test_an_index_built_by_another_embedder_is_refused(parts):
    dense = parts["dense"]
    other = DenseIndex(dense.unit_ids, dense.cite_ids, dense.emb, {"embedder": "BAAI/bge-m3"})
    with pytest.raises(RouteError, match="built by BAAI/bge-m3"):
        Searcher(retrieval(), bm25=parts["bm25"], dense=other, encoder=parts["encoder"])


def test_an_encoder_of_the_wrong_size_is_refused(parts):
    class Small(FakeEncoder):
        dim = 8

    s = Searcher(retrieval(), bm25=parts["bm25"], dense=parts["dense"], encoder=Small())
    with pytest.raises(RouteError, match="gives 8 numbers, the index has 256"):
        s.dense_list("kupapo")


def test_an_unnormalized_query_vector_is_refused(parts):
    class Raw(FakeEncoder):
        def encode(self, texts):
            return np.full((len(texts), self.dim), 2.0, dtype=np.float32)

    s = Searcher(retrieval(), bm25=parts["bm25"], dense=parts["dense"], encoder=Raw())
    with pytest.raises(ValueError, match="not L2-normalized"):
        s.dense_list("kupapo")


def test_fusing_two_lists_with_one_name_is_refused(parts):
    s = Searcher(retrieval(), **parts)
    a = RankedList("bm25", ("CC-9001",), (1.0,))
    with pytest.raises(RouteError, match="share a name"):
        s.fuse([a, a])


def test_ranked_list_checks():
    with pytest.raises(RouteError, match="1 IDs, 2 scores"):
        RankedList("bm25", ("CC-9001",), (1.0, 0.5))
    with pytest.raises(RouteError, match="appears twice"):
        RankedList("bm25", ("CC-9001", "CC-9001"), (1.0, 0.5))
    items = RankedList("dense", ("CC-9002", "CC-9001"), (0.9, 0.1)).items()
    assert [(i.unit_id, i.rank, i.list_) for i in items] == [
        ("CC-9002", 1, "dense"),
        ("CC-9001", 2, "dense"),
    ]


def test_route_result_lookup():
    r = RouteResult("R1", (RankedList("bm25", ("CC-9001",), (1.0,)),), fused=[], retrieval_ops=1)
    assert r.list_ids("bm25") == ["CC-9001"]
    with pytest.raises(KeyError, match="no list named dense"):
        r.list_ids("dense")
