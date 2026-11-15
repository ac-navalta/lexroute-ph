"""Hand-computed cases for RRF, budget, labelling and abstention (target: 95% coverage)."""

import random
from fractions import Fraction as F

import pytest

from lexroute.assemble import (
    assemble,
    evidence_score,
    lists_from_retrieved,
    rrf,
)
from lexroute.schemas import DecisionPassage, RetrievedItem, StatuteUnit

PROV = dict(source_url="https://example.invalid", retrieved_at="2026-11-01", source_sha256="0")


def statute(uid, validity="in_force"):
    cite = uid.split("#")[0]
    return StatuteUnit(
        unit_id=uid,
        cite_id=cite,
        law="CC",
        article=cite.split("-", 1)[1],
        text=f"FAKE text of {uid}",
        validity=validity,
        **PROV,
    )


def passage(uid, segment="ruling"):
    return DecisionPassage(
        unit_id=uid, cite_id=uid.split(":")[0], segment=segment, part=1, text=f"FAKE {uid}"
    )


# RRF ------------------------------------------------------------------------


def test_rrf_testing_md_example():
    # Lists [a,b,c] and [b,c,d]:
    #   a = 1/61, b = 1/62 + 1/61, c = 1/63 + 1/62, d = 1/63  ->  b, c, a, d
    fused = rrf({"bm25": ["a", "b", "c"], "dense": ["b", "c", "d"]})
    assert [f.unit_id for f in fused] == ["b", "c", "a", "d"]
    assert [f.score for f in fused] == [
        F(1, 61) + F(1, 62),
        F(1, 62) + F(1, 63),
        F(1, 61),
        F(1, 63),
    ]
    assert fused[0].best_rank == 1 and fused[0].lists == ("bm25", "dense")
    assert fused[3].best_rank == 3 and fused[3].lists == ("dense",)


def test_rrf_custom_k():
    fused = rrf({"x": ["a", "b"]}, k=0)
    assert [f.score for f in fused] == [F(1, 1), F(1, 2)]


def test_rrf_exact_tie_broken_by_unit_id():
    # a and b both score 1/61 + 1/62 with best rank 1.
    fused = rrf({"x": ["b", "a"], "y": ["a", "b"]})
    assert [f.unit_id for f in fused] == ["a", "b"]
    assert fused[0].score == fused[1].score


def test_rrf_exact_tie_broken_by_best_rank_before_unit_id():
    # "z" is rank 1 in one list: 1/61. "a" is rank 62 in two lists: 2/122 = 1/61. Exact tie.
    # Best rank (1 < 62) puts "z" first even though "a" sorts first alphabetically.
    l1 = ["z"] + [f"p{i}" for i in range(70)]
    l2 = [f"q{i}" for i in range(61)] + ["a"]
    l3 = [f"r{i}" for i in range(61)] + ["a"]
    fused = rrf({"l1": l1, "l2": l2, "l3": l3}, per_list_k=100)
    by_id = {f.unit_id: f for f in fused}
    assert by_id["z"].score == by_id["a"].score == F(1, 61)
    ids = [f.unit_id for f in fused]
    assert ids.index("z") < ids.index("a")


def test_rrf_per_list_k_truncates_each_list():
    fused = rrf({"x": ["a", "b", "c"], "y": ["c", "d"]}, per_list_k=2)
    # c is cut from x (rank 3) but kept from y (rank 1).
    assert {f.unit_id: f.score for f in fused} == {
        "a": F(1, 61),
        "b": F(1, 62),
        "c": F(1, 61),
        "d": F(1, 62),
    }
    assert [f.unit_id for f in fused] == ["a", "c", "b", "d"]


def test_rrf_duplicates_within_a_list_keep_first_rank():
    fused = rrf({"x": ["a", "a", "b"]})
    assert {f.unit_id: f.score for f in fused} == {"a": F(1, 61), "b": F(1, 62)}


def test_rrf_empty_and_bad_k():
    assert rrf({}) == [] and rrf({"x": []}) == []
    with pytest.raises(ValueError):
        rrf({"x": ["a"]}, per_list_k=0)


def test_lists_from_retrieved_restores_rank_order():
    items = [
        RetrievedItem(unit_id="b", score=0.5, rank=2, list="dense"),
        RetrievedItem(unit_id="c", score=9.0, rank=1, list="bm25"),
        RetrievedItem(unit_id="a", score=0.9, rank=1, list="dense"),
    ]
    assert lists_from_retrieved(items) == {"dense": ["a", "b"], "bm25": ["c"]}


# Evidence score -------------------------------------------------------------


def test_evidence_score_hand_computed():
    fused = rrf({"bm25": ["a", "b", "c"], "dense": ["b", "c", "d"]})
    # (1/61 + 1/62) / (2 x 1/61) = (1 + 61/62) / 2 = 123/124
    assert evidence_score(fused, n_lists=2) == pytest.approx(123 / 124)
    # A unit first in every list scores the maximum, 1.0.
    assert evidence_score(rrf({"x": ["a"], "y": ["a"], "z": ["a"]}), n_lists=3) == 1.0
    # Only rank 1 in one of four lists: 1/4.
    assert evidence_score(rrf({"x": ["a"]}), n_lists=4) == 0.25


def test_evidence_score_empty():
    assert evidence_score([], n_lists=2) == 0.0
    assert evidence_score(rrf({"x": ["a"]}), n_lists=0) == 0.0


# Assembly -------------------------------------------------------------------

UNITS = {
    u.unit_id: u
    for u in [
        statute("CC-9001"),
        statute("CC-9002", "repealed"),
        statute("CC-9003#p1"),
        statute("CC-9003#p2", "unverified"),
        statute("CC-9004", "amended"),
        passage("GR-000001:ruling:1"),
        passage("GR-000001:facts:1", "facts"),
        passage("GR-000002:ruling:2"),
    ]
}


def test_budget_filled_separately_and_ordered_strongest_first():
    ranking = [
        "GR-000001:ruling:1",
        "CC-9002",
        "GR-000001:facts:1",
        "CC-9001",
        "CC-9003#p1",
        "GR-000002:ruling:2",
    ]
    fused = rrf({"x": ranking})
    out = assemble(fused, UNITS, n_lists=1, articles=2, passages=1)
    # Best 2 articles (CC-9002, CC-9001) and best passage (GR-000001:ruling:1), in fused order.
    assert out.context_units == ["GR-000001:ruling:1", "CC-9002", "CC-9001"]
    assert not out.abstained and out.evidence_score == 1.0
    assert [e.score for e in out.entries] == [F(1, 61), F(1, 62), F(1, 64)]


def test_labels_and_render():
    fused = rrf({"x": ["CC-9002", "CC-9003#p2", "CC-9004", "GR-000001:facts:1", "CC-9001"]})
    out = assemble(fused, UNITS, n_lists=1, articles=5, passages=3)
    assert out.render().splitlines() == [
        "[CC-9002] (statute, repealed) FAKE text of CC-9002",
        "[CC-9003] (statute, unverified) FAKE text of CC-9003#p2",
        "[CC-9004] (statute, amended) FAKE text of CC-9004",
        "[GR-000001] (decision, facts) FAKE GR-000001:facts:1",
        "[CC-9001] (statute, in force) FAKE text of CC-9001",
    ]


def test_zero_budget_and_early_stop():
    fused = rrf({"x": list(UNITS)})
    assert assemble(fused, UNITS, n_lists=1, articles=0, passages=0).context_units == []
    only_passages = assemble(fused, UNITS, n_lists=1, articles=0, passages=2)
    assert only_passages.context_units == ["GR-000001:ruling:1", "GR-000001:facts:1"]


@pytest.mark.parametrize("seed", range(20))
def test_output_never_exceeds_budget(seed):
    rng = random.Random(seed)
    ids = list(UNITS)
    lists = {f"l{i}": rng.sample(ids, rng.randint(0, len(ids))) for i in range(rng.randint(1, 4))}
    a, p = rng.randint(0, 5), rng.randint(0, 3)
    out = assemble(rrf(lists), UNITS, n_lists=len(lists), articles=a, passages=p)
    types = [e.type for e in out.entries]
    assert types.count("statute") <= a and types.count("decision") <= p
    assert len(set(out.context_units)) == len(out.context_units)


def test_weak_top_score_abstains_without_context():
    # Rank 1 in one of two lists: evidence = 1/2.
    fused = rrf({"bm25": ["CC-9001"], "dense": []})
    out = assemble(fused, UNITS, n_lists=2, threshold=0.6)
    assert out.abstained and out.context_units == [] and out.render() == ""
    assert out.evidence_score == 0.5


def test_threshold_boundary_and_none():
    fused = rrf({"bm25": ["CC-9001"], "dense": []})
    assert not assemble(fused, UNITS, n_lists=2, threshold=0.5).abstained  # equal: keep
    assert not assemble(fused, UNITS, n_lists=2, threshold=None).abstained
    assert assemble([], UNITS, n_lists=2, threshold=0.1).abstained


def test_unknown_unit_and_bad_budget():
    with pytest.raises(KeyError, match="not in the corpus"):
        assemble(rrf({"x": ["CC-0000"]}), UNITS, n_lists=1)
    with pytest.raises(ValueError):
        assemble([], UNITS, n_lists=1, articles=-1)


def test_evidence_score_ceiling_depends_on_the_number_of_lists():
    """Build specs, Context assembly and abstention, item 6 (found 2026-11-15). The same best
    case, one unit ranked first by both lists of one query, scores 2/61 fused. Divided by
    the most any unit could score (lists x 1/61): R1's 2 lists 1.00, R2's 3 lists 0.67, R3's
    7 lists (three sub-queries and links) 0.29. So one threshold can't serve every route;
    `config.check_abstain` refuses a threshold until P4.5 fixes the score."""
    from fractions import Fraction

    from lexroute.assemble import Fused, evidence_score

    top = [Fused("CC-9001", Fraction(2, 61), 1, ("a", "b"))]
    assert evidence_score(top, 2) == pytest.approx(1.0)
    assert evidence_score(top, 3) == pytest.approx(2 / 3)
    assert evidence_score(top, 7) == pytest.approx(2 / 7)
