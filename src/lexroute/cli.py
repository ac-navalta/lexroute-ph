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
        (VERSION,),
        handler="ingest_decisions",
    ),
    Command(
        ("ingest", "links"), "P1.5", "citation links and graph", (VERSION,), handler="ingest_links"
    ),
    Command(("index", "build"), "P1.6", "build BM25 and dense indexes (Colab)", (VERSION,)),
    Command(("index", "sanity"), "P1.6", "run the sanity queries", (VERSION,)),
    Command(("card", "corpus"), "P1.7", "write the corpus data card", (VERSION,)),
    # Questions
    Command(
        ("questions", "plan"),
        "P2.1",
        "plan the generation sample",
        (
            VERSION,
            Arg(("--n",), {"type": int, "required": True, "help": "number of seeds"}),
            Arg(("--books",), {"required": True, "help": "comma-separated Code books"}),
        ),
    ),
    Command(("questions", "stage-a"), "P2.2", "Stage A: provision to situation", (VERSION,)),
    Command(("questions", "stage-b"), "P2.3", "Stage B: situation to questions", (VERSION,)),
    Command(
        ("questions", "check"),
        "P2.4",
        "run the automatic checks",
        (
            VERSION,
            Arg(("--changed-only",), {"action": "store_true", "help": "only edited rows"}),
        ),
    ),
    Command(("sheet", "push"), "P2.4-P2.9", "write the JSONL into the sheet"),
    Command(
        ("sheet", "pull"),
        "P2.4-P2.9",
        "read the sheet back into the JSONL",
        (
            Arg(
                ("--tab",),
                {
                    "default": "review",
                    "choices": ("questions", "review", "legal_test", "pooling", "grading"),
                },
            ),
        ),
    ),
    Command(("questions", "split"), "P2.5", "assign train/dev/test splits", (VERSION,)),
    Command(("questions", "seal"), "P2.7", "seal the splits and hash the test file", (VERSION,)),
    # Runs, pilots and router
    Command(
        ("run",),
        "P3.9",
        "run one condition on one split",
        (Arg(("--config",), {"required": True, "help": "configs/cN.yaml"}), SPLIT),
    ),
    *(
        Command(("pilot", name), step, f"{name} pilot", (SPLIT,))
        for name, step in (
            ("embedder", "P4.1"),
            ("retrieval", "P4.2"),
            ("generator", "P4.3"),
            ("judge", "P4.4"),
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
        Command(("score", name), step, f"score {name}", (VERSION_OPT,))
        for name, step in (
            ("retrieval", "P7.3"),
            ("citations", "P7.4"),
            ("answers", "P7.6"),
            ("language", "P7.7"),
            ("abstention", "P7.7"),
            ("cost", "P7.7"),
        )
    ),
    Command(
        ("sample", "grading"),
        "P7.5",
        "draw the human grading sample",
        (Arg(("--frac",), {"type": float, "default": 0.15}), VERSION_OPT),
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
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ns.version) or ".." in ns.version:
        return _fail(f"--version {ns.version!r} must be a plain name such as v1")
    log = DATA / f"scrape_log_{ns.version}.csv"
    raw = DATA / "raw" / "decisions"
    listing_root = raw / "_listings" / ns.version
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
    if notes.failed_pages:
        for why in notes.failed_pages:
            print(f"error: listing page skipped: {why}", file=sys.stderr)
        return _fail(f"{len(notes.failed_pages)} listing pages failed; rerun to resume")
    return 0


def _ingest_statutes(ns: argparse.Namespace) -> int:
    from lexroute import io
    from lexroute.ingest.articles import ingest_statutes
    from lexroute.scrape.statutes import read_sources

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

    log = DATA / f"scrape_log_{ns.version}.csv"
    meta_out = DATA / f"decisions_meta_{ns.version}.jsonl"
    pass_out = DATA / f"decisions_{ns.version}.jsonl"
    if ns.dry_run:
        print(f"would read {log} and write {meta_out} and {pass_out}")
        return 0
    if not log.exists():
        return _fail(f"{log} not found; run `lexroute scrape decisions` first")
    for p in (meta_out, pass_out):
        if p.exists():
            return _fail(f"{p} already exists; versions are never overwritten")
    res = ingest_decisions(io.read_csv(log, ScrapeLogRow))
    io.write_jsonl(meta_out, res.metas)
    io.write_jsonl(pass_out, res.passages)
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


HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "registry_init": _registry_init,
    "scrape_statutes": _scrape_statutes,
    "scrape_decisions": _scrape_decisions,
    "ingest_statutes": _ingest_statutes,
    "ingest_decisions": _ingest_decisions,
    "ingest_links": _ingest_links,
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
