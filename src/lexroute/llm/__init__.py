"""Every LLM call goes through this package (CLAUDE.md hard rule 3).

One interface (`base.LLMBackend`), three backends: vLLM for the open answering models on
Colab (`vllm_backend.py`), the hosted API (`api_backend.py`, the question writers), and a stub
for tests (`stub.py`).
"""

from lexroute.llm.base import (
    LLMBackend,
    LLMError,
    LLMResponse,
    call_json,
    prompt_key,
    read_json,
    to_messages,
)

__all__ = [
    "LLMBackend",
    "LLMError",
    "LLMResponse",
    "call_json",
    "get_backend",
    "prompt_key",
    "read_json",
    "to_messages",
]


def get_backend(name: str, **kwargs) -> LLMBackend:
    """Build the backend named in `generator.backend`.

    `stub` takes StubBackend's fields; `vllm` takes VllmBackend's (`entry`, `revision`,
    `decoding`, ...); `api` takes `entry` (a hosted models.yaml entry) and reads its key.
    """
    if name == "stub":
        from lexroute.llm.stub import StubBackend

        return StubBackend(**kwargs)
    if name == "vllm":
        from lexroute.llm.vllm_backend import VllmBackend

        return VllmBackend(**kwargs)
    if name == "api":
        from lexroute.llm.api_backend import make_api_backend

        return make_api_backend(kwargs.pop("entry"), **kwargs)
    raise ValueError(f"unknown llm backend '{name}' (vllm, api or stub)")
