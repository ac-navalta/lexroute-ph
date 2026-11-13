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
from lexroute.eval.retrieval import score_question
from lexroute.schemas import (
    CitationScore,
    DecisionPassage,
    RegistryRow,
    RetrievalScore,
    RunLogLine,
    Seed,
    StatuteUnit,
)

NO_CUT = 10**9  # the logged lists are already cut to per_list_k; rescoring cuts nothing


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


def pick_runs(reg: Path, runs_dir: Path, run_ids: Sequence[str] | None) -> list[Run]:
    """`--runs`, or every `done` registry row whose split is not test, leaving out the dummy
    row and stub rehearsals (name them with `--runs` to score them)."""
    rows = registry.read(reg)
    if run_ids:
        by_id = {r.run_id: r for r in rows}
        missing = [r for r in run_ids if r not in by_id]
        if missing:
            raise ScoreError(f"not in {reg}: {', '.join(missing)}")
        chosen = [by_id[r] for r in run_ids]
    else:
        chosen = [r for r in rows if r.status == "done" and r.split != "test" and real(r)]
    if not chosen:
        raise ScoreError(f"{reg}: no done runs to score")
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
        cache[version] = {
            s.seed_id: s for s in io.read_jsonl(data_dir / f"questions_{version}.jsonl", Seed)
        }
    return cache[version]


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
                **score_question(line.retrieved, seed.gold.statutes, per_list_k=NO_CUT),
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


def write(
    kind: str,
    version: str,
    run_ids: Sequence[str] | None = None,
    *,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    scores_dir: Path = Path("scores"),
    say: Callable[[str], None] = print,
) -> Path:
    """Write `scores/<kind>_<version>.csv` (kind: retrieval or citations); never overwrite."""
    out = scores_dir / f"{kind}_{version}.csv"
    if out.exists():
        raise ScoreError(f"{out} exists; scores are never overwritten (use a new --version)")
    runs = pick_runs(runs_dir / "registry.csv", runs_dir, run_ids)
    if kind == "retrieval":
        records, model = retrieval_rows(runs, data_dir), RetrievalScore
    else:
        records, model = citation_rows(runs, data_dir), CitationScore
    io.write_csv(out, records, model)
    say(f"wrote {out}: {len(records)} rows from {len(runs)} runs "
        f"({', '.join(r.row.run_id for r in runs)}); sha256 {io.sha256_file(out)}")  # fmt: skip
    return out
