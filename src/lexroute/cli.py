"""The `lexroute` command and its subcommands (Build specs: Commands by runbook step).

Every command in the spec exists here. Commands that are not built yet print
"not implemented yet" to stderr and exit with status 1. Every command accepts
`--dry-run`; every command that writes data takes `--version`.
"""

from __future__ import annotations

import argparse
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
    Command(("scrape", "statutes"), "P1.1", "download the statutes into data/raw/", (VERSION,)),
    Command(("ingest", "statutes"), "P1.2", "parse statutes into article units", (VERSION,)),
    Command(
        ("scrape", "decisions"),
        "P1.3",
        "scrape SC decisions in a date window",
        (
            Arg(("--from",), {"dest": "date_from", "required": True, "help": "YYYY-MM-DD"}),
            Arg(("--to",), {"dest": "date_to", "required": True, "help": "YYYY-MM-DD"}),
            VERSION,
        ),
    ),
    Command(("ingest", "decisions"), "P1.4", "parse, deduplicate, segment decisions", (VERSION,)),
    Command(("ingest", "links"), "P1.5", "citation links and graph", (VERSION,)),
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


HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "registry_init": _registry_init,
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
