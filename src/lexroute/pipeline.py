"""One question through the five stages, and `lexroute run` (Build specs: Commands by runbook
step, run; Design: The online path; P3.8).

`Pipeline.answer` takes one question and returns everything a person (or a demo) needs to see:
the features, the route and why, every ranked list, the context units, and the answer. `run`
calls it once per question and writes one run-log line each; a demo can call it the same way,
or replay saved log lines, which hold the same fields.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lexroute import io, manifest, registry
from lexroute.assemble import Assembly, assemble
from lexroute.config import Config, load_config, require_runnable
from lexroute.features import Features, features, query_features
from lexroute.generate import Answer, Generator, RunLog, make_generator
from lexroute.index import load_corpus
from lexroute.index.bm25 import Bm25Index
from lexroute.index.dense import DenseIndex, Encoder
from lexroute.llm.families import ModelEntry
from lexroute.progress import Progress
from lexroute.questions import load_prompt
from lexroute.router import Choice, choose
from lexroute.routes import RouteResult, Searcher, prompt_name, r1, r2, r3
from lexroute.schemas import (
    CitationGraph,
    DecisionPassage,
    Lang,
    LlmCall,
    RegistryRow,
    RunLogLine,
    StatuteUnit,
)

DATA = Path("data")
RUNS = Path("runs")
REGISTRY = RUNS / "registry.csv"


class RunError(ValueError):
    """A run can't start as asked (data that doesn't match, a sealed split, ...)."""


def make_encoder(embedder: str) -> Encoder:  # pragma: no cover - needs the dense extra (Colab)
    """The query encoder: the embedder that built the dense index (tests replace this)."""
    from lexroute.index.dense import SentenceTransformerEncoder

    return SentenceTransformerEncoder(embedder)


# The data a run searches -----------------------------------------------------------------


@dataclass
class Data:
    corpus_version: str
    records: dict[str, StatuteUnit | DecisionPassage]
    bm25: Bm25Index
    dense: DenseIndex
    encoder: Encoder
    links: r3.Links


def load_data(cfg: Config, data_dir: Path = DATA) -> Data:
    """The corpus, both indexes, the citation graph and the query encoder, checked to agree:
    both indexes must name the config's corpus version, and the dense index its embedder."""
    v = cfg.corpus_version
    corpus = load_corpus(v, data_dir)
    bm25 = Bm25Index.load(Path(cfg.index.bm25))
    dense = DenseIndex.load(Path(cfg.index.dense))
    for name, idx in (("BM25", bm25), ("dense", dense)):
        if idx.meta.get("version") != v:
            raise RunError(
                f"the {name} index {getattr(cfg.index, name.lower())} is version "
                f"{idx.meta.get('version')}, but the config's corpus is {v}"
            )
    if dense.meta.get("embedder") != cfg.index.embedder:
        raise RunError(
            f"the dense index was built by {dense.meta.get('embedder')}, but the config's "
            f"index.embedder is {cfg.index.embedder}"
        )
    graph = io.read_json(data_dir / f"graph_{v}.json", CitationGraph)
    records = {u.unit_id: u for u in [*corpus.statutes, *corpus.passages]}
    return Data(
        v,
        records,
        bm25,
        dense,
        make_encoder(cfg.index.embedder),
        r3.Links.build(records.values(), graph),
    )


# One question ---------------------------------------------------------------------------------


@dataclass
class QuestionResult:
    question_id: str
    lang: Lang
    text: str
    features: Features | None
    choice: Choice
    route: RouteResult | None
    assembly: Assembly | None
    answer: Answer
    router_ms: int
    total_ms: int
    # A learned router's probe search (R1's two lists). When the router then picks R1, the
    # probe *is* the route and costs nothing more; otherwise its searches are added.
    probe_ops: int = 0

    @property
    def llm_calls(self) -> list[LlmCall]:
        calls = list(self.route.llm_calls) if self.route else []
        return calls + ([self.answer.call] if self.answer.call else [])

    @property
    def retrieval_ops(self) -> int:
        return (self.route.retrieval_ops if self.route else 0) + self.probe_ops

    def log_line(self, *, run_id: str, condition: str, split: str, hardware: str) -> RunLogLine:
        return RunLogLine(
            run_id=run_id,
            condition=condition,
            split=split,
            question_id=self.question_id,
            question=self.text,
            seed_id=self.question_id.rsplit("-", 1)[0],
            lang=self.lang,
            route=self.choice.logged,
            router_confidence=self.choice.confidence,
            retrieved=self.route.retrieved() if self.route else [],
            context_units=self.assembly.context_units if self.assembly else [],
            features=self.features.as_dict() if self.features else None,
            queries=dict(self.route.queries) if self.route else {},
            abstained=bool(self.assembly and self.assembly.abstained),
            answer=self.answer.text,
            citations=self.answer.citations,
            llm_calls=self.llm_calls,
            retrieval_ops=self.retrieval_ops,
            router_ms=self.router_ms,
            total_ms=self.total_ms,
            hardware=hardware,
        )


class Pipeline:
    """One condition's online path: features, route, retrieval, context, answer."""

    def __init__(self, cfg: Config, generator: Generator, data: Data | None):
        self.cfg = cfg
        self.generator = generator
        self.data = data
        self.searcher = None
        if cfg.retrieval.mode != "off":
            if data is None:
                raise RunError(f"{cfg.condition} searches, so it needs the corpus and indexes")
            self.searcher = Searcher(
                cfg.retrieval, bm25=data.bm25, dense=data.dense, encoder=data.encoder
            )

    @property
    def routes_on_features(self) -> bool:
        return self.cfg.router.type in ("rules", "learned")

    def _features(self, text: str, probe: RouteResult | None = None) -> Features | None:
        if self.cfg.retrieval.mode == "off":
            return None
        if probe is None:
            return Features(query_features(text))
        return features(
            text, bm25=probe.list_ids("bm25"), dense=probe.list_ids("dense"),
            units=self.data.records, per_list_k=self.cfg.retrieval.per_list_k,
        )  # fmt: skip

    def _route(self, choice: Choice, text: str) -> RouteResult | None:
        cfg, llm, aux = self.cfg, self.generator.backend, self.generator.aux_thinking
        if choice.code == "R1":
            return r1.run(text, self.searcher)
        if choice.code == "R2":
            return r2.run(
                text, self.searcher, llm, hyde=cfg.r2.hyde, rewrite_prompt=cfg.prompts.rewrite,
                hyde_prompt=cfg.prompts.hyde, thinking=aux,
            )  # fmt: skip
        if choice.code == "R3":
            return r3.run(
                text, self.searcher, llm, self.data.links, cfg.r3,
                decompose_prompt=cfg.prompts.decompose, thinking=aux,
            )  # fmt: skip
        return None

    def answer(self, text: str, lang: Lang, question_id: str) -> QuestionResult:
        start = time.perf_counter()
        self.generator.start_question(question_id)
        # A learned router (C6, C7) reads the probe: R1's two lists on the question as written
        # (CONVENTIONS: Probe features). It is searched once, inside the timed path.
        probe = r1.run(text, self.searcher) if self.cfg.router.type == "learned" else None
        feats = self._features(text, probe) if self.routes_on_features else None
        choice = choose(self.cfg, feats.query if feats else None)
        router_ms = int((time.perf_counter() - start) * 1000) if self.routes_on_features else 0
        if probe is not None and choice.code == "R1":
            route, probe_ops = probe, 0  # the probe's lists are R1's lists: not searched twice
        else:
            route = self._route(choice, text)
            probe_ops = probe.retrieval_ops if probe is not None else 0
        assembly = None
        if route is not None:
            b = self.cfg.budget
            assembly = assemble(
                route.fused,
                self.data.records,
                n_lists=route.n_lists,
                articles=b.articles,
                passages=b.passages,
                threshold=self.cfg.abstain.threshold,
                k=self.cfg.retrieval.rrf_k,
            )
        ans = self.generator.answer(
            text, lang, assembly.render() if assembly else None,
            abstained=bool(assembly and assembly.abstained),
        )  # fmt: skip
        total_ms = int((time.perf_counter() - start) * 1000)
        if feats is None:  # logged for every searching condition, outside the timed path
            feats = self._features(text)
        return QuestionResult(
            question_id, lang, text, feats, choice, route, assembly, ans, router_ms, total_ms,
            probe_ops,
        )  # fmt: skip


# The questions a run takes ----------------------------------------------------------------------


@dataclass(frozen=True)
class Question:
    question_id: str
    seed_id: str
    lang: Lang
    text: str


def run_questions(cfg: Config, split: str, data_dir: Path = DATA) -> list[Question]:
    """The split's PASS seeds, out-of-scope included, in seed order, English then Filipino."""
    if split == "test":
        raise RunError("the test split is sealed; it is run only at P6 (CONVENTIONS: the seal)")
    path = data_dir / f"questions_{cfg.questions_version}.jsonl"
    if not path.exists():
        raise RunError(f"{path} not found")
    out = []
    for seed in sorted(io.read_unsealed_seeds(path), key=lambda s: s.seed_id):
        if seed.split != split or seed.checks.status != "PASS":
            continue
        for lang in ("EN", "FIL"):
            q = getattr(seed.questions, lang)
            if q is not None and q.text.strip():
                out.append(Question(q.question_id, seed.seed_id, lang, q.text))
    if not out:
        raise RunError(f"{path}: no PASS seeds in split {split}")
    return out


# `lexroute run` -------------------------------------------------------------------------------


def _overrides(model: str | None, backend: str | None) -> dict[str, Any] | None:
    g = {k: v for k, v in (("model", model), ("backend", backend)) if v}
    return {"generator": g} if g else None


def kind(gen: Generator) -> str:
    """`stub`, `api` or `vllm`: which backend the generator runs on."""
    from lexroute.llm.api_backend import ApiBackend
    from lexroute.llm.stub import StubBackend

    if isinstance(gen.backend, StubBackend):
        return "stub"
    return "api" if isinstance(gen.backend, ApiBackend) else "vllm"


def _hardware(gen: Generator) -> str:
    if kind(gen) == "stub":
        return "cpu"
    if kind(gen) == "api":
        return f"api:{gen.model}"
    return registry.detect_hardware()


def _generator_version(cfg: Config, gen: Generator) -> str:
    if kind(gen) == "stub":
        return "stub"
    if cfg.generator.revision:
        return cfg.generator.revision
    info = getattr(gen.backend, "info", None)
    return (info() or {}).get("revision", "unpinned") if callable(info) else "unpinned"


def execute(
    config_paths: Sequence[str],
    *,
    split: str,
    step: str,
    overlay: str | Sequence[str] | None = None,
    model: str | None = None,
    backend: str | None = None,
    limit: int | None = None,
    resume: str | None = None,
    data_dir: Path = DATA,
    runs_dir: Path = RUNS,
    models: dict[str, ModelEntry] | None = None,
    engine: object | None = None,
    say: Callable[[str], None] = print,
) -> int:
    """Run each config in turn on the split, once per overlay (all configs with the first
    overlay, then with the next); return 0 when every run is `done`."""
    overlays = _overlays(overlay)
    if resume and (len(config_paths) != 1 or len(overlays) != 1):
        raise RunError("--resume continues one run: give exactly one --config and one --overlay")
    pairs = [(o, p) for o in overlays for p in config_paths]
    loaded = [load_config(p, overlay=o, overrides=_overrides(model, backend)) for o, p in pairs]
    for lc in loaded:
        require_runnable(lc.config)
    first = loaded[0].config
    for lc in loaded[1:]:
        if lc.config.generator != first.generator:
            raise RunError(f"{lc.path}: its generator settings differ from {loaded[0].path}'s; "
                           "run it in a separate command")  # fmt: skip
    questions_of: dict[str, list[Question]] = {}
    for lc in loaded:
        v = lc.config.questions_version
        if v not in questions_of:
            questions_of[v] = run_questions(lc.config, split, data_dir)
    data_of: dict[tuple, Data] = {}
    for lc in loaded:
        c = lc.config
        key = (c.corpus_version, c.index.bm25, c.index.dense, c.index.embedder)
        if c.retrieval.mode != "off" and key not in data_of:
            data_of[key] = load_data(c, data_dir)
    shared = make_generator(first, models=models, engine=engine)  # the model loads once
    reg = runs_dir / "registry.csv"
    if not reg.exists():
        registry.init(reg)
        say(f"created {reg}")
    ok = True
    hashes: dict[str, str] = {}  # each data file is hashed once per command
    for (ov, _), lc in zip(pairs, loaded, strict=True):
        c = lc.config
        data = (
            None
            if c.retrieval.mode == "off"  # C0 searches nothing, so it has no index version
            else data_of[(c.corpus_version, c.index.bm25, c.index.dense, c.index.embedder)]
        )
        gen = Generator(shared.backend, c, shared.entry)
        pipe = Pipeline(c, gen, data)
        qs = questions_of[c.questions_version][: limit or None]
        facts = _manifest_facts(lc, c, gen, ov, data_dir, hashes)
        run_id = _register(lc, c, gen, reg, split, step, resume, len(qs), data, ov,
                           runs_dir, facts, say)  # fmt: skip
        try:
            ok &= _loop(pipe, run_id, c, split, qs, runs_dir, reg, _hardware(gen), say)
        except BaseException:
            # Stopped by hand or by an error outside one question: the row must not stay
            # `running` for good. Finished questions are in the log; --resume continues.
            registry.update_status(reg, run_id, "failed")
            raise
    return 0 if ok else 1


def _manifest_facts(lc, c, gen, overlay, data_dir, hashes) -> dict[str, Any]:
    """The facts a run's manifest records and a resumed run must share (manifest.py)."""
    prompts = {}
    for purpose, path in c.prompts.model_dump().items():
        name = prompt_name(path)
        prompts[purpose] = {"name": name, "sha256": io.sha256_bytes(load_prompt(name).encode())}
    files = {"questions": data_dir / f"questions_{c.questions_version}.jsonl"}
    if c.retrieval.mode != "off":
        v = c.corpus_version
        files |= {
            "statutes": data_dir / f"statutes_{v}.jsonl",
            "decisions": data_dir / f"decisions_{v}.jsonl",
            "graph": data_dir / f"graph_{v}.json",
            "bm25_meta": Path(c.index.bm25) / "meta.json",
            "dense_meta": Path(c.index.dense) / "meta.json",
        }
    backend = gen.backend
    return {
        "config": {"path": Path(lc.path).as_posix(), "sha256": lc.sha256, "overlay": overlay},
        "prompts": prompts,
        "model": {
            "key": gen.model,
            "backend": kind(gen),
            "revision": _generator_version(c, gen),
            "entry": gen.entry.model_dump() if gen.entry is not None else None,
            "max_model_len": getattr(backend, "max_model_len", None),
            "max_num_seqs": getattr(backend, "max_num_seqs", None),
            "max_num_batched_tokens": getattr(backend, "max_num_batched_tokens", None),
        },
        "data": {k: manifest.file_record(p, hashes) for k, p in files.items()},
    }


def _overlays(overlay: str | Sequence[str] | None) -> list[str | None]:
    """`--overlay` may be given more than once (Build specs: run); none means no overlay."""
    if overlay is None or isinstance(overlay, str):
        return [overlay]
    if len(set(overlay)) != len(overlay):
        raise RunError("an --overlay is given twice; each one is run once")
    return list(overlay) or [None]


def _register(lc, c, gen, reg, split, step, resume, n, data, overlay, runs_dir, facts, say) -> str:
    if resume:
        row = registry.get(reg, resume)
        if row.config_sha256 != lc.sha256:
            raise RunError(f"{resume} was run with another config (hash {row.config_sha256[:12]}…, "
                           f"now {lc.sha256[:12]}…); start a new run instead")  # fmt: skip
        old = manifest.read(runs_dir, resume)
        if old is None:
            say(f"{resume}: no manifest (a run from before 2026-11-15), so its code, prompts "
                "and data files are not compared with today's")  # fmt: skip
        else:
            now = manifest.build(run_id=resume, **facts)
            if diff := manifest.differences(old, now):
                raise RunError(
                    f"{resume} cannot be resumed: since it started, these changed: "
                    f"{'; '.join(diff)}. One log must hold one version of everything; start a "
                    "new run instead"
                )
        registry.update_status(reg, resume, "running")
        return resume
    import datetime as dt

    run_id = registry.new_run_id(reg, c.condition, split, dt.date.today(), registry.git_commit())
    if (log := runs_dir / f"{run_id}.jsonl").exists():
        raise RunError(
            f"{log} exists, but the registry has no run {run_id}: another session may be "
            "writing it (Drive shows another session's files late), or the registry was "
            "replaced by an older copy. Run one session at a time on a Drive folder "
            "(CONVENTIONS: Runs and the registry); nothing was registered"
        )
    notes = (
        "; ".join(
            x
            for x in (
                "backend stub" if kind(gen) == "stub" else "",
                f"overlay {overlay}" if overlay else "",
            )
            if x
        )
        or None
    )
    registry.add_run(reg, RegistryRow(
        run_id=run_id, condition=c.condition, split=split, step=step,
        code_tag=registry.code_tag(), config_path=lc.path, config_sha256=lc.sha256,
        corpus_version=c.corpus_version, questions_version=c.questions_version,
        index_version=data.corpus_version if data else "none",
        generator=gen.model, generator_version=_generator_version(c, gen),
        hardware=_hardware(gen), started=registry.now_iso(), status="running",
        n_questions=n, notes=notes,
    ))  # fmt: skip
    manifest.write(runs_dir, manifest.build(run_id=run_id, **facts))
    return run_id


def _loop(pipe, run_id, c, split, qs, runs_dir, reg, hardware, say) -> bool:
    log = RunLog(runs_dir / f"{run_id}.jsonl")
    if torn := log.repair():
        say(f"{log.path}: removed a last line cut short by a stop ({torn} bytes)")
    done = log.done()
    todo = [q for q in qs if q.question_id not in done]
    say(f"{run_id}: {c.condition}, {len(qs)} questions ({len(qs) - len(todo)} already done) "
        f"-> {log.path}")  # fmt: skip
    failed = 0
    with Progress(len(todo)) as bar:
        for q in todo:
            bar.start(q.question_id, "answering")
            try:
                res = pipe.answer(q.text, q.lang, q.question_id)
                line = res.log_line(run_id=run_id, condition=c.condition, split=split,
                                    hardware=hardware)  # fmt: skip
            except Exception as e:  # recorded on its line and retried on resume
                line = RunLogLine(run_id=run_id, condition=c.condition, split=split,
                                  question_id=q.question_id, question=q.text,
                                  seed_id=q.seed_id, lang=q.lang,
                                  route="none", hardware=hardware,
                                  error=f"{type(e).__name__}: {e}")  # fmt: skip
            log.append(line)
            if line.error:
                failed += 1
                bar.failed(line.error)
            else:
                tokens = sum(x.tokens_in + x.tokens_out for x in line.llm_calls)
                n = line.retrieval_ops
                bar.done(
                    f"{line.route}; {n} search{'' if n == 1 else 'es'}; {tokens} tokens; saved"
                )
    done = log.done()  # read once: this used to re-read the whole log for every question
    missing = len([q for q in qs if q.question_id not in done])
    status = "done" if missing == 0 else "failed"
    registry.update_status(reg, run_id, status, n_questions=len(qs))
    say(f"{run_id}: {status}; {len(qs) - missing} of {len(qs)} answered"
        + (f", {missing} to retry with --resume {run_id}" if missing else ""))  # fmt: skip
    say("  " + summary(iter_lines(log.path)))
    return status == "done"


def summary(lines: Iterable[RunLogLine]) -> str:
    """The smoke run's numbers (Runbook P3.9): answers cut off at the cap, seconds per
    question, and tokens with thinking apart. Screen only."""
    ok = [x for x in lines if x.error is None]
    if not ok:
        return "no answered questions"
    answers = [c for x in ok for c in x.llm_calls if c.purpose == "answer"]
    cut = sum(c.finish_reason == "length" for c in answers)
    secs = [x.total_ms / 1000 for x in ok]
    calls = [c for x in ok for c in x.llm_calls]
    t_in, t_out, t_think = (sum(getattr(c, f) for c in calls)
                            for f in ("tokens_in", "tokens_out", "tokens_thinking"))  # fmt: skip
    abstained = sum(x.abstained for x in ok)
    return (f"answers cut off at the cap: {cut} of {len(answers)}; abstained {abstained}; "
            f"seconds per question: mean {sum(secs) / len(secs):.1f}, max {max(secs):.1f}; "
            f"{len(calls)} model calls; "
            f"tokens in {t_in:,}, out {t_out:,}, thinking {t_think:,}")  # fmt: skip


def iter_lines(path: Path) -> Iterator[RunLogLine]:
    """The latest line per question of a run log (failed lines that were retried are kept in
    the file as a record, but only the latest one counts)."""
    latest: dict[str, RunLogLine] = {}
    for line in RunLog(path).lines():
        latest[line.question_id] = line
    yield from latest.values()


def dry_run(
    config_paths: Sequence[str],
    *,
    split: str,
    overlay: str | Sequence[str] | None = None,
    model: str | None = None,
    backend: str | None = None,
    limit: int | None = None,
    data_dir: Path = DATA,
    runs_dir: Path = RUNS,
    say: Callable[[str], None] = print,
) -> int:
    """What `run` would read and write; nothing is loaded, registered or written."""
    for o, p in [(o, p) for o in _overlays(overlay) for p in config_paths]:
        lc = load_config(p, overlay=o, overrides=_overrides(model, backend))
        c = lc.config
        require_runnable(c)
        qs = run_questions(c, split, data_dir)[: limit or None]
        reads = [str(data_dir / f"questions_{c.questions_version}.jsonl")]
        if c.retrieval.mode != "off":
            reads += [str(x) for x in (data_dir / f"statutes_{c.corpus_version}.jsonl",
                      data_dir / f"decisions_{c.corpus_version}.jsonl",
                      data_dir / f"graph_{c.corpus_version}.json")]  # fmt: skip
            reads += [c.index.bm25, c.index.dense]
        say(f"{p}: {c.condition}, generator {c.generator.model} ({c.generator.backend}), "
            f"{len(qs)} questions of split {split} from questions {c.questions_version}; "
            f"config {lc.sha256[:12]}…")  # fmt: skip
        say(f"  reads: {', '.join(reads)}")
        say(f"  writes: {runs_dir / '<run_id>.jsonl'}, {runs_dir / '<run_id>.manifest.json'} "
            f"and a row in {runs_dir / 'registry.csv'}")  # fmt: skip
    return 0
