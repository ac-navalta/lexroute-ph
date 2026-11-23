"""The vLLM backend against a stand-in `vllm` module (P3.6). No GPU, no model.

The real-model check is `tests/integration/test_vllm_gpu.py`, marked `gpu` and `network`.
"""

import pytest

from lexroute.llm import LLMError, to_messages
from lexroute.llm.families import ModelEntry
from lexroute.llm.vllm_backend import VllmBackend

ENTRY = ModelEntry(key="gemma-4-31b", family="Google", roles=["answering"], hf_id="google/x")
CARD = ENTRY.model_copy(update={"sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 64}})


def backend(fake_vllm, entry=ENTRY, **kw):
    return VllmBackend(entry=entry, engine=fake_vllm.Engine(**kw.pop("engine", {})), **kw)


def test_to_messages():
    assert to_messages("SYSTEM:\nRules.\n\nUSER:\nSOURCES:\nx\nQUESTION: q\n") == [
        {"role": "system", "content": "Rules."},
        {"role": "user", "content": "SOURCES:\nx\nQUESTION: q"},
    ]
    assert to_messages("Rewrite this.\nQUESTION: q") == [
        {"role": "user", "content": "Rewrite this.\nQUESTION: q"}
    ]


def test_a_greedy_call(fake_vllm):
    b = backend(fake_vllm, engine={"text": "FAKE answer [CC-9001].", "n_out": 7})
    r = b.complete("answer_v1", "SYSTEM:\nRules.\n\nUSER:\nQUESTION: q\n")
    call = b.engine.calls[0]
    assert call["messages"][0] == {"role": "system", "content": "Rules."}
    assert call["params"].kw == {"max_tokens": 700, "temperature": 0.0}
    assert call["chat_template_kwargs"] == {"enable_thinking": False}
    assert call["use_tqdm"] is False
    assert (r.text, r.tokens_in, r.tokens_out, r.tokens_thinking) == (
        "FAKE answer [CC-9001].",
        5,
        7,
        0,
    )
    assert r.provider == "vllm" and r.model == "gemma-4-31b" and r.finish_reason == "stop"


def test_model_card_decoding_uses_the_card_and_the_seed(fake_vllm):
    b = backend(fake_vllm, entry=CARD, decoding="model_card")
    b.seed = 12345
    b.complete("answer_v1", "QUESTION: q")
    assert b.engine.calls[0]["params"].kw == {
        "max_tokens": 700, "temperature": 1.0, "top_p": 0.95, "top_k": 64, "seed": 12345,
    }  # fmt: skip


def test_model_card_without_card_values_is_refused(fake_vllm):
    with pytest.raises(LLMError, match="has no `sampling`"):
        backend(fake_vllm, decoding="model_card")


def test_unknown_decoding_is_refused(fake_vllm):
    with pytest.raises(LLMError, match="unknown decoding"):
        backend(fake_vllm, decoding="beam")


def test_thinking_is_passed_to_the_template_and_counted(fake_vllm):
    b = backend(
        fake_vllm, engine={"text": "<think>FAKE a b c</think>\n\nFAKE answer.", "n_out": 10}
    )
    b.thinking = True
    r = b.complete("answer_v1", "QUESTION: q")
    assert b.engine.calls[0]["chat_template_kwargs"] == {"enable_thinking": True}
    # The stand-in tokenizer counts words: "<think>FAKE a b c</think>" is 4 tokens.
    assert (r.text, r.tokens_thinking, r.tokens_out) == ("FAKE answer.", 4, 6)


def test_a_cut_off_reply_is_returned_with_its_reason(fake_vllm):
    b = backend(fake_vllm, engine={"text": "FAKE long answer", "finish_reason": "length"})
    assert b.complete("answer_v1", "QUESTION: q").finish_reason == "length"


def test_info_reports_the_version(fake_vllm):
    info = backend(fake_vllm).info()
    assert info["vllm"] == "0.0-fake" and info["revision"]


def test_context_length_matches_build_specs(fake_vllm):
    """The vLLM context length is the number in Build specs, *Every tunable number* (8,192
    since P3.9; 16,384 did not fit Gemma 4 31B on an A100), and every backend uses it."""
    import re
    from pathlib import Path

    from lexroute.llm import vllm_backend

    spec = (Path(__file__).resolve().parents[2] / "docs" / "Build-specs.md").read_text("utf-8")
    row = re.search(r"^\| vLLM context length \| ([\d,]+) tokens", spec, re.MULTILINE)
    assert row, "Build specs has no 'vLLM context length' row"
    assert vllm_backend.MAX_MODEL_LEN == int(row.group(1).replace(",", "")) == 8192
    assert backend(fake_vllm).max_model_len == 8192


def test_engine_limits_are_fixed_and_match_build_specs(fake_vllm):
    """vLLM's own defaults for these depend on the GPU (1,024 / 16,384 on a G4, where SEA-LION
    and Qwen do not start), so the backend sets them: the A100 values, on every GPU."""
    import re
    from pathlib import Path

    from lexroute.llm import vllm_backend

    spec = (Path(__file__).resolve().parents[2] / "docs" / "Build-specs.md").read_text("utf-8")
    row = re.search(
        r"^\| vLLM engine limits \| ([\d,]+) sequences, ([\d,]+) tokens per step", spec, re.M
    )
    assert row, "Build specs has no 'vLLM engine limits' row"
    seqs, tokens = (int(g.replace(",", "")) for g in row.groups())
    assert (vllm_backend.MAX_NUM_SEQS, vllm_backend.MAX_NUM_BATCHED_TOKENS) == (seqs, tokens)
    assert (seqs, tokens) == (256, 8192)
    assert backend(fake_vllm).engine_args() == {
        "model": "google/x", "revision": None, "seed": 2026, "max_model_len": 8192,
        "max_num_seqs": 256, "max_num_batched_tokens": 8192, "gpu_memory_utilization": 0.90,
    }  # fmt: skip


# A retry of a JSON prompt samples, so it can differ from the failed reply (2026-11-15) ----


def test_a_retry_under_greedy_decoding_samples_with_a_fixed_seed(fake_vllm):
    b = backend(fake_vllm)
    b.retry_seed = 100  # set once per question by the generator
    b.attempt = 1
    b.complete("rewrite_v1", "QUESTION: q")
    b.attempt = 2
    b.complete("rewrite_v1", "QUESTION: q")
    assert [c["params"].kw for c in b.engine.calls] == [
        {"max_tokens": 700, "temperature": 1.0, "seed": 101},
        {"max_tokens": 700, "temperature": 1.0, "seed": 102},
    ]
    b.attempt = 0  # the first try of the next call is greedy again, exactly as before
    b.complete("answer_v1", "QUESTION: q")
    assert b.engine.calls[-1]["params"].kw == {"max_tokens": 700, "temperature": 0.0}


def test_a_retry_uses_the_model_card_values_when_they_are_known(fake_vllm):
    b = backend(fake_vllm, entry=CARD)  # greedy decoding, but the card's sampling is on file
    b.retry_seed, b.attempt = 7, 1
    b.complete("decompose_v1", "QUESTION: q")
    assert b.engine.calls[0]["params"].kw == {
        "max_tokens": 700, "temperature": 1.0, "top_p": 0.95, "top_k": 64, "seed": 8,
    }  # fmt: skip


def test_a_retry_under_model_card_decoding_moves_the_seed(fake_vllm):
    b = backend(fake_vllm, entry=CARD, decoding="model_card")
    b.seed, b.attempt = 12345, 2
    b.complete("rewrite_v1", "QUESTION: q")
    assert b.engine.calls[0]["params"].kw["seed"] == 12347


def test_a_retry_without_a_question_seed_falls_back_to_the_engine_seed(fake_vllm):
    b = backend(fake_vllm)
    b.attempt = 1
    b.complete("rewrite_v1", "QUESTION: q")
    assert b.engine.calls[0]["params"].kw["seed"] == 2026 + 1


def test_a_batch_is_one_engine_call_with_a_seed_each(fake_vllm):
    """The judge's batches (Build specs: Judge scoring at M0): one chat call, one sampling
    seed per prompt, the model card's template switches, latency shared out."""
    judge = ModelEntry(
        key="muse-glimmer-30b",
        family="Meta",
        roles=["judging"],
        hf_id="m/x",
        sampling={"temperature": 0.6},
        template_kwargs={"reasoning": "low"},
    )
    b = backend(fake_vllm, entry=judge, decoding="model_card", engine={"text": "{}"})
    b.thinking = True
    out = b.complete_batch("judge_v1", ["P1", "P2", "P3"], [11, 12, 13])
    assert len(b.engine.calls) == 1 and len(out) == 3 and len(b.calls) == 3
    call = b.engine.calls[0]
    assert call["messages"] == [[{"role": "user", "content": p}] for p in ("P1", "P2", "P3")]
    assert [p.kw["seed"] for p in call["params"]] == [11, 12, 13]
    assert call["chat_template_kwargs"] == {"enable_thinking": True, "reasoning": "low"}
    assert b.complete_batch("judge_v1", [], []) == []
    with pytest.raises(ValueError, match="one seed per prompt"):
        b.complete_batch("judge_v1", ["P1"], [])
