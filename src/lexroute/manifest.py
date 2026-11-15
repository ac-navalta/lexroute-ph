"""The run manifest: what a run was made of (Build specs: Run manifest; Testing: Reproducing
any reported number).

`runs/<run_id>.manifest.json` is written once, when a run registers. It records what the
registry row and the config hash do not: the exact code, the installed packages, the text of
every prompt, the model's `configs/models.yaml` entry and the fingerprints of the data files.
Three things rest on it:

* **A number can be traced to its inputs.** The row names a questions *version*; the seed
  file of a version is rewritten by `check` and `sheet pull`, so only its fingerprint says
  which text the run asked.
* **Colab installs are recorded.** The notebooks install with pip, which does not read
  `uv.lock`, so the package versions a run really used are written down here.
* **A resumed run is one run.** `--resume` is refused when the code, a prompt, the model
  entry or a data file differs from what the manifest holds, so one log never mixes two
  versions of anything.
"""

from __future__ import annotations

import importlib.metadata as md
import json
import platform
from pathlib import Path
from typing import Any

from lexroute import io, registry

# The parts a resumed run must share with the run it continues.
MUST_MATCH = ("code", "config", "prompts", "model", "data")


def path_of(runs_dir: Path, run_id: str) -> Path:
    return runs_dir / f"{run_id}.manifest.json"


def packages() -> dict[str, str]:
    """Every installed distribution and its version, by name."""
    found = {}
    for dist in md.distributions():
        name = dist.metadata["Name"]
        if name:
            found[name.lower()] = dist.version
    return dict(sorted(found.items()))


def file_record(path: Path, cache: dict[str, str] | None = None) -> dict[str, str]:
    """A file's path and SHA-256 (`cache` saves hashing one file once per config)."""
    key = str(path)
    if cache is None or key not in cache:
        digest = io.sha256_file(path)
        if cache is None:
            return {"path": path.as_posix(), "sha256": digest}
        cache[key] = digest
    return {"path": path.as_posix(), "sha256": cache[key]}


def code_record() -> dict[str, Any]:
    return {
        "tag": registry.code_tag(),
        "commit": registry.git_commit(40),
        "dirty": registry.git_dirty(),
    }


def build(
    *,
    run_id: str,
    config: dict[str, Any],
    prompts: dict[str, dict[str, str]],
    model: dict[str, Any],
    data: dict[str, dict[str, str]],
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "created": registry.now_iso(),
        "code": code_record(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "config": config,
        "prompts": prompts,
        "model": model,
        "data": data,
        "packages": packages(),
    }


def write(runs_dir: Path, manifest: dict[str, Any]) -> Path:
    """Written once: a run's manifest is never replaced."""
    return io.write_json(path_of(runs_dir, manifest["run_id"]), manifest)


def read(runs_dir: Path, run_id: str) -> dict[str, Any] | None:
    """The run's manifest, or None for a run registered before manifests existed."""
    p = path_of(runs_dir, run_id)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def _core(m: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The facts that make a run the same run: the commit (a tag added to it later changes
    nothing), the config's hash (not how its path was typed), each prompt's and data file's
    fingerprint (not its path), and the model's settings."""
    code, config = m.get("code") or {}, m.get("config") or {}
    return {
        "code": {"commit": code.get("commit"), "dirty": code.get("dirty")},
        "config": {"sha256": config.get("sha256")},
        "prompts": {k: v.get("sha256") for k, v in (m.get("prompts") or {}).items()},
        "model": dict(m.get("model") or {}),
        "data": {k: v.get("sha256") for k, v in (m.get("data") or {}).items()},
    }


def differences(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """What differs between a run's manifest and the same facts now, in words; empty when a
    resume would continue the same run. Packages, the platform and the hardware may differ
    (a resumed Colab session is a new machine); each log line still names its hardware."""
    a, b = _core(old), _core(new)
    out: list[str] = []
    for part in MUST_MATCH:
        keys = sorted(k for k in set(a[part]) | set(b[part]) if a[part].get(k) != b[part].get(k))
        if keys:
            out.append(f"{part}: {', '.join(keys)}")
    return out
