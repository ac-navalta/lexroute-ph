"""JSONL / JSON / CSV read and write, SHA-256 hashing, and data-card helpers.

Two rules are enforced here so no caller can forget them:

* **Versions are never overwritten.** Every writer refuses an existing file
  unless the caller is appending to its own checkpoint (`append_jsonl`).
* **The test split is sealed.** Reading any file whose name starts with `test_`
  raises `SealedTestError` unless the caller passes `sealed_test_ok=True`.
  Only the P6 test run and P7 scoring may pass it; tuning, pilots and router
  training never do (CLAUDE.md hard rule 4). The unsplit `questions_vN.jsonl` also
  holds the test seeds, so readers outside question generation use
  `read_unsealed_seeds`, which withholds them the same way.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

from lexroute.schemas import csv_columns

M = TypeVar("M", bound=BaseModel)
PathLike = str | Path


class SealedTestError(PermissionError):
    """Raised when code tries to read a sealed test_* file without permission."""


# Hashing --------------------------------------------------------------------


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: PathLike, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


# Guards ---------------------------------------------------------------------


def is_sealed_test(path: PathLike) -> bool:
    return Path(path).name.startswith("test_")


def guard_read(path: PathLike, sealed_test_ok: bool = False) -> Path:
    p = Path(path)
    if is_sealed_test(p) and not sealed_test_ok:
        raise SealedTestError(
            f"refusing to read sealed test file {p}: the test split is used only in the P6 "
            "test run and P7 scoring (pass sealed_test_ok=True there and nowhere else)"
        )
    return p


def guard_new(path: PathLike) -> Path:
    """Return the path, creating parent dirs; refuse if the file already exists."""
    p = Path(path)
    if p.exists():
        raise FileExistsError(f"{p} already exists; versions are never overwritten")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


# Records <-> plain dicts ----------------------------------------------------


def to_dict(record: BaseModel | dict) -> dict[str, Any]:
    if isinstance(record, BaseModel):
        return record.model_dump(mode="json", by_alias=True)
    return dict(record)


# JSONL ----------------------------------------------------------------------


def _jsonl_line(record: BaseModel | dict) -> str:
    return json.dumps(to_dict(record), ensure_ascii=False, sort_keys=False) + "\n"


def write_jsonl(path: PathLike, records: Iterable[BaseModel | dict]) -> Path:
    p = guard_new(path)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(_jsonl_line(r))
    return p


def append_jsonl(path: PathLike, record: BaseModel | dict) -> None:
    """Append one line (run checkpoints). Flushes so a killed run loses nothing written."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(_jsonl_line(record))
        f.flush()


def iter_jsonl(
    path: PathLike, model: type[M] | None = None, *, sealed_test_ok: bool = False
) -> Iterator[M | dict]:
    p = guard_read(path, sealed_test_ok)
    with open(p, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{p}:{n}: invalid JSON: {e}") from e
            yield model.model_validate(obj) if model else obj


def read_jsonl(
    path: PathLike, model: type[M] | None = None, *, sealed_test_ok: bool = False
) -> list[M] | list[dict]:
    return list(iter_jsonl(path, model, sealed_test_ok=sealed_test_ok))


def read_unsealed_seeds(path: PathLike, *, sealed_test_ok: bool = False) -> list:
    """The seeds of a questions file with the test split's rows withheld.

    `questions_vN.jsonl` holds every seed, the test split's too (the split is a field), so
    the file-name seal alone does not keep test questions out of a reader. Every reader
    outside question generation (runs, scoring, pilots, router training) loads seeds through
    this function; only the P6 test run and P7 scoring pass `sealed_test_ok=True`."""
    from lexroute.schemas import Seed

    seeds = read_jsonl(path, Seed, sealed_test_ok=sealed_test_ok)
    return seeds if sealed_test_ok else [s for s in seeds if s.split != "test"]


# JSON -----------------------------------------------------------------------


def write_json(path: PathLike, record: BaseModel | dict) -> Path:
    p = guard_new(path)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(to_dict(record), f, ensure_ascii=False, indent=2)
        f.write("\n")
    return p


def read_json(path: PathLike, model: type[M] | None = None, *, sealed_test_ok: bool = False):
    p = guard_read(path, sealed_test_ok)
    with open(p, encoding="utf-8") as f:
        obj = json.load(f)
    return model.model_validate(obj) if model else obj


# CSV ------------------------------------------------------------------------


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list | dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def csv_row(record: BaseModel, model: type[BaseModel]) -> list[str]:
    data = to_dict(record)
    return [_csv_cell(data[c]) for c in csv_columns(model)]


def write_csv(path: PathLike, records: Iterable[BaseModel], model: type[BaseModel]) -> Path:
    p = guard_new(path)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(csv_columns(model))
        for r in records:
            w.writerow(csv_row(r, model))
    return p


def read_csv(path: PathLike, model: type[M], *, sealed_test_ok: bool = False) -> list[M]:
    p = guard_read(path, sealed_test_ok)
    with open(p, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        expected = csv_columns(model)
        if reader.fieldnames != expected:
            raise ValueError(f"{p}: columns {reader.fieldnames} do not match {expected}")
        return [
            model.model_validate({k: (None if v == "" else v) for k, v in row.items()})
            for row in reader
        ]


# Data cards -----------------------------------------------------------------


def file_card(path: PathLike) -> dict[str, Any]:
    """The facts a data card records about one file: name, line count, SHA-256."""
    p = Path(path)
    with open(p, "rb") as f:
        n_lines = sum(1 for _ in f)
    return {"file": p.name, "lines": n_lines, "sha256": sha256_file(p)}
