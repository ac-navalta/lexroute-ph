"""The M0 judge dry run (Build specs: The M0 judge dry run; The M0.2 readings, item 8).
Hand-made registry, logs and FAKE seeds; kappa worked by hand."""

import csv
from pathlib import Path

import pytest
from test_eval_readings import GEMMA, QWEN, add, line

from lexroute import cli, io, registry
from lexroute.eval import grading, readings
from lexroute.schemas import Seed

V = "vt"
SEALION = "sea-lion-v4.5-27b"
GENS = (SEALION, GEMMA, QWEN)


def seed(sid, level, *, oos=False, points=2):
    return Seed.model_validate({
        "seed_id": sid, "split": "m0", "out_of_scope": oos,
        "spec": {"writer": "glm-5.2", "level": level, "persona": "tenant",
                 "question_type": "definition", "fil_band_target": "mid"},
        "questions": {"EN": {"question_id": f"{sid}-EN", "text": f"FAKE EN {sid}"},
                      "FIL": {"question_id": f"{sid}-FIL", "text": f"FAKE FIL {sid}"}},
        "stage_a": {"situation": "FAKE", "legal_issue": "FAKE", "answer_points": [
            {"point": f"FAKE point {chr(97 + i)} of {sid}", "source": "CC-9001"}
            for i in range(points)]},
        "checks": {"status": "PASS"}, "gold": {"statutes": [] if oos else ["CC-9001"]},
    })  # fmt: skip


# L1 S0001–S0005, L2 S0006–S0008, L3 S0009–S0012; S0012's FIL answer is missing from Qwen's
# C5, so it can't be drawn; S0013 is out of scope.
SEEDS = (
    [seed(f"S{i:04d}", "L1") for i in range(1, 6)]
    + [seed(f"S{i:04d}", "L2") for i in range(6, 9)]
    + [seed(f"S{i:04d}", "L3") for i in range(9, 13)]
    + [seed("S0013", "L1", oos=True)]
)
QIDS = [f"{s.seed_id}-{lang}" for s in SEEDS for lang in ("EN", "FIL")]


@pytest.fixture
def ws():
    io.write_jsonl(Path("data") / f"questions_{V}.jsonl", SEEDS)
    registry.init("runs/registry.csv")
    for gen in GENS:
        for cond in ("C1", "C5"):
            rid = f"{cond}_{gen}"
            qs = [q for q in QIDS if not (gen == QWEN and cond == "C5" and q == "S0012-FIL")]
            add(rid, cond, gen, [
                line(rid, cond, q, answer=f"FAKE answer {cond} {gen} {q}").model_copy(
                    update={"question": f"FAKE asked {q}"})
                for q in qs
            ])  # fmt: skip
    return Path("data")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_level_quota():
    assert grading.level_quota(10) == {"L1": 4, "L2": 3, "L3": 3}
    assert grading.level_quota(11) == {"L1": 4, "L2": 4, "L3": 3}
    assert grading.level_quota(9) == {"L1": 3, "L2": 3, "L3": 3}


def test_the_sample(ws):
    sheet, key = grading.write_sample(V, say=lambda s: None)
    rows, keys = read(sheet), read(key)
    assert len(rows) == len(keys) == 40
    assert list(rows[0]) == list(grading.SHEET_COLUMNS)
    assert list(keys[0]) == list(grading.KEY_COLUMNS)
    assert [r["answer_id"] for r in rows] == [k["answer_id"] for k in keys]
    assert len({r["answer_id"] for r in rows}) == 40
    assert sum(k["lang"] == "EN" for k in keys) == 20
    assert sum(k["condition"] == "C1" for k in keys) == 20
    by_seed = {}
    for k in keys:
        by_seed.setdefault(k["seed_id"], set()).add((k["generator"], k["level"]))
    assert all(len(v) == 1 for v in by_seed.values())  # one generator per seed
    levels = [next(iter(v))[1] for v in by_seed.values()]
    gens = [next(iter(v))[0] for v in by_seed.values()]
    assert (levels.count("L1"), levels.count("L2"), levels.count("L3")) == (4, 3, 3)
    assert (gens.count(SEALION), gens.count(GEMMA), gens.count(QWEN)) == (4, 3, 3)
    assert {"S0012", "S0013"}.isdisjoint(by_seed)  # incomplete; out of scope
    # Blind: nothing names a condition, generator, run or seed; points carry no source ID.
    for r in rows:
        cells = " ".join(v for k, v in r.items() if k != "answer")
        assert not any(t in cells for t in ("C1", "C5", "gemma", "qwen", "sea-lion", "CC-"))
        assert all(r[f"grade_{i}"] == "" for i in range(1, 5))
        assert r["legally_wrong"] == r["minutes"] == r["grader"] == ""
    k0 = keys[0]
    r0 = rows[0]
    sid = k0["seed_id"]
    assert r0["reference"] == f"1. FAKE point a of {sid} 2. FAKE point b of {sid}"
    assert (r0["point_1"], r0["point_2"], r0["point_3"]) == (
        f"FAKE point a of {sid}",
        f"FAKE point b of {sid}",
        "",
    )
    assert r0["question"] == f"FAKE asked {k0['question_id']}"  # the text the run logged
    assert r0["answer"] == f"FAKE answer {k0['condition']} {k0['generator']} {k0['question_id']}"
    assert len({k["seed_id"] for k in keys[:4]}) > 1  # shuffled, not seed by seed


def test_the_sample_is_the_same_every_time(ws):
    runs = readings.m0_runs(registry.read("runs/registry.csv"), "M0.1")
    logs = {r.run_id: readings.latest_lines(Path("runs") / f"{r.run_id}.jsonl")
            for r in runs.main}  # fmt: skip
    seeds = {V: {s.seed_id: s for s in SEEDS}}
    first = [(a.answer_id, a.line.question_id) for a in grading.draw(runs, logs, seeds)]
    again = [(a.answer_id, a.line.question_id) for a in grading.draw(runs, logs, seeds)]
    assert first == again


def test_refusals(ws):
    grading.write_sample(V, say=lambda s: None)
    with pytest.raises(grading.GradingError, match="drawn once"):
        grading.write_sample(V, say=lambda s: None)
    with pytest.raises(grading.GradingError, match="only 3 L2 seeds have every answer; 4"):
        grading.write_sample("v2", n_seeds=12, say=lambda s: None)


def test_more_than_four_points_is_refused(ws):
    runs = readings.m0_runs(registry.read("runs/registry.csv"), "M0.1")
    logs = {r.run_id: readings.latest_lines(Path("runs") / f"{r.run_id}.jsonl")
            for r in runs.main}  # fmt: skip
    seeds = {V: {s.seed_id: seed(s.seed_id, s.spec.level, oos=s.out_of_scope, points=5)
                 for s in SEEDS}}  # fmt: skip
    with pytest.raises(grading.GradingError, match="more than 4 answer points"):
        grading.draw(runs, logs, seeds)


def test_the_command(ws, capsys):
    assert cli.main(["sample", "grading", "--split", "m0", "--version", V, "--dry-run"]) == 0
    assert f"write data/grading_{V}.csv and data/grading_{V}_key.csv" in capsys.readouterr().out
    assert not Path(f"data/grading_{V}.csv").exists()
    assert cli.main(["sample", "grading", "--frac", "0.1"]) == 1
    assert "(P7.5): not implemented yet" in capsys.readouterr().err
    assert cli.main(["sample", "grading", "--split", "m0", "--version", V]) == 0
    out = capsys.readouterr().out
    assert f"wrote data/grading_{V}.csv: 40 answers from 10 seeds ({SEALION} 4" in out
    assert "the private key" in out
    assert cli.main(["sample", "grading", "--split", "m0", "--version", V]) == 1
    assert "drawn once" in capsys.readouterr().err


# Reading the grades back ---------------------------------------------------------------------


def fill(who, correct_ids, minutes, *, partial=(), wrong=(), version=V):
    """A member's copy: correct answers have every point covered; the others have point 1
    missing (or partial, for `partial`); `wrong` marks legally_wrong yes."""
    key = {k["answer_id"]: k for k in read(f"data/grading_{version}_key.csv")}
    rows = read(f"data/grading_{version}.csv")
    for r in rows:
        n = int(key[r["answer_id"]]["n_points"])
        ok = r["answer_id"] in correct_ids
        for i in range(1, n + 1):
            r[f"grade_{i}"] = (
                "covered"
                if ok or i > 1
                else ("partial" if r["answer_id"] in partial else "missing")
            )
        r["legally_wrong"] = "yes" if r["answer_id"] in wrong else "no"
        r["minutes"], r["grader"] = str(minutes), who
    path = Path(f"data/grading_{version}_{who}.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


@pytest.fixture
def drawn(ws):
    grading.write_sample(V, say=lambda s: None)
    return sorted(k["answer_id"] for k in read(f"data/grading_{V}_key.csv"))


def test_kappa_hand_computed(drawn):
    """40 answers. A: the first 20 (in ID order) correct; B: the first 18 and the 21st–22nd.
    Both correct 18, both incorrect 18, split 4: p_o = 36/40 = 0.9; each says correct half the
    time, so p_e = 0.5 × 0.5 + 0.5 × 0.5 = 0.5; κ = (0.9 − 0.5) / (1 − 0.5) = 0.80. On the
    31st both say incorrect, but B grades its point 1 partial, not missing."""
    L = drawn
    fill("aa", set(L[:20]), 3)
    fill("bb", set(L[:18] + L[20:22]), 2.5, partial={L[30]})
    out = "\n".join(grading.dry_run_section(V, Path("data"), n_resamples=200))
    assert "| aa | 40 | 50% (20/40) | 3.0 |" in out
    assert "| bb | 40 | 50% (20/40) | 2.5 |" in out
    assert "**aa and bb:** agree on correct/incorrect for 36 of 40" in out
    assert "| all | 0.80 | " in out
    assert "| EN | " in out and "| FIL | " in out
    assert f"- To settle (4): {L[18]}, {L[19]}, {L[20]}, {L[21]}" in out
    assert "- Agree on correct but differ in a point grade or legally_wrong: 1" in out
    assert f"No settled copy yet (`data/grading_{V}_settled.csv`)." in out
    fill("settled", set(L[:19] + L[20:21]), 1)
    out = "\n".join(grading.dry_run_section(V, Path("data"), n_resamples=200))
    assert "**Settled copy:** 40 answers, correct 50% (20/40)" in out
    assert "No settled copy yet" not in out


def test_legally_wrong_makes_an_answer_incorrect(drawn):
    fill("aa", set(drawn), 3)
    fill("bb", set(drawn), 3, wrong={drawn[0]})
    out = "\n".join(grading.dry_run_section(V, Path("data"), n_resamples=50))
    assert "| bb | 40 | 98% (39/40) | 3.0 |" in out
    assert f"- To settle (1): {drawn[0]}" in out


def test_a_copy_filled_in_wrongly_is_refused(drawn):
    path = fill("aa", set(drawn[:20]), 3)
    rows = read(path)
    rows[0]["grade_1"] = "yes"
    rows[1]["legally_wrong"] = "maybe"
    rows[2]["minutes"] = ""
    rows[3]["minutes"] = "two"
    rows[4]["answer_id"] = "zzzzzz"
    rows.pop()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(grading.GradingError) as e:
        grading.dry_run_section(V, Path("data"))
    msg = str(e.value)
    assert "row 2 (" in msg and "grade_1 must be covered, partial or missing" in msg
    assert "legally_wrong must be yes or no" in msg
    assert "minutes must be a number above 0" in msg
    # 6 problems: grade, legally_wrong, two minutes, the unknown ID, and one line for the 2
    # missing answers (the popped row and the one whose ID was changed); 5 shown.
    assert "2 answers missing" not in msg and msg.endswith("; and 1 more")


def test_a_comma_decimal_is_read(drawn):
    path = fill("aa", set(drawn), 3)
    rows = read(path)
    for r in rows:
        r["minutes"] = "2,5"
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    assert "| aa | 40 | 100% (40/40) | 2.5 |" in "\n".join(grading.dry_run_section(V))


def test_bootstrap_kappa_edges():
    assert grading.bootstrap_kappa({}, 10) == (None, None, None, 0)
    same = {"s1": [(True, True)], "s2": [(True, True)]}
    assert grading.bootstrap_kappa(same, 10) == (None, None, None, 10)
    mixed = {"s1": [(True, True)], "s2": [(False, False)]}
    est, low, high, left = grading.bootstrap_kappa(mixed, 400)
    assert est == 1.0 and low == high == 1.0 and 0 < left < 400  # one-seed draws: undefined


def test_the_section_before_and_after_the_sample(ws):
    assert grading.dry_run_section(V) is None
    assert "Judge dry run" not in readings.build("m0", "M0.1")
    grading.write_sample(V, say=lambda s: None)
    out = "\n".join(grading.dry_run_section(V))
    assert f"The sample is drawn (40 answers); no member's copy yet (`data/grading_{V}_" in out


def test_the_report_shows_the_members(drawn):
    fill("aa", set(drawn[:20]), 3)
    fill("bb", set(drawn[:20]), 3)
    # report m0 reads the version given; the sample here is version vt
    assert "## Judge dry run: the members" in readings.build(V, "M0.1")


def test_a_copy_with_rows_missing_names_how_many(drawn):
    path = fill("aa", set(drawn), 3)
    rows = read(path)[:-2]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(grading.GradingError, match="2 answers missing, e.g. "):
        grading.dry_run_section(V)
