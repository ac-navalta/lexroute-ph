"""The M0 judge dry run: the blind grading sheet and reading the members' grades back
(Build specs: The M0 judge dry run; The M0.2 readings, item 8; Runbook M0.2 step 2).

`sample grading --split m0` draws 40 answers and writes a sheet that names no condition,
generator, run or seed, plus a private key. Each member fills a copy; `report m0` reads the
copies back and gives their agreement as Cohen's kappa.
"""

from __future__ import annotations

import csv
import random
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lexroute import io, registry
from lexroute.eval.readings import M0Runs, m0_runs
from lexroute.eval.scoring import ScoreError, latest_lines
from lexroute.eval.stats import N_RESAMPLES, SEED, cohen_kappa
from lexroute.schemas import RunLogLine, Seed

MAX_POINTS = 4
LEVELS = ("L1", "L2", "L3")
GRADES = ("covered", "partial", "missing")
SHEET_COLUMNS = (
    "answer_id", "question", "answer", "reference",
    *(f"point_{i}" for i in range(1, MAX_POINTS + 1)),
    *(f"grade_{i}" for i in range(1, MAX_POINTS + 1)),
    "legally_wrong", "minutes", "grader", "notes",
)  # fmt: skip
KEY_COLUMNS = (
    "answer_id", "run_id", "question_id", "seed_id", "questions_version", "lang",
    "condition", "generator", "level", "n_points",
)  # fmt: skip


class GradingError(ScoreError):
    """The sample can't be drawn, or a grading copy is not filled in correctly."""


def sheet_path(data_dir: Path, version: str, who: str | None = None) -> Path:
    return data_dir / f"grading_{version}{'_' + who if who else ''}.csv"


# The sample ----------------------------------------------------------------------------------


def level_quota(n: int) -> dict[str, int]:
    """A third per level; the remainder goes to L1 first, then L2 (10 -> 4 / 3 / 3)."""
    base, extra = divmod(n, len(LEVELS))
    return {lv: base + (i < extra) for i, lv in enumerate(LEVELS)}


@dataclass(frozen=True)
class Answer:
    answer_id: str
    line: RunLogLine
    seed: Seed
    questions_version: str
    condition: str
    generator: str


def draw(
    runs: M0Runs,
    logs: dict[str, list[RunLogLine]],
    seeds: dict[str, dict[str, Seed]],
    n_seeds: int = 10,
    conditions: Sequence[str] = ("C1", "C5"),
) -> list[Answer]:
    """The dry-run sample (Build specs: The M0 judge dry run, item 1), shuffled."""
    main = {(r.condition, r.generator, r.questions_version): r for r in runs.main}
    gens = runs.generators
    answered = {k: {x.question_id: x for x in logs[r.run_id]} for k, r in main.items()}

    def complete(qv: str, s: Seed) -> bool:
        qids = [q.question_id for q in (s.questions.EN, s.questions.FIL) if q]
        return len(qids) == 2 and all(
            q in answered.get((c, g, qv), {}) for c in conditions for g in gens for q in qids
        )

    versions = list(dict.fromkeys(r.questions_version for r in runs.main))
    pool: dict[str, list[tuple[str, Seed]]] = defaultdict(list)
    for qv in versions:
        for sid in sorted(seeds[qv]):
            s = seeds[qv][sid]
            if not s.out_of_scope and s.spec.level in LEVELS and complete(qv, s):
                pool[s.spec.level].append((qv, s))
    rng = random.Random(SEED)
    chosen: list[tuple[str, Seed]] = []
    for lv, k in level_quota(n_seeds).items():
        got = sorted(pool[lv], key=lambda t: (t[0], t[1].seed_id))
        rng.shuffle(got)
        if len(got) < k:
            raise GradingError(f"only {len(got)} {lv} seeds have every answer; {k} needed")
        chosen += got[:k]
    out: list[Answer] = []
    ids: set[str] = set()
    for i, (qv, s) in enumerate(chosen):
        if len(s.stage_a.answer_points) > MAX_POINTS:
            raise GradingError(f"{qv}:{s.seed_id} has more than {MAX_POINTS} answer points")
        gen = gens[i % len(gens)]
        for q in (s.questions.EN, s.questions.FIL):
            for c in conditions:
                while (aid := f"{rng.getrandbits(24):06x}") in ids:
                    pass  # pragma: no cover - a repeat in 24 random bits is vanishingly rare
                ids.add(aid)
                out.append(Answer(aid, answered[(c, gen, qv)][q.question_id], s, qv, c, gen))
    rng.shuffle(out)
    return out


def sheet_row(a: Answer) -> dict[str, str]:
    points = [p.point for p in a.seed.stage_a.answer_points]
    row = dict.fromkeys(SHEET_COLUMNS, "")
    row.update(
        answer_id=a.answer_id,
        question=a.line.question or "",
        answer=a.line.answer or "",
        reference=" ".join(f"{i}. {p}" for i, p in enumerate(points, start=1)),
    )
    for i, p in enumerate(points, start=1):
        row[f"point_{i}"] = p
    return row


def key_row(a: Answer) -> dict[str, str]:
    return {
        "answer_id": a.answer_id, "run_id": a.line.run_id, "question_id": a.line.question_id,
        "seed_id": a.seed.seed_id, "questions_version": a.questions_version,
        "lang": a.line.lang, "condition": a.condition, "generator": a.generator,
        "level": a.seed.spec.level, "n_points": str(len(a.seed.stage_a.answer_points)),
    }  # fmt: skip


def _write(path: Path, columns: Sequence[str], rows: Sequence[dict[str, str]]) -> None:
    io.guard_new(path)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:  # utf-8-sig: Excel reads it
        w = csv.DictWriter(f, fieldnames=list(columns))
        w.writeheader()
        w.writerows(rows)


def write_sample(
    version: str,
    step: str = "M0.1",
    n_seeds: int = 10,
    conditions: Sequence[str] = ("C1", "C5"),
    *,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    say: Callable[[str], None] = print,
) -> tuple[Path, Path]:
    """Write the blind sheet and the private key; never overwrite either."""
    sheet, key = sheet_path(data_dir, version), sheet_path(data_dir, version, "key")
    for p in (sheet, key):
        if p.exists():
            raise GradingError(
                f"{p.as_posix()} exists; the sample is drawn once (never overwritten)"
            )
    runs = m0_runs(registry.read(runs_dir / "registry.csv"), step)
    logs = {r.run_id: latest_lines(runs_dir / f"{r.run_id}.jsonl") for r in runs.main}
    seeds = {
        v: {s.seed_id: s for s in io.read_unsealed_seeds(data_dir / f"questions_{v}.jsonl")}
        for v in dict.fromkeys(r.questions_version for r in runs.main)
    }
    answers = draw(runs, logs, seeds, n_seeds, conditions)
    _write(sheet, SHEET_COLUMNS, [sheet_row(a) for a in answers])
    _write(key, KEY_COLUMNS, [key_row(a) for a in answers])
    by = dict.fromkeys(runs.generators, 0)  # in the order the models ran
    for a in answers:
        by[a.generator] += 1
    n_seed = len({(a.questions_version, a.seed.seed_id) for a in answers})
    say(
        f"wrote {sheet.as_posix()}: {len(answers)} answers from {n_seed} seeds "
        f"({', '.join(f'{g} {n // (2 * len(conditions))}' for g, n in by.items())} seeds; "
        f"conditions {', '.join(conditions)}); sha256 {io.sha256_file(sheet)}"
    )
    say(f"wrote {key.as_posix()}: the private key (only the pipeline lead opens it)")
    return sheet, key


# Reading the grades back -------------------------------------------------------------------


def read_sheet(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


@dataclass(frozen=True)
class Grade:
    answer_id: str
    points: tuple[str, ...]
    legally_wrong: bool
    minutes: float

    @property
    def correct(self) -> bool:
        return all(p == "covered" for p in self.points) and not self.legally_wrong


def read_copy(path: Path, key: dict[str, dict[str, str]]) -> dict[str, Grade]:
    """One member's (or the settled) copy, checked against the key; refused with the first
    problems listed when it is not filled in correctly."""
    problems: list[str] = []
    out: dict[str, Grade] = {}
    for n, r in enumerate(read_sheet(path), start=2):
        aid = r.get("answer_id", "")
        if aid not in key:
            problems.append(f"row {n}: answer_id {aid!r} is not in the key")
            continue
        k = int(key[aid]["n_points"])
        pts = tuple(r.get(f"grade_{i}", "").lower() for i in range(1, k + 1))
        bad = [i for i, p in enumerate(pts, start=1) if p not in GRADES]
        if bad:
            problems.append(f"row {n} ({aid}): grade_{bad[0]} must be covered, partial or "
                            "missing")  # fmt: skip
        wrong = r.get("legally_wrong", "").lower()
        if wrong not in ("yes", "no"):
            problems.append(f"row {n} ({aid}): legally_wrong must be yes or no")
        try:
            minutes = float(r.get("minutes", "").replace(",", "."))
        except ValueError:
            minutes = 0.0
        if not minutes > 0:
            problems.append(f"row {n} ({aid}): minutes must be a number above 0")
        out[aid] = Grade(aid, pts, wrong == "yes", minutes)
    if missing := sorted(set(key) - set(out)):
        problems.append(f"{len(missing)} answers missing, e.g. {missing[0]}")
    if problems:
        shown = "; ".join(problems[:5]) + (f"; and {len(problems) - 5} more" if len(problems) > 5
                                           else "")  # fmt: skip
        raise GradingError(f"{path.as_posix()}: {shown}")
    return out


def bootstrap_kappa(
    pairs_by_seed: dict[str, list[tuple[bool, bool]]],
    n_resamples: int = N_RESAMPLES,
    seed: int = SEED,
) -> tuple[float | None, float | None, float | None, int]:
    """kappa on correct/incorrect with a percentile 95% interval drawing seeds; resamples where
    kappa is undefined are left out and counted."""

    def kappa(groups: list[list[tuple[bool, bool]]]) -> float | None:
        flat = [p for g in groups for p in g]
        return cohen_kappa([a for a, _ in flat], [b for _, b in flat])

    keys = sorted(pairs_by_seed)
    items = [pairs_by_seed[k] for k in keys]
    est = kappa(items)
    if not items:
        return None, None, None, 0
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(items), size=(n_resamples, len(items)))
    values = [kappa([items[i] for i in row]) for row in draws]
    ok = [v for v in values if v is not None]
    if not ok:
        return est, None, None, n_resamples
    low, high = np.quantile(ok, [0.025, 0.975])
    return est, float(low), float(high), n_resamples - len(ok)


def _k(x: float | None) -> str:
    return "–" if x is None else f"{x:.2f}"


def dry_run_section(
    version: str, data_dir: Path = Path("data"), n_resamples: int = N_RESAMPLES
) -> list[str] | None:
    """The members' half of the judge dry run; None before the sample is drawn."""
    key_path = sheet_path(data_dir, version, "key")
    if not key_path.exists():
        return None
    key = {r["answer_id"]: r for r in read_sheet(key_path)}
    out = ["## Judge dry run: the members", ""]
    copies = sorted(
        p for p in data_dir.glob(f"grading_{version}_*.csv")
        if p.stem.rsplit("_", 1)[1] not in ("key", "settled")
    )  # fmt: skip
    if not copies:
        return out + [f"The sample is drawn ({len(key)} answers); no member's copy yet "
                      f"(`{sheet_path(data_dir, version, '<initials>').as_posix()}`)."]  # fmt: skip
    grades = {p.stem.rsplit("_", 1)[1]: read_copy(p, key) for p in copies}
    body = []
    for who, g in grades.items():
        n_ok = sum(x.correct for x in g.values())
        mins = sum(x.minutes for x in g.values()) / len(g)
        body.append([who, str(len(g)), f"{round(100 * n_ok / len(g))}% ({n_ok}/{len(g)})",
                     f"{mins:.1f}"])  # fmt: skip
    out += ["Correct = every point covered and nothing legally wrong.", ""]
    out += ["| member | graded | correct | minutes per answer |", "| --- | --- | --- | --- |"]
    out += ["| " + " | ".join(r) + " |" for r in body]
    names = list(grades)
    split: list[str] = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            ga, gb = grades[a], grades[b]
            ids = sorted(key)
            agree = sum(ga[x].correct == gb[x].correct for x in ids)
            out += [
                "",
                f"**{a} and {b}:** agree on correct/incorrect for {agree} of {len(ids)}",
                "",
            ]
            out += [
                "| answers | κ | 95% interval | resamples left out |",
                "| --- | --- | --- | --- |",
            ]
            for label, keep in (("all", None), ("EN", "EN"), ("FIL", "FIL")):
                by_seed: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
                for x in ids:
                    if keep is None or key[x]["lang"] == keep:
                        s = f"{key[x]['questions_version']}:{key[x]['seed_id']}"
                        by_seed[s].append((ga[x].correct, gb[x].correct))
                est, low, high, left = bootstrap_kappa(by_seed, n_resamples)
                interval = "–" if low is None else f"{_k(low)} to {_k(high)}"
                out.append(f"| {label} | {_k(est)} | {interval} | {left} |")
            differ = [x for x in ids if ga[x].correct != gb[x].correct]
            split += differ
            points_only = sum(
                1 for x in ids if ga[x].correct == gb[x].correct and
                (ga[x].points != gb[x].points or ga[x].legally_wrong != gb[x].legally_wrong)
            )  # fmt: skip
            out += ["", f"- To settle ({len(differ)}): " + (", ".join(differ) or "none"),
                    "- Agree on correct but differ in a point grade or legally_wrong: "
                    f"{points_only}"]  # fmt: skip
    settled_path = sheet_path(data_dir, version, "settled")
    if settled_path.exists():
        settled = read_copy(settled_path, key)
        n_ok = sum(x.correct for x in settled.values())
        out += ["", f"**Settled copy:** {len(settled)} answers, correct "
                f"{round(100 * n_ok / len(settled))}% ({n_ok}/{len(settled)})"]  # fmt: skip
    elif split:
        out += ["", f"No settled copy yet (`{settled_path.as_posix()}`)."]
    return out


# The judge against the settled grade (readings item 9) ----------------------------------------

BARS = (0.70, 0.60, 0.10)  # P4.4: overall, Filipino, Filipino no lower than English minus this


def judge_section(
    version: str,
    data_dir: Path = Path("data"),
    scores_dir: Path = Path("scores"),
    n_resamples: int = N_RESAMPLES,
) -> list[str] | None:
    """The judge's grades on the dry-run answers against the settled grade; None until the
    key, the settled copy and the judge's score file all exist."""
    key_path = sheet_path(data_dir, version, "key")
    settled_path = sheet_path(data_dir, version, "settled")
    answers_path = scores_dir / f"answers_{version}.csv"
    if not (key_path.exists() and settled_path.exists() and answers_path.exists()):
        return None
    from lexroute.schemas import AnswerScore

    key = {r["answer_id"]: r for r in read_sheet(key_path)}
    settled = read_copy(settled_path, key)
    judged = {(a.run_id, a.question_id): a.correct_judge
              for a in io.read_csv(answers_path, AnswerScore)}  # fmt: skip
    ids = sorted(key)
    missing = [x for x in ids if (key[x]["run_id"], key[x]["question_id"]) not in judged]
    out = ["## Judge dry run: the judge", ""]
    if missing:
        return out + [f"The judge's score file has no grade for {len(missing)} of the "
                      f"{len(ids)} answers (e.g. {missing[0]}): it left them out."]  # fmt: skip
    j = {x: judged[(key[x]["run_id"], key[x]["question_id"])] for x in ids}
    n_ok = sum(j.values())
    agree = sum(j[x] == settled[x].correct for x in ids)
    out += [f"The judge says correct for {round(100 * n_ok / len(ids))}% ({n_ok}/{len(ids)}); "
            f"it agrees with the settled grade on {agree} of {len(ids)}.", "",
            "| answers | κ judge vs settled | 95% interval | resamples left out |",
            "| --- | --- | --- | --- |"]  # fmt: skip
    kappas: dict[str, float | None] = {}
    for label, keep in (("all", None), ("EN", "EN"), ("FIL", "FIL")):
        by_seed: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
        for x in ids:
            if keep is None or key[x]["lang"] == keep:
                s = f"{key[x]['questions_version']}:{key[x]['seed_id']}"
                by_seed[s].append((j[x], settled[x].correct))
        est, low, high, left = bootstrap_kappa(by_seed, n_resamples)
        kappas[label] = est
        interval = "–" if low is None else f"{_k(low)} to {_k(high)}"
        out.append(f"| {label} | {_k(est)} | {interval} | {left} |")
    overall, fil, en = kappas["all"], kappas["FIL"], kappas["EN"]

    def mark(ok: bool | None) -> str:
        return "–" if ok is None else "meets" if ok else "misses"

    out += [
        "",
        "P4.4's bars, as a first look (the decision is made at P4.4, on dev, against "
        "the law students):",  # fmt: skip
        f"- overall κ ≥ {BARS[0]:.2f}: {mark(None if overall is None else overall >= BARS[0])}",
        f"- Filipino κ ≥ {BARS[1]:.2f}: {mark(None if fil is None else fil >= BARS[1])}",
        f"- Filipino ≥ English − {BARS[2]:.2f}: "
        f"{mark(None if fil is None or en is None else fil >= en - BARS[2])}",
    ]
    return out
