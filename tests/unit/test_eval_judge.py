"""Judge scoring at M0 (Build specs: Judge scoring at M0; The M0.2 readings, item 9).
The stub judge: every point covered when the graded answer cites a source, else missing."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import pytest
from test_eval_grading import seed
from test_eval_readings import GEMMA, add, line

from lexroute import cli, io, registry
from lexroute.eval import grading, judge, readings
from lexroute.llm import LLMResponse
from lexroute.llm.stub import StubBackend
from lexroute.questions import load_prompt
from lexroute.schemas import AnswerScore

V = "vt"
CITED, DECLINED = "FAKE answer [CC-9001].", "INSUFFICIENT: FAKE the sources do not cover this."
VALID = json.dumps({"points": [{"n": 2, "verdict": "partial"}, {"n": 1, "verdict": "covered"}],
                    "legally_wrong": False, "reason": "FAKE"})  # fmt: skip


@pytest.fixture
def ws():
    """Gemma: C0 and C2 on S0001 and S0002 (both languages), and a C2 rerun. C2 cites a source
    except on S0002-FIL; C0 declines everywhere; the rerun cites everywhere. 12 answers."""
    io.write_jsonl(Path("data") / f"questions_{V}.jsonl",
                   [seed("S0001", "L1"), seed("S0002", "L2")])  # fmt: skip
    registry.init("runs/registry.csv")
    qs = ["S0001-EN", "S0001-FIL", "S0002-EN", "S0002-FIL"]

    def lines(rid, cond, answer):
        return [line(rid, cond, q, answer=answer(q)).model_copy(
            update={"question": f"FAKE asked {q}"}) for q in qs]  # fmt: skip

    add("C0g", "C0", GEMMA, lines("C0g", "C0", lambda q: DECLINED))
    add("C2g", "C2", GEMMA, lines("C2g", "C2", lambda q: DECLINED if q == "S0002-FIL" else CITED))
    add("C2g_rerun", "C2", GEMMA, lines("C2g_rerun", "C2", lambda q: CITED))
    return Path("data")


def stub(**responses):
    return StubBackend(model="muse-glimmer-30b", responses=responses)


def rows(version=V):
    return io.read_csv(Path(f"scores/answers_{version}.csv"), AnswerScore)


def log(version=V):
    return judge.read_log(Path(f"scores/judge_calls_{version}.jsonl"))


# The prompt and the reply -------------------------------------------------------------------


def test_the_prompt(ws):
    it = judge.items_for("M0.1", data_dir=Path("data"), runs_dir=Path("runs"))[1]
    p = judge.build_prompt(load_prompt("judge_v1"), it)
    assert "QUESTION: FAKE asked S0001-FIL\n" in p  # the text the run logged
    assert "REFERENCE ANSWER: 1. FAKE point a of S0001 2. FAKE point b of S0001\n" in p
    assert "RUBRIC POINTS:\n1. FAKE point a of S0001\n2. FAKE point b of S0001\n" in p
    assert f"ANSWER TO GRADE:\n{DECLINED}\n" in p
    assert "CC-9001" not in p.split("ANSWER TO GRADE")[0]  # no source IDs on the points
    assert "{question}" not in p and "{answer}" not in p


def test_the_prompt_falls_back_to_the_seed_text(ws):
    it = judge.items_for("M0.1", data_dir=Path("data"), runs_dir=Path("runs"))[0]
    it = judge.Item(it.run_id, it.line.model_copy(update={"question": None, "answer": None}),
                    it.seed)  # fmt: skip
    p = judge.build_prompt(load_prompt("judge_v1"), it)
    assert "QUESTION: FAKE EN S0001\n" in p and "ANSWER TO GRADE:\n\n" in p


@pytest.mark.parametrize("reply, ok", [
    (VALID, True),  # points in any order, read by n
    ("Sure: " + VALID + " Done.", True),  # the first JSON object in the reply
    ("not json", False),
    ("[1, 2]", False),
    (json.dumps({"points": [{"n": 1, "verdict": "covered"}], "legally_wrong": False}), False),
    (json.dumps({"points": [{"n": 1, "verdict": "covered"}] * 2, "legally_wrong": False}), False),
    (json.dumps({"points": [{"n": 1, "verdict": "yes"}, {"n": 2, "verdict": "covered"}],
                 "legally_wrong": False}), False),
    (json.dumps({"points": [{"n": 1, "verdict": "covered"}, {"n": 3, "verdict": "covered"}],
                 "legally_wrong": False}), False),
    (json.dumps({"points": [{"n": True, "verdict": "covered"}, {"n": 2, "verdict": "covered"}],
                 "legally_wrong": False}), False),
    (json.dumps({"points": ["covered", "covered"], "legally_wrong": False}), False),
    (json.dumps({"points": "covered", "legally_wrong": False}), False),
    (json.dumps({"points": [{"n": 1, "verdict": "covered"}, {"n": 2, "verdict": "covered"}],
                 "legally_wrong": "no"}), False),
])  # fmt: skip
def test_read_verdict(reply, ok):
    v = judge.read_verdict(reply, 2)
    assert (v is not None) == ok
    if reply == VALID:
        assert v == {"points": ["covered", "partial"], "legally_wrong": False}
        assert not judge.correct(v)


# Replies shaped like Muse Glimmer's on the 2026-12-02 timing sample (FAKE text): the reasoning
# as plain text, holding a JSON template, then `assistant to=user` and the answer.
TEMPLATE = json.dumps({"points": [{"n": 1, "verdict": "covered"}, {"n": 2, "verdict": "covered"}],
                       "legally_wrong": False, "reason": "one sentence"})  # fmt: skip
ANSWER = json.dumps({"points": [{"n": 1, "verdict": "missing"}, {"n": 2, "verdict": "partial"}],
                     "legally_wrong": True, "reason": "FAKE point 1 contradicted."})  # fmt: skip
REASONING = f"to=selfFAKE reasoning. We need format: {TEMPLATE} Make sure JSON valid. "


@pytest.mark.parametrize("reply, want", [
    # The answer after the marker wins over the template in the reasoning.
    (f"{REASONING}assistant to=user{ANSWER}", (["missing", "partial"], True)),
    # The last marker counts (the reasoning may quote one).
    (f"to=self say 'assistant to=user{TEMPLATE}' later. assistant to=user{ANSWER}",
     (["missing", "partial"], True)),
    # A broken answer after the marker is not valid, even with a valid template before it.
    (f"{REASONING}assistant to=user{{\"points\": [", None),
    (f"{REASONING}assistant to=user", None),
    # No marker: the last valid verdict in the reply.
    (f"FAKE draft {TEMPLATE} then final {ANSWER}", (["missing", "partial"], True)),
    (f"FAKE draft {ANSWER} then a note {{\"n\": 1}}", (["missing", "partial"], True)),
    (f"FAKE a broken {{ brace, then {ANSWER}", (["missing", "partial"], True)),
])  # fmt: skip
def test_the_verdict_is_read_from_the_final_answer(reply, want):
    v = judge.read_verdict(reply, 2)
    if want is None:
        assert v is None
    else:
        assert v == {"points": want[0], "legally_wrong": want[1]}


def test_a_template_that_fits_is_not_taken_for_the_verdict():
    """The 2026-12-02 failure: the first JSON object was the template, which fit a two-point
    question, so its placeholder verdict was recorded instead of Muse's."""
    reply = f"{REASONING}assistant to=user{ANSWER}"
    assert judge.read_verdict(reply, 2)["points"] == ["missing", "partial"]
    assert judge.read_verdict(reply, 3) is None  # the answer has 2 points: not this question's


def test_correct():
    assert judge.correct({"points": ["covered", "covered"], "legally_wrong": False})
    assert not judge.correct({"points": ["covered", "covered"], "legally_wrong": True})


# Scoring ------------------------------------------------------------------------------------


def test_every_answer_is_graded_hand_computed(ws, capsys):
    """12 answers. Correct where the answer cites: C2 three of four, the rerun four of four,
    C0 none. 12 calls, one per answer."""
    judge.score(V, "M0.1", stub())
    got = {(r.run_id, r.question_id): r for r in rows()}
    assert len(got) == 12
    assert sum(r.correct_judge for r in got.values() if r.run_id == "C2g") == 3
    assert sum(r.correct_judge for r in got.values() if r.run_id == "C2g_rerun") == 4
    assert not any(r.correct_judge for r in got.values() if r.run_id == "C0g")
    r = got[("C2g", "S0002-FIL")]
    assert (r.points_covered, r.points_total, r.legally_wrong) == (0, 2, False)
    assert r.correct_human is None and r.faithfulness is None and r.relevance is None
    calls = log()
    assert len(calls) == 12 and all(x["final"] and x["try"] == 1 for x in calls)
    assert calls[0]["model"] == "muse-glimmer-30b" and calls[0]["prompt_version"] == "judge_v1"
    out = capsys.readouterr().out
    assert f"wrote scores/answers_{V}.csv: 12 answers graded, 0 left out; sha256" in out
    assert "12 judge calls; per call: tokens in " in out
    assert "this session: 12 answers in " in out and " s per answer" in out


def test_batches_are_written_as_they_finish(ws, capsys):
    judge.score(V, "M0.1", stub(), batch=5)
    out = capsys.readouterr().out
    assert "[5/12] judged; 0 left out" in out and "[12/12] judged" in out


def test_a_bad_reply_is_retried_and_one_that_stays_bad_is_left_out(ws, capsys):
    """Replies in call order: the first answer's first reply is not JSON; every later reply is
    VALID (two points, one partial). So answer 1 is settled on its second try."""
    judge.score(V, "M0.1", stub(judge=["nope", VALID]), batch=3, limit=3)
    calls = log()
    first = [x for x in calls if x["question_id"] == "S0001-EN"]
    assert [(x["try"], x["final"], x["verdict"] is None) for x in first] == [
        (1, False, True),
        (2, True, False),
    ]
    assert len(rows()) == 3
    capsys.readouterr()
    judge.score("v2", "M0.1", stub(judge="nope"), limit=2)
    assert rows("v2") == []
    assert [x["try"] for x in log("v2")] == [1, 1, 2, 2, 3, 3]
    out = capsys.readouterr().out
    assert "0 answers graded, 2 left out (C0g:S0001-EN, C0g:S0001-FIL)" in out


@dataclass
class CutOff(StubBackend):
    """Every reply is a valid verdict, but cut off at the cap."""

    def _generate(self, prompt_name, prompt):
        r = super()._generate(prompt_name, prompt)
        return LLMResponse(r.text, r.model, r.tokens_in, r.tokens_out, 0, finish_reason="length")


def test_a_reply_cut_at_the_cap_is_not_used(ws):
    judge.score(V, "M0.1", CutOff(model="muse-glimmer-30b"), limit=1)
    assert rows() == [] and [x["try"] for x in log()] == [1, 2, 3]


@dataclass
class Dies(StubBackend):
    """Stops on its second batch, like a session that dies."""

    batches: int = 0

    def complete_batch(self, prompt_name, prompts, seeds):
        self.batches += 1
        if self.batches == 2:
            raise RuntimeError("FAKE: the session died")
        return super().complete_batch(prompt_name, prompts, seeds)


def test_a_stopped_run_resumes_without_repeating_a_call(ws, capsys):
    with pytest.raises(RuntimeError, match="session died"):
        judge.score(V, "M0.1", Dies(model="muse-glimmer-30b"), batch=4)
    assert len(log()) == 4 and not Path(f"scores/answers_{V}.csv").exists()
    judge.score(V, "M0.1", stub(), batch=4)
    assert "resuming scores/judge_calls_vt.jsonl: 4 answers already judged, 8 to go" in \
        capsys.readouterr().out  # fmt: skip
    assert len(log()) == 12 and len(rows()) == 12


def test_resume_refuses_another_judge_or_a_changed_prompt(ws):
    with pytest.raises(RuntimeError):
        judge.score(V, "M0.1", Dies(model="muse-glimmer-30b"), batch=4)
    with pytest.raises(judge.JudgeError, match="written by muse-glimmer-30b, not gpt-oss-120b"):
        judge.score(V, "M0.1", StubBackend(model="gpt-oss-120b"))
    path = Path(f"scores/judge_calls_{V}.jsonl")
    lines = path.read_text().splitlines()
    first = json.loads(lines[0]) | {"prompt_sha256": "0" * 64}
    path.write_text("\n".join([json.dumps(first), *lines[1:]]) + "\n")
    with pytest.raises(judge.JudgeError, match="C0g:S0001-EN differs from the logged one"):
        judge.score(V, "M0.1", stub())


def test_refusals(ws):
    judge.score(V, "M0.1", stub())
    with pytest.raises(judge.JudgeError, match="never overwritten"):
        judge.score(V, "M0.1", stub())
    with pytest.raises(judge.JudgeError, match="at least 1"):
        judge.score("v2", "M0.1", stub(), batch=0)


def test_a_run_with_a_failed_question_is_refused(ws):
    from lexroute.generate import RunLog

    RunLog(Path("runs/C0g.jsonl")).append(
        line("C0g", "C0", "S0001-EN").model_copy(update={"error": "boom"})
    )
    with pytest.raises(judge.JudgeError, match="C0g is not done: S0001-EN failed"):
        judge.score(V, "M0.1", stub())


# The settled grade and the judge's kappa ----------------------------------------------------


def write_dry_run(answers, settled_correct):
    """A hand-made dry-run key and settled copy over (run_id, question_id, lang, seed)."""
    key = [
        {
            "answer_id": f"a{i}",
            "run_id": r,
            "question_id": q,
            "seed_id": s,
            "questions_version": V,
            "lang": lang,
            "condition": "C2",
            "generator": GEMMA,
            "level": "L1",
            "n_points": "2",
        }
        for i, (r, q, lang, s) in enumerate(answers)
    ]
    with open(grading.sheet_path(Path("data"), V, "key"), "w", newline="",
              encoding="utf-8-sig") as f:  # fmt: skip
        w = csv.DictWriter(f, fieldnames=list(grading.KEY_COLUMNS))
        w.writeheader()
        w.writerows(key)
    rows_ = []
    for k, ok in zip(key, settled_correct, strict=True):
        r = dict.fromkeys(grading.SHEET_COLUMNS, "")
        r.update(
            answer_id=k["answer_id"],
            grade_1="covered" if ok else "missing",
            grade_2="covered",
            legally_wrong="no",
            minutes="2",
            grader="settled",
        )
        rows_.append(r)
    with open(grading.sheet_path(Path("data"), V, "settled"), "w", newline="",
              encoding="utf-8-sig") as f:  # fmt: skip
        w = csv.DictWriter(f, fieldnames=list(grading.SHEET_COLUMNS))
        w.writeheader()
        w.writerows(rows_)


FOUR = [("C2g", "S0001-EN", "EN", "S0001"), ("C2g", "S0001-FIL", "FIL", "S0001"),
        ("C2g", "S0002-EN", "EN", "S0002"), ("C2g", "S0002-FIL", "FIL", "S0002")]  # fmt: skip


def test_the_settled_grade_fills_correct_human(ws):
    write_dry_run(FOUR[:2], [True, False])
    judge.score(V, "M0.1", stub())
    got = {(r.run_id, r.question_id): r.correct_human for r in rows()}
    assert got[("C2g", "S0001-EN")] is True and got[("C2g", "S0001-FIL")] is False
    assert sum(v is not None for v in got.values()) == 2


def test_the_judge_against_the_settled_grade_hand_computed(ws):
    """The stub judge on C2: correct, correct, correct, incorrect (S0002-FIL declines).
    Settled: correct, incorrect, incorrect, incorrect. Agree 2 of 4: p_o = 0.5; judge
    correct 3/4, settled 1/4, so p_e = 0.75 × 0.25 + 0.25 × 0.75 = 0.375;
    κ = (0.5 − 0.375) / (1 − 0.375) = 0.20."""
    write_dry_run(FOUR, [True, False, False, False])
    assert grading.judge_section(V) is None  # no score file yet
    judge.score(V, "M0.1", stub())
    out = "\n".join(grading.judge_section(V, n_resamples=200))
    assert "The judge says correct for 75% (3/4); it agrees with the settled grade on 2 of 4." \
        in out  # fmt: skip
    assert "| all | 0.20 | " in out
    assert "- overall κ ≥ 0.70: misses" in out
    assert "## Judge dry run: the judge" in readings.build(V, "M0.1")


def test_the_bars_read_meets_and_undefined(ws):
    write_dry_run(FOUR, [True, True, True, False])  # the same as the stub judge: κ 1
    judge.score(V, "M0.1", stub())
    out = "\n".join(grading.judge_section(V, n_resamples=50))
    assert "- overall κ ≥ 0.70: meets" in out
    # English: both say correct on both, so κ is undefined there and the third bar can't be read
    assert "| EN | – | – |" in out
    assert "- Filipino ≥ English − 0.10: –" in out


def test_a_dry_run_answer_the_judge_left_out(ws):
    write_dry_run(FOUR[:2], [True, False])
    judge.score(V, "M0.1", stub(judge="nope"), limit=1)
    out = "\n".join(grading.judge_section(V))
    assert "has no grade for 2 of the 2 answers (e.g. a0): it left them out." in out


# The command ------------------------------------------------------------------------------


def test_the_command(ws, capsys):
    import shutil

    Path("configs").mkdir()
    shutil.copy(Path(__file__).resolve().parents[2] / "configs" / "models.yaml", "configs/")
    assert cli.main(["score", "answers", "--version", V, "--dry-run"]) == 0
    assert f"write scores/judge_calls_{V}.jsonl and scores/answers_{V}.csv" in \
        capsys.readouterr().out  # fmt: skip
    assert cli.main(["score", "answers", "--version", V, "--backend", "stub"]) == 0
    assert "12 answers graded" in capsys.readouterr().out
    assert cli.main(["score", "answers", "--version", "v2"]) == 1  # vllm: not in CI
    assert "vLLM is not installed" in capsys.readouterr().err
    models = Path("configs/models.yaml")
    models.write_text("\n".join(x for x in models.read_text().splitlines()
                                if not x.startswith("  sampling: {temperature: 1.0")))  # fmt: skip
    assert cli.main(["score", "answers", "--version", "v2"]) == 1  # no sampling: refused
    assert "has no `sampling` in configs/models.yaml" in capsys.readouterr().err
    assert cli.main(["score", "answers", "--version", "v2", "--judge", "gemma-4-31b"]) == 1
    assert "may play answering, not judging" in capsys.readouterr().err


def test_the_default_batch_needs_a_seed_per_prompt():
    with pytest.raises(ValueError, match="one seed per prompt"):
        stub().complete_batch("judge_v1", ["P1", "P2"], [1])


def test_a_log_with_every_answer_judged_just_writes_the_scores(ws, capsys):
    judge.score(V, "M0.1", stub())
    Path(f"scores/answers_{V}.csv").rename("scores/answers_old.csv")  # as if it was lost
    capsys.readouterr()
    judge.score(V, "M0.1", stub())
    out = capsys.readouterr().out
    assert "12 answers already judged, 0 to go" in out and "this session" not in out
    assert len(rows()) == 12 and len(log()) == 12


def test_the_reasoning_line_goes_ahead_as_a_system_message(ws):
    from lexroute.llm import to_messages

    it = judge.items_for("M0.1", data_dir=Path("data"), runs_dir=Path("runs"))[0]
    p = judge.build_prompt(load_prompt("judge_v1"), it, "Reasoning strength: high")
    msgs = to_messages(p)
    assert msgs[0] == {"role": "system", "content": "Reasoning strength: high"}
    assert msgs[1]["role"] == "user" and msgs[1]["content"].startswith("You grade an answer")
    assert judge.build_prompt(load_prompt("judge_v1"), it) == msgs[1]["content"] + "\n"


def test_a_changed_reasoning_level_refuses_to_resume(ws):
    with pytest.raises(RuntimeError):
        judge.score(V, "M0.1", Dies(model="muse-glimmer-30b"), batch=4,
                    system="Reasoning strength: high")  # fmt: skip
    with pytest.raises(judge.JudgeError, match="differs from the logged one"):
        judge.score(V, "M0.1", stub(), system="Reasoning strength: medium")
    judge.score(V, "M0.1", stub(), system="Reasoning strength: high")
    assert len(rows()) == 12
    assert log()[0]["prompt"].startswith("SYSTEM:\nReasoning strength: high\n\nUSER:\n")


def test_the_entry_carries_the_card_values():
    from lexroute.llm.families import load_models

    muse = load_models(Path(__file__).resolve().parents[2] / "configs" / "models.yaml")[
        "muse-glimmer-30b"
    ]
    assert muse.sampling == {"temperature": 1.0, "top_p": 0.95, "top_k": 64}
    assert muse.system_prompt == "Reasoning strength: high" and muse.max_output_tokens == 4096
