"""P2.1: a new question version with one writer (`questions reassign`), then its Stage A and
B, its checks with `--checker own` and its writer report. Stub writers, no network."""

import csv
import itertools
import json
from pathlib import Path

import numpy as np
import pytest
from conftest import write_plan_corpus

from lexroute import cli, io
from lexroute.llm.stub import StubBackend
from lexroute.questions import checks, load_seeds, report, writers
from lexroute.questions.reassign import ReassignError, kept_log_lines, reassign
from lexroute.schemas import CallLogLine, LlmVote

PLAN = [
    "questions",
    "plan",
    "--version",
    "v0",
    "--corpus",
    "vt",
    "--n",
    "50",
    "--books",
    "IV,III,II",
    "--writers",
    "glm-5.2,minimax-m3",
]
REASSIGN = ["questions", "reassign", "--from", "v0", "--to", "v0b", "--writer", "glm-5.2"]
V0 = ("generation_plan_v0.csv", "questions_v0.jsonl", "qgen_calls_v0.jsonl")
V0B = ("generation_plan_v0b.csv", "questions_v0b.jsonl", "qgen_calls_v0b.jsonl")


def stage(letter, version, *more):
    return ["questions", f"stage-{letter}", "--version", version, "--backend", "stub", *more]


def check(version, *more):
    return ["questions", "check", "--version", version, "--backend", "stub", *more]


class UniqueEncoder:
    """Every distinct text gets its own direction: cosine 1 for equal texts, 0 otherwise."""

    def encode(self, texts):
        index = {t: i for i, t in enumerate(dict.fromkeys(texts))}
        out = np.zeros((len(texts), len(index)))
        for i, t in enumerate(texts):
            out[i, index[t]] = 1
        return out


_N = itertools.count(1)


class Varied(StubBackend):
    """The stub, with a running number added to each question, so no two are the same text."""

    def reply_for(self, prompt_name, prompt):
        text = super().reply_for(prompt_name, prompt)
        if prompt_name.startswith("qgen_b"):
            q = json.loads(text)["question"]
            return json.dumps({"question": f"{q} FAKE-{next(_N)}"})
        return text


@pytest.fixture
def half_done(tmp_path, repo_configs, monkeypatch):
    """v0 as it stood on 2026-11-10: both writers' Stage A, Stage B for GLM's seeds only."""
    write_plan_corpus(Path("data"), "vt")
    monkeypatch.setattr(
        writers, "make_backends", lambda keys, backend: {k: Varied(model=k) for k in keys}
    )
    monkeypatch.setattr(checks, "make_encoder", lambda name: UniqueEncoder())
    assert cli.main(PLAN) == 0
    assert cli.main(stage("a", "v0")) == 0
    assert cli.main(stage("b", "v0", "--writer", "glm-5.2")) == 0
    return tmp_path


def hashes(names):
    return {n: io.sha256_file(Path("data") / n) for n in names}


def test_reassign_keeps_the_writers_seeds_and_empties_the_rest(half_done, capsys):
    before = hashes(V0)
    capsys.readouterr()
    assert cli.main(REASSIGN) == 0
    out = capsys.readouterr().out
    # 28 GLM seeds x (Stage A + 2 Stage B calls) = 84 lines; MiniMax's 27 Stage A lines stay.
    assert "reassign v0 -> v0b: every seed's writer becomes glm-5.2" in out
    assert "  kept as they are: 28 seeds (glm-5.2: Stage A 28, Stage B 28)" in out
    assert (
        "  to write again:   27 seeds (were minimax-m3 27; their Stage A and questions "
        "are not copied)"
    ) in out
    assert "  call log: 84 of 111 lines copied (the kept seeds' calls)" in out
    for name in V0B:
        path = Path("data") / name  # printed with the OS's own separator
        assert f"wrote {path} (sha256 {io.sha256_file(path)})" in out
    assert out.rstrip().endswith("v0 is unchanged")
    assert hashes(V0) == before

    old = {s.seed_id: s for s in load_seeds("v0")}
    new = load_seeds("v0b")
    assert [s.seed_id for s in new] == list(old) and len(new) == 55
    assert {s.spec.writer for s in new} == {"glm-5.2"}
    kept = redo = 0
    for s in new:
        o = old[s.seed_id]
        same_spec = s.spec.model_copy(update={"writer": o.spec.writer})
        assert same_spec == o.spec and s.gold == o.gold and s.out_of_scope == o.out_of_scope
        assert s.provenance.corpus_version == "vt"
        assert s.provenance.stage_a_units == o.provenance.stage_a_units
        assert s.provenance.segmentation == o.provenance.segmentation
        assert s.history[:-1] == o.history and s.history[-1].step == "P2.1"
        if o.spec.writer == "glm-5.2":
            kept += 1
            assert s.stage_a == o.stage_a and s.questions == o.questions
            assert s.provenance == o.provenance
            assert s.history[-1].change == "kept from v0 in v0b (writer glm-5.2)"
        else:
            redo += 1
            assert o.stage_a is not None and s.stage_a is None
            assert s.questions.EN is None and s.questions.FIL is None
            assert s.provenance.try_ == 1 and s.provenance.calls == []
            assert s.history[-1].change == (
                "reassigned from minimax-m3 to glm-5.2 (v0 to v0b); its Stage A and "
                "questions stay in v0"
            )
    assert (kept, redo) == (28, 27)

    # The call log: exactly the kept seeds' lines, byte for byte and in order.
    kept_ids = {i for i, o in old.items() if o.spec.writer == "glm-5.2"}
    old_lines = Path("data/qgen_calls_v0.jsonl").read_bytes().splitlines(keepends=True)
    want = [x for x in old_lines if json.loads(x)["seed_id"] in kept_ids]
    assert Path("data/qgen_calls_v0b.jsonl").read_bytes() == b"".join(want)
    assert {x.model for x in io.read_jsonl("data/qgen_calls_v0b.jsonl", CallLogLine)} == {"glm-5.2"}

    # The plan: the same rows, the writer column apart.
    def rows(name):
        with open(Path("data") / name, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    p0, p1 = rows(V0[0]), rows(V0B[0])
    assert {r["writer"] for r in p1} == {"glm-5.2"}
    assert [{**r, "writer": ""} for r in p0] == [{**r, "writer": ""} for r in p1]


def test_the_new_version_generates_only_the_reassigned_seeds(half_done, capsys):
    assert cli.main(REASSIGN) == 0
    before = hashes(V0)
    capsys.readouterr()
    assert cli.main(stage("a", "v0b")) == 0
    out = capsys.readouterr().out
    assert "Stage A: 27 of 55 seeds to do (glm-5.2 27); this run: 27; backend stub" in out
    assert "Stage A: 27 done, 0 failed, 0 left" in out and "minimax-m3" not in out
    assert cli.main(stage("b", "v0b")) == 0
    out = capsys.readouterr().out
    assert "Stage B: 27 of 55 seeds to do (glm-5.2 27); this run: 27; backend stub" in out
    seeds = load_seeds("v0b")
    assert all(s.stage_a and s.questions.EN and s.questions.FIL for s in seeds)
    assert all(c.model == "glm-5.2" for s in seeds for c in s.provenance.calls)
    assert len(io.read_jsonl("data/qgen_calls_v0b.jsonl", CallLogLine)) == 84 + 27 * 3
    assert hashes(V0) == before


def test_dry_run_writes_nothing(half_done, capsys):
    capsys.readouterr()
    assert cli.main([*REASSIGN, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "kept as they are: 28 seeds" in out
    assert f"would write {Path('data') / 'questions_v0b.jsonl'}" in out
    assert not any((Path("data") / n).exists() for n in V0B)


def test_reassign_never_overwrites(half_done, capsys):
    assert cli.main(REASSIGN) == 0
    before = hashes(V0B)
    capsys.readouterr()
    assert cli.main(REASSIGN) == 1
    assert "already exists; versions are never overwritten" in capsys.readouterr().err
    assert cli.main([*REASSIGN, "--dry-run"]) == 1
    assert "(error: it already exists)" in capsys.readouterr().out
    assert hashes(V0B) == before
    same = ["questions", "reassign", "--from", "v0", "--to", "v0", "--writer", "glm-5.2"]
    assert cli.main(same) == 1
    assert "--from and --to are the same version" in capsys.readouterr().err


@pytest.mark.parametrize(
    "writer, why",
    [
        ("no-such-model", "model 'no-such-model' is not in configs/models.yaml"),
        ("gemma-4-31b", "not writing"),
    ],
)
def test_reassign_refuses_a_model_that_may_not_write(half_done, capsys, writer, why):
    args = ["questions", "reassign", "--from", "v0", "--to", "v0b", "--writer", writer]
    assert cli.main(args) == 1
    assert why in capsys.readouterr().err
    assert not any((Path("data") / n).exists() for n in V0B)


def test_reassign_needs_the_old_version(tmp_path, repo_configs, capsys):
    assert cli.main(REASSIGN) == 1
    assert "questions_v0.jsonl not found" in capsys.readouterr().err
    assert cli.main(["questions", "reassign", "--from", "../x", "--to", "v0b", "--writer", "g"])
    assert "must be a plain name" in capsys.readouterr().err


def test_reassign_needs_the_old_call_log(half_done, capsys):
    Path("data/qgen_calls_v0.jsonl").unlink()
    assert cli.main(REASSIGN) == 1
    assert "qgen_calls_v0.jsonl not found" in capsys.readouterr().err


def test_reassign_refuses_a_checked_version(half_done, capsys):
    assert cli.main(stage("b", "v0")) == 0
    assert cli.main(check("v0")) == 0
    capsys.readouterr()
    assert cli.main(REASSIGN) == 1
    err = capsys.readouterr().err
    assert "55 seeds in v0 have been checked" in err and "only before `questions check`" in err
    assert not any((Path("data") / n).exists() for n in V0B)


def test_a_vote_alone_counts_as_checked(half_done):
    seeds = load_seeds("v0")
    seeds[0].checks.llm_votes.append(LlmVote(checker="minimax-m3", try_=1, necessity="n/a"))
    with pytest.raises(ReassignError, match="1 seeds in v0 have been checked"):
        reassign(seeds, "glm-5.2", "v0", "v0b")


def test_kept_log_lines_are_copied_byte_for_byte():
    # U+2028 (a line separator inside a reply) must not split a line.
    a = json.dumps({"seed_id": "S0001", "reply": "FAKE reply"}, ensure_ascii=False)
    b = json.dumps({"seed_id": "S0002", "reply": "FAKE"})
    lines = [(a + "\n").encode(), (b + "\n").encode(), (a + "\n").encode()]
    assert kept_log_lines(lines, ["S0001"]) == [lines[0], lines[2]]
    assert kept_log_lines(lines, []) == []
    with pytest.raises(ReassignError, match="call log line 2 is not a call record"):
        kept_log_lines([lines[0], b'{"no": "seed"}\n'], ["S0001"])
    with pytest.raises(ReassignError, match="call log line 1 is not a call record"):
        kept_log_lines([b"not json\n"], ["S0001"])


# The checks and the report with one writer ------------------------------------------------


@pytest.fixture
def one_writer(half_done):
    assert cli.main(REASSIGN) == 0
    assert cli.main(stage("a", "v0b")) == 0 and cli.main(stage("b", "v0b")) == 0
    return half_done


def test_own_checker_gives_the_verdict_in_a_one_writer_version(one_writer, capsys):
    capsys.readouterr()
    assert cli.main(check("v0b", "--checker", "own")) == 0
    out = capsys.readouterr().out
    assert "LLM checks for 50 (checker own, backend stub)" in out
    assert "Status: PASS 55" in out
    seeds = load_seeds("v0b")
    for s in seeds:
        assert s.checks.status == "PASS"
        if s.out_of_scope:
            assert s.checks.llm_votes == [] and s.checks.answerable is None
        else:
            assert [(v.checker, v.try_) for v in s.checks.llm_votes] == [("glm-5.2", 1)]
            assert s.checks.answerable is True
    log = io.read_jsonl("data/qgen_calls_v0b.jsonl", CallLogLine)
    assert {x.model for x in log if x.step == "check"} == {"glm-5.2"}
    text = Path("docs/cards/check_report_v0b.md").read_text(encoding="utf-8")
    assert "--checker own" in text
    assert (
        "This version has one writer, so the LLM checks that count are glm-5.2's own "
        "(`--checker own`): no other model checked its seeds."
    ) in text
    # A second run has every vote already: no LLM call.
    n = len(log)
    assert cli.main(check("v0b", "--checker", "own")) == 0
    assert "LLM checks for 0 (checker own" in capsys.readouterr().out
    assert len(io.read_jsonl("data/qgen_calls_v0b.jsonl", CallLogLine)) == n


@pytest.mark.parametrize("checker", [[], ["--checker", "other"], ["--checker", "all"]])
def test_a_one_writer_version_refuses_the_other_writers_check(one_writer, capsys, checker):
    before = io.sha256_file("data/questions_v0b.jsonl")
    capsys.readouterr()
    assert cli.main(check("v0b", *checker)) == 1
    assert (
        "this version has one writer (glm-5.2), so no other writer can run the checks; "
        "use --checker own"
    ) in capsys.readouterr().err
    assert io.sha256_file("data/questions_v0b.jsonl") == before


def test_a_two_writer_version_refuses_own(half_done, capsys):
    assert cli.main(stage("b", "v0")) == 0
    capsys.readouterr()
    assert cli.main(check("v0", "--checker", "own")) == 1
    assert (
        "--checker own is for a version with one writer; this one has glm-5.2, minimax-m3"
    ) in capsys.readouterr().err
    assert all(s.checks.status is None for s in load_seeds("v0"))


def test_checkers_for_and_checker_problem():
    seed = load_one("glm-5.2")
    two = ["glm-5.2", "minimax-m3"]
    assert checks.checkers_for(seed, two, "other") == ["minimax-m3"]
    assert checks.checkers_for(seed, two, "all") == ["minimax-m3", "glm-5.2"]
    assert checks.checkers_for(seed, ["glm-5.2"], "own") == ["glm-5.2"]
    assert checks.checker_problem(two, "other") is None
    assert checks.checker_problem(two, "all") is None
    assert checks.checker_problem(["glm-5.2"], "own") is None
    assert "one writer (glm-5.2)" in checks.checker_problem(["glm-5.2"], "all")
    assert "has glm-5.2, minimax-m3" in checks.checker_problem(two, "own")


def load_one(writer):
    from lexroute.schemas import Seed, SeedSpec

    return Seed(
        seed_id="S0001",
        spec=SeedSpec(
            writer=writer,
            level="L1",
            persona="tenant",
            question_type="permission",
            fil_band_target="low",
        ),
    )


def test_one_writer_report(one_writer, capsys):
    assert cli.main(check("v0b", "--checker", "own")) == 0
    capsys.readouterr()
    assert cli.main(["questions", "report", "--version", "v0b", "--by", "writer"]) == 0
    out = capsys.readouterr().out
    assert "glm-5.2:" in out and "minimax-m3" not in out
    assert "First-try pass (>= 60%): 100% (clears)" in out
    assert "Not decided yet: 55 of 55 accepted seeds still need settled ratings" in out
    text = Path("docs/cards/writer_check_v0b.md").read_text(encoding="utf-8")
    assert "| Bar | glm-5.2 |" in text
    assert "This version has one writer, so the LLM checks that count are glm-5.2's own" in text
    assert (
        "Not measured: glm-5.2 is the only writer, so there is no other writer's vote to "
        "compare its own with."
    ) in text


def test_one_writer_decision_texts():
    good = report.WriterBars("glm-5.2", 2, 1.0, 1.0, 2, 1.0, 0.0, 0.0, 1.0, 2)
    bad = report.WriterBars("glm-5.2", 2, 0.0, 3.0, 2, 0.0, 0.5, 0.5, 0.0, 2)
    waiting = report.WriterBars("glm-5.2", 3, 1.0, 1.0, 2, 1.0, 0.0, 0.0, 1.0, 1)
    assert report.decision([good]) == (
        "glm-5.2 clears all five bars: it writes the full-scale seeds. It is the only "
        "writer in this version, so any second writer must clear the same bars on its own "
        "seeds before it writes any."
    )
    assert report.decision([bad]).startswith("glm-5.2 misses a bar: revise the Stage A and B")
    assert report.decision([waiting]).startswith("Not decided yet: 1 of 2 accepted seeds")
