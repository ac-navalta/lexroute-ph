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

from lexroute import io, registry, router
from lexroute.eval.scoring import ScoreError, latest_lines, real
from lexroute.features import QTYPES, QueryFeatures
from lexroute.schemas import CostScore, RegistryRow, RetrievalScore, RunLogLine, Seed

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


# Cost ----------------------------------------------------------------------------------------

COST_FIELDS = (  # (column, value per row, digits)
    ("seconds", lambda c: c.total_ms / 1000, 1),
    ("calls", lambda c: c.llm_calls, 2),
    ("searches", lambda c: c.retrieval_ops, 2),
    ("tokens in", lambda c: c.tokens_in, 0),
    ("tokens out", lambda c: c.tokens_out, 0),
)
RATIO_TO = "C2"
WITH_RATIO = ("C2", "C3", "C4")


def _avg(rows: Sequence[CostScore], value: Callable[[CostScore], float]) -> float | None:
    return sum(value(c) for c in rows) / len(rows) if rows else None


def _fmt(x: float | None, digits: int) -> str:
    return "–" if x is None else f"{x:,.{digits}f}"


def cost_section(runs: M0Runs, scores: Sequence[CostScore]) -> list[str]:
    """Mean cost per question by generator and condition over every question of the main runs,
    with ratios of means to C2 for C2–C4; then C2's main runs against its reruns."""
    by_run: dict[str, list[CostScore]] = defaultdict(list)
    for c in scores:
        by_run[c.run_id].append(c)

    def rows(rs: Iterable[RegistryRow]) -> list[CostScore]:
        return [c for r in rs for c in by_run[r.run_id]]

    gens = runs.generators
    conds = sorted({r.condition for r in runs.main})
    out = [
        "## Cost",
        "",
        "Mean per question, main runs, every question (out-of-scope included). For C2, C3 and "
        f"C4, `×` is the ratio of that mean to {RATIO_TO}'s. Seconds are the question's wall "
        "time (`total_ms`), one question at a time on one GPU.",
        "",
    ]
    body = []
    for g in gens:
        cells = {k: rows(r for r in runs.main if r.generator == g and r.condition == k)
                 for k in conds}  # fmt: skip
        base = {name: _avg(cells.get(RATIO_TO, []), f) for name, f, _ in COST_FIELDS}
        for k in conds:
            line = [g, k, str(len(cells[k]))]
            for name, f, digits in COST_FIELDS:
                m = _avg(cells[k], f)
                cell = _fmt(m, digits)
                if k in WITH_RATIO and m is not None and base[name]:
                    cell += f" ×{m / base[name]:.2f}"
                line.append(cell)
            body.append(line)
    out += _table(["model", "cond", "n", *(n for n, _, _ in COST_FIELDS)], body)
    seconds = COST_FIELDS[0][1]
    pairs = []
    for g in gens:
        main = rows(r for r in runs.main if r.generator == g and r.condition == RATIO_TO)
        again = rows(r for r in runs.reruns if r.generator == g and r.condition == RATIO_TO)
        pairs.append(f"{g} {_fmt(_avg(main, seconds), 1)} / {_fmt(_avg(again, seconds), 1)}")
    out += ["", f"{RATIO_TO} main runs against reruns, mean seconds (timing noise between two "
            "identical runs): " + " · ".join(pairs)]  # fmt: skip
    return out


# The rule router (C5) ------------------------------------------------------------------------

FIXED = {"R1": "C2", "R2": "C3", "R3": "C4"}  # the fixed-route condition for each route
ROUTES = ("R1", "R2", "R3")


def logged_features(raw: dict) -> QueryFeatures:
    """The query features back from a log line's `features` (`Features.as_dict`: `qtype` as
    one-hot `qtype_*` columns; the matched words are not logged, and the rule doesn't read
    them)."""
    qtype = next((t for t in QTYPES if raw.get(f"qtype_{t}")), "other")
    return QueryFeatures(
        lang=raw["lang"], cs_ratio=raw["cs_ratio"], n_tokens=raw["n_tokens"],
        n_clauses=raw["n_clauses"], n_connectives=raw["n_connectives"],
        n_legal_terms=raw["n_legal_terms"], has_article_ref=raw["has_article_ref"],
        qtype=qtype,
    )  # fmt: skip


def _band(seed: Seed) -> str:
    """The Filipino question's band, as the seed records it."""
    fil = seed.questions.FIL
    return (fil.cs_band if fil else None) or "no band"


def router_section(
    runs: M0Runs, logs: dict[str, list[RunLogLine]], seeds: dict[str, dict[str, Seed]]
) -> list[str]:
    """C5's routes by language and band and by level, per generator; whether the generators
    agree; why each R3 was chosen; the rule re-applied to the logged features."""
    c5 = [r for r in runs.main if r.condition == "C5"]
    out = ["## The rule router (C5)", ""]
    if not c5:
        return out + ["No C5 main run."]
    gens = list(dict.fromkeys(r.generator for r in c5))
    # generator -> [(key, line, seed)]
    rows: dict[str, list[tuple[tuple[str, str], RunLogLine, Seed]]] = defaultdict(list)
    for r in c5:
        for x in logs[r.run_id]:
            rows[r.generator].append(((r.questions_version, x.question_id), x,
                                      seeds[r.questions_version][x.seed_id]))  # fmt: skip

    def counts(gen: str, keep: Callable[[RunLogLine, Seed], bool]) -> str:
        got = [x.route for _, x, s in rows[gen] if keep(x, s)]
        return " / ".join(str(got.count(k)) for k in ROUTES)

    out += ["Routes as R1 / R2 / R3, main runs. Filipino questions by their seed's band; "
            "English has none.", ""]  # fmt: skip
    groups: list[tuple[str, str, Callable[[RunLogLine, Seed], bool]]] = [
        ("EN", "–", lambda x, s: x.lang == "EN"),
        *(("FIL", b, lambda x, s, b=b: x.lang == "FIL" and _band(s) == b)
          for b in ("low", "mid", "high", "no band")),
        *(("all", lv, lambda x, s, lv=lv: s.spec.level == lv) for lv in ("L1", "L2", "L3")),
        ("all", "all", lambda x, s: True),
    ]  # fmt: skip
    body = []
    for lang, sub, keep in groups:
        cells = [counts(g, keep) for g in gens]
        if lang == "FIL" and sub == "no band" and all(c == "0 / 0 / 0" for c in cells):
            continue
        body.append([lang, sub, *cells])
    out += _table(["lang", "band or level", *gens], body)
    by_gen = {g: {k: x.route for k, x, _ in rows[g]} for g in gens}
    keys = sorted(set().union(*by_gen.values()))
    differ = [k for k in keys if len({by_gen[g].get(k) for g in gens}) > 1]
    out += ["", f"- Same route under all {len(gens)} generators: {len(keys) - len(differ)} of "
            f"{len(keys)} questions" + (
                ". **Differ:** " + ", ".join(f"{qv}:{q}" for qv, q in differ[:10])
                + (" …" if len(differ) > 10 else "") if differ else "")]  # fmt: skip
    for g in gens:
        why = {"connectives only": 0, "words only": 0, "both": 0}
        recheck, bad, as_en, n_fil = 0, [], 0, 0
        for (qv, q), x, _ in rows[g]:
            if x.lang == "FIL":
                n_fil += 1
            if not x.features:
                bad.append(f"{qv}:{q} (no features)")
                continue
            f = logged_features(x.features)
            many = f.n_connectives >= router.COMPLEX_CONNECTIVES
            long = f.n_tokens >= router.COMPLEX_TOKENS
            if x.route == "R3" and (many or long):
                why["both" if many and long else "connectives only" if many else
                    "words only"] += 1  # fmt: skip
            if router.rule_route(f).code == x.route:
                recheck += 1
            else:
                bad.append(f"{qv}:{q}")
            as_en += x.lang == "FIL" and f.lang == "en"
        out.append(
            f"- {g}: why R3: " + ", ".join(f"{k} {v}" for k, v in why.items())
            + f"; the rule gives the logged route for {recheck} of {len(rows[g])}"
            + (" (**differ:** " + ", ".join(bad[:10]) + ")" if bad else "")
            + f"; Filipino questions read as English: {as_en} of {n_fil}"
        )  # fmt: skip
    return out


# Do answers repeat within one load? --------------------------------------------------------


def first_difference(a: str, b: str) -> int:
    """The 1-based position of the first character where two different texts differ."""
    for i, (x, y) in enumerate(zip(a, b, strict=False)):
        if x != y:
            return i + 1
    return min(len(a), len(b)) + 1


def repeat_section(runs: M0Runs, logs: dict[str, list[RunLogLine]]) -> list[str]:
    """Each C5 answer against the same route's fixed-condition answer from the same load."""
    main = {(r.condition, r.generator, r.questions_version): r for r in runs.main}
    reruns = {(r.generator, r.questions_version): r for r in runs.reruns if r.condition == "C2"}

    def by_q(run_id: str) -> dict[str, RunLogLine]:
        return {x.question_id: x for x in logs[run_id]}

    out = [
        "## Do answers repeat within one load?",
        "",
        "Each C5 answer against the answer of the fixed-route run it matches (R1 → C2, R2 → C3, "
        "R3 → C4), same model load. Same means identical text.",
        "",
    ]
    gens = list(dict.fromkeys(r.generator for r in runs.main if r.condition == "C5"))
    if not gens:
        return out + ["No C5 main run."]
    for g in gens:
        same, n, differ = 0, 0, []
        for (cond, gen, qv), c5 in main.items():
            if cond != "C5" or gen != g:
                continue
            fixed = {k: by_q(main[(c, g, qv)].run_id) for k, c in FIXED.items()
                     if (c, g, qv) in main}  # fmt: skip
            again = by_q(reruns[(g, qv)].run_id) if (g, qv) in reruns else {}
            for x in logs[c5.run_id]:
                other = fixed.get(x.route, {}).get(x.question_id)
                if other is None:
                    continue
                n += 1
                a, b = x.answer or "", other.answer or ""
                if a == b:
                    same += 1
                    continue
                note = f"{qv}:{x.question_id} ({x.route}, from character {first_difference(a, b)}"
                if x.route == "R1" and x.question_id in again:
                    note += "; same as C2's rerun: " + (
                        "yes" if (again[x.question_id].answer or "") == a else "no"
                    )
                differ.append(note + ")")
        line = f"- {g}: {same} of {n} identical"
        if differ:
            line += ". **Differ:** " + "; ".join(differ[:10]) + (" …" if len(differ) > 10 else "")
        out.append(line)
    return out


# Decoding (MS4) --------------------------------------------------------------------------------

LOOP_WORDS = 20  # the rule's span (Build specs: Pilot decision rules 2), in words
LOOP_TIMES = 3
LOOP_SHARE = 0.02
SENSITIVITY_WORDS = 10  # reported only; decides nothing
SHOW_LOOPS = 5


def repeated_span(
    text: str, n: int = LOOP_WORDS, times: int = LOOP_TIMES
) -> tuple[str, int] | None:
    """The n-word span (words split on white space, as written) that occurs most often without
    overlapping, if it occurs at least `times` times; else None. Ties: the earliest span."""
    words = text.split()
    starts: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for i in range(len(words) - n + 1):
        starts[tuple(words[i : i + n])].append(i)
    best: tuple[str, int] | None = None
    for span, at in starts.items():
        count, last = 0, -n
        for i in at:
            if i >= last + n:
                count, last = count + 1, i
        if count >= times and (best is None or count > best[1]):
            best = (" ".join(span), count)
    return best


def hit_cap(x: RunLogLine) -> bool:
    return any(c.purpose == "answer" and c.finish_reason == "length" for c in x.llm_calls)


def decoding_section(runs: M0Runs, logs: dict[str, list[RunLogLine]]) -> list[str]:
    """MS4: the share of answers that loop or hit the cap, per generator, and the decision."""
    out = [
        "## Decoding (MS4)",
        "",
        f"An answer loops when a span of {LOOP_WORDS} words (split on white space, as written) "
        f"occurs {LOOP_TIMES} or more times without overlapping; it hit the cap when its answer "
        f"call ended at the token limit (`finish_reason` `length`). Main runs, every condition.",
        "",
    ]
    body, over, shown, loose = [], [], [], []
    for g in runs.generators:
        n = loops = caps = either = n_loose = n_shown = 0
        for r in (r for r in runs.main if r.generator == g):
            for x in logs[r.run_id]:
                text = x.answer or ""
                span, cap = repeated_span(text), hit_cap(x)
                n += 1
                loops += span is not None
                caps += cap
                either += span is not None or cap
                n_loose += repeated_span(text, SENSITIVITY_WORDS) is not None
                if span and n_shown < SHOW_LOOPS:
                    n_shown += 1
                    shown.append(f"- {g} {r.questions_version}:{x.question_id} ({r.condition}): "
                                 f"\"{span[0]}\" ×{span[1]}")  # fmt: skip
        body.append([g, str(n), str(loops), str(caps), share(either, n)])
        if n and either / n > LOOP_SHARE:
            over.append(g)
        loose.append(f"{g} {n_loose}")
    out += _table(["model", "answers", "loop", "cap", "either"], body)
    if shown:
        out += ["", "Looping answers (up to 5 per model), to read by eye:", "", *shown]
    out += ["", "**Decision:** " + (
        f"{', '.join(over)} over 2%: switch to each model card's sampling settings with a fixed "
        "seed per question, and rerun (MS4)" if over
        else "every generator ≤ 2%: keep temperature 0 (greedy)")]  # fmt: skip
    out += ["", f"For information only (decides nothing): answers repeating a "
            f"{SENSITIVITY_WORDS}-word span {LOOP_TIMES}+ times: " + ", ".join(loose)]  # fmt: skip
    return out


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
    logs = {r.run_id: latest_lines(runs_dir / f"{r.run_id}.jsonl")
            for r in [*runs.main, *runs.reruns]}  # fmt: skip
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

    def from_file(kind: str, model: type, section: Callable) -> list[list[str]]:
        path = scores_dir / f"{kind}_{version}.csv"
        if not path.exists():
            out.append(f"- `{path.as_posix()}` not found: run `lexroute score {kind} --version "
                       f"{version} --step {step}` for the {kind} reading")  # fmt: skip
            return []
        out.append(f"- `{path.as_posix()}` sha256 {io.sha256_file(path)}")
        return [section(runs, io.read_csv(path, model))]

    sections = [
        *from_file("retrieval", RetrievalScore, retrieval_section),
        insufficient_section(runs, logs, seeds),  # reads the logs only
        *from_file("cost", CostScore, cost_section),
        router_section(runs, logs, seeds),
        repeat_section(runs, logs),
        decoding_section(runs, logs),
    ]
    from lexroute.eval.grading import dry_run_section, judge_section  # they import this module

    if (dry := dry_run_section(version, data_dir)) is not None:
        sections.append(dry)
    if (j := judge_section(version, data_dir, scores_dir)) is not None:
        sections.append(j)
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
    say(f"wrote {out.as_posix()}")
    return out
