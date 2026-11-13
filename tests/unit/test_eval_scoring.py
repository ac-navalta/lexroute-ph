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
