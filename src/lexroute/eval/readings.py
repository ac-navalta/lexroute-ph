"""The M0.2 readings (Build specs: The M0.2 readings; Runbook M0.2 step 5).

`lexroute report m0` rebuilds `scores/m0_readings_<version>.md` from the registry, the M0.1
logs and the score files each time it runs. It is a report, not data: every number in it can
be recomputed from those files. Sections appear as their score files exist.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from lexroute import io, registry
from lexroute.eval.scoring import ScoreError, latest_lines, real
from lexroute.schemas import RegistryRow, RetrievalScore, RunLogLine, Seed

INSUFFICIENT = "INSUFFICIENT:"
LEVELS = ("L1", "L2", "L3", "all")
LANGS = ("EN", "FIL")
METRICS = ("recall_at_5", "recall_at_10", "ndcg_at_10", "mrr")


@dataclass(frozen=True)
class M0Runs:
    """The step's done runs: the first per condition, generator and questions version is the
    main run; any later one for the same three is a rerun."""

    main: list[RegistryRow]
    reruns: list[RegistryRow]

    @property
    def generators(self) -> list[str]:
        """Generators in the order they first ran."""
        return list(dict.fromkeys(r.generator for r in self.main))


def m0_runs(rows: Iterable[RegistryRow], step: str) -> M0Runs:
    main: dict[tuple[str, str, str], RegistryRow] = {}
    reruns: list[RegistryRow] = []
    for r in rows:
        if r.status != "done" or r.split != "m0" or r.step != step or not real(r):
            continue
        key = (r.condition, r.generator, r.questions_version)
        if key in main:
            reruns.append(r)
        else:
            main[key] = r
    if not main:
        raise ScoreError(f"no done m0 runs with step {step} in the registry")
    return M0Runs(list(main.values()), reruns)


def share(k: int, n: int) -> str:
    return f"{round(100 * k / n)}% ({k}/{n})" if n else "–"


def mean(xs: Sequence[float]) -> str:
    return f"{sum(xs) / len(xs):.2f}" if xs else "–"


def _table(head: Sequence[str], rows: Iterable[Sequence[str]]) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


# Retrieval -----------------------------------------------------------------------------------


def retrieval_section(runs: M0Runs, scores: Sequence[RetrievalScore]) -> list[str]:
    """Recall under C1 and C2 by language and level, Recall@5 for every condition, and the
    identity check (C1 and C2 never depend on the generator)."""
    by_id = {r.run_id: r for r in runs.main}
    gens = runs.generators
    # (condition, generator) -> in-scope score rows of its main runs
    cells: dict[tuple[str, str], list[tuple[str, RetrievalScore]]] = defaultdict(list)
    for s in scores:
        row = by_id.get(s.run_id)
        if row is not None and s.recall_at_5 is not None:
            cells[(row.condition, row.generator)].append((row.questions_version, s))

    def pick(cond: str, gen: str, lang: str | None, level: str) -> list[RetrievalScore]:
        return [
            s for _, s in cells[(cond, gen)]
            if (lang is None or s.lang == lang) and (level == "all" or s.level == level)
        ]  # fmt: skip

    def n_cell(sets: list[list[RetrievalScore]]) -> str:
        ns = [len(x) for x in sets]
        return str(ns[0]) if len(set(ns)) == 1 else "/".join(map(str, ns))

    out = [
        "## Retrieval",
        "",
        "Gold statutes, in-scope questions, main runs only. One Recall@5 / Recall@10 pair per "
        "generator (" + ", ".join(gens) + ").",
        "",
    ]
    head = ["cond", "lang", "level", "n"] + [f"{g} R@5 / R@10" for g in gens]
    body = []
    for cond in ("C1", "C2"):
        for lang in LANGS:
            for level in LEVELS:
                sets = [pick(cond, g, lang, level) for g in gens]
                body.append([cond, lang, level, n_cell(sets)] + [
                    f"{mean([s.recall_at_5 for s in x])} / {mean([s.recall_at_10 for s in x])}"
                    for x in sets
                ])  # fmt: skip
    out += _table(head, body)
    out += ["", "Recall@5 over all in-scope questions, by condition:", ""]
    body = []
    for cond in ("C1", "C2", "C3", "C4", "C5"):
        sets = [pick(cond, g, None, "all") for g in gens]
        body.append([cond, n_cell(sets)] + [mean([s.recall_at_5 for s in x]) for x in sets])
    out += _table(["cond", "n", *gens], body)
    out += ["", "**Identity check** (C1 and C2 search the question as written, so every "
            "generator must get the same scores):", ""]  # fmt: skip
    for cond in ("C1", "C2"):
        per_q: dict[tuple[str, str], dict[str, tuple]] = defaultdict(dict)
        for g in gens:
            for qv, s in cells[(cond, g)]:
                per_q[(qv, s.question_id)][g] = tuple(getattr(s, m) for m in METRICS)
        differ = sorted(
            q for q, by_g in per_q.items()
            if len(by_g) < len(gens) or len(set(by_g.values())) > 1
        )  # fmt: skip
        same = len(per_q) - len(differ)
        line = f"- {cond}: {same} of {len(per_q)} questions the same under all {len(gens)} " \
               "generators"  # fmt: skip
        if differ:
            shown = ", ".join(f"{qv}:{qid}" for qv, qid in differ[:10])
            line += f". **Differ:** {shown}" + (" …" if len(differ) > 10 else "")
        out.append(line)
    return out


# "The sources do not cover it" ----------------------------------------------------------------


def insufficient_section(
    runs: M0Runs, logs: dict[str, list[RunLogLine]], seeds: dict[str, dict[str, Seed]]
) -> list[str]:
    """Per condition and generator: the share of in-scope answers that start INSUFFICIENT:,
    and how many out-of-scope answers do."""
    count: dict[tuple[str, str, bool], list[int]] = defaultdict(lambda: [0, 0])
    for row in runs.main:
        for x in logs[row.run_id]:
            oos = seeds[row.questions_version][x.seed_id].out_of_scope
            c = count[(row.condition, row.generator, oos)]
            c[0] += (x.answer or "").lstrip().startswith(INSUFFICIENT)
            c[1] += 1
    gens = runs.generators
    conds = sorted({r.condition for r in runs.main})
    out = [
        "## Answers that say the sources do not cover the question",
        "",
        f"Answers starting `{INSUFFICIENT}`, main runs. In-scope: the share of in-scope "
        "questions; out-of-scope: how many of those questions (declining is right there).",
        "",
    ]
    head = ["cond"] + [f"{g} in-scope" for g in gens] + [f"{g} out-of-scope" for g in gens]
    body = [
        [cond]
        + [share(*count[(cond, g, False)]) for g in gens]
        + [("{}/{}".format(*count[(cond, g, True)]) if count[(cond, g, True)][1] else "–")
           for g in gens]
        for cond in conds
    ]  # fmt: skip
    return out + _table(head, body)


# The report ------------------------------------------------------------------------------------


def build(
    version: str,
    step: str,
    *,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    scores_dir: Path = Path("scores"),
) -> str:
    runs = m0_runs(registry.read(runs_dir / "registry.csv"), step)
    logs = {r.run_id: latest_lines(runs_dir / f"{r.run_id}.jsonl") for r in runs.main}
    for rid, lines in logs.items():
        if bad := [x.question_id for x in lines if x.error]:
            raise ScoreError(f"{rid} is not done: {len(bad)} questions failed (e.g. {bad[0]})")
    seeds = {
        v: {s.seed_id: s for s in io.read_unsealed_seeds(data_dir / f"questions_{v}.jsonl")}
        for v in dict.fromkeys(r.questions_version for r in runs.main)
    }
    out = [
        f"# M0.2 readings ({version})",
        "",
        f"Rebuilt by `lexroute report m0 --version {version} --step {step}` from "
        "`runs/registry.csv`, the run logs and the score files below. Design evidence, not "
        "thesis results.",
        "",
        f"- Main runs: {len(runs.main)} ({', '.join(runs.generators)}; questions "
        f"{', '.join(seeds)}); reruns: {len(runs.reruns)} (not used in these tables)",
    ]
    ret_path = scores_dir / f"retrieval_{version}.csv"
    sections: list[list[str]] = []
    if ret_path.exists():
        out.append(f"- `{ret_path}` sha256 {io.sha256_file(ret_path)}")
        sections.append(retrieval_section(runs, io.read_csv(ret_path, RetrievalScore)))
    else:
        out.append(f"- `{ret_path}` not found: run `lexroute score retrieval --version "
                   f"{version} --step {step}` for the retrieval reading")  # fmt: skip
    sections.append(insufficient_section(runs, logs, seeds))
    for sec in sections:
        out += ["", *sec]
    return "\n".join(out) + "\n"


def write(
    version: str,
    step: str = "M0.1",
    *,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    scores_dir: Path = Path("scores"),
    say: Callable[[str], None] = print,
) -> Path:
    """Write (or rewrite) `scores/m0_readings_<version>.md` and print it."""
    text = build(version, step, data_dir=data_dir, runs_dir=runs_dir, scores_dir=scores_dir)
    out = scores_dir / f"m0_readings_{version}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    say(text)
    say(f"wrote {out}")
    return out
