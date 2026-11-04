"""Indexes over one corpus version (Build specs: BM25 index, Dense index; P1.6).

Every index covers the same units in the same order: each statute unit, then
each decision passage, in file order. Index files are written with UTF-8 and
"\\n" line endings and hold no timestamps, so their hashes do not depend on the OS.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lexroute import io
from lexroute.schemas import DecisionPassage, StatuteUnit

DATA = Path("data")
INDEX = Path("index")


@dataclass(frozen=True)
class Unit:
    """One indexed unit: its IDs, its type and the text that is indexed."""

    unit_id: str
    cite_id: str
    type: str  # "statute" or "decision"
    text: str


@dataclass
class Corpus:
    version: str
    statutes: list[StatuteUnit]
    passages: list[DecisionPassage]
    files: list[Path]

    @property
    def units(self) -> list[Unit]:
        return [statute_unit(s) for s in self.statutes] + [passage_unit(p) for p in self.passages]


def statute_unit(s: StatuteUnit) -> Unit:
    text = f"{s.heading}\n{s.text}" if s.heading else s.text
    return Unit(s.unit_id, s.cite_id, "statute", text)


def passage_unit(p: DecisionPassage) -> Unit:
    return Unit(p.unit_id, p.cite_id, "decision", p.text)


def corpus_files(version: str, data: Path = DATA) -> list[Path]:
    return [data / f"statutes_{version}.jsonl", data / f"decisions_{version}.jsonl"]


def load_corpus(version: str, data: Path = DATA) -> Corpus:
    """Read a version's statute units and decision passages; refuse duplicate unit IDs."""
    files = corpus_files(version, data)
    for p in files:
        if not p.exists():
            raise FileNotFoundError(f"{p} not found")
    statutes = io.read_jsonl(files[0], StatuteUnit)
    passages = io.read_jsonl(files[1], DecisionPassage)
    seen: set[str] = set()
    for uid in [s.unit_id for s in statutes] + [p.unit_id for p in passages]:
        if uid in seen:
            raise ValueError(f"unit_id {uid} appears twice in version {version}")
        seen.add(uid)
    return Corpus(version, statutes, passages, files)


def source_records(files: Iterable[Path]) -> list[dict[str, Any]]:
    """Name, line count and SHA-256 of each corpus file an index was built from."""
    return [io.file_card(p) for p in files]


def dump_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def jsonl_line(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def write_text(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_lines(path: Path, lines: Iterable[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(line)


def units_lines(units: Sequence[Unit], lengths: Sequence[int] | None = None) -> list[str]:
    out = []
    for i, u in enumerate(units):
        rec: dict[str, Any] = {"unit_id": u.unit_id, "cite_id": u.cite_id, "type": u.type}
        if lengths is not None:
            rec["length"] = lengths[i]
        out.append(jsonl_line(rec))
    return out


def read_units(path: Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def staging_dir(final: Path) -> Path:
    """A fresh hidden directory beside `final`; renamed to `final` once complete,
    so a crash never leaves a half-written index version behind."""
    if final.exists():
        raise FileExistsError(f"{final} already exists; index versions are never overwritten")
    tmp = final.parent / f".{final.name}.partial"
    if tmp.exists():
        shutil.rmtree(tmp)  # left by an interrupted build of this same version
    tmp.mkdir(parents=True)
    return tmp


def publish(tmp: Path, final: Path) -> Path:
    if final.exists():
        raise FileExistsError(f"{final} already exists; index versions are never overwritten")
    tmp.rename(final)
    return final


def file_hashes(directory: Path) -> list[tuple[str, int, str]]:
    """(name, bytes, SHA-256) of every file in an index directory, by name."""
    return [
        (p.name, p.stat().st_size, io.sha256_file(p))
        for p in sorted(directory.iterdir(), key=lambda p: p.name)
        if p.is_file()
    ]
