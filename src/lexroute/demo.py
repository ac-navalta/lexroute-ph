"""The live demo (Build specs: Commands by runbook step, demo; decided 2026-11-14).

A person types a question and sees each stage as it happens: the language and complexity
features, the route the router chose and why, any generated search text, what the search
found, the context, the answer, whether its citations were in the context, and the cost.

It calls `Pipeline.answer`, the same code `lexroute run` uses, so the demo shows exactly what
the runs measured. The model and indexes load once. It writes nothing: no registry row, no
run log, no data file. It reads no questions file, so it cannot touch the sealed test split.
"""

from __future__ import annotations

import textwrap
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from lexroute.config import Config, load_config, require_runnable
from lexroute.features import QueryFeatures, detect_lang, query_features
from lexroute.generate import Generator, make_generator
from lexroute.llm import LLMError
from lexroute.llm.families import ModelEntry
from lexroute.pipeline import DATA, Data, Pipeline, QuestionResult, _overrides, load_data
from lexroute.routes import RouteError
from lexroute.schemas import StatuteUnit

DEFAULT_CONFIG = "configs/c5.yaml"
DEFAULT_OVERLAY = "configs/m0.yaml"
TOP = 5  # fused units shown on the Found line
SNIPPET = 50  # characters of each unit's text shown
WIDTH = 88  # the answer's wrap width
LABEL = 11  # the label column: "Question   "
PAD = " " * LABEL
STOP = {"", "quit", "exit"}
AID_NOTE = "(generated search text: a search aid only; the answer never sees it)"
LANG_NAME = {"en": "English", "fil": "Filipino"}


@dataclass
class _Condition:
    cfg: Config
    pipe: Pipeline


class Demo:
    """One model load, one or more conditions; `ask` answers one question under each."""

    def __init__(
        self,
        config_paths: Sequence[str] = (DEFAULT_CONFIG,),
        *,
        overlay: str | None = DEFAULT_OVERLAY,
        model: str | None = None,
        backend: str | None = None,
        data_dir: Path = DATA,
        models: dict[str, ModelEntry] | None = None,
        engine: object | None = None,
    ):
        loaded = [
            load_config(p, overlay=overlay, overrides=_overrides(model, backend)).config
            for p in config_paths
        ]
        for c in loaded:
            require_runnable(c)
            if c.generator != loaded[0].generator:
                raise ValueError(
                    f"{c.condition}: its generator settings differ from {loaded[0].condition}'s; "
                    "demo them in separate commands"
                )
        data_of: dict[tuple, Data] = {}
        for c in loaded:
            key = (c.corpus_version, c.index.bm25, c.index.dense, c.index.embedder)
            if c.retrieval.mode != "off" and key not in data_of:
                data_of[key] = load_data(c, data_dir)
        shared = make_generator(loaded[0], models=models, engine=engine)  # loads once
        self.conditions: list[_Condition] = []
        for c in loaded:
            key = (c.corpus_version, c.index.bm25, c.index.dense, c.index.embedder)
            data = None if c.retrieval.mode == "off" else data_of[key]
            self.conditions.append(_Condition(c, Pipeline(c, Generator(shared.backend, c), data)))
        self.model = shared.model
        self.n = 0

    def ready_line(self) -> str:
        names = ", ".join(str(c.cfg.condition) for c in self.conditions)
        corpus = next((c.cfg.corpus_version for c in self.conditions if c.pipe.data), "none")
        return (
            f"Ready: {names} with {self.model} on corpus {corpus}. "
            "Type a question, or an empty line to stop."
        )

    def ask(self, text: str) -> str:
        """Answer one question under each condition; return what the screen shows."""
        self.n += 1
        qid = f"demo-{self.n}"
        lang = "EN" if detect_lang(text) == "en" else "FIL"
        out = []
        for c in self.conditions:
            head = f"== {c.cfg.condition} · {self.model} "
            out.append(head.ljust(70, "="))
            try:
                result = c.pipe.answer(text, lang, qid)
            except (LLMError, RouteError, ValueError, KeyError) as e:
                out += [_line("Question", text), _line("failed", str(e))]
                continue
            out += render(result, c.pipe.data)
        return "\n".join(out)


# The screen ---------------------------------------------------------------------------------


def _line(label: str, text: str) -> str:
    return f"{label.ljust(LABEL - 1)} {text}"


def _plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else many or word + 's'}"


def language_line(q: QueryFeatures) -> str:
    conn = _plural(q.n_connectives, "connective")
    if q.connectives:
        conn += f" ({', '.join(q.connectives)})"
    qtype = f"type {q.qtype}" + (f" ({q.qtype_cue})" if q.qtype_cue else "")
    return (
        f"{LANG_NAME[q.lang]} · code-switch ratio {q.cs_ratio:.2f} · "
        f"{_plural(q.n_tokens, 'word')} · {conn} · {qtype}"
    )


def _snippet(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= SNIPPET else flat[:SNIPPET].rstrip() + "…"


def found_lines(result: QuestionResult, data: Data) -> list[str]:
    route = result.route
    assert route is not None
    names = ", ".join(lst.name for lst in route.lists)
    shown = route.fused[:TOP]
    lines = [
        _line(
            "Found", f"{_plural(route.n_lists, 'list')} ({names}); top {len(shown)} after fusion:"
        )
    ]
    for i, f in enumerate(shown, start=1):
        unit = data.records[f.unit_id]
        kind = "statute" if isinstance(unit, StatuteUnit) else "decision"
        ranks = ", ".join(
            f"{lst.name} #{lst.unit_ids.index(f.unit_id) + 1}"
            for lst in route.lists
            if f.unit_id in lst.unit_ids
        )
        lines.append(f"{PAD}{i}  {unit.cite_id:<12} {kind:<9} {_snippet(unit.text)}")
        lines.append(f"{PAD}   found by {ranks}")
    return lines


def context_line(result: QuestionResult) -> str:
    a = result.assembly
    assert a is not None
    n_stat = sum(e.type == "statute" for e in a.entries)
    n_dec = len(a.entries) - n_stat
    text = f"{_plural(n_stat, 'statute')}, {_plural(n_dec, 'decision passage')} · "
    text += f"evidence {a.evidence_score:.2f}"
    if a.abstained:
        text += ": below the threshold, so it abstains (no model call)"
    return _line("Context", text)


def answer_lines(result: QuestionResult) -> list[str]:
    call = result.answer.call
    head = f"({call.latency_ms / 1000:.1f} s)" if call else "(fixed reply, no model call)"
    lines = [_line("Answer", head)]
    for para in result.answer.text.strip().splitlines() or [""]:
        wrapped = textwrap.wrap(para, WIDTH - LABEL) or [""]
        lines += [f"{PAD}{w}".rstrip() for w in wrapped]
    return lines


def citations_line(result: QuestionResult) -> str | None:
    cites = result.answer.citations
    if not cites:
        return None
    given = {e.cite_id for e in result.assembly.entries} if result.assembly else set()
    parts = [f"{c} {'in context' if c in given else 'NOT in context'}" for c in cites]
    return _line("Citations", " · ".join(parts))


def cost_line(result: QuestionResult) -> str:
    return _line(
        "Cost",
        f"{_plural(len(result.llm_calls), 'LLM call')} · "
        f"{_plural(result.retrieval_ops, 'search', 'searches')} · "
        f"router {result.router_ms} ms · total {result.total_ms / 1000:.1f} s",
    )


def render(result: QuestionResult, data: Data | None) -> list[str]:
    """The screen for one question under one condition (Build specs: demo)."""
    q = result.features.query if result.features else query_features(result.text)
    choice = result.choice
    lines = [_line("Question", result.text), _line("Language", language_line(q))]
    if result.route is None:
        lines.append(_line("Router", f"none · {choice.rule}: no search"))
    else:
        lines.append(_line("Router", f"{choice.code} · {choice.rule}"))
        if result.route.queries:
            for i, (name, text) in enumerate(result.route.queries.items()):
                label = "" if i else "Searched"
                lines.append(_line(label, f"{name}: {' '.join(text.split())}"))
            lines.append(f"{PAD}{AID_NOTE}")
        assert data is not None
        lines += found_lines(result, data)
        lines.append(context_line(result))
    lines += answer_lines(result)
    cites = citations_line(result)
    if cites:
        lines.append(cites)
    lines.append(cost_line(result))
    return lines


# The loop -----------------------------------------------------------------------------------


def keyboard(prompt: Callable[[str], str] = input) -> Iterable[str]:
    """Questions typed one per line, until an empty line, `quit` or end of input."""
    while True:
        try:
            text = prompt("Question: ").strip()
        except EOFError:
            return
        if text.lower() in STOP:
            return
        yield text


def serve(demo: Demo, questions: Iterable[str], say: Callable[[str], None]) -> int:
    say(demo.ready_line())
    n = 0
    for text in questions:
        say("")  # ends a typed prompt's line, and spaces the questions apart
        say(demo.ask(text))
        n += 1
    say("")
    say(f"Demo ended after {_plural(n, 'question')}.")
    return 0
