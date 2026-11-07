"""Crawl LawPhil's jurisprudence pages for decisions in a date window (P1.3).

judjuris.html -> juriYYYY/juriYYYY.html -> monYYYY/monYYYY.html -> one row per case.
Only G.R. cases are kept, and only the main decision (the first link in the
row); separate opinions are separate links and are skipped. A row whose main
link is greyed out (`<a class=nya xref=...>`: listed, but no HTML page yet) is
not fetched; it is reported as unavailable. A G.R. row the parser cannot read
(an unexpected link, number or date) is reported too, never dropped. Every decision
fetched or failed gets a row in data/scrape_log_vN.csv. A year or month page
that cannot be fetched is reported and skipped, and the crawl goes on; only the
main index is required.

Decision pages go into the shared raw cache and are never fetched twice. The
listing pages (index, year, month) change as LawPhil adds decisions, so each
data version keeps its own snapshot under `listing_root`
(data/raw/decisions/_listings/<version>/): a new version sees the site as it is
now, and re-running the same version resumes on the same listings. Decisions
already logged `ok` are skipped.
"""

from __future__ import annotations

import calendar
import csv
import datetime as dt
import html
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from lexroute import io
from lexroute.ingest.pages import ENCODING
from lexroute.ingest.segments import gr_numbers, parse_long_date
from lexroute.progress import Progress
from lexroute.schemas import ScrapeLogRow, csv_columns
from lexroute.scrape.cache import Fetcher

INDEX_URL = "https://www.lawphil.net/judjuris/judjuris.html"
_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}
_ROW = re.compile(r"<tr[^>]*class=\"?xy\"?[^>]*>(.*?)</tr>", re.S | re.I)
_FIRST_LINK = re.compile(
    r"<a\s+href=\"([^\"]+)\"\s*>\s*(G\.\s*R\.\s*Nos?\.\s*[^<]+?)\s*</a>\s*<br\s*/?>\s*([^<]+)",
    re.I,
)
# The same first cell when the decision has no HTML page yet.
_NO_PAGE = re.compile(
    r"<a\s+class=\"?nya\"?\s+xref=\"([^\"]+)\"\s*>\s*(G\.\s*R\.\s*Nos?\.\s*[^<]+?)\s*</a>"
    r"\s*<br\s*/?>\s*([^<]+)",
    re.I,
)


@dataclass(frozen=True)
class Listing:
    gr_number: str  # primary, normalised: GR-123456
    url: str
    date: dt.date


def _page(fetcher: Fetcher, url: str, root: Path | None = None) -> str:
    r = fetcher.fetch(url, root)
    if not r.ok:
        raise RuntimeError(f"index page {url}: {r.status} (HTTP {r.http_code})")
    return Path(r.raw_path).read_bytes().decode(ENCODING)


def _join(base: str, href: str) -> str:
    return base.rsplit("/", 1)[0] + "/" + href


def year_urls(index_html: str, start: dt.date, end: dt.date) -> list[str]:
    years = range(start.year, end.year + 1)
    found = dict(re.findall(r'href="(juri(\d{4})/juri\d{4}\.html)"', index_html))
    by_year = {int(y): href for href, y in found.items()}
    return [_join(INDEX_URL, by_year[y]) for y in years if y in by_year]


def month_urls(year_url: str, year_html: str, start: dt.date, end: dt.date) -> list[str]:
    out = []
    for href, mon, year in re.findall(r'href="(([a-z]{3})(\d{4})/\2\3\.html)"', year_html):
        first = dt.date(int(year), _MONTHS[mon], 1)
        last = first.replace(day=calendar.monthrange(first.year, first.month)[1])
        if last >= start and first <= end:
            out.append((first, _join(year_url, href)))
    return [u for _, u in sorted(out)]


def _read_row(rx: re.Pattern[str], row: str) -> tuple[str, str, dt.date] | None:
    """(G.R. number, href, date) of a row this pattern reads; None if it cannot."""
    m = rx.search(row)
    if m is None:
        return None  # not a G.R. case (A.M., A.C., ...) or no main decision link
    href, label, date_text = m.groups()
    try:
        date = parse_long_date(html.unescape(date_text))
    except ValueError:
        return None
    nums = gr_numbers(label)
    return (nums[0], href, date) if nums else None


def _rows(
    rx: re.Pattern[str], month_url: str, month_html: str, start: dt.date, end: dt.date
) -> list[Listing]:
    out = []
    for row in _ROW.findall(month_html):
        r = _read_row(rx, row)
        if r is not None and start <= r[2] <= end:
            out.append(Listing(r[0], _join(month_url, r[1]), r[2]))
    return out


# A G.R. row: its first-cell link (live or greyed out) is labelled "G.R. No." in some form.
_GR_ROW = re.compile(r"<a\b[^>]*>\s*G\.?\s*R\.?\s*Nos?\b", re.I)


def unreadable(month_url: str, month_html: str) -> list[str]:
    """G.R. rows that neither listings() nor unavailable() can read (an unexpected link,
    a label with no G.R. number, a date that does not parse), as '<month url>: <row text>'.
    Their date is unknown, so they are reported whatever the window."""
    out = []
    for row in _ROW.findall(month_html):
        if _GR_ROW.search(row) and not (_read_row(_FIRST_LINK, row) or _read_row(_NO_PAGE, row)):
            text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", row)).split())
            out.append(f"{month_url}: {text[:150]}")
    return out


def listings(month_url: str, month_html: str, start: dt.date, end: dt.date) -> list[Listing]:
    """G.R. main decisions with an HTML page, dated in [start, end]."""
    return _rows(_FIRST_LINK, month_url, month_html, start, end)


def unavailable(month_url: str, month_html: str, start: dt.date, end: dt.date) -> list[Listing]:
    """G.R. decisions listed in [start, end] whose HTML page is not up yet (not fetched)."""
    return _rows(_NO_PAGE, month_url, month_html, start, end)


@dataclass
class CrawlNotes:
    """What a crawl could not collect, for the caller to report."""

    no_page: list[Listing] = field(default_factory=list)  # listed, no HTML page yet
    failed_pages: list[str] = field(default_factory=list)  # year/month pages, with reason
    unread: list[str] = field(default_factory=list)  # G.R. rows the parser cannot read


def crawl(
    fetcher: Fetcher,
    start: dt.date,
    end: dt.date,
    notes: CrawlNotes | None = None,
    listing_root: str | Path | None = None,
) -> Iterator[Listing]:
    """Yield every fetchable listing. The main index must load (RuntimeError if not);
    a year or month page that fails is noted in `notes.failed_pages` and skipped.
    Listing pages are cached under `listing_root` (default: the Fetcher's root)."""
    notes = notes if notes is not None else CrawlNotes()
    root = Path(listing_root) if listing_root is not None else None
    index = _page(fetcher, INDEX_URL, root)
    for y in year_urls(index, start, end):
        try:
            year_html = _page(fetcher, y, root)
        except RuntimeError as e:
            notes.failed_pages.append(str(e))
            continue
        for m in month_urls(y, year_html, start, end):
            try:
                page = _page(fetcher, m, root)
            except RuntimeError as e:
                notes.failed_pages.append(str(e))
                continue
            notes.no_page.extend(unavailable(m, page, start, end))
            notes.unread.extend(unreadable(m, page))
            yield from listings(m, page, start, end)


def scrape_decisions(
    fetcher: Fetcher,
    start: dt.date,
    end: dt.date,
    log_path: str | Path,
    notes: CrawlNotes | None = None,
    listing_root: str | Path | None = None,
) -> list[ScrapeLogRow]:
    """Fetch every listed decision in [start, end]; append one log row per decision.
    Listing pages are cached under `listing_root`, decision pages under the Fetcher's root."""
    p = Path(log_path)
    done = (
        {r.url for r in io.read_csv(p, ScrapeLogRow) if r.status == "ok"} if p.exists() else set()
    )
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(csv_columns(ScrapeLogRow))
    rows = []
    # The listing pages first (cached per version), so the count of decisions to fetch is
    # known before the first one and the screen can show how far along the crawl is.
    print("reading the listing pages ...", flush=True)
    todo = []
    for item in crawl(fetcher, start, end, notes, listing_root):
        if item.url not in done:  # done: logged ok earlier, or listed twice in this crawl
            todo.append(item)
            done.add(item.url)
    print(f"{len(todo)} decisions to fetch", flush=True)
    with Progress(len(todo)) as bar:
        for item in todo:
            bar.start(item.gr_number, "fetching")
            row = _fetch_and_log(fetcher, item, p)
            rows.append(row)
            if row.status == "ok":
                bar.done()
            else:
                bar.failed(row.status + (f" (HTTP {row.http_code})" if row.http_code else ""))
    return rows


def _fetch_and_log(fetcher: Fetcher, item: Listing, p: Path) -> ScrapeLogRow:
    """Fetch one decision page and append its scrape-log row."""
    r = fetcher.fetch(item.url)
    row = ScrapeLogRow(
        gr_number=item.gr_number,
        url=item.url,
        status=r.status,
        http_code=r.http_code,
        attempts=r.attempts,
        fetched_at=r.fetched_at,
        raw_path=r.raw_path,
    )
    with open(p, "a", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(io.csv_row(row, ScrapeLogRow))
    return row
