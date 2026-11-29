"""The `lexroute` command and its subcommands (Build specs: Commands by runbook step).

Every command in the spec exists here. Commands that are not built yet print
"not implemented yet" to stderr and exit with status 1. Every command accepts
`--dry-run`; every command that writes data takes `--version`.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

SPLITS = ("train", "dev", "test", "m0")
NOT_IMPLEMENTED = "not implemented yet"


@dataclass(frozen=True)
class Arg:
    flags: tuple[str, ...]
    kwargs: dict = field(default_factory=dict)


VERSION = Arg(("--version",), {"required": True, "help": "data version to write, e.g. v0"})
VERSION_OPT = Arg(("--version",), {"default": "v1", "help": "data version (default v1)"})
SPLIT = Arg(("--split",), {"required": True, "choices": SPLITS})
BACKEND = Arg(
    ("--backend",),
    {
        "choices": ("api", "stub"),
        "default": "api",
        "help": "api: the writers' hosted APIs (default); stub: a rehearsal with no network",
    },
)
LIMIT = Arg(("--limit",), {"type": int, "help": "do at most N seeds; a rerun resumes"})
WRITER = Arg(
    ("--writer",),
    {
        "help": "only this writer's seeds (a key in configs/models.yaml); the other writer's "
        "key is not needed"
    },
)
RATERS = Arg(
    ("--raters",),
    {"help": "with --tab rate: the three members' initials, e.g. CN,LC,EE"},
)
CONFIG = Arg(
    ("--config",),
    {"default": "configs/base.yaml", "help": "config to read (default configs/base.yaml)"},
)


@dataclass(frozen=True)
class Command:
    path: tuple[str, ...]
    step: str
    help: str
    args: tuple[Arg, ...] = ()
    handler: str | None = None  # name of a function in HANDLERS; None means not built


COMMANDS: tuple[Command, ...] = (
    # Setup and corpus
    Command(
        ("registry", "init"),
        "P0.3",
        "create runs/registry.csv",
        (
            Arg(("--path",), {"default": "runs/registry.csv", "help": "registry file"}),
            Arg(("--dummy",), {"action": "store_true", "help": "also add one complete test row"}),
        ),
        handler="registry_init",
    ),
    Command(
        ("scrape", "statutes"),
        "P1.1",
        "download the statutes into data/raw/",
        (VERSION,),
        handler="scrape_statutes",
    ),
    Command(
        ("ingest", "statutes"),
        "P1.2",
        "parse statutes into article units",
        (VERSION,),
        handler="ingest_statutes",
    ),
    Command(
        ("scrape", "decisions"),
        "P1.3",
        "scrape SC decisions in a date window",
        (
            Arg(("--from",), {"dest": "date_from", "required": True, "help": "YYYY-MM-DD"}),
            Arg(("--to",), {"dest": "date_to", "required": True, "help": "YYYY-MM-DD"}),
            VERSION,
        ),
        handler="scrape_decisions",
    ),
    Command(
        ("ingest", "decisions"),
        "P1.4",
        "parse, deduplicate, segment decisions",
        (
            VERSION,
            Arg(
                ("--pages-from",),
                {
                    "metavar": "VERSION",
                    "help": "re-parse another version's saved pages (its scrape log is copied "
                    "to this version); no site is contacted",
                },
            ),
        ),
        handler="ingest_decisions",
    ),
    Command(
        ("ingest", "links"), "P1.5", "citation links and graph", (VERSION,), handler="ingest_links"
    ),
    Command(
        ("index", "build"),
        "P1.6",
        "build the BM25 and dense indexes (dense on Colab)",
        (
            VERSION,
            Arg(
                ("--part",),
                {
                    "choices": ("bm25", "dense", "all"),
                    "default": "all",
                    "help": "which index to build (default all: every missing part that can "
                    "be built here)",
                },
            ),
            CONFIG,
        ),
        handler="index_build",
    ),
    Command(
        ("index", "sanity"),
        "P1.6",
        "run the known-item index check",
        (
            VERSION,
            Arg(
                ("--per-stratum",),
                {"type": int, "default": 4, "help": "units drawn per stratum (default 4)"},
            ),
            CONFIG,
        ),
        handler="index_sanity",
    ),
    Command(
        ("card", "corpus"), "P1.7", "write the corpus data card", (VERSION,), handler="card_corpus"
    ),
    # Questions
    Command(
        ("questions", "plan"),
        "P2.1",
        "plan the generation sample",
        (
            VERSION,
            Arg(("--corpus",), {"required": True, "help": "corpus version to draw from, e.g. v0c"}),
            Arg(("--n",), {"type": int, "required": True, "help": "number of in-scope seeds"}),
            Arg(("--books",), {"required": True, "help": "comma-separated Code books"}),
            Arg(
                ("--writers",),
                {
                    "required": True,
                    "help": "one or two writers' keys in configs/models.yaml, comma-separated",
                },
            ),
            Arg(
                ("--after",),
                {
                    "default": None,
                    "help": "an earlier questions version: draw none of its primary articles "
                    "and number the seeds after its (the M0 rerun)",
                },
            ),
            Arg(
                ("--prompts",),
                {
                    "choices": ("v1", "v2", "v3"),
                    "default": "v1",
                    "help": "the prompt set the seeds use (default v1)",
                },
            ),
            CONFIG,
        ),
        handler="questions_plan",
    ),
    Command(
        ("questions", "reassign"),
        "P2.1",
        "start a new version with one writer, keeping that writer's finished seeds",
        (
            Arg(("--from",), {"dest": "from_version", "required": True, "help": "e.g. v0"}),
            Arg(("--to",), {"dest": "to_version", "required": True, "help": "e.g. v0b"}),
            Arg(
                ("--writer",),
                {"required": True, "help": "the one writer's key in configs/models.yaml"},
            ),
        ),
        handler="questions_reassign",
    ),
    Command(
        ("questions", "stage-a"),
        "P2.2",
        "Stage A: provision to situation",
        (VERSION, BACKEND, LIMIT, WRITER),
        handler="questions_stage_a",
    ),
    Command(
        ("questions", "stage-b"),
        "P2.3",
        "Stage B: situation to questions",
        (VERSION, BACKEND, LIMIT, WRITER),
        handler="questions_stage_b",
    ),
    Command(
        ("questions", "check"),
        "P2.4",
        "run the automatic checks",
        (
            VERSION,
            Arg(
                ("--checker",),
                {
                    "choices": ("other", "all", "own"),
                    "default": "other",
                    "help": "other: the other writer runs the LLM checks (default); all: "
                    "both writers, for the record (M0 scale); own: the seed's own writer, "
                    "for a version with one writer",
                },
            ),
            Arg(("--changed-only",), {"action": "store_true", "help": "only edited rows"}),
            BACKEND,
            LIMIT,
            CONFIG,
        ),
        handler="questions_check",
    ),
    Command(
        ("sheet", "push"),
        "P2.4-P2.9",
        "write the JSONL into the sheet",
        (
            VERSION,
            Arg(("--tab",), {"default": "questions", "choices": ("questions", "review", "rate")}),
            RATERS,
        ),
        handler="sheet_push",
    ),
    Command(
        ("sheet", "pull"),
        "P2.4-P2.9",
        "read the sheet back into the JSONL",
        (
            VERSION,
            Arg(
                ("--tab",),
                {
                    "default": "review",
                    "choices": ("review", "rate", "legal_test", "pooling", "grading"),
                },
            ),
            RATERS,
        ),
        handler="sheet_pull",
    ),
    Command(
        ("questions", "report"),
        "P2.4a",
        "first-batch writer report and the decision its rule gives",
        (
            VERSION,
            Arg(("--by",), {"choices": ("writer",), "default": "writer", "help": "writer"}),
        ),
        handler="questions_report",
    ),
    Command(
        ("questions", "words"),
        "P2.4a",
        "write Filipino questions one word per row for the code-switch hand check, or score one",
        (
            VERSION,
            Arg(("--n",), {"type": int, "default": 50, "help": "questions to draw (default 50)"}),
            Arg(
                ("--score",),
                {
                    "metavar": "FILE",
                    "help": "a hand-tagged copy of the file: print how far the counter and "
                    "the person agree (writes nothing)",
                },
            ),
            CONFIG,
        ),
        handler="questions_words",
    ),
    Command(
        ("questions", "carry"),
        "P2.5",
        "carry M0 seeds whose gold is unchanged into the full-scale set",
        (
            Arg(("--from",), {"dest": "from_version", "required": True, "help": "e.g. v0"}),
            Arg(("--to",), {"dest": "to_version", "required": True, "help": "e.g. v1"}),
        ),
    ),
    Command(("questions", "split"), "P2.5", "assign train/dev/test splits", (VERSION,)),
    Command(("questions", "seal"), "P2.7", "seal the splits and hash the test file", (VERSION,)),
    # Runs, pilots and router
    Command(
        ("run",),
        "P3.9",
        "run conditions on one split (one run, registry row and log per config)",
        (
            Arg(
                ("--config",),
                {
                    "required": True,
                    "action": "append",
                    "help": "configs/cN.yaml; repeat it to run several conditions with one "
                    "model load",
                },
            ),
            SPLIT,
            Arg(("--step",), {"required": True, "help": "the registry row's step, e.g. P3.9"}),
            Arg(
                ("--overlay",),
                {
                    "action": "append",
                    "help": "data versions to merge in, e.g. configs/m0.yaml; repeat it to run "
                    "every --config once per overlay in the same model load",
                },
            ),
            Arg(("--model",), {"help": "the generator, a key in configs/models.yaml"}),
            Arg(
                ("--backend",),
                {
                    "choices": ("vllm", "api", "stub"),
                    "help": "override generator.backend (stub: a rehearsal, no model)",
                },
            ),
            Arg(("--limit",), {"type": int, "help": "the first N questions only (smoke run)"}),
            Arg(("--resume",), {"help": "continue this registered run ID"}),
            Arg(
                ("--sample-seeds",),
                {"type": float, "help": "a stratified share of seeds (P6.3; not built yet)"},
            ),
        ),
        handler="run",
    ),
    Command(
        ("demo",),
        "Demo",
        "the live demo: type a question, see each stage; writes nothing",
        (
            Arg(
                ("--config",),
                {
                    "action": "append",
                    "help": "configs/cN.yaml (default configs/c5.yaml); repeat it to answer "
                    "each question under each condition, with one model load",
                },
            ),
            Arg(
                ("--overlay",),
                {"default": "configs/m0.yaml", "help": "data versions (default configs/m0.yaml)"},
            ),
            Arg(("--model",), {"help": "the generator, a key in configs/models.yaml"}),
            Arg(
                ("--backend",),
                {
                    "choices": ("vllm", "api", "stub"),
                    "help": "override generator.backend (stub: a rehearsal, no model)",
                },
            ),
            Arg(
                ("--question",),
                {
                    "action": "append",
                    "help": "a question to answer (repeatable); without it, type them one "
                    "per line, an empty line to stop",
                },
            ),
            Arg(
                ("--web",),
                {"action": "store_true", "help": "serve the demo as a web page instead"},
            ),
            Arg(("--port",), {"type": int, "default": 8000, "help": "the page's port (8000)"}),
            Arg(
                ("--samples",),
                {
                    "help": "data/demo_samples_<version>.jsonl: built-in samples on the page "
                    "(with --web)"
                },
            ),
        ),
        handler="demo",
    ),
    *(
        Command(("pilot", name), step, f"{name} pilot", (SPLIT,))
        for name, step in (
            ("embedder", "P4.1"),
            ("retrieval", "P4.2"),
            ("generator", "P4.3"),
            ("judge", "P4.4"),
            ("relevance", "P4.4"),
            ("abstain", "P4.5"),
        )
    ),
    Command(
        ("freeze",),
        "P4.6",
        "write the frozen config",
        (Arg(("--out",), {"required": True, "help": "configs/frozen_v1.yaml"}),),
    ),
    Command(
        ("router", "labels"),
        "P5.2",
        "silver labels from route runs",
        (Arg(("--runs",), {"required": True, "help": "comma-separated run IDs"}), VERSION_OPT),
    ),
    Command(
        ("router", "train"),
        "P5.3",
        "train a learned router",
        (
            Arg(("--features",), {"required": True, "help": "complexity or complexity,language"}),
            VERSION_OPT,
        ),
    ),
    Command(("router", "tune-tau"), "P5.4", "tune the escalation threshold", (SPLIT,)),
    Command(("validity",), "P6.2", "experiment validity checks", (SPLIT,)),
    Command(("check-runs",), "P6.4", "completeness and hardware checks", (SPLIT,)),
    # Scoring and analysis
    Command(("pool",), "P7.1", "pool top units for annotation", (SPLIT, VERSION_OPT)),
    *(
        Command(
            ("score", name),
            step,
            f"score {name}",
            (
                VERSION_OPT,
                Arg(("--runs",), {"help": "comma-separated run IDs (default: every done run)"}),
                Arg(("--step",), {"help": "only the done runs of this step, e.g. M0.1"}),
            ),
            handler="score_runs",
        )
        for name, step in (("retrieval", "P7.3"), ("citations", "P7.4"), ("cost", "P7.7"))
    ),
    *(
        Command(("score", name), step, f"score {name}", (VERSION_OPT,))
        for name, step in (
            ("language", "P7.7"),
            ("abstention", "P7.7"),
        )
    ),
    Command(
        ("report", "m0"),
        "M0.2",
        "the M0.2 readings from the M0.1 logs and score files",
        (
            Arg(("--version",), {"default": "m0", "help": "the score files' version (m0)"}),
            Arg(("--step",), {"default": "M0.1", "help": "the M0 run's step (M0.1)"}),
        ),
        handler="report_m0",
    ),
    Command(
        ("score", "answers"),
        "P7.6",
        "score answers with the judge (M0: every M0 answer; Build specs: Judge scoring at M0)",
        (
            VERSION_OPT,
            Arg(("--step",), {"default": "M0.1", "help": "the M0 run's step (M0.1)"}),
            Arg(("--judge",), {"default": "muse-glimmer-30b", "help": "a judging model key"}),
            Arg(("--backend",), {"choices": ("vllm", "stub"), "default": "vllm"}),
            Arg(("--batch",), {"type": int, "default": 64, "help": "answers per batch (64)"}),
            Arg(("--limit",), {"type": int, "help": "the first N answers (the timing sample)"}),
        ),
        handler="score_answers",
    ),
    Command(
        ("sample", "grading"),
        "P7.5",
        "draw the human grading sample (M0: the judge dry run's blind sheet)",
        (
            Arg(("--frac",), {"type": float, "default": 0.10, "help": "P7.5 (not built yet)"}),
            VERSION_OPT,
            Arg(("--split",), {"choices": SPLITS, "help": "m0: the judge dry run (M0.2)"}),
            Arg(("--step",), {"default": "M0.1", "help": "the M0 run's step (M0.1)"}),
            Arg(("--seeds",), {"type": int, "default": 10, "help": "seeds to draw (10)"}),
            Arg(("--conditions",), {"default": "C1,C5", "help": "comma-separated (C1,C5)"}),
        ),
        handler="sample_grading",
    ),
    Command(
        ("sample", "demo"),
        "demo",
        "draw the demo's built-in samples from scored runs (writes them once)",
        (
            Arg(("--version",), {"required": True, "help": "the score files' version (m0)"}),
            Arg(("--step",), {"required": True, "help": "the runs' step (M0.1)"}),
            Arg(
                ("--per-cell",),
                {"type": int, "default": 2, "help": "questions per route and language (2)"},
            ),
            Arg(("--conditions",), {"default": "C1,C5", "help": "comma-separated (C1,C5)"}),
            Arg(("--model",), {"help": "the generator (default: the one with most judged)"}),
        ),
        handler="sample_demo",
    ),
    Command(("oracle",), "P7.8", "derive the C8 oracle rows", (VERSION_OPT,)),
    *(
        Command(("analyze", name), step, f"analysis: {name}")
        for name, step in (
            ("main", "P8.1"),
            ("router", "P8.2"),
            ("gap", "P8.3"),
            ("codeswitch", "P8.4"),
            ("robustness", "P8.5"),
            ("errors", "P8.6"),
        )
    ),
    Command(
        ("reproduce",),
        "any",
        "rescore a table from the raw logs and compare",
        (Arg(("--table",), {"required": True, "help": "table number"}),),
    ),
)


# Handlers -----------------------------------------------------------------


def _registry_init(ns: argparse.Namespace) -> int:
    from lexroute import registry

    path = Path(ns.path)
    if ns.dry_run:
        action = "append to" if path.exists() else "create"
        print(f"would {action} {path}" + (" with one dummy row" if ns.dummy else ""))
        return 0
    if path.exists():
        if not ns.dummy:
            print(f"error: {path} already exists; the registry is never recreated", file=sys.stderr)
            return 1
    else:
        registry.init(path)
        print(f"created {path}")
    if ns.dummy:
        try:
            row = registry.add_dummy_run(path)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        print(f"added dummy run {row.run_id} ({row.status}) to {path}")
    return 0


DATA = Path("data")


def _fail(msg: str) -> int:
    print(f"error: {msg}", file=sys.stderr)
    return 1


def _version_error(version: str) -> str | None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", version) or ".." in version:
        return f"--version {version!r} must be a plain name such as v1"
    return None


def _scrape_statutes(ns: argparse.Namespace) -> int:
    from lexroute.scrape.cache import Fetcher
    from lexroute.scrape.statutes import SOURCES, scrape_statutes

    if ns.dry_run:
        for src in SOURCES:
            print(f"would fetch {src.url} -> {DATA / 'raw/statutes'}")
        print(f"would log them in {DATA / 'sources.csv'}")
        return 0
    try:
        rows = scrape_statutes(Fetcher(DATA / "raw" / "statutes"), DATA / "sources.csv")
    except RuntimeError as e:
        return _fail(str(e))
    for r in rows:
        print(f"{r.source_id}: {r.raw_path} ({r.sha256[:12]})")
    return 0


def _scrape_decisions(ns: argparse.Namespace) -> int:
    import datetime as dt

    from lexroute.scrape.cache import Fetcher
    from lexroute.scrape.decisions import INDEX_URL, CrawlNotes, scrape_decisions

    try:
        start, end = dt.date.fromisoformat(ns.date_from), dt.date.fromisoformat(ns.date_to)
    except ValueError as e:
        return _fail(f"--from/--to must be YYYY-MM-DD ({e})")
    if end < start:
        return _fail("--to is before --from")
    if err := _version_error(ns.version):
        return _fail(err)
    log = DATA / f"scrape_log_{ns.version}.csv"
    raw = DATA / "raw" / "decisions"
    listing_root = raw / "_listings" / ns.version
    # A rerun resumes on the version's own listing snapshot. A version with logged rows
    # but no snapshot (v0, v0b: their listings are the shared copies) is never added to.
    started = log.exists() and len(log.read_text(encoding="utf-8").splitlines()) > 1
    if started and not listing_root.exists():
        return _fail(
            f"{log} has rows but {listing_root} does not exist, so this version cannot resume "
            "on its own listing pages; versions are never overwritten (use a new --version)"
        )
    if ns.dry_run:
        print(f"would crawl {INDEX_URL} for decisions dated {start} to {end}")
        print(f"would keep this version's listing pages under {listing_root}")
        print(f"would save decision pages under {raw} and log them in {log}")
        return 0
    notes = CrawlNotes()
    try:
        rows = scrape_decisions(Fetcher(raw), start, end, log, notes, listing_root)
    except RuntimeError as e:
        return _fail(f"{e}; nothing more was crawled (rerun to resume)")
    failed = [r for r in rows if r.status != "ok"]
    print(f"{len(rows)} decisions logged in {log}; {len(failed)} not ok")
    if notes.no_page:
        print(f"{len(notes.no_page)} listed without an HTML page (not fetched):")
        for item in notes.no_page:
            print(f"  {item.gr_number} {item.date} {item.url}")
    if notes.unread:
        n = len(notes.unread)
        print(f"error: {n} G.R. rows could not be read (not fetched):", file=sys.stderr)
        for row in notes.unread:
            print(f"  {row}", file=sys.stderr)
    if notes.failed_pages:
        for why in notes.failed_pages:
            print(f"error: listing page skipped: {why}", file=sys.stderr)
        return _fail(f"{len(notes.failed_pages)} listing pages failed; rerun to resume")
    return 1 if notes.unread else 0


def _ingest_statutes(ns: argparse.Namespace) -> int:
    from lexroute import io
    from lexroute.ingest.articles import ingest_statutes
    from lexroute.scrape.statutes import read_sources

    if err := _version_error(ns.version):
        return _fail(err)
    out = DATA / f"statutes_{ns.version}.jsonl"
    if ns.dry_run:
        print(f"would read {DATA / 'sources.csv'} and write {out}")
        return 0
    try:
        units = ingest_statutes(read_sources(DATA / "sources.csv"))
        io.write_jsonl(out, units)
    except (ValueError, FileExistsError) as e:
        return _fail(str(e))
    counts: dict[str, int] = {}
    for u in units:
        counts[u.validity] = counts.get(u.validity, 0) + 1
    print(f"wrote {len(units)} units to {out}; validity {counts}")
    return 0


def _ingest_decisions(ns: argparse.Namespace) -> int:
    from lexroute import io
    from lexroute.ingest.segments import ingest_decisions
    from lexroute.schemas import ScrapeLogRow

    if err := _version_error(ns.version):
        return _fail(err)
    src = ns.pages_from
    if src is not None:
        if err := _version_error(src):
            return _fail(err.replace("--version", "--pages-from"))
        if src == ns.version:
            return _fail("--pages-from must name another version")
    log = DATA / f"scrape_log_{ns.version}.csv"
    src_log = DATA / f"scrape_log_{src}.csv" if src else log
    meta_out = DATA / f"decisions_meta_{ns.version}.jsonl"
    pass_out = DATA / f"decisions_{ns.version}.jsonl"
    if ns.dry_run:
        if src:
            print(f"would copy {src_log} to {log}")
        print(f"would read {src_log} and write {meta_out} and {pass_out}")
        return 0
    if not src_log.exists():
        if src:
            return _fail(f"{src_log} not found; --pages-from needs that version's scrape log")
        return _fail(f"{log} not found; run `lexroute scrape decisions` first")
    for p in (meta_out, pass_out) + ((log,) if src else ()):
        if p.exists():
            return _fail(f"{p} already exists; versions are never overwritten")
    rows = io.read_csv(src_log, ScrapeLogRow)
    try:
        res = ingest_decisions(rows)  # parse everything before writing anything
    except FileNotFoundError as e:
        return _fail(f"a saved page is missing: {e.filename}; nothing written")
    written = (log,) if src else ()
    try:
        if src:
            # The new version lists exactly the source version's pages: its log is a copy.
            io.guard_new(log).write_bytes(src_log.read_bytes())
        io.write_jsonl(meta_out, res.metas)
        io.write_jsonl(pass_out, res.passages)
    except OSError as e:
        # None of these files existed before this command, so a failed run leaves none.
        for p in (*written, meta_out, pass_out):
            p.unlink(missing_ok=True)
        return _fail(f"writing {ns.version} failed: {e}; nothing kept, so it can be rerun")
    if src:
        print(f"pages from {src}: copied {src_log} ({len(rows)} rows) to {log}")
    print(
        f"{len(res.metas)} decisions, {len(res.passages)} passages; "
        f"fallback rate {res.fallback_rate:.1%}; {len(res.duplicates)} duplicates skipped; "
        f"{len(res.errors)} failed to parse"
    )
    for url, why in res.errors:
        print(f"  parse failed: {url}: {why}", file=sys.stderr)
    return 0


def _ingest_links(ns: argparse.Namespace) -> int:
    from lexroute import io
    from lexroute.ingest.citations import build_graph
    from lexroute.schemas import DecisionMeta, StatuteUnit

    if err := _version_error(ns.version):
        return _fail(err)
    statutes = DATA / f"statutes_{ns.version}.jsonl"
    metas = DATA / f"decisions_meta_{ns.version}.jsonl"
    out = DATA / f"graph_{ns.version}.json"
    if ns.dry_run:
        print(f"would read {statutes} and {metas} and write {out}")
        return 0
    for p in (statutes, metas):
        if not p.exists():
            return _fail(f"{p} not found")
    graph = build_graph(io.read_jsonl(statutes, StatuteUnit), io.read_jsonl(metas, DecisionMeta))
    try:
        io.write_json(out, graph)
    except FileExistsError as e:
        return _fail(str(e))
    print(
        f"wrote {out}: {len(graph.article_to_decisions)} articles cited by decisions, "
        f"{len(graph.cross_refs)} articles with cross-references"
    )
    return 0


def _print_hashes(directory: Path) -> None:
    from lexroute.index import file_hashes

    for name, size, sha in file_hashes(directory):
        print(f"  {name}  {size:,} bytes  sha256 {sha}")


def _index_build(ns: argparse.Namespace) -> int:
    import time

    from lexroute import index as ix
    from lexroute.index import bm25, dense

    if err := _version_error(ns.version):
        return _fail(err)
    files = ix.corpus_files(ns.version)
    dirs = {"bm25": ix.INDEX / f"bm25_{ns.version}", "dense": ix.INDEX / f"dense_{ns.version}"}
    explicit = ns.part != "all"
    plan: dict[str, str | None] = {}  # part -> None (build it) or why it is skipped
    errors: list[str] = []
    for part in ("bm25", "dense") if ns.part == "all" else (ns.part,):
        reason = None
        if dirs[part].exists():
            reason = f"{dirs[part]} already exists; index versions are never overwritten"
        elif part == "dense" and (why := dense.why_unavailable()):
            reason = f"{why}; build it on Colab with notebooks/colab_index.ipynb"
        if reason and explicit:
            errors.append(f"{part}: {reason}")
        else:
            plan[part] = reason
    errors += [f"{p} not found" for p in files if not p.exists()]
    if ns.dry_run:
        print(f"would read {files[0]} and {files[1]}")
        for part, reason in plan.items():
            action = f"would skip: {reason}" if reason else f"would write {dirs[part]}"
            print(f"{part}: {action}")
        for e in errors:
            print(f"error: {e}", file=sys.stderr)
        return 1 if errors else 0
    if errors:
        for e in errors[1:]:
            print(f"error: {e}", file=sys.stderr)
        return _fail(errors[0])
    try:
        corpus = ix.load_corpus(ns.version)
    except ValueError as e:
        return _fail(str(e))
    units = corpus.units
    sources = ix.source_records(corpus.files)
    print(
        f"corpus {ns.version}: {len(corpus.statutes):,} statute units + "
        f"{len(corpus.passages):,} decision passages = {len(units):,} units"
    )
    for part, reason in plan.items():
        if reason:
            print(f"{part}: skipped: {reason}")
            continue
        start = time.perf_counter()
        tmp = ix.staging_dir(dirs[part])
        if part == "bm25":
            built = bm25.build(units)
            bm25.write(built, tmp, ns.version, sources)
            size, detail = len(built.units), f"{len(built.postings):,} terms"
        else:  # pragma: no cover - needs a GPU and the `dense` extra (Colab)
            from lexroute.config import ConfigError, load_config

            try:
                embedder = load_config(ns.config).config.index.embedder
            except ConfigError as e:
                return _fail(str(e))
            meta = dense.write(
                units, dense.SentenceTransformerEncoder(embedder), tmp, ns.version, sources
            )
            size, detail = meta["n_units"], f"{embedder}, dim {meta['dim']}, on {meta['gpu']}"
        ix.publish(tmp, dirs[part])
        seconds = time.perf_counter() - start
        check = "OK" if size == len(units) else "MISMATCH"
        print(
            f"{part}: wrote {dirs[part]}: {size:,} entries for {len(units):,} units ({check}); "
            f"{detail}; {seconds:.1f} s"
        )
        _print_hashes(dirs[part])
        if size != len(units):
            return _fail(f"{part}: index size does not match the unit count")
    return 0


def _index_sanity(ns: argparse.Namespace) -> int:
    from lexroute import index as ix
    from lexroute.config import ConfigError, load_config
    from lexroute.index import bm25, dense, sanity

    if err := _version_error(ns.version):
        return _fail(err)
    if ns.per_stratum < 1:
        return _fail("--per-stratum must be at least 1")
    files = ix.corpus_files(ns.version)
    bm25_dir, dense_dir = ix.INDEX / f"bm25_{ns.version}", ix.INDEX / f"dense_{ns.version}"
    out = sanity.CARDS / f"sanity_queries_{ns.version}.md"
    present = [d for d in (bm25_dir, dense_dir) if d.exists()]
    old = out.read_text(encoding="utf-8") if out.exists() else None
    written = sanity.split_sections(old)[1] if old else {}
    # Sections already written are kept as they are and never recomputed.
    todo = [s for s in (sanity.BM25,) if bm25_dir.exists() and s not in written]
    todo += [s for s in (sanity.DENSE, sanity.SELF) if dense_dir.exists() and s not in written]
    if ns.dry_run:
        print(f"would read {files[0]}, {files[1]} and {ns.config} (seed, BM25 k1 and b)")
        for name in todo:
            print(f"would add the {name} section")
        if old is not None:
            print("would check that the preamble and the sample match the written ones")
        for name in written:
            if name != "Sample":
                print(f"would keep the {name} section as written")
        print(f"would {'add to' if out.exists() else 'write'} {out}")
        return 0 if present else 1
    if not present:
        return _fail(f"no index for {ns.version}; run `lexroute index build` first")
    try:
        cfg = load_config(ns.config).config
        corpus = ix.load_corpus(ns.version)
    except (ConfigError, FileNotFoundError, ValueError) as e:
        return _fail(str(e))
    sample = sanity.draw_sample(corpus.statutes, corpus.passages, ns.per_stratum, cfg.seed)
    units = corpus.units
    expected = [u.unit_id for u in units]
    results: list[sanity.IndexResult] = []
    if sanity.BM25 in todo:
        idx = bm25.Bm25Index.load(bm25_dir)
        k1, b = cfg.retrieval.bm25_k1, cfg.retrieval.bm25_b
        results.append(
            sanity.IndexResult(
                sanity.BM25,
                f"index/bm25_{ns.version}",
                len(idx),
                len(expected),
                idx.unit_ids == expected,
                f"k1 = {k1}, b = {b}; tokens: {bm25.TOKENIZER}; stopwords: {bm25.STOPWORD_LIST}",
                sanity.run_check(
                    sample.items, lambda q, d: [h.unit_id for h in idx.search(q, k1, b, d)]
                ),
            )
        )
    dense_todo = [s for s in todo if s in (sanity.DENSE, sanity.SELF)]
    if dense_todo and not dense.extra_installed():
        print(f"dense: {dense_dir} found, but the `dense` extra is not installed; not checked")
    elif dense_todo:
        didx = dense.DenseIndex.load(dense_dir)
        enc = dense.SentenceTransformerEncoder(didx.meta["embedder"])
        m = didx.meta
        common = dict(
            path=f"index/dense_{ns.version}",
            size=len(didx),
            expected_size=len(expected),
            ids_match=didx.unit_ids == expected,
        )
        built = f"{m['embedder']} (revision {m['revision']}), dim {m['dim']}, built on {m['gpu']}"
        if sanity.DENSE in dense_todo:
            queries = list(dict.fromkeys(it.query for it in sample.items))
            vecs = dict(zip(queries, enc.encode(queries), strict=True))
            results.append(
                sanity.IndexResult(
                    sanity.DENSE,
                    settings=built,
                    outcomes=sanity.run_check(
                        sample.items, lambda q, d: [h.unit_id for h in didx.search(vecs[q], d)]
                    ),
                    gate=False,
                    note=f" (see *{sanity.SELF}*)",
                    **common,
                )
            )
        if sanity.SELF in dense_todo:
            text_of = {u.unit_id: u.text for u in units}
            texts = [text_of[it.unit_id] for it in sample.items]
            self_vecs = dict(zip(texts, enc.encode(texts), strict=True))
            row = {uid: i for i, uid in enumerate(didx.unit_ids)}
            own = {
                it.unit_id: float(didx.emb[row[it.unit_id]] @ self_vecs[text_of[it.unit_id]])
                for it in sample.items
                if it.unit_id in row
            }
            results.append(
                sanity.IndexResult(
                    sanity.SELF,
                    settings=f"{built}; query: the unit's whole indexed text; pass at rank "
                    f"{sanity.SELF_TOP}",
                    outcomes=sanity.run_check(
                        sample.items,
                        lambda q, d: [h.unit_id for h in didx.search(self_vecs[q], d)],
                        bar=sanity.SELF_TOP,
                        query=lambda it: text_of[it.unit_id],
                    ),
                    intro="The dense index's pass bar (Build specs: *Known-item index check*). "
                    "Each sampled unit's whole indexed text is embedded again and searched; "
                    "the unit passes when its own `cite_id` ranks first. That shows each row "
                    "of the index is its own unit's embedding. The *Dense* section searches "
                    "with the first 12 words instead and is a diagnostic.",
                    own_scores=own,
                    **common,
                )
            )
    head = sanity.preamble(
        ns.version, len(corpus.statutes), len(corpus.passages), ns.per_stratum, cfg.seed
    )
    sections = {"Sample": sanity.sample_section(sample)}
    sections.update({r.name: sanity.index_section(r) for r in results})
    try:
        merged = sanity.merge_report(old, head, sections)
    except ValueError as e:
        return _fail(f"{out}: {e}; nothing written")
    if merged.unchanged:
        print(f"{out} already has every section this machine can add; nothing written")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        ix.write_text(out, merged.text)
        print(f"wrote {out}: added {', '.join(merged.added)}")
    verdicts = {r.name: r.passed for r in results if r.gate}
    for name in merged.kept:
        verdict = sanity.section_check(written[name])
        shown = {True: "passed", False: "NOT passed", None: "a diagnostic"}[verdict]
        print(f"{name}: kept as written (check {shown})")
        if name in sanity.GATING:
            verdicts[name] = verdict is True
    print(f"sample: {len(sample.items)} units from {len(sample.total)} strata")
    for r in results:
        n, misses = len(r.outcomes), r.misses
        check = ("passed" if r.passed else "NOT passed") if r.gate else "a diagnostic"
        print(
            f"{r.name}: {r.size:,} entries for {r.expected_size:,} units; "
            f"passed {n - len(misses)} of {n}; check {check}"
        )
        for o in misses:
            where = f"rank {o.rank}" if o.rank else f"not in the top {sanity.DEPTH}"
            print(f"  miss: {o.item.unit_id} ({o.item.stratum}): {where}")
    # Every index on this machine needs its pass bar: run now, or kept from the report.
    gates = ((sanity.BM25, bm25_dir), (sanity.SELF, dense_dir))
    unchecked = [name for name, d in gates if d.exists() and name not in verdicts]
    for name in unchecked:
        print(f"error: {name}: not checked, so its pass bar is still open", file=sys.stderr)
    return 0 if not unchecked and all(verdicts.values()) else 1


def _card_corpus(ns: argparse.Namespace) -> int:
    from lexroute import cards, io
    from lexroute.index import write_text

    if err := _version_error(ns.version):
        return _fail(err)
    out, notes = cards.card_path(ns.version), cards.notes_path(ns.version)
    if ns.dry_run:
        print("would read " + ", ".join(str(p) for p in cards.output_files(ns.version).values()))
        print(
            f"would re-read the saved listing and decision pages under {DATA / 'raw'} (in memory)"
        )
        print(f"would copy in {notes}" if notes.exists() else f"{notes} not found; no team notes")
        print(f"would write {out}" if not out.exists() else f"error: {out} already exists")
        return 1 if out.exists() else 0
    if out.exists():
        return _fail(f"{out} already exists; a version's card is written once")
    try:
        text = cards.build_card(ns.version)
    except FileNotFoundError as e:
        return _fail(str(e))
    write_text(io.guard_new(out), text)
    print(f"wrote {out}")
    return 0


def _questions_plan(ns: argparse.Namespace) -> int:
    import csv

    from lexroute import io
    from lexroute.config import ConfigError, load_config
    from lexroute.index import INDEX
    from lexroute.index.bm25 import Bm25Index
    from lexroute.llm.families import FamilyError, check_job
    from lexroute.questions import plan as qp
    from lexroute.questions import plan_path, seeds_path
    from lexroute.schemas import CitationGraph, DecisionMeta, DecisionPassage, Seed, StatuteUnit

    for v in (ns.version, ns.corpus, *([ns.after] if ns.after else [])):
        if err := _version_error(v):
            return _fail(err)
    if ns.after == ns.version:
        return _fail("--after names the version being planned; it must be an earlier one")
    books = tuple(b.strip() for b in ns.books.split(",") if b.strip())
    writers = tuple(w.strip() for w in ns.writers.split(",") if w.strip())
    try:
        check_job("writing", list(writers))
        cfg = load_config(ns.config).config
    except (FamilyError, ConfigError) as e:
        return _fail(str(e))
    files = {
        "statutes": DATA / f"statutes_{ns.corpus}.jsonl",
        "metas": DATA / f"decisions_meta_{ns.corpus}.jsonl",
        "passages": DATA / f"decisions_{ns.corpus}.jsonl",
        "graph": DATA / f"graph_{ns.corpus}.json",
    }
    missing = [str(p) for p in files.values() if not p.exists()]
    if missing:
        return _fail(f"not found: {', '.join(missing)}")
    after = None
    if ns.after:
        before_path = seeds_path(ns.after)
        if not before_path.exists():
            return _fail(f"--after {ns.after}: {before_path} not found")
        before = io.read_jsonl(before_path, Seed)
        primaries: set[str] = set()
        if plan_path(ns.after).exists():  # the plan as drawn, before any relabel
            with open(plan_path(ns.after), encoding="utf-8", newline="") as f:
                rows = csv.DictReader(f)
                primaries = {r["primary_article"] for r in rows if r["primary_article"]}
        after = (ns.after, before, primaries)
    outs = (qp_out := plan_path(ns.version), seeds_path(ns.version))
    exists = [str(p) for p in outs if p.exists()]
    if exists and not ns.dry_run:
        return _fail(f"{', '.join(exists)} already exists; versions are never overwritten")
    try:
        plan = qp.make_plan(
            io.read_jsonl(files["statutes"], StatuteUnit),
            io.read_jsonl(files["metas"], DecisionMeta),
            io.read_jsonl(files["passages"], DecisionPassage),
            io.read_json(files["graph"], CitationGraph),
            corpus_version=ns.corpus,
            books=books,
            writers=writers,
            n=ns.n,
            seed=cfg.seed,
            prompts=ns.prompts,
            after=after,
        )
    except qp.PlanError as e:
        return _fail(str(e))
    print(
        f"corpus {ns.corpus}; books {', '.join(books)}; writers {', '.join(writers)}; "
        f"seed {cfg.seed}; prompt set {ns.prompts}"
    )
    for line in qp.summary(plan):
        print(line)
    bm25_dir = INDEX / f"bm25_{ns.corpus}"
    has_oos = any(s.out_of_scope for s in plan.seeds)
    if has_oos and bm25_dir.exists():
        print("out-of-scope topics, top 5 BM25 hits (a reviewer confirms none governs them):")
        idx = Bm25Index.load(bm25_dir)
        for line in qp.oos_hits(plan.seeds, idx, cfg.retrieval.bm25_k1, cfg.retrieval.bm25_b):
            print(line)
    elif has_oos:
        print(f"out-of-scope topics: {bm25_dir} not found, so no BM25 hits printed")
    if ns.dry_run:
        for p in outs:
            print(f"would write {p}" + (" (error: it already exists)" if p.exists() else ""))
        return 1 if exists else 0
    try:
        io.guard_new(qp_out).write_bytes(qp.plan_csv(plan.seeds).encode("utf-8"))
        io.write_jsonl(seeds_path(ns.version), plan.seeds)
    except OSError as e:
        for p in outs:
            p.unlink(missing_ok=True)
        return _fail(f"writing the plan failed: {e}; nothing kept")
    for p in outs:
        print(f"wrote {p} (sha256 {io.sha256_file(p)})")
    return 0


def _questions_reassign(ns: argparse.Namespace) -> int:
    from lexroute import io
    from lexroute.llm.families import FamilyError, check_job
    from lexroute.questions import calls_path, load_seeds, plan_path, seeds_path
    from lexroute.questions import plan as qp
    from lexroute.questions import reassign as qr

    src, dst = ns.from_version, ns.to_version
    for v in (src, dst):
        if err := _version_error(v):
            return _fail(err)
    if src == dst:
        return _fail("--from and --to are the same version; versions are never overwritten")
    log_in = calls_path(src)
    try:
        check_job("writing", [ns.writer])
        seeds = load_seeds(src)
        # Bytes, split on "\n" only: a reply may hold other line-break characters.
        lines = [x + b"\n" for x in log_in.read_bytes().split(b"\n") if x.strip()]
        res = qr.reassign(seeds, ns.writer, src, dst)
        kept_lines = qr.kept_log_lines(lines, res.kept)
    except FileNotFoundError as e:
        return _fail(f"{e.filename} not found" if e.filename else str(e))
    except (FamilyError, qr.ReassignError) as e:
        return _fail(str(e))
    outs = (plan_path(dst), seeds_path(dst), calls_path(dst))
    exists = [str(p) for p in outs if p.exists()]
    if exists and not ns.dry_run:
        return _fail(f"{', '.join(exists)} already exists; versions are never overwritten")
    before = {p: io.sha256_file(p) for p in (plan_path(src), seeds_path(src), log_in) if p.exists()}
    for line in qr.summary(res, src, dst, ns.writer):
        print(line)
    print(f"  call log: {len(kept_lines)} of {len(lines)} lines copied (the kept seeds' calls)")
    if ns.dry_run:
        for p in outs:
            print(f"would write {p}" + (" (error: it already exists)" if p.exists() else ""))
        return 1 if exists else 0
    try:
        io.guard_new(outs[0]).write_bytes(qp.plan_csv(res.seeds).encode("utf-8"))
        io.write_jsonl(outs[1], res.seeds)
        io.guard_new(outs[2]).write_bytes(b"".join(kept_lines))
    except OSError as e:
        for p in outs:
            p.unlink(missing_ok=True)
        return _fail(f"writing {dst} failed: {e}; nothing kept")
    for p in outs:
        print(f"wrote {p} (sha256 {io.sha256_file(p)})")
    changed = [str(p) for p, h in before.items() if io.sha256_file(p) != h]
    if changed:  # pragma: no cover - a safety net: this command only reads the old version
        return _fail(f"{', '.join(changed)} changed during the run; report this")
    print(f"{src} is unchanged")
    return 0


def _questions_stage(ns: argparse.Namespace, stage: str) -> int:
    from lexroute.llm.families import FamilyError
    from lexroute.questions import calls_path, load_seeds, save_seeds, seeds_path, stage_a, stage_b
    from lexroute.questions.writers import CallLog, StopRun, drive, make_backends

    if err := _version_error(ns.version):
        return _fail(err)
    if ns.limit is not None and ns.limit < 1:
        return _fail("--limit must be at least 1")
    try:
        seeds = load_seeds(ns.version)
        if stage == "a":
            articles, passages, banned = stage_a.load_sources(seeds)
    except (FileNotFoundError, ValueError) as e:
        return _fail(str(e))
    needs = stage_a.needs_stage_a if stage == "a" else stage_b.needs_stage_b
    todo = [s for s in seeds if needs(s)]
    writers = sorted({s.spec.writer for s in seeds})
    if ns.writer is not None and ns.writer not in writers:
        return _fail(f"--writer {ns.writer}: the seeds' writers are {', '.join(writers)}")
    name = "Stage A" if stage == "a" else "Stage B"
    per_writer = {w: sum(s.spec.writer == w for s in todo) for w in writers}
    shown = ", ".join(f"{w} {n}" for w, n in per_writer.items())
    run_writers = writers if ns.writer is None else [ns.writer]
    total = len(todo)
    todo = [s for s in todo if s.spec.writer in run_writers]
    batch = len(todo) if ns.limit is None else min(ns.limit, len(todo))
    print(
        f"{name}: {total} of {len(seeds)} seeds to do ({shown}); this run: {batch}"
        + (f" (--writer {ns.writer})" if ns.writer else "")
        + f"; backend {ns.backend}"
    )
    not_run = ", ".join(f"{w} {n}" for w, n in per_writer.items() if w not in run_writers and n)

    def print_not_run() -> None:
        if not_run:
            print(f"not run: {not_run} (another --writer)")

    if ns.dry_run:
        print(f"would update {seeds_path(ns.version)} and append to {calls_path(ns.version)}")
        print_not_run()
        return 0
    if not todo:
        print("nothing to do")
        print_not_run()
        return 0
    try:
        backends = make_backends(run_writers, ns.backend)
    except (FamilyError, StopRun) as e:
        return _fail(str(e))
    log = CallLog(calls_path(ns.version))
    if stage == "a":

        def work(seed):
            return stage_a.run_seed(
                seed, backends[seed.spec.writer], log, banned, articles, passages
            )
    else:

        def work(seed):
            return stage_b.run_seed(seed, backends[seed.spec.writer], log)

    res = drive(ns.version, seeds, todo, work, ns.limit, save_seeds)
    print(
        f"{name}: {res.done} done, {len(res.failed)} failed, {res.left} left; "
        f"saved {seeds_path(ns.version)}"
    )
    print_not_run()
    for sid, why in res.failed:
        print(f"  {sid}: no usable reply after 3 tries ({why})")
    print("calls and tokens this run:")
    for line in log.usage_lines():
        print(line)
    if res.stopped:
        return _fail(f"stopped: {res.stopped}; finished seeds are saved, rerun to resume")
    return 1 if res.failed else 0


def _questions_stage_a(ns: argparse.Namespace) -> int:
    return _questions_stage(ns, "a")


def _questions_stage_b(ns: argparse.Namespace) -> int:
    return _questions_stage(ns, "b")


def _questions_check(ns: argparse.Namespace) -> int:
    from lexroute.config import ConfigError, load_config
    from lexroute.index import INDEX, write_text
    from lexroute.index.bm25 import Bm25Index
    from lexroute.llm.families import FamilyError
    from lexroute.questions import (
        CARDS,
        calls_path,
        checks,
        load_seeds,
        report,
        save_seeds,
        seeds_path,
        stage_a,
    )
    from lexroute.questions.writers import CallLog, StopRun, corpus_version_of, make_backends

    if err := _version_error(ns.version):
        return _fail(err)
    if ns.limit is not None and ns.limit < 1:
        return _fail("--limit must be at least 1")
    try:
        cfg = load_config(ns.config).config
        seeds = load_seeds(ns.version)
        articles, passages, _ = stage_a.load_sources(seeds)
    except (ConfigError, FileNotFoundError, ValueError) as e:
        return _fail(str(e))
    writers = sorted({s.spec.writer for s in seeds})
    if err := checks.checker_problem(writers, ns.checker):
        return _fail(err)
    targets = [s for s in seeds if checks.is_target(s, ns.changed_only)]
    batch = targets if ns.limit is None else targets[: ns.limit]
    llm = [s for s in batch if checks.needs_votes(s, writers, ns.checker)]
    out = CARDS / f"check_report_{ns.version}.md"
    print(
        f"check: {len(targets)} of {len(seeds)} seeds to check; this run: {len(batch)}; "
        f"LLM checks for {len(llm)} (checker {ns.checker}, backend {ns.backend})"
    )
    if ns.dry_run:
        print(
            f"would update {seeds_path(ns.version)}, append to {calls_path(ns.version)} "
            f"and write {out}"
        )
        return 0
    try:
        backends = make_backends(writers, ns.backend) if llm else {}
        encoder = checks.make_encoder(cfg.index.embedder)
    except (FamilyError, StopRun, RuntimeError) as e:
        return _fail(str(e))
    log = CallLog(calls_path(ns.version))
    ctx = checks.Context(articles, passages, backends, writers, ns.checker, log, encoder)
    try:
        res = checks.run(
            seeds, ctx, ns.changed_only, ns.limit, lambda ss: save_seeds(ns.version, ss)
        )
    except StopRun as e:
        save_seeds(ns.version, seeds)
        return _fail(f"stopped: {e}; finished seeds are saved, rerun to resume")
    hits: dict[str, list[str]] = {}
    bm25_dir = INDEX / f"bm25_{corpus_version_of(seeds)}"
    if bm25_dir.exists():
        idx = Bm25Index.load(bm25_dir)
        for s in seeds:
            if s.out_of_scope and s.questions.EN:
                found = idx.search(
                    s.questions.EN.text, cfg.retrieval.bm25_k1, cfg.retrieval.bm25_b, 5
                )
                hits[s.seed_id] = [f"{h.unit_id} ({h.score:.2f})" for h in found] or ["no hits"]
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        out, report.check_report(seeds, ns.version, writers, ns.checker, hits, ctx.llm_failures)
    )
    from collections import Counter

    status = Counter(s.checks.status for s in seeds)
    print(
        f"checked {res.checked}; {res.left} left. Status: "
        + ", ".join(f"{k} {status[k]}" for k in report.STATUSES)
        + f", not checked {status[None]}"
    )
    for w in writers:
        c = Counter(s.checks.status for s in seeds if s.spec.writer == w)
        print(f"  {w}: " + ", ".join(f"{k} {c[k]}" for k in report.STATUSES))
    print("calls and tokens this run:")
    for line in log.usage_lines() or ["  none"]:
        print(line)
    print(f"wrote {out}")
    for sid, why in ctx.llm_failures:
        print(f"  LLM check failed: {sid}: {why}", file=sys.stderr)
    return 1 if ctx.llm_failures else 0


def _questions_report(ns: argparse.Namespace) -> int:
    from lexroute.index import write_text
    from lexroute.questions import CARDS, load_seeds
    from lexroute.questions import report as qr

    if err := _version_error(ns.version):
        return _fail(err)
    try:
        seeds = load_seeds(ns.version)
    except FileNotFoundError as e:
        return _fail(str(e))
    writers = sorted({s.spec.writer for s in seeds})
    out = CARDS / f"writer_check_{ns.version}.md"
    if ns.dry_run:
        print(f"would read {len(seeds)} seeds and write {out}")
        return 0
    bars = [qr.writer_bars(seeds, w) for w in writers]
    for b in bars:
        print(f"{b.writer}:")
        for name, value, cleared in b.results():
            mark = {True: "clears", False: "MISSES", None: "not measured"}[cleared]
            # ASCII on screen: a redirected Windows console can't print the card's >= sign.
            name = name.replace("≥", ">=").replace("≤", "<=")
            print(f"  {name}: {value} ({mark})")
    rerun = qr.rerun_of(seeds)
    if rerun:
        for b in bars:
            print(f"  for comparison with {rerun[0]} only: {qr.strict_line(b).replace('*', '')}")
    print(qr.decision(bars, rerun))
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, qr.writer_report(seeds, ns.version, writers))
    print(f"wrote {out}")
    return 0


def _questions_words(ns: argparse.Namespace) -> int:
    from lexroute.config import ConfigError, load_config
    from lexroute.questions import DATA as QDATA
    from lexroute.questions import load_seeds, words

    if err := _version_error(ns.version):
        return _fail(err)
    if ns.score:
        try:
            lines = words.score(words.read(Path(ns.score)))
        except (FileNotFoundError, ValueError) as e:
            return _fail(str(e))
        for line in lines:
            print(line)
        return 0
    out = QDATA / f"cs_words_{ns.version}.csv"
    try:
        cfg = load_config(ns.config).config
        chosen = words.sample(load_seeds(ns.version), ns.n, cfg.seed)
    except (ConfigError, FileNotFoundError, ValueError) as e:
        return _fail(str(e))
    records = words.rows(chosen)
    if ns.dry_run:
        print(f"would write {len(records)} words of {len(chosen)} questions to {out}")
        return 0
    try:
        words.write(out, records)
    except FileExistsError as e:
        return _fail(str(e))
    print(
        f"wrote {out}: {len(records)} words of {len(chosen)} Filipino questions (seed {cfg.seed})"
    )
    print("each tagger fills the `hand` column of their own copy with EN or TL (RG-04), then:")
    print(f"  lexroute questions words --version {ns.version} --score <their copy>")
    return 0


def _sheet_args(ns: argparse.Namespace):
    from lexroute.questions import load_seeds

    if err := _version_error(ns.version):
        raise ValueError(err)
    raters = [r.strip() for r in (ns.raters or "").split(",") if r.strip()]
    if ns.tab == "rate" and not raters:
        raise ValueError("--tab rate needs --raters, e.g. --raters CN,LC,EE")
    return load_seeds(ns.version), raters


def _sheet_push(ns: argparse.Namespace) -> int:
    from lexroute.questions import sheet as sh

    try:
        seeds, raters = _sheet_args(ns)
    except (ValueError, FileNotFoundError) as e:
        return _fail(str(e))
    if ns.dry_run:
        print(
            f"would push {len(seeds)} seeds to the {ns.tab} tab"
            + (f"s of {', '.join(raters)}" if ns.tab == "rate" else "")
        )
        return 0
    try:
        client = sh.make_client()
        if ns.tab == "questions":
            changed = ["questions"] if sh.push_questions(client, seeds) else []
        elif ns.tab == "review":
            changed = ["review"] if sh.push_review(client, seeds) else []
        else:
            changed = sh.push_rate(client, seeds, raters)
    except sh.SheetError as e:
        return _fail(str(e))
    if ns.tab == "rate":
        members = sh.rate_members(seeds, raters)
        n_pass = sum(s.checks.status == "PASS" for s in seeds)
        print(f"{n_pass} of {len(seeds)} seeds are PASS and go to raters; the others wait")
        for r in raters:
            print(f"  {sh.rate_tab(r)}: {len(members[r])} seeds")
    print("changed: " + (", ".join(changed) if changed else "nothing (the sheet was up to date)"))
    return 0


def _sheet_pull(ns: argparse.Namespace) -> int:
    from lexroute.questions import save_seeds
    from lexroute.questions import sheet as sh

    if ns.tab not in ("review", "rate"):
        print(f"lexroute sheet pull --tab {ns.tab}: {NOT_IMPLEMENTED}", file=sys.stderr)
        return 1
    try:
        seeds, raters = _sheet_args(ns)
    except (ValueError, FileNotFoundError) as e:
        return _fail(str(e))
    if ns.dry_run:
        print(f"would read the {ns.tab} tab(s) into data/questions_{ns.version}.jsonl")
        return 0
    try:
        client = sh.make_client()
        res = (
            sh.pull_rate(client, seeds, raters)
            if ns.tab == "rate"
            else sh.pull_review(client, seeds)
        )
    except sh.SheetError as e:
        return _fail(f"{e}; nothing written")
    if res.changed:
        save_seeds(ns.version, seeds)
    print(f"{len(res.changed)} seeds changed")
    if ns.tab == "rate":
        print(
            f"waiting for ratings: {len(res.waiting)}"
            + (f" ({', '.join(res.waiting)})" if res.waiting else "")
        )
        print(
            f"need a settling vote: {len(res.need_third)}"
            + (
                f" ({', '.join(res.need_third)}): run `sheet push --tab rate` to add them"
                if res.need_third
                else ""
            )
        )
    if res.edited_fil:
        print(
            f"Filipino edited in {len(res.edited_fil)} rows ({', '.join(res.edited_fil)}): "
            "run `lexroute questions check --changed-only` (on Colab)"
        )
    return 0


def _run(ns: argparse.Namespace) -> int:
    from lexroute import pipeline
    from lexroute.config import ConfigError
    from lexroute.llm import LLMError
    from lexroute.llm.families import FamilyError
    from lexroute.routes import RouteError

    if ns.sample_seeds is not None:
        print(f"lexroute run --sample-seeds (P6.3): {NOT_IMPLEMENTED}", file=sys.stderr)
        return 1
    try:
        if ns.dry_run:
            return pipeline.dry_run(ns.config, split=ns.split, overlay=ns.overlay,
                                    model=ns.model, backend=ns.backend, limit=ns.limit)  # fmt: skip
        return pipeline.execute(
            ns.config, split=ns.split, step=ns.step, overlay=ns.overlay, model=ns.model,
            backend=ns.backend, limit=ns.limit, resume=ns.resume,
        )  # fmt: skip
    except (ConfigError, pipeline.RunError, FamilyError, LLMError, RouteError, KeyError,
            FileNotFoundError) as e:  # fmt: skip
        print(f"lexroute run: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("lexroute run: stopped; continue with --resume <run_id> (shown above)",
              file=sys.stderr)  # fmt: skip
        return 130


def _demo(ns: argparse.Namespace) -> int:
    from lexroute import demo, pipeline
    from lexroute.config import ConfigError
    from lexroute.demo_samples import SampleError
    from lexroute.llm import LLMError
    from lexroute.llm.families import FamilyError
    from lexroute.routes import RouteError

    configs = ns.config or [demo.DEFAULT_CONFIG]
    if ns.web and ns.question:
        print("lexroute demo: --web takes its questions on the page, not --question",
              file=sys.stderr)  # fmt: skip
        return 1
    if ns.samples and not ns.web:
        print("lexroute demo: --samples shows them on the page, so it needs --web",
              file=sys.stderr)  # fmt: skip
        return 1
    if ns.dry_run:
        n = len(ns.question) if ns.question else "typed"
        print(f"would load {', '.join(configs)} with overlay {ns.overlay} and answer {n} "
              "questions; writes nothing")  # fmt: skip
        return 0

    def say(text: str) -> None:
        print(text, flush=True)

    try:
        d = demo.Demo(
            configs, overlay=ns.overlay, model=ns.model, backend=ns.backend, samples=ns.samples
        )
    except (ConfigError, pipeline.RunError, FamilyError, LLMError, RouteError, KeyError,
            ValueError, FileNotFoundError, SampleError) as e:  # fmt: skip
        print(f"lexroute demo: {e}", file=sys.stderr)
        return 1
    try:
        if ns.web:
            return demo.serve_web(d, ns.port, say)
        return demo.serve(d, ns.question or demo.keyboard(), say)
    except KeyboardInterrupt:
        say("Demo stopped.")
        return 0


def _score_runs(ns: argparse.Namespace) -> int:
    from lexroute.eval import scoring

    kind = ns.subcommand
    runs = [r.strip() for r in ns.runs.split(",") if r.strip()] if ns.runs else None
    if ns.dry_run:
        print(
            f"would read runs/registry.csv and the run logs; write scores/{kind}_{ns.version}.csv"
        )
        return 0
    try:
        scoring.write(kind, ns.version, runs, step=ns.step)
    except (scoring.ScoreError, FileNotFoundError, KeyError) as e:
        print(f"lexroute score {kind}: {e}", file=sys.stderr)
        return 1
    return 0


def _score_answers(ns: argparse.Namespace) -> int:
    from lexroute.eval import judge
    from lexroute.llm import LLMError, get_backend
    from lexroute.llm.families import FamilyError, check_job

    if ns.dry_run:
        print(
            f"would read runs/registry.csv, the {ns.step} logs and the seeds; judge with "
            f"{ns.judge} ({ns.backend}); write scores/judge_calls_{ns.version}.jsonl and "
            f"scores/answers_{ns.version}.csv"
        )
        return 0
    try:
        entry = check_job("judging", [ns.judge])[ns.judge]
        if ns.backend == "stub":
            backend = get_backend("stub", model=ns.judge)
        else:
            if not entry.sampling:
                raise JudgeRefusal(
                    f"{ns.judge} has no `sampling` in configs/models.yaml: copy the model "
                    "card's sampling values (and its system_prompt, e.g. the reasoning "
                    "strength) with the date read first (Build specs: Judge scoring at M0)"
                )
            backend = get_backend(
                "vllm", entry=entry, revision=entry.revision, decoding="model_card",
                max_output_tokens=entry.max_output_tokens, thinking=True,
            )  # fmt: skip
        judge.score(
            ns.version, ns.step, backend, batch=ns.batch, limit=ns.limit,
            system=entry.system_prompt,
        )  # fmt: skip
    except (JudgeRefusal, judge.JudgeError, FamilyError, LLMError, FileNotFoundError) as e:
        print(f"lexroute score answers: {e}", file=sys.stderr)
        return 1
    return 0


class JudgeRefusal(ValueError):
    """`score answers` refuses before loading a model."""


def _sample_grading(ns: argparse.Namespace) -> int:
    from lexroute.eval import grading

    if ns.split != "m0":
        print(f"lexroute sample grading (P7.5): {NOT_IMPLEMENTED}", file=sys.stderr)
        return 1
    conditions = [c.strip() for c in ns.conditions.split(",") if c.strip()]
    if ns.dry_run:
        print(
            f"would read runs/registry.csv and the {ns.step} logs of {', '.join(conditions)}; "
            f"write data/grading_{ns.version}.csv and data/grading_{ns.version}_key.csv"
        )
        return 0
    try:
        grading.write_sample(ns.version, ns.step, ns.seeds, conditions)
    except (grading.GradingError, FileNotFoundError) as e:
        print(f"lexroute sample grading: {e}", file=sys.stderr)
        return 1
    return 0


def _sample_demo(ns: argparse.Namespace) -> int:
    from lexroute import demo_samples

    conditions = [c.strip() for c in ns.conditions.split(",") if c.strip()]
    if ns.dry_run:
        print(
            f"would read runs/registry.csv, the {ns.step} logs of {', '.join(conditions)} and "
            f"the {ns.version} score files; write data/demo_samples_{ns.version}.jsonl"
        )
        return 0
    try:
        demo_samples.write_samples(
            ns.version, ns.step, per_cell=ns.per_cell, conditions=conditions, model=ns.model
        )
    except (demo_samples.SampleError, FileNotFoundError) as e:
        print(f"lexroute sample demo: {e}", file=sys.stderr)
        return 1
    return 0


def _report_m0(ns: argparse.Namespace) -> int:
    from lexroute.eval import readings, scoring

    if ns.dry_run:
        print(
            f"would read runs/registry.csv, the {ns.step} run logs and scores/*_{ns.version}.csv;"
            f" write scores/m0_readings_{ns.version}.md"
        )
        return 0
    try:
        readings.write(ns.version, ns.step)
    except (scoring.ScoreError, FileNotFoundError) as e:
        print(f"lexroute report m0: {e}", file=sys.stderr)
        return 1
    return 0


HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "registry_init": _registry_init,
    "run": _run,
    "demo": _demo,
    "score_runs": _score_runs,
    "report_m0": _report_m0,
    "sample_grading": _sample_grading,
    "sample_demo": _sample_demo,
    "score_answers": _score_answers,
    "scrape_statutes": _scrape_statutes,
    "scrape_decisions": _scrape_decisions,
    "ingest_statutes": _ingest_statutes,
    "ingest_decisions": _ingest_decisions,
    "ingest_links": _ingest_links,
    "index_build": _index_build,
    "index_sanity": _index_sanity,
    "card_corpus": _card_corpus,
    "questions_plan": _questions_plan,
    "questions_reassign": _questions_reassign,
    "questions_stage_a": _questions_stage_a,
    "questions_stage_b": _questions_stage_b,
    "questions_check": _questions_check,
    "questions_report": _questions_report,
    "questions_words": _questions_words,
    "sheet_push": _sheet_push,
    "sheet_pull": _sheet_pull,
}


def _not_implemented(cmd: Command) -> Callable[[argparse.Namespace], int]:
    def run(ns: argparse.Namespace) -> int:
        print(f"lexroute {' '.join(cmd.path)} ({cmd.step}): {NOT_IMPLEMENTED}", file=sys.stderr)
        return 1

    return run


# Parser -------------------------------------------------------------------


def _epilog() -> str:
    width = max(len(" ".join(c.path)) for c in COMMANDS)
    lines = ["commands by runbook step:"]
    for c in COMMANDS:
        name = " ".join(c.path)
        mark = "" if c.handler else "  [not implemented yet]"
        lines.append(f"  {name.ljust(width)}  {c.step:<10} {c.help}{mark}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lexroute",
        description="LexRoute-PH: adaptive RAG for Philippine civil-law questions.",
        epilog=_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    top = parser.add_subparsers(dest="command", metavar="<command>")
    groups: dict[str, argparse._SubParsersAction] = {}

    for cmd in COMMANDS:
        if len(cmd.path) == 1:
            sub = top.add_parser(cmd.path[0], help=f"{cmd.help} ({cmd.step})")
        else:
            group, name = cmd.path
            if group not in groups:
                gp = top.add_parser(group, help=f"{group} subcommands")
                groups[group] = gp.add_subparsers(dest="subcommand", metavar="<subcommand>")
                gp.set_defaults(_group_parser=gp)
            sub = groups[group].add_parser(name, help=f"{cmd.help} ({cmd.step})")
        sub.add_argument(
            "--dry-run", action="store_true", help="show what would be read and written"
        )
        for arg in cmd.args:
            sub.add_argument(*arg.flags, **arg.kwargs)
        handler = HANDLERS[cmd.handler] if cmd.handler else _not_implemented(cmd)
        sub.set_defaults(_handler=handler, _group_parser=None)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    ns = parser.parse_args(argv)
    handler = getattr(ns, "_handler", None)
    if handler is None:
        (getattr(ns, "_group_parser", None) or parser).print_help()
        return 2
    return handler(ns)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
