"""The vLLM backend for the open answering models on Colab (Build specs: Answer contract,
configs/models.yaml; P3.6).

* The model loads once, when the backend is built (once per `run` command), from its
  `hf_id` at the config's `revision` (main until pinned at P4.6), with the same engine
  limits on every GPU (`engine_args`).
* One prompt per call, so each call's latency is its own; except `complete_batch` (the
  judge, Build specs: Judge scoring at M0), where each call's latency is the batch's wall
  time divided by its size.
* `greedy` decoding is temperature 0; `model_card` uses the entry's `sampling` values with the
  per-call `seed`. A retry of a JSON prompt (`attempt` above 0) samples in either mode, so it
  can differ from the reply that failed. `thinking` is passed to the chat template as
  `enable_thinking`, which templates without that switch ignore.
* A reply cut off at `max_output_tokens` is returned with `finish_reason: length`; the caller
  decides (answers keep it). A `<think>` block, if any, is cut from the text and its tokens
  counted as `tokens_thinking`.

vLLM is imported only when a backend is built, so CI (no GPU, no vLLM) never imports it;
its tests use a stand-in module, and the real-model test is marked `gpu`.
"""

from __future__ import annotations

import importlib
import time
from dataclasses import dataclass, field
from typing import Any

from lexroute.llm.base import LLMBackend, LLMError, LLMResponse, to_messages
from lexroute.llm.families import ModelEntry

MAX_MODEL_LEN = 8_192  # Build specs: Every tunable number, vLLM context length (16,384 until P3.9)
GPU_MEMORY_UTILIZATION = 0.90
# Set here, not left to vLLM, which picks them from the GPU's memory: 256 / 8,192 on an A100,
# 1,024 / 16,384 on a G4, where SEA-LION and Qwen (hybrid models) then stop at load with
# `max_num_seqs (1024) exceeds available Mamba cache blocks (616)`. These are the A100 values,
# so every model starts with the same settings on either GPU (Build specs: Every tunable
# number, vLLM engine limits; decided 2026-11-19).
MAX_NUM_SEQS = 256
MAX_NUM_BATCHED_TOKENS = 8_192
# A retry of a JSON prompt samples at temperature 1: the model's own probabilities, with no
# sharpening or flattening chosen by us (Build specs: Route mechanics, retries).
RETRY_TEMPERATURE = 1.0
_THINK_END = "</think>"


def _vllm():
    try:
        return importlib.import_module("vllm")
    except ImportError as e:  # pragma: no cover - CI has a stand-in or nothing
        raise LLMError(
            "vLLM is not installed; on Colab install the package with the `gpu` extra "
            '(pip install "lexroute[gpu] @ git+…")'
        ) from e


@dataclass
class VllmBackend(LLMBackend):
    entry: ModelEntry | None = None
    revision: str | None = None
    decoding: str = "greedy"  # greedy | model_card
    engine_seed: int = 2026
    max_model_len: int = MAX_MODEL_LEN
    max_num_seqs: int = MAX_NUM_SEQS
    max_num_batched_tokens: int = MAX_NUM_BATCHED_TOKENS
    engine: Any = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.entry is None or not self.entry.hf_id:
            raise LLMError("the vLLM backend needs a models.yaml entry with an hf_id")
        if self.decoding not in ("greedy", "model_card"):
            raise LLMError(f"unknown decoding '{self.decoding}' (greedy or model_card)")
        if self.decoding == "model_card" and not self.entry.sampling:
            raise LLMError(
                f"{self.entry.key} has no `sampling` in configs/models.yaml; copy the model "
                "card's sampling values first, or use decoding: greedy"
            )
        self.model = self.entry.key
        self._vllm = _vllm()
        if self.engine is None:  # pragma: no cover - loads a real model (gpu test)
            self.engine = self._vllm.LLM(**self.engine_args())

    def engine_args(self) -> dict[str, Any]:
        """Everything the engine is built with; nothing GPU-dependent is left to vLLM."""
        return {
            "model": self.entry.hf_id,  # type: ignore[union-attr]
            "revision": self.revision,
            "seed": self.engine_seed,
            "max_model_len": self.max_model_len,
            "max_num_seqs": self.max_num_seqs,
            "max_num_batched_tokens": self.max_num_batched_tokens,
            "gpu_memory_utilization": GPU_MEMORY_UTILIZATION,
        }

    def sampling_params(self) -> Any:
        card = dict(self.entry.sampling or {})  # type: ignore[union-attr]
        if self.attempt > 0:
            # A retry: greedy decoding (or the same seed) would repeat the reply that just
            # failed, so it samples, with the model card's values when they are known, and a
            # seed that is fixed for this question and try, so a rerun retries the same way.
            kw: dict[str, Any] = card or {"temperature": RETRY_TEMPERATURE}
            base = self.seed if self.seed is not None else self.retry_seed
            kw["seed"] = (self.engine_seed if base is None else base) + self.attempt
        elif self.decoding == "greedy":
            kw = {"temperature": 0.0}
        else:
            kw = card
            kw["seed"] = self.seed
        return self._vllm.SamplingParams(max_tokens=self.max_output_tokens, **kw)

    def _count(self, text: str) -> int:
        return len(self.engine.get_tokenizer().encode(text, add_special_tokens=False))

    def template_kwargs(self) -> dict[str, Any]:
        """`enable_thinking`, plus the entry's model-card switches (none for answering)."""
        return {"enable_thinking": self.thinking, **(self.entry.template_kwargs or {})}  # type: ignore[union-attr]

    def _generate(self, prompt_name: str, prompt: str) -> LLMResponse:
        start = time.perf_counter()
        out = self.engine.chat(
            to_messages(prompt),
            sampling_params=self.sampling_params(),
            chat_template_kwargs=self.template_kwargs(),
            use_tqdm=False,
        )[0]
        ms = int((time.perf_counter() - start) * 1000)
        return self._response(out, ms)

    def complete_batch(
        self, prompt_name: str, prompts: list[str], seeds: list[int | None]
    ) -> list[LLMResponse]:
        """One engine call for the whole batch, each prompt with its own seed."""
        if len(prompts) != len(seeds):
            raise ValueError("one seed per prompt")
        if not prompts:
            return []
        params = []
        for seed in seeds:
            self.seed = seed
            params.append(self.sampling_params())
        start = time.perf_counter()
        outs = self.engine.chat(
            [to_messages(p) for p in prompts],
            sampling_params=params,
            chat_template_kwargs=self.template_kwargs(),
            use_tqdm=False,
        )
        ms = int((time.perf_counter() - start) * 1000) // len(prompts)
        resps = [self._response(o, ms) for o in outs]
        self.calls.extend(resps)
        return resps

    def _response(self, out: Any, ms: int) -> LLMResponse:
        gen = out.outputs[0]
        text, thinking = gen.text, 0
        if _THINK_END in text:
            think, text = text.split(_THINK_END, 1)
            thinking = self._count(think + _THINK_END)
        tokens_out = len(gen.token_ids)
        return LLMResponse(
            text=text.strip(),
            model=self.model,
            tokens_in=len(out.prompt_token_ids),
            tokens_out=max(tokens_out - thinking, 0),
            tokens_thinking=thinking,
            latency_ms=ms,
            provider="vllm",
            finish_reason=gen.finish_reason or "stop",
        )

    def info(self) -> dict[str, Any]:
        """For the registry row: the vLLM version and the weights' revision as loaded."""
        revision = self.revision or "unpinned"
        try:  # the snapshot folder's name is the commit actually loaded
            from pathlib import Path

            from huggingface_hub import snapshot_download

            path = snapshot_download(
                self.entry.hf_id, revision=self.revision, local_files_only=True
            )  # type: ignore[union-attr]
            revision = Path(path).name
        except Exception:  # recorded when it can be found
            pass
        return {"vllm": getattr(self._vllm, "__version__", "unknown"), "revision": revision}
