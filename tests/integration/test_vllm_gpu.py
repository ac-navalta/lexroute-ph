"""The real vLLM backend on Colab (Build specs: Answer contract; P3.6, P3.9).

Marked `gpu` (needs CUDA and vLLM) and `network` (downloads the model on first use), so CI
skips it. On Colab, after `pip install "lexroute[gpu] @ git+...@<tag>"`:

    LEXROUTE_GPU_MODEL=gemma-4-31b pytest -m gpu tests/integration/test_vllm_gpu.py
"""

import os
from pathlib import Path

import pytest

from lexroute.config import load_config
from lexroute.generate import make_generator

pytestmark = [pytest.mark.gpu, pytest.mark.network]
CONFIGS = Path(__file__).resolve().parents[2] / "configs"
CONTEXT = "[CC-9001] (statute, unverified) FAKE TEXT, NOT LAW: a FAKE tenant may stay 30 FAKE days."


def test_one_real_answer_follows_the_contract():
    pytest.importorskip("vllm")
    c = load_config(CONFIGS / "c2.yaml").config
    model = os.environ.get("LEXROUTE_GPU_MODEL", "gemma-4-31b")
    c = c.model_copy(update={"generator": c.generator.model_copy(update={"model": model})})
    g = make_generator(c, backend="vllm")
    a = g.answer("FAKE: How many days may the tenant stay?", "EN", CONTEXT, abstained=False)
    assert a.call.provider == "vllm" and a.call.tokens_out > 0
    assert a.call.finish_reason in ("stop", "length")
    assert a.text.strip()
