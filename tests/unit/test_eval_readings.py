"""The M0.2 readings (Build specs: The M0.2 readings) and `score --step`. Hand-computed on a
hand-made registry, logs and FAKE seeds."""

from pathlib import Path

import pytest

from lexroute import cli, io, registry
from lexroute.eval import readings, scoring
from lexroute.generate import RunLog
from lexroute.schemas import RegistryRow, RetrievedItem, RunLogLine, Seed

V = "vt"
GEMMA, QWEN = "gemma-4-31b", "qwen-3.6-27b"
NO = "INSUFFICIENT: FAKE the sources do not cover this."


def seed(sid, gold, *, level="L1", oos=False):
    return Seed.model_validate({
        "seed_id": sid, "split": "m0", "out_of_scope": oos,
        "spec": {"writer": "glm-5.2", "level": level, "persona": "tenant",
                 "question_type": "definition", "fil_band_target": "mid"},
        "questions": {"EN": {"question_id": f"{sid}-EN", "text": "FAKE"},
                      "FIL": {"question_id": f"{sid}-FIL", "text": "FAKE", "cs_band": "mid"}},
        "checks": {"status": "PASS"}, "gold": {"statutes": gold},
    })  # fmt: skip


def item(uid, rank, lst):
    return RetrievedItem(unit_id=uid, score=1.0 / rank, rank=rank, list=lst)


# bm25 [CC-9002, CC-9001], dense [CC-9001]: fused CC-9001 first, CC-9002 second; CC-9003 absent.
LISTS = [item("CC-9002", 1, "bm25"), item("CC-9001", 2, "bm25"), item("CC-9001", 1, "dense")]
FOUND_9003 = [item("CC-9003", 1, "dense")]
QIDS = ["S0001-EN", "S0001-FIL", "S0002-EN", "S0002-FIL", "S0003-EN", "S0003-FIL"]


def line(run_id, cond, qid, *, retrieved=LISTS, answer="FAKE answer [CC-9001]."):
    return RunLogLine(
        run_id=run_id, condition=cond, split="m0", question_id=qid, seed_id=qid.split("-")[0],
        lang=qid.split("-")[1], route="none" if cond in ("C0", "C1") else "R1",
        retrieved=[] if cond == "C0" else list(retrieved), answer=answer, hardware="cpu",
    )  # fmt: skip


def add(run_id, cond, gen, lines, *, step="M0.1"):
    row = RegistryRow(
        run_id=run_id, condition=cond, split="m0", step=step, code_tag="x", config_path="c",
        config_sha256="0" * 64, corpus_version=V, questions_version=V, index_version=V,
        generator=gen, generator_version="x", hardware="cpu", status="running",
    )  # fmt: skip
    registry.add_run("runs/registry.csv", row)
    registry.update_status("runs/registry.csv", run_id, "done")
    log = RunLog(Path("runs") / f"{run_id}.jsonl")
    for x in lines:
        log.append(x)


@pytest.fixture
def ws():
    """Two generators: C0, C1, C2 each, and a C2 rerun for Gemma; a load check and a P3.9
    run that must be left out. Qwen's C1 finds S0002's gold (CC-9003) for its English
    question only, so C1's identity check fails on S0002-EN."""
    io.write_jsonl(Path("data") / f"questions_{V}.jsonl", [
        seed("S0001", ["CC-9001"], level="L2"), seed("S0002", ["CC-9003"]),
        seed("S0003", [], oos=True),
    ])  # fmt: skip
    registry.init("runs/registry.csv")
    add("LC", "C2", GEMMA, [line("LC", "C2", "S0001-EN")], step="load-check")
    add("OLD", "C2", GEMMA, [line("OLD", "C2", q) for q in QIDS], step="P3.9")
    for gen, tag in ((GEMMA, "g"), (QWEN, "q")):
        add(f"C0{tag}", "C0", gen, [
            line(f"C0{tag}", "C0", q, answer=NO if q.startswith("S0003") else "FAKE")
            for q in QIDS
        ])  # fmt: skip
        add(f"C1{tag}", "C1", gen, [
            line(f"C1{tag}", "C1", q,
                 retrieved=FOUND_9003 if (tag, q) == ("q", "S0002-EN") else LISTS,
                 answer=NO if q in ("S0002-EN", "S0003-EN", "S0003-FIL") else "FAKE")
            for q in QIDS
        ])  # fmt: skip
        add(f"C2{tag}", "C2", gen, [line(f"C2{tag}", "C2", q) for q in QIDS])
    add("C2g_rerun", "C2", GEMMA, [line("C2g_rerun", "C2", q, answer=NO) for q in QIDS])
    return Path("runs")


# score --step ----------------------------------------------------------------------------


def test_score_step_takes_only_that_steps_runs(ws):
    out = scoring.write("retrieval", "m0", step="M0.1", say=lambda s: None)
    got = {r.run_id for r in io.read_csv(out, scoring.RetrievalScore)}
    assert got == {"C1g", "C1q", "C2g", "C2q", "C2g_rerun"}  # C0 has no retrieval rows
    assert len(io.read_csv(out, scoring.RetrievalScore)) == 5 * 6


def test_score_step_refusals(ws):
    with pytest.raises(scoring.ScoreError, match="not both"):
        scoring.write("retrieval", "m0", ["C1g"], step="M0.1")
    with pytest.raises(scoring.ScoreError, match="with step M9"):
        scoring.write("retrieval", "m0", step="M9")


def test_score_step_on_the_command_line(ws, capsys):
    assert cli.main(["score", "citations", "--version", "m0", "--step", "M0.1"]) == 1
    assert "statutes_vt.jsonl" in capsys.readouterr().err  # no corpus here: the step is read
    assert cli.main(["score", "retrieval", "--version", "m0", "--step", "M0.1"]) == 0
    assert "30 rows from 7 runs" in capsys.readouterr().out  # C0 counts, with no rows


# Main runs and reruns --------------------------------------------------------------------


def test_main_runs_and_reruns(ws):
    runs = readings.m0_runs(registry.read("runs/registry.csv"), "M0.1")
    assert [r.run_id for r in runs.main] == ["C0g", "C1g", "C2g", "C0q", "C1q", "C2q"]
    assert [r.run_id for r in runs.reruns] == ["C2g_rerun"]
    assert runs.generators == [GEMMA, QWEN]
    with pytest.raises(scoring.ScoreError, match="no done m0 runs with step M9"):
        readings.m0_runs(registry.read("runs/registry.csv"), "M9")


def test_helpers():
    assert readings.share(36, 116) == "31% (36/116)"
    assert readings.share(0, 0) == "–"
    assert readings.mean([1.0, 0.0, 0.5]) == "0.50"
    assert readings.mean([]) == "–"


# The retrieval reading -------------------------------------------------------------------


def test_the_retrieval_reading_hand_computed(ws):
    """In-scope: S0001 (L2, gold CC-9001, fused rank 1: R@5 = R@10 = 1) and S0002 (L1, gold
    CC-9003, never retrieved: 0), except Qwen's C1 S0002-EN, which finds CC-9003 (1).
    Gemma C1 EN all: (1 + 0) / 2 = 0.50; Qwen C1 EN all: (1 + 1) / 2 = 1.00; EN L1: Gemma
    0.00, Qwen 1.00. Recall@5 over all four in-scope questions: Gemma C1 0.25 + … = 2/4 =
    0.50, Qwen C1 3/4 = 0.75; C2 0.50 for both. The rerun's rows are not counted."""
    scoring.write("retrieval", "m0", step="M0.1", say=lambda s: None)
    text = readings.build("m0", "M0.1")
    assert "| C1 | EN | all | 2 | 0.50 / 0.50 | 1.00 / 1.00 |" in text
    assert "| C1 | EN | L1 | 1 | 0.00 / 0.00 | 1.00 / 1.00 |" in text
    assert "| C1 | EN | L2 | 1 | 1.00 / 1.00 | 1.00 / 1.00 |" in text
    assert "| C1 | FIL | all | 2 | 0.50 / 0.50 | 0.50 / 0.50 |" in text
    assert "| C2 | EN | L3 | 0 | – / – | – / – |" in text
    assert "| C1 | 4 | 0.50 | 0.75 |" in text
    assert "| C2 | 4 | 0.50 | 0.50 |" in text
    assert "| C3 | 0 | – | – |" in text
    assert "- C1: 3 of 4 questions the same under all 2 generators. **Differ:** vt:S0002-EN" \
        in text  # fmt: skip
    assert "- C2: 4 of 4 questions the same under all 2 generators" in text
    assert "reruns: 1 (not used in these tables)" in text
    assert "scores/retrieval_m0.csv` sha256" in text


def test_a_generator_missing_a_question_fails_the_identity_check(ws):
    add("C1x", "C1", "sea-lion-v4.5-27b", [line("C1x", "C1", "S0001-EN")])
    scoring.write("retrieval", "m0", step="M0.1", say=lambda s: None)
    text = readings.build("m0", "M0.1")
    assert "| C1 | EN | all | 2/2/1 |" in text  # n per generator when they differ
    assert "- C1: 1 of 4 questions the same under all 3 generators" in text


def test_more_than_ten_differences_are_cut(ws):
    runs = readings.M0Runs(main=[], reruns=[])
    assert readings.retrieval_section(runs, [])[-1].endswith("all 0 generators")
    rows = [registry.get("runs/registry.csv", r) for r in ("C1g", "C1q")]
    runs = readings.M0Runs(main=rows, reruns=[])
    scores = [
        scoring.RetrievalScore(run_id=rid, question_id=f"S{i:04d}-EN", condition="C1",
                               lang="EN", level="L1", recall_at_5=float(rid == "C1g"),
                               recall_at_10=0.0, ndcg_at_10=0.0, mrr=0.0)
        for rid in ("C1g", "C1q") for i in range(12)
    ]  # fmt: skip
    out = readings.retrieval_section(runs, scores)
    assert out[-2].startswith("- C1: 0 of 12") and out[-2].endswith(" …")


def test_without_the_retrieval_file_the_report_says_how_to_make_it(ws):
    text = readings.build("m0", "M0.1")
    assert "## Retrieval" not in text
    assert "not found: run `lexroute score retrieval --version m0 --step M0.1`" in text


# The INSUFFICIENT share ------------------------------------------------------------------


def test_the_insufficient_share_hand_computed(ws):
    """In-scope: four questions per run. C1: S0002-EN says INSUFFICIENT (1/4 = 25%), and
    both out-of-scope questions do (2/2). C0: only the out-of-scope ones (0/4, 2/2). C2: none
    (the rerun's all-INSUFFICIENT answers are not counted)."""
    text = readings.build("m0", "M0.1")
    assert "| C0 | 0% (0/4) | 0% (0/4) | 2/2 | 2/2 |" in text
    assert "| C1 | 25% (1/4) | 25% (1/4) | 2/2 | 2/2 |" in text
    assert "| C2 | 0% (0/4) | 0% (0/4) | 0/2 | 0/2 |" in text


def test_leading_spaces_and_a_missing_answer(ws):
    add("C3g", "C3", GEMMA, [
        line("C3g", "C3", "S0001-EN", answer="  " + NO),
        line("C3g", "C3", "S0001-FIL", answer=None),
    ])  # fmt: skip
    text = readings.build("m0", "M0.1")
    assert "| C3 | 50% (1/2) | – | 0/0 |" not in text
    assert "| C3 | 50% (1/2) | – | – | – |" in text


def test_a_failed_question_is_refused(ws):
    log = RunLog(Path("runs") / "C2q.jsonl")
    log.append(line("C2q", "C2", "S0001-EN").model_copy(update={"error": "boom"}))
    with pytest.raises(scoring.ScoreError, match="C2q is not done: 1 questions failed"):
        readings.build("m0", "M0.1")


# The command -----------------------------------------------------------------------------


def test_the_command_writes_and_rewrites(ws, capsys):
    assert cli.main(["report", "m0", "--dry-run"]) == 0
    assert "write scores/m0_readings_m0.md" in capsys.readouterr().out
    assert not Path("scores").exists()
    assert cli.main(["report", "m0"]) == 0
    first = Path("scores/m0_readings_m0.md").read_text()
    assert "## Retrieval" not in first
    assert "wrote scores/m0_readings_m0.md" in capsys.readouterr().out
    assert cli.main(["score", "retrieval", "--version", "m0", "--step", "M0.1"]) == 0
    assert cli.main(["report", "m0"]) == 0  # a report: rebuilt, not refused
    assert "## Retrieval" in Path("scores/m0_readings_m0.md").read_text()
    assert cli.main(["report", "m0", "--step", "M9"]) == 1
    assert "no done m0 runs with step M9" in capsys.readouterr().err
