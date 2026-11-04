"""Collect the statute pages (P1.1). Writes data/raw/statutes/ and data/sources.csv.

Only the sources listed here are fetched. RA 9653 and Rule 70 are added once
the team picks their pages (ETHICS.md: TO CHOOSE).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from lexroute import io
from lexroute.schemas import SourceRow, csv_columns
from lexroute.scrape.cache import Fetcher


@dataclass(frozen=True)
class StatuteSource:
    source_id: str
    law: str
    url: str
    role: str  # "corpus" (parsed into units) or "validity" (read for repeal notes only)


LAWPHIL = "https://lawphil.net"
SOURCES: tuple[StatuteSource, ...] = (
    StatuteSource(
        "lawphil-ra386", "CC", f"{LAWPHIL}/statutes/repacts/ra1949/ra_386_1949.html", "corpus"
    ),
    StatuteSource(
        "lawphil-eo209", "EO209", f"{LAWPHIL}/executive/execord/eo1987/eo_209_1987.html", "validity"
    ),
)


def read_sources(path: str | Path) -> list[SourceRow]:
    p = Path(path)
    return io.read_csv(p, SourceRow) if p.exists() else []


def append_source(path: str | Path, row: SourceRow) -> bool:
    """Add a row unless the same source with the same hash is already logged."""
    p = Path(path)
    rows = read_sources(p)
    if any(r.source_id == row.source_id and r.sha256 == row.sha256 for r in rows):
        return False
    new = not p.exists()
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(csv_columns(SourceRow))
        w.writerow(io.csv_row(row, SourceRow))
    return True


def scrape_statutes(fetcher: Fetcher, sources_csv: str | Path) -> list[SourceRow]:
    """Fetch every source (cached pages are not refetched) and log it in sources.csv."""
    logged = []
    for src in SOURCES:
        r = fetcher.fetch(src.url)
        if not r.ok:
            raise RuntimeError(f"{src.source_id}: {r.status} (HTTP {r.http_code}) for {src.url}")
        row = SourceRow(
            source_id=src.source_id,
            law=src.law,
            url=src.url,
            retrieved_at=r.fetched_at,
            raw_path=r.raw_path,
            sha256=r.sha256,
        )
        append_source(sources_csv, row)
        logged.append(row)
    return logged
