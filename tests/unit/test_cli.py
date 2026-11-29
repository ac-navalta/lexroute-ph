"""The CLI exposes every command in Build specs, and unbuilt ones say so."""

import subprocess
import sys

import pytest

from lexroute import cli

# Every command in Build specs "Commands by runbook step", spelled exactly.
SPEC_COMMANDS = [
    "registry init",
    "scrape statutes",
    "ingest statutes",
    "scrape decisions",
    "ingest decisions",
    "ingest links",
    "index build",
    "index sanity",
    "card corpus",
    "questions plan",
    "questions reassign",
    "questions stage-a",
    "questions stage-b",
    "questions check",
    "questions report",
    "questions words",
    "questions carry",
    "sheet push",
    "sheet pull",
    "questions split",
    "questions seal",
    "run",
    "demo",
    "pilot embedder",
    "pilot retrieval",
    "pilot generator",
    "pilot judge",
    "pilot relevance",
    "pilot abstain",
    "freeze",
    "router labels",
    "router train",
    "router tune-tau",
    "validity",
    "check-runs",
    "pool",
    "score retrieval",
    "score citations",
    "sample grading",
    "sample demo",
    "score answers",
    "score language",
    "score abstention",
    "score cost",
    "report m0",
    "oracle",
    "analyze main",
    "analyze router",
    "analyze gap",
    "analyze codeswitch",
    "analyze robustness",
    "analyze errors",
    "reproduce",
]

# Minimal valid arguments for each command, so argparse accepts them.
REQUIRED_ARGS = {
    "scrape decisions": ["--from", "2025-01-01", "--to", "2025-12-31", "--version", "v0"],
    "questions plan": [
        "--version",
        "v0",
        "--corpus",
        "v0c",
        "--n",
        "50",
        "--books",
        "IV,V",
        "--writers",
        "glm-5.2,minimax-m3",
    ],
    "run": ["--config", "configs/c2.yaml", "--split", "m0", "--step", "P3.9"],
    "freeze": ["--out", "configs/frozen_v1.yaml"],
    "router labels": ["--runs", "a,b"],
    "router train": ["--features", "complexity"],
    "reproduce": ["--table", "1"],
}


def _args_for(name: str) -> list[str]:
    if name in REQUIRED_ARGS:
        return REQUIRED_ARGS[name]
    cmd = next(c for c in cli.COMMANDS if " ".join(c.path) == name)
    out: list[str] = []
    for arg in cmd.args:
        if arg.kwargs.get("required"):
            flag = arg.flags[0]
            out += [flag, "dev" if flag == "--split" else "v0"]
    return out


def test_command_table_matches_spec_exactly():
    assert sorted(" ".join(c.path) for c in cli.COMMANDS) == sorted(SPEC_COMMANDS)


def test_top_level_help_lists_every_command(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    for name in SPEC_COMMANDS:
        assert f"  {name} " in out, name


BUILT = sorted(" ".join(c.path) for c in cli.COMMANDS if c.handler)
UNBUILT = [c for c in SPEC_COMMANDS if c not in BUILT]


def test_built_commands_listed():
    assert BUILT == [
        "card corpus",
        "demo",
        "index build",
        "index sanity",
        "ingest decisions",
        "ingest links",
        "ingest statutes",
        "questions check",
        "questions plan",
        "questions reassign",
        "questions report",
        "questions stage-a",
        "questions stage-b",
        "questions words",
        "registry init",
        "report m0",
        "run",
        "sample demo",
        "sample grading",
        "score answers",
        "score citations",
        "score cost",
        "score retrieval",
        "scrape decisions",
        "scrape statutes",
        "sheet pull",
        "sheet push",
    ]


@pytest.mark.parametrize("name", UNBUILT)
def test_unbuilt_commands_say_not_implemented(name, capsys):
    code = cli.main(name.split() + _args_for(name))
    assert code == 1
    assert "not implemented yet" in capsys.readouterr().err


@pytest.mark.parametrize("name", SPEC_COMMANDS)
def test_every_command_accepts_dry_run(name):
    ns = cli.build_parser().parse_args(name.split() + _args_for(name) + ["--dry-run"])
    assert ns.dry_run is True


def test_data_writing_commands_require_version():
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["ingest", "statutes"])


def test_bad_split_rejected():
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["run", "--config", "c.yaml", "--split", "holdout"])


def test_bare_group_prints_its_help(capsys):
    assert cli.main(["score"]) == 2
    assert "retrieval" in capsys.readouterr().out


def test_no_command_prints_help(capsys):
    assert cli.main([]) == 2
    assert "commands by runbook step" in capsys.readouterr().out


def test_installed_entry_point_runs():
    result = subprocess.run(
        [sys.executable, "-m", "lexroute.cli", "oracle"], capture_output=True, text=True
    )
    assert result.returncode == 1
    assert "not implemented yet" in result.stderr
