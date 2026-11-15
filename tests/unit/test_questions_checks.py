"""P2.4 checks and P2.4a reports, with stub writers and fake encoders (no network, no GPU)."""

import itertools
import json
from pathlib import Path

import numpy as np
import pytest
from conftest import write_plan_corpus

from lexroute import cli, io
from lexroute.llm.stub import StubBackend
from lexroute.questions import checks, load_seeds, report, save_seeds, writers
from lexroute.questions.overlap import lcs_length, rouge_l, top_share
from lexroute.schemas import CallLogLine, Rating, Seed, SeedSpec, TryResult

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
A = ["questions", "stage-a", "--version", "v0", "--backend", "stub"]
B = ["questions", "stage-b", "--version", "v0", "--backend", "stub"]
CHECK = ["questions", "check", "--version", "v0", "--backend", "stub"]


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
    """The prompt-following stub, with a running number added to each question, so no two
    questions are the same text."""

    def reply_for(self, prompt_name, prompt):
        text = super().reply_for(prompt_name, prompt)
        if prompt_name.startswith("qgen_b"):
            n = next(_N)
            q = json.loads(text)["question"]
            return json.dumps({"question": f"{q} FAKE-{n}"})
        return text


def use(monkeypatch, factory, encoder=UniqueEncoder):
    monkeypatch.setattr(
        writers, "make_backends", lambda keys, backend: {k: factory(k) for k in keys}
    )
    monkeypatch.setattr(checks, "make_encoder", lambda name: encoder())


@pytest.fixture
def generated(tmp_path, repo_configs, monkeypatch):
    write_plan_corpus(Path("data"), "vt")
    use(monkeypatch, lambda k: Varied(model=k))
    assert cli.main(PLAN) == 0 and cli.main(A) == 0 and cli.main(B) == 0
    return tmp_path


def calls(step="check"):
    return [x for x in io.read_jsonl("data/qgen_calls_v0.jsonl", CallLogLine) if x.step == step]


# Overlap (hand-computed) ------------------------------------------------------------------


def test_lcs_and_rouge_l():
    assert lcs_length(list("abcbdab"), list("bdcaba")) == 4
    assert lcs_length([], ["a"]) == 0
    # question tokens: fake kupa rule lomi (4); source has fake ... rule ... lomi -> 3 of 4
    assert rouge_l("The FAKE kupa rule for lomi?", "a fake rule about the lomi") == 0.75
    assert rouge_l("the a of", "anything") == 0.0


def test_top_share_ties_and_zeros():
    vals = {f"S{i:04d}": v for i, v in enumerate([0.9, 0.5, 0.5, 0.1, 0, 0, 0, 0, 0, 0, 0, 0])}
    # n = 12 -> k = 2; the 2nd highest is 0.5, so both 0.5s are flagged with the 0.9
    assert top_share(vals) == {"S0000", "S0001", "S0002"}
    assert top_share({"S0001": 0.0}) == set() and top_share({}) == set()


# The full check, all passing --------------------------------------------------------------


def test_check_all_writers_every_seed_passes(generated, capsys):
    assert cli.main([*CHECK, "--checker", "all"]) == 0
    out = capsys.readouterr().out
    assert "check: 55 of 55 seeds to check; this run: 55; LLM checks for 50" in out
    assert "Status: PASS 55, REGENERATE 0, RELABEL 0, DROP 0, not checked 0" in out
    # Progress: two lines per seed, then the near-duplicate step.
    lines = out.splitlines()
    assert sum(line.startswith("[") and line.endswith(" checking ...") for line in lines) == 55
    assert any(line.startswith("[55/55] S") and " done in " in line for line in lines)
    assert any("; votes in" in line for line in lines)
    assert any("; out of scope" in line for line in lines)
    assert "near-duplicates: comparing every pair of questions ..." in lines
    seeds = load_seeds("v0")
    for s in seeds:
        ch = s.checks
        assert ch.status == "PASS" and [t.status for t in ch.by_try] == ["PASS"]
        assert ch.banned_terms_ok and ch.language_ok and ch.band_match
        assert s.questions.FIL.cs_band == s.spec.fil_band_target
        if s.out_of_scope:
            assert ch.answerable is None and ch.necessity == "n/a" and not ch.llm_votes
            continue
        assert ch.answerable is True
        assert ch.necessity == ("n/a" if s.spec.level == "L1" else "pass")
        assert {v.checker for v in ch.llm_votes} == {"glm-5.2", "minimax-m3"}
        assert 0 <= ch.overlap_en <= 1
    # Calls: per checker, 1 for L1 (answerability) and 3 for L2/L3 (plus 2 necessity).
    n_l1 = sum(s.spec.level == "L1" and not s.out_of_scope for s in seeds)
    assert len(calls()) == 2 * (n_l1 + 3 * (50 - n_l1))
    text = Path("docs/cards/check_report_v0.md").read_text(encoding="utf-8")
    for head in (
        "## Status",
        "## Pass rate per check",
        "## Filipino bands",
        "## L3 seeds",
        "## Near-duplicates",
        "## Highest overlap",
        "## Out-of-scope questions",
    ):
        assert head in text
    assert "| all | 55 | 55 | 0 | 0 | 0 | 0 |" in text
    # A rerun makes no LLM call: every try already has its votes.
    capsys.readouterr()
    assert cli.main([*CHECK, "--checker", "all"]) == 0
    assert "LLM checks for 0" in capsys.readouterr().out
    assert len(calls()) == 2 * (n_l1 + 3 * (50 - n_l1))


def test_the_other_writer_runs_the_checks(generated):
    assert cli.main(CHECK) == 0
    for s in load_seeds("v0"):
        if not s.out_of_scope:
            assert [v.checker for v in s.checks.llm_votes] == [
                writers.other_writer(s.spec.writer, ["glm-5.2", "minimax-m3"])
            ]
    by_seed = {s.seed_id: s.spec.writer for s in load_seeds("v0")}
    assert all(c.model != by_seed[c.seed_id] for c in calls())


def test_writer_report_before_ratings(generated, capsys):
    assert cli.main([*CHECK, "--checker", "all"]) == 0
    assert cli.main(["questions", "report", "--version", "v0", "--by", "writer"]) == 0
    out = capsys.readouterr().out
    assert "First-try pass (>= 60%): 100% (clears)" in out
    assert "Pairs equivalent (>= 85%): – (not measured)" in out
    assert "Not decided yet: 55 of 55 accepted seeds still need settled ratings" in out
    text = Path("docs/cards/writer_check_v0.md").read_text(encoding="utf-8")
    assert "## Band hits by target band" in text and "## How lenient" in text


def test_dry_run_and_missing_encoder(generated, monkeypatch, capsys):
    assert cli.main([*CHECK, "--dry-run"]) == 0
    assert "would update" in capsys.readouterr().out

    def no_encoder(name):
        raise RuntimeError("needs bge-m3: run on Colab (RS-06)")

    monkeypatch.setattr(checks, "make_encoder", no_encoder)
    assert cli.main(CHECK) == 1
    assert "RS-06" in capsys.readouterr().err


# Failures and statuses --------------------------------------------------------------------


def test_necessity_failure_relabels_then_passes(generated, monkeypatch, capsys):
    always = json.dumps({"points": [], "all_supported": True})
    use(monkeypatch, lambda k: Varied(model=k, responses={"check": always}))
    assert cli.main(CHECK) == 0
    seeds = load_seeds("v0")
    multi = [s for s in seeds if s.checks.status == "RELABEL"]
    assert len(multi) == 33  # every L2 and L3 seed
    for s in multi:
        assert s.spec.level == "L1" and len(s.spec.source_units) == 1
        assert s.spec.source_units[0].startswith("CC-") and s.provenance.segmentation is None
        assert {p.source for p in s.stage_a.answer_points} == set(s.spec.source_units)
        assert s.checks.by_try[0].failed == ["necessity"]
    assert cli.main(CHECK) == 0  # the next check decides it, on the same try
    again = {s.seed_id: s for s in load_seeds("v0")}
    for s in multi:
        assert again[s.seed_id].checks.status == "PASS"
        assert [t.status for t in again[s.seed_id].checks.by_try] == ["RELABEL"]
    capsys.readouterr()
    assert cli.main(["questions", "report", "--version", "v0"]) == 0
    out = capsys.readouterr().out
    for w in ("glm-5.2", "minimax-m3"):
        mine = [s for s in again.values() if s.spec.writer == w]
        first = sum(s.checks.by_try[0].status == "PASS" for s in mine) / len(mine)
        mark = "clears" if first >= 0.6 else "MISSES"
        assert f"{w}:\n  First-try pass (>= 60%): {100 * first:.0f}% ({mark})" in out


class OnlyDecisions(Varied):
    """Supported whenever the sources hold only a decision's passages."""

    def reply_for(self, prompt_name, prompt):
        if prompt_name.startswith("check"):
            src = prompt.split("SOURCES:", 1)[1].split("REQUIRED POINTS:", 1)[0]
            ok = "[CC-" not in src
            return json.dumps({"points": [], "all_supported": ok or "[GR-" in src})
        return super().reply_for(prompt_name, prompt)


def test_a_seed_covered_by_its_decision_alone_is_dropped(generated, monkeypatch):
    use(monkeypatch, lambda k: OnlyDecisions(model=k))
    assert cli.main(CHECK) == 0
    for s in load_seeds("v0"):
        if s.spec.level == "L3":
            assert s.checks.status == "DROP" and s.checks.necessity == "fail"
            assert any("only the decision" in h.change for h in s.history)
    # The check report names each dropped seed (the v0d card's line had no ID).
    card = Path("docs/cards/check_report_v0.md").read_text(encoding="utf-8")
    section = card.split("## Relabelled and dropped", 1)[1].split("\n## ", 1)[0]
    l3 = [s.seed_id for s in load_seeds("v0") if s.spec.level == "L3"]
    assert all(f"- {sid}: dropped" in section for sid in l3)


def test_a_band_miss_regenerates_stage_b(generated):
    seeds = load_seeds("v0")
    target = next(s for s in seeds if s.spec.fil_band_target == "low" and not s.out_of_scope)
    target.spec.fil_band_target = "high"  # the stub wrote a low-band question
    save_seeds("v0", seeds)
    assert cli.main(CHECK) == 0 and cli.main(B) == 0 and cli.main(CHECK) == 0
    s = next(x for x in load_seeds("v0") if x.seed_id == target.seed_id)
    assert [(t.status, t.failed) for t in s.checks.by_try] == [
        ("REGENERATE", ["band_match"]),
        ("PASS", []),
    ]
    assert s.questions.FIL.cs_band == "high"


def test_band_miss_regenerates_and_the_third_try_drops(generated, monkeypatch, capsys):
    low = json.dumps({"question": "Pwede ba akong paalisin agad ng may-ari ng bahay ko?"})
    use(monkeypatch, lambda k: Varied(model=k, responses={"qgen_b_fil": low}))
    seeds = load_seeds("v0")
    target = next(s for s in seeds if s.spec.fil_band_target == "low" and not s.out_of_scope)
    target.spec.fil_band_target = "high"  # this writer only ever writes low-band Filipino
    save_seeds("v0", seeds)
    for expected_try in (1, 2, 3):
        assert cli.main(CHECK) == 0
        s = next(x for x in load_seeds("v0") if x.seed_id == target.seed_id)
        assert s.checks.by_try[-1].try_ == expected_try
        assert s.checks.by_try[-1].failed == ["band_match"]
        if expected_try < 3:
            assert s.checks.status == "REGENERATE"
            assert cli.main(B) == 0  # Stage B only: answerability passed
    assert s.checks.status == "DROP"
    assert [c.try_ for c in s.provenance.calls if c.step == "stage_b_fil"] == [1, 2, 3]
    assert not any(c.try_ > 1 for c in s.provenance.calls if c.step == "stage_a")
    capsys.readouterr()
    assert cli.main(B) == 0 and "Stage B: 0 of 55" in capsys.readouterr().out


def test_failed_answerability_regenerates_stage_a(generated, monkeypatch):
    never = json.dumps({"points": [], "all_supported": False})
    use(monkeypatch, lambda k: Varied(model=k, responses={"check": never}))
    assert cli.main(CHECK) == 0
    seeds = load_seeds("v0")
    bad = [s for s in seeds if not s.out_of_scope]
    assert all(s.checks.status == "REGENERATE" and s.checks.answerable is False for s in bad)
    use(monkeypatch, lambda k: Varied(model=k))
    assert cli.main(A) == 0 and cli.main(B) == 0 and cli.main(CHECK) == 0
    for s in load_seeds("v0"):
        if not s.out_of_scope:
            assert [t.status for t in s.checks.by_try] == ["REGENERATE", "PASS"]
            assert s.provenance.try_ == 2


def test_an_unusable_check_reply_is_reported(generated, monkeypatch, capsys):
    use(monkeypatch, lambda k: Varied(model=k, responses={"check": "not json"}))
    assert cli.main([*CHECK, "--limit", "3"]) == 1
    err = capsys.readouterr().err
    seeds = load_seeds("v0")
    checked_ins = [s for s in seeds[:3] if not s.out_of_scope]
    assert all(s.checks.status is None for s in checked_ins) and "LLM check failed" in err


def test_changed_only_rechecks_an_edit_without_llm_calls(generated, capsys):
    assert cli.main(CHECK) == 0
    n = len(calls())
    seeds = load_seeds("v0")
    s = next(x for x in seeds if not x.out_of_scope)
    s.questions.FIL.text = "Can I file a case kasi the landlord won't return my deposit?"
    save_seeds("v0", seeds)
    capsys.readouterr()
    assert cli.main([*CHECK, "--changed-only"]) == 0
    assert "check: 1 of 55 seeds to check" in capsys.readouterr().out
    after = next(x for x in load_seeds("v0") if x.seed_id == s.seed_id)
    assert after.checks.language_ok is False and after.checks.status == "REGENERATE"
    assert [t.status for t in after.checks.by_try] == ["PASS"]  # the writer's own try 1
    assert len(calls()) == n


def test_near_duplicates_mark_the_later_seed():
    def seed(sid, en, fil, status=None):
        return Seed.model_validate(
            {
                "seed_id": sid,
                "spec": {
                    "writer": "glm-5.2",
                    "level": "L1",
                    "persona": "tenant",
                    "question_type": "permission",
                    "fil_band_target": "low",
                },
                "questions": {
                    "EN": {"question_id": f"{sid}-EN", "text": en},
                    "FIL": {"question_id": f"{sid}-FIL", "text": fil},
                },
                "checks": {"status": status},
            }
        )

    seeds = [
        seed("S0003", "same", "b"),
        seed("S0001", "same", "a"),
        seed("S0002", "x", "a"),
        seed("S0004", "same", "q", status="DROP"),
    ]
    assert checks.near_duplicates(seeds, UniqueEncoder()) == {"S0003": "S0001", "S0002": "S0001"}


# Settling ratings and the writer bars (hand-computed) -------------------------------------


def r(rater, en=None, fil=None, eq=None, minutes=1.0):
    return Rating(
        rater=rater, naturalness_en=en, naturalness_fil=fil, equivalent=eq, minutes=minutes
    )


@pytest.mark.parametrize(
    "ratings, en, fil, eq, needs",
    [
        ([r("CN", "pass", "fix", True), r("LC", "fix", "fix", True)], "fix", "fix", True, ()),
        (
            [r("CN", "reject", "pass", True), r("LC", "reject", "pass", True)],
            "reject",
            "pass",
            True,
            (),
        ),
        (
            [r("CN", "reject", "pass", True), r("LC", "pass", "pass", False)],
            None,
            "pass",
            None,
            ("naturalness_en", "equivalent"),
        ),
        (
            [
                r("CN", "reject", "pass", True),
                r("LC", "pass", "pass", False),
                r("EE", "reject", None, False),
            ],
            "reject",
            "pass",
            False,
            (),
        ),
        (
            [
                r("CN", "reject", "pass", True),
                r("LC", "pass", "pass", True),
                r("EE", "fix", None, None),
            ],
            "fix",
            "pass",
            True,
            (),
        ),
        ([r("CN", "pass", "pass", True)], None, None, None, ()),
    ],
)
def test_settle(ratings, en, fil, eq, needs):
    s = report.settle(ratings)
    assert (s.naturalness_en, s.naturalness_fil, s.equivalent, s.needs_third) == (
        en,
        fil,
        eq,
        needs,
    )


def test_settled_naturalness_is_the_worse_language():
    assert (
        report.settle([r("A", "pass", "fix", True), r("B", "pass", "fix", True)]).naturalness
        == "fix"
    )


def bar_seed(sid, writer, tries, final, band_hits, ratings):
    s = Seed(
        seed_id=sid,
        spec=SeedSpec(
            writer=writer,
            level="L1",
            persona="tenant",
            question_type="permission",
            fil_band_target="low",
        ),
    )
    s.checks.by_try = [
        TryResult(try_=i + 1, status=st, band_match=b)
        for i, (st, b) in enumerate(zip(tries, band_hits, strict=True))
    ]
    s.checks.status = final
    s.review.ratings = ratings
    return s


def test_writer_bars_hand_computed():
    ok = [r("CN", "pass", "pass", True), r("LC", "pass", "pass", True)]
    rej_fil = [r("CN", "pass", "reject", True), r("LC", "fix", "reject", False)]
    seeds = [
        bar_seed("S0001", "w1", ["PASS"], "PASS", [True], ok),
        bar_seed("S0002", "w1", ["REGENERATE", "PASS"], "PASS", [False, True], ok),
        bar_seed(
            "S0003",
            "w1",
            ["REGENERATE", "REGENERATE", "DROP"],
            "DROP",
            [False, False, True],
            rej_fil,
        ),
        bar_seed("S0004", "w1", ["PASS"], "PASS", [True], ok),
    ]
    b = report.writer_bars(seeds, "w1")
    assert b.first_try == 0.5  # 2 of 4 passed on their first try
    assert b.tries == pytest.approx(4 / 3)  # accepted: 1 + 2 + 1 tries over 3 seeds
    assert b.band == 0.75  # S0003 missed its band on both of its first two tries
    assert (b.rejected_en, b.rejected_fil) == (0.0, 0.25)
    # S0003's raters disagree on equivalence, so it waits for a third vote: 3 of 3 settled.
    assert b.equivalent == 1.0 and b.n_rated == 3
    marks = [c for _, _, c in b.results()]
    assert marks == [False, True, False, False, True] and b.clears is False


def test_decision_texts():
    def bars(w, clears):
        good = report.WriterBars(w, 2, 1.0, 1.0, 2, 1.0, 0.0, 0.0, 1.0, 2)
        bad = report.WriterBars(w, 2, 0.0, 3.0, 2, 0.0, 0.5, 0.5, 0.0, 2)
        return good if clears else bad

    assert report.decision([bars("a", True), bars("b", True)]).startswith("Both writers")
    one = report.decision([bars("a", False), bars("b", True)])
    assert one.startswith("Only b clears") and "rewrites a's M0 seeds" in one
    assert report.decision([bars("a", False), bars("b", False)]).startswith("Neither")


def test_dropped_seeds_do_not_block_the_decision():
    # 3 seeds, 2 accepted and rated, 1 dropped (never rated): the rule can decide.
    a = report.WriterBars("a", 3, 1.0, 1.0, 2, 1.0, 0.0, 0.0, 1.0, 2)
    b = report.WriterBars("b", 3, 1.0, 1.0, 2, 1.0, 0.0, 0.0, 1.0, 1)
    assert report.decision([a, a]).startswith("Both writers")
    assert report.decision([a, b]).startswith("Not decided yet: 1 of 4 accepted seeds")


@pytest.mark.parametrize("passes, clears", [(15, True), (14, False)])
def test_first_try_bar_boundary(passes, clears):
    # Testing.md: 15 of 25 first-try passes = 60% clears; 14 of 25 misses.
    seeds = [
        bar_seed(
            f"S{i:04d}",
            "w",
            ["PASS"] if i < passes else ["REGENERATE", "PASS"],
            "PASS",
            [True] * (1 if i < passes else 2),
            [],
        )
        for i in range(25)
    ]
    name, _, cleared = report.writer_bars(seeds, "w").results()[0]
    assert name.startswith("First-try pass") and cleared is clears


# The M0 rerun's report (Build specs: Pilot decision rules, item 1, The rerun) -------------


def test_rerun_strict_equivalence_hand_computed():
    note_r = lambda who, eq, note: r(who, "pass", "pass", eq).model_copy(update={"notes": note})  # noqa: E731
    seeds = [
        bar_seed("S0056", "w", ["PASS"], "PASS", [True], [r("CN", "pass", "pass", True)] * 2),
        bar_seed(
            "S0057",
            "w",
            ["PASS"],
            "PASS",
            [True],
            [note_r("CN", True, "Background only: FIL has no date"), r("LC", "pass", "pass", True)],
        ),
        bar_seed(
            "S0058",
            "w",
            ["PASS"],
            "PASS",
            [True],
            [note_r("CN", True, "background only? unsure"), r("LC", "pass", "pass", True)],
        ),
        bar_seed("S0059", "w", ["PASS"], "PASS", [True], [r("CN", "pass", "pass", False)] * 2),
    ]
    b = report.writer_bars(seeds, "w")
    # Settled yes: S0056, S0057, S0058 (3 of 4). Strict: S0057's note starts with
    # "background only:" (any case), so it counts as no; S0058's does not: 2 of 4.
    assert b.equivalent == 0.75 and b.strict_equivalent == 0.5


def test_rerun_decision_text_and_card():
    good = report.WriterBars("glm-5.2", 20, 1.0, 1.0, 18, 1.0, 0.0, 0.0, 1.0, 18, 1.0)
    bad = report.WriterBars("glm-5.2", 20, 0.5, 1.0, 18, 1.0, 0.0, 0.0, 0.8, 18, 0.7)
    rerun = ("v0b", "v2")
    assert report.decision([good], rerun) == (
        "rerun of v0b with prompt set v2: glm-5.2 clears all five bars. "
        "The team decides (P2.4a step 3); the rule allows no second revision."
    )
    assert report.decision([bad], rerun).startswith(
        "rerun of v0b with prompt set v2: glm-5.2 misses first-try pass, pairs equivalent. "
    )
    # Not rated yet: the rerun waits like any version.
    assert report.decision(
        [report.WriterBars("w", 20, 1.0, 1.0, 18, 1.0, 0.0, 0.0, 1.0, 17)], rerun
    ).startswith("Not decided yet: 1 of 18")

    s = bar_seed("S0056", "glm-5.2", ["PASS"], "PASS", [True], [r("CN", "pass", "pass", True)] * 2)
    s.provenance.planned_after, s.provenance.prompts = "v0b", "v2"
    assert report.rerun_of([s]) == ("v0b", "v2")
    card = report.writer_report([s], "v0d", ["glm-5.2"])
    assert "**The M0 rerun.** This version was planned after `v0b`" in card
    assert "For comparison with `v0b` only (not a bar): glm-5.2 pairs equivalent, strict, " in card
    assert "rerun of v0b with prompt set v2: glm-5.2 clears all five bars." in card
    s.provenance.planned_after = None
    assert report.rerun_of([s]) is None and "M0 rerun" not in report.writer_report(
        [s], "v0b", ["glm-5.2"]
    )


# Prompt set v3: the check prompt shows the required points without their source IDs --------


def test_set_v3_checks_with_check_v2_and_shows_no_source_tag(tmp_path, repo_configs, monkeypatch):
    """Under check_v1 each required point carried its source ID. In the necessity check, which
    shows one source at a time, that told the checker which points belong to the source it was
    not shown. Set v3 is set v2 with `check_v2`: the same words, the points bare."""
    write_plan_corpus(Path("data"), "vt")
    use(monkeypatch, lambda k: Varied(model=k))
    assert cli.main([*PLAN, "--prompts", "v3"]) == 0 and cli.main(A) == 0 and cli.main(B) == 0
    assert cli.main([*CHECK, "--checker", "all"]) == 0
    seeds = load_seeds("v0")
    assert all(s.provenance.prompts == "v3" and s.stage_a.ask for s in seeds)  # v2's brief
    made = calls()
    assert made and {c.prompt_version for c in made} == {"check_v2"}
    for c in made:
        points = c.prompt.split("REQUIRED POINTS:\n", 1)[1].split("\n\nFor each", 1)[0]
        assert "[" not in points  # no `[CC-...]` or `[GR-...]` after any point
        assert c.prompt.split("REQUIRED POINTS:", 1)[0].count("[") >= 1  # the sources keep theirs
    # The verdicts are the same as with tags: every seed passes with the rule-following stub.
    assert {s.checks.status for s in seeds} == {"PASS"}
    assert all(s.checks.necessity == "pass" for s in seeds if s.spec.level in ("L2", "L3"))


def test_sets_v1_and_v2_keep_check_v1_and_its_tags(generated):
    """A version made with an earlier prompt set is checked exactly as it was."""
    assert cli.main(CHECK) == 0
    made = calls()
    assert {c.prompt_version for c in made} == {"check_v1"}
    points = made[0].prompt.split("REQUIRED POINTS:\n", 1)[1].split("\n\nFor each", 1)[0]
    assert "[CC-" in points
    assert checks.CHECK_PROMPT == {"v1": "check_v1", "v2": "check_v1", "v3": "check_v2"}


# The report: intervals, rater agreement, losses by level (2026-11-15) ---------------------


def test_the_writer_card_gives_each_share_with_its_count_and_interval():
    ok = [r("CN", "pass", "pass", True), r("LC", "pass", "pass", True)]
    seeds = [bar_seed(f"S{n:04d}", "w1", ["PASS"], "PASS", [True], ok) for n in range(1, 16)]
    seeds += [
        bar_seed(f"S{n:04d}", "w1", ["REGENERATE", "PASS"], "PASS", [False, True], ok)
        for n in range(16, 21)
    ]
    for s in seeds:
        s.review.reviewer = "CN+LC"
    b = report.writer_bars(seeds, "w1")
    assert b.counts["First-try pass"] == (15, 20) and b.counts["Pairs equivalent"] == (20, 20)
    lines = report.interval_lines([b])
    # 15 of 20: the Wilson interval is 53% to 89% (hand-computed in test_eval_stats).
    assert "| w1 | First-try pass | 15 of 20 (75%) | 53% to 89% |" in lines
    assert "| w1 | Rejected as unnatural, Filipino | 0 of 20 (0%) | 0% to 16% |" in lines
    card = report.writer_report(seeds, "v9", ["w1"])
    assert "## How sure these numbers are" in card and "## How far the first two raters" in card


def test_rater_agreement_hand_computed():
    """Pair CN+LC rates 4 seeds. Equivalence: (yes, yes), (yes, no), (no, no), (yes, yes):
    3 of 4 agree = 75%. CN says yes 3/4, LC 2/4: chance = 0.75 x 0.5 + 0.25 x 0.5 = 0.5, so
    kappa = (0.75 - 0.5) / 0.5 = 0.50. Nobody rejects an English question: agreement 100%,
    kappa undefined (one label only)."""
    eq = [(True, True), (True, False), (False, False), (True, True)]
    seeds = []
    for n, (a, b) in enumerate(eq, 1):
        s = bar_seed(f"S{n:04d}", "w1", ["PASS"], "PASS", [True],
                     [r("CN", "pass", "pass", a), r("LC", "pass", "pass", b)])  # fmt: skip
        s.review.reviewer = "CN+LC"
        seeds.append(s)
    # A third, settling vote is not part of the first two raters' agreement.
    seeds[1].review.ratings.append(r("EE", "pass", "pass", True))
    seeds[1].review.reviewer = "CN+LC+EE"
    lines = report.agreement_lines(seeds)
    assert lines[-2] == "| CN+LC | 4 | 100% (kappa –) | 100% (kappa –) | 75% (kappa 0.50) |"
    assert lines[-1].startswith("| all pairs | 4 |")
    assert report.agreement_lines([bar_seed("S0009", "w1", ["PASS"], "PASS", [True], [])]) == [
        "Not measured yet: no seed has ratings from two raters."
    ]


def test_losses_are_reported_by_planned_level_and_band():
    def lv(sid, level, status, relabelled_from=None):
        s = bar_seed(sid, "w1", ["PASS"], status, [True], [])
        s.spec.level = level
        if relabelled_from:
            checks.note(
                s, "P2.4", f"relabelled {relabelled_from} -> L1 on CC-9001 (necessity failed)"
            )
        return s

    seeds = [
        lv("S0001", "L1", "PASS"),
        lv("S0002", "L3", "DROP"),
        lv("S0003", "L3", "PASS"),
        lv("S0004", "L1", "PASS", relabelled_from="L2"),
        lv("S0005", "L3", "DROP"),
    ]
    assert report.planned_level(seeds[3]) == "L2"
    lines = report.level_lines(seeds)
    assert "| L1 | 1 | 1 | 0 | 0 | 0 | 0% |" in lines
    assert "| L2 | 1 | 1 | 1 | 0 | 0 | 0% |" in lines  # planned L2, now an L1 seed that passed
    assert "| L3 | 3 | 1 | 0 | 2 | 0 | 67% |" in lines
    assert "| band low | 5 | 3 | 1 | 2 | 0 | 40% |" in lines


def test_the_check_report_has_the_losses_table(generated):
    assert cli.main(CHECK) == 0
    text = Path("docs/cards/check_report_v0.md").read_text(encoding="utf-8")
    assert "## What became of each level and band" in text and "| L3 | 16 | 16 |" in text


# The code-switch hand check (RG-04) ---------------------------------------------------------


def test_words_export_and_score(generated, capsys):
    from lexroute.questions import words

    assert cli.main(CHECK) == 0
    capsys.readouterr()
    assert cli.main(["questions", "words", "--version", "v0", "--n", "5", "--dry-run"]) == 0
    assert not Path("data/cs_words_v0.csv").exists()
    assert cli.main(["questions", "words", "--version", "v0", "--n", "5"]) == 0
    out = capsys.readouterr().out
    assert "of 5 Filipino questions (seed 2026)" in out
    rows = words.read(Path("data/cs_words_v0.csv"))
    assert len({r["seed_id"] for r in rows}) == 5 and all(r["hand"] == "" for r in rows)
    assert {r["counter"] for r in rows} <= {"EN", "TL", "UNK", "skip"}
    assert cli.main(["questions", "words", "--version", "v0", "--n", "5"]) == 1  # never twice
    # The same seed draws the same five questions.
    again = words.sample(load_seeds("v0"), 5, 2026)
    assert [s.seed_id for s in again] == sorted({r["seed_id"] for r in rows})
    # A person who agrees with the counter on every counted word but one.
    counted = [r for r in rows if r["counter"] in ("EN", "TL")]
    for row in counted:
        row["hand"] = row["counter"].lower()  # any letter case
    counted[0]["hand"] = "TL" if counted[0]["counter"] == "EN" else "EN"
    words.write(Path("data/hand.csv"), rows)
    capsys.readouterr()
    assert cli.main(["questions", "words", "--version", "v0", "--score", "data/hand.csv"]) == 0
    out = capsys.readouterr().out
    assert f"counter agrees with the hand tag on {len(counted) - 1} of {len(counted)} words" in out
    assert "word differs: " + counted[0]["seed_id"] in out
    # Nothing tagged yet, or a file with other columns, is an error.
    assert cli.main(["questions", "words", "--version", "v0", "--score",
                     "data/cs_words_v0.csv"]) == 1  # fmt: skip
    Path("data/bad.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    assert cli.main(["questions", "words", "--version", "v0", "--score", "data/bad.csv"]) == 1


def test_words_score_hand_computed():
    """Two questions. Q1: counter EN, TL, TL, TL; hand EN, EN, TL, TL: 3 of 4 words agree; the
    hand ratio is 2/4 = 0.50 (high), the counter's 1/4 = 0.25 (mid): the band differs.
    Q2: counter and hand TL, TL: agree; both ratios 0 (low). Words: 5 of 6 agree."""
    from lexroute.questions import words

    def row(sid, i, counter, hand):
        return {"seed_id": sid, "position": str(i), "word": f"w{i}", "counter": counter,
                "rule": "FAKE", "hand": hand}  # fmt: skip

    rows = [row("S0001", 1, "EN", "EN"), row("S0001", 2, "TL", "EN"), row("S0001", 3, "TL", "TL"),
            row("S0001", 4, "TL", "TL"), row("S0001", 5, "skip", ""),
            row("S0002", 1, "TL", "TL"), row("S0002", 2, "TL", "TL")]  # fmt: skip
    lines = words.score(rows)
    assert lines[0] == "words tagged by hand: 6 in 2 questions"
    assert lines[1].startswith("counter agrees with the hand tag on 5 of 6 words (83.3%;")
    assert lines[2] == "same band from the hand tags as from the counter: 1 of 2 questions"
    assert "  band differs: S0001 (hand high, counter mid)" in lines
    with pytest.raises(ValueError, match="at least 1"):
        words.sample([], 0, 2026)
