"""The score files from run logs (Build specs: Commands, score retrieval / score citations;
P3.7). Hand-computed on a hand-made registry, log and FAKE seeds."""

from pathlib import Path

import pytest
from conftest import write_corpus_small

from lexroute import cli, io, registry
from lexroute.eval import scoring
from lexroute.generate import RunLog
from lexroute.schemas import RegistryRow, RetrievedItem, RunLogLine, Seed

V = "vt"


def seed(sid, gold, *, band=None, oos=False, level="L1"):
    return Seed.model_validate({
        "seed_id": sid, "split": "m0", "out_of_scope": oos,
        "spec": {"writer": "glm-5.2", "level": level, "persona": "tenant",
                 "question_type": "definition", "fil_band_target": "mid"},
        "questions": {"EN": {"question_id": f"{sid}-EN", "text": "FAKE"},
                      "FIL": {"question_id": f"{sid}-FIL", "text": "FAKE", "cs_band": band}},
        "checks": {"status": "PASS"}, "gold": {"statutes": gold},
    })  # fmt: skip


def item(uid, rank, lst):
    return RetrievedItem(unit_id=uid, score=1.0 / rank, rank=rank, list=lst)


def line(run_id, qid, *, retrieved=(), answer="FAKE", context=(), error=None, cond="C2"):
    return RunLogLine(
        run_id=run_id, condition=cond, split="m0", question_id=qid, seed_id=qid.split("-")[0],
        lang=qid.split("-")[1], route="R1", retrieved=list(retrieved), answer=answer,
        context_units=list(context), hardware="cpu", error=error,
    )  # fmt: skip


def row(run_id, cond="C2", status="done", split="m0"):
    return RegistryRow(
        run_id=run_id, condition=cond, split=split, step="P3.9", code_tag="x", config_path="c",
        config_sha256="0" * 64, corpus_version=V, questions_version=V, index_version=V,
        generator="gemma-4-31b", generator_version="stub", hardware="cpu", status=status,
    )  # fmt: skip


@pytest.fixture
def ws():
    """data/ with the fixture corpus and three FAKE seeds; an empty registry."""
    write_corpus_small(Path("data"), V)
    io.write_jsonl(
        Path("data") / f"questions_{V}.jsonl",
        [seed("S0001", ["CC-9001"], band="mid", level="L2"), seed("S0002", ["CC-9003"]),
         seed("S0003", [], oos=True)],
    )  # fmt: skip
    registry.init("runs/registry.csv")
    return Path("runs")


def add(run_id, lines, **kw):
    registry.add_run(
        "runs/registry.csv", row(run_id, **kw).model_copy(update={"status": "running"})
    )
    if kw.get("status", "done") != "running":
        registry.update_status("runs/registry.csv", run_id, kw.get("status", "done"))
    log = RunLog(Path("runs") / f"{run_id}.jsonl")
    for x in lines:
        log.append(x)


# bm25 [CC-9002, CC-9001], dense [CC-9001]: CC-9001 = 1/62 + 1/61 > CC-9002 = 1/61.
LISTS = [item("CC-9002", 1, "bm25"), item("CC-9001", 2, "bm25"), item("CC-9001", 1, "dense")]


def test_retrieval_rows_hand_computed(ws):
    add("R_a", [
        line("R_a", "S0001-EN", retrieved=LISTS),
        line("R_a", "S0001-FIL", retrieved=LISTS),
        line("R_a", "S0002-EN", retrieved=LISTS),  # gold CC-9003 was not retrieved
        line("R_a", "S0003-EN", retrieved=LISTS),  # out of scope: no gold
    ])  # fmt: skip
    out = scoring.write("retrieval", "v9", say=lambda s: None)
    got = {(r.question_id): r for r in io.read_csv(out, scoring.RetrievalScore)}
    a = got["S0001-EN"]
    assert (a.recall_at_5, a.recall_at_10, a.ndcg_at_10, a.mrr) == (1.0, 1.0, 1.0, 1.0)
    assert a.level == "L2" and a.cs_band is None and a.condition == "C2"
    assert got["S0001-FIL"].cs_band == "mid"  # the Filipino question's band
    b = got["S0002-EN"]
    assert (b.recall_at_5, b.ndcg_at_10, b.mrr) == (0.0, 0.0, 0.0)
    c = got["S0003-EN"]
    assert (c.recall_at_5, c.mrr) == (None, None)


def test_c0_has_no_retrieval_rows(ws):
    add("R_c0", [line("R_c0", "S0001-EN", cond="C0")], cond="C0")
    add("R_c2", [line("R_c2", "S0001-EN", retrieved=LISTS)])
    out = scoring.write("retrieval", "v9", say=lambda s: None)
    assert [r.run_id for r in io.read_csv(out, scoring.RetrievalScore)] == ["R_c2"]


def test_citation_rows_hand_computed(ws):
    answer = "FAKE claim [CC-9001]. FAKE other [CC-9999]. FAKE ruling [GR-000001]."
    add("R_a", [line("R_a", "S0001-EN", answer=answer, context=["CC-9001"]),
                line("R_a", "S0003-EN", answer="INSUFFICIENT: FAKE.")])  # fmt: skip
    out = scoring.write("citations", "v9", say=lambda s: None)
    a, b = io.read_csv(out, scoring.CitationScore)
    # 3 cited; CC-9999 doesn't exist; only the statute counts as in force; one was in context.
    assert (a.n_cited, a.n_exist, a.n_in_force, a.n_in_context) == (3, 2, 1, 1)
    assert a.n_supported is None and a.precision is None  # support waits for P7.4
    assert a.recall == 1.0  # gold CC-9001 was cited
    assert (b.n_cited, b.recall) == (0, None)  # no gold


def test_only_done_non_test_runs_by_default(ws):
    add("R_done", [line("R_done", "S0001-EN", retrieved=LISTS)])
    add("R_running", [line("R_running", "S0001-EN", retrieved=LISTS)], status="running")
    add("R_test", [line("R_test", "S0001-EN", retrieved=LISTS)], split="test")
    out = scoring.write("retrieval", "v9", say=lambda s: None)
    assert {r.run_id for r in io.read_csv(out, scoring.RetrievalScore)} == {"R_done"}


def test_named_runs(ws):
    add("R_a", [line("R_a", "S0001-EN", retrieved=LISTS)])
    add("R_b", [line("R_b", "S0002-EN", retrieved=LISTS)])
    out = scoring.write("retrieval", "v9", ["R_b"], say=lambda s: None)
    assert [r.run_id for r in io.read_csv(out, scoring.RetrievalScore)] == ["R_b"]
    with pytest.raises(scoring.ScoreError, match=r"not in runs[\\/]registry.csv: R_x"):
        scoring.write("retrieval", "v8", ["R_x"])


def test_the_latest_line_per_question_counts(ws):
    add("R_a", [line("R_a", "S0001-EN", error="LLMError: FAKE"),
                line("R_a", "S0001-EN", retrieved=LISTS)])  # fmt: skip
    out = scoring.write("retrieval", "v9", say=lambda s: None)
    (r,) = io.read_csv(out, scoring.RetrievalScore)
    assert r.mrr == 1.0


@pytest.mark.parametrize(
    ("setup", "match"),
    [
        ("failed", "not done: 1 questions still failed"),
        ("test", "test-split run"),
        ("none", "no done runs"),
        ("nolog", "not found"),
    ],
)
def test_refusals(ws, setup, match):
    if setup == "failed":
        add("R_a", [line("R_a", "S0001-EN", error="LLMError: FAKE")])
    elif setup == "test":
        add("R_t", [line("R_t", "S0001-EN")], split="test")
    elif setup == "nolog":
        registry.add_run("runs/registry.csv", row("R_n").model_copy(update={"status": "running"}))
        registry.update_status("runs/registry.csv", "R_n", "done")
    ids = {"test": ["R_t"]}.get(setup)
    with pytest.raises(scoring.ScoreError, match=match):
        scoring.write("retrieval", "v9", ids)


def test_a_score_version_is_never_overwritten(ws):
    add("R_a", [line("R_a", "S0001-EN", retrieved=LISTS)])
    scoring.write("citations", "v9", say=lambda s: None)
    with pytest.raises(scoring.ScoreError, match="never overwritten"):
        scoring.write("citations", "v9")


def test_the_commands(ws, capsys):
    add("R_a", [line("R_a", "S0001-EN", retrieved=LISTS)])
    assert cli.main(["score", "retrieval", "--version", "v9", "--dry-run"]) == 0
    assert not Path("scores").exists()
    assert cli.main(["score", "retrieval", "--version", "v9"]) == 0
    assert "wrote scores" in capsys.readouterr().out
    assert cli.main(["score", "citations", "--version", "v9", "--runs", "R_a"]) == 0
    assert cli.main(["score", "citations", "--version", "v9"]) == 1
    assert "never overwritten" in capsys.readouterr().err


def test_the_dummy_row_and_stub_runs_are_left_out_unless_named(ws):
    add("R_real", [line("R_real", "S0001-EN", retrieved=LISTS)])
    dummy = row("R_dummy").model_copy(update={"notes": "dummy", "status": "running"})
    registry.add_run("runs/registry.csv", dummy)
    registry.update_status("runs/registry.csv", "R_dummy", "done")
    add("R_stub", [line("R_stub", "S0001-EN", retrieved=LISTS)])
    registry.update_status("runs/registry.csv", "R_stub", "done", notes="backend stub; overlay x")
    out = scoring.write("retrieval", "v9", say=lambda s: None)
    assert {r.run_id for r in io.read_csv(out, scoring.RetrievalScore)} == {"R_real"}
    out = scoring.write("retrieval", "v8", ["R_stub"], say=lambda s: None)
    assert {r.run_id for r in io.read_csv(out, scoring.RetrievalScore)} == {"R_stub"}


# The rescored ranking is the ranking the run fused (2026-11-15) -----------------------------


def test_a_legacy_r3_line_is_rescored_at_the_width_the_run_fused(ws):
    """Logs written before 2026-11-15 hold R3's `links` list uncut, although fusion cut it
    to per_list_k. Hand-made line with per_list_k 3 (the dense list's length):

    sub1_bm25 [A, B], sub1_dense [B, C, D], links [X, Y, Z, D] (D is the 4th link).
    Fused at 3 (the run): B = 1/62 + 1/61 first; A = 1/61, C = 1/62, X = 1/61, ...; D only
    has its dense rank 3 = 1/63, behind Y (1/62) and level with Z (1/63).
    With no cut, D would also get its 4th-link score 1/64: 1/63 + 1/64 beats A's 1/61, so
    D would jump to second place.
    Gold is D: at the run's width it is not in the top 5 (order B, A, X, C, Y, D, Z)."""
    from lexroute.assemble import rrf
    from lexroute.eval.retrieval import search_width

    ids = {"A": "CC-9001", "B": "CC-9002", "C": "CC-9004", "D": "CC-9003",
           "X": "CC-9005", "Y": "CC-9006", "Z": "CC-9007"}  # fmt: skip
    lists = {"sub1_bm25": "AB", "sub1_dense": "BCD", "links": "XYZD"}
    retrieved = [
        item(ids[u], rank, name) for name, us in lists.items() for rank, u in enumerate(us, 1)
    ]
    assert search_width(retrieved) == 3
    live = [f.unit_id for f in rrf({n: [ids[u] for u in us] for n, us in lists.items()}, 3)]
    assert live.index(ids["D"]) == 5  # sixth: outside the top 5
    uncut = [f.unit_id for f in rrf({n: [ids[u] for u in us] for n, us in lists.items()}, 99)]
    assert uncut.index(ids["D"]) == 1  # second, a ranking the run never had
    add("R_a", [line("R_a", "S0002-EN", retrieved=retrieved, cond="C4")], cond="C4")
    out = scoring.write("retrieval", "v9", say=lambda s: None)
    (r,) = io.read_csv(out, scoring.RetrievalScore)
    assert (r.recall_at_5, r.recall_at_10, r.mrr) == (0.0, 1.0, pytest.approx(1 / 6))


def test_search_width_reads_the_longest_search_list():
    from lexroute.eval.retrieval import search_width

    assert search_width([]) is None
    assert search_width([item("CC-9001", 1, "links")]) is None  # no search list to read
    assert search_width(LISTS) == 2  # bm25 has two units, dense one


def test_a_question_edited_after_its_run_is_reported(ws):
    """The log line holds the text the run asked; `score` says when the seed file differs."""
    same = line("R_a", "S0001-EN").model_copy(update={"question": "FAKE"})
    edited = line("R_a", "S0001-FIL").model_copy(update={"question": "FAKE, as first written"})
    old = line("R_a", "S0002-EN")  # a line from before the text was logged: not compared
    add("R_a", [same, edited, old])
    said = []
    scoring.write("citations", "v9", say=said.append)
    assert len(said) == 2 and said[1].startswith("note: 1 questions were edited")
    assert "R_a:S0001-FIL" in said[1]
