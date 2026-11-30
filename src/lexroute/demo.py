"""The live demo (Build specs: Commands by runbook step, demo; decided 2026-11-14).

A person types a question and sees each stage as it happens: the language and complexity
features, the route the router chose and why, any generated search text, what the search
found, the context, the answer, whether its citations were in the context, and the cost.

It calls `Pipeline.answer`, the same code `lexroute run` uses, so the demo shows exactly what
the runs measured. The model and indexes load once. It writes nothing: no registry row, no
run log, no data file. It reads no questions file, so it cannot touch the sealed test split.
"""

from __future__ import annotations

import json
import textwrap
import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from lexroute.config import Config, load_config, require_runnable
from lexroute.eval.readings import first_difference
from lexroute.features import QueryFeatures, detect_lang, query_features
from lexroute.generate import Generator, make_generator
from lexroute.llm import LLMError
from lexroute.llm.families import ModelEntry
from lexroute.pipeline import DATA, Data, Pipeline, QuestionResult, _overrides, load_data
from lexroute.router import Choice
from lexroute.routes import RouteError
from lexroute.schemas import DecisionPassage, StatuteUnit

DEFAULT_CONFIG = "configs/c5.yaml"
DEFAULT_OVERLAY = "configs/m0.yaml"
TOP = 5  # fused units shown on the Found line
SNIPPET = 50  # characters of each unit's text shown
WIDTH = 88  # the answer's wrap width
LABEL = 11  # the label column: "Question   "
PAD = " " * LABEL
STOP = {"", "quit", "exit"}
JSON_TYPE = "application/json; charset=utf-8"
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
        samples: str | Path | None = None,
    ):
        from lexroute.demo_samples import read_samples

        stored = read_samples(Path(samples)) if samples is not None else []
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
        self.samples: dict[str, list[dict]] = {}
        for x in stored:
            self.samples.setdefault(x["sample"], []).append(x)

    def ready_line(self) -> str:
        names = ", ".join(str(c.cfg.condition) for c in self.conditions)
        return (
            f"Ready: {names} with {self.model} on corpus {self.corpus}. "
            "Type a question, or an empty line to stop."
        )

    @property
    def corpus(self) -> str:
        return next((c.cfg.corpus_version for c in self.conditions if c.pipe.data), "none")

    def answer_all(
        self, text: str, lang: str | None = None, qid: str | None = None
    ) -> list[tuple[_Condition, QuestionResult | str]]:
        """One question under each condition: its result, or the error in words. A sample
        is asked again with the language and question ID its run used."""
        self.n += 1
        qid = qid or f"demo-{self.n}"
        lang = lang or ("EN" if detect_lang(text) == "en" else "FIL")
        out: list[tuple[_Condition, QuestionResult | str]] = []
        for c in self.conditions:
            try:
                out.append((c, c.pipe.answer(text, lang, qid)))
            except (LLMError, RouteError, ValueError, KeyError) as e:
                out.append((c, str(e)))
        return out

    def ask(self, text: str) -> str:
        """Answer one question under each condition; return what the screen shows."""
        out = []
        for c, result in self.answer_all(text):
            head = f"== {c.cfg.condition} · {self.model} "
            out.append(head.ljust(70, "="))
            if isinstance(result, str):
                out += [_line("Question", text), _line("failed", result)]
            else:
                out += render(result, c.pipe.data)
        return "\n".join(out)

    def ask_json(self, text: str, sample: str | None = None) -> dict:
        """Answer one question under each condition; return the page's stages (`--web`).
        With `sample`, its question is asked again, live, and each condition's answer is
        compared with the stored one (Build specs: Built-in samples, item 5)."""
        stored: dict[str, dict] = {}
        lang = qid = None
        if sample is not None:
            if sample not in self.samples:
                raise KeyError(f"no sample {sample}")
            rows = self.samples[sample]
            text, lang, qid = rows[0]["question"], rows[0]["lang"], rows[0]["question_id"]
            stored = {x["condition"]: x for x in rows}
        columns = []
        for c, result in self.answer_all(text, lang, qid):
            name = str(c.cfg.condition)
            col: dict = {"condition": name, "model": self.model}
            if isinstance(result, str):
                col["error"] = result
            else:
                col.update(stages(result, c.pipe.data.records if c.pipe.data else None))
            if sample is not None:
                col["compare"] = self._compare(stored.get(name), name, col)
            columns.append(col)
        out: dict = {"question": text, "conditions": columns}
        if sample is not None:
            out["sample"] = sample
        return out

    def _why_not(self, x: dict) -> str | None:
        """Why a stored answer can't be asked again here, or None when it can: the loaded
        condition, generator and index version must be the sample's run's."""
        c = next((c for c in self.conditions if str(c.cfg.condition) == x["condition"]), None)
        if c is None:
            return f"{x['condition']} is not loaded in this demo"
        if x["generator"] != self.model:
            return f"the stored answer is from {x['generator']}; this demo runs {self.model}"
        here = c.pipe.data.corpus_version if c.pipe.data else "none"
        if x["index_version"] != here:
            return f"the stored answer used index {x['index_version']}; this demo has {here}"
        return None

    def _compare(self, x: dict | None, name: str, col: dict) -> dict:
        if x is None:
            return {"why": f"this sample has no stored {name} answer"}
        why = self._why_not(x)
        if why is not None:
            return {"why": why}
        if "error" in col:
            return {"why": "the live answer failed"}
        a, b = x["stages"]["answer"]["text"], col["answer"]["text"]
        if a == b:
            return {"same": True}
        return {"same": False, "from": first_difference(a, b)}

    def samples_json(self) -> dict:
        """The built-in samples for the page (`GET /samples`): each stored answer with its
        scores, and whether it can be asked again here."""
        out = []
        for sid, rows in self.samples.items():
            head = rows[0]
            out.append({
                "sample": sid, "question": head["question"], "lang": LANG_NAME[
                    "en" if head["lang"] == "EN" else "fil"], "route": head["route"],
                "level": head.get("level"),
                "conditions": [{
                    "condition": x["condition"], "model": x["generator"], **x["stages"],
                    "scores": x["scores"],
                    "stored": {"run_id": x["run_id"], "code_tag": x.get("code_tag")},
                    "rerun": self._why_not(x),
                } for x in rows],
            })  # fmt: skip
        rule = next(iter(self.samples.values()))[0]["draw"] if self.samples else None
        return {"rule": rule, "samples": out}

    def health(self) -> dict:
        names = [str(c.cfg.condition) for c in self.conditions]
        return {"ready": True, "conditions": names, "model": self.model, "corpus": self.corpus,
                "samples": len(self.samples)}  # fmt: skip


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


# The page's stages (`--web`) -----------------------------------------------------------------


ROUTE_NAMES = {
    "R1": "Single-step hybrid search",
    "R2": "Cross-lingual bridge",
    "R3": "Multi-step search",
    "none": "No search (closed book)",
}


def route_name(choice: Choice) -> str:
    """The route in words; C1 runs R1's code with the dense list only (logged `none`)."""
    if choice.code == "R1" and choice.logged == "none":
        return "Conventional RAG: dense search only"
    return ROUTE_NAMES.get(choice.code, choice.code)


def route_reason(choice: Choice, searched: bool) -> str:
    """Why this route, in words. C0 and C1 have no router: they always do the same."""
    if not searched:
        return "no router: this condition answers from the model alone"
    if choice.logged == "none":
        return "no router: this condition always searches this way"
    return choice.rule


def stages(
    result: QuestionResult, records: Mapping[str, StatuteUnit | DecisionPassage] | None
) -> dict:
    """The same stages as `render`, as data for the page (Build specs: demo, `--web`); also
    a stored sample's, rebuilt from its run log line (`demo_samples.rebuild`)."""
    q = result.features.query if result.features else query_features(result.text)
    choice, route, a = result.choice, result.route, result.assembly
    out: dict = {
        "language": {
            "lang": LANG_NAME[q.lang],
            "cs_ratio": round(q.cs_ratio, 2),
            "words": q.n_tokens,
            "connectives": list(q.connectives),
            "qtype": q.qtype,
            "qtype_cue": q.qtype_cue,
        },
        "router": {
            "route": choice.code,
            "name": route_name(choice),
            "reason": route_reason(choice, route is not None),
        },
        "searched": [{"name": k, "text": " ".join(v.split())} for k, v in route.queries.items()]
        if route
        else [],
        "lists": [lst.name for lst in route.lists] if route else [],
        "found": [],
        "context": None,
    }
    if route is not None and records is not None:
        for i, f in enumerate(route.fused[:TOP], start=1):
            unit = records[f.unit_id]
            out["found"].append(
                {
                    "rank": i,
                    "cite_id": unit.cite_id,
                    "kind": "statute" if isinstance(unit, StatuteUnit) else "decision",
                    "snippet": _snippet(unit.text),
                    "found_by": [
                        {"list": lst.name, "rank": lst.unit_ids.index(f.unit_id) + 1}
                        for lst in route.lists
                        if f.unit_id in lst.unit_ids
                    ],
                }
            )
    if a is not None:
        n_stat = sum(e.type == "statute" for e in a.entries)
        out["context"] = {
            "statutes": n_stat,
            "passages": len(a.entries) - n_stat,
            "evidence": round(a.evidence_score, 2),
            "abstained": a.abstained,
        }
    given = {e.cite_id for e in a.entries} if a else set()
    known = {u.cite_id for u in records.values()} if records is not None else None
    call = result.answer.call
    out["answer"] = {
        "text": result.answer.text.strip(),
        "seconds": round(call.latency_ms / 1000, 1) if call else None,
        "citations": [
            {"id": c, "in_context": c in given, "exists": None if known is None else c in known}
            for c in result.answer.citations
        ],
    }
    out["cost"] = {
        "llm_calls": len(result.llm_calls),
        "searches": result.retrieval_ops,
        "router_ms": result.router_ms,
        "total_s": round(result.total_ms / 1000, 1),
    }
    return out


def page() -> bytes:
    return resources.files("lexroute").joinpath("demo_page.html").read_bytes()


def make_server(demo: Demo, port: int, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    """The `--web` server: `GET /` the page, `GET /health`, `GET /samples`, `POST /ask`. One
    question at a time: the model answers one question, so a second request waits for the
    lock."""
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, kind: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj: dict) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode(), JSON_TYPE)

        def do_GET(self) -> None:  # noqa: N802 - the http.server name
            if self.path in ("/", "/index.html"):
                self._send(200, page(), "text/html; charset=utf-8")
            elif self.path == "/health":
                self._json(200, demo.health())
            elif self.path == "/samples":
                self._json(200, demo.samples_json())
            else:
                self._json(404, {"error": f"no page {self.path}"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/ask":
                self._json(404, {"error": f"no page {self.path}"})
                return
            try:
                size = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(size) or b"{}")
                text = str(body.get("question", "")).strip()
                sample = body.get("sample")
            except (ValueError, AttributeError):
                self._json(400, {"error": 'send JSON like {"question": "..."}'})
                return
            if sample is not None and str(sample) not in demo.samples:
                self._json(400, {"error": f"no sample {sample}"})
                return
            if not text and sample is None:
                self._json(400, {"error": "the question is empty"})
                return
            with lock:
                try:
                    reply = demo.ask_json(text, None if sample is None else str(sample))
                except Exception as e:  # noqa: BLE001 - a live demo shows the error, not a dead page
                    self._json(500, {"error": f"{type(e).__name__}: {e}"})
                    return
            self._json(200, reply)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            pass  # the demo's own lines are enough on screen

    return ThreadingHTTPServer((host, port), Handler)


def serve_web(demo: Demo, port: int, say: Callable[[str], None]) -> int:  # pragma: no cover
    server = make_server(demo, port)
    say(f"{demo.ready_line().split('. Type')[0]}. The page is at http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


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
