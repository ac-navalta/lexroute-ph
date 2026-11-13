import json

import pytest

from lexroute.llm import LLMError, call_json, get_backend, prompt_key
from lexroute.llm.base import JSON_PROMPTS, PROMPT_NAMES
from lexroute.llm.stub import FIXED_JSON, StubBackend
from lexroute.schemas import AnswerPoint

# The keys each prompt's "Return only JSON" line asks for (Build specs: Prompt templates).
EXPECTED_KEYS = {
    # The stub answers both prompt sets with set v2's keys; a v1 reply ignores the brief.
    "qgen_a": {"situation", "ask", "key_facts", "legal_issue", "answer_points"},
    "qgen_oos": {"situation", "ask", "key_facts", "legal_issue", "answer_points"},
    "qgen_b_en": {"question"},
    "qgen_b_fil": {"question"},
    "check": {"points", "all_supported"},
    "rewrite": {"query"},
    "hyde": {"passage"},
    "decompose": {"subqueries"},
    "judge": {"points", "legally_wrong", "reason"},
    "support": {"supported"},
}


def test_every_json_prompt_has_a_fixed_reply():
    assert set(FIXED_JSON) == set(JSON_PROMPTS) == set(EXPECTED_KEYS)


@pytest.mark.parametrize("name", JSON_PROMPTS)
def test_stub_returns_valid_json_of_the_right_shape(name):
    stub = StubBackend()
    data = json.loads(stub.complete(f"{name}_v1", "PROMPT").text)
    assert set(data) == EXPECTED_KEYS[name]


def test_stub_shapes_are_usable():
    stub = StubBackend()
    a = json.loads(stub.complete("qgen_a_v1", "x").text)
    assert [AnswerPoint.model_validate(p) for p in a["answer_points"]]
    assert 1 <= len(json.loads(stub.complete("decompose_v1", "x").text)["subqueries"]) <= 3
    j = json.loads(stub.complete("judge_v1", "x").text)
    assert j["points"][0]["verdict"] in ("covered", "partial", "missing")
    assert json.loads(stub.complete("support_v1", "x").text)["supported"] is True


def test_stub_answer_cites_first_source_and_disclaims():
    prompt = "SOURCES:\n[CC-9001] (statute, in force) FAKE\n[GR-000001] (decision, ruling) FAKE\n"
    text = StubBackend().complete("answer_v1", prompt + "QUESTION: x?").text
    assert "[CC-9001]" in text and "[GR-000001]" not in text
    assert text.endswith("This is legal information, not legal advice.")


def test_stub_answer_without_sources_is_insufficient():
    text = StubBackend().complete("answer_closed_v1", "SOURCES:\n\nQUESTION: x?").text
    assert text.startswith("INSUFFICIENT:")


def test_stub_logs_calls_and_counts_tokens():
    stub = StubBackend()
    r = stub.complete("rewrite_v1", "one two three")
    assert (r.model, r.tokens_in, r.latency_ms) == ("stub", 3, 0)
    assert r.tokens_out > 0 and stub.calls == [r]


@pytest.mark.parametrize(
    "name, key",
    [
        ("rewrite", "rewrite"),
        ("rewrite_v1", "rewrite"),
        ("prompts/answer_closed_v1.txt", "answer_closed"),
    ],
)
def test_prompt_key(name, key):
    assert prompt_key(name) == key


def test_unknown_prompt_name_rejected():
    with pytest.raises(KeyError, match="unknown prompt"):
        StubBackend().complete("summarize_v1", "x")
    assert len(PROMPT_NAMES) == 12


def test_call_json_retries_at_most_twice():
    stub = StubBackend(responses={"rewrite": ["not json", "{bad", '{"query": "ok"}']})
    data, calls = call_json(stub, "rewrite_v1", "x")
    assert data == {"query": "ok"} and len(calls) == 3

    stub = StubBackend(responses={"rewrite": ["no", "no", "no", '{"query": "too late"}']})
    with pytest.raises(LLMError, match="after 3 tries"):
        call_json(stub, "rewrite_v1", "x")
    assert len(stub.calls) == 3


def test_call_json_reads_a_fenced_reply_on_the_first_try():
    """Gemma at m0-p3.9b: a reply wrapped in a ```json fence (or after a <think> block)
    parses at once, as for the writers (Build specs: Route mechanics)."""
    fenced = '```json\n{"query": "FAKE eject the lessee"}\n```'
    data, calls = call_json(StubBackend(responses={"rewrite": [fenced]}), "rewrite_v1", "x")
    assert data == {"query": "FAKE eject the lessee"} and len(calls) == 1
    thought = '<think>FAKE</think>\n```\n{"subqueries": ["a"]}\n```'
    data, calls = call_json(StubBackend(responses={"decompose": [thought]}), "decompose_v1", "x")
    assert data == {"subqueries": ["a"]} and len(calls) == 1


def test_call_json_keeps_a_bare_reply_and_logs_the_raw_text():
    data, calls = call_json(StubBackend(responses={"rewrite": ['{"query": "ok"}']}), "rewrite", "x")
    assert data == {"query": "ok"} and calls[0].text == '{"query": "ok"}'


def test_a_failed_reply_shows_how_it_starts():
    """Prose before the JSON is not cleaned: it still fails after 3 tries, and the error ends
    with the first 80 characters of the last reply, so the log shows what the model wrote."""
    reply = "Here is the JSON you asked for: " + '{"query": "x"}' + " " * 100
    stub = StubBackend(responses={"rewrite": [reply] * 3})
    with pytest.raises(LLMError) as e:
        call_json(stub, "rewrite_v1", "x")
    assert len(stub.calls) == 3
    assert str(e.value).endswith(f"; reply starts {reply[:80]!r}")


def test_call_json_shape_check():
    stub = StubBackend(responses={"rewrite": ['{"q": 1}', '{"query": "ok"}']})
    data, calls = call_json(stub, "rewrite", "x", check=lambda d: "query" in d)
    assert data == {"query": "ok"} and len(calls) == 2
    stub = StubBackend(responses={"rewrite": '{"q": 1}'})
    with pytest.raises(LLMError, match="wrong shape"):
        call_json(stub, "rewrite", "x", check=lambda d: "query" in d)


def test_get_backend():
    assert isinstance(get_backend("stub"), StubBackend)
    with pytest.raises(LLMError, match="needs a models.yaml entry with an hf_id"):
        get_backend("vllm")
    with pytest.raises(ValueError, match="unknown llm backend"):
        get_backend("openai")
