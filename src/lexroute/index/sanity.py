"""The known-item index check (Build specs: Known-item index check; P1.6).

No hand-written questions: units are drawn per stratum with the project seed and
each is searched with its own text (units mapped to `cite_id`, first occurrence kept).
* BM25: the first 12 words must rank the unit in the top 5.
* Dense: the whole indexed text must rank the unit first (self-retrieval), which
  shows each row is its own unit's embedding. The dense first-12-words results are a
  diagnostic: an opening that says little about its unit is findable by exact words,
  not by meaning (user decision, 2026-11-04).

The report `docs/cards/sanity_queries_vN.md` has a preamble, the sample, and one
section per check. A rerun adds only the missing sections (the dense ones, from
Colab); written sections are kept as they are and never recomputed, and it refuses
if the preamble or the sample would differ.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from lexroute.eval.retrieval import cite_ranking
from lexroute.schemas import DecisionPassage, StatuteUnit

QUERY_WORDS = 12
MIN_WORDS = 3 * QUERY_WORDS
TOP = 5
SELF_TOP = 1  # the dense self-retrieval bar
DEPTH = 100
BM25, DENSE, SELF = "BM25", "Dense", "Dense self-retrieval"  # report sections
GATING = (BM25, SELF)  # the checks that decide pass or fail; DENSE is a diagnostic
PER_STRATUM = 4  # M0; full scale uses 8
# An opening that this many units of other cite_ids contain word for word (quoted text,
# such as a statute's elements) can't be a fair top-TOP known item (added 2026-11-05).
QUOTED_LIMIT = TOP
CARDS = Path("docs") / "cards"


# Strata and sample ------------------------------------------------------------


def statute_strata(statutes: Sequence[StatuteUnit]) -> dict[str, str]:
    """unit_id -> stratum: '<law> Book <book>'; units with no book before a law's first
    book are '<law> preliminary (no book)', after its last book '<law> final (no book)';
    a law with no books at all is one stratum, '<law>'."""
    by_law: dict[str, list[StatuteUnit]] = {}
    for s in statutes:
        by_law.setdefault(s.law, []).append(s)
    out: dict[str, str] = {}
    for law, units in by_law.items():
        booked = [i for i, s in enumerate(units) if s.book]
        for i, s in enumerate(units):
            if s.book:
                out[s.unit_id] = f"{law} Book {s.book}"
            elif not booked:
                out[s.unit_id] = law
            elif i < booked[0]:
                out[s.unit_id] = f"{law} preliminary (no book)"
            elif i > booked[-1]:
                out[s.unit_id] = f"{law} final (no book)"
            else:
                out[s.unit_id] = f"{law} between books (no book)"
    return out


def passage_stratum(p: DecisionPassage) -> str:
    return f"decision {p.segment}"


def opening(text: str, n: int = QUERY_WORDS) -> str:
    """The first n words, as printed (words split on whitespace)."""
    return " ".join(text.split()[:n])


def quoted_in(openings: set[tuple[str, ...]], rows) -> dict[tuple[str, ...], set[str]]:
    """For each opening (a run of BM25 tokens), the cite_ids of every unit whose tokens
    contain that run unbroken. `rows` are (unit_id, cite_id, stratum, text). Openings are
    found by their first two tokens, so each unit is scanned once."""
    from lexroute.index.bm25 import tokenize

    by_pair: dict[tuple[str, str], list[tuple[str, ...]]] = {}
    for op in openings:
        if len(op) >= 2:
            by_pair.setdefault((op[0], op[1]), []).append(op)
    found: dict[tuple[str, ...], set[str]] = {op: set() for op in openings}
    for _, cite_id, _, text in rows:
        toks = tokenize(text)
        for i in range(len(toks) - 1):
            for op in by_pair.get((toks[i], toks[i + 1]), ()):
                if tuple(toks[i : i + len(op)]) == op:
                    found[op].add(cite_id)
    return found


@dataclass(frozen=True)
class SampleItem:
    unit_id: str
    cite_id: str
    stratum: str
    words: int
    query: str


@dataclass
class Sample:
    items: list[SampleItem]
    eligible: dict[str, int]  # stratum -> eligible units
    total: dict[str, int]  # stratum -> all units


def draw_sample(
    statutes: Sequence[StatuteUnit],
    passages: Sequence[DecisionPassage],
    per_stratum: int,
    seed: int,
) -> Sample:
    if per_stratum < 1:
        raise ValueError("per_stratum must be at least 1")
    strata = statute_strata(statutes)
    rows = [(s.unit_id, s.cite_id, strata[s.unit_id], s.text) for s in statutes] + [
        (p.unit_id, p.cite_id, passage_stratum(p), p.text) for p in passages
    ]
    cites_by_opening: dict[str, set[str]] = {}
    for _, cite_id, _, text in rows:
        cites_by_opening.setdefault(opening(text).casefold(), set()).add(cite_id)

    from lexroute.index.bm25 import tokenize

    total: dict[str, int] = {}
    passed: list[tuple[str, str, str, str, tuple[str, ...]]] = []
    for unit_id, cite_id, stratum, text in rows:
        total[stratum] = total.get(stratum, 0) + 1
        if len(text.split()) < MIN_WORDS or len(cites_by_opening[opening(text).casefold()]) > 1:
            continue
        passed.append((unit_id, cite_id, stratum, text, tuple(tokenize(opening(text)))))
    quoted = quoted_in({p[4] for p in passed}, rows)

    candidates: dict[str, list[SampleItem]] = {s: [] for s in total}
    for unit_id, cite_id, stratum, text, toks in passed:
        if len(toks) < 2 or len(quoted[toks] - {cite_id}) >= QUOTED_LIMIT:
            continue
        candidates[stratum].append(
            SampleItem(unit_id, cite_id, stratum, len(text.split()), opening(text))
        )

    rng = random.Random(seed)
    items: list[SampleItem] = []
    for stratum in sorted(candidates):
        pool = sorted(candidates[stratum], key=lambda it: it.unit_id)
        picked = pool if len(pool) <= per_stratum else rng.sample(pool, per_stratum)
        items += sorted(picked, key=lambda it: it.unit_id)
    return Sample(items, {k: len(v) for k, v in candidates.items()}, total)


# Check ------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    item: SampleItem
    rank: int | None  # rank of the unit's own cite_id, or None if not in the top DEPTH units
    top: list[str]  # the first TOP cite_ids
    bar: int = TOP  # the unit passes at this rank or better

    @property
    def passed(self) -> bool:
        return self.rank is not None and self.rank <= self.bar


def run_check(
    sample: Sequence[SampleItem],
    search: Callable[[str, int], Sequence[str]],
    *,
    bar: int = TOP,
    query: Callable[[SampleItem], str] | None = None,
) -> list[Outcome]:
    """`search(query, depth)` returns ranked unit_ids, best first. The query is the item's
    first words unless `query` gives another (the whole text, for self-retrieval)."""
    out = []
    for item in sample:
        cites = cite_ranking(search(query(item) if query else item.query, DEPTH))
        rank = cites.index(item.cite_id) + 1 if item.cite_id in cites else None
        out.append(Outcome(item, rank, cites[:TOP], bar))
    return out


@dataclass
class IndexResult:
    name: str  # BM25, DENSE or SELF
    path: str  # e.g. index/bm25_v0b
    size: int
    expected_size: int
    ids_match: bool
    settings: str
    outcomes: list[Outcome]
    gate: bool = True  # False: a diagnostic, reported but not the index's pass bar
    intro: str | None = None  # a paragraph under the section heading
    note: str = ""  # for a diagnostic: where the pass bar is
    own_scores: dict[str, float] | None = None  # unit_id -> similarity with its own row

    @property
    def misses(self) -> list[Outcome]:
        return [o for o in self.outcomes if not o.passed]

    @property
    def passed(self) -> bool:
        return self.size == self.expected_size and self.ids_match and not self.misses


# Report -----------------------------------------------------------------------


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def preamble(version: str, n_statutes: int, n_passages: int, per_stratum: int, seed: int) -> str:
    return (
        f"# Index sanity check: {version}\n\n"
        "The known-item check of runbook step P1.6 (Build specs: *Known-item index check*), "
        f"written by `lexroute index sanity --version {version}`. No question is hand-written: "
        "each sampled unit is searched with its own first words and must rank in its own "
        f"top {TOP}.\n\n"
        f"- **Corpus:** `statutes_{version}.jsonl` ({n_statutes:,} units) and "
        f"`decisions_{version}.jsonl` ({n_passages:,} passages): "
        f"{n_statutes + n_passages:,} units.\n"
        f"- **Sample:** {per_stratum} units per stratum, seed {seed}. A unit is eligible with "
        f"at least {MIN_WORDS} words and an opening no unit with another `cite_id` shares.\n"
        f"- **Query:** the unit's first {QUERY_WORDS} words, as printed.\n"
        f"- **Pass:** the unit's `cite_id` ranks {TOP} or better among the top {DEPTH} units, "
        "mapped to `cite_id` with the first occurrence kept.\n"
    )


def sample_section(sample: Sample) -> str:
    lines = [
        "## Sample",
        "",
        "| Stratum | Units | Eligible | Drawn |",
        "| --- | ---: | ---: | ---: |",
    ]
    drawn: dict[str, int] = {}
    for it in sample.items:
        drawn[it.stratum] = drawn.get(it.stratum, 0) + 1
    for stratum in sorted(sample.total):
        lines.append(
            f"| {stratum} | {sample.total[stratum]:,} | {sample.eligible.get(stratum, 0):,} "
            f"| {drawn.get(stratum, 0)} |"
        )
    lines.append(
        f"| **All** | {sum(sample.total.values()):,} | {sum(sample.eligible.values()):,} "
        f"| {len(sample.items)} |"
    )
    lines += ["", "| # | Unit | Stratum | Words | Query |", "| ---: | --- | --- | ---: | --- |"]
    for n, it in enumerate(sample.items, 1):
        lines.append(f"| {n} | `{it.unit_id}` | {it.stratum} | {it.words} | {_cell(it.query)} |")
    return "\n".join(lines) + "\n"


def index_section(r: IndexResult) -> str:
    n = len(r.outcomes)
    passed = n - len(r.misses)
    size_ok = r.size == r.expected_size and r.ids_match
    size_note = "OK" if size_ok else "MISMATCH"
    if r.size == r.expected_size and not r.ids_match:
        size_note += " (same count, different unit IDs or order)"
    lines = [f"## {r.name} (`{r.path}`)", ""]
    if r.intro:
        lines += [r.intro, ""]
    lines += [
        f"- **Index size:** {r.size:,} entries for {r.expected_size:,} corpus units: {size_note}.",
        f"- **Settings:** {r.settings}.",
        f"- **Passed:** {passed} of {n} ({passed / n:.1%})." if n else "- **Passed:** no sample.",
    ]
    if r.misses:
        lines.append("- **Misses:**")
        for o in r.misses:
            where = f"rank {o.rank}" if o.rank else f"not in the top {DEPTH}"
            lines.append(f"  - `{o.item.unit_id}` ({o.item.stratum}): {where}")
    else:
        lines.append("- **Misses:** none.")
    if r.gate:
        lines.append(f"- **Check:** {'passed' if r.passed else 'NOT passed'}.")
    else:
        lines.append(f"- **Check:** a diagnostic, not this index's pass bar{r.note}.")
    scores = r.own_scores
    if scores is None:
        lines += ["", f"| # | Unit | Rank | Top {TOP} `cite_id`s |", "| ---: | --- | ---: | --- |"]
    else:
        lines += [
            "",
            f"| # | Unit | Rank | Similarity with its own row | Top {TOP} `cite_id`s |",
            "| ---: | --- | ---: | ---: | --- |",
        ]
    for i, o in enumerate(r.outcomes, 1):
        rank = str(o.rank) if o.rank else f">{DEPTH}"
        uid = o.item.unit_id
        if scores is None:
            lines.append(f"| {i} | `{uid}` | {rank} | {', '.join(o.top)} |")
        else:
            sim = f"{scores[uid]:.4f}" if uid in scores else "n/a"
            lines.append(f"| {i} | `{uid}` | {rank} | {sim} | {', '.join(o.top)} |")
    return "\n".join(lines) + "\n"


def section_check(section: str) -> bool | None:
    """True or False from a written section's '- **Check:**' line; None for a diagnostic."""
    for line in section.splitlines():
        if line.startswith("- **Check:** "):
            verdict = line[len("- **Check:** ") :]
            if verdict.startswith("passed"):
                return True
            if verdict.startswith("NOT passed"):
                return False
    return None


# Writing without changing what is already there ----------------------------------

SECTION_ORDER = ("Sample", BM25, DENSE, SELF)


def split_sections(text: str) -> tuple[str, dict[str, str]]:
    """(preamble, {section name: section text}) for a report; a section starts at '## '."""
    head, sections, name, buf = "", {}, None, []
    for line in text.splitlines(keepends=True):
        if line.startswith("## "):
            if name is None:
                head = "".join(buf)
            else:
                sections[name] = "".join(buf)
            name, buf = line[3:].split(" (", 1)[0].strip(), [line]
        else:
            buf.append(line)
    if name is None:
        head = "".join(buf)
    else:
        sections[name] = "".join(buf)
    return head, sections


def _join(head: str, sections: dict[str, str]) -> str:
    names = sorted(sections, key=lambda s: SECTION_ORDER.index(s) if s in SECTION_ORDER else 99)
    return head.rstrip("\n") + "\n\n" + "\n".join(sections[s].rstrip("\n") + "\n" for s in names)


@dataclass
class Merge:
    text: str  # what the file should hold
    added: list[str]
    kept: list[str]  # old sections this run could not recompute, kept verbatim
    unchanged: bool


def merge_report(old: str | None, head: str, sections: dict[str, str]) -> Merge:
    """Combine a new report with an existing one. Raises ValueError if any part already
    written would change; old sections this run did not compute are kept verbatim."""
    if old is None:
        return Merge(_join(head, sections), list(sections), [], False)
    old_head, old_sections = split_sections(old)
    changed = []
    if old_head.rstrip("\n") != head.rstrip("\n"):
        changed.append("preamble")
    for name, body in sections.items():
        if name in old_sections and old_sections[name].rstrip("\n") != body.rstrip("\n"):
            changed.append(name)
    if changed:
        raise ValueError(
            "the existing report would change in: "
            + ", ".join(changed)
            + "; a written section is never changed (new corpus or settings need a new version)"
        )
    kept = [n for n in old_sections if n not in sections]
    added = [n for n in sections if n not in old_sections]
    merged = dict(old_sections)
    merged.update({n: sections[n] for n in added})
    return Merge(_join(head, merged), added, kept, not added)
