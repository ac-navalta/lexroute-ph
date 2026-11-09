"""The hosted API backend, tested with a fake transport only (no network in CI)."""

import json

import pytest

from lexroute.llm import LLMError, call_json
from lexroute.llm.api_backend import (
    ApiBackend,
    clean_reply,
    error_text,
    make_api_backend,
    read_dotenv,
)
from lexroute.llm.families import ModelEntry

ENTRY = ModelEntry(
    key="glm-5.2",
    family="Z.ai",
    roles=["writing"],
    api="zai",
    api_model="fake-model-id",
    base_url="https://api.example.invalid/v4/",
    key_env="FAKE_KEY",
    thinking=True,
    max_output_tokens=512,
    request_extra={"thinking": {"type": "enabled"}},
)


def ok_body(content, prompt=10, completion=30, reasoning=20):
    return json.dumps(
        {
            "choices": [{"message": {"content": content}}],
            "usage": {
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "completion_tokens_details": {"reasoning_tokens": reasoning},
            },
        }
    ).encode()


class FakeTransport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, url, headers, body, timeout):
        self.requests.append((url, headers, json.loads(body)))
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def backend(replies, sleeps=None):
    t = FakeTransport(replies)
    b = make_api_backend(
        ENTRY,
        {"FAKE_KEY": "sk-FAKE"},
        transport=t,
        sleep=(sleeps if sleeps is not None else []).append,
    )
    return b, t


def test_request_shape_and_logged_counts():
    b, t = backend([(200, ok_body('{"question": "FAKE?"}'))])
    r = b.complete("qgen_b_en_v1", "PROMPT")
    url, headers, body = t.requests[0]
    assert url == "https://api.example.invalid/v4/chat/completions"
    assert headers["Authorization"] == "Bearer sk-FAKE"
    assert body == {
        "model": "fake-model-id",
        "messages": [{"role": "user", "content": "PROMPT"}],
        "max_tokens": 512,
        "thinking": {"type": "enabled"},
    }
    assert (r.text, r.model, r.provider) == (
        '{"question": "FAKE?"}',
        "glm-5.2",
        "api.example.invalid",
    )
    assert (r.tokens_in, r.tokens_out, r.tokens_thinking) == (10, 10, 20)
    assert b.calls == [r]


def test_transient_failures_retry_with_backoff():
    sleeps = []
    b, t = backend([(429, b"slow down"), OSError("reset"), (200, ok_body("{}"))], sleeps)
    assert b.complete("check_v1", "P").text == "{}"
    assert sleeps == [2.0, 4.0] and len(t.requests) == 3


def test_gives_up_after_retries():
    sleeps = []
    b, _ = backend([(503, b"")] * 4, sleeps)
    with pytest.raises(LLMError, match="gave up after retries \\(HTTP 503\\)"):
        b.complete("check_v1", "P")
    assert sleeps == [2.0, 4.0, 8.0]


def test_a_hard_error_stops_without_the_key():
    b, _ = backend([(401, b'{"error": "bad key"}')])
    with pytest.raises(LLMError, match="HTTP 401") as e:
        b.complete("check_v1", "P")
    assert "sk-FAKE" not in str(e.value)


def test_a_long_error_message_is_shown_in_full():
    # A made-up 402 shaped like a router's, longer than the old 300-character cut.
    msg = "This request requires more credits, or fewer max_tokens. " + "FAKE detail. " * 30
    msg = msg.strip() + " END-OF-MESSAGE"
    body = json.dumps({"error": {"message": msg, "code": 402}}).encode()
    b, _ = backend([(402, body)])
    with pytest.raises(LLMError) as e:
        b.complete("check_v1", "P")
    assert str(e.value) == f"glm-5.2 (api.example.invalid): HTTP 402: {msg}"
    assert "sk-FAKE" not in str(e.value)


def test_error_text_reads_the_message_or_the_raw_body():
    assert error_text(b'{"error": {"message": "no credit", "code": 402}}') == "no credit"
    assert error_text(b'{"error": "bad key"}') == "bad key"
    assert error_text(b'{"detail": "x"}') == '{"detail": "x"}'
    assert error_text(b"<html>\n  Bad   Gateway\n</html>") == "<html> Bad Gateway </html>"
    assert error_text(b'{"error": {"message": 5}}') == '{"error": {"message": 5}}'
    assert error_text(b"[1, 2]") == "[1, 2]"
    # Only a body longer than the limit is cut, and the cut is marked.
    assert error_text(b"abcdef", limit=6) == "abcdef"
    assert error_text(b"abcdefg", limit=6) == "abcde\u2026"


def finished(reason, prompt=1200, completion=600, reasoning=500):
    body = json.loads(ok_body('{"question": "FAKE?"}', prompt, completion, reasoning))
    body["choices"][0]["finish_reason"] = reason
    return json.dumps(body).encode()


def test_a_cut_off_reply_stops_with_its_token_counts():
    b, _ = backend([(200, finished("length"))])
    with pytest.raises(LLMError) as e:
        b.complete("qgen_a_v1", "P")
    # ENTRY's limit is 512; out = 600 completion - 500 thinking = 100.
    assert str(e.value) == (
        "glm-5.2 (api.example.invalid): the reply was cut off at the 512-token limit "
        "(finish_reason length; tokens in 1,200, out 100, thinking 500); stopping so no "
        "cut-off reply enters the data"
    )
    assert b.calls == []


def test_a_finished_or_unmarked_reply_is_used():
    b, _ = backend([(200, finished("stop")), (200, ok_body('{"question": "FAKE?"}'))])
    assert b.complete("qgen_a_v1", "P").text == '{"question": "FAKE?"}'
    assert b.complete("qgen_a_v1", "P").text == '{"question": "FAKE?"}'
    assert len(b.calls) == 2


def test_bad_reply_shape():
    b, _ = backend([(200, b'{"nothing": 1}')])
    with pytest.raises(LLMError, match="unexpected reply shape"):
        b.complete("check_v1", "P")


def test_think_blocks_and_fences_are_removed():
    assert clean_reply('<think>hmm\n{"a": 1}</think>\n{"a": 2}') == '{"a": 2}'
    assert clean_reply('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert clean_reply("plain") == "plain"


def test_call_json_through_the_api_backend():
    b, _ = backend([(200, ok_body("not json")), (200, ok_body('{"question": "FAKE?"}'))])
    data, responses = call_json(b, "qgen_b_en_v1", "P")
    assert data == {"question": "FAKE?"} and len(responses) == 2


def test_missing_usage_counts_as_zero():
    raw = json.dumps({"choices": [{"message": {"content": None}}]}).encode()
    b, _ = backend([(200, raw)])
    r = b.complete("check_v1", "P")
    assert (r.text, r.tokens_in, r.tokens_out, r.tokens_thinking) == ("", 0, 0, 0)


@pytest.mark.parametrize(
    "change, msg",
    [
        ({"api_model": None}, "has no api_model yet"),
        ({"base_url": None}, "has no base_url yet"),
        ({"api": None}, "not a hosted model"),
    ],
)
def test_unconfirmed_models_are_refused(change, msg):
    entry = ENTRY.model_copy(update=change)
    with pytest.raises(LLMError, match=msg):
        make_api_backend(entry, {"FAKE_KEY": "x"})


def test_missing_key_is_refused():
    with pytest.raises(LLMError, match="FAKE_KEY is not set"):
        make_api_backend(ENTRY, {})


def test_backend_needs_an_entry():
    with pytest.raises(LLMError, match="needs a models.yaml entry"):
        ApiBackend()


def test_committed_writers_are_confirmed_and_think():
    from pathlib import Path

    from lexroute.llm.families import load_models

    models = load_models(Path(__file__).resolve().parents[2] / "configs" / "models.yaml")
    served = json.loads(ok_body("{}"))
    served["provider"] = "MiniMax"
    t = FakeTransport([(200, ok_body("{}")), (200, json.dumps(served).encode())])
    env = {"ZAI_API_KEY": "x", "OPENROUTER_API_KEY": "y"}
    for key, url, extra in (
        (
            "glm-5.2",
            "https://api.z.ai/api/paas/v4/chat/completions",
            {"thinking": {"type": "enabled"}},
        ),
        (
            "minimax-m3",
            "https://openrouter.ai/api/v1/chat/completions",
            {
                "provider": {
                    "order": ["minimax"],
                    "allow_fallbacks": False,
                    "require_parameters": True,
                },
                "reasoning": {"effort": "max"},
            },
        ),
    ):
        b = make_api_backend(models[key], env, transport=t)
        r = b.complete("check_v1", "P")
        url_sent, _, body = t.requests[-1]
        assert url_sent == url and body["model"] == models[key].api_model
        assert {k: body[k] for k in extra} == extra and body["max_tokens"] == 16384
        host = url.split("/")[2]
        assert r.provider == (f"{host}/MiniMax" if models[key].served_by else host)


def router_entry():
    return ENTRY.model_copy(update={"api": "openrouter", "served_by": "MiniMax"})


@pytest.mark.parametrize("reported", ["DeepInfra", None])
def test_a_router_serving_another_provider_stops_the_run(reported):
    body = json.loads(ok_body("{}"))
    if reported:
        body["provider"] = reported
    b = make_api_backend(
        router_entry(),
        {"FAKE_KEY": "k"},
        transport=FakeTransport([(200, json.dumps(body).encode())]),
    )
    with pytest.raises(
        LLMError, match=f"served by {reported or 'an unnamed provider'}, not MiniMax"
    ):
        b.complete("check_v1", "P")


def test_the_pinned_provider_is_logged_with_the_host():
    body = json.loads(ok_body("{}"))
    body["provider"] = "Minimax"  # case and punctuation don't matter
    b = make_api_backend(
        router_entry(),
        {"FAKE_KEY": "k"},
        transport=FakeTransport([(200, json.dumps(body).encode())]),
    )
    assert b.complete("check_v1", "P").provider == "api.example.invalid/Minimax"


def test_thinking_not_reported_stays_in_tokens_out():
    raw = json.dumps(
        {
            "choices": [{"message": {"content": "{}", "reasoning_content": "hmm"}}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 900},
        }
    ).encode()
    b, _ = backend([(200, raw)])
    r = b.complete("check_v1", "P")
    # Neither provider documents reasoning_tokens in usage: the whole completion (thinking
    # included) is then logged as tokens_out, so out + thinking is still the billed output.
    assert (r.tokens_out, r.tokens_thinking, r.text) == (900, 0, "{}")


def test_read_dotenv(tmp_path):
    p = tmp_path / ".env"
    p.write_text('# c\nA=1\nB="two"\n\nC=\nbad line\nD=keep\n', encoding="utf-8")
    env = {"D": "already"}
    assert read_dotenv(p, env) == ["A", "B"]
    assert env == {"A": "1", "B": "two", "D": "already"}
    assert read_dotenv(tmp_path / "none", env) == []
