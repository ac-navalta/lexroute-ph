"""The two question writers: one backend per writer, and every call logged (P2.2-P2.4).

Each seed's Stage A and B calls go to its own writer (`spec.writer`); its LLM checks go to the
other writer, and with `--checker all` to both. Before any call, the role-family rule is
checked against the whole of `configs/models.yaml` (llm/families.py).

Every call is appended to `data/qgen_calls_vN.jsonl` with its prompt and reply (failed tries
too), and counted in the seed's `provenance.calls`. A reply that isn't valid JSON of the right
shape is retried, at most twice (Build specs: Prompt templates). A backend error (a refused
key, a provider that gave up) stops the whole command, so a broken key doesn't burn through
the seeds.
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lexroute import io
from lexroute.llm.base import MAX_JSON_RETRIES, LLMBackend, LLMError
from lexroute.llm.families import ModelEntry, check_job, load_models
from lexroute.questions import now
from lexroute.schemas import CallLogLine, GenCall, Seed


class StopRun(RuntimeError):
    """A backend failed in a way that retrying the next seed would not fix."""


def make_backends(
    keys: list[str], backend: str, models: dict[str, ModelEntry] | None = None
) -> dict[str, LLMBackend]:
    """One backend per writer key, after the family check. `backend` is `api` or `stub`."""
    models = load_models() if models is None else models
    entries = check_job("writing", keys, models)
    if backend == "stub":
        from lexroute.llm.stub import StubBackend

        return {k: StubBackend(model=k) for k in keys}
    from lexroute.llm.api_backend import make_api_backend, read_dotenv

    read_dotenv()
    try:
        return {k: make_api_backend(entries[k], os.environ) for k in keys}
    except LLMError as e:
        raise StopRun(str(e)) from None


def other_writer(writer: str, writers: list[str]) -> str:
    others = [w for w in writers if w != writer]
    if len(others) != 1:
        raise ValueError(f"need exactly two writers, got {writers}")
    return others[0]


@dataclass
class Usage:
    calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_thinking: int = 0

    def add(self, line: CallLogLine) -> None:
        self.calls += 1
        self.tokens_in += line.tokens_in
        self.tokens_out += line.tokens_out
        self.tokens_thinking += line.tokens_thinking


@dataclass
class CallLog:
    path: Path
    usage: dict[str, Usage] = field(default_factory=dict)

    def write(self, line: CallLogLine) -> None:
        io.append_jsonl(self.path, line)
        self.usage.setdefault(line.model, Usage()).add(line)

    def usage_lines(self) -> list[str]:
        return [
            f"  {model}: {u.calls} calls; tokens in {u.tokens_in:,}, out {u.tokens_out:,}, "
            f"thinking {u.tokens_thinking:,}"
            for model, u in sorted(self.usage.items())
        ]


def json_call(
    log: CallLog,
    backend: LLMBackend,
    seed: Seed,
    step: str,
    prompt_version: str,
    prompt: str,
    check: Callable[[Any], str | None],
) -> tuple[Any | None, str | None]:
    """Call a JSON prompt with retries; `check` returns a problem or None.

    Returns (data, None) on success or (None, the last problem) after the last try. Every
    call is logged, and counted in `seed.provenance.calls`.
    """
    problem = None
    try_n = seed.provenance.try_
    for _ in range(1 + MAX_JSON_RETRIES):
        at = now()
        try:
            r = backend.complete(prompt_version, prompt)
        except LLMError as e:
            log.write(
                CallLogLine(
                    at=at,
                    seed_id=seed.seed_id,
                    step=step,
                    model=backend.model,
                    provider=getattr(backend, "provider", "unknown"),
                    prompt_version=prompt_version,
                    try_=try_n,
                    prompt=prompt,
                    error=str(e),
                )
            )
            raise StopRun(f"{seed.seed_id} {step}: {e}") from None
        try:
            data = json.loads(r.text)
            problem = check(data)
        except json.JSONDecodeError as e:
            data, problem = None, f"invalid JSON: {e}"
        line = CallLogLine(
            at=at,
            seed_id=seed.seed_id,
            step=step,
            model=r.model,
            provider=r.provider,
            prompt_version=prompt_version,
            try_=try_n,
            prompt=prompt,
            reply=r.text,
            tokens_in=r.tokens_in,
            tokens_out=r.tokens_out,
            tokens_thinking=r.tokens_thinking,
            latency_ms=r.latency_ms,
            error=problem,
        )
        log.write(line)
        seed.provenance.calls.append(
            GenCall(
                at=at,
                step=step,
                model=r.model,
                provider=r.provider,
                prompt_version=prompt_version,
                try_=try_n,
                tokens_in=r.tokens_in,
                tokens_out=r.tokens_out,
                tokens_thinking=r.tokens_thinking,
            )
        )
        if problem is None:
            return data, None
    return None, problem


def stage_done(seed: Seed, step: str) -> bool:
    """Whether `step` has a successful call logged for the seed's current try."""
    return any(c.step == step and c.try_ == seed.provenance.try_ for c in seed.provenance.calls)


def current_try(seed: Seed) -> int:
    """The try a regeneration belongs to: one more than the tries already checked."""
    if seed.checks.status == "REGENERATE":
        return len(seed.checks.by_try) + 1
    return seed.provenance.try_


@dataclass
class RunResult:
    done: int = 0
    failed: list[tuple[str, str]] = field(default_factory=list)
    left: int = 0
    stopped: str | None = None


def drive(
    version: str,
    seeds: list[Seed],
    todo: list[Seed],
    work: Callable[[Seed], str | None],
    limit: int | None,
    save: Callable[[str, list[Seed]], object],
) -> RunResult:
    """Run `work` on each seed in `todo` (at most `limit`), saving after every seed."""
    res = RunResult()
    batch = todo if limit is None else todo[:limit]
    res.left = len(todo) - len(batch)
    for n, seed in enumerate(batch, 1):
        # One line when a seed starts and one after it is saved, so a long run never looks idle.
        # Flushed at once, so the line shows even when output goes to a pipe or a log.
        tag = f"[{n}/{len(batch)}] {seed.seed_id} ({seed.spec.writer})"
        print(f"{tag} working ...", flush=True)
        start = time.monotonic()
        try:
            problem = work(seed)
        except StopRun as e:
            print(f"{tag} stopped after {time.monotonic() - start:.0f} s", flush=True)
            save(version, seeds)
            res.stopped = str(e)
            res.left += len(batch) - res.done - len(res.failed)
            return res
        took = f"{time.monotonic() - start:.0f} s"
        if problem is None:
            res.done += 1
        else:
            res.failed.append((seed.seed_id, problem))
        save(version, seeds)
        if problem is None:
            print(f"{tag} done in {took}; saved", flush=True)
        else:
            print(f"{tag} FAILED in {took}: {problem}", flush=True)
    return res


def corpus_version_of(seeds: list[Seed]) -> str:
    """D8: the corpus every seed was planned on; refuses a mix or a missing value."""
    versions = {s.provenance.corpus_version for s in seeds}
    if len(versions) != 1 or None in versions:
        raise ValueError(
            f"the seeds name corpus versions {sorted(map(str, versions))}; "
            "expected exactly one (set by `questions plan --corpus`)"
        )
    return versions.pop()
