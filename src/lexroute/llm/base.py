"""The one LLM interface, and the JSON reply contract (Build specs: Prompt templates).

Prompts that feed code ask for JSON only. `call_json` rejects any reply that holds no
valid JSON object (or fails the caller's check) and retries, at most twice. A retry is
marked on the backend (`attempt`), so a backend that decodes greedily can sample instead of
repeating the reply that just failed.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

# Prompt names in Build specs, without their version suffix.
PROMPT_NAMES: tuple[str, ...] = (
    "qgen_a",
    "qgen_oos",
    "qgen_b_en",
    "qgen_b_fil",
    "check",
    "rewrite",
    "hyde",
    "decompose",
    "answer",
    "answer_closed",
    "judge",
    "support",
)
# The answer prompts return prose; every other prompt returns JSON only.
TEXT_PROMPTS: frozenset[str] = frozenset({"answer", "answer_closed"})
JSON_PROMPTS: tuple[str, ...] = tuple(n for n in PROMPT_NAMES if n not in TEXT_PROMPTS)
_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)
_FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.DOTALL)
SNIPPET = 80  # characters of a failed reply shown in the error (Build specs: Route mechanics)


def clean_reply(text: str) -> str:
    """The visible reply: drop any `<think>` block and one surrounding ```json fence."""
    text = _THINK.sub("", text).strip()
    m = _FENCE.match(text)
    return m.group(1).strip() if m else text


def read_json(text: str) -> Any:
    """The JSON object a reply holds (Build specs: Route mechanics, reading a reply as JSON).

    The whole reply when it is JSON (after `clean_reply`); otherwise the first complete JSON
    object in it, so a sentence before the object, a note after it, or a code fence that does
    not wrap the whole reply no longer makes a usable reply fail. Raises
    `json.JSONDecodeError` when the reply holds no JSON object."""
    cleaned = clean_reply(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as whole:
        decoder = json.JSONDecoder()
        start = cleaned.find("{")
        while start >= 0:
            try:
                return decoder.raw_decode(cleaned, start)[0]
            except json.JSONDecodeError:
                start = cleaned.find("{", start + 1)
        raise whole


MAX_JSON_RETRIES = 2
_VERSION = re.compile(r"_v\d+$")


_SYSTEM, _USER = "SYSTEM:\n", "\nUSER:\n"


def to_messages(prompt: str) -> list[dict[str, str]]:
    """Chat messages for a filled prompt (Build specs: Answer contract, Messages): a prompt
    that starts `SYSTEM:` and has a `USER:` section becomes a system and a user message (each
    trimmed); any other prompt is one user message."""
    if prompt.startswith(_SYSTEM) and _USER in prompt:
        system, user = prompt[len(_SYSTEM) :].split(_USER, 1)
        return [
            {"role": "system", "content": system.strip()},
            {"role": "user", "content": user.strip()},
        ]
    return [{"role": "user", "content": prompt}]


class LLMError(RuntimeError):
    """An LLM call failed, or never produced a valid reply."""


def prompt_key(prompt_name: str) -> str:
    """`rewrite_v1`, `rewrite_v1.txt` or `prompts/rewrite_v1.txt` -> `rewrite`."""
    stem = prompt_name.rsplit("/", 1)[-1].removesuffix(".txt")
    key = _VERSION.sub("", stem)
    if key not in PROMPT_NAMES:
        raise KeyError(f"unknown prompt name '{prompt_name}' (known: {', '.join(PROMPT_NAMES)})")
    return key


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    tokens_thinking: int = 0
    provider: str = "stub"  # `vllm`, `stub`, or the API host (logged on every call)
    finish_reason: str = "stop"  # `stop`, or `length` when cut off at max_output_tokens


@dataclass
class LLMBackend(ABC):
    """Generate text for a filled prompt. Temperature and length come from the config."""

    model: str = "unknown"
    temperature: float = 0.0
    max_output_tokens: int = 700
    # Thinking for the next call (generator.thinking for answers, aux_thinking for the
    # rewrite, HyDE and decompose calls); the caller sets it. Backends that can't switch
    # thinking per call ignore it (the stub; the writers' API calls take it from models.yaml).
    thinking: bool = False
    # A sampling seed for the next call (decoding: model_card); None with greedy decoding.
    seed: int | None = None
    # Which try of a JSON prompt the next call is: 0 the first, 1 and 2 the retries
    # (`call_json` sets it). A retry must be able to differ from the reply that failed, so a
    # backend that decodes greedily samples on a retry, seeded from `retry_seed` (the caller
    # sets one per question). Backends that already sample ignore both (the writers' API).
    attempt: int = 0
    retry_seed: int | None = None
    calls: list[LLMResponse] = field(default_factory=list, repr=False)

    @abstractmethod
    def _generate(self, prompt_name: str, prompt: str) -> LLMResponse: ...

    def complete(self, prompt_name: str, prompt: str) -> LLMResponse:
        prompt_key(prompt_name)  # reject unknown prompt names early
        resp = self._generate(prompt_name, prompt)
        self.calls.append(resp)
        return resp

    def complete_batch(
        self, prompt_name: str, prompts: list[str], seeds: list[int | None]
    ) -> list[LLMResponse]:
        """Several prompts of one kind, each with its own sampling seed (the judge's
        batches). This default calls them one by one; the vLLM backend sends one batch."""
        if len(prompts) != len(seeds):
            raise ValueError("one seed per prompt")
        out = []
        for prompt, seed in zip(prompts, seeds, strict=True):
            self.seed = seed
            out.append(self.complete(prompt_name, prompt))
        return out


def call_json(
    backend: LLMBackend,
    prompt_name: str,
    prompt: str,
    check: Callable[[Any], bool] | None = None,
    max_retries: int = MAX_JSON_RETRIES,
) -> tuple[Any, list[LLMResponse]]:
    """Call a JSON prompt; retry invalid replies at most `max_retries` times.

    Returns the parsed JSON and every response (for the run log's `llm_calls`).
    """
    responses: list[LLMResponse] = []
    problem = ""
    try:
        for attempt in range(1 + max_retries):
            backend.attempt = attempt
            resp = backend.complete(prompt_name, prompt)
            responses.append(resp)
            try:
                data = read_json(resp.text)
            except json.JSONDecodeError as e:
                problem = f"invalid JSON: {e}"
                continue
            if check is not None and not check(data):
                problem = "JSON has the wrong shape"
                continue
            return data, responses
    finally:
        backend.attempt = 0  # the next call (the answer) is a first try again
    start = responses[-1].text[:SNIPPET] if responses else ""
    raise LLMError(
        f"{prompt_name}: no valid reply after {len(responses)} tries ({problem}); "
        f"reply starts {start!r}"
    )
