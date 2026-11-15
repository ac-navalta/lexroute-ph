"""The generator wrapper: the answer contract, checkpointing and the run log (Build specs:
Answer contract, Run log line; Design: Generator; P3.6).

* `Generator` answers one question through `llm/`: it fills the config's answer prompt
  (`answer_v2.txt`, or C0's `answer_closed_v2.txt`; `v1` in P3.9) with the assembled context
  and the question, applies the `thinking` and `decoding` settings, ends the reply with the
  disclaimer in the question's language (`close_with_disclaimer`), and parses the citations.
  When the assembler abstains it returns the fixed reply in the question's language without
  calling the model.
* `make_generator` refuses a model that breaks the role-family rule before anything loads.
* `RunLog` is the checkpoint: one line per question, appended and flushed to disk as soon as
  the question is done, so a killed run resumes with nothing missing or duplicated.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from lexroute.config import Config
from lexroute.eval.citations import parse_citations
from lexroute.llm import LLMBackend, get_backend
from lexroute.llm.families import ModelEntry, check_job
from lexroute.questions import fill, load_prompt
from lexroute.routes import prompt_name
from lexroute.schemas import Lang, LlmCall, RunLogLine

# Build specs: Answer contract, the fixed abstention replies (the Filipino one is proposed).
ABSTAIN_REPLY: dict[str, str] = {
    "EN": (
        "INSUFFICIENT: The sources available do not cover this question, so it is not "
        "answered here. This is legal information, not legal advice."
    ),
    "FIL": (
        "INSUFFICIENT: Hindi sakop ng mga sangguniang hawak ko ang tanong na ito, kaya hindi "
        "ko ito masasagot dito. Ito ay impormasyong legal, hindi legal na payo."
    ),
}


# Build specs: Answer contract v2, the closing line is the generator's (2026-11-14).
DISCLAIMER: dict[str, str] = {
    "EN": "This is legal information, not legal advice.",
    "FIL": "Ito ay impormasyong legal, hindi legal na payo.",
}
_QUOTES = "\"'\u201c\u201d\u2018\u2019"
_BEFORE = rf"(?P<pre>[\s*_{_QUOTES}\u2014\u2013>(-]*)"  # what may open the line: no ")"
_AFTER = rf"[\s*_{_QUOTES})]*[.!]?[\s*_{_QUOTES})]*"
_LINES = (
    r"this is legal information,? not legal advice",
    r"ito ay impormasyong legal,? hindi legal na payo",
)
_CLOSING = re.compile(rf"{_BEFORE}(?:{'|'.join(_LINES)}){_AFTER}\Z", re.IGNORECASE)


def close_with_disclaimer(text: str, lang: Lang) -> str:
    """Remove the reply's own closing disclaimer(s), in either language, when each is a
    sentence of its own, and end the reply with the disclaimer in the question's language
    after a blank line."""
    body = text.rstrip()
    while (m := _CLOSING.search(body)) is not None and _own_sentence(body, m):
        body = body[: m.start()].rstrip()
    return f"{body}\n\n{DISCLAIMER[lang]}" if body else DISCLAIMER[lang]


def _own_sentence(body: str, m: re.Match[str]) -> bool:
    """Whether the matched disclaimer is a sentence of its own: it opens the reply or a line,
    or follows something that ends a sentence (a full stop, a closing bracket of a citation,
    a quote). When a word or a comma comes straight before it ("Tandaan na ito ay
    impormasyong legal, ..."), it is part of the model's own sentence and stays, so cutting
    it never leaves half a sentence behind."""
    before = body[: m.start()]
    if not before or "\n" in m.group("pre"):
        return True
    return not (before[-1].isalnum() or before[-1] in ",;")


def question_seed(seed: int, question_id: str) -> int:
    """The per-question sampling seed: the first 8 hex digits of SHA-256(`seed:question_id`)."""
    return int(hashlib.sha256(f"{seed}:{question_id}".encode()).hexdigest()[:8], 16)


@dataclass(frozen=True)
class Answer:
    text: str
    citations: list[str]
    call: LlmCall | None  # None when the assembler abstained (no model call)


class Generator:
    def __init__(self, backend: LLMBackend, cfg: Config, entry: ModelEntry | None = None):
        self.backend = backend
        self.cfg = cfg
        self.entry = entry  # the model's configs/models.yaml entry (the run manifest records it)
        self.prompt = prompt_name(cfg.prompts.answer)
        self.template = load_prompt(self.prompt)

    @property
    def model(self) -> str:
        return self.backend.model

    @property
    def aux_thinking(self) -> bool:
        return self.cfg.generator.aux_thinking

    def start_question(self, question_id: str) -> None:
        """Set the sampling seed every call for this question uses (decoding: model_card),
        and the seed a helper call's retries sample from (either decoding)."""
        g = self.cfg.generator
        seed = question_seed(self.cfg.seed, question_id)
        self.backend.seed = seed if g.decoding == "model_card" else None
        self.backend.retry_seed = seed  # a helper call's retries sample from this seed

    def answer(self, question: str, lang: Lang, context: str | None, *, abstained: bool) -> Answer:
        if abstained:
            return Answer(ABSTAIN_REPLY[lang], [], None)
        values = {"question": question}
        if "{context}" in self.template:
            values["context"] = context or ""
        self.backend.thinking = self.cfg.generator.thinking
        resp = self.backend.complete(self.prompt, fill(self.template, **values))
        call = LlmCall(
            purpose="answer",
            model=resp.model,
            provider=resp.provider,
            prompt_version=self.prompt,
            tokens_in=resp.tokens_in,
            tokens_out=resp.tokens_out,
            tokens_thinking=resp.tokens_thinking,
            latency_ms=resp.latency_ms,
            finish_reason=resp.finish_reason,
        )
        text = close_with_disclaimer(resp.text, lang)
        return Answer(text, [c for c, _ in parse_citations(text)], call)


def make_generator(
    cfg: Config,
    *,
    backend: str | None = None,
    models: Mapping[str, ModelEntry] | None = None,
    engine: object | None = None,
) -> Generator:
    """The run's generator: `cfg.generator.model` (set by `run --model`), checked against the
    role-family rule before any model loads. `backend` overrides `generator.backend` (CI and
    rehearsals use `stub`); `engine` is for tests of the vLLM backend."""
    g = cfg.generator
    entry = check_job("answering", [g.model], dict(models) if models is not None else None)[g.model]
    name = backend or g.backend
    if name == "stub":
        llm = get_backend("stub", model=g.model, max_output_tokens=g.max_output_tokens)
    elif name == "vllm":
        llm = get_backend(
            "vllm",
            entry=entry,
            revision=g.revision,
            decoding=g.decoding,
            engine_seed=cfg.seed,
            max_output_tokens=g.max_output_tokens,
            engine=engine,
        )
    else:
        llm = get_backend("api", entry=entry)
        llm.max_output_tokens = g.max_output_tokens
    return Generator(llm, cfg, entry)


# The run log: checkpoint and resume ------------------------------------------------------


class RunLog:
    """`runs/<run_id>.jsonl`, append-only. A line is written whole and flushed to disk before
    the next question starts. On resume, a last line cut short by a kill (no newline at the
    end) was never a record and is removed; every complete line is kept as it is."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def repair(self) -> int:
        """Remove a torn last line; return how many bytes were removed (0 if none)."""
        if not self.path.exists():
            return 0
        data = self.path.read_bytes()
        if not data or data.endswith(b"\n"):
            return 0
        keep = data.rfind(b"\n") + 1
        with open(self.path, "r+b") as f:
            f.truncate(keep)
        return len(data) - keep

    def lines(self) -> list[RunLogLine]:
        if not self.path.exists():
            return []
        out = []
        with open(self.path, encoding="utf-8") as f:
            for n, raw in enumerate(f, start=1):
                try:
                    out.append(RunLogLine.model_validate_json(raw))
                except ValueError as e:
                    raise ValueError(f"{self.path}, line {n}: not a run-log line ({e})") from e
        return out

    def done(self) -> set[str]:
        """Question IDs whose latest line has no error: these are never run again."""
        latest: dict[str, RunLogLine] = {}
        for line in self.lines():
            latest[line.question_id] = line
        return {q for q, line in latest.items() if line.error is None}

    def append(self, line: RunLogLine) -> None:
        text = json.dumps(line.model_dump(mode="json", by_alias=True), ensure_ascii=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
            f.flush()
            os.fsync(f.fileno())
