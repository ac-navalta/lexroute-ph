"""The M0.2 readings (Build specs: The M0.2 readings) and `score --step`. Hand-computed on a
hand-made registry, logs and FAKE seeds."""

from pathlib import Path

import pytest

from lexroute import cli, io, registry
from lexroute.eval import readings, scoring
from lexroute.features import Features, QueryFeatures
from lexroute.generate import RunLog
from lexroute.schemas import LlmCall, RegistryRow, RetrievedItem, RunLogLine, Seed

V = "vt"
GEMMA, QWEN = "gemma-4-31b", "qwen-3.6-27b"
NO = "INSUFFICIENT: FAKE the sources do not cover this."


def seed(sid, gold, *, level="L1", oos=False, band="mid"):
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


# Cost (piece 2) --------------------------------------------------------------------------


def call(t_in, t_out, thinking=0, purpose="answer"):
    return LlmCall(purpose=purpose, model="x", prompt_version="answer_v2", tokens_in=t_in,
                   tokens_out=t_out, tokens_thinking=thinking, latency_ms=1)  # fmt: skip


def costed(run_id, cond, qid, ms, calls, ops):
    return line(run_id, cond, qid).model_copy(
        update={"total_ms": ms, "llm_calls": calls, "retrieval_ops": ops, "router_ms": 3}
    )


@pytest.fixture
def cws():
    """Gemma: C0, C2, C4 on two questions and a C2 rerun; Qwen: C0 only (no C2 to compare).

    C2: 10.0 s and 12.0 s; one call each, in 1,000 and 1,200, out 100 and 300 + 100 thinking;
    2 searches each. C4: 15.0 and 18.0 s; 2 calls (in 500 + 1,000, out 50 + 150) and 3 calls,
    one a retry (in 400 + 400 + 1,300, out 30 + 30 + 240); 7 searches each. C0: 5.0 and 7.0 s;
    in 300 each, out 100 and 200; no search. The rerun: 10.0 and 13.0 s."""
    io.write_jsonl(Path("data") / f"questions_{V}.jsonl", [
        seed("S0001", ["CC-9001"], level="L2"), seed("S0002", ["CC-9003"]),
    ])  # fmt: skip
    registry.init("runs/registry.csv")
    add("C0g", "C0", GEMMA, [
        costed("C0g", "C0", "S0001-EN", 5000, [call(300, 100)], 0),
        costed("C0g", "C0", "S0002-EN", 7000, [call(300, 200)], 0),
    ])  # fmt: skip
    add("C2g", "C2", GEMMA, [
        costed("C2g", "C2", "S0001-EN", 10000, [call(1000, 100)], 2),
        costed("C2g", "C2", "S0002-EN", 12000, [call(1200, 300, thinking=100)], 2),
    ])  # fmt: skip
    add("C4g", "C4", GEMMA, [
        costed("C4g", "C4", "S0001-EN", 15000,
               [call(500, 50, purpose="decompose"), call(1000, 150)], 7),
        costed("C4g", "C4", "S0002-EN", 18000,
               [call(400, 30, purpose="decompose"), call(400, 30, purpose="decompose"),
                call(1300, 240)], 7),
    ])  # fmt: skip
    add("C0q", "C0", QWEN, [costed("C0q", "C0", "S0001-EN", 4000, [call(300, 80)], 0)])
    add("C2g_rerun", "C2", GEMMA, [
        costed("C2g_rerun", "C2", "S0001-EN", 10000, [call(1000, 100)], 2),
        costed("C2g_rerun", "C2", "S0002-EN", 13000, [call(1200, 300)], 2),
    ])  # fmt: skip
    return Path("runs")


def test_cost_rows_hand_computed(cws):
    out = scoring.write("cost", "m0", step="M0.1", say=lambda s: None)
    got = {(r.run_id, r.question_id): r for r in io.read_csv(out, scoring.CostScore)}
    assert len(got) == 9  # C0 included, the rerun too
    r = got[("C2g", "S0002-EN")]
    assert (r.tokens_in, r.tokens_out, r.llm_calls) == (1200, 400, 1)  # thinking counted
    assert (r.retrieval_ops, r.router_ms, r.total_ms) == (2, 3, 12000)
    assert r.gpu_seconds == 12.0 and r.pesos is None
    r = got[("C4g", "S0002-EN")]
    assert (r.tokens_in, r.tokens_out, r.llm_calls) == (2100, 300, 3)  # the retry counts


def test_the_cost_reading_hand_computed(cws):
    """Gemma C2: 11.0 s, 1 call, 2 searches, in 1,100, out (100 + 400) / 2 = 250.
    C4: 16.5 s (×1.50), 2.50 calls (×2.50), 7.00 searches (×3.50), in (1,500 + 2,100) / 2 =
    1,800 (×1.64), out (200 + 300) / 2 = 250 (×1.00). C0: 6.0 s, in 300, out 150, no ratio.
    Qwen has no C2, so no ratio and no rerun pair. C2's rerun: (10 + 13) / 2 = 11.5 s."""
    scoring.write("cost", "m0", step="M0.1", say=lambda s: None)
    text = readings.build("m0", "M0.1")
    assert "| model | cond | n | seconds | calls | searches | tokens in | tokens out |" in text
    assert f"| {GEMMA} | C0 | 2 | 6.0 | 1.00 | 0.00 | 300 | 150 |" in text
    assert (f"| {GEMMA} | C2 | 2 | 11.0 ×1.00 | 1.00 ×1.00 | 2.00 ×1.00 | 1,100 ×1.00 "
            "| 250 ×1.00 |") in text  # fmt: skip
    assert (f"| {GEMMA} | C4 | 2 | 16.5 ×1.50 | 2.50 ×2.50 | 7.00 ×3.50 | 1,800 ×1.64 "
            "| 250 ×1.00 |") in text  # fmt: skip
    assert f"| {QWEN} | C0 | 1 | 4.0 | 1.00 | 0.00 | 300 | 80 |" in text
    assert f"| {QWEN} | C2 | 0 | – | – | – | – | – |" in text
    assert f"{GEMMA} 11.0 / 11.5 · {QWEN} – / –" in text
    assert "scores/cost_m0.csv` sha256" in text


def test_no_ratio_against_a_zero(cws):
    runs = readings.m0_runs(registry.read("runs/registry.csv"), "M0.1")
    zero = scoring.CostScore(run_id="C2g", question_id="S0001-EN", tokens_in=0, tokens_out=0,
                             llm_calls=0, retrieval_ops=0, router_ms=0, total_ms=0)  # fmt: skip
    out = "\n".join(readings.cost_section(runs, [zero]))
    assert f"| {GEMMA} | C2 | 1 | 0.0 | 0.00 | 0.00 | 0 | 0 |" in out


def test_without_the_cost_file_the_report_says_how_to_make_it(cws):
    text = readings.build("m0", "M0.1")
    assert "## Cost" not in text
    assert "not found: run `lexroute score cost --version m0 --step M0.1`" in text


# The rule router and repeats within one load (piece 3) -----------------------------------


def feats(lang, cs, tokens, conn, qtype="permission"):
    """A log line's `features`, written exactly as `run` writes them (`Features.as_dict`)."""
    q = QueryFeatures(lang=lang, cs_ratio=cs, n_tokens=tokens, n_clauses=1,
                      n_connectives=conn, n_legal_terms=0, has_article_ref=False,
                      qtype=qtype, connectives=("kung",) * conn)  # fmt: skip
    return Features(q).as_dict()


# question -> (logged route, features): R3 by words, by connectives, by both; R1 for English
# and for heavy code-switching; R2 for mostly Tagalog.
ROUTED = {
    "S0001-EN": ("R3", feats("en", 1.0, 32, 0)),
    "S0001-FIL": ("R3", feats("fil", 0.05, 12, 2)),
    "S0002-EN": ("R1", feats("en", 1.0, 10, 0)),
    "S0002-FIL": ("R1", feats("fil", 0.6, 10, 0)),
    "S0003-EN": ("R3", feats("en", 1.0, 35, 3)),
    "S0003-FIL": ("R2", feats("fil", 0.2, 8, 0)),
}


def routed(run_id, cond, qid, answer, route=None, features=None):
    r, f = ROUTED[qid]
    return line(run_id, cond, qid, answer=answer).model_copy(
        update={"route": route or r, "features": features or f}
    )


@pytest.fixture
def rws():
    """Seeds S0001 (L2, Filipino low), S0002 (L1, high), S0003 (L3, mid). Gemma: C5 and the
    three fixed routes, and a C2 rerun; Qwen: C5 and C2 only, and its S0003-FIL was read as
    English, so it went to R1.

    Gemma's fixed answers equal C5's except C2's S0002-FIL (`…-FIX`: differs at character
    11; the rerun has C5's text) and C4's S0003-EN (`A-S0003`: C5's text continues after
    character 7, so they differ from character 8)."""
    io.write_jsonl(Path("data") / f"questions_{V}.jsonl", [
        seed("S0001", ["CC-9001"], level="L2", band="low"),
        seed("S0002", ["CC-9003"], level="L1", band="high"),
        seed("S0003", ["CC-9002"], level="L3", band="mid"),
    ])  # fmt: skip
    registry.init("runs/registry.csv")
    ans = {q: f"A-{q}" for q in QIDS}
    add("C5g", "C5", GEMMA, [routed("C5g", "C5", q, ans[q]) for q in QIDS])
    fixed = {"C2": ("S0002-EN", "S0002-FIL"), "C3": ("S0003-FIL",),
             "C4": ("S0001-EN", "S0001-FIL", "S0003-EN")}  # fmt: skip
    odd = {("C2", "S0002-FIL"): "A-S0002-FIX", ("C4", "S0003-EN"): "A-S0003"}
    for cond, qs in fixed.items():
        add(f"{cond}g", cond, GEMMA, [routed(f"{cond}g", cond, q, odd.get((cond, q), ans[q]))
                                      for q in qs])  # fmt: skip
    q_fil = ("R1", feats("en", 0.2, 8, 0))
    add("C5q", "C5", QWEN, [
        routed("C5q", "C5", q, ans[q], *(q_fil if q == "S0003-FIL" else (None, None)))
        for q in QIDS
    ])  # fmt: skip
    add("C2q", "C2", QWEN, [routed("C2q", "C2", q, ans[q]) for q in ("S0002-EN", "S0002-FIL")])
    add("C2g_rerun", "C2", GEMMA, [routed("C2g_rerun", "C2", q, ans[q])
                                   for q in ("S0002-EN", "S0002-FIL")])  # fmt: skip
    return Path("runs")


def test_the_router_reading_hand_computed(rws):
    """Gemma: EN R1 1 (S0002), R3 2; FIL low R3 (S0001), mid R2 (S0003), high R1 (S0002);
    L1 R1 2, L2 R3 2, L3 R2 1 + R3 1; all 2 / 1 / 3. Qwen's S0003-FIL is R1 instead of R2."""
    text = readings.build("m0", "M0.1")
    assert f"| lang | band or level | {GEMMA} | {QWEN} |" in text
    assert "| EN | – | 1 / 0 / 2 | 1 / 0 / 2 |" in text
    assert "| FIL | low | 0 / 0 / 1 | 0 / 0 / 1 |" in text
    assert "| FIL | mid | 0 / 1 / 0 | 1 / 0 / 0 |" in text
    assert "| FIL | high | 1 / 0 / 0 | 1 / 0 / 0 |" in text
    assert "no band" not in text  # an empty row is left out
    assert "| all | L1 | 2 / 0 / 0 | 2 / 0 / 0 |" in text
    assert "| all | L3 | 0 / 1 / 1 | 1 / 0 / 1 |" in text
    assert "| all | all | 2 / 1 / 3 | 3 / 0 / 3 |" in text
    assert "- Same route under all 2 generators: 5 of 6 questions. **Differ:** vt:S0003-FIL" \
        in text  # fmt: skip
    assert (
        f"- {GEMMA}: why R3: connectives only 1, words only 1, both 1; the rule gives the "
        "logged route for 6 of 6; Filipino questions read as English: 0 of 3"
    ) in text
    assert (
        f"- {QWEN}: why R3: connectives only 1, words only 1, both 1; the rule gives the "
        "logged route for 6 of 6; Filipino questions read as English: 1 of 3"
    ) in text


def test_the_repeat_reading_hand_computed(rws):
    """Gemma: 6 C5 answers with a fixed-route partner; 4 identical. Qwen: only C2 ran, so
    only its R1 answers (S0002-EN, S0002-FIL, and S0003-FIL, which it sent to R1) compare,
    but C2 has no S0003-FIL: 2 of 2."""
    text = readings.build("m0", "M0.1")
    assert (
        f"- {GEMMA}: 4 of 6 identical. **Differ:** vt:S0002-FIL (R1, from character 11; "
        "same as C2's rerun: yes); vt:S0003-EN (R3, from character 8)"
    ) in text
    assert f"- {QWEN}: 2 of 2 identical" in text


def test_features_come_back_from_the_log_as_the_router_read_them():
    for qtype in ("definition", "other"):
        q = QueryFeatures(lang="fil", cs_ratio=0.2, n_tokens=8, n_clauses=2, n_connectives=1,
                          n_legal_terms=3, has_article_ref=True, qtype=qtype)  # fmt: skip
        assert readings.logged_features(Features(q).as_dict()) == q


def test_first_difference():
    assert readings.first_difference("abc", "abd") == 3
    assert readings.first_difference("ab", "abc") == 3
    assert readings.first_difference("", "x") == 1


def test_a_route_the_rule_would_not_give_and_a_line_without_features(rws):
    runs = readings.m0_runs(registry.read("runs/registry.csv"), "M0.1")
    logs = {r.run_id: scoring.latest_lines(Path("runs") / f"{r.run_id}.jsonl")
            for r in runs.main}  # fmt: skip
    seeds = {V: {s.seed_id: s for s in io.read_jsonl(Path("data") / f"questions_{V}.jsonl",
                                                       Seed)}}  # fmt: skip
    g = logs["C5g"]
    g[2] = g[2].model_copy(update={"route": "R2"})  # S0002-EN: English never goes to R2
    g[3] = g[3].model_copy(update={"features": None})
    out = "\n".join(readings.router_section(runs, logs, seeds))
    assert "the rule gives the logged route for 4 of 6 (**differ:** vt:S0002-EN, " \
        "vt:S0002-FIL (no features))" in out  # fmt: skip


def test_more_than_ten_routes_or_answers_differ(rws):
    rows = [registry.get("runs/registry.csv", r) for r in ("C5g", "C5q", "C2g", "C2q")]
    runs = readings.M0Runs(main=rows, reruns=[])
    many = [f"S{i:04d}-EN" for i in range(1, 13)]
    seeds = {V: {f"S{i:04d}": seed(f"S{i:04d}", []) for i in range(1, 13)}}

    def mk(rid, cond, route, answer):
        return [
            line(rid, cond, q, answer=f"{answer}{q}").model_copy(
                update={"route": route, "features": feats("en", 1.0, 10, 0)}
            )
            for q in many
        ]

    logs = {"C5g": mk("C5g", "C5", "R1", "a"), "C5q": mk("C5q", "C5", "R3", "a"),
            "C2g": mk("C2g", "C2", "R1", "b"), "C2q": mk("C2q", "C2", "R1", "b")}  # fmt: skip
    out = readings.router_section(runs, logs, seeds)
    assert any(x.startswith("- Same route under all 2 generators: 0 of 12") and
               x.endswith(" …") for x in out)  # fmt: skip
    out = readings.repeat_section(runs, logs)
    assert out[-2].startswith(f"- {GEMMA}: 0 of 12 identical") and out[-2].endswith(" …")
    assert out[-1] == f"- {QWEN}: 0 of 0 identical"  # its C5 chose R3; no C4 ran


def test_without_c5_both_sections_say_so(ws):
    text = readings.build("m0", "M0.1")
    assert text.count("No C5 main run.") == 2


# Decoding (MS4, piece 4) ---------------------------------------------------------------------

W20 = " ".join(f"w{i}" for i in range(20))  # 20 different FAKE words


def test_repeated_span_hand_computed():
    assert readings.repeated_span(" ".join([W20] * 3)) == (W20, 3)
    assert readings.repeated_span(" ".join([W20] * 2)) is None
    assert readings.repeated_span("") is None
    # A 5-word phrase said 12 times (60 words): "a…e" ×4 occurs at 0, 20 and 40 without
    # overlapping. Said 11 times (55 words), the last start is 35, so only 0 and 20: no loop.
    phrase = "ka kb kc kd ke"
    loop = readings.repeated_span(" ".join([phrase] * 12))
    assert loop == (" ".join([phrase] * 4), 3)
    assert readings.repeated_span(" ".join([phrase] * 11)) is None
    # As written: one changed letter case breaks the repeat.
    assert readings.repeated_span(" ".join([W20, W20, W20.upper()])) is None
    # The 10-word count, and a tie goes to the earliest span.
    w10 = " ".join(f"t{i}" for i in range(10))
    assert readings.repeated_span(" ".join([w10] * 3), 10) == (w10, 3)
    two = " ".join([w10] * 3 + [" ".join(f"u{i}" for i in range(10))] * 3)
    assert readings.repeated_span(two, 10) == (w10, 3)


def decoding_runs(answers_by_gen):
    """In-memory main runs: {generator: [(answer, finish_reason)]}, one C2 run each."""
    rows, logs = [], {}
    for g, answers in answers_by_gen.items():
        rid = f"C2_{g}"
        rows.append(RegistryRow(
            run_id=rid, condition="C2", split="m0", step="M0.1", code_tag="x",
            config_path="c", config_sha256="0" * 64, corpus_version=V, questions_version=V,
            index_version=V, generator=g, generator_version="x", hardware="cpu",
            status="done",
        ))  # fmt: skip
        logs[rid] = [
            line(rid, "C2", f"S{i:04d}-EN", answer=a).model_copy(update={"llm_calls": [
                call(10, 10, purpose="rewrite").model_copy(update={"finish_reason": "length"}),
                call(10, 10).model_copy(update={"finish_reason": fr}),
            ]})
            for i, (a, fr) in enumerate(answers, start=1)
        ]  # fmt: skip
    return readings.M0Runs(main=rows, reruns=[]), logs


def test_the_decoding_reading_keeps_greedy_at_2_percent():
    """50 answers, one loops: 2% is not over 2%. A helper call cut at its cap doesn't count:
    only the answer call's. The loop is shown with its span."""
    runs, logs = decoding_runs({GEMMA: [(" ".join([W20] * 3), "stop")] + [("FAKE", "stop")] * 49})
    out = "\n".join(readings.decoding_section(runs, logs))
    assert f"| {GEMMA} | 50 | 1 | 0 | 2% (1/50) |" in out
    assert f'- {GEMMA} {V}:S0001-EN (C2): "{W20}" ×3' in out
    assert "**Decision:** every generator ≤ 2%: keep temperature 0 (greedy)" in out
    assert f"3+ times: {GEMMA} 1" in out


def test_the_decoding_reading_switches_when_a_model_is_over():
    """Gemma: 6 loops of 10 (only 5 shown); Qwen: 1 answer cut at the cap of 2, and its other
    answer repeats only a 10-word span, which decides nothing."""
    w10 = " ".join(f"t{i}" for i in range(10))
    runs, logs = decoding_runs({
        GEMMA: [(" ".join([W20] * 3), "stop")] * 6 + [("FAKE", "stop")] * 4,
        QWEN: [("FAKE", "length"), (" ".join([w10] * 3), "stop")],
    })  # fmt: skip
    out = "\n".join(readings.decoding_section(runs, logs))
    assert f"| {GEMMA} | 10 | 6 | 0 | 60% (6/10) |" in out
    assert f"| {QWEN} | 2 | 0 | 1 | 50% (1/2) |" in out
    assert out.count(f"- {GEMMA} ") == 5
    assert (f"**Decision:** {GEMMA}, {QWEN} over 2%: switch to each model card's sampling "
            "settings with a fixed seed per question, and rerun (MS4)") in out  # fmt: skip
    assert f"3+ times: {GEMMA} 6, {QWEN} 1" in out


def test_the_report_has_the_decoding_section(ws):
    text = readings.build("m0", "M0.1")
    assert "## Decoding (MS4)" in text
    assert f"| {GEMMA} | 18 | 0 | 0 | 0% (0/18) |" in text  # C0, C1, C2 × 6 questions
