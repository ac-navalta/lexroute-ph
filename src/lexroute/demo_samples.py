"""The demo's built-in samples (Build specs: demo, Built-in samples; decided 2026-11-29).

`lexroute sample demo` draws a few scored answers from a step's runs, by a fixed rule, and
writes them once to `data/demo_samples_<version>.jsonl`. Each line is one sample under one
condition: the run log line as logged, the page's stages rebuilt from it (the same `stages`
a live answer gets, so a stored answer looks exactly like a live one), and every score.

`demo --web --samples <file>` shows them on the empty page. A stored sample opens at once,
from the file; *Run again live* answers it again and says whether the new answer is the
same. A typed question has no answer key, so it gets no grade and no recall.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lexroute import io
from lexroute.assemble import (
    Assembly,
    ContextEntry,
    _label,
    evidence_score,
    lists_from_retrieved,
    rrf,
)
from lexroute.eval.citations import build_sources, check_citations
from lexroute.eval.judge import human_grades, read_log
from lexroute.eval.readings import logged_features
from lexroute.eval.retrieval import search_width
from lexroute.eval.scoring import NO_CUT, Run, ScoreError, pick_runs
from lexroute.eval.stats import SEED
from lexroute.generate import Answer
from lexroute.index import load_corpus
from lexroute.pipeline import QuestionResult
from lexroute.router import Choice, rule_route
from lexroute.routes import RankedList, RouteResult
from lexroute.schemas import (
    AnswerScore,
    CitationScore,
    CostScore,
    DecisionPassage,
    RetrievalScore,
    RunLogLine,
    Seed,
    StatuteUnit,
)

ROUTES = ("R1", "R2", "R3")
LANGS = ("EN", "FIL")
CELLS = tuple((r, lang) for r in ROUTES for lang in LANGS)
LANG_WORD = {"EN": "English", "FIL": "Filipino"}
DEFAULT_PER_CELL = 2
DEFAULT_CONDITIONS = ("C1", "C5")

Records = Mapping[str, StatuteUnit | DecisionPassage]


class SampleError(ScoreError):
    """The samples can't be drawn, or a samples file can't be read."""


def samples_path(data_dir: Path, version: str) -> Path:
    return data_dir / f"demo_samples_{version}.jsonl"


# The draw ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Candidate:
    """One question that may become a sample: its seed has every answer judged."""

    questions_version: str
    seed_id: str
    question_id: str
    lang: str
    route: str  # the route C5 took for this question


def draw(
    cands: Iterable[Candidate], per_cell: int
) -> tuple[list[tuple[str, Candidate]], list[str]]:
    """Build specs, Built-in samples, item 2: per cell (C5's route x language, in the order
    R1 EN, R1 FIL, R2 EN, ...), the pool sorted by question version, seed ID and question ID,
    shuffled with the project seed (one generator for every cell, in that order), the first
    `per_cell` taken. Returns the samples (`S01`...) and the cells that fell short."""
    if per_cell < 1:
        raise SampleError("--per-cell must be at least 1")
    pool = list(cands)
    rng = random.Random(SEED)
    chosen: list[Candidate] = []
    short: list[str] = []
    for route, lang in CELLS:
        cell = sorted(
            (c for c in pool if c.route == route and c.lang == lang),
            key=lambda c: (c.questions_version, c.seed_id, c.question_id),
        )
        rng.shuffle(cell)
        got = cell[:per_cell]
        if len(got) < per_cell:
            short.append(f"{route} · {LANG_WORD[lang]} {len(got)} of {per_cell}")
        chosen += got
    return [(f"S{i:02d}", c) for i, c in enumerate(chosen, start=1)], short


def rule_text(per_cell: int, conditions: Sequence[str], generator: str, step: str) -> str:
    """The draw rule as the file records it and the page shows it."""
    return (
        f"Drawn, not picked: {per_cell} per route and language (the route C5 took), from every "
        f"in-scope question of step {step} whose seed has both answers graded by the judge "
        f"under {', '.join(conditions)} with {generator}; sorted by question version and seed, "
        f"shuffled with the project seed ({SEED}). Every grade is kept, right or wrong."
    )


# A stored answer, rebuilt ----------------------------------------------------------------------


def logged_choice(line: RunLogLine) -> Choice:
    """The route and its reason, from the log line, in the words a live answer would use."""
    if line.route == "none":
        if not line.retrieved:
            return Choice("none", "none", rule="closed book")
        return Choice("R1", "none", rule="conventional RAG: dense on the question")
    if line.condition == "C5" and line.features:
        again = rule_route(logged_features(line.features))
        if again.code == line.route:
            return again
        return Choice(line.route, line.route, rule=f"{line.route} as logged")
    if line.router_confidence is not None:
        return Choice(
            line.route, line.route, line.router_confidence,
            rule=f"learned router, confidence {line.router_confidence:.2f}",
        )  # fmt: skip
    return Choice(line.route, line.route, rule=f"always {line.route}")


def rebuild(line: RunLogLine, records: Records) -> QuestionResult:
    """A run log line back as the pipeline's result, for `demo.stages`: the lists as logged,
    fused as the run fused them (every list at the run's `per_list_k`), the context units as
    logged, and the evidence score from the fused ranking (Build specs: Context assembly)."""
    choice = logged_choice(line)
    route = assembly = None
    if line.retrieved:
        lists = lists_from_retrieved(line.retrieved)
        score = {(it.list_, it.unit_id): it.score for it in line.retrieved}
        ranked = tuple(
            RankedList(name, tuple(ids), tuple(score[(name, u)] for u in ids))
            for name, ids in lists.items()
        )
        fused = rrf(lists, per_list_k=search_width(line.retrieved) or NO_CUT)
        aux = [c for c in line.llm_calls if c.purpose != "answer"]
        route = RouteResult(choice.code, ranked, fused, line.retrieval_ops, aux, dict(line.queries))
        by_id = {f.unit_id: f for f in fused}
        entries = []
        for uid in line.context_units:
            unit = records[uid]
            entries.append(ContextEntry(
                unit_id=uid, cite_id=unit.cite_id, type=unit.type, label=_label(unit),
                text=unit.text, score=by_id[uid].score,
            ))  # fmt: skip
        assembly = Assembly(tuple(entries), evidence_score(fused, len(ranked)), line.abstained)
    call = next((c for c in line.llm_calls if c.purpose == "answer"), None)
    answer = Answer(line.answer or "", list(line.citations), call)
    return QuestionResult(
        line.question_id, line.lang, line.question or "", None, choice, route, assembly,
        answer, line.router_ms, line.total_ms,
    )  # fmt: skip


# Writing the file -------------------------------------------------------------------------------


@dataclass
class _Scores:
    retrieval: dict[tuple[str, str], RetrievalScore]
    citations: dict[tuple[str, str], CitationScore]
    cost: dict[tuple[str, str], CostScore]
    answers: dict[tuple[str, str], AnswerScore]
    verdicts: dict[tuple[str, str], dict[str, Any]]


def read_scores(version: str, scores_dir: Path) -> _Scores:
    """The step's score files; refuses when any is missing (the samples come from scored
    runs only)."""
    names = {
        "retrieval": RetrievalScore, "citations": CitationScore, "cost": CostScore,
        "answers": AnswerScore,
    }  # fmt: skip
    calls = scores_dir / f"judge_calls_{version}.jsonl"
    missing = [
        (scores_dir / f"{k}_{version}.csv").as_posix()
        for k in names
        if not (scores_dir / f"{k}_{version}.csv").exists()
    ] + ([calls.as_posix()] if not calls.exists() else [])
    if missing:
        raise SampleError(
            f"not scored yet: {', '.join(missing)} missing (samples come from scored runs only)"
        )
    got: dict[str, dict] = {}
    for k, model in names.items():
        rows = io.read_csv(scores_dir / f"{k}_{version}.csv", model)
        got[k] = {(r.run_id, r.question_id): r for r in rows}
    verdicts = {
        (x["run_id"], x["question_id"]): x["verdict"]
        for x in read_log(calls)
        if x.get("final") and x.get("verdict")
    }
    return _Scores(got["retrieval"], got["citations"], got["cost"], got["answers"], verdicts)


def _seeds(data_dir: Path, versions: Iterable[str]) -> dict[str, dict[str, Seed]]:
    return {
        v: {s.seed_id: s for s in io.read_unsealed_seeds(data_dir / f"questions_{v}.jsonl")}
        for v in versions
    }


def write_samples(
    version: str,
    step: str,
    *,
    per_cell: int = DEFAULT_PER_CELL,
    conditions: Sequence[str] = DEFAULT_CONDITIONS,
    model: str | None = None,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    scores_dir: Path = Path("scores"),
    say: Callable[[str], None] = print,
) -> Path:
    """Draw the samples and write the file once (Build specs: Built-in samples)."""
    out = samples_path(data_dir, version)
    if out.exists():
        raise SampleError(
            f"{out.as_posix()} exists; the samples are drawn once (never overwritten)"
        )
    if "C5" not in conditions:
        raise SampleError("the cells are the routes C5 took, so --conditions must include C5")
    if per_cell < 1:
        raise SampleError("--per-cell must be at least 1")
    scores = read_scores(version, scores_dir)
    runs = pick_runs(runs_dir / "registry.csv", runs_dir, None, step=step)
    first: dict[tuple[str, str, str], Run] = {}
    for r in runs:  # a rerun of the same condition, model and questions is left out
        first.setdefault((r.row.condition, r.row.generator, r.row.questions_version), r)
    gens = list(dict.fromkeys(r.row.generator for r in runs))
    versions = list(dict.fromkeys(r.row.questions_version for r in runs))
    seeds = _seeds(data_dir, versions)
    lines = {r.row.run_id: {x.question_id: x for x in r.lines} for r in first.values()}

    def complete(g: str, qv: str, s: Seed) -> bool:
        qids = [q.question_id for q in (s.questions.EN, s.questions.FIL) if q]
        if s.out_of_scope or len(qids) != 2:
            return False
        for c in conditions:
            run = first.get((c, g, qv))
            if run is None or any(
                q not in lines[run.row.run_id] or (run.row.run_id, q) not in scores.answers
                for q in qids
            ):
                return False
        return True

    pools = {g: [(qv, s) for qv in versions for s in seeds[qv].values() if complete(g, qv, s)]
             for g in gens}  # fmt: skip
    if model is not None and model not in gens:
        raise SampleError(f"no step {step} runs of {model} (generators: {', '.join(gens)})")
    gen = model or max(gens, key=lambda g: len(pools[g]))  # ties: the first that ran
    if not pools[gen]:
        raise SampleError(
            f"no in-scope seed of step {step} has every answer judged under "
            f"{', '.join(conditions)} with {gen}"
        )
    c5 = {
        qv: lines[first[("C5", gen, qv)].row.run_id] for qv in versions if ("C5", gen, qv) in first
    }
    cands = [
        Candidate(qv, s.seed_id, q.question_id, lang, c5[qv][q.question_id].route)
        for qv, s in pools[gen]
        for lang, q in (("EN", s.questions.EN), ("FIL", s.questions.FIL))
        if q is not None
    ]
    chosen, short = draw(cands, per_cell)
    rule = rule_text(per_cell, conditions, gen, step)
    corpora: dict[str, Records] = {}
    sources: dict[str, dict] = {}
    rows: list[dict[str, Any]] = []
    for sid, cand in chosen:
        seed = seeds[cand.questions_version][cand.seed_id]
        for c in conditions:
            run = first[(c, gen, cand.questions_version)]
            cv = run.row.corpus_version
            if cv not in corpora:
                corpus = load_corpus(cv, data_dir)
                units = [*corpus.statutes, *corpus.passages]
                corpora[cv] = {u.unit_id: u for u in units}
                sources[cv] = build_sources(units)
            line = lines[run.row.run_id][cand.question_id]
            rows.append(
                _row(sid, cand, seed, run, line, corpora[cv], sources[cv], scores, rule, version,
                     data_dir)
            )  # fmt: skip
    io.guard_new(out)
    io.write_jsonl(out, rows)
    cells = ", ".join(
        f"{r} · {LANG_WORD[lang]} {sum(1 for _, x in chosen if (x.route, x.lang) == (r, lang))}"
        for r, lang in CELLS
    )
    say(
        f"wrote {out.as_posix()}: {len(chosen)} samples ({cells}) from {gen}, conditions "
        f"{', '.join(conditions)}; sha256 {io.sha256_file(out)}"
    )
    if short:
        say(f"cells with too few questions: {'; '.join(short)}")
    return out


def _row(
    sid: str, cand: Candidate, seed: Seed, run: Run, line: RunLogLine, records: Records,
    sources: dict, scores: _Scores, rule: str, version: str, data_dir: Path,
) -> dict[str, Any]:  # fmt: skip
    from lexroute.demo import stages

    key = (run.row.run_id, cand.question_id)
    rep = check_citations(line.answer or "", sources, line.context_units)
    counted = scores.citations.get(key)
    if counted is not None and (counted.n_exist, counted.n_in_context) != (
        rep.n_exist, rep.n_in_context,
    ):  # fmt: skip
        raise SampleError(
            f"{run.row.run_id}:{cand.question_id}: the citations score file differs from the "
            f"corpus on this machine (exist {counted.n_exist} vs {rep.n_exist}, in context "
            f"{counted.n_in_context} vs {rep.n_in_context}); rescore citations here"
        )
    ret, cost, ans = scores.retrieval.get(key), scores.cost.get(key), scores.answers[key]
    human = ans.correct_human
    if human is None:
        human = human_grades(version, data_dir).get(key)
    verdict = scores.verdicts.get(key) or {}
    q = getattr(seed.questions, cand.lang)
    return {
        "sample": sid,
        "question_id": cand.question_id,
        "seed_id": cand.seed_id,
        "questions_version": cand.questions_version,
        "lang": cand.lang,
        "level": seed.spec.level,
        "route": cand.route,
        "question": line.question or (q.text if q else ""),
        "condition": run.row.condition,
        "run_id": run.row.run_id,
        "generator": run.row.generator,
        "index_version": run.row.index_version,
        "code_tag": run.row.code_tag,
        "draw": rule,
        "draw_seed": SEED,
        "log": json.loads(line.model_dump_json(by_alias=True)),
        "stages": stages(rebuild(line, records), records),
        "scores": {
            "recall_at_5": ret.recall_at_5 if ret else None,
            "recall_at_10": ret.recall_at_10 if ret else None,
            "citations": [
                {"id": c.cite_id, "exists": c.exists, "in_context": c.in_context}
                for c in rep.checks
            ],
            "points": [p.point for p in seed.stage_a.answer_points],
            "points_verdicts": list(verdict.get("points", [])),
            "legally_wrong": ans.legally_wrong,
            "correct_judge": ans.correct_judge,
            "correct_human": human,
            "tokens_in": cost.tokens_in if cost else None,
            "tokens_out": cost.tokens_out if cost else None,
        },
    }


# Reading the file (the demo) ------------------------------------------------------------------


REQUIRED = ("sample", "question", "lang", "route", "condition", "run_id", "generator",
            "index_version", "stages", "scores", "draw")  # fmt: skip


def read_samples(path: Path) -> list[dict[str, Any]]:
    """The samples file as written; refuses a line without the fields the page needs."""
    if not path.exists():
        raise SampleError(f"{path.as_posix()} not found (make it with lexroute sample demo)")
    out = []
    with open(path, encoding="utf-8") as f:
        for n, raw in enumerate(f, start=1):
            if not raw.strip():
                continue
            x = json.loads(raw)
            gone = [k for k in REQUIRED if k not in x]
            if gone:
                raise SampleError(f"{path.as_posix()} line {n}: no {', '.join(gone)}")
            out.append(x)
    if not out:
        raise SampleError(f"{path.as_posix()} holds no samples")
    return out
