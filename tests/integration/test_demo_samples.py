"""The demo's built-in samples end to end on the FAKE fixture corpus with the stub LLM (Build
specs: demo, Built-in samples): `run` C1 and C5, score them, judge them with the stub judge,
`sample demo`, then `demo --web --samples`."""

import json
import threading
from pathlib import Path

import pytest
from conftest import build_run_workspace
from test_demo_web import _loopback_only, files_under, get, post  # noqa: F401 - a fixture
from test_run import run

from lexroute import cli, demo, demo_samples, io
from lexroute.eval import judge, scoring
from lexroute.llm.stub import StubBackend

V = "vt"
SAMPLES = Path("data") / f"demo_samples_{V}.jsonl"
TIMES = ("seconds", "total_s", "router_ms")  # wall time: never the same twice


@pytest.fixture
def overlay(tmp_path, monkeypatch):
    """The run workspace, its seeds given FAKE Stage A answer points for the judge."""
    ov = build_run_workspace(tmp_path, monkeypatch)
    path = Path("data") / f"questions_{V}.jsonl"
    seeds = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    for s in seeds:
        s["stage_a"] = {
            "situation": "FAKE",
            "legal_issue": "FAKE",
            "answer_points": [
                {"point": f"FAKE point {c} of {s['seed_id']}", "source": "CC-9001"} for c in "ab"
            ],
        }
    path.write_text("".join(json.dumps(s) + "\n" for s in seeds), encoding="utf-8")
    return ov


def as_m0(registry=Path("runs/registry.csv")):
    """The stub runs as a step's real runs: `report m0`, the judge and the samples leave
    stub rehearsals out on purpose, so the test renames their step and notes."""
    text = registry.read_text(encoding="utf-8")
    registry.write_text(
        text.replace(",P3.9,", ",M0.1,").replace("backend stub", "rehearsal"), encoding="utf-8"
    )


def score_all():
    quiet = lambda s: None  # noqa: E731
    for kind in ("retrieval", "citations", "cost"):
        scoring.write(kind, V, step="M0.1", say=quiet)
    judge.score(V, "M0.1", StubBackend(model="muse-glimmer-30b"), say=quiet)


@pytest.fixture
def scored(overlay):
    assert run(overlay, "c1", "c5") == 0
    as_m0()
    score_all()
    return overlay


def draw(*extra):
    return cli.main(["sample", "demo", "--version", V, "--step", "M0.1", *extra])


def rows():
    return [json.loads(x) for x in SAMPLES.read_text(encoding="utf-8").splitlines()]


def test_the_samples_file(scored, capsys):
    assert draw() == 0
    out = capsys.readouterr().out
    assert out.startswith(f"wrote data/demo_samples_{V}.jsonl: ")
    assert "from gemma-4-31b, conditions C1, C5; sha256 " in out
    got = rows()
    ids = list(dict.fromkeys(x["sample"] for x in got))
    assert ids == [f"S{i:02d}" for i in range(1, len(ids) + 1)]
    for sid in ids:  # each sample under C1, then C5, on the same question
        pair = [x for x in got if x["sample"] == sid]
        assert [x["condition"] for x in pair] == ["C1", "C5"]
        assert len({x["question_id"] for x in pair}) == 1
    # The cells: C5's route x language, in order, at most two each; the summary counts them.
    order = [(x["route"], x["lang"]) for x in got if x["condition"] == "C5"]
    cells = [c for c in demo_samples.CELLS if c in order]
    assert order == sorted(order, key=cells.index)
    for r, lang in demo_samples.CELLS:
        n = order.count((r, lang))
        assert n <= 2 and f"{r} · {demo_samples.LANG_WORD[lang]} {n}" in out
    x = got[0]
    assert x["draw_seed"] == 2026 and x["draw"].startswith("Drawn, not picked: 2 per route")
    assert x["generator"] == "gemma-4-31b" and x["index_version"] == V
    s = x["scores"]
    assert set(s) == {"recall_at_5", "recall_at_10", "citations", "points", "points_verdicts",
                      "legally_wrong", "correct_judge", "correct_human", "tokens_in",
                      "tokens_out"}  # fmt: skip
    assert len(s["points_verdicts"]) == len(s["points"]) > 0
    assert s["correct_human"] is None  # no grading copy on this machine
    # The stub judge marks every point covered when the answer cites; correct follows.
    for y in got:
        cites = bool(y["scores"]["citations"])
        assert y["scores"]["correct_judge"] == cites
        assert set(y["scores"]["points_verdicts"]) == {"covered" if cites else "missing"}
    # Drawn once.
    assert draw() == 1
    assert "exists; the samples are drawn once" in capsys.readouterr().err


def test_a_stored_answer_looks_exactly_like_the_live_one(scored):
    """The rebuild from the log line gives the stages a live answer gets: same route, lists,
    sources, context, evidence and citations (only wall times differ)."""
    assert draw() == 0
    d = demo.Demo(["configs/c1.yaml", "configs/c5.yaml"], overlay=str(scored), backend="stub",
                  samples=SAMPLES)  # fmt: skip
    for s in d.samples_json()["samples"]:
        live = d.ask_json("", s["sample"])
        for stored, now in zip(s["conditions"], live["conditions"], strict=True):
            assert now["compare"] == {"same": True}  # the stub answers the same every time
            for k in ("language", "router", "searched", "lists", "found", "context"):
                assert stored[k] == now[k], (s["sample"], stored["condition"], k)
            assert stored["answer"]["text"] == now["answer"]["text"]
            assert stored["answer"]["citations"] == now["answer"]["citations"]
            assert stored["cost"]["llm_calls"] == now["cost"]["llm_calls"]
            assert stored["cost"]["searches"] == now["cost"]["searches"]
            assert stored["rerun"] is None


def test_unscored_runs_are_refused(overlay, capsys):
    assert run(overlay, "c1", "c5") == 0
    as_m0()
    assert draw() == 1
    err = capsys.readouterr().err
    assert "not scored yet: scores/retrieval_vt.csv, scores/citations_vt.csv" in err
    assert "scores/judge_calls_vt.jsonl missing (samples come from scored runs only)" in err
    assert not SAMPLES.exists()


def test_the_cells_need_c5_and_one_generator_that_ran(scored, capsys):
    assert draw("--conditions", "C1") == 1
    assert "--conditions must include C5" in capsys.readouterr().err
    assert draw("--model", "qwen-3.6-27b") == 1
    assert "no step M0.1 runs of qwen-3.6-27b (generators: gemma-4-31b)" in capsys.readouterr().err
    assert draw("--per-cell", "0") == 1
    assert "--per-cell must be at least 1" in capsys.readouterr().err
    assert not SAMPLES.exists()


def test_dry_run(scored, capsys):
    assert draw("--dry-run") == 0
    assert capsys.readouterr().out == (
        "would read runs/registry.csv, the M0.1 logs of C1, C5 and the vt score files; "
        "write data/demo_samples_vt.jsonl\n"
    )
    assert not SAMPLES.exists()


def test_a_citations_file_from_another_corpus_is_refused(scored, capsys):
    """The per-citation checks are made again here, against this machine's corpus; a score
    file that counts differently was made from another corpus, so the draw stops."""
    assert draw() == 0
    x = rows()[0]
    SAMPLES.unlink()
    path = Path("scores/citations_vt.csv")
    lines = path.read_text(encoding="utf-8").splitlines()
    i = lines[0].split(",").index("n_exist")
    for k, raw in enumerate(lines[1:], start=1):
        cells = raw.split(",")
        if cells[:2] == [x["run_id"], x["question_id"]]:
            cells[i] = str(int(cells[i]) + 1)
            lines[k] = ",".join(cells)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert draw() == 1
    err = capsys.readouterr().err
    assert f"{x['run_id']}:{x['question_id']}: the citations score file differs" in err
    assert "rescore citations here" in err and not SAMPLES.exists()


# The page ----------------------------------------------------------------------------------------


@pytest.fixture
def page(scored):
    assert draw() == 0
    servers = []

    def start(*conditions, model=None):
        d = demo.Demo([f"configs/{c}.yaml" for c in conditions], overlay=str(scored),
                      backend="stub", model=model, samples=SAMPLES)  # fmt: skip
        srv = demo.make_server(d, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}"

    yield start
    for srv in servers:
        srv.shutdown()
        srv.server_close()


def test_the_page_lists_the_samples_with_every_score(page, tmp_path):
    base = page("c1", "c5")
    before = files_under(tmp_path)
    status, kind, body = get(f"{base}/samples")
    assert status == 200 and kind.startswith("application/json")
    data = json.loads(body)
    assert data["rule"].startswith("Drawn, not picked")
    first = data["samples"][0]
    assert first["sample"] == "S01" and first["lang"] in ("English", "Filipino")
    c1, c5 = first["conditions"]
    assert (c1["condition"], c5["condition"]) == ("C1", "C5")
    assert c1["stored"]["run_id"] != c5["stored"]["run_id"] and c5["rerun"] is None
    assert c5["router"]["route"] == first["route"]
    assert "scores" in c5 and "answer" in c5 and "found" in c5
    health = json.loads(get(f"{base}/health")[2])
    assert health["samples"] == len(data["samples"])
    page_html = get(f"{base}/")[2].decode()
    assert 'fetch("samples")' in page_html and "Run again live" in page_html
    assert "No answer key: recall and the grade need a checked answer key" in page_html
    assert files_under(tmp_path) == before  # writes nothing


def test_run_again_live_says_whether_it_is_the_same(page, tmp_path):
    base = page("c5")
    before = files_under(tmp_path)
    status, data = post(f"{base}/ask", json.dumps({"sample": "S01"}).encode())
    assert status == 200 and data["sample"] == "S01"
    (c5,) = data["conditions"]
    assert c5["compare"] == {"same": True}
    assert data["question"] == rows()[0]["question"]
    assert files_under(tmp_path) == before


def test_a_typed_question_is_not_compared(page):
    base = page("c5")
    status, data = post(f"{base}/ask", json.dumps({"question": "FAKE: rupati?"}).encode())
    assert status == 200 and "compare" not in data["conditions"][0] and "sample" not in data


def test_run_again_is_withheld_when_the_run_does_not_match(page):
    base = page("c5", model="qwen-3.6-27b")
    data = json.loads(get(f"{base}/samples")[2])
    (c1, c5) = data["samples"][0]["conditions"]
    assert c1["rerun"] == "C1 is not loaded in this demo"
    assert c5["rerun"] == "the stored answer is from gemma-4-31b; this demo runs qwen-3.6-27b"
    status, live = post(f"{base}/ask", json.dumps({"sample": "S01"}).encode())
    assert status == 200
    assert live["conditions"][0]["compare"] == {
        "why": "the stored answer is from gemma-4-31b; this demo runs qwen-3.6-27b"
    }


def test_an_unknown_sample_is_refused(page):
    base = page("c5")
    assert post(f"{base}/ask", json.dumps({"sample": "S99"}).encode()) == (
        400, {"error": "no sample S99"},
    )  # fmt: skip


def test_samples_need_the_page(scored, capsys):
    argv = ["demo", "--overlay", str(scored), "--backend", "stub", "--samples", str(SAMPLES)]
    assert cli.main(argv) == 1
    assert "--samples shows them on the page, so it needs --web" in capsys.readouterr().err


def test_a_missing_samples_file_is_refused(scored, capsys):
    argv = ["demo", "--overlay", str(scored), "--backend", "stub", "--web", "--samples",
            "data/demo_samples_none.jsonl"]  # fmt: skip
    assert cli.main(argv) == 1
    assert "data/demo_samples_none.jsonl not found (make it with lexroute sample demo)" in (
        capsys.readouterr().err
    )


def test_the_draw_reads_no_test_split(scored):
    """Every seed the samples read comes through the sealed-split guard."""
    got = {x["seed_id"] for x in (draw() == 0 and rows())}
    seeds = {s.seed_id for s in io.read_unsealed_seeds(f"data/questions_{V}.jsonl")}
    assert got <= seeds


def test_each_way_a_live_answer_is_compared(scored, monkeypatch):
    """Same, differs from character N, another index, a condition the sample lacks, a live
    answer that failed."""
    from lexroute.llm import LLMError

    assert draw() == 0
    d = demo.Demo(["configs/c5.yaml", "configs/c2.yaml"], overlay=str(scored), backend="stub",
                  samples=SAMPLES)  # fmt: skip
    c5 = d.samples["S01"][1]
    text = c5["stages"]["answer"]["text"]
    c5["stages"]["answer"]["text"] = text[:7] + "#" + text[8:]
    c5_live, c2_live = d.ask_json("", "S01")["conditions"]
    assert c5_live["compare"] == {"same": False, "from": 8}
    assert c2_live["compare"] == {"why": "this sample has no stored C2 answer"}
    c5["index_version"] = "v0"
    assert d.ask_json("", "S01")["conditions"][0]["compare"] == {
        "why": "the stored answer used index v0; this demo has vt"
    }
    c5["index_version"] = V

    def fails(*a, **k):
        raise LLMError("FAKE: the model went away")

    monkeypatch.setattr(d.conditions[0].pipe, "answer", fails)
    got = d.ask_json("", "S01")["conditions"][0]
    assert got["error"] == "FAKE: the model went away"
    assert got["compare"] == {"why": "the live answer failed"}
    with pytest.raises(KeyError, match="no sample S99"):
        d.ask_json("", "S99")


def test_no_seed_with_every_answer_judged(scored, capsys):
    path = Path("scores/answers_vt.csv")
    path.write_text(path.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    assert draw() == 1
    assert "no in-scope seed of step M0.1 has every answer judged under C1, C5 with " in (
        capsys.readouterr().err
    )
