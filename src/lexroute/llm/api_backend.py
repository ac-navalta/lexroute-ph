"""The hosted API backend (Build specs: configs/models.yaml; CONVENTIONS: Models).

Calls a provider's official OpenAI-compatible chat endpoint (`base_url` + `/chat/completions`)
with the model ID in `api_model`, both copied from the provider's page into
`configs/models.yaml`. The key comes from the environment variable named by `key_env`
(read from `.env`), never from git. Every response records the provider (the endpoint's
host) and the thinking tokens. A reply cut off at `max_output_tokens` (`finish_reason`
`length`) stops the run instead of being used.

The HTTP call itself is a `Transport` function, so tests pass a fake one and nothing in CI
touches the network. Transient failures (a network error, HTTP 429 or 5xx) are retried with
backoff; anything else stops with the provider's message, never the key.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from lexroute.llm.base import LLMBackend, LLMError, LLMResponse
from lexroute.llm.families import ModelEntry

# (url, headers, body, timeout seconds) -> (HTTP status, response body). Raises OSError on a
# network failure.
Transport = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]

TRANSIENT = frozenset({429, 500, 502, 503, 504})
BACKOFF_S = (2.0, 4.0, 8.0)
TIMEOUT_S = 300.0
ERROR_LIMIT = 2000  # most characters of a provider's error message to show
_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)
_FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.DOTALL)


def urllib_transport(
    url: str, headers: dict[str, str], body: bytes, timeout: float
) -> tuple[int, bytes]:  # pragma: no cover - live network; tests use a fake transport
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def read_dotenv(path: str | Path = ".env", environ: dict[str, str] | None = None) -> list[str]:
    """Set `NAME=value` lines from .env into the environment, never overriding a set variable.

    Returns the names it set. Blank lines and `#` comments are skipped; quotes are removed.
    """
    env = os.environ if environ is None else environ
    p = Path(path)
    if not p.is_file():
        return []
    names = []
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = (x.strip() for x in line.split("=", 1))
        value = value.strip("'\"")
        if name and value and name not in env:
            env[name] = value
            names.append(name)
    return names


def error_text(body: bytes, limit: int = ERROR_LIMIT) -> str:
    """The provider's error message in full: `error.message` (or a plain-string `error`) from
    a JSON body, otherwise the raw body. Only a body longer than `limit` is cut, marked `…`."""
    raw = body.decode("utf-8", "replace").strip()
    text = raw
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, dict) and isinstance(err.get("message"), str):
            text = err["message"]
        elif isinstance(err, str):
            text = err
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def clean_reply(text: str) -> str:
    """The visible reply: drop any `<think>` block and one surrounding ```json fence."""
    text = _THINK.sub("", text).strip()
    m = _FENCE.match(text)
    return m.group(1).strip() if m else text


@dataclass
class ApiBackend(LLMBackend):
    entry: ModelEntry | None = None
    api_key: str = field(default="", repr=False)
    transport: Transport = urllib_transport
    sleep: Callable[[float], None] = time.sleep
    timeout_s: float = TIMEOUT_S

    def __post_init__(self) -> None:
        if self.entry is None:
            raise LLMError("ApiBackend needs a models.yaml entry")
        self.model = self.entry.key
        self.max_output_tokens = self.entry.max_output_tokens

    @property
    def provider(self) -> str:
        return urlparse(self.entry.base_url or "").hostname or "unknown"

    def request_body(self, prompt: str) -> dict:
        body = {
            "model": self.entry.api_model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": self.max_output_tokens,
        }
        body.update(self.entry.request_extra or {})
        return body

    def _post(self, payload: bytes) -> tuple[bytes, int]:
        url = self.entry.base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        problem = ""
        for attempt in range(len(BACKOFF_S) + 1):
            start = time.perf_counter()
            try:
                status, body = self.transport(url, headers, payload, self.timeout_s)
            except OSError as e:
                status, body, problem = 0, b"", f"network error: {e}"
            ms = int((time.perf_counter() - start) * 1000)
            if 200 <= status < 300:
                return body, ms
            if status and status not in TRANSIENT:
                raise LLMError(f"{self.model} ({self.provider}): HTTP {status}: {error_text(body)}")
            problem = problem if not status else f"HTTP {status}"
            if attempt < len(BACKOFF_S):
                self.sleep(BACKOFF_S[attempt])
        raise LLMError(f"{self.model} ({self.provider}): gave up after retries ({problem})")

    def _generate(self, prompt_name: str, prompt: str) -> LLMResponse:
        raw, ms = self._post(json.dumps(self.request_body(prompt)).encode("utf-8"))
        try:
            data = json.loads(raw)
            msg = data["choices"][0]["message"]
            text = msg.get("content") or ""
            usage = data.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise LLMError(f"{self.model} ({self.provider}): unexpected reply shape ({e})") from e
        provider = self._served_by(data)
        details = usage.get("completion_tokens_details") or {}
        thinking = int(details.get("reasoning_tokens") or usage.get("reasoning_tokens") or 0)
        completion = int(usage.get("completion_tokens") or 0)
        if data["choices"][0].get("finish_reason") == "length":
            raise LLMError(
                f"{self.model} ({provider}): the reply was cut off at the "
                f"{self.max_output_tokens:,}-token limit (finish_reason length; tokens in "
                f"{int(usage.get('prompt_tokens') or 0):,}, out {max(completion - thinking, 0):,}, "
                f"thinking {thinking:,}); stopping so no cut-off reply enters the data"
            )
        return LLMResponse(
            text=clean_reply(text),
            model=self.model,
            tokens_in=int(usage.get("prompt_tokens") or 0),
            # OpenAI-style usage counts thinking inside completion_tokens; keep them apart.
            tokens_out=max(completion - thinking, 0),
            tokens_thinking=thinking,
            latency_ms=ms,
            provider=provider,
        )

    def _served_by(self, data: dict) -> str:
        """The host, plus the provider a router reports (`openrouter.ai/MiniMax`). With
        `served_by` set, a reply from any other provider, or one naming none, stops the run."""
        reported = data.get("provider") if isinstance(data.get("provider"), str) else None
        want = self.entry.served_by
        if want is not None:

            def norm(x: str) -> str:
                return "".join(ch for ch in x.casefold() if ch.isalnum())

            if reported is None or norm(reported) != norm(want):
                raise LLMError(
                    f"{self.model} ({self.provider}): the reply was served by "
                    f"{reported or 'an unnamed provider'}, not {want}; stopping so no other "
                    "host's output enters the data"
                )
        return f"{self.provider}/{reported}" if reported else self.provider


def make_api_backend(
    entry: ModelEntry,
    environ: Mapping[str, str] | None = None,
    transport: Transport | None = None,
    sleep: Callable[[float], None] | None = None,
) -> ApiBackend:
    """Build the backend for a hosted model, refusing anything not yet confirmed."""
    env = os.environ if environ is None else environ
    if not entry.hosted:
        raise LLMError(f"{entry.key} is not a hosted model")
    missing = [f for f in ("api_model", "base_url", "key_env") if not getattr(entry, f)]
    if missing:
        raise LLMError(
            f"configs/models.yaml: {entry.key} has no {' or '.join(missing)} yet; copy them "
            "from the provider's API documentation first (run sheet RS-05, step 1)"
        )
    key = env.get(entry.key_env, "")
    if not key:
        raise LLMError(f"{entry.key_env} is not set; put the key in .env (see .env.example)")
    kwargs = {"entry": entry, "api_key": key}
    if transport is not None:
        kwargs["transport"] = transport
    if sleep is not None:
        kwargs["sleep"] = sleep
    return ApiBackend(**kwargs)
