"""Hand-computed retrieval metric cases (target: 95% coverage)."""

import math

import pytest

from lexroute.eval.retrieval import (
    cite_of,
    cite_ranking,
    fused_cite_ranking,
    mrr,
    ndcg_at_k,
    recall_at_k,
    score_question,
)
from lexroute.schemas import RetrievedItem

INV_LOG2_3 = 1 / math.log2(3)  # 0.63093


def test_testing_md_example():
    # Gold {a}, ranking [b, a, c] -> MRR 0.5, Recall@1 = 0, Recall@3 = 1.
    ranked, gold = ["b", "a", "c"], {"a"}
    assert mrr(ranked, gold) == 0.5
    assert recall_at_k(ranked, gold, 1) == 0
    assert recall_at_k(ranked, gold, 3) == 1
    # nDCG@10: DCG = 1/log2(3); ideal = 1/log2(2) = 1.
    assert ndcg_at_k(ranked, gold) == pytest.approx(INV_LOG2_3)


def test_two_gold_partial_recall_and_ndcg():
    ranked, gold = ["x", "a", "y", "z", "b"], ["a", "b"]
    assert recall_at_k(ranked, gold, 2) == 0.5
    assert recall_at_k(ranked, gold, 5) == 1.0
    assert recall_at_k(ranked, gold, 100) == 1.0  # k beyond the ranking
    assert mrr(ranked, gold) == 0.5
    # DCG = 1/log2(3) + 1/log2(6); ideal = 1 + 1/log2(3)
    expected = (INV_LOG2_3 + 1 / math.log2(6)) / (1 + INV_LOG2_3)
    assert ndcg_at_k(ranked, gold) == pytest.approx(expected)
    assert ndcg_at_k(ranked, gold) == pytest.approx(
        0.6241, abs=1e-4
    )  # (0.63093 + 0.38685) / 1.63093
    # Cut at k=2: only a counts.
    assert ndcg_at_k(ranked, gold, k=2) == pytest.approx(INV_LOG2_3 / (1 + INV_LOG2_3))


def test_perfect_and_empty_rankings():
    assert ndcg_at_k(["a", "b"], ["b", "a"]) == pytest.approx(1.0)
    assert mrr([], ["a"]) == 0.0
    assert recall_at_k([], ["a"], 5) == 0.0
    assert ndcg_at_k([], ["a"]) == 0.0


def test_ideal_dcg_capped_at_k():
    # 12 gold items, k = 10: ideal has 10 hits; a ranking of 10 gold items scores 1.
    gold = [f"g{i}" for i in range(12)]
    assert ndcg_at_k(gold[:10], gold, k=10) == pytest.approx(1.0)


def test_no_gold_gives_none():
    for metric in (
        lambda: mrr(["a"], []),
        lambda: recall_at_k(["a"], [], 5),
        lambda: ndcg_at_k(["a"], []),
    ):
        assert metric() is None


def test_bad_k():
    with pytest.raises(ValueError):
        recall_at_k(["a"], ["a"], 0)
    with pytest.raises(ValueError):
        ndcg_at_k(["a"], ["a"], 0)


@pytest.mark.parametrize(
    "unit_id, cite",
    [
        ("CC-1673", "CC-1673"),
        ("CC-1673#p2", "CC-1673"),
        ("CC-1673-A", "CC-1673-A"),
        ("RA9653-9", "RA9653-9"),
        ("GR-123456:ruling:3", "GR-123456"),
    ],
)
def test_cite_of(unit_id, cite):
    assert cite_of(unit_id) == cite


def test_cite_ranking_dedups_parts_and_passages():
    units = ["CC-9001#p1", "CC-9001#p2", "GR-000001:facts:1", "CC-9002", "GR-000001:ruling:2"]
    assert cite_ranking(units) == ["CC-9001", "GR-000001", "CC-9002"]


def test_split_article_takes_one_rank():
    # Unit level, gold CC-9002 would sit at rank 3; at cite level it is rank 2.
    ranked = cite_ranking(["CC-9001#p1", "CC-9001#p2", "CC-9002"])
    assert mrr(ranked, ["CC-9002"]) == 0.5


def _item(uid, rank, lst):
    return RetrievedItem(unit_id=uid, score=0.0, rank=rank, list=lst)


def test_score_question_from_logged_lists():
    # bm25: [CC-9003#p1, CC-9001]; dense: [CC-9001, CC-9003#p2]
    # Fused: CC-9001 = 1/62 + 1/61 (best); CC-9003#p1 = 1/61; CC-9003#p2 = 1/62
    # Cite ranking: [CC-9001, CC-9003]. Gold {CC-9003, CC-9009}.
    retrieved = [
        _item("CC-9003#p1", 1, "bm25"),
        _item("CC-9001", 2, "bm25"),
        _item("CC-9001", 1, "dense"),
        _item("CC-9003#p2", 2, "dense"),
    ]
    assert fused_cite_ranking(retrieved) == ["CC-9001", "CC-9003"]
    scores = score_question(retrieved, ["CC-9003", "CC-9009"])
    assert scores["recall_at_5"] == 0.5 and scores["recall_at_10"] == 0.5
    assert scores["mrr"] == 0.5
    # DCG = 1/log2(3); ideal = 1 + 1/log2(3)
    assert scores["ndcg_at_10"] == pytest.approx(INV_LOG2_3 / (1 + INV_LOG2_3))


def test_score_question_out_of_scope():
    assert score_question([_item("CC-9001", 1, "bm25")], []) == {
        "recall_at_5": None,
        "recall_at_10": None,
        "ndcg_at_10": None,
        "mrr": None,
    }
