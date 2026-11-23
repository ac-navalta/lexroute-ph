"""`lexroute run` end to end on the FAKE fixture corpus with the stub LLM (P3.8; the CI half
of the M0 code gate), and the kill-and-resume test (Session 5 checklist).

Each test runs in its own folder (conftest), with data/ and index/ built there as version
`vt`: the fixture corpus, its citation graph, `questions_small.jsonl`, BM25 and a FakeEncoder
dense index.
"""

import csv
import json
from pathlib import Path

import pytest
from conftest import build_run_workspace

from lexroute import cli, io, pipeline
from lexroute.features import query_features
from lexroute.generate import RunLog
from lexroute.llm import LLMError
from lexroute.router import rule_route
from lexroute.routes import r2
from lexroute.schemas import RunLogLine

QIDS = [f"S000{n}-{lang}" for n in (1, 2, 3, 4) for lang in ("EN", "FIL")]  # PASS, split m0
CONDITIONS = ["c0", "c1", "c2", "c3", "c4", "c5"]
CONFIGS = Path("configs")  # the copy in the test's own folder, as on Colab


@pytest.fixture
def overlay(tmp_path, monkeypatch):
    return build_run_workspace(tmp_path, monkeypatch)


def run(overlay, *configs, extra=()):
    argv = [
        "run",
        "--split",
        "m0",
        "--step",
        "P3.9",
        "--overlay",
        str(overlay),
        "--backend",
        "stub",
    ]
    for c in configs:
        argv += ["--config", str(CONFIGS / f"{c}.yaml")]
    return cli.main([*argv, *extra])


def rows():
    with open("runs/registry.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def log_of(run_id):
    return RunLog(Path("runs") / f"{run_id}.jsonl").lines()


def by_condition():
    return {r["condition"]: log_of(r["run_id"]) for r in rows()}


def test_c0_to_c5_end_to_end(overlay):
    """M0 code gate (CI half): every condition runs from one command and writes valid logs."""
    assert run(overlay, *CONDITIONS) == 0
    reg = rows()
    assert [r["condition"] for r in reg] == ["C0", "C1", "C2", "C3", "C4", "C5"]
    for r in reg:
        assert r["status"] == "done" and r["n_questions"] == "8" and r["step"] == "P3.9"
        assert r["generator"] == "gemma-4-31b" and r["generator_version"] == "stub"
        assert r["notes"].startswith("backend stub; overlay ") and r["hardware"] == "cpu"
        assert (r["corpus_version"], r["questions_version"]) == ("vt", "vt")
        assert r["index_version"] == ("none" if r["condition"] == "C0" else "vt")
        assert r["started"] and r["finished"] and len(r["config_sha256"]) == 64
    logs = by_condition()
    for cond, lines in logs.items():
        assert [x.question_id for x in lines] == QIDS, cond  # S0005 (DROP) and S0006 (train) out
        assert all(x.error is None and x.answer for x in lines), cond
        for x in lines:  # what the generator cites, it was given
            assert set(x.citations) <= {u.split(":")[0] for u in x.context_units}
            assert RunLogLine.model_validate(json.loads(x.model_dump_json(by_alias=True))) == x


def test_each_condition_takes_its_route(overlay):
    assert run(overlay, *CONDITIONS) == 0
    logs = by_condition()
    c0 = logs["C0"]
    assert {x.route for x in c0} == {"none"} and all(not x.retrieved for x in c0)
    assert all(x.features is None and x.answer.startswith("INSUFFICIENT:") for x in c0)
    c1 = logs["C1"]
    assert {x.route for x in c1} == {"none"}
    assert all({i.list_ for i in x.retrieved} == {"dense"} and x.retrieval_ops == 1 for x in c1)
    assert {x.route for x in logs["C2"]} == {"R1"}
    assert all({i.list_ for i in x.retrieved} == {"bm25", "dense"} for x in logs["C2"])
    c3 = logs["C3"]
    assert {x.route for x in c3} == {"R2"}
    assert all(
        {i.list_ for i in x.retrieved} == {"rewrite_bm25", "rewrite_dense", "dense"} for x in c3
    )
    assert all(x.queries["rewrite"] and x.llm_calls[0].purpose == "rewrite" for x in c3)
    c4 = logs["C4"]
    assert {x.route for x in c4} == {"R3"}
    assert all(set(x.queries) == {"sub1", "sub2"} for x in c4)
    # C5 follows the rule router on each question's own features.
    texts = {}
    for line in Path("data/questions_vt.jsonl").read_text(encoding="utf-8").splitlines():
        s = json.loads(line)
        for lang in ("EN", "FIL"):
            texts[s["questions"][lang]["question_id"]] = s["questions"][lang]["text"]
    c5 = logs["C5"]
    assert [x.route for x in c5] == [
        rule_route(query_features(texts[x.question_id])).code for x in c5
    ]
    assert [x.route for x in c5] == ["R1", "R2", "R3", "R3", "R1", "R2", "R1", "R1"]
    assert all(x.router_ms >= 0 and x.features["lang"] in ("en", "fil") for x in c5)
    # Features are logged for every searching condition; probe fields only for learned routers.
    assert all(x.features and x.features["probe_top1"] is None for x in logs["C2"])


def test_limit_takes_the_first_questions(overlay):
    assert run(overlay, "c2", extra=["--limit", "3"]) == 0
    assert [x.question_id for x in by_condition()["C2"]] == QIDS[:3]
    assert rows()[0]["n_questions"] == "3"


def test_killed_run_resumes_with_nothing_missing_or_duplicated(overlay, monkeypatch):
    """Session 5 checklist: kill a run mid-way (and mid-write), then resume it."""
    real = pipeline.Pipeline.answer
    calls = {"n": 0}

    def dies_on_the_fourth(self, *a, **kw):
        calls["n"] += 1
        if calls["n"] == 4:
            raise KeyboardInterrupt  # the process is stopped while answering question 4
        return real(self, *a, **kw)

    monkeypatch.setattr(pipeline.Pipeline, "answer", dies_on_the_fourth)
    assert run(overlay, "c5") == 130
    (row,) = rows()
    # Stopped by hand: the row says `failed` (not every question has a line), never `running`
    # for good. A process killed outright can't write anything; its row stays `running`.
    assert row["status"] == "failed"
    run_id = row["run_id"]
    log_path = Path("runs") / f"{run_id}.jsonl"
    assert [x.question_id for x in log_of(run_id)] == QIDS[:3]
    with open(log_path, "ab") as f:
        f.write(b'{"run_id": "' + run_id.encode() + b'", "question_')  # a torn last line
    monkeypatch.setattr(pipeline.Pipeline, "answer", real)
    assert run(overlay, "c5", extra=["--resume", run_id]) == 0
    ids = [x.question_id for x in log_of(run_id)]
    assert ids == QIDS  # nothing missing, nothing twice, in order
    assert len(log_path.read_bytes().splitlines()) == 8
    (row,) = rows()
    assert row["status"] == "done" and row["run_id"] == run_id


def test_a_failed_question_is_recorded_and_retried(overlay, monkeypatch):
    real = r2.run

    def flaky(question, *a, **kw):
        if "paalisin" in question:  # S0003-FIL
            raise LLMError("rewrite_v1: no valid reply after 3 tries (FAKE)")
        return real(question, *a, **kw)

    monkeypatch.setattr(r2, "run", flaky)
    assert run(overlay, "c3") == 1
    (row,) = rows()
    assert row["status"] == "failed"
    lines = log_of(row["run_id"])
    bad = [x for x in lines if x.error]
    assert [x.question_id for x in bad] == ["S0003-FIL"] and "LLMError" in bad[0].error
    monkeypatch.setattr(r2, "run", real)
    assert run(overlay, "c3", extra=["--resume", row["run_id"]]) == 0
    lines = log_of(row["run_id"])
    assert len(lines) == 9  # the failed line stays in the file as a record
    latest = list(pipeline.iter_lines(Path("runs") / f"{row['run_id']}.jsonl"))
    assert sorted(x.question_id for x in latest) == sorted(QIDS)
    assert all(x.error is None for x in latest)
    assert rows()[0]["status"] == "done"


def test_resume_refuses_another_config(overlay, capsys):
    assert run(overlay, "c2", extra=["--limit", "1"]) == 0
    run_id = rows()[0]["run_id"]
    assert run(overlay, "c3", extra=["--resume", run_id]) == 1
    assert "was run with another config" in capsys.readouterr().err


def test_resume_takes_one_config(overlay, capsys):
    assert run(overlay, "c2", "c3", extra=["--resume", "X"]) == 1
    assert "exactly one --config" in capsys.readouterr().err


def test_a_new_run_on_the_same_day_gets_its_own_id(overlay):
    assert run(overlay, "c2", extra=["--limit", "1"]) == 0
    assert run(overlay, "c2", extra=["--limit", "1"]) == 0
    a, b = (r["run_id"] for r in rows())
    assert b == a + "_2"


def test_the_test_split_is_refused(overlay, capsys):
    argv = ["run", "--config", str(CONFIGS / "c2.yaml"), "--split", "test", "--step", "P3.9",
            "--overlay", str(overlay), "--backend", "stub"]  # fmt: skip
    assert cli.main(argv) == 1
    assert "the test split is sealed" in capsys.readouterr().err
    assert not Path("runs/registry.csv").exists()


def test_an_index_of_another_version_is_refused_before_registering(overlay, capsys):
    text = overlay.read_text(encoding="utf-8").replace("corpus_version: vt", "corpus_version: v9")
    overlay.write_text(text, encoding="utf-8")
    Path("data/statutes_v9.jsonl").write_bytes(Path("data/statutes_vt.jsonl").read_bytes())
    Path("data/decisions_v9.jsonl").write_bytes(Path("data/decisions_vt.jsonl").read_bytes())
    assert run(overlay, "c2") == 1
    assert "is version vt, but the config's corpus is v9" in capsys.readouterr().err
    assert not Path("runs/registry.csv").exists()


def test_an_overlay_may_set_only_data_keys(overlay, capsys):
    overlay.write_text(overlay.read_text(encoding="utf-8") + "retrieval:\n  per_list_k: 5\n",
                       encoding="utf-8")  # fmt: skip
    assert run(overlay, "c2") == 1
    assert "an overlay may set only" in capsys.readouterr().err


def test_a_writer_cannot_be_the_generator(overlay, capsys):
    assert run(overlay, "c2", extra=["--model", "glm-5.2"]) == 1
    assert "may play writing, not answering" in capsys.readouterr().err


def test_dry_run_writes_nothing(overlay, capsys):
    assert run(overlay, "c0", "c4", extra=["--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "C0, generator gemma-4-31b (stub), 8 questions of split m0" in out
    assert "reads: data/questions_vt.jsonl" in out.replace("\\", "/")
    assert "index/bm25_vt" in out and not Path("runs").exists()


def test_sample_seeds_waits_for_p6_3(overlay, capsys):
    assert run(overlay, "c2", extra=["--sample-seeds", "0.25"]) == 1
    assert "not implemented yet" in capsys.readouterr().err


def test_one_question_for_a_demo(overlay):
    """The pipeline answers one question and returns what a demo shows."""
    from lexroute.config import load_config
    from lexroute.generate import make_generator

    cfg = load_config(
        CONFIGS / "c5.yaml", overlay=overlay, overrides={"generator": {"backend": "stub"}}
    ).config
    pipe = pipeline.Pipeline(cfg, make_generator(cfg), pipeline.load_data(cfg))
    q = "FAKE: if the masoro will not duline the nive and the tibove refuses, what then?"
    res = pipe.answer(q, "EN", "S9999-EN")
    assert res.choice.code == "R3" and res.choice.rule.startswith("complex")
    assert res.features.query.connectives == ("if", "and", "then")
    assert res.route.queries and res.assembly.context_units
    assert res.answer.text and res.llm_calls[-1].purpose == "answer"


def test_m0_code_gate_ci_half(overlay):
    """M0 code gate, in CI: run C1-C5 with the stub, then both score files are written."""
    assert run(overlay, "c1", "c2", "c3", "c4", "c5") == 0
    ids = ",".join(r["run_id"] for r in rows())  # stub runs are scored only when named
    assert cli.main(["score", "retrieval", "--version", "vt"]) == 1
    assert cli.main(["score", "retrieval", "--version", "vt", "--runs", ids]) == 0
    assert cli.main(["score", "citations", "--version", "vt", "--runs", ids]) == 0
    with open("scores/retrieval_vt.csv", encoding="utf-8") as f:
        ret = list(csv.DictReader(f))
    with open("scores/citations_vt.csv", encoding="utf-8") as f:
        cit = list(csv.DictReader(f))
    assert len(ret) == len(cit) == 5 * 8
    assert {r["condition"] for r in ret} == {"C1", "C2", "C3", "C4", "C5"}
    # S0001-EN is made of CC-9001's own FAKE words. The routes that search the question as
    # written (C1, C2, and C5, which sends it to R1) find it first. C3 and C4 search the
    # stub's fixed rewrite and sub-queries, which are not about the question, so they rank
    # it lower: the generated search text, not the question, drives those routes.
    mrr = {r["condition"]: float(r["mrr"]) for r in ret if r["question_id"] == "S0001-EN"}
    assert mrr["C1"] == mrr["C2"] == mrr["C5"] == 1.0
    assert mrr["C3"] < 1.0 and mrr["C4"] < 1.0
    assert all(r["recall_at_5"] == "" for r in ret if r["question_id"].startswith("S0004"))


def test_the_m0_readings_read_real_run_logs(overlay):
    """The router and repeat readings on logs `run` wrote (the stub backend), so the logged
    `features` are read in the shape `run` writes them. Stub runs are left out of `report m0`
    on purpose, so the sections are called on the runs directly."""
    from lexroute import registry
    from lexroute.eval import readings, scoring

    assert run(overlay, "c2", "c3", "c4", "c5") == 0
    regs = registry.read("runs/registry.csv")
    runs = readings.M0Runs(main=regs, reruns=[])
    logs = {r.run_id: scoring.latest_lines(Path("runs") / f"{r.run_id}.jsonl") for r in regs}
    seeds = {"vt": {s.seed_id: s for s in io.read_unsealed_seeds("data/questions_vt.jsonl")}}
    router_text = "\n".join(readings.router_section(runs, logs, seeds))
    n = len(logs[regs[-1].run_id])
    assert f"the rule gives the logged route for {n} of {n}" in router_text
    repeat_text = "\n".join(readings.repeat_section(runs, logs))
    assert f": {n} of {n} identical" in repeat_text  # the stub answers the same every time


def test_each_run_ends_with_the_smoke_run_numbers(overlay, capsys):
    assert run(overlay, "c3", extra=["--limit", "2"]) == 0
    out = capsys.readouterr().out
    assert "answers cut off at the cap: 0 of 2; abstained 0; seconds per question: mean " in out
    assert "4 model calls; tokens in " in out and ", thinking 0" in out  # 2 rewrites + 2 answers


def second_overlay(overlay):
    """A second question version over the same corpus and indexes, like configs/m0d.yaml:
    `vt2` keeps only the first two PASS seeds, so its runs are visibly shorter."""
    lines = Path("data/questions_vt.jsonl").read_text(encoding="utf-8").splitlines()
    keep = [x for x in lines if json.loads(x)["seed_id"] in ("S0001", "S0002")]
    Path("data/questions_vt2.jsonl").write_text("\n".join(keep) + "\n", encoding="utf-8")
    text = (
        Path(overlay)
        .read_text(encoding="utf-8")
        .replace("questions_version: vt", "questions_version: vt2")
    )
    second = Path(overlay).with_name("overlay_vt2.yaml")
    second.write_text(text, encoding="utf-8")
    return second


def test_two_overlays_run_every_config_once_per_overlay_in_one_load(overlay, monkeypatch):
    """M0.1: `--overlay m0.yaml --overlay m0d.yaml` runs each condition on both question
    versions, all configs with the first overlay first, loading the model once."""
    second = second_overlay(overlay)
    loads = []
    real = pipeline.make_generator
    monkeypatch.setattr(
        pipeline, "make_generator", lambda *a, **k: loads.append(1) or real(*a, **k)
    )
    assert run(overlay, "c1", "c2", extra=["--overlay", str(second)]) == 0
    reg = rows()
    assert [(r["condition"], r["questions_version"], r["n_questions"]) for r in reg] == [
        ("C1", "vt", "8"),
        ("C2", "vt", "8"),
        ("C1", "vt2", "4"),
        ("C2", "vt2", "4"),
    ]
    assert [r["notes"].split("overlay ")[1] for r in reg] == [
        str(overlay),
        str(overlay),
        str(second),
        str(second),
    ]
    assert reg[2]["run_id"] == reg[0]["run_id"] + "_2"  # same condition, same day
    assert len(loads) == 1
    assert [x.question_id for x in log_of(reg[3]["run_id"])] == QIDS[:4]


def test_resume_takes_one_overlay_and_an_overlay_once(overlay, capsys):
    second = second_overlay(overlay)
    assert run(overlay, "c2", extra=["--overlay", str(second), "--resume", "X"]) == 1
    assert "exactly one --config and one --overlay" in capsys.readouterr().err
    assert run(overlay, "c2", extra=["--overlay", str(overlay)]) == 1
    assert "an --overlay is given twice" in capsys.readouterr().err


def test_dry_run_names_each_overlays_questions(overlay, capsys):
    second = second_overlay(overlay)
    assert run(overlay, "c2", extra=["--overlay", str(second), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "8 questions of split m0 from questions vt;" in out
    assert "4 questions of split m0 from questions vt2;" in out


# 2026-11-15: the run manifest, what a resume checks, and the router's probe ----------------


def manifest_of(run_id):
    return json.loads((Path("runs") / f"{run_id}.manifest.json").read_text(encoding="utf-8"))


def test_every_run_writes_a_manifest_and_logs_the_question_text(overlay):
    assert run(overlay, "c0", "c4") == 0
    c0, c4 = rows()
    m = manifest_of(c4["run_id"])
    assert m["run_id"] == c4["run_id"] and m["config"]["sha256"] == c4["config_sha256"]
    assert m["config"]["overlay"] == str(overlay)
    assert set(m["prompts"]) == {"answer", "rewrite", "hyde", "decompose"}
    assert m["prompts"]["answer"]["name"] == "answer_v2"
    assert all(len(p["sha256"]) == 64 for p in m["prompts"].values())
    assert m["model"]["key"] == "gemma-4-31b" and m["model"]["backend"] == "stub"
    assert m["model"]["entry"]["family"] == "Google"
    assert set(m["data"]) == {
        "questions", "statutes", "decisions", "graph", "bm25_meta", "dense_meta",
    }  # fmt: skip
    assert m["data"]["questions"]["path"] == "data/questions_vt.jsonl"
    assert m["code"]["dirty"] is False and m["python"] and m["packages"]["pydantic"]
    # C0 searches nothing, so its manifest names only the questions file.
    assert set(manifest_of(c0["run_id"])["data"]) == {"questions"}
    # Each log line holds the text the run asked.
    seeds = {s["seed_id"]: s for s in map(json.loads, open("data/questions_vt.jsonl"))}
    for x in log_of(c4["run_id"]):
        assert x.question == seeds[x.seed_id]["questions"][x.lang]["text"]


def stop_after(monkeypatch, n):
    real = pipeline.Pipeline.answer
    calls = {"n": 0}

    def dies(self, *a, **kw):
        calls["n"] += 1
        if calls["n"] == n:
            raise KeyboardInterrupt
        return real(self, *a, **kw)

    monkeypatch.setattr(pipeline.Pipeline, "answer", dies)
    return real


def test_a_resume_is_refused_when_the_questions_changed_since_the_run_started(
    overlay, monkeypatch, capsys
):
    """One log holds one version of everything: the manifest's fingerprints must still hold."""
    real = stop_after(monkeypatch, 3)
    assert run(overlay, "c2") == 130
    monkeypatch.setattr(pipeline.Pipeline, "answer", real)
    (row,) = rows()
    path = Path("data/questions_vt.jsonl")
    original = path.read_text(encoding="utf-8")
    path.write_text(original.replace("FAKE", "FAKE edited", 1), encoding="utf-8")
    capsys.readouterr()
    assert run(overlay, "c2", extra=["--resume", row["run_id"]]) == 1
    err = capsys.readouterr().err
    assert "cannot be resumed" in err and "data: questions" in err
    assert len(log_of(row["run_id"])) == 2  # nothing was added
    path.write_text(original, encoding="utf-8")  # the same file again: the resume goes on
    assert run(overlay, "c2", extra=["--resume", row["run_id"]]) == 0
    assert [x.question_id for x in log_of(row["run_id"])] == QIDS


def test_a_resume_is_refused_when_the_code_changed(overlay, monkeypatch, capsys):
    real = stop_after(monkeypatch, 3)
    assert run(overlay, "c2") == 130
    monkeypatch.setattr(pipeline.Pipeline, "answer", real)
    (row,) = rows()
    monkeypatch.setattr(pipeline.registry, "git_commit", lambda short=7: "f" * short)
    capsys.readouterr()
    assert run(overlay, "c2", extra=["--resume", row["run_id"]]) == 1
    assert "these changed: code: commit" in capsys.readouterr().err


def test_a_run_from_before_manifests_resumes_with_a_note(overlay, monkeypatch, capsys):
    real = stop_after(monkeypatch, 3)
    assert run(overlay, "c2") == 130
    monkeypatch.setattr(pipeline.Pipeline, "answer", real)
    (row,) = rows()
    (Path("runs") / f"{row['run_id']}.manifest.json").unlink()
    capsys.readouterr()
    assert run(overlay, "c2", extra=["--resume", row["run_id"]]) == 0
    assert "no manifest (a run from before 2026-11-15)" in capsys.readouterr().out


def test_a_new_run_refuses_a_log_file_the_registry_does_not_know(overlay, capsys):
    """Two sessions on one Drive folder, or an older registry copied over a newer one: the
    log of the ID this run would take is already there. Nothing is registered or written."""
    assert run(overlay, "c2") == 0
    (row,) = rows()
    log = Path("runs") / f"{row['run_id']}.jsonl"
    before = log.read_bytes()
    Path("runs/registry.csv").write_text(
        Path("runs/registry.csv").read_text(encoding="utf-8").splitlines()[0] + "\n",
        encoding="utf-8",
    )  # the registry lost the row; the log is still there
    capsys.readouterr()
    assert run(overlay, "c2") == 1
    assert "exists, but the registry has no run" in capsys.readouterr().err
    assert rows() == [] and log.read_bytes() == before


def learned_pipeline(overlay, monkeypatch, route):
    """C7's pipeline with the stub generator and a stand-in router that always picks `route`
    (the learned routers arrive at P5; the probe's handling is built and tested now)."""
    from lexroute.config import load_config
    from lexroute.generate import make_generator
    from lexroute.router import Choice

    cfg = load_config(
        CONFIGS / "c7.yaml", overlay=overlay, overrides={"generator": {"backend": "stub"}}
    ).config
    monkeypatch.setattr(pipeline, "choose", lambda cfg, f: Choice(route, route, 0.9))
    pipe = pipeline.Pipeline(cfg, make_generator(cfg), pipeline.load_data(cfg, Path("data")))
    searches = []
    for name in ("bm25_list", "dense_list"):
        real = getattr(pipe.searcher, name)

        def counted(query, *a, _real=real, _name=name, **kw):
            searches.append(_name)
            return _real(query, *a, **kw)

        monkeypatch.setattr(pipe.searcher, name, counted)
    return pipe, searches


def test_a_learned_router_that_picks_r1_reuses_its_probe(overlay, monkeypatch):
    """CONVENTIONS, Probe features: the probe's lists are R1's lists, so R1 is searched once."""
    pipe, searches = learned_pipeline(overlay, monkeypatch, "R1")
    res = pipe.answer("FAKE: may the owner make me leave?", "EN", "S0001-EN")
    assert searches == ["bm25_list", "dense_list"]  # once, not twice
    assert res.probe_ops == 0 and res.retrieval_ops == 2
    assert res.features.probe is not None  # the probe features were computed and are logged
    assert res.log_line(run_id="r", condition="C7", split="m0", hardware="cpu").retrieval_ops == 2


def test_a_learned_router_that_picks_another_route_pays_for_its_probe(overlay, monkeypatch):
    """The probe's two searches are real work on every C6 and C7 question, so they count in
    `retrieval_ops` (and their time is inside `router_ms` and `total_ms`) for H2's cost."""
    pipe, searches = learned_pipeline(overlay, monkeypatch, "R2")
    res = pipe.answer("FAKE: pwede ba akong paalisin agad?", "FIL", "S0001-FIL")
    assert res.route.retrieval_ops == 3 and res.probe_ops == 2
    assert res.retrieval_ops == 5 and len(searches) == 5


def test_a_helper_call_keeps_its_finish_reason(overlay, monkeypatch):
    """A rewrite cut off at the token cap is logged as `length`, like an answer."""
    from lexroute.llm.base import LLMResponse
    from lexroute.llm.stub import StubBackend

    real = StubBackend._generate

    def cut(self, prompt_name, prompt):
        r = real(self, prompt_name, prompt)
        if prompt_name.startswith("rewrite"):
            return LLMResponse(
                r.text, r.model, r.tokens_in, r.tokens_out, 0, finish_reason="length"
            )
        return r

    monkeypatch.setattr(StubBackend, "_generate", cut)
    assert run(overlay, "c3", extra=["--limit", "1"]) == 0
    (line,) = log_of(rows()[0]["run_id"])
    assert [(c.purpose, c.finish_reason) for c in line.llm_calls] == [
        ("rewrite", "length"), ("answer", "stop"),
    ]  # fmt: skip


def test_what_a_resume_compares_and_what_it_ignores():
    """The same run: the same commit, config hash, prompt and data fingerprints and model
    settings. A tag added to the commit later, a path typed another way, other packages or
    another machine change nothing."""
    from lexroute import manifest

    def m(**over):
        base = {
            "code": {"tag": "abc1234", "commit": "a" * 40, "dirty": False},
            "config": {"path": "configs/c2.yaml", "sha256": "1" * 64, "overlay": "configs/m0.yaml"},
            "prompts": {"answer": {"name": "answer_v2", "sha256": "2" * 64}},
            "model": {"key": "gemma-4-31b", "revision": "r1", "entry": {"family": "Google"}},
            "data": {"questions": {"path": "data/questions_v0b.jsonl", "sha256": "3" * 64}},
            "packages": {"numpy": "2.3.5"}, "platform": "Linux", "python": "3.12.1",
        }  # fmt: skip
        base.update(over)
        return base

    same = m(
        code={"tag": "m0-m0.1c", "commit": "a" * 40, "dirty": False},  # tagged afterwards
        config={"path": "./configs/c2.yaml", "sha256": "1" * 64, "overlay": "configs/m0.yaml"},
        data={"questions": {"path": "data\\questions_v0b.jsonl", "sha256": "3" * 64}},
        packages={"numpy": "2.4.0"}, platform="Windows", python="3.13.0",
    )  # fmt: skip
    assert manifest.differences(m(), same) == []
    changed = m(
        code={"tag": "m0-m0.1c", "commit": "b" * 40, "dirty": True},
        prompts={"answer": {"name": "answer_v2", "sha256": "9" * 64}},
        model={"key": "gemma-4-31b", "revision": "r2", "entry": {"family": "Google"}},
        data={"questions": {"path": "data/questions_v0b.jsonl", "sha256": "8" * 64}},
    )
    assert manifest.differences(m(), changed) == [
        "code: commit, dirty", "prompts: answer", "model: revision", "data: questions",
    ]  # fmt: skip
    assert manifest.differences(m(), m(config={"sha256": "7" * 64})) == ["config: sha256"]
