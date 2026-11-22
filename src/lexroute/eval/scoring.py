"""The score files from the run logs (Build specs: Score files; Commands by runbook step,
`score retrieval` and `score citations`; P3.7, P7.3, P7.4).

Every number comes from the raw log lines (Testing: Reproducing any reported number):
retrieval is rescored from each line's logged lists, and citations are checked against the
corpus the run used.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from lexroute import io, registry
from lexroute.eval.citations import build_sources, check_citations
from lexroute.eval.retrieval import score_question, search_width
from lexroute.schemas import (
    CitationScore,
    CostScore,
    DecisionPassage,
    RegistryRow,
    RetrievalScore,
    RunLogLine,
    Seed,
    StatuteUnit,
)

NO_CUT = 10**9  # a line with no search list: nothing to cut


class ScoreError(ValueError):
    """The runs or files a score command needs are missing or not finished."""


@dataclass(frozen=True)
class Run:
    row: RegistryRow
    lines: list[RunLogLine]  # the latest line per question


def latest_lines(path: Path) -> list[RunLogLine]:
    """The latest line per question, in the order questions first appear."""
    if not path.exists():
        raise ScoreError(f"{path} not found")
    latest: dict[str, RunLogLine] = {}
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = RunLogLine.model_validate_json(raw)
            latest[line.question_id] = line
    return list(latest.values())


def real(row: RegistryRow) -> bool:
    """Not the P0.3 dummy row and not a stub rehearsal (both say so in `notes`)."""
    notes = row.notes or ""
    return notes != "dummy" and not notes.startswith("backend stub")


def pick_runs(
    reg: Path, runs_dir: Path, run_ids: Sequence[str] | None, step: str | None = None
) -> list[Run]:
    """`--runs`, or every `done` registry row whose split is not test, leaving out the dummy
    row and stub rehearsals (name them with `--runs` to score them); `--step` keeps only the
    rows of that runbook step (M0.2: `--step M0.1`)."""
    if run_ids and step:
        raise ScoreError("give --runs or --step, not both")
    rows = registry.read(reg)
    if run_ids:
        by_id = {r.run_id: r for r in rows}
        missing = [r for r in run_ids if r not in by_id]
        if missing:
            raise ScoreError(f"not in {reg}: {', '.join(missing)}")
        chosen = [by_id[r] for r in run_ids]
    else:
        chosen = [r for r in rows if r.status == "done" and r.split != "test" and real(r)]
        if step:
            chosen = [r for r in chosen if r.step == step]
    if not chosen:
        where = f" with step {step}" if step else ""
        raise ScoreError(f"{reg}: no done runs{where} to score")
    out = []
    for row in chosen:
        if row.split == "test":
            raise ScoreError(f"{row.run_id} is a test-split run; it is scored at P7 (the seal)")
        lines = latest_lines(runs_dir / f"{row.run_id}.jsonl")
        bad = [x.question_id for x in lines if x.error]
        if bad:
            raise ScoreError(f"{row.run_id} is not done: {len(bad)} questions still failed "
                             f"(e.g. {bad[0]}); finish it with run --resume")  # fmt: skip
        out.append(Run(row, lines))
    return out


def _seeds(data_dir: Path, version: str, cache: dict[str, dict[str, Seed]]) -> dict[str, Seed]:
    if version not in cache:
        path = data_dir / f"questions_{version}.jsonl"
        cache[version] = {s.seed_id: s for s in io.read_unsealed_seeds(path)}
    return cache[version]


def changed_questions(runs: Iterable[Run], data_dir: Path) -> list[str]:
    """Question IDs whose text in the seed file differs from the text a run logged: the
    answer was written to the logged text. Lines from before the text was logged are skipped."""
    cache: dict[str, dict[str, Seed]] = {}
    out: list[str] = []
    for run in runs:
        seeds = _seeds(data_dir, run.row.questions_version, cache)
        for line in run.lines:
            seed = seeds.get(line.seed_id)
            q = getattr(seed.questions, line.lang, None) if seed else None
            if line.question is not None and (q is None or q.text != line.question):
                out.append(f"{run.row.run_id}:{line.question_id}")
    return out


def retrieval_rows(runs: Iterable[Run], data_dir: Path) -> list[RetrievalScore]:
    cache: dict[str, dict[str, Seed]] = {}
    out = []
    for run in runs:
        if run.row.condition == "C0":
            continue  # closed book: nothing retrieved
        seeds = _seeds(data_dir, run.row.questions_version, cache)
        for line in run.lines:
            seed = seeds[line.seed_id]
            fil = seed.questions.FIL
            out.append(RetrievalScore(
                run_id=run.row.run_id, question_id=line.question_id, condition=line.condition,
                lang=line.lang, cs_band=fil.cs_band if line.lang == "FIL" and fil else None,
                level=seed.spec.level,
                # Fused exactly as the run fused it: every list at the run's per_list_k.
                **score_question(
                    line.retrieved, seed.gold.statutes,
                    per_list_k=search_width(line.retrieved) or NO_CUT,
                ),
            ))  # fmt: skip
    return out


def citation_rows(runs: Iterable[Run], data_dir: Path) -> list[CitationScore]:
    seed_cache: dict[str, dict[str, Seed]] = {}
    source_cache: dict[str, dict] = {}
    out = []
    for run in runs:
        v = run.row.corpus_version
        if v not in source_cache:
            units: list[StatuteUnit | DecisionPassage] = [
                *io.read_jsonl(data_dir / f"statutes_{v}.jsonl", StatuteUnit),
                *io.read_jsonl(data_dir / f"decisions_{v}.jsonl", DecisionPassage),
            ]
            source_cache[v] = build_sources(units)
        seeds = _seeds(data_dir, run.row.questions_version, seed_cache)
        for line in run.lines:
            rep = check_citations(
                line.answer or "", source_cache[v], line.context_units,
                seeds[line.seed_id].gold.statutes,
            )  # fmt: skip
            out.append(CitationScore(
                run_id=run.row.run_id, question_id=line.question_id, n_cited=rep.n_cited,
                n_exist=rep.n_exist, n_in_force=rep.n_in_force, n_in_context=rep.n_in_context,
                n_supported=rep.n_supported, precision=rep.precision, recall=rep.recall,
            ))  # fmt: skip
    return out


def cost_rows(runs: Iterable[Run]) -> list[CostScore]:
    """One row per run per question, C0 included, from the log line alone (Build specs:
    score commands, Cost). tokens_out counts thinking too: the output a provider bills."""
    return [
        CostScore(
            run_id=run.row.run_id,
            question_id=line.question_id,
            tokens_in=sum(c.tokens_in for c in line.llm_calls),
            tokens_out=sum(c.tokens_out + c.tokens_thinking for c in line.llm_calls),
            llm_calls=len(line.llm_calls),
            retrieval_ops=line.retrieval_ops,
            router_ms=line.router_ms,
            total_ms=line.total_ms,
            gpu_seconds=line.total_ms / 1000,
            pesos=None,
        )  # fmt: skip
        for run in runs
        for line in run.lines
    ]


def write(
    kind: str,
    version: str,
    run_ids: Sequence[str] | None = None,
    *,
    step: str | None = None,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    scores_dir: Path = Path("scores"),
    say: Callable[[str], None] = print,
) -> Path:
    """Write `scores/<kind>_<version>.csv` (kind: retrieval, citations or cost); never
    overwrite."""
    out = scores_dir / f"{kind}_{version}.csv"
    if out.exists():
        raise ScoreError(f"{out} exists; scores are never overwritten (use a new --version)")
    runs = pick_runs(runs_dir / "registry.csv", runs_dir, run_ids, step)
    if kind == "retrieval":
        records, model = retrieval_rows(runs, data_dir), RetrievalScore
    elif kind == "cost":
        records, model = cost_rows(runs), CostScore
    else:
        records, model = citation_rows(runs, data_dir), CitationScore
    io.write_csv(out, records, model)
    say(f"wrote {out}: {len(records)} rows from {len(runs)} runs "
        f"({', '.join(r.row.run_id for r in runs)}); sha256 {io.sha256_file(out)}")  # fmt: skip
    if changed := changed_questions(runs, data_dir):
        say(
            f"note: {len(changed)} questions were edited in the seed file after their run "
            f"(e.g. {changed[0]}); each answer was written to the text in its log line"
        )
    return out
