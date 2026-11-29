"""The demo's built-in samples: the draw and the rebuild of a stored answer (Build specs: demo,
Built-in samples). Hand-computed values; FAKE units from the small fixture corpus."""

import json
from fractions import Fraction

import pytest
from conftest import load_corpus_small

from lexroute import demo, demo_samples
from lexroute.demo_samples import Candidate, SampleError, draw, logged_choice, rebuild
from lexroute.features import Features, query_features
from lexroute.schemas import LlmCall, RetrievedItem, RunLogLine


def cand(sid, lang, route, qv="v0b"):
    return Candidate(qv, sid, f"{sid}-{lang}", lang, route)


# The draw ------------------------------------------------------------------------------------


def test_the_cells_come_in_order_and_the_ids_follow():
    """One question per cell; the cells R1 EN, R1 FIL, R2 EN, R2 FIL, R3 EN, R3 FIL."""
    pool = [
        cand("S0006", "FIL", "R3"), cand("S0005", "EN", "R3"), cand("S0004", "FIL", "R2"),
        cand("S0003", "EN", "R2"), cand("S0002", "FIL", "R1"), cand("S0001", "EN", "R1"),
    ]  # fmt: skip
    got, short = draw(pool, 1)
    assert [(sid, c.seed_id) for sid, c in got] == [
        ("S01", "S0001"), ("S02", "S0002"), ("S03", "S0003"),
        ("S04", "S0004"), ("S05", "S0005"), ("S06", "S0006"),
    ]  # fmt: skip
    assert short == []


def test_within_a_cell_the_sorted_pool_is_shuffled_with_the_project_seed():
    """Random(2026) shuffles [0, 1, 2, 3, 4] to [1, 4, 3, 2, 0]: in the sorted pool S0001...
    S0005, the first two after the shuffle are S0002 and S0005, whatever order they came in.
    A seed of another question version sorts after."""
    pool = [cand(f"S{i:04d}", "EN", "R1") for i in (5, 3, 1, 4, 2)]
    got, _ = draw(pool, 2)
    assert [c.seed_id for _, c in got] == ["S0002", "S0005"]
    again, _ = draw(list(reversed(pool)), 2)
    assert again == got


def test_one_shuffler_runs_through_the_cells_in_order():
    """R1 EN holds 3, R1 FIL 2: Random(2026) shuffles [0, 1, 2] to [2, 1, 0], then the same
    generator shuffles [0, 1] to [1, 0]."""
    pool = [cand("S0001", "EN", "R1"), cand("S0002", "EN", "R1"), cand("S0003", "EN", "R1"),
            cand("S0001", "FIL", "R1"), cand("S0002", "FIL", "R1")]  # fmt: skip
    got, short = draw(pool, 1)
    assert [c.question_id for _, c in got] == ["S0003-EN", "S0002-FIL"]
    assert short == ["R2 · English 0 of 1", "R2 · Filipino 0 of 1", "R3 · English 0 of 1",
                     "R3 · Filipino 0 of 1"]  # fmt: skip


def test_a_short_cell_is_filled_as_far_as_it_goes():
    got, short = draw([cand("S0001", "FIL", "R2")], 2)
    assert [(sid, c.question_id) for sid, c in got] == [("S01", "S0001-FIL")]
    assert "R2 · Filipino 1 of 2" in short and len(short) == 6


def test_per_cell_must_be_positive():
    with pytest.raises(SampleError, match="--per-cell must be at least 1"):
        draw([], 0)


def test_the_rule_says_how_it_was_drawn():
    text = demo_samples.rule_text(2, ["C1", "C5"], "gemma-4-31b", "M0.1")
    assert text == (
        "Drawn, not picked: 2 per route and language (the route C5 took), from every in-scope "
        "question of step M0.1 whose seed has both answers graded by the judge under C1, C5 "
        "with gemma-4-31b; sorted by question version and seed, shuffled with the project "
        "seed (2026). Every grade is kept, right or wrong."
    )


# The route and its reason, from the log ---------------------------------------------------------


EN = "FAKE: when must the rupati kupapo the roto?"


def line(cond, route, *, retrieved=(), features=None, confidence=None, **kw):
    return RunLogLine(
        run_id="r", condition=cond, split="m0", question_id="S0001-EN", question=EN,
        seed_id="S0001", lang="EN", route=route, retrieved=list(retrieved), features=features,
        router_confidence=confidence, hardware="cpu", **kw,
    )  # fmt: skip


def item(uid, rank, lst, score=1.0):
    return RetrievedItem(unit_id=uid, score=score, rank=rank, list=lst)


ONE = [item("u", 1, "dense")]


@pytest.mark.parametrize(
    ("ln", "code", "logged", "rule"),
    [
        (line("C0", "none"), "none", "none", "closed book"),
        (line("C1", "none", retrieved=ONE), "R1", "none",
         "conventional RAG: dense on the question"),
        (line("C3", "R2", retrieved=ONE), "R2", "R2", "always R2"),
        (line("C6", "R3", retrieved=ONE, confidence=0.8), "R3", "R3",
         "learned router, confidence 0.80"),
        (line("C5", "R1", retrieved=ONE, features=Features(query_features(EN)).as_dict()),
         "R1", "R1", "English"),
        # A route the rule would not give now (the code changed since the run): as logged.
        (line("C5", "R2", retrieved=ONE, features=Features(query_features(EN)).as_dict()),
         "R2", "R2", "R2 as logged"),
    ],
)  # fmt: skip
def test_logged_choice(ln, code, logged, rule):
    c = logged_choice(ln)
    assert (c.code, c.logged, c.rule) == (code, logged, rule)


# A stored answer, rebuilt ------------------------------------------------------------------------


@pytest.fixture
def records():
    statutes, passages = load_corpus_small()
    return {u.unit_id: u for u in [*statutes, *passages]}


def test_rebuild_by_hand(records):
    """bm25 [A, B], dense [B]; per_list_k is the longest list, 2; k = 60. B: 1/62 + 1/61,
    A: 1/61, so B is first. Evidence = B / (2 lists x 1/61) = 123/124 = 0.99. The context is
    the logged units, in the logged order."""
    a, b = list(records)[:2]
    ln = line(
        "C2", "R1", retrieved=[item(a, 1, "bm25", 9.0), item(b, 2, "bm25", 7.0),
                               item(b, 1, "dense", 0.5)],
        context_units=[b, a], answer=f"FAKE [{records[b].cite_id}] [CC-0000]",
        citations=[records[b].cite_id, "CC-0000"], retrieval_ops=2, router_ms=0, total_ms=1500,
        llm_calls=[LlmCall(purpose="answer", model="m", prompt_version="answer_v2",
                           tokens_in=10, tokens_out=5, latency_ms=1200)],
    )  # fmt: skip
    r = rebuild(ln, records)
    assert [f.unit_id for f in r.route.fused] == [b, a]
    assert r.route.fused[0].score == Fraction(1, 62) + Fraction(1, 61)
    assert [x.name for x in r.route.lists] == ["bm25", "dense"]
    assert r.route.lists[0].scores == (9.0, 7.0)
    assert r.assembly.evidence_score == pytest.approx(123 / 124)
    assert r.assembly.context_units == [b, a] and not r.assembly.abstained
    st = demo.stages(r, records)
    assert st["router"] == {"route": "R1", "name": "Single-step hybrid search",
                            "reason": "always R1"}  # fmt: skip
    assert st["context"]["evidence"] == 0.99
    assert [f["cite_id"] for f in st["found"]] == [records[b].cite_id, records[a].cite_id]
    assert st["found"][0]["found_by"] == [{"list": "bm25", "rank": 2}, {"list": "dense", "rank": 1}]
    assert st["answer"]["seconds"] == 1.2
    assert st["answer"]["citations"] == [
        {"id": records[b].cite_id, "in_context": True, "exists": True},
        {"id": "CC-0000", "in_context": False, "exists": False},
    ]
    assert st["cost"] == {"llm_calls": 1, "searches": 2, "router_ms": 0, "total_s": 1.5}


def test_rebuild_closed_book(records):
    r = rebuild(line("C0", "none", answer="FAKE"), records)
    assert r.route is None and r.assembly is None and r.answer.call is None
    st = demo.stages(r, None)
    assert st["router"]["route"] == "none" and st["found"] == [] and st["context"] is None
    assert st["answer"]["seconds"] is None


# Reading the file ------------------------------------------------------------------------------


def test_read_samples_refuses_a_bad_file(tmp_path):
    with pytest.raises(SampleError, match="not found"):
        demo_samples.read_samples(tmp_path / "none.jsonl")
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(SampleError, match="holds no samples"):
        demo_samples.read_samples(empty)
    bad = tmp_path / "bad.jsonl"
    bad.write_text(json.dumps({"sample": "S01"}) + "\n", encoding="utf-8")
    with pytest.raises(SampleError, match="line 1: no question, lang, route"):
        demo_samples.read_samples(bad)
