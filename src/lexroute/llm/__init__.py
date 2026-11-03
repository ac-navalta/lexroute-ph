"""Every LLM call goes through this package (CLAUDE.md hard rule 3).

One interface (`base.LLMBackend`), three backends: vLLM, API, and a stub for tests.
Only the stub is built so far; the others arrive in Session 5 (P3.6).
"""

from lexroute.llm.base import LLMBackend, LLMError, LLMResponse, call_json, prompt_key

__all__ = ["LLMBackend", "LLMError", "LLMResponse", "call_json", "get_backend", "prompt_key"]


def get_backend(name: str, **kwargs) -> LLMBackend:
    """Build the backend named in `generator.backend`."""
    if name == "stub":
        from lexroute.llm.stub import StubBackend

        return StubBackend(**kwargs)
    if name in ("vllm", "api"):
        raise NotImplementedError(f"llm backend '{name}': not implemented yet")
    raise ValueError(f"unknown llm backend '{name}' (vllm, api or stub)")
