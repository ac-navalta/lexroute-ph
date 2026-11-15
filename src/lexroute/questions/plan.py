"""P2.1: plan the generation sample (Build specs: M0 seed grid, M0 Code books, Personas,
Out-of-scope topics; Runbook P2.1).

In: a corpus version's statutes, decisions and citation graph, the Code books, the two
writers and the project seed (2026). Out: one seed per row, on the M0 grid, written to
`data/generation_plan_vN.csv` and `data/questions_vN.jsonl`. The same inputs always give the
same two files, byte for byte (no timestamps), so a rerun can be checked by SHA-256.

The draw, in order:

1. Pools per book. L1: Civil Code articles not repealed with at least 20 words. L2: an
   article and an article it cross-references, both eligible. L3: an article and a decision
   citing it, where at least one passage of the decision cites the article (D6).
2. L3 first (the scarcest), then L2, then L1. Every seed gets a different primary article; an
   L3 draw prefers decisions not used yet. A pool smaller than its quota gives what it has,
   and the shortfall is reported.
3. Within each level, seeds are ordered by book and the level's bands are dealt round-robin,
   so each book gets a spread of bands.
4. Writers alternate within each level x band x book cell, each cell starting with the writer
   who has fewer seeds so far, so the totals come out 25 / 25.
5. Question types rotate over the in-scope seeds; personas rotate within each article's Title.
6. Five out-of-scope seeds, one per topic (bands 2 / 2 / 1; writers 3 / 2).
7. Seed IDs are given in a shuffled order, so an ID says nothing about its writer.

The M0 rerun (`--n 20 --after vA --prompts v2`, Build specs: Every tunable number, M0 rerun)
uses its own grid with no out-of-scope seeds, draws no primary article version A used,
prefers decisions version A did not use, and numbers its seeds after version A's. With
prompt set v2, an L3 passage that repeats 12 or more consecutive words of its article
quotes it, so it is left out, and a pair with no other citing passage leaves the pool.
"""

from __future__ import annotations

import csv
import io as _io
import random
import re
from collections import Counter
from dataclasses import dataclass, field

from lexroute.schemas import (
    CitationGraph,
    DecisionMeta,
    DecisionPassage,
    Gold,
    Seed,
    SeedProvenance,
    SeedSpec,
    StatuteUnit,
)

# Build specs, Every tunable number (frozen M0 grid and default books) -------------------

N_IN_SCOPE = 50
N_RERUN = 20
LEVELS = ("L1", "L2", "L3")
BANDS = ("low", "mid", "high")
BOOKS = ("IV", "III", "II")
LEVEL_BANDS = {
    "L1": {"low": 6, "mid": 6, "high": 5},
    "L2": {"low": 6, "mid": 5, "high": 6},
    "L3": {"low": 5, "mid": 6, "high": 5},
}
LEVEL_BOOKS = {
    "L1": {"IV": 7, "III": 5, "II": 5},
    "L2": {"IV": 7, "III": 5, "II": 5},
    "L3": {"IV": 10, "III": 3, "II": 3},
}
RERUN_BANDS = {
    "L1": {"low": 3, "mid": 2, "high": 2},
    "L2": {"low": 2, "mid": 3, "high": 2},
    "L3": {"low": 2, "mid": 2, "high": 2},
}
RERUN_BOOKS = {
    "L1": {"IV": 3, "III": 2, "II": 2},
    "L2": {"IV": 3, "III": 2, "II": 2},
    "L3": {"IV": 4, "III": 1, "II": 1},
}
# n -> (bands per level, books per level, out-of-scope seeds)
GRIDS = {N_IN_SCOPE: (LEVEL_BANDS, LEVEL_BOOKS, True), N_RERUN: (RERUN_BANDS, RERUN_BOOKS, False)}
QUESTION_TYPES = ("definition", "permission", "procedure", "consequence")
MIN_WORDS = 20
L3_PASSAGES = 3
QUOTE_RUN = 12  # Build specs, Every tunable number: L3 quote filter (prompt set v2)
PROMPT_SETS = ("v1", "v2", "v3")
BRIEF_SETS = ("v2", "v3")  # as in questions/__init__.py (this module imports nothing from it)
_WORD = re.compile(r"[^\W_]+")
_SEED_NUM = re.compile(r"^S(\d+)$")

PERSONAS_BY_TITLE: dict[tuple[str, str], tuple[str, ...]] = {
    ("IV", "VI"): ("buyer", "seller"),
    ("IV", "VIII"): ("tenant", "landlord"),
    ("IV", "XI"): ("borrower", "lender"),
    ("II", "II"): ("landowner",),
    ("II", "III"): ("co-owner",),
    ("II", "VII"): ("neighbour",),
    ("II", "VIII"): ("neighbour",),
    ("III", "III"): ("gift recipient",),
    ("III", "IV"): ("relative of someone who died", "widow or widower"),
    ("III", "V"): ("long-time occupant",),
}
PERSONAS_BY_BOOK: dict[str, tuple[str, ...]] = {
    "IV": ("small-business owner", "tenant", "landlord", "buyer", "seller", "borrower", "lender"),
    "II": ("neighbour", "landowner", "co-owner", "farmer"),
    "III": (
        "relative of someone who died",
        "widow or widower",
        "gift recipient",
        "long-time occupant",
    ),
}
OOS_TOPICS: tuple[tuple[str, str], ...] = (
    ("passport renewal", "traveller"),
    ("driver's licence renewal", "driver"),
    ("voter registration", "first-time voter"),
    ("barangay clearance", "job applicant"),
    ("national ID registration", "resident"),
)
OOS_BANDS = ("low", "low", "mid", "mid", "high")

PLAN_COLUMNS = (
    "seed_id",
    "writer",
    "level",
    "source_units",
    "primary_article",
    "persona",
    "question_type",
    "book",
    "topic",
    "fil_band_target",
    "out_of_scope",
    "segmentation",
)


class PlanError(ValueError):
    """The plan's inputs don't fit the grid."""


@dataclass(frozen=True)
class Article:
    cite_id: str
    book: str | None
    title: str | None
    text: str
    repealed: bool
    cross_refs: tuple[str, ...]
    heading: str | None = None

    @property
    def n_words(self) -> int:
        return len(self.text.split())

    @property
    def eligible(self) -> bool:
        return not self.repealed and self.n_words >= MIN_WORDS


def articles_of(statutes: list[StatuteUnit]) -> dict[str, Article]:
    """Civil Code articles, their parts joined in source order."""
    parts: dict[str, list[StatuteUnit]] = {}
    for u in statutes:
        if u.law == "CC":
            parts.setdefault(u.cite_id, []).append(u)
    out = {}
    for cid, units in parts.items():
        units.sort(key=lambda u: u.part or 0)
        first = units[0]
        refs = tuple(dict.fromkeys(r for u in units for r in u.cross_refs if r != cid))
        out[cid] = Article(
            cid,
            first.book,
            first.title,
            "\n".join(u.text for u in units),
            any(u.validity == "repealed" for u in units),
            refs,
            first.heading,
        )
    return out


def _art_key(cite_id: str) -> tuple:
    num = cite_id.split("-", 1)[-1]
    digits = "".join(ch for ch in num if ch.isdigit())
    return (int(digits) if digits else 0, num)


def words(text: str) -> list[str]:
    """Lower-case runs of letters and digits: the unit of the word-run rules."""
    return _WORD.findall(text.casefold())


def shares_run(a: list[str], b: list[str], n: int) -> bool:
    """Whether `a` and `b` share a run of `n` or more consecutive words."""
    if len(a) < n or len(b) < n:
        return False
    grams = {tuple(b[i : i + n]) for i in range(len(b) - n + 1)}
    return any(tuple(a[i : i + n]) in grams for i in range(len(a) - n + 1))


def quotes(article_words: list[str], passage: DecisionPassage) -> bool:
    """Prompt set v2: the passage repeats QUOTE_RUN or more consecutive words of the article."""
    return shares_run(article_words, words(passage.text), QUOTE_RUN)


def l3_passages(
    article: str,
    decision: str,
    passages: list[DecisionPassage],
    article_text: str | None = None,
) -> list[str]:
    """D6: the decision's passages citing the article, at most 3, ruling first. Given the
    article's text (prompt set v2), passages that quote it are left out."""
    mine = [p for p in passages if p.cite_id == decision and article in p.cites]
    if article_text is not None:
        aw = words(article_text)
        mine = [p for p in mine if not quotes(aw, p)]
    ordered = [p for p in mine if p.segment == "ruling"] + [
        p for p in mine if p.segment != "ruling"
    ]
    return [p.unit_id for p in ordered[:L3_PASSAGES]]


@dataclass
class Pools:
    l1: dict[str, list[tuple[str, ...]]] = field(default_factory=dict)
    l2: dict[str, list[tuple[str, ...]]] = field(default_factory=dict)
    l3: dict[str, list[tuple[str, ...]]] = field(default_factory=dict)
    n_articles: dict[str, int] = field(default_factory=dict)
    l3_no_passage: int = 0
    l3_quoting: dict[str, int] | None = None  # prompt set v2: pairs left out per book

    def of(self, level: str) -> dict[str, list[tuple[str, ...]]]:
        return {"L1": self.l1, "L2": self.l2, "L3": self.l3}[level]


def build_pools(
    articles: dict[str, Article],
    graph: CitationGraph,
    passages: list[DecisionPassage],
    books: tuple[str, ...],
    quote_filter: bool = False,
) -> Pools:
    pools = Pools(l3_quoting={b: 0 for b in books} if quote_filter else None)
    by_book = {
        b: sorted(
            (a for a in articles.values() if a.book == b and a.eligible),
            key=lambda a: _art_key(a.cite_id),
        )
        for b in books
    }
    cited_by: dict[tuple[str, str], list[DecisionPassage]] = {}
    for p in passages:
        for c in p.cites:
            cited_by.setdefault((c, p.cite_id), []).append(p)
    for b in books:
        arts = by_book[b]
        pools.n_articles[b] = len(arts)
        pools.l1[b] = [(a.cite_id,) for a in arts]
        l2 = []
        for a in arts:
            refs = list(graph.cross_refs.get(a.cite_id, [])) + list(a.cross_refs)
            for r in dict.fromkeys(refs):
                if r != a.cite_id and r in articles and articles[r].eligible:
                    l2.append((a.cite_id, r))
        pools.l2[b] = l2
        l3 = []
        for a in arts:
            aw = words(a.text) if quote_filter else []
            for d in graph.article_to_decisions.get(a.cite_id, []):
                if (a.cite_id, d) not in cited_by:
                    pools.l3_no_passage += 1
                elif quote_filter and all(quotes(aw, p) for p in cited_by[(a.cite_id, d)]):
                    pools.l3_quoting[b] += 1
                else:
                    l3.append((a.cite_id, d))
        pools.l3[b] = l3
    return pools


@dataclass
class Draft:
    level: str
    book: str | None
    units: tuple[str, ...]
    band: str = ""
    writer: str = ""
    question_type: str = ""
    persona: str = ""
    topic: str | None = None
    segmentation: str | None = None
    stage_a_units: tuple[str, ...] = ()

    @property
    def primary(self) -> str | None:
        return self.units[0] if self.units else None


@dataclass
class Plan:
    seeds: list[Seed]
    pools: Pools
    shortfall: dict[tuple[str, str], int]
    books: tuple[str, ...]
    writers: tuple[str, ...]
    after: str | None = None
    after_primaries: int = 0

    def counts(self, key) -> Counter:
        return Counter(key(s) for s in self.seeds)


def _draw(
    rng: random.Random,
    pool: list[tuple[str, ...]],
    quota: int,
    used: set[str],
    used_decisions: set[str] | None,
) -> list[tuple[str, ...]]:
    """Up to `quota` candidates with unused primary articles; for L3 (`used_decisions` given),
    decisions not used yet come first."""
    cands = sorted(pool, key=lambda c: tuple(_art_key(x) for x in c))
    rng.shuffle(cands)
    chosen: list[tuple[str, ...]] = []
    for fresh_only in (True, False) if used_decisions is not None else (False,):
        for c in cands:
            if len(chosen) == quota:
                return chosen
            if c[0] in used or (fresh_only and c[1] in used_decisions):
                continue
            chosen.append(c)
            used.add(c[0])
            if used_decisions is not None:
                used_decisions.add(c[1])
    return chosen


def _personas_for(article: Article | None, book: str) -> tuple[tuple[str, str], tuple[str, ...]]:
    title = article.title if article else None
    key = (book, title or "")
    if key in PERSONAS_BY_TITLE:
        return key, PERSONAS_BY_TITLE[key]
    return (book, "*"), PERSONAS_BY_BOOK[book]


def make_plan(
    statutes: list[StatuteUnit],
    metas: list[DecisionMeta],
    passages: list[DecisionPassage],
    graph: CitationGraph,
    *,
    corpus_version: str,
    books: tuple[str, ...],
    writers: tuple[str, ...],
    n: int,
    seed: int,
    prompts: str = "v1",
    after: tuple[str, list[Seed], set[str]] | None = None,
) -> Plan:
    """`after` is (version A, its seeds, every primary article its plan named)."""
    if n not in GRIDS:
        raise PlanError(
            f"--n {n}: only the M0 grid (--n {N_IN_SCOPE}) and the rerun grid "
            f"(--n {N_RERUN}) are specified"
        )
    level_bands, level_books, with_oos = GRIDS[n]
    if sorted(books) != sorted(BOOKS):
        raise PlanError(f"--books {','.join(books)}: the M0 grid is set for {','.join(BOOKS)}")
    if not 1 <= len(writers) <= 2 or len(set(writers)) != len(writers):
        raise PlanError("--writers needs one writer, or two different writers")
    if prompts not in PROMPT_SETS:
        raise PlanError(f"--prompts {prompts}: the prompt sets are {', '.join(PROMPT_SETS)}")
    if n == N_RERUN and after is None:
        raise PlanError(f"--n {N_RERUN} is the rerun grid: it needs --after <version>")
    rng = random.Random(seed)
    articles = articles_of(statutes)
    pools = build_pools(articles, graph, passages, BOOKS, quote_filter=prompts in BRIEF_SETS)
    segmentation = {m.cite_id: m.segmentation for m in metas}

    used: set[str] = set()
    used_decisions: set[str] = set()
    first_id = 1
    if after is not None:
        _, before, primaries = after
        used |= primaries | {s.spec.primary_article for s in before if s.spec.primary_article}
        used_decisions |= {u for s in before for u in s.spec.source_units if u.startswith("GR-")}
        nums = [int(m.group(1)) for s in before if (m := _SEED_NUM.match(s.seed_id))]
        first_id = max(nums, default=0) + 1
    n_after_primaries = len(used)
    shortfall: dict[tuple[str, str], int] = {}
    drafts: dict[str, list[Draft]] = {lv: [] for lv in LEVELS}
    for level in ("L3", "L2", "L1"):
        for book in BOOKS:
            quota = level_books[level][book]
            got = _draw(
                rng, pools.of(level)[book], quota, used, used_decisions if level == "L3" else None
            )
            if len(got) < quota:
                shortfall[(level, book)] = quota - len(got)
            for units in got:
                d = Draft(level, book, units)
                if level == "L3":
                    d.segmentation = segmentation.get(units[1])
                    text = articles[units[0]].text if prompts in BRIEF_SETS else None
                    d.stage_a_units = (
                        units[0],
                        *l3_passages(units[0], units[1], passages, text),
                    )
                else:
                    d.stage_a_units = units
                drafts[level].append(d)

    # Bands: dealt round-robin within each level, over seeds ordered by book.
    for level in LEVELS:
        left = dict(level_bands[level])
        turn = 0
        for d in sorted(drafts[level], key=lambda d: BOOKS.index(d.book)):
            for _ in BANDS:
                band = BANDS[turn % 3]
                turn += 1
                if left[band]:
                    break
            d.band = band
            left[band] -= 1

    in_scope = [d for lv in LEVELS for d in drafts[lv]]
    # Writers: alternate within each level x band x book cell.
    totals = Counter({w: 0 for w in writers})
    cells: dict[tuple[str, str, str], list[Draft]] = {}
    for d in in_scope:
        cells.setdefault((d.level, d.band, d.book), []).append(d)
    for key in sorted(
        cells, key=lambda k: (LEVELS.index(k[0]), BANDS.index(k[1]), BOOKS.index(k[2]))
    ):
        cell = sorted(cells[key], key=lambda d: _art_key(d.primary))
        start = min(writers, key=lambda w: (totals[w], writers.index(w)))
        order = [start] + [w for w in writers if w != start]
        for j, d in enumerate(cell):
            d.writer = order[j % len(order)]
            totals[d.writer] += 1

    # Question types rotate; personas rotate within each Title.
    ordered = sorted(
        in_scope,
        key=lambda d: (
            LEVELS.index(d.level),
            BOOKS.index(d.book),
            BANDS.index(d.band),
            _art_key(d.primary),
        ),
    )
    offset = 0  # definition first, so the counts are 13 / 13 / 12 / 12
    persona_turn: Counter = Counter()
    for j, d in enumerate(ordered):
        d.question_type = QUESTION_TYPES[(j + offset) % len(QUESTION_TYPES)]
        key, choices = _personas_for(articles.get(d.primary), d.book)
        d.persona = choices[persona_turn[key] % len(choices)]
        persona_turn[key] += 1

    # Out of scope: one seed per topic; writers 3 / 2 (the first writer gets 3).
    oos = []
    topics = zip(OOS_TOPICS, OOS_BANDS, strict=True) if with_oos else ()
    for j, ((topic, persona), band) in enumerate(topics):
        oos.append(
            Draft(
                "L1",
                None,
                (),
                band=band,
                writer=writers[j % len(writers)],
                persona=persona,
                topic=topic,
                question_type=QUESTION_TYPES[(j + offset) % 4],
            )
        )

    every = ordered + oos
    rng.shuffle(every)
    seeds = []
    for k, d in enumerate(every, first_id):
        # Every statute among the source units, whatever its law (RA9653-9, ROC70-2 at full
        # scale); a decision is not statute gold. This read `startswith("CC-")` until
        # 2026-11-15, which would have dropped a special law's sections without a word.
        statutes_gold = [u for u in d.units if not u.startswith("GR-")]
        seeds.append(
            Seed(
                seed_id=f"S{k:04d}",
                split="m0",
                out_of_scope=d.topic is not None,
                spec=SeedSpec(
                    writer=d.writer,
                    level=d.level,
                    source_units=list(d.units),
                    primary_article=d.primary,
                    persona=d.persona,
                    question_type=d.question_type,
                    book=d.book,
                    topic=d.topic,
                    fil_band_target=d.band,
                ),
                gold=Gold(statutes=statutes_gold),
                provenance=SeedProvenance(
                    corpus_version=corpus_version,
                    prompts=prompts,
                    planned_after=after[0] if after else None,
                    segmentation=d.segmentation,
                    stage_a_units=list(d.stage_a_units),
                ),
            )
        )
    return Plan(
        seeds,
        pools,
        shortfall,
        BOOKS,
        writers,
        after=after[0] if after else None,
        after_primaries=n_after_primaries,
    )


def plan_csv(seeds: list[Seed]) -> str:
    buf = _io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(PLAN_COLUMNS)
    for s in seeds:
        sp = s.spec
        w.writerow(
            [
                s.seed_id,
                sp.writer,
                sp.level,
                ";".join(sp.source_units),
                sp.primary_article or "",
                sp.persona,
                sp.question_type,
                sp.book or "",
                sp.topic or "",
                sp.fil_band_target,
                "true" if s.out_of_scope else "false",
                s.provenance.segmentation or "",
            ]
        )
    return buf.getvalue()


def oos_hits(seeds: list[Seed], index, k1: float, b: float, depth: int = 5) -> list[str]:
    """D7: each out-of-scope topic's top BM25 hits, for the reviewer to confirm."""
    lines = []
    for s in seeds:
        if s.out_of_scope:
            hits = index.search(s.spec.topic, k1, b, depth)
            shown = ", ".join(f"{h.unit_id} ({h.score:.2f})" for h in hits) or "no hits"
            lines.append(f"  {s.spec.topic}: {shown}")
    return lines


def summary(plan: Plan) -> list[str]:
    """The lines `questions plan` prints (counts a person checks against the grid)."""
    ins = [s for s in plan.seeds if not s.out_of_scope]
    oos = [s for s in plan.seeds if s.out_of_scope]
    p = plan.pools
    lines = [
        "eligible articles (not repealed, 20+ words): "
        + ", ".join(f"Book {b} {p.n_articles[b]:,}" for b in plan.books),
    ]
    for lv in LEVELS:
        lines.append(f"pool {lv}: " + ", ".join(f"{b} {len(p.of(lv)[b]):,}" for b in plan.books))
    if p.l3_no_passage:
        lines.append(
            f"  ({p.l3_no_passage} article-decision links left out: "
            "no passage of the decision cites the article)"
        )
    if p.l3_quoting is not None:
        lines.append(
            f"  (prompt set v2: L3 pairs left out because every citing passage quotes "
            f"{QUOTE_RUN}+ words of the article: "
            + ", ".join(f"{b} {p.l3_quoting[b]}" for b in plan.books)
            + ")"
        )
    if plan.after:
        ids = [s.seed_id for s in plan.seeds]
        lines.append(
            f"after {plan.after}: {plan.after_primaries} primary articles not drawn again; "
            f"seed IDs {min(ids)}-{max(ids)}"
        )
    lines.append(f"seeds: {len(plan.seeds)} ({len(ins)} in scope + {len(oos)} out of scope)")
    for lv in LEVELS:
        mine = [s for s in ins if s.spec.level == lv]
        books = Counter(s.spec.book for s in mine)
        bands = Counter(s.spec.fil_band_target for s in mine)
        lines.append(
            f"  {lv}: {len(mine)}  books "
            + " / ".join(f"{b} {books[b]}" for b in plan.books)
            + "  bands "
            + " / ".join(f"{b} {bands[b]}" for b in BANDS)
        )
    w_in = Counter(s.spec.writer for s in ins)
    w_out = Counter(s.spec.writer for s in oos)
    lines.append(
        "writers: " + ", ".join(f"{w} {w_in[w]} + {w_out[w]} out of scope" for w in plan.writers)
    )
    qt = Counter(s.spec.question_type for s in ins)
    lines.append("question types: " + ", ".join(f"{t} {qt[t]}" for t in QUESTION_TYPES))
    per = Counter((s.spec.book, s.spec.persona) for s in ins)
    lines.append(
        "personas: "
        + "; ".join(
            f"{b} {p_} {c}"
            for (b, p_), c in sorted(per.items(), key=lambda x: (BOOKS.index(x[0][0]), x[0][1]))
        )
    )
    seg = Counter(s.provenance.segmentation for s in ins if s.spec.level == "L3")
    lines.append(f"L3 decisions: cues {seg['cues']}, fallback {seg['fallback']}")
    if plan.shortfall:
        lines.append(
            "SHORTFALL: "
            + ", ".join(
                f"{lv} Book {b} short by {k}" for (lv, b), k in sorted(plan.shortfall.items())
            )
        )
    else:
        lines.append("shortfall: none")
    return lines
