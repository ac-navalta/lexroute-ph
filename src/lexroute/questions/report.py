"""P2.4 check report and P2.4a writer report (Build specs: Pilot decision rules, item 1).

Both are Markdown cards in `docs/cards/`, written from the seed file alone, so anyone can
rerun them. The writer report applies the MS2 rule: a writer is used if it clears all five
bars on its own seeds (Design, How the models are chosen).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from lexroute.eval.stats import cohen_kappa, wilson
from lexroute.questions import now
from lexroute.questions.checks import CHECK_NAMES
from lexroute.schemas import Rating, Seed

STATUSES = ("PASS", "REGENERATE", "RELABEL", "DROP")
BANDS = ("low", "mid", "high")

# The five writer bars (frozen; Build specs, Every tunable number).
BAR_FIRST_TRY = 0.60  # at least
BAR_TRIES = 2.0  # at most
BAR_BAND = 0.80  # at least
BAR_REJECTED = 0.15  # at most, per language
BAR_EQUIVALENT = 0.85  # at least


def pct(x: float | None) -> str:
    return "–" if x is None else f"{100 * x:.0f}%"


def share(n: int, d: int) -> float | None:
    return n / d if d else None


# Settling the blind ratings (Build specs: M0-scale rating tabs) ---------------------------


@dataclass(frozen=True)
class Settled:
    naturalness_en: str | None
    naturalness_fil: str | None
    equivalent: bool | None
    needs_third: tuple[str, ...]  # the items the first two raters disagree on

    @property
    def naturalness(self) -> str | None:
        """The worse of the two languages."""
        vals = [self.naturalness_en, self.naturalness_fil]
        if None in vals:
            return None
        return max(vals, key=("pass", "fix", "reject").index)


def _settle_naturalness(values: list[str | None]) -> tuple[str | None, bool]:
    """(settled value, needs a third vote). Reject vs not-reject by majority; a non-reject is
    `fix` if any of its raters said fix."""
    given = [v for v in values if v is not None]
    if len(given) < 2:
        return None, False
    first_two = given[:2]
    rejects = [v == "reject" for v in first_two]
    if rejects[0] != rejects[1] and len(given) < 3:
        return None, True
    votes = given[:3] if rejects[0] != rejects[1] else first_two
    if sum(v == "reject" for v in votes) * 2 > len(votes):
        return "reject", False
    keep = [v for v in votes if v != "reject"]
    return ("fix" if "fix" in keep else "pass"), False


def _settle_equivalent(values: list[bool | None]) -> tuple[bool | None, bool]:
    given = [v for v in values if v is not None]
    if len(given) < 2:
        return None, False
    if given[0] == given[1]:
        return given[0], False
    if len(given) < 3:
        return None, True
    return sum(given[:3]) >= 2, False


def settle(ratings: list[Rating]) -> Settled:
    """Settle up to three raters' judgments, in the order the ratings were given."""
    en, need_en = _settle_naturalness([r.naturalness_en for r in ratings])
    fil, need_fil = _settle_naturalness([r.naturalness_fil for r in ratings])
    eq, need_eq = _settle_equivalent([r.equivalent for r in ratings])
    needs = tuple(
        n
        for n, flag in (
            ("naturalness_en", need_en),
            ("naturalness_fil", need_fil),
            ("equivalent", need_eq),
        )
        if flag
    )
    return Settled(en, fil, eq, needs)


# The writer report ----------------------------------------------------------------------


@dataclass
class WriterBars:
    writer: str
    n_seeds: int
    first_try: float | None
    tries: float | None
    n_accepted: int
    band: float | None
    rejected_en: float | None
    rejected_fil: float | None
    equivalent: float | None
    n_rated: int
    strict_equivalent: float | None = None  # the M0 rerun's comparison with v0b (RG-03)
    # (successes, out of) behind each share, for the intervals the report prints.
    counts: dict[str, tuple[int, int]] = field(default_factory=dict)

    def results(self) -> list[tuple[str, str, bool | None]]:
        """(bar, value, cleared) for the five bars; cleared is None when not measured yet."""

        def ok(value, test):
            return None if value is None else test(value)

        rej = (
            None
            if self.rejected_en is None or self.rejected_fil is None
            else max(self.rejected_en, self.rejected_fil)
        )
        return [
            (
                "First-try pass (≥ 60%)",
                pct(self.first_try),
                ok(self.first_try, lambda v: v >= BAR_FIRST_TRY),
            ),
            (
                "Tries per accepted seed (≤ 2.0)",
                "–" if self.tries is None else f"{self.tries:.2f}",
                ok(self.tries, lambda v: v <= BAR_TRIES),
            ),
            (
                "Filipino in band within two tries (≥ 80%)",
                pct(self.band),
                ok(self.band, lambda v: v >= BAR_BAND),
            ),
            (
                "Rejected as unnatural, each language (≤ 15%)",
                f"EN {pct(self.rejected_en)}, FIL {pct(self.rejected_fil)}",
                ok(rej, lambda v: v <= BAR_REJECTED),
            ),
            (
                "Pairs equivalent (≥ 85%)",
                pct(self.equivalent),
                ok(self.equivalent, lambda v: v >= BAR_EQUIVALENT),
            ),
        ]

    @property
    def clears(self) -> bool | None:
        res = [c for _, _, c in self.results()]
        if False in res:
            return False
        return None if None in res else True


def writer_bars(seeds: list[Seed], writer: str) -> WriterBars:
    mine = [s for s in seeds if s.spec.writer == writer]
    checked = [s for s in mine if s.checks.by_try]
    first = share(sum(s.checks.by_try[0].status == "PASS" for s in checked), len(checked))
    accepted = [s for s in mine if s.checks.status == "PASS"]
    tries = (sum(len(s.checks.by_try) for s in accepted) / len(accepted)) if accepted else None
    banded = [s for s in checked if any(t.band_match is not None for t in s.checks.by_try[:2])]
    band = share(sum(any(t.band_match for t in s.checks.by_try[:2]) for s in banded), len(banded))
    settled = [settle(s.review.ratings) for s in mine]
    en = [x.naturalness_en for x in settled if x.naturalness_en]
    fil = [x.naturalness_fil for x in settled if x.naturalness_fil]
    eq = [x.equivalent for x in settled if x.equivalent is not None]
    strict = [
        x.equivalent and not any(_background_only(r.notes) for r in s.review.ratings)
        for s, x in zip(mine, settled, strict=True)
        if x.equivalent is not None
    ]
    return WriterBars(
        writer=writer,
        n_seeds=len(mine),
        first_try=first,
        tries=tries,
        n_accepted=len(accepted),
        band=band,
        rejected_en=share(sum(v == "reject" for v in en), len(en)),
        rejected_fil=share(sum(v == "reject" for v in fil), len(fil)),
        equivalent=share(sum(eq), len(eq)),
        n_rated=min(len(en), len(fil), len(eq)),
        strict_equivalent=share(sum(strict), len(strict)),
        counts={
            "First-try pass": (
                sum(s.checks.by_try[0].status == "PASS" for s in checked),
                len(checked),
            ),
            "Filipino in band within two tries": (
                sum(any(t.band_match for t in s.checks.by_try[:2]) for s in banded),
                len(banded),
            ),
            "Rejected as unnatural, English": (sum(v == "reject" for v in en), len(en)),
            "Rejected as unnatural, Filipino": (sum(v == "reject" for v in fil), len(fil)),
            "Pairs equivalent": (sum(eq), len(eq)),
        },
    )


BAR_NAMES = (
    "first-try pass",
    "tries per accepted seed",
    "Filipino in band",
    "rejected as unnatural",
    "pairs equivalent",
)
BACKGROUND_ONLY = "background only:"


def _background_only(note: str | None) -> bool:
    """RG-03: a rater's *yes* whose two versions differ only in background."""
    return bool(note) and note.strip().casefold().startswith(BACKGROUND_ONLY)


def rerun_of(seeds: list[Seed]) -> tuple[str, str] | None:
    """(the earlier version, the prompt set) when this version is the M0 rerun."""
    for s in seeds:
        if s.provenance.planned_after:
            return s.provenance.planned_after, s.provenance.prompts
    return None


def decision(bars: list[WriterBars], rerun: tuple[str, str] | None = None) -> str:
    """The MS2 rule's decision, in words. Only accepted (PASS) seeds go to raters, so the rule
    waits for every accepted seed's settled ratings. With one writer (a one-writer version)
    the same bars apply to it alone. On the M0 rerun (`rerun`), the rule has no further step:
    the bars are reported and the team decides."""
    accepted = sum(x.n_accepted for x in bars)
    missing = sum(x.n_accepted - x.n_rated for x in bars)
    if missing or not accepted or any(x.clears is None for x in bars):
        return (
            f"Not decided yet: {missing} of {accepted} accepted seeds still need settled "
            "ratings, or a check has not run. Rerun this report when they are in."
        )
    if rerun is not None:
        before, prompts = rerun
        verdicts = []
        for b in bars:
            missed = [n for n, (_, _, c) in zip(BAR_NAMES, b.results(), strict=True) if not c]
            verdicts.append(
                f"{b.writer} clears all five bars"
                if not missed
                else f"{b.writer} misses {', '.join(missed)}"
            )
        return (
            f"rerun of {before} with prompt set {prompts}: {'; '.join(verdicts)}. "
            "The team decides (P2.4a step 3); the rule allows no second revision."
        )
    if len(bars) == 1:
        (only,) = bars
        if only.clears:
            return (
                f"{only.writer} clears all five bars: it writes the full-scale seeds. It is "
                "the only writer in this version, so any second writer must clear the same "
                "bars on its own seeds before it writes any."
            )
        return (
            f"{only.writer} misses a bar: revise the Stage A and B prompts once (new _v2 "
            "files), rerun on 20 new seeds, and the team decides."
        )
    a, b = bars
    if a.clears and b.clears:
        return "Both writers clear all five bars: they write the full-scale seeds half each."
    if a.clears or b.clears:
        win, lose = (a, b) if a.clears else (b, a)
        return (
            f"Only {win.writer} clears all five bars: it writes all full-scale seeds, and "
            f"it rewrites {lose.writer}'s M0 seeds."
        )
    return (
        "Neither writer clears all five bars: revise the Stage A and B prompts once (new "
        "_v2 files), rerun on 20 new seeds, and the team decides."
    )


def band_table(seeds: list[Seed], writer: str) -> list[str]:
    """First-try hits per target band, for the band cut-off check (P2.4a step 4)."""
    rows = []
    for band in BANDS:
        mine = [
            s
            for s in seeds
            if s.spec.writer == writer and s.spec.fil_band_target == band and s.checks.by_try
        ]
        hit = sum(any(t.band_match for t in s.checks.by_try[:2]) for s in mine)
        rows.append(f"| {writer} | {band} | {len(mine)} | {hit} | {pct(share(hit, len(mine)))} |")
    return rows


def who_checks(writers: list[str]) -> str:
    """One sentence on whose LLM checks count, for the reports' headers."""
    if len(writers) == 1:
        return (
            f"This version has one writer, so the LLM checks that count are {writers[0]}'s "
            "own (`--checker own`): no other model checked its seeds."
        )
    return "The LLM checks that count are the other writer's."


def writer_report(seeds: list[Seed], version: str, writers: list[str]) -> str:
    bars = [writer_bars(seeds, w) for w in writers]
    rerun = rerun_of(seeds)
    lines = [
        f"# Writer check: questions {version} (P2.4a, gate G2a)",
        "",
    ]
    if rerun:
        lines += [
            f"**The M0 rerun.** This version was planned after `{rerun[0]}` (`questions plan "
            f"--after {rerun[0]}`) with prompt set `{rerun[1]}`, the one prompt revision the "
            f"rule allows. It is measured on its own {len(seeds)} seeds only, on the same "
            "five bars.",
            "",
        ]
    lines += [
        f"Written by `lexroute questions report --version {version} --by writer` on {now()}, "
        f"from `data/questions_{version}.jsonl` alone. The rule (Design, *How the models are "
        "chosen*, MS2) was fixed before any seed was generated. Each writer is measured on its "
        "own seeds. " + who_checks(writers),
        "",
        "## The five bars",
        "",
        "| Bar | " + " | ".join(writers) + " |",
        "| --- | " + " | ".join("---" for _ in writers) + " |",
    ]
    results = [b.results() for b in bars]
    for i, (name, _, _) in enumerate(results[0]):
        cells = []
        for r in results:
            _, value, cleared = r[i]
            mark = {True: "clears", False: "**misses**", None: "not measured"}[cleared]
            cells.append(f"{value} ({mark})")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "| Seeds / accepted / rated | "
        + " | ".join(f"{b.n_seeds} / {b.n_accepted} / {b.n_rated}" for b in bars)
        + " |",
    ]
    if rerun:
        lines += [
            "",
            f"For comparison with `{rerun[0]}` only (not a bar): "
            + "; ".join(f"{b.writer} {strict_line(b)}" for b in bars)
            + ".",
        ]
    lines += [
        "",
        "## Decision the rule gives",
        "",
        decision(bars, rerun),
        "",
        "People confirm it in the run report; the code only applies the rule.",
        "",
        "## Band hits by target band (cut-off check, P2.4a step 4)",
        "",
        "Keep 0.10 and 0.30 if each writer hits every band within two tries and no band is "
        "nearly empty.",
        "",
        "| Writer | Target band | Seeds checked | In band within two tries | Share |",
        "| --- | --- | --- | --- | --- |",
    ]
    for w in writers:
        lines += band_table(seeds, w)
    lines += ["", "## How sure these numbers are", ""]
    lines += interval_lines(bars)
    lines += ["", "## How far the first two raters agreed", ""]
    lines += agreement_lines(seeds)
    lines += ["", "## How lenient each writer is with its own seeds", ""]
    lines += leniency_lines(seeds, writers)
    return "\n".join(lines) + "\n"


def interval_lines(bars: list[WriterBars]) -> list[str]:
    """Each share with its count and 95% Wilson interval: the range of true shares the count
    is compatible with. The bars are applied to the share itself (the rule was fixed that
    way); the interval shows how much a small batch can tell."""
    rows = [
        "Each share with the count behind it and its 95% interval (Wilson): the range of true "
        "shares this count is compatible with. The bar is applied to the share, as the rule "
        "says; an interval that crosses the bar means a batch this size cannot settle it "
        "alone.",
        "",
        "| Writer | Share | Count | 95% interval |",
        "| --- | --- | --- | --- |",
    ]
    for b in bars:
        for name, (k, n) in b.counts.items():
            ci = wilson(k, n)
            span = "–" if ci is None else f"{100 * ci[0]:.0f}% to {100 * ci[1]:.0f}%"
            rows.append(f"| {b.writer} | {name} | {k} of {n} ({pct(share(k, n))}) | {span} |")
    return rows


def first_two(seed: Seed) -> tuple[Rating, Rating] | None:
    """The seed's first two raters' ratings (its assigned pair; `review.reviewer` lists the
    raters in settling order, the pair first), or None before both have rated."""
    names = (seed.review.reviewer or "").split("+")
    by = {r.rater: r for r in seed.review.ratings}
    if len(names) < 2 or names[0] not in by or names[1] not in by:
        return None
    return by[names[0]], by[names[1]]


def agreement_lines(seeds: list[Seed]) -> list[str]:
    """Agreement between each seed's first two raters, before any settling vote: the share
    of seeds on which they gave the same judgment, and Cohen's kappa (agreement beyond
    chance; undefined, shown as a dash, when a pair gave one and the same answer to every
    seed). Rejects are rare, so kappa on them swings on one or two seeds."""
    pairs: dict[str, list[tuple[Rating, Rating]]] = {}
    for s in seeds:
        two = first_two(s)
        if two is not None:
            pairs.setdefault(f"{two[0].rater}+{two[1].rater}", []).append(two)
    if not pairs:
        return ["Not measured yet: no seed has ratings from two raters."]
    items = (
        ("English: reject or not", lambda r: None if r.naturalness_en is None
         else r.naturalness_en == "reject"),
        ("Filipino: reject or not", lambda r: None if r.naturalness_fil is None
         else r.naturalness_fil == "reject"),
        ("Equivalent: yes or no", lambda r: r.equivalent),
    )  # fmt: skip
    rows = [
        "Before any settling vote. Agreement is the share of seeds on which the two gave the "
        "same judgment; kappa is agreement beyond chance (1 is perfect, 0 is chance; a dash "
        "means it is undefined because the pair gave one answer to every seed). Rejects are "
        "rare, so kappa on them moves a lot with one or two seeds.",
        "",
        "| Raters | Seeds | " + " | ".join(name for name, _ in items) + " |",
        "| --- | --- | " + " | ".join("---" for _ in items) + " |",
    ]
    groups = [*sorted(pairs.items()), ("all pairs", [t for ts in pairs.values() for t in ts])]
    for name, twos in groups:
        cells = []
        for _, get in items:
            both = [(get(a), get(b)) for a, b in twos]
            both = [(x, y) for x, y in both if x is not None and y is not None]
            if not both:
                cells.append("–")
                continue
            xs, ys = [x for x, _ in both], [y for _, y in both]
            k = cohen_kappa(xs, ys)
            agree = share(sum(x == y for x, y in both), len(both))
            cells.append(f"{pct(agree)} (kappa {'–' if k is None else f'{k:.2f}'})")
        rows.append(f"| {name} | {len(twos)} | " + " | ".join(cells) + " |")
    return rows


def planned_level(seed: Seed) -> str:
    """The level the plan gave the seed: a relabelled seed's `spec.level` is L1 now, and its
    history says what it was."""
    for h in seed.history:
        if h.step == "P2.4" and h.change.startswith("relabelled L"):
            return h.change.split()[1]
    return seed.spec.level


def level_lines(seeds: list[Seed]) -> list[str]:
    """What became of the seeds of each planned level and target band. A level or band that
    loses many seeds ends up under-represented, and the seeds that survive are the ones the
    writer found easy, so the losses are reported, not only the survivors."""
    rows = [
        "By the level the plan gave each seed (a relabelled seed counts under its planned "
        "level) and by target band. Seeds that are dropped never reach the raters or a run, "
        "so a level that loses many is thinner than planned.",
        "",
        "| Group | Seeds | PASS | Relabelled to L1 | DROP | Other | Share lost (DROP) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    ins = [s for s in seeds if not s.out_of_scope]
    groups = [(lv, [s for s in ins if planned_level(s) == lv]) for lv in ("L1", "L2", "L3")]
    groups += [(f"band {b}", [s for s in ins if s.spec.fil_band_target == b]) for b in BANDS]
    for name, mine in groups:
        relabelled = sum(planned_level(s) != s.spec.level for s in mine)
        dropped = sum(s.checks.status == "DROP" for s in mine)
        passed = sum(s.checks.status == "PASS" for s in mine)
        other = len(mine) - passed - dropped
        rows.append(
            f"| {name} | {len(mine)} | {passed} | {relabelled} | {dropped} | {other} | "
            f"{pct(share(dropped, len(mine)))} |"
        )
    return rows


def strict_line(b: WriterBars) -> str:
    return (
        f"pairs equivalent, strict, {pct(b.strict_equivalent)}: a *yes* with a rater's "
        f"`{BACKGROUND_ONLY}` note counted as *no* (RG-03)"
    )


def leniency_lines(seeds: list[Seed], writers: list[str]) -> list[str]:
    """Own vs other votes on the same try (recorded at M0 scale with `--checker all`)."""
    rows = [
        "| Writer (own seeds) | Votes compared | Answerable: own yes, other no | "
        "Necessity: own pass, other fail | Agree |",
        "| --- | --- | --- | --- | --- |",
    ]
    any_rows = False
    for w in writers:
        n = lenient_a = lenient_n = agree = 0
        for s in seeds:
            if s.spec.writer != w:
                continue
            by = {(v.checker, v.try_): v for v in s.checks.llm_votes}
            for (checker, t), own in by.items():
                if checker != w:
                    continue
                other = next((v for (c, t2), v in by.items() if c != w and t2 == t), None)
                if other is None:
                    continue
                n += 1
                lenient_a += bool(own.answerable and not other.answerable)
                lenient_n += own.necessity == "pass" and other.necessity == "fail"
                agree += (own.answerable, own.necessity) == (other.answerable, other.necessity)
        if n:
            any_rows = True
            rows.append(f"| {w} | {n} | {lenient_a} | {lenient_n} | {pct(share(agree, n))} |")
    if any_rows:
        return rows
    if len(writers) == 1:
        return [
            f"Not measured: {writers[0]} is the only writer, so there is no other writer's "
            "vote to compare its own with."
        ]
    return ["No own-writer votes recorded (run `check --checker all`)."]


# The check report -----------------------------------------------------------------------


def check_report(
    seeds: list[Seed],
    version: str,
    writers: list[str],
    checker: str,
    oos_hits: dict[str, list[str]],
    failures: list[tuple[str, str]],
) -> str:
    checked = [s for s in seeds if s.checks.status]
    lines = [
        f"# Check report: questions {version} (P2.4)",
        "",
        f"Written by `lexroute questions check --version {version} --checker {checker}` on "
        f"{now()}. Corpus {seeds[0].provenance.corpus_version if seeds else '?'}. "
        f"{len(checked)} of {len(seeds)} seeds have a status. " + who_checks(writers),
        "",
        "## Status",
        "",
        "| Writer | Seeds | " + " | ".join(STATUSES) + " | Not checked |",
        "| --- | --- | " + " | ".join("---" for _ in STATUSES) + " | --- |",
    ]
    for w in [*writers, "all"]:
        mine = [s for s in seeds if w == "all" or s.spec.writer == w]
        c = Counter(s.checks.status for s in mine)
        lines.append(
            f"| {w} | {len(mine)} | " + " | ".join(str(c[x]) for x in STATUSES) + f" | {c[None]} |"
        )
    lines += [
        "",
        "## Pass rate per check (latest try)",
        "",
        "| Check | " + " | ".join(writers) + " | all |",
        "| --- | " + " | ".join("---" for _ in writers) + " | --- |",
    ]
    for name in CHECK_NAMES:
        cells = []
        for w in [*writers, "all"]:
            mine = [s for s in checked if (w == "all" or s.spec.writer == w) and s.checks.by_try]
            applicable = [s for s in mine if _applies(s, name)]
            fails = sum(name in s.checks.by_try[-1].failed for s in applicable)
            cells.append(
                f"{pct(share(len(applicable) - fails, len(applicable)))} "
                f"({len(applicable) - fails}/{len(applicable)})"
            )
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Filipino bands: target × measured",
        "",
        "| Target | low | mid | high | none |",
        "| --- | --- | --- | --- | --- |",
    ]
    for band in BANDS:
        c = Counter(
            s.questions.FIL.cs_band
            for s in checked
            if s.spec.fil_band_target == band and s.questions.FIL
        )
        lines.append(f"| {band} | {c['low']} | {c['mid']} | {c['high']} | {c[None]} |")
    l3 = [s for s in checked if s.provenance.segmentation]
    if l3:
        lines += [
            "",
            "## L3 seeds by decision segmentation (D3)",
            "",
            "| Segmentation | Seeds | PASS |",
            "| --- | --- | --- |",
        ]
        for seg in ("cues", "fallback"):
            mine = [s for s in l3 if s.provenance.segmentation == seg]
            lines.append(
                f"| {seg} | {len(mine)} | {sum(s.checks.status == 'PASS' for s in mine)} |"
            )
    dups = [s for s in seeds if s.checks.near_duplicate_of]
    lines += ["", "## Near-duplicates (bge-m3 cosine ≥ 0.90)", ""]
    lines += [
        f"- {s.seed_id} is a near-duplicate of {s.checks.near_duplicate_of}" for s in dups
    ] or ["None."]
    changed = [
        (s.seed_id, h)
        for s in seeds
        for h in s.history
        if h.step == "P2.4"
        and (h.change.startswith("relabelled") or h.change.startswith("dropped"))
    ]
    lines += ["", "## Relabelled and dropped", ""]
    lines += [f"- {sid}: {h.change}" for sid, h in changed] or ["None."]
    lines += ["", "## What became of each level and band", ""]
    lines += level_lines(seeds)
    lines += [
        "",
        "## Highest overlap with the source (top 10% per language, look at each)",
        "",
        "| Seed | EN | FIL | English question | Filipino question |",
        "| --- | --- | --- | --- | --- |",
    ]
    top = [s for s in seeds if s.checks.overlap_top10]
    for s in sorted(top, key=lambda s: -max(s.checks.overlap_en or 0, s.checks.overlap_fil or 0)):
        lines.append(
            f"| {s.seed_id} | {s.checks.overlap_en:.2f} | {s.checks.overlap_fil:.2f} | "
            f"{_cell(s.questions.EN.text)} | {_cell(s.questions.FIL.text)} |"
        )
    oos = [s for s in seeds if s.out_of_scope and s.questions.EN]
    if oos:
        lines += [
            "",
            "## Out-of-scope questions and their top BM25 hits (a reviewer confirms "
            "nothing governs them)",
            "",
        ]
        for s in oos:
            lines.append(f"- **{s.seed_id}** ({s.spec.topic}): {s.questions.EN.text}")
            for h in oos_hits.get(s.seed_id, ["(no BM25 index on this machine)"]):
                lines.append(f"  - {h}")
    if failures:
        lines += ["", "## LLM checks that failed (rerun `questions check`)", ""]
        lines += [f"- {sid}: {why}" for sid, why in failures]
    return "\n".join(lines) + "\n"


def _applies(seed: Seed, check: str) -> bool:
    if check == "necessity":
        return not seed.out_of_scope and (
            seed.spec.level in ("L2", "L3")
            or "necessity" in seed.checks.by_try[-1].failed
            or seed.checks.status == "RELABEL"
        )
    if check == "answerable":
        return not seed.out_of_scope
    return True


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")
