"""The corpus data card (Build specs: Corpus data card; P1.7).

`docs/cards/corpus_card_vN.md` is written once, from a version's output files:
file hashes, counts by source, book and tag, the date window, the fallback rate,
validity status, citing decisions per Code book, and the known gaps. The gaps are
read from the scrape log, from the version's saved listing pages, and from a
re-parse of the saved decision pages with the current code (in memory; nothing
is written). Team decisions about the gaps come from the optional
`docs/cards/corpus_notes_vN.md`, copied in verbatim.

Paths are printed with "/" and the file is written with "\\n" line endings, so
the card reads the same on Windows and Linux.
"""

from __future__ import annotations

import datetime as dt
import statistics
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from lexroute import __version__, io
from lexroute.index import file_hashes
from lexroute.index.sanity import CARDS, statute_strata
from lexroute.schemas import (
    CitationGraph,
    DecisionMeta,
    DecisionPassage,
    ScrapeLogRow,
    SourceRow,
    StatuteUnit,
)

DATA = Path("data")
INDEX = Path("index")
SHORT_PASSAGE = 50  # words
MEMBERS = (
    "Calimlim, Leander Keith A.",
    "Estrella, Eriza Cheyenne B.",
    "Navalta, Anthony Cedric B.",
)
VALIDITY_ORDER = ("in_force", "amended", "repealed", "unverified")
SEGMENTS = ("facts", "issues", "ruling", "other")


def output_files(version: str, data: Path = DATA) -> dict[str, Path]:
    """The files a version's card describes, by role."""
    return {
        "sources": data / "sources.csv",
        "statutes": data / f"statutes_{version}.jsonl",
        "scrape_log": data / f"scrape_log_{version}.csv",
        "metas": data / f"decisions_meta_{version}.jsonl",
        "passages": data / f"decisions_{version}.jsonl",
        "graph": data / f"graph_{version}.json",
    }


def card_path(version: str) -> Path:
    return CARDS / f"corpus_card_{version}.md"


def notes_path(version: str) -> Path:
    return CARDS / f"corpus_notes_{version}.md"


def git_commit() -> str:
    """The short commit of the working tree, with '+changes' if it is dirty."""
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return f"{sha}+changes" if dirty else sha


# Inputs ---------------------------------------------------------------------------


@dataclass
class CorpusFiles:
    version: str
    paths: dict[str, Path]
    sources: list[SourceRow]
    statutes: list[StatuteUnit]
    log: list[ScrapeLogRow]
    metas: list[DecisionMeta]
    passages: list[DecisionPassage]
    graph: CitationGraph


def load(version: str, data: Path = DATA) -> CorpusFiles:
    paths = output_files(version, data)
    missing = [str(p) for p in paths.values() if not p.exists()]
    if missing:
        raise FileNotFoundError("not found: " + ", ".join(missing))
    return CorpusFiles(
        version,
        paths,
        io.read_csv(paths["sources"], SourceRow),
        io.read_jsonl(paths["statutes"], StatuteUnit),
        io.read_csv(paths["scrape_log"], ScrapeLogRow),
        io.read_jsonl(paths["metas"], DecisionMeta),
        io.read_jsonl(paths["passages"], DecisionPassage),
        io.read_json(paths["graph"], CitationGraph),
    )


# Small helpers --------------------------------------------------------------------


def _posix(p: Path) -> str:
    return p.as_posix()


def _table(header: list[str], rows: list[list[object]], right: set[int] | None = None) -> str:
    right = right or set()
    sep = ["---:" if i in right else "---" for i in range(len(header))]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(sep) + " |"]
    lines += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(lines)


def _n(x: int) -> str:
    return f"{x:,}"


def _pct(a: int, b: int) -> str:
    return f"{a / b:.1%}" if b else "n/a"


def _law_of(cite_id: str) -> str:
    return cite_id.split("-", 1)[0]


def statute_groups(statutes: list[StatuteUnit]) -> dict[str, str]:
    """unit_id -> the book group label used in the card (as in the known-item strata)."""
    return statute_strata(statutes)


def _ordered_groups(statutes: list[StatuteUnit], groups: dict[str, str]) -> list[str]:
    return list(dict.fromkeys(groups[s.unit_id] for s in statutes))


# Sections -------------------------------------------------------------------------


def files_section(c: CorpusFiles) -> str:
    rows = []
    for p in c.paths.values():
        card = io.file_card(p)
        rows.append([f"`{_posix(p)}`", _n(p.stat().st_size), _n(card["lines"]), card["sha256"]])
    return "## Files\n\n" + _table(["File", "Bytes", "Lines", "SHA-256"], rows, {1, 2}) + "\n"


def sources_section(c: CorpusFiles) -> str:
    rows = [[s.source_id, s.law, s.url, s.retrieved_at, s.sha256[:12] + "…"] for s in c.sources]
    ok = [r for r in c.log if r.status == "ok"]
    hosts = sorted({r.url.split("/")[2] for r in c.log})
    first = min((r.fetched_at for r in ok), default="n/a")
    last = max((r.fetched_at for r in ok), default="n/a")
    return (
        "## Sources\n\n"
        + _table(["Source", "Law", "URL", "Retrieved", "SHA-256"], rows)
        + "\n\n"
        + f"Decision pages: {_n(len(ok))} saved from {', '.join(hosts)}, fetched between "
        + f"{first} and {last} (`retrieved_at` of each decision; a page saved by an earlier "
        + "version keeps its first fetch time).\n"
    )


def counts_section(c: CorpusFiles) -> str:
    n_split = sum(s.part is not None for s in c.statutes)
    n_articles = len({s.cite_id for s in c.statutes})
    by_law = Counter(s.law for s in c.statutes)
    rows = [
        [f"Statute units, {law}", _n(n), f"{n_articles:,} articles; {n_split} split parts"]
        for law, n in by_law.items()
    ]
    rows.append(["Decision passages", _n(len(c.passages)), f"from {_n(len(c.metas))} decisions"])
    rows.append(["**All units**", _n(len(c.statutes) + len(c.passages)), "what the indexes hold"])
    return "## Counts by source\n\n" + _table(["Source", "Units", "Notes"], rows, {1}) + "\n"


def statutes_section(c: CorpusFiles) -> str:
    groups = statute_groups(c.statutes)
    order = _ordered_groups(c.statutes, groups)
    counts: dict[str, Counter] = {g: Counter() for g in order}
    for s in c.statutes:
        counts[groups[s.unit_id]][s.validity] += 1
    present = [v for v in VALIDITY_ORDER if any(counts[g][v] for g in order)]
    rows = [[g, _n(sum(counts[g].values()))] + [_n(counts[g][v]) for v in present] for g in order]
    total = Counter(s.validity for s in c.statutes)
    rows.append(["**All**", _n(len(c.statutes))] + [_n(total[v]) for v in present])
    notes = sorted(
        {(s.validity, s.validity_note) for s in c.statutes if s.validity_note},
        key=lambda x: (x[0], x[1] or ""),
    )
    note_lines = [
        f"- `{v}` ({sum(1 for s in c.statutes if s.validity_note == n)}): {n}" for v, n in notes
    ]
    verified = total["unverified"] == 0
    status = (
        "**verified**"
        if verified
        else "**first pass** (Build specs: *First-pass statute validity*): the source's own "
        "notes and the Family Code's repealing clause. Every other article is `unverified`; "
        "the full check is done at full scale"
    )
    return (
        "## Statutes by book and validity\n\n"
        + _table(["Book", "Units"] + [f"`{v}`" for v in present], rows, set(range(1, 9)))
        + f"\n\nValidity status: {status}.\n\n"
        + ("Validity notes:\n\n" + "\n".join(note_lines) + "\n" if note_lines else "")
    )


def decisions_section(c: CorpusFiles) -> str:
    m = c.metas
    n = len(m)
    first, last = min(d.date for d in m), max(d.date for d in m)
    by_year = Counter(d.date.year for d in m)
    by_month = Counter(d.date.strftime("%Y-%m") for d in m)
    by_div = Counter(d.division for d in m)
    civil = sum(d.civil_relevance > 0 for d in m)
    criminal = sum(d.criminal_caption for d in m)
    fallback = sum(d.segmentation == "fallback" for d in m)
    tags = [
        [
            "Cites at least one Civil Code article (`civil_relevance` > 0)",
            _n(civil),
            _pct(civil, n),
        ],
        ["Criminal caption (`criminal_caption`)", _n(criminal), _pct(criminal, n)],
        [
            "Segmented by heading cues (`segmentation: cues`)",
            _n(n - fallback),
            _pct(n - fallback, n),
        ],
        ["Fallback segmentation (`segmentation: fallback`)", _n(fallback), _pct(fallback, n)],
    ]
    seg = Counter(p.segment for p in c.passages)
    words = [len(p.text.split()) for p in c.passages]
    short = sum(w < SHORT_PASSAGE for w in words)
    seg_rows = [[s, _n(seg[s]), _pct(seg[s], len(c.passages))] for s in SEGMENTS]
    return (
        "## Decisions\n\n"
        f"- **Date window:** decisions dated {first.isoformat()} to {last.isoformat()}; "
        f"the last date is the end of this version's coverage.\n"
        f"- **By year:** " + "; ".join(f"{y}: {_n(k)}" for y, k in sorted(by_year.items())) + ".\n"
        "- **By division:** "
        + "; ".join(f"{d}: {_n(k)}" for d, k in sorted(by_div.items(), key=lambda x: -x[1]))
        + ".\n"
        f"- **Fallback rate:** {_pct(fallback, n)} ({fallback} of {n} decisions).\n\n"
        "**Tags** (P1.5)\n\n"
        + _table(["Tag", "Decisions", "Share"], tags, {1, 2})
        + "\n\n**By month**\n\n"
        + _table(["Month", "Decisions"], [[k, _n(v)] for k, v in sorted(by_month.items())], {1})
        + "\n\n**Passages by segment**\n\n"
        + _table(["Segment", "Passages", "Share"], seg_rows, {1, 2})
        + "\n\n"
        f"Words per passage: min {min(words)}, median {statistics.median(words):g}, "
        f"max {max(words)}, mean {statistics.fmean(words):.1f}. "
        f"{_n(short)} passages are under {SHORT_PASSAGE} words.\n"
    )


def citing_section(c: CorpusFiles) -> str:
    groups = statute_groups(c.statutes)
    order = _ordered_groups(c.statutes, groups)
    group_of_cite = {s.cite_id: groups[s.unit_id] for s in c.statutes}
    deciding: dict[str, set[str]] = {g: set() for g in order}
    articles: dict[str, set[str]] = {g: set() for g in order}
    unmatched: set[str] = set()
    other_laws: dict[str, set[str]] = {}
    for d in c.metas:
        for cite in d.cites:
            if cite in group_of_cite:
                deciding[group_of_cite[cite]].add(d.cite_id)
                articles[group_of_cite[cite]].add(cite)
            elif cite.startswith("CC-"):
                unmatched.add(cite)
            else:
                other_laws.setdefault(_law_of(cite), set()).add(d.cite_id)
    rows = [[g, _n(len(deciding[g])), _n(len(articles[g]))] for g in order]
    citing_any = {d.cite_id for d in c.metas if any(x in group_of_cite for x in d.cites)}
    rows.append(["**Any book**", _n(len(citing_any)), _n(len(c.graph.article_to_decisions))])
    text = (
        "## Citing decisions per Code book\n\n"
        "A decision counts once in each book it cites, so the books add up to more than "
        "the total.\n\n" + _table(["Book", "Citing decisions", "Articles cited"], rows, {1, 2})
    )
    if other_laws:
        text += "\n\nOther laws cited by decisions: " + "; ".join(
            f"{law}: {_n(len(ds))} decisions" for law, ds in sorted(other_laws.items())
        )
        text += "."
    if unmatched:
        text += (
            f"\n\nCivil Code citations with no unit in the corpus: {', '.join(sorted(unmatched))}."
        )
    g = c.graph
    links = sum(len(v) for v in g.article_to_decisions.values())
    text += (
        f"\n\n**Citation graph** (`graph_{c.version}.json`): {_n(len(g.article_to_decisions))} "
        f"articles cited by {_n(len(g.decision_to_articles))} decisions "
        f"({_n(links)} article–decision links); {_n(len(g.cross_refs))} articles with "
        "cross-references.\n"
    )
    return text


def indexes_section(version: str, index: Path = INDEX) -> str:
    dirs = [d for d in (index / f"bm25_{version}", index / f"dense_{version}") if d.exists()]
    if not dirs:
        return "## Indexes\n\nNo index of this version on the machine that wrote the card.\n"
    rows = []
    for d in dirs:
        for name, size, sha in file_hashes(d):
            rows.append([f"`{_posix(d)}/{name}`", _n(size), sha])
    return (
        "## Indexes\n\n"
        + _table(["File", "Bytes", "SHA-256"], rows, {1})
        + f"\n\nThe known-item check is in `docs/cards/sanity_queries_{version}.md`.\n"
    )


# Known gaps -----------------------------------------------------------------------


@dataclass
class ListingGaps:
    root: str  # where the listing pages were read
    shared: bool  # True for versions that predate per-version listings
    span: tuple[dt.date, dt.date] | None  # dates of the logged rows: the crawl window
    rows: int  # G.R. rows with an HTML page, dated in the span
    no_page: list  # Listing rows with no HTML page
    not_logged: list  # Listing rows with a page but no scrape-log row
    repeated: dict[str, int]  # URL -> times listed, for URLs listed more than once
    missing_pages: list[str] = field(default_factory=list)  # in the dates crawled, not saved
    unread: list[str] = field(default_factory=list)  # G.R. rows the parser cannot read


def listing_gaps(c: CorpusFiles, raw: Path) -> ListingGaps | None:
    """Replay the crawl offline over the saved listing pages; None if none are saved."""
    from lexroute.ingest.pages import ENCODING
    from lexroute.scrape.cache import cache_path
    from lexroute.scrape.decisions import (
        INDEX_URL,
        listings,
        month_urls,
        unavailable,
        unreadable,
        year_urls,
    )

    own = raw / "_listings" / c.version
    root, shared = (own, False) if own.exists() else (raw, True)
    index_file = cache_path(root, INDEX_URL)
    if not index_file.exists():
        return None
    start, end = dt.date(1900, 1, 1), dt.date(2100, 12, 31)
    pages: dict[str, str | None] = {}

    def read(url: str) -> str | None:
        if url not in pages:
            p = cache_path(root, url)
            pages[url] = p.read_bytes().decode(ENCODING) if p.exists() else None
        return pages[url]

    listed, no_page, unread = [], [], []
    for y in year_urls(read(INDEX_URL) or "", start, end):
        year_html = read(y)
        if year_html is None:
            continue
        for mon in month_urls(y, year_html, start, end):
            page = read(mon)
            if page is None:
                continue
            listed += listings(mon, page, start, end)
            no_page += unavailable(mon, page, start, end)
            unread += unreadable(mon, page)
    logged = {r.url for r in c.log}
    # The crawl window is not recorded; the dates of the rows it logged bound it.
    dates = [x.date for x in listed if x.url in logged]
    span = (min(dates), max(dates)) if dates else None
    # The crawl read every year and month page for the dates it logged; one that is not
    # saved (it failed) hides its rows from this check, so it is reported.
    known = dates + [m.date for m in c.metas]
    missing: list[str] = []
    if known:
        lo, hi = min(known), max(known)
        for y in year_urls(read(INDEX_URL) or "", lo, hi):
            year_html = read(y)
            if year_html is None:
                missing.append(y)
            else:
                missing += [m for m in month_urls(y, year_html, lo, hi) if read(m) is None]
    if span:
        listed = [x for x in listed if span[0] <= x.date <= span[1]]
        no_page = [x for x in no_page if span[0] <= x.date <= span[1]]
    counts = Counter(item.url for item in listed)
    not_logged = list({item.url: item for item in listed if item.url not in logged}.values())
    return ListingGaps(
        _posix(root),
        shared,
        span,
        len(listed),
        no_page,
        not_logged,
        {u: k for u, k in counts.items() if k > 1},
        missing,
        unread,
    )


@dataclass
class ReparseDiff:
    commit: str
    errors: list[tuple[str, str]]
    meta_changes: dict[str, list[str]]  # cite_id -> changed fields
    decisions_only_old: list[str]
    decisions_only_new: list[str]
    passages_changed: dict[str, int]  # cite_id -> old passages not reproduced exactly
    passages_new: dict[str, int]  # cite_id -> new passages not in the old file
    pages: int


def reparse_diff(c: CorpusFiles, commit: str) -> ReparseDiff:
    """Re-parse the saved pages with the current code, in memory, and compare."""
    from lexroute.ingest.segments import ingest_decisions

    res = ingest_decisions(c.log)
    old_m = {m.cite_id: io.to_dict(m) for m in c.metas}
    new_m = {m.cite_id: io.to_dict(m) for m in res.metas}
    meta_changes = {
        cid: [k for k in old_m[cid] if old_m[cid][k] != new_m[cid].get(k)]
        for cid in old_m.keys() & new_m.keys()
    }
    old_p = {p.unit_id: io.to_dict(p) for p in c.passages}
    new_p = {p.unit_id: io.to_dict(p) for p in res.passages}
    changed: Counter = Counter(
        rec["cite_id"] for uid, rec in old_p.items() if new_p.get(uid) != rec
    )
    added: Counter = Counter(rec["cite_id"] for uid, rec in new_p.items() if uid not in old_p)
    return ReparseDiff(
        commit,
        res.errors,
        {k: v for k, v in sorted(meta_changes.items()) if v},
        sorted(old_m.keys() - new_m.keys()),
        sorted(new_m.keys() - old_m.keys()),
        dict(sorted(changed.items())),
        dict(sorted(added.items())),
        sum(r.status == "ok" and bool(r.raw_path) for r in c.log),
    )


def gaps_section(c: CorpusFiles, lg: ListingGaps | None, rd: ReparseDiff | None) -> str:
    out = ["## Known gaps", ""]
    # A rerun retries what failed and appends a row: list a URL only if no row fetched it,
    # once, with its latest attempt.
    fetched = {r.url for r in c.log if r.status == "ok"}
    latest = {}
    for r in c.log:
        if r.status != "ok" and r.url not in fetched:
            latest[r.url] = r
    failed = list(latest.values())
    out.append("**Scrape log: not fetched**")
    out.append("")
    if failed:
        out.append(
            _table(
                ["G.R.", "Status", "HTTP", "Attempts", "URL"],
                [[r.gr_number, r.status, r.http_code or "", r.attempts, r.url] for r in failed],
            )
        )
    else:
        out.append("None.")
    out += ["", "**Listed on the month pages but not collected**", ""]
    if lg is None:
        out.append("Not checked: no saved listing pages for this version.")
    else:
        where = f"`{lg.root}`"
        if lg.shared:
            where += (
                " (the shared copies: this version has no listing snapshot of its own, because "
                "its crawl predates per-version listings or it was re-parsed from another "
                "version's pages)"
            )
        window = (
            f"dated {lg.span[0].isoformat()} to {lg.span[1].isoformat()} (the span of the rows "
            "in the scrape log; the crawl window itself is not recorded)"
            if lg.span
            else "(no logged row is on the saved pages)"
        )
        out.append(
            f"Read offline from {where}, rows {window}: "
            f"{_n(lg.rows)} G.R. rows with an HTML page, "
            f"{_n(len(lg.repeated))} of them listed more than once"
            + (
                " ("
                + ", ".join(f"{u.rsplit('/', 1)[1]} ×{k}" for u, k in lg.repeated.items())
                + ")"
                if lg.repeated
                else ""
            )
            + "."
        )
        out.append("")
        if lg.missing_pages:
            out.append(
                "Listing pages for the dates crawled that are not saved (the crawl could not "
                f"fetch them, so their rows are not checked): {len(lg.missing_pages)}"
            )
            out += ["", *(f"- {u}" for u in lg.missing_pages), ""]
        if lg.unread:
            out.append(f"G.R. rows the current code cannot read (not fetched): {len(lg.unread)}")
            out += ["", *(f"- {row}" for row in lg.unread), ""]
        if lg.no_page:
            out.append(f"Rows with no HTML page yet (a PDF only; not fetched): {len(lg.no_page)}")
            out.append("")
            out.append(
                _table(
                    ["G.R.", "Date", "Link"],
                    [[x.gr_number, x.date.isoformat(), x.url] for x in lg.no_page],
                )
            )
            out.append("")
        if lg.not_logged:
            out.append(
                f"Rows the current code reads but this version's scrape log does not have: "
                f"{len(lg.not_logged)}"
            )
            out.append("")
            out.append(
                _table(
                    ["G.R.", "Date", "URL"],
                    [[x.gr_number, x.date.isoformat(), x.url] for x in lg.not_logged],
                )
            )
        else:
            saved = " on the saved pages" if lg.missing_pages else ""
            out.append(f"Every row with an HTML page{saved} is in the scrape log.")
    out += [
        "",
        "**Re-parse with the current code**" + (f" (lexroute at `{rd.commit}`)" if rd else ""),
    ]
    if rd is None:
        out += ["", "Not checked."]
    else:
        out.append("")
        out.append(
            f"The {_n(rd.pages)} saved pages were parsed again in memory and compared with "
            f"`decisions_meta_{c.version}.jsonl` and `decisions_{c.version}.jsonl`. "
            "Nothing was written; the version stays as built."
        )
        out.append("")
        n_changed = sum(rd.passages_changed.values())
        lines = [
            f"- Parse failures: {len(rd.errors)}"
            + (": " + "; ".join(f"{u}: {e}" for u, e in rd.errors) if rd.errors else "."),
            f"- Decisions only in the file: {', '.join(rd.decisions_only_old) or 'none'}; "
            f"only in the re-parse: {', '.join(rd.decisions_only_new) or 'none'}.",
            f"- Decisions whose metadata would change: {len(rd.meta_changes)}"
            + (
                ": " + "; ".join(f"{k} ({', '.join(v)})" for k, v in rd.meta_changes.items()) + "."
                if rd.meta_changes
                else "."
            ),
            f"- Passages that would change: {n_changed} of {_n(len(c.passages))}, in "
            f"{len(rd.passages_changed)} decisions"
            + (
                ": " + ", ".join(f"{k} ({v})" for k, v in rd.passages_changed.items()) + "."
                if rd.passages_changed
                else "."
            ),
            f"- New passage IDs in the re-parse: {sum(rd.passages_new.values())}"
            + (
                ": " + ", ".join(f"{k} ({v})" for k, v in rd.passages_new.items()) + "."
                if rd.passages_new
                else "."
            ),
        ]
        out += lines
    return "\n".join(out) + "\n"


def notes_section(path: Path) -> str:
    if not path.exists():
        return f"## Team notes\n\nNone (`{_posix(path)}` does not exist).\n"
    body = path.read_text(encoding="utf-8").strip("\n")
    return f"## Team notes\n\nCopied verbatim from `{_posix(path)}`.\n\n{body}\n"


def review_section() -> str:
    boxes = "\n".join(f"- [ ] {m}" for m in MEMBERS)
    return f"## Review (P1.7: done when all three members have looked it over)\n\n{boxes}\n"


# The card -------------------------------------------------------------------------


def build_card(
    version: str,
    *,
    data: Path = DATA,
    index: Path = INDEX,
    today: dt.date | None = None,
    commit: str | None = None,
    reparse: bool = True,
) -> str:
    c = load(version, data)
    commit = commit or git_commit()
    today = today or dt.datetime.now(dt.UTC).date()
    lg = listing_gaps(c, data / "raw" / "decisions")
    rd = reparse_diff(c, commit) if reparse else None
    head = (
        f"# Corpus card: {version}\n\n"
        f"Runbook step P1.7 (Build specs: *Corpus data card*). Written by `lexroute card "
        f"corpus --version {version}` on {today.isoformat()} with lexroute {__version__} at "
        f"`{commit}`, from this version's output files only.\n"
    )
    sections = [
        head,
        files_section(c),
        sources_section(c),
        counts_section(c),
        statutes_section(c),
        decisions_section(c),
        citing_section(c),
        indexes_section(version, index),
        gaps_section(c, lg, rd),
        notes_section(notes_path(version)),
        review_section(),
    ]
    return "\n".join(s.rstrip("\n") + "\n" for s in sections)
