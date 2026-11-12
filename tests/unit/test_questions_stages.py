"""P2.2-P2.3: Stage A and Stage B with stub writers (no network)."""

import json
import math
import re
from pathlib import Path

import pytest
from conftest import write_plan_corpus

from lexroute import cli, io
from lexroute.llm.base import LLMError
from lexroute.llm.stub import StubBackend
from lexroute.questions import load_seeds, writers
from lexroute.questions.plan import Article
from lexroute.questions.stage_a import (
    ROLE_WORDS,
    TERMS_OF_ART,
    BannedTerms,
    contains_banned,
    reply_problem,
)
from lexroute.schemas import CallLogLine, Seed, SeedSpec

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
STAGE_A = ["questions", "stage-a", "--version", "v0", "--backend", "stub"]
STAGE_B = ["questions", "stage-b", "--version", "v0", "--backend", "stub"]


@pytest.fixture
def planned(tmp_path, repo_configs):
    write_plan_corpus(Path("data"), "vt")
    assert cli.main(PLAN) == 0
    return tmp_path


# Banned terms (hand-computed) -------------------------------------------------------------


def art(cid, text, heading=None):
    return Article(cid, "IV", "VIII", text, False, (), heading)


def test_tfidf_ranking_is_hand_computed():
    bt = BannedTerms(
        {
            "CC-9001": art("CC-9001", "kupa lomi kupa"),
            "CC-9002": art("CC-9002", "lomi sari"),
            "CC-9003": art("CC-9003", "tavo"),
        }
    )
    # n = 3; idf = ln((1 + n) / (1 + df)) + 1
    idf1, idf2 = math.log(4 / 2) + 1, math.log(4 / 3) + 1
    assert bt.idf["kupa"] == pytest.approx(idf1) and bt.idf["lomi"] == pytest.approx(idf2)
    # scores: kupa 2 x 1.693 = 3.386; "kupa lomi" and "lomi kupa" 1.693; lomi 1.288
    assert bt.for_article("CC-9001") == ["kupa", "kupa lomi", "lomi kupa", "lomi"]


def test_stopwords_digits_heading_and_role_words():
    bt = BannedTerms(
        {
            "CC-9001": art(
                "CC-9001",
                "The lessee shall pay 30 fake rupos to the lessors.",
                heading="Fake tenancy",
            ),
            "CC-9002": art("CC-9002", "fake"),
        }
    )
    terms = bt.for_article("CC-9001")
    assert (
        "the" not in terms
        and "shall" not in terms
        and not any(c.isdigit() for t in terms for c in t)
    )
    assert "fake tenancy" in terms and "tenancy" in terms
    assert "lessee" in terms and "lessor" in terms  # role words (lessors -> lessor)


def test_persona_words_are_never_banned():
    bt = BannedTerms(
        {"CC-9001": art("CC-9001", "tenant landlord rupo tenant"), "CC-9002": art("CC-9002", "x")}
    )
    seed = Seed(
        seed_id="S0001",
        spec=SeedSpec(
            writer="glm-5.2",
            level="L1",
            source_units=["CC-9001"],
            persona="tenant",
            question_type="permission",
            fil_band_target="low",
        ),
    )
    terms = bt.for_seed(seed)
    assert "tenant" not in terms and "landlord" in terms and "tenant landlord" in terms


def test_banned_match_whole_words_and_plurals():
    banned = ["lessee", "implied new lease", "box"]
    assert contains_banned("Are the LESSEES liable?", banned) == ["lessee"]
    assert contains_banned("an implied new lease, maybe", banned) == ["implied new lease"]
    assert contains_banned("two boxes", banned) == ["box"]
    assert contains_banned("the lesseeship and boxing", banned) == []


def test_stage_a_reply_checks():
    seed = Seed(
        seed_id="S0001",
        spec=SeedSpec(
            writer="glm-5.2",
            level="L2",
            source_units=["CC-9001", "CC-9002"],
            persona="tenant",
            question_type="permission",
            fil_band_target="low",
        ),
    )
    good = {
        "situation": "I rent a room.",
        "legal_issue": "FAKE",
        "answer_points": [{"point": "a", "source": "CC-9001"}, {"point": "b", "source": "CC-9002"}],
    }
    assert reply_problem(seed, good, ["lessee"]) is None
    cases = [
        ([], "not a JSON object"),
        ({**good, "situation": " "}, "no situation"),
        ({**good, "legal_issue": None}, "no legal_issue"),
        ({**good, "situation": "Under Article 1670 I rent."}, "names an article"),
        ({**good, "situation": "As the lessee I rent."}, "banned terms: lessee"),
        ({**good, "answer_points": good["answer_points"][:1]}, "2-4 points"),
        ({**good, "answer_points": [{"point": "", "source": "CC-9001"}] * 2}, "no text"),
        ({**good, "answer_points": [{"point": "a", "source": "CC-1"}] * 2}, "not one of"),
    ]
    for data, msg in cases:
        assert msg in reply_problem(seed, data, ["lessee"])


# Stage A and B through the command --------------------------------------------------------


def test_stage_a_then_b_with_stub_writers(planned, capsys):
    assert cli.main(STAGE_A) == 0
    out = capsys.readouterr().out
    assert "Stage A: 55 of 55 seeds to do (glm-5.2 28, minimax-m3 27)" in out
    assert "Stage A: 55 done, 0 failed, 0 left" in out
    seeds = load_seeds("v0")
    for s in seeds:
        assert s.stage_a and s.provenance.try_ == 1
        assert [c.step for c in s.provenance.calls] == ["stage_a"]
        assert s.provenance.calls[0].model == s.spec.writer
        if s.out_of_scope:
            assert [p.source for p in s.stage_a.answer_points] == [None]
            assert s.stage_a.banned_terms == []
        else:
            assert {p.source for p in s.stage_a.answer_points} <= set(s.spec.source_units)
    log = io.read_jsonl("data/qgen_calls_v0.jsonl", CallLogLine)
    assert len(log) == 55 and all(line.prompt and line.reply for line in log)
    assert cli.main(STAGE_A) == 0 and "nothing to do" in capsys.readouterr().out

    assert cli.main(STAGE_B) == 0
    seeds = load_seeds("v0")
    for s in seeds:
        assert s.questions.EN.question_id == f"{s.seed_id}-EN"
        assert s.questions.FIL.text == s.questions.FIL.generated
        assert [c.step for c in s.provenance.calls] == ["stage_a", "stage_b_en", "stage_b_fil"]
    assert len(io.read_jsonl("data/qgen_calls_v0.jsonl", CallLogLine)) == 55 * 3


def test_limit_then_resume(planned, capsys):
    assert cli.main([*STAGE_A, "--limit", "5"]) == 0
    assert "5 done, 0 failed, 50 left" in capsys.readouterr().out
    assert sum(s.stage_a is not None for s in load_seeds("v0")) == 5
    assert cli.main(STAGE_A) == 0
    assert "Stage A: 50 of 55 seeds to do" in capsys.readouterr().out
    assert cli.main([*STAGE_A, "--limit", "0"]) == 1


def test_dry_run_changes_nothing(planned, capsys):
    before = io.sha256_file("data/questions_v0.jsonl")
    assert cli.main([*STAGE_A, "--dry-run"]) == 0
    assert "would update" in capsys.readouterr().out
    assert io.sha256_file("data/questions_v0.jsonl") == before
    assert not Path("data/qgen_calls_v0.jsonl").exists()
    assert cli.main([*STAGE_B, "--dry-run"]) == 0  # nothing has Stage A yet: 0 to do
    assert "Stage B: 0 of 55 seeds to do" in capsys.readouterr().out


class Scripted(StubBackend):
    """A stub whose replies for one prompt come from a list, in order."""


def _use(monkeypatch, factory):
    monkeypatch.setattr(
        writers, "make_backends", lambda keys, backend: {k: factory(k) for k in keys}
    )


def test_bad_replies_are_retried_then_reported(planned, monkeypatch, capsys):
    bad = json.dumps(
        {
            "situation": "s",
            "legal_issue": "i",
            "answer_points": [{"point": "p", "source": "CC-1"}] * 2,
        }
    )
    _use(monkeypatch, lambda k: StubBackend(model=k, responses={"qgen_a": ["not json", bad, bad]}))
    assert cli.main([*STAGE_A, "--limit", "1"]) == 1
    out = capsys.readouterr().out
    assert "0 done, 1 failed" in out and "no usable reply after 3 tries" in out
    log = io.read_jsonl("data/qgen_calls_v0.jsonl", CallLogLine)
    assert [line.error is not None for line in log] == [True, True, True]
    assert log[0].error.startswith("invalid JSON")


class Broken(StubBackend):
    def _generate(self, prompt_name, prompt):
        raise LLMError("HTTP 401: FAKE bad key")


def test_a_backend_error_stops_and_keeps_finished_seeds(planned, monkeypatch, capsys):
    calls = {"n": 0}

    def factory(k):
        calls["n"] += 1
        return StubBackend(model=k) if calls["n"] == 1 else Broken(model=k)

    _use(monkeypatch, factory)
    assert cli.main(STAGE_A) == 1
    err = capsys.readouterr().err
    assert "stopped:" in err and "HTTP 401" in err and "rerun to resume" in err
    seeds = load_seeds("v0")
    done = [s for s in seeds if s.stage_a]
    assert done and all(s.spec.writer == "glm-5.2" for s in done)


def test_stage_a_refuses_a_corpus_that_does_not_match(planned, capsys):
    Path("data/decisions_vt.jsonl").unlink()
    Path("data/decisions_vt.jsonl").write_text("", encoding="utf-8")
    assert cli.main(STAGE_A) == 1
    assert "the files don't match the plan" in capsys.readouterr().err


def test_stage_a_needs_a_plan(tmp_path, repo_configs, capsys):
    assert cli.main(STAGE_A) == 1
    assert "run `lexroute questions plan` first" in capsys.readouterr().err


def test_api_backend_without_a_key_stops_before_calls(planned, capsys, monkeypatch):
    monkeypatch.delenv("ZAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert cli.main(["questions", "stage-a", "--version", "v0"]) == 1
    assert "ZAI_API_KEY is not set; put the key in .env" in capsys.readouterr().err
    assert not Path("data/qgen_calls_v0.jsonl").exists()


# --writer: one writer's seeds at a time (decided 2026-11-07) ----------------------------


def test_writer_option_runs_only_that_writers_seeds(planned, capsys):
    assert cli.main([*STAGE_A, "--writer", "glm-5.2"]) == 0
    out = capsys.readouterr().out
    assert (
        "Stage A: 55 of 55 seeds to do (glm-5.2 28, minimax-m3 27); this run: 28 "
        "(--writer glm-5.2); backend stub"
    ) in out
    assert "Stage A: 28 done, 0 failed, 0 left" in out
    assert "not run: minimax-m3 27 (another --writer)" in out
    assert "  glm-5.2: 28 calls" in out and "minimax-m3:" not in out
    seeds = load_seeds("v0")
    assert {s.spec.writer for s in seeds if s.stage_a} == {"glm-5.2"}
    assert not any(s.stage_a for s in seeds if s.spec.writer == "minimax-m3")
    log = io.read_jsonl("data/qgen_calls_v0.jsonl", CallLogLine)
    assert len(log) == 28 and {line.model for line in log} == {"glm-5.2"}

    # Stage B for the same writer: only seeds with Stage A are to do, so nothing is left over.
    assert cli.main([*STAGE_B, "--writer", "glm-5.2"]) == 0
    out = capsys.readouterr().out
    assert "Stage B: 28 of 55 seeds to do (glm-5.2 28, minimax-m3 0); this run: 28" in out
    assert "Stage B: 28 done, 0 failed, 0 left" in out and "not run:" not in out
    assert all(s.questions.FIL for s in load_seeds("v0") if s.spec.writer == "glm-5.2")

    # A second GLM run has nothing to do; the other writer's seeds are still waiting.
    assert cli.main([*STAGE_A, "--writer", "glm-5.2"]) == 0
    out = capsys.readouterr().out
    assert "nothing to do" in out and "not run: minimax-m3 27 (another --writer)" in out

    # Later, the other writer (or no --writer) does the rest.
    assert cli.main(STAGE_A) == 0
    out = capsys.readouterr().out
    assert "Stage A: 27 of 55 seeds to do (glm-5.2 0, minimax-m3 27); this run: 27" in out
    assert all(s.stage_a for s in load_seeds("v0"))


def test_progress_lines_show_each_seed_start_and_end(planned, capsys):
    assert cli.main([*STAGE_A, "--limit", "2"]) == 0
    out = capsys.readouterr().out.splitlines()
    seed_lines = [line for line in out if line.startswith("[")]
    assert len(seed_lines) == 4
    assert seed_lines[0].startswith("[1/2] S") and seed_lines[0].endswith(") working ...")
    # The first seed's line carries the estimate for the one left; the last has none.
    assert " done in " in seed_lines[1] and seed_lines[1].endswith("s; saved; under a minute left")
    assert seed_lines[2].startswith("[2/2] S") and seed_lines[3].endswith("s; saved")
    assert all(line.isascii() for line in out)


def test_progress_line_reports_a_failed_seed(planned, monkeypatch, capsys):
    _use(monkeypatch, lambda k: StubBackend(model=k, responses={"qgen_a": ["not json"] * 3}))
    assert cli.main([*STAGE_A, "--limit", "1"]) == 1
    out = capsys.readouterr().out
    assert "[1/1] S" in out and " FAILED in " in out and "invalid JSON" in out


def test_progress_line_says_saved_only_after_the_save(planned, capsys):
    seeds = load_seeds("v0")

    def save(version, seeds):
        raise OSError("FAKE disk full")

    with pytest.raises(OSError):
        writers.drive("v0", seeds, seeds[:1], lambda seed: None, None, save)
    out = capsys.readouterr().out
    assert "working ..." in out and "saved" not in out


def test_writer_option_counts_limit_within_the_writer(planned, capsys):
    assert cli.main([*STAGE_A, "--writer", "minimax-m3", "--limit", "2", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "this run: 2 (--writer minimax-m3)" in out
    assert "not run: glm-5.2 28 (another --writer)" in out
    assert cli.main([*STAGE_A, "--writer", "minimax-m3", "--limit", "2"]) == 0
    out = capsys.readouterr().out
    assert "Stage A: 2 done, 0 failed, 25 left" in out
    assert [s.spec.writer for s in load_seeds("v0") if s.stage_a] == ["minimax-m3"] * 2


def test_writer_option_refuses_a_writer_the_seeds_do_not_have(planned, capsys):
    assert cli.main([*STAGE_A, "--writer", "deepseek-v4-pro"]) == 1
    err = capsys.readouterr().err
    assert "--writer deepseek-v4-pro: the seeds' writers are glm-5.2, minimax-m3" in err
    assert not Path("data/qgen_calls_v0.jsonl").exists()


def test_writer_option_does_not_need_the_other_writers_key(planned, capsys, monkeypatch):
    """The API path builds only the named writer's backend: no OpenRouter key, no stop."""
    from lexroute.llm import api_backend

    monkeypatch.setenv("ZAI_API_KEY", "FAKE-not-a-key")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    built = []
    real = api_backend.make_api_backend

    def fake(entry, environ):
        real(entry, environ)  # the real checks (key set, IDs filled); building makes no call
        built.append(entry.key)
        return StubBackend(model=entry.key)  # replies come from the stub: no network in tests

    monkeypatch.setattr(api_backend, "make_api_backend", fake)
    args = ["questions", "stage-a", "--version", "v0", "--writer", "glm-5.2", "--limit", "1"]
    assert cli.main(args) == 0
    assert built == ["glm-5.2"]
    assert "backend api" in capsys.readouterr().out
    # Without --writer, the same setup stops before any call, as before.
    assert cli.main(["questions", "stage-a", "--version", "v0"]) == 1
    assert "OPENROUTER_API_KEY is not set" in capsys.readouterr().err


def test_regeneration_bumps_the_try(planned, capsys):
    from lexroute.questions import save_seeds
    from lexroute.schemas import TryResult

    assert cli.main(STAGE_A) == 0 and cli.main(STAGE_B) == 0
    seeds = load_seeds("v0")
    a, b = seeds[0], seeds[1]
    a.checks.status, a.checks.answerable = "REGENERATE", False
    a.checks.by_try = [TryResult(try_=1, status="REGENERATE", failed=["answerable"])]
    b.checks.status, b.checks.answerable = "REGENERATE", True
    b.checks.by_try = [TryResult(try_=1, status="REGENERATE", failed=["band_match"])]
    save_seeds("v0", seeds)
    capsys.readouterr()
    assert cli.main(STAGE_A) == 0
    assert "Stage A: 1 of 55 seeds to do" in capsys.readouterr().out
    assert cli.main(STAGE_B) == 0
    assert "Stage B: 2 of 55 seeds to do" in capsys.readouterr().out
    seeds = load_seeds("v0")
    steps = lambda s: [(c.step, c.try_) for c in s.provenance.calls]  # noqa: E731
    assert steps(seeds[0])[-3:] == [("stage_a", 2), ("stage_b_en", 2), ("stage_b_fil", 2)]
    assert steps(seeds[1])[-2:] == [("stage_b_en", 2), ("stage_b_fil", 2)]
    assert ("stage_a", 2) not in steps(seeds[1])
    assert cli.main(STAGE_B) == 0  # already done for try 2
    assert "Stage B: 0 of 55" in capsys.readouterr().out


# CLAUDE.md rule 7: no provision text ever reaches a Stage B prompt ------------------------


class Leaky(StubBackend):
    """Copies its whole SOURCES block into the legal issue and the answer points, as a
    careless writer might, and records every Stage B prompt it is sent."""

    def reply_for(self, prompt_name, prompt):
        if not hasattr(self, "stage_b_prompts"):
            self.stage_b_prompts = []
        if prompt_name.startswith("qgen_b"):
            self.stage_b_prompts.append(prompt)
            return super().reply_for(prompt_name, prompt)
        if prompt_name.startswith("qgen_a"):
            sources = prompt.split("SOURCES:\n", 1)[1].split("\n\nBANNED TERMS", 1)[0]
            ids = re.findall(r"^\[([A-Z]+-[0-9A-Z-]+)\]", sources, re.M)
            return json.dumps(
                {
                    "situation": "I rent a FAKE room and the owner wants me out.",
                    "legal_issue": sources,
                    "answer_points": [{"point": sources, "source": i} for i in (ids * 2)[:2]],
                }
            )
        return super().reply_for(prompt_name, prompt)


def test_no_provision_text_reaches_stage_b(planned, monkeypatch):
    made = {}
    _use(monkeypatch, lambda k: made.setdefault(k, Leaky(model=k)))
    assert cli.main(STAGE_A) == 0 and cli.main(STAGE_B) == 0
    prompts = [p for b in made.values() for p in b.stage_b_prompts]
    assert len(prompts) == 55 * 2
    _assert_no_provision_text(load_seeds("v0"), prompts)


def _assert_no_provision_text(seeds, prompts):
    from lexroute.questions.stage_a import load_sources

    articles, passages, _ = load_sources(seeds)
    texts = [a.text for a in articles.values()] + [p.text for p in passages.values()]
    runs = set()
    for t in texts:
        w = t.split()
        runs.update(" ".join(w[i : i + 8]) for i in range(len(w) - 7))
    ids = set(articles) | {p.cite_id for p in passages.values()}
    secret = [s.stage_a.legal_issue for s in seeds] + [
        p.point for s in seeds for p in s.stage_a.answer_points
    ]
    for prompt in prompts:
        squashed = " ".join(prompt.split())
        assert not any(r in squashed for r in runs)
        assert not any(i in prompt for i in ids)
        assert not any(x.strip() and " ".join(x.split()) in squashed for x in secret)


def test_stage_b_reply_checks():
    from lexroute.questions.stage_b import reply_problem as b_problem

    assert b_problem({"question": "Can he do that?"}) is None
    assert b_problem([]) == "no question"
    assert b_problem({"question": 3}) == "no question"
    assert b_problem({"question": "  "}) == "an empty question"
    assert "61 words" in b_problem({"question": " ".join(["word"] * 61)})


def test_stage_b_failures_are_reported(planned, monkeypatch, capsys):
    assert cli.main(STAGE_A) == 0
    for prompt, lang in (("qgen_b_en", "English"), ("qgen_b_fil", "Filipino")):
        _use(monkeypatch, lambda k, p=prompt: StubBackend(model=k, responses={p: "{}"}))
        assert cli.main([*STAGE_B, "--limit", "1"]) == 1
        assert f"({lang}: no question)" in capsys.readouterr().out


# Prompt set v2 (Build specs: Prompt set v2; Banned terms, from prompt set v2) -------------

PLAN_V2 = [*PLAN[:3], "v0d", *PLAN[4:7], "20", *PLAN[8:-1], "glm-5.2"]
PLAN_V2 += ["--after", "v0", "--prompts", "v2"]
STAGE_A_V2 = ["questions", "stage-a", "--version", "v0d", "--backend", "stub"]
STAGE_B_V2 = ["questions", "stage-b", "--version", "v0d", "--backend", "stub"]


@pytest.fixture
def planned_v2(planned):
    assert cli.main(PLAN_V2) == 0
    return planned


def test_v2_banned_terms_are_legal_words_and_multi_word_terms():
    bt = BannedTerms(
        {
            "CC-9001": art(
                "CC-9001", "The lessee holds the usufruct of the kupa lomi kupa.", "Fake tenancy"
            ),
            "CC-9002": art("CC-9002", "fake"),
            "CC-9003": art("CC-9003", "A quasi-delict and the damage done.", "Damage"),
        }
    )
    # Every two-word term of CC-9001 has df 1, so they tie and sort by text; then the whole
    # heading, the role word and the term of art. No single TF-IDF word (kupa, holds).
    assert bt.for_article("CC-9001", "v2") == [
        "holds usufruct",
        "kupa lomi",
        "lessee holds",
        "lomi kupa",
        "usufruct kupa",
        "fake tenancy",
        "lessee",
        "usufruct",
    ]
    # A one-word heading adds nothing; a hyphenated term of art counts; "damage" is not banned.
    terms = bt.for_article("CC-9003", "v2")
    assert "quasi-delict" in terms and "damage" not in terms
    assert all(" " in t for t in terms if t != "quasi-delict")
    assert "kupa" in bt.for_article("CC-9001")  # v1 is unchanged


def _v2_seed(level="L2", units=("CC-9001", "CC-9002")):
    s = Seed(
        seed_id="S0056",
        spec=SeedSpec(
            writer="glm-5.2",
            level=level,
            source_units=list(units),
            persona="tenant",
            question_type="permission",
            fil_band_target="low",
        ),
    )
    s.provenance.prompts = "v2"
    return s


V2_GOOD = {
    "situation": "I rent a room and the owner kept my deposit.",
    "ask": "Can the owner keep my deposit?",
    "key_facts": ["the crack was there before I moved in", "I paid the deposit"],
    "legal_issue": "FAKE",
    "answer_points": [{"point": "a", "source": "CC-9001"}, {"point": "b", "source": "CC-9002"}],
}
SOURCES = "[CC-9001] FAKE the lessee must return the whole deposit when the lease ends here."


def test_v2_stage_a_reply_checks():
    seed = _v2_seed()
    assert reply_problem(seed, V2_GOOD, ["lessee"], SOURCES) is None
    copied = "they must return the whole deposit when the lease ends"
    cases = [
        ({**V2_GOOD, "ask": " "}, "no ask"),
        ({**V2_GOOD, "key_facts": ["one"]}, "key_facts must be a list of 2-3 facts"),
        ({**V2_GOOD, "key_facts": ["a", "b", "c", "d"]}, "2-3 facts"),
        ({**V2_GOOD, "key_facts": ["a", ""]}, "2-3 facts"),
        ({**V2_GOOD, "ask": "Can the lessee keep it?"}, "the ask uses banned terms: lessee"),
        ({**V2_GOOD, "key_facts": ["a", "under Article 1670"]}, "key fact 2 names an article"),
        ({**V2_GOOD, "key_facts": ["a", copied]}, "key fact 2 repeats 8 or more words"),
        ({**V2_GOOD, "situation": f"FAKE: {copied}."}, "the situation repeats 8 or more"),
        (
            {**V2_GOOD, "answer_points": [{"point": "a", "source": "CC-9001"}] * 2},
            "cite only one source",
        ),
    ]
    for data, msg in cases:
        assert msg in reply_problem(seed, data, ["lessee"], SOURCES)
    # Seven words in a row from the source are allowed.
    seven = {**V2_GOOD, "ask": "Must they return the whole deposit when the lease?"}
    assert reply_problem(seed, seven, [], SOURCES) is None
    # An L1 seed may cite one source; a v1 seed needs no brief.
    l1 = _v2_seed("L1", ("CC-9001",))
    one = {**V2_GOOD, "answer_points": [{"point": "a", "source": "CC-9001"}] * 2}
    assert reply_problem(l1, one, [], SOURCES) is None
    v1 = _v2_seed()
    v1.provenance.prompts = "v1"
    assert reply_problem(v1, {k: v for k, v in V2_GOOD.items() if k != "ask"}, []) is None


def test_v2_stage_a_then_b_with_stub_writers(planned_v2):
    assert cli.main(STAGE_A_V2) == 0 and cli.main(STAGE_B_V2) == 0
    seeds = load_seeds("v0d")
    assert len(seeds) == 20
    for s in seeds:
        assert s.stage_a.ask and len(s.stage_a.key_facts) == 2
        assert all(" " in t or t in ROLE_WORDS | TERMS_OF_ART for t in s.stage_a.banned_terms)
    log = io.read_jsonl("data/qgen_calls_v0d.jsonl", CallLogLine)
    assert {(x.step, x.prompt_version) for x in log} == {
        ("stage_a", "qgen_a_v2"),
        ("stage_b_en", "qgen_b_en_v2"),
        ("stage_b_fil", "qgen_b_fil_v2"),
    }
    b_en = next(x.prompt for x in log if x.step == "stage_b_en")
    facts = load_seeds("v0d")[0].stage_a.key_facts
    assert "WHAT THEY WANT TO KNOW: FAKE STUB ask" in b_en
    assert f"FACTS THE QUESTION MUST MENTION:\n- {facts[0]}\n- {facts[1]}\nPERSONA:" in b_en
    # The earlier v1 version is untouched by v2 and still uses the v1 files.
    assert all(s.provenance.prompts == "v1" and s.stage_a is None for s in load_seeds("v0"))


def test_v2_out_of_scope_uses_the_v2_file(tmp_path):
    from lexroute.questions.stage_a import build_prompt

    s = _v2_seed("L1", ())
    s.out_of_scope, s.spec.topic = True, "passport renewal"
    name, prompt = build_prompt(s, "", [])
    assert name == "qgen_oos_v2" and '"ask": "...", "key_facts"' in prompt


class LeakyBrief(Leaky):
    """Leaks a run of the sources into a key fact as well, as a careless writer might."""

    def reply_for(self, prompt_name, prompt):
        reply = super().reply_for(prompt_name, prompt)
        if not prompt_name.startswith("qgen_a"):
            return reply
        data = json.loads(reply)
        sources = prompt.split("SOURCES:\n", 1)[1].split("\n\nBANNED TERMS", 1)[0]
        body = sources.split("] ", 1)[1].split()
        data["ask"] = "FAKE: can they do that?"
        data["key_facts"] = ["FAKE: I rent", " ".join(body[:10])]
        return json.dumps(data)


def test_v2_no_provision_text_reaches_stage_b(planned_v2, monkeypatch, capsys):
    """CLAUDE.md rule 7 for prompt set v2: a brief that copies the sources is refused, and
    nothing of the sources, IDs, legal issue or answer points reaches a Stage B prompt."""
    made = {}
    _use(monkeypatch, lambda k: made.setdefault(k, LeakyBrief(model=k)))
    assert cli.main(STAGE_A_V2) == 1
    assert "key fact 2 repeats 8 or more words of a source" in capsys.readouterr().out
    assert not any(s.stage_a for s in load_seeds("v0d"))

    made.clear()
    _use(monkeypatch, lambda k: made.setdefault(k, Leaky(model=k)))
    monkeypatch.setattr(Leaky, "reply_for", _with_brief(Leaky.reply_for))
    assert cli.main(STAGE_A_V2) == 0 and cli.main(STAGE_B_V2) == 0
    prompts = [p for b in made.values() for p in b.stage_b_prompts]
    assert len(prompts) == 20 * 2
    _assert_no_provision_text(load_seeds("v0d"), prompts)


def _with_brief(reply_for):
    def wrapped(self, prompt_name, prompt):
        reply = reply_for(self, prompt_name, prompt)
        if prompt_name.startswith("qgen_a"):
            data = json.loads(reply)
            data["ask"] = "FAKE: can the owner make me leave?"
            data["key_facts"] = ["FAKE: I rent a room", "FAKE: the owner wants me out"]
            return json.dumps(data)
        return reply

    return wrapped
