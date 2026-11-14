"""`lexroute demo` on the FAKE fixture corpus with the stub LLM (Build specs: demo; the
Session 5 checklist item added 2026-11-14).

Each test runs in its own folder (conftest), with data/ and index/ built there as version `vt`.
"""

import io
from fractions import Fraction
from pathlib import Path

import pytest
from conftest import build_run_workspace

from lexroute import cli, demo
from lexroute.assemble import Assembly, ContextEntry
from lexroute.features import Features, query_features
from lexroute.generate import Answer
from lexroute.llm import LLMError
from lexroute.pipeline import QuestionResult
from lexroute.router import Choice
from lexroute.routes import r3
from lexroute.schemas import LlmCall

EN = "FAKE: when must the rupati kupapo the roto?"
FIL_COMPLEX = "FAKE: kailan dapat i-kupapo ng rupati ang roto at pwede bang bayaran kung wala pa?"


@pytest.fixture
def overlay(tmp_path, monkeypatch):
    return build_run_workspace(tmp_path, monkeypatch)


def files_under(root: Path) -> dict[str, int]:
    return {str(p.relative_to(root)): p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}


def run_demo(overlay, *configs, questions=(), extra=()):
    argv = ["demo", "--overlay", str(overlay), "--backend", "stub"]
    for c in configs:
        argv += ["--config", f"configs/{c}.yaml"]
    for q in questions:
        argv += ["--question", q]
    return cli.main([*argv, *extra])


def blocks(out: str) -> list[list[str]]:
    """The screen split into one block per question and condition: from each `==` header to
    the next one (or the closing line), without the blank lines around it."""
    found: list[list[str]] = []
    for line in out.splitlines():
        if line.startswith("== "):
            found.append([])
        elif line.startswith("Demo ended"):
            break
        if found:
            found[-1].append(line)
    for b in found:
        while b and not b[-1]:
            b.pop()
    return found


def labels(block: list[str]) -> list[str]:
    return [line.split(" ", 1)[0] for line in block[1:] if line[:1].strip()]


def test_c0_c1_c5_screens(overlay, tmp_path, capsys):
    before = files_under(tmp_path)
    assert run_demo(overlay, "c0", "c1", "c5", questions=[EN, FIL_COMPLEX]) == 0
    out = capsys.readouterr().out
    assert files_under(tmp_path) == before  # writes nothing: no registry, no run log
    assert not (tmp_path / "runs").exists()
    lines = out.splitlines()
    assert lines[0] == (
        "Ready: C0, C1, C5 with gemma-4-31b on corpus vt. "
        "Type a question, or an empty line to stop."
    )
    assert lines[-1] == "Demo ended after 2 questions."
    b = blocks(out)
    assert [x[0][:8] for x in b] == ["== C0 · ", "== C1 · ", "== C5 · "] * 2
    assert all(x[0].startswith("== C") and len(x[0]) == 70 for x in b)
    c0, c1, c5_en, c5_fil = b[0], b[1], b[2], b[5]
    # C0: closed book, no search
    assert labels(c0) == ["Question", "Language", "Router", "Answer", "Cost"]
    assert "Router     none · closed book: no search" in c0
    assert "Cost       1 LLM call · 0 searches · router 0 ms" in c0[-1]
    # C1: dense only, logged as no router
    assert "Router     R1 · conventional RAG: dense on the question" in c1
    assert "Found      1 list (dense); top 5 after fusion:" in c1
    # C5, English: the rule router's reason, both lists, the citation check
    assert labels(c5_en) == [
        "Question", "Language", "Router", "Found", "Context", "Answer", "Citations", "Cost",
    ]  # fmt: skip
    assert "Router     R1 · English" in c5_en
    assert c5_en[2] == (
        "Language   English · code-switch ratio 0.83 · 8 words · 1 connective (when) · type other"
    )
    found = c5_en.index("Found      2 lists (bm25, dense); top 5 after fusion:")
    assert c5_en[found + 1].startswith("           1  CC-9001      statute   The kidu of a rupati")
    assert c5_en[found + 1].endswith("…") and c5_en[found + 2] == (
        "              found by bm25 #1, dense #1"
    )
    assert "Citations  CC-9001 in context" in c5_en
    # C5, Filipino and complex: R3, its sub-queries marked as a search aid
    assert "Router     R3 · complex: 2 connectives, 15 words" in c5_fil
    assert "Searched   sub1: FAKE STUB rule" in c5_fil
    assert "           sub2: FAKE STUB exception" in c5_fil
    assert f"           {demo.AID_NOTE}" in c5_fil
    # The closing line is the generator's, in the question's language (Answer contract v2).
    assert c5_fil[c5_fil.index("Citations  GR-000003 in context") - 1] == (
        "           Ito ay impormasyong legal, hindi legal na payo."
    )
    assert "           This is legal information, not legal advice." in c5_en
    assert any(x.startswith("Language   Filipino · code-switch ratio 0.08") for x in c5_fil)
    assert "Cost       2 LLM calls · 5 searches" in c5_fil[-1]


def test_default_config_is_c5(overlay, capsys):
    assert run_demo(overlay, questions=[EN]) == 0
    assert [x[0][:5] for x in blocks(capsys.readouterr().out)] == ["== C5"]


def test_typed_questions_until_an_empty_line(overlay, capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(f"{EN}\n  \n{FIL_COMPLEX}\n"))
    assert run_demo(overlay, "c5") == 0
    out = capsys.readouterr().out
    assert out.count("Question: \n") == 2  # the prompt; the blank line ends it
    assert len(blocks(out)) == 1 and out.rstrip().endswith("Demo ended after 1 question.")


def test_keyboard_stops_at_quit_or_end_of_input():
    typed = iter(["first", "QUIT", "never"])
    assert list(demo.keyboard(lambda _: next(typed))) == ["first"]

    def ends(_):
        raise EOFError

    assert list(demo.keyboard(ends)) == []


def test_a_failed_question_does_not_stop_the_demo(overlay, capsys, monkeypatch):
    def broken(*a, **k):
        raise LLMError("decompose_v1: no valid JSON after 2 retries")

    monkeypatch.setattr(r3, "run", broken)
    assert run_demo(overlay, "c5", questions=[FIL_COMPLEX, EN]) == 0
    b = blocks(capsys.readouterr().out)
    assert b[0][1:] == [
        f"Question   {FIL_COMPLEX}",
        "failed     decompose_v1: no valid JSON after 2 retries",
    ]
    assert "Citations  CC-9001 in context" in b[1]


def test_dry_run_and_bad_config(overlay, capsys):
    assert run_demo(overlay, "c5", questions=[EN], extra=["--dry-run"]) == 0
    assert capsys.readouterr().out == (
        "would load configs/c5.yaml with overlay "
        f"{overlay} and answer 1 questions; writes nothing\n"
    )
    assert run_demo(overlay, "c8", questions=[EN]) == 1
    assert "lexroute demo: C8 (oracle) has no run" in capsys.readouterr().err


# The screen's parts, on hand-built results ----------------------------------------------


def result(answer: Answer, assembly: Assembly | None) -> QuestionResult:
    text = "FAKE: pwede ba?"
    return QuestionResult(
        "demo-1", "FIL", text, Features(query_features(text)), Choice("R1", "R1", rule="x"),
        None, assembly, answer, 3, 1500,
    )  # fmt: skip


def entry(cite: str, kind: str) -> ContextEntry:
    return ContextEntry(cite, cite, kind, "in force", "FAKE text", Fraction(1, 61))


def test_abstention_and_a_citation_not_in_context():
    abstained = Assembly((entry("CC-9001", "statute"),), 0.08, True)
    r = result(Answer("INSUFFICIENT: FAKE.", [], None), abstained)
    assert demo.context_line(r) == (
        "Context    1 statute, 0 decision passages · evidence 0.08: below the threshold, "
        "so it abstains (no model call)"
    )
    assert demo.answer_lines(r) == [
        "Answer     (fixed reply, no model call)",
        "           INSUFFICIENT: FAKE.",
    ]
    assert demo.citations_line(r) is None
    call = LlmCall(
        purpose="answer", model="m", provider="stub", prompt_version="answer_v2",
        tokens_in=1, tokens_out=1, latency_ms=14_200,
    )  # fmt: skip
    given = Assembly((entry("CC-9001", "statute"), entry("GR-000001", "decision")), 0.71, False)
    r = result(Answer("FAKE [CC-9001] [CC-9999]", ["CC-9001", "CC-9999"], call), given)
    assert demo.context_line(r) == "Context    1 statute, 1 decision passage · evidence 0.71"
    assert demo.answer_lines(r)[0] == "Answer     (14.2 s)"
    assert demo.citations_line(r) == "Citations  CC-9001 in context · CC-9999 NOT in context"
    assert demo.cost_line(r) == "Cost       1 LLM call · 0 searches · router 3 ms · total 1.5 s"


def test_long_answers_wrap_inside_the_column():
    words = " ".join(["FAKE"] * 60)
    lines = demo.answer_lines(result(Answer(f"{words}\n\nSecond.", [], None), None))
    assert all(len(x) <= demo.WIDTH for x in lines)
    assert all(x.startswith(demo.PAD) or x == "" for x in lines[1:])
    assert lines[-1] == "           Second." and "" in lines
