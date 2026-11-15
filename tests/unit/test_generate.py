"""The generator wrapper and the run log (Build specs: Answer contract, Run log line; P3.6)."""

import dataclasses
import json
from pathlib import Path

import pytest

from lexroute.config import load_config
from lexroute.generate import (
    ABSTAIN_REPLY,
    DISCLAIMER,
    Generator,
    RunLog,
    close_with_disclaimer,
    make_generator,
    question_seed,
)
from lexroute.llm import LLMError
from lexroute.llm.families import FamilyError, load_models
from lexroute.llm.stub import StubBackend
from lexroute.schemas import RunLogLine

REPO = Path(__file__).resolve().parents[2]
CONFIGS = REPO / "configs"
MODELS = load_models(CONFIGS / "models.yaml")
CONTEXT = "[CC-9001] (statute, unverified) FAKE text one.\n[GR-000001] (decision, ruling) FAKE two."


def cfg(name="c2", **generator):
    c = load_config(CONFIGS / f"{name}.yaml").config
    return c.model_copy(update={"generator": c.generator.model_copy(update=generator)})


class Recording(StubBackend):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.sent: list[tuple[str, str, bool, int | None]] = []

    def _generate(self, prompt_name, prompt):
        self.sent.append((prompt_name, prompt, self.thinking, self.seed))
        return super()._generate(prompt_name, prompt)


def test_the_answer_prompt_holds_the_context_and_the_question():
    llm = Recording(model="gemma-4-31b")
    a = Generator(llm, cfg()).answer("FAKE: may I stay?", "EN", CONTEXT, abstained=False)
    name, prompt, thinking, _ = llm.sent[0]
    assert name == "answer_v2" and thinking is False
    assert "SOURCES:\n" + CONTEXT + "\nQUESTION: FAKE: may I stay?" in prompt
    assert "{" not in prompt.replace('{"', "")  # every placeholder filled
    # The stub cites the first source; citations are parsed from the answer.
    assert a.citations == ["CC-9001"]
    assert a.call.purpose == "answer" and a.call.prompt_version == "answer_v2"
    assert a.call.model == "gemma-4-31b" and a.call.finish_reason == "stop"


@pytest.mark.parametrize(
    ("lang", "start"), [("EN", "INSUFFICIENT: The sources"), ("FIL", "INSUFFICIENT: Hindi sakop")]
)
def test_an_abstention_calls_no_model(lang, start):
    llm = Recording()
    a = Generator(llm, cfg()).answer("FAKE: q", lang, CONTEXT, abstained=True)
    assert llm.sent == [] and a.call is None and a.citations == []
    assert a.text == ABSTAIN_REPLY[lang] and a.text.startswith(start)


EN_LINE = "This is legal information, not legal advice."
FIL_LINE = "Ito ay impormasyong legal, hindi legal na payo."


@pytest.mark.parametrize(
    ("reply", "lang", "expected"),
    [
        # RS-12 part 1: Gemma ended Filipino answers with the English line.
        (f"Sagot [CC-649].\n\n{EN_LINE}", "FIL", f"Sagot [CC-649].\n\n{FIL_LINE}"),
        (f"Sagot.\n\n{FIL_LINE}", "FIL", f"Sagot.\n\n{FIL_LINE}"),  # already right
        (f"Answer [CC-1]. {EN_LINE}", "EN", f"Answer [CC-1].\n\n{EN_LINE}"),  # same line
        ("INSUFFICIENT: no source.", "EN", f"INSUFFICIENT: no source.\n\n{EN_LINE}"),  # missing
        (f"Sagot.\n\n*{FIL_LINE}*", "FIL", f"Sagot.\n\n{FIL_LINE}"),  # italics
        (f"Sagot.\n\n> **{FIL_LINE}**  ", "FIL", f"Sagot.\n\n{FIL_LINE}"),
        (f"Sagot.\n\n({EN_LINE})", "FIL", f"Sagot.\n\n{FIL_LINE}"),
        (f"Ans.\n\n\u201c{EN_LINE[:-1]}\u201d.", "EN", f"Ans.\n\n{EN_LINE}"),
        (f"Ans.\n\n{EN_LINE.upper()}", "EN", f"Ans.\n\n{EN_LINE}"),  # any letter case
        (f"Sagot.\n\n{EN_LINE}\n{FIL_LINE}", "FIL", f"Sagot.\n\n{FIL_LINE}"),  # both go
        # A ")" that belongs to the answer stays.
        (f"Ans (see [CC-2]) {EN_LINE}", "EN", f"Ans (see [CC-2])\n\n{EN_LINE}"),
        # A reworded line is the model's text: it stays, and the right line follows.
        (
            "Sagot. Ito ay impormasyong legal at hindi legal na payo.",
            "FIL",
            f"Sagot. Ito ay impormasyong legal at hindi legal na payo.\n\n{FIL_LINE}",
        ),
        (f"  {EN_LINE}  ", "FIL", FIL_LINE),  # nothing but the line
        ("", "EN", EN_LINE),
    ],
)
def test_the_reply_ends_with_the_disclaimer_in_the_question_language(reply, lang, expected):
    assert close_with_disclaimer(reply, lang) == expected


class Replies(StubBackend):
    """Gives a fixed reply text, like a model that ends a Filipino answer in English."""

    def __init__(self, text, **kw):
        super().__init__(**kw)
        self.text = text

    def _generate(self, prompt_name, prompt):
        return dataclasses.replace(super()._generate(prompt_name, prompt), text=self.text)


@pytest.mark.parametrize("lang", ["EN", "FIL"])
def test_the_generator_closes_every_reply_with_one_disclaimer(lang):
    reply = f"FAKE sagot [CC-9001] at [GR-000001].\n\n{EN_LINE}"
    a = Generator(Replies(reply), cfg()).answer("FAKE: q", lang, CONTEXT, abstained=False)
    assert a.text == f"FAKE sagot [CC-9001] at [GR-000001].\n\n{DISCLAIMER[lang]}"
    assert a.text.count(EN_LINE) + a.text.count(FIL_LINE) == 1
    assert a.citations == ["CC-9001", "GR-000001"]  # parsed from the closed text
    assert a.call.tokens_out > 0  # the model's own count, unchanged


def test_the_disclaimer_closes_both_abstention_replies():
    assert ABSTAIN_REPLY["EN"].endswith("This is legal information, not legal advice.")
    # ETHICS.md: the agreed Filipino disclaimer.
    assert ABSTAIN_REPLY["FIL"].endswith("Ito ay impormasyong legal, hindi legal na payo.")
    # The fixed replies already close with the generator's own lines, so nothing differs.
    assert all(ABSTAIN_REPLY[x].endswith(DISCLAIMER[x]) for x in ("EN", "FIL"))


def test_closed_book_has_no_sources_block():
    llm = Recording()
    a = Generator(llm, cfg("c0")).answer("FAKE: may I stay?", "EN", None, abstained=False)
    name, prompt, _, _ = llm.sent[0]
    assert name == "answer_closed_v2"
    assert "SOURCES:" not in prompt and prompt.rstrip().endswith("QUESTION: FAKE: may I stay?")
    assert a.text.startswith("INSUFFICIENT:")  # the stub with no sources


def test_thinking_follows_the_config():
    llm = Recording()
    Generator(llm, cfg(thinking=True)).answer("FAKE: q", "EN", CONTEXT, abstained=False)
    assert llm.sent[0][2] is True


def test_seed_per_question_only_with_model_card_decoding():
    g = Generator(Recording(), cfg())
    g.start_question("S0001-EN")
    assert g.backend.seed is None  # greedy
    g = Generator(Recording(), cfg(decoding="model_card"))
    g.start_question("S0001-EN")
    assert g.backend.seed == question_seed(2026, "S0001-EN")
    g.answer("FAKE: q", "EN", CONTEXT, abstained=False)
    assert g.backend.sent[0][3] == question_seed(2026, "S0001-EN")


def test_question_seed_is_fixed_and_differs_by_question():
    # A regression value: SHA-256("2026:S0001-EN") starts e1ce41c5.
    assert question_seed(2026, "S0001-EN") == int("e1ce41c5", 16)
    assert question_seed(2026, "S0001-EN") != question_seed(2026, "S0001-FIL")
    assert 0 <= question_seed(2026, "S0001-EN") < 16**8


# make_generator: the role-family rule and the backends ------------------------------------


def test_stub_generator_reports_the_model_key():
    g = make_generator(cfg(), backend="stub", models=MODELS)
    assert g.model == "gemma-4-31b" and g.backend.max_output_tokens == 700
    assert g.aux_thinking is False


def test_a_writer_cannot_answer():
    with pytest.raises(FamilyError, match="may play writing, not answering"):
        make_generator(cfg(model="glm-5.2"), backend="stub", models=MODELS)


def test_an_unknown_model_is_refused():
    with pytest.raises(FamilyError, match="not in configs/models.yaml"):
        make_generator(cfg(model="gpt-9"), backend="stub", models=MODELS)


def test_a_hosted_backend_needs_a_hosted_model():
    with pytest.raises(LLMError, match="not a hosted model"):
        make_generator(cfg(), backend="api", models=MODELS)


def test_vllm_generator_with_a_stand_in_engine(fake_vllm):
    g = make_generator(cfg(), backend="vllm", models=MODELS, engine=fake_vllm.Engine())
    assert g.backend.model == "gemma-4-31b" and g.backend.decoding == "greedy"
    assert g.backend.engine_seed == 2026


def test_model_card_decoding_needs_the_card_values(fake_vllm):
    with pytest.raises(LLMError, match="has no `sampling`"):
        make_generator(cfg(decoding="model_card"), backend="vllm", models=MODELS,
                       engine=fake_vllm.Engine())  # fmt: skip


# The run log ------------------------------------------------------------------------------


def line(qid, error=None):
    return RunLogLine(
        run_id="C2_m0_20261113_0000000", condition="C2", split="m0", question_id=qid,
        seed_id=qid.split("-")[0], lang=qid.split("-")[1], route="R1", hardware="cpu",
        error=error,
    )  # fmt: skip


def test_append_then_read(tmp_path):
    log = RunLog(tmp_path / "runs" / "r.jsonl")
    assert log.lines() == [] and log.done() == set() and log.repair() == 0
    log.append(line("S0001-EN"))
    log.append(line("S0001-FIL", error="LLMError: FAKE"))
    assert [x.question_id for x in log.lines()] == ["S0001-EN", "S0001-FIL"]
    assert log.done() == {"S0001-EN"}  # a failed line is retried
    log.append(line("S0001-FIL"))  # the retry succeeds; the failed line stays as a record
    assert log.done() == {"S0001-EN", "S0001-FIL"} and len(log.lines()) == 3
    raw = (tmp_path / "runs" / "r.jsonl").read_text(encoding="utf-8")
    assert json.loads(raw.splitlines()[0])["retrieved"] == []


def test_a_torn_last_line_is_removed(tmp_path):
    p = tmp_path / "r.jsonl"
    log = RunLog(p)
    log.append(line("S0001-EN"))
    whole = p.read_bytes()
    with open(p, "ab") as f:
        f.write(b'{"run_id": "C2_m0_2026')  # killed in the middle of a write
    assert log.repair() == len(b'{"run_id": "C2_m0_2026')
    assert p.read_bytes() == whole and log.done() == {"S0001-EN"}
    assert log.repair() == 0


def test_a_bad_complete_line_is_reported(tmp_path):
    p = tmp_path / "r.jsonl"
    p.write_text('{"run_id": "x"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="line 1: not a run-log line"):
        RunLog(p).lines()


# 2026-11-15: a disclaimer inside a longer sentence stays; retries get a seed ----------------


@pytest.mark.parametrize(
    ("reply", "kept"),
    [
        # The model's own sentence: cutting the line would leave "Tandaan na" behind.
        ("Sagot [CC-1].\n\nTandaan na ito ay impormasyong legal, hindi legal na payo.",
         "Sagot [CC-1].\n\nTandaan na ito ay impormasyong legal, hindi legal na payo."),
        ("Answer [CC-1]. Please note that this is legal information, not legal advice.",
         "Answer [CC-1]. Please note that this is legal information, not legal advice."),
        # A sentence of its own, after a full stop, a bracket or on its own line: removed.
        ("Answer. This is legal information, not legal advice.", "Answer."),
        ("Answer [CC-1] This is legal information, not legal advice.", "Answer [CC-1]"),
        ("Answer\nIto ay impormasyong legal, hindi legal na payo.", "Answer"),
    ],
)  # fmt: skip
def test_only_a_disclaimer_that_is_its_own_sentence_is_removed(reply, kept):
    assert close_with_disclaimer(reply, "EN") == f"{kept}\n\n{DISCLAIMER['EN']}"


def test_every_question_sets_the_seed_its_retries_sample_from():
    g = Generator(StubBackend(), cfg())  # greedy decoding
    g.start_question("S0001-EN")
    assert g.backend.seed is None  # the first try stays greedy
    assert g.backend.retry_seed == question_seed(2026, "S0001-EN")
    g.start_question("S0001-FIL")
    assert g.backend.retry_seed == question_seed(2026, "S0001-FIL")
