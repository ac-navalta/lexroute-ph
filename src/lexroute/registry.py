"""Run IDs and rows of `runs/registry.csv` (Build specs: Registry row; P0.3).

Runs register first: a run adds its row (status `running`) before it starts, and
updates the status when it ends. Rows are never deleted.
"""

from __future__ import annotations

import csv
import datetime as dt
import os
import subprocess
import tempfile
from pathlib import Path

from lexroute import io
from lexroute.schemas import RegistryRow, RunStatus, csv_columns

DEFAULT_PATH = Path("runs/registry.csv")
UNKNOWN_COMMIT = "0000000"


def now_iso() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def installed_vcs() -> dict[str, str]:
    """The tag and commit pip recorded when it installed the package from git (Colab runs
    from the Drive folder, not a checkout). Only `vcs_info` is read: the install URL itself
    can hold a token."""
    import importlib.metadata as md
    import json

    try:
        raw = md.distribution("lexroute").read_text("direct_url.json")
        vcs = json.loads(raw or "{}").get("vcs_info") or {}
    except (md.PackageNotFoundError, ValueError):
        return {}
    return {k: str(vcs[k]) for k in ("requested_revision", "commit_id") if vcs.get(k)}


def git_commit(short: int = 7) -> str:
    """The current commit's short hash: from the git checkout, else from the pip install
    record (Colab), else 0000000."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", f"--short={short}", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        if out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        pass
    commit = installed_vcs().get("commit_id")
    return commit[:short] if commit else UNKNOWN_COMMIT


def git_dirty() -> bool:
    """Whether the checkout has uncommitted changes to tracked files. False outside a git
    checkout: a pip install from a tag (Colab) is exactly that tag's code."""
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return False
    return bool(out.stdout.strip())


def code_tag() -> str:
    """The exact git tag of HEAD (e.g. `m0-p3.9`), or the short commit when it has none;
    `-dirty` is added when tracked files have uncommitted changes, so a row never passes
    edited code off as a tag's."""
    try:
        out = subprocess.run(
            ["git", "describe", "--tags", "--exact-match", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return installed_vcs().get("requested_revision") or (
            git_commit() + ("-dirty" if git_dirty() else "")
        )
    return (out.stdout.strip() or git_commit()) + ("-dirty" if git_dirty() else "")


def detect_hardware() -> str:
    """The GPU name from nvidia-smi, or `cpu`. API runs record the API model ID instead."""
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return "cpu"
    names = [n.strip() for n in out.stdout.splitlines() if n.strip()]
    return names[0] if names else "cpu"


def make_run_id(condition: str, split: str, date: dt.date, commit: str) -> str:
    """condition_split_date_commit, e.g. C3_m0_20261110_a1b2c3d."""
    return f"{condition}_{split}_{date:%Y%m%d}_{commit[:7]}"


def new_run_id(path: str | Path, condition: str, split: str, date: dt.date, commit: str) -> str:
    """The ID for a *new* run: the base ID, or base_2, base_3, ... if already registered.

    Resuming a run keeps its existing ID; only call this when starting a new one.
    """
    base = make_run_id(condition, split, date, commit)
    taken = {r.run_id for r in read(path)}
    if base not in taken:
        return base
    n = 2
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def init(path: str | Path = DEFAULT_PATH) -> Path:
    """Create the registry with its header row. Refuses an existing file."""
    p = io.guard_new(path)
    with open(p, "w", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(csv_columns(RegistryRow))
    return p


def read(path: str | Path = DEFAULT_PATH) -> list[RegistryRow]:
    return io.read_csv(path, RegistryRow)


def get(path: str | Path, run_id: str) -> RegistryRow:
    for row in read(path):
        if row.run_id == run_id:
            return row
    raise KeyError(f"run {run_id} is not in {path}")


def add_run(path: str | Path, row: RegistryRow) -> RegistryRow:
    """Append a new row. The run ID must be new and the run not yet finished."""
    if row.status not in ("planned", "running"):
        raise ValueError(f"a new run must be planned or running, not {row.status}")
    if any(r.run_id == row.run_id for r in read(path)):
        raise ValueError(f"run {row.run_id} is already registered in {path}")
    with open(path, "a", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(io.csv_row(row, RegistryRow))
    return row


def update_status(
    path: str | Path,
    run_id: str,
    status: RunStatus,
    *,
    n_questions: int | None = None,
    notes: str | None = None,
) -> RegistryRow:
    """Set a run's status; `done` and `failed` also stamp `finished`."""
    rows = read(path)
    for i, r in enumerate(rows):
        if r.run_id == run_id:
            changes: dict = {"status": status}
            if status in ("done", "failed"):
                changes["finished"] = now_iso()
            if n_questions is not None:
                changes["n_questions"] = n_questions
            if notes is not None:
                changes["notes"] = notes
            rows[i] = RegistryRow.model_validate({**r.model_dump(), **changes})
            _rewrite(path, rows)
            return rows[i]
    raise KeyError(f"run {run_id} is not in {path}")


def _rewrite(path: str | Path, rows: list[RegistryRow]) -> None:
    """Replace the file atomically, so a crash never leaves a half-written registry."""
    p = Path(path)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".registry-", suffix=".csv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(csv_columns(RegistryRow))
            for r in rows:
                w.writerow(io.csv_row(r, RegistryRow))
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def add_dummy_run(
    path: str | Path = DEFAULT_PATH, config_path: str | Path = "configs/c0.yaml"
) -> RegistryRow:
    """Register and finish one complete test row (P0.3 'done when'; G0)."""
    from lexroute.config import load_config

    try:
        config_sha = load_config(config_path).sha256
    except ValueError:
        config_sha = io.sha256_bytes(b"")
    commit = git_commit()
    row = RegistryRow(
        run_id=new_run_id(path, "C0", "m0", dt.date.today(), commit),
        condition="C0",
        split="m0",
        step="P0.3",
        code_tag=commit,
        config_path=str(config_path),
        config_sha256=config_sha,
        corpus_version="v0",
        questions_version="v0",
        index_version="v0",
        generator="stub",
        generator_version="stub-v1",
        judge="none",
        judge_version="none",
        hardware=detect_hardware(),
        started=now_iso(),
        status="running",
        n_questions=0,
        notes="dummy",
    )
    add_run(path, row)
    return update_status(path, row.run_id, "done")
