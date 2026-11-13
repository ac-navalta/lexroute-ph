"""Route R1 and C1 on the FAKE fixture corpus (Build specs: Route mechanics; P3.2).

The BM25 index is built in memory from `tests/fixtures/corpus_small.jsonl`; the dense index
uses the hashed bag-of-words FakeEncoder (conftest) in place of bge-m3. The fixture
questions are made of one unit's FAKE words, so that unit must come first.
"""

from fractions import Fraction
from pathlib import Path

import pytest
from conftest import FakeEncoder, load_corpus_small

from lexroute.assemble import assemble, evidence_score
from lexroute.config import load_config
from lexroute.features import features
from lexroute.index import passage_unit, statute_unit
from lexroute.index.bm25 import Bm25Index, build
from lexroute.index.dense import DenseIndex
from lexroute.routes import Searcher, r1
from lexroute.schemas import RunLogLine

CONFIGS = Path(__file__).resolve().parents[2] / "configs"

# (question, the unit it is made from). FAKE words from the fixture corpus.
FIXTURE_QUESTIONS = [
    ("FAKE: when must the rupati kupapo the roto and pay the finavo to the tesa?", "CC-9001"),
    ("FAKE: did the bedavo rodi the loli without the consent of the bavu?", "GR-000001:ruling:1"),
    ("FAKE: pwede ba i-belo ng ziguge ang boke kahit may kagima?", "CC-9015"),  # Taglish shape
    ("FAKE: the davavi of a fatone wants to gobe the lifo", "CC-9027"),
]


@pytest.fixture(scope="module")
def corpus():
    statutes, passages = load_corpus_small()
    units = [statute_unit(s) for s in statutes] + [passage_unit(p) for p in passages]
    records = {r.unit_id: r for r in [*statutes, *passages]}
    enc = FakeEncoder()
    bm25 = Bm25Index.from_build(build(units))
    emb = enc.encode([u.text for u in units])
    dense = DenseIndex([u.unit_id for u in units], [u.cite_id for u in units], emb, enc.info())
    return {"units": units, "records": records, "bm25": bm25, "dense": dense, "enc": enc}


def searcher(corpus, config="c2", **retrieval):
    cfg = load_config(CONFIGS / f"{config}.yaml").config.retrieval.model_copy(update=retrieval)
    return Searcher(cfg, bm25=corpus["bm25"], dense=corpus["dense"], encoder=corpus["enc"])


@pytest.mark.parametrize(("question", "expected"), FIXTURE_QUESTIONS)
def test_fixture_questions_retrieve_their_unit_first(corpus, question, expected):
    """Runbook P3.2, done when: the fixture questions retrieve their expected units."""
    r = r1.run(question, searcher(corpus))
    assert r.list_ids("bm25")[0] == expected
    assert r.list_ids("dense")[0] == expected
    assert r.fused[0].unit_id == expected
    # Both lists agree on rank 1, so the top fused score is the highest possible, 2/61.
    assert r.fused[0].score == Fraction(2, 61)


def test_r1_lists_shape(corpus):
    r = r1.run(FIXTURE_QUESTIONS[0][0], searcher(corpus))
    assert r.route == "R1"
    assert [x.name for x in r.lists] == ["bm25", "dense"]
    assert r.retrieval_ops == 2 and r.n_lists == 2 and r.llm_calls == []
    for lst in r.lists:
        assert len(lst.unit_ids) <= 20  # retrieval.per_list_k
        assert len(set(lst.unit_ids)) == len(lst.unit_ids)
        assert list(lst.scores) == sorted(lst.scores, reverse=True)
    # The fused ranking holds every unit of either list once, nothing else.
    assert {f.unit_id for f in r.fused} == set(r.list_ids("bm25")) | set(r.list_ids("dense"))


def test_retrieved_items_fit_the_run_log(corpus):
    r = r1.run(FIXTURE_QUESTIONS[0][0], searcher(corpus))
    items = r.retrieved()
    assert [i.rank for i in items if i.list_ == "bm25"] == list(
        range(1, len(r.lists[0].unit_ids) + 1)
    )
    line = RunLogLine(
        run_id="C2_m0_20261113_0000000",
        condition="C2",
        split="m0",
        question_id="S0001-EN",
        seed_id="S0001",
        lang="EN",
        route="R1",
        retrieved=items,
        hardware="cpu",
    )
    dumped = line.model_dump(by_alias=True)
    assert dumped["retrieved"][0] == {
        "unit_id": "CC-9001",
        "score": items[0].score,
        "rank": 1,
        "list": "bm25",
    }
    assert RunLogLine.model_validate(dumped) == line


def test_per_list_k_comes_from_the_config(corpus):
    r = r1.run(FIXTURE_QUESTIONS[0][0], searcher(corpus, per_list_k=5))
    assert [len(x.unit_ids) for x in r.lists] == [5, 5]
    assert len(r.fused) <= 10


def test_bm25_k1_and_b_come_from_the_config(corpus):
    q = FIXTURE_QUESTIONS[0][0]
    default = r1.run(q, searcher(corpus)).lists[0].scores
    no_length_norm = r1.run(q, searcher(corpus, bm25_b=0.0)).lists[0].scores
    assert default != no_length_norm


# C1: R1's code in dense-only mode (decided 2026-11-13) -----------------------------------


def test_c1_makes_only_the_dense_list(corpus):
    r = r1.run(FIXTURE_QUESTIONS[0][0], searcher(corpus, "c1"))
    assert [x.name for x in r.lists] == ["dense"]
    assert r.retrieval_ops == 1 and r.n_lists == 1


@pytest.mark.parametrize(("question", "_"), FIXTURE_QUESTIONS)
def test_c1_ranking_is_the_dense_ranking_exactly(corpus, question, _):
    """RRF over one list is 1/(60 + rank), strictly decreasing: the order can't change,
    ties in the dense scores included (they are already broken by unit_id)."""
    r = r1.run(question, searcher(corpus, "c1"))
    assert [f.unit_id for f in r.fused] == r.list_ids("dense")
    plain = r1.run(question, searcher(corpus)).list_ids("dense")
    assert r.list_ids("dense") == plain  # the same dense search as C2's


def test_c1_evidence_score_is_always_1(corpus):
    """Pinned for P4.5 (an open question): with one list the top unit is always rank 1, so
    the rank-based evidence score is 1/61 / (1 x 1/61) = 1 for every question."""
    for question, _ in [*FIXTURE_QUESTIONS, ("FAKE: zzz qqq nothing matches", None)]:
        r = r1.run(question, searcher(corpus, "c1"))
        assert evidence_score(r.fused, r.n_lists) == 1.0


# R1 feeds the probe and the assembler ------------------------------------------------------


def test_r1_lists_are_the_probe(corpus):
    q = FIXTURE_QUESTIONS[0][0]
    r = r1.run(q, searcher(corpus))
    units = {u.unit_id: u for u in corpus["units"]}
    f = features(q, bm25=r.list_ids("bm25"), dense=r.list_ids("dense"), units=units).as_dict()
    assert f["probe_top1"] == pytest.approx(2 / 61)
    assert f["probe_gap12"] == pytest.approx(float(r.fused[0].score - r.fused[1].score))


def test_r1_into_the_assembler_keeps_the_budget(corpus):
    r = r1.run(FIXTURE_QUESTIONS[0][0], searcher(corpus))
    a = assemble(r.fused, corpus["records"], n_lists=r.n_lists, articles=5, passages=3)
    assert sum(e.type == "statute" for e in a.entries) <= 5
    assert sum(e.type == "decision" for e in a.entries) <= 3
    assert a.entries[0].unit_id == "CC-9001"
    # Every context entry is the corpus unit's own text.
    assert all(e.text == corpus["records"][e.unit_id].text for e in a.entries)
