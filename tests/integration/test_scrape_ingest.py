"""Scrapers and ingest end to end, offline: a fixture client serves the saved LawPhil
pages by URL, and any URL without a saved page answers 404."""

import datetime as dt
import shutil
from pathlib import Path

import pytest

from lexroute import cli, io
from lexroute.ingest.citations import build_graph
from lexroute.ingest.segments import ingest_decisions
from lexroute.schemas import (
    DecisionMeta,
    DecisionPassage,
    ScrapeLogRow,
    StatuteUnit,
)
from lexroute.scrape import cache
from lexroute.scrape.cache import Fetcher, Response, cache_path
from lexroute.scrape.decisions import (
    INDEX_URL,
    CrawlNotes,
    crawl,
    listings,
    month_urls,
    scrape_decisions,
    unavailable,
    unreadable,
    year_urls,
)
from lexroute.scrape.statutes import read_sources, scrape_statutes

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "raw"
JAN27 = dt.date(2025, 1, 27)


class FixtureClient:
    def __init__(self, *a, **k):
        self.calls = []

    def get(self, url, headers):
        self.calls.append(url)
        if url.endswith("/robots.txt"):
            return Response(404, b"", {})  # what LawPhil actually answers
        p = cache_path(FIX, url)
        return Response(200, p.read_bytes(), {}) if p.exists() else Response(404, b"", {})


def fetcher(tmp_path, client=None):
    return Fetcher(tmp_path / "raw", client=client or FixtureClient(), sleep=lambda s: None)


# Statutes --------------------------------------------------------------------


def test_scrape_statutes_logs_sources_once(tmp_path):
    f = fetcher(tmp_path)
    rows = scrape_statutes(f, tmp_path / "sources.csv")
    assert [r.source_id for r in rows] == ["lawphil-ra386", "lawphil-eo209"]
    assert all(Path(r.raw_path).exists() and len(r.sha256) == 64 for r in rows)
    n = len(f.client.calls)
    scrape_statutes(f, tmp_path / "sources.csv")  # second run: cache hit, no new row
    assert len(f.client.calls) == n
    assert len(read_sources(tmp_path / "sources.csv")) == 2


def test_scrape_statutes_failure_raises(tmp_path):
    class Down(FixtureClient):
        def get(self, url, headers):
            return Response(404, b"", {}) if url.endswith("robots.txt") else Response(500, b"", {})

    with pytest.raises(RuntimeError, match="lawphil-ra386: failed"):
        scrape_statutes(fetcher(tmp_path, Down()), tmp_path / "sources.csv")


# Decision index pages ----------------------------------------------------------


def _read(*parts):
    return (FIX / "www.lawphil.net" / "judjuris" / Path(*parts)).read_bytes().decode("cp1252")


def test_year_and_month_urls():
    index = _read("judjuris.html")
    assert year_urls(index, dt.date(2025, 1, 1), dt.date(2026, 12, 31)) == [
        "https://www.lawphil.net/judjuris/juri2025/juri2025.html",
        "https://www.lawphil.net/judjuris/juri2026/juri2026.html",
    ]
    y25 = "https://www.lawphil.net/judjuris/juri2025/juri2025.html"
    months = month_urls(
        y25, _read("juri2025", "juri2025.html"), dt.date(2025, 1, 1), dt.date(2025, 12, 31)
    )
    assert len(months) == 12 and months[0].endswith("jan2025/jan2025.html")
    assert month_urls(y25, _read("juri2025", "juri2025.html"), JAN27, JAN27) == [
        "https://www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html"
    ]
    y26 = "https://www.lawphil.net/judjuris/juri2026/juri2026.html"
    m26 = month_urls(
        y26, _read("juri2026", "juri2026.html"), dt.date(2026, 1, 1), dt.date(2026, 12, 31)
    )
    assert [u.rsplit("/", 1)[1] for u in m26] == [
        "jan2026.html", "feb2026.html", "apr2026.html", "aug2026.html"
    ]  # fmt: skip


def test_month_listings():
    url = "https://www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html"
    page = _read("juri2025", "jan2025", "jan2025.html")
    all_jan = listings(url, page, dt.date(2025, 1, 1), dt.date(2025, 1, 31))
    assert len(all_jan) == 29
    assert all(x.url.endswith("_2025.html") for x in all_jan)  # main decisions, not opinions
    jan27 = listings(url, page, JAN27, JAN27)
    assert len(jan27) == 7
    lim = next(x for x in jan27 if x.gr_number == "GR-262727")
    assert lim.url.endswith("/jan2025/gr_262727_2025.html") and lim.date == JAN27


# Decisions: crawl, log, resume ----------------------------------------------


def test_scrape_decisions_logs_every_listing_and_resumes(tmp_path):
    f = fetcher(tmp_path)
    log = tmp_path / "scrape_log_v0.csv"
    rows = scrape_decisions(f, JAN27, JAN27, log)
    assert len(rows) == 7
    ok = [r for r in rows if r.status == "ok"]
    assert sorted(r.gr_number for r in ok) == ["GR-251903", "GR-258710", "GR-262727"]
    failed = [r for r in rows if r.status == "failed"]
    assert len(failed) == 4 and all(r.http_code == 404 and r.attempts == 1 for r in failed)
    # Resume: ok decisions are skipped; failed ones are tried again and logged again.
    again = scrape_decisions(f, JAN27, JAN27, log)
    assert len(again) == 4 and {r.status for r in again} == {"failed"}
    assert len(io.read_csv(log, ScrapeLogRow)) == 11


def test_crawl_needs_its_index_pages(tmp_path):
    class NoIndex(FixtureClient):
        def get(self, url, headers):
            return Response(404, b"", {})

    with pytest.raises(RuntimeError, match="index page"):
        list(crawl(fetcher(tmp_path, NoIndex()), JAN27, JAN27))


# Ingest --------------------------------------------------------------------


def test_ingest_decisions_dedups_and_reports(tmp_path):
    f = fetcher(tmp_path)
    log = tmp_path / "log.csv"
    scrape_decisions(f, JAN27, JAN27, log)
    rows = io.read_csv(log, ScrapeLogRow)
    dup = rows[[r.gr_number for r in rows].index("GR-262727")]
    bad_path = tmp_path / "bad.html"
    bad_path.write_text("<p>FAKE page with no header</p>", encoding="cp1252")
    extra = [
        dup.model_copy(update={"url": dup.url + "?copy"}),
        dup.model_copy(update={"url": "u-bad", "raw_path": str(bad_path), "gr_number": "GR-1"}),
    ]
    res = ingest_decisions(rows + extra)
    assert sorted(m.cite_id for m in res.metas) == ["GR-251903", "GR-258710", "GR-262727"]
    assert res.duplicates == [dup.url + "?copy"]
    assert res.errors[0][0] == "u-bad" and "G.R. line" in res.errors[0][1]
    assert res.fallback_rate == pytest.approx(1 / 3)
    assert len({p.unit_id for p in res.passages}) == len(res.passages)


def test_build_graph():
    statutes = [
        StatuteUnit(unit_id=c, cite_id=c, law="CC", article=c[3:], text="FAKE", cross_refs=x,
                    source_url="u", retrieved_at="t", source_sha256="h")
        for c, x in [("CC-9001", ["CC-9002"]), ("CC-9002", [])]
    ]  # fmt: skip

    def meta(cid, cites):
        return DecisionMeta(cite_id=cid, all_gr_numbers=[cid], date="2025-01-01", division="first",
                            ponente="FAKE, J.", caption="FAKE", criminal_caption=False,
                            civil_relevance=len(cites), cites=cites, segmentation="cues",
                            source_url="u", retrieved_at="t", source_sha256="h")  # fmt: skip

    g = build_graph(
        statutes,
        [
            meta("GR-000001", ["CC-9001", "ROC70-2"]),
            meta("GR-000002", ["CC-9001"]),
            meta("GR-000003", []),
        ],
    )
    assert g.article_to_decisions == {"CC-9001": ["GR-000001", "GR-000002"]}
    assert g.decision_to_articles == {"GR-000001": ["CC-9001"], "GR-000002": ["CC-9001"]}
    assert g.cross_refs == {"CC-9001": ["CC-9002"]}


# The CLI, offline ----------------------------------------------------------


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setattr(cache, "UrllibClient", FixtureClient)
    monkeypatch.setattr(cache.time, "sleep", lambda s: None)


def test_cli_corpus_pipeline_offline(offline, capsys):
    run = cli.main
    assert run(["scrape", "statutes", "--version", "v0"]) == 0
    assert run(["ingest", "statutes", "--version", "v0"]) == 0
    assert "2270 units" in capsys.readouterr().out
    assert run(["ingest", "statutes", "--version", "v0"]) == 1  # never overwritten
    assert "already exists" in capsys.readouterr().err

    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0"]
    assert run(["scrape", "decisions", *args]) == 0
    out = capsys.readouterr().out
    assert "7 decisions logged" in out
    assert "reading the listing pages ..." in out and "7 decisions to fetch" in out
    assert "[1/7] " in out and " fetching ..." in out and "[7/7] " in out
    assert run(["ingest", "decisions", "--version", "v0"]) == 0
    out = capsys.readouterr().out
    assert "3 decisions" in out and "fallback rate 33.3%" in out
    assert run(["ingest", "decisions", "--version", "v0"]) == 1
    assert run(["ingest", "links", "--version", "v0"]) == 0
    assert run(["ingest", "links", "--version", "v0"]) == 1

    data = Path("data")
    units = io.read_jsonl(data / "statutes_v0.jsonl", StatuteUnit)
    assert sum(u.validity == "repealed" for u in units) == 269
    assert len(io.read_jsonl(data / "decisions_meta_v0.jsonl", DecisionMeta)) == 3
    assert io.read_jsonl(data / "decisions_v0.jsonl", DecisionPassage)
    assert (data / "graph_v0.json").exists()
    assert (data / "raw" / "statutes" / "lawphil.net").is_dir()
    assert (data / "raw" / "decisions" / "www.lawphil.net").is_dir()


@pytest.mark.parametrize(
    "argv",
    [
        ["scrape", "statutes", "--version", "v0", "--dry-run"],
        [
            "scrape",
            "decisions",
            "--from",
            "2025-01-01",
            "--to",
            "2026-12-31",
            "--version",
            "v0",
            "--dry-run",
        ],
        ["ingest", "statutes", "--version", "v0", "--dry-run"],
        ["ingest", "decisions", "--version", "v0", "--dry-run"],
        ["ingest", "links", "--version", "v0", "--dry-run"],
    ],
)
def test_cli_dry_runs_touch_nothing(argv, capsys):
    assert cli.main(argv) == 0
    assert "would" in capsys.readouterr().out
    assert not Path("data").exists()


@pytest.mark.parametrize(
    "argv, msg",
    [
        (
            [
                "scrape",
                "decisions",
                "--from",
                "2025-13-01",
                "--to",
                "2025-12-31",
                "--version",
                "v0",
            ],
            "YYYY-MM-DD",
        ),
        (
            [
                "scrape",
                "decisions",
                "--from",
                "2025-12-31",
                "--to",
                "2025-01-01",
                "--version",
                "v0",
            ],
            "before",
        ),
        (["ingest", "statutes", "--version", "v0"], "Civil Code row"),
        (["ingest", "decisions", "--version", "v0"], "not found"),
        (["ingest", "links", "--version", "v0"], "not found"),
    ],
)
def test_cli_errors(argv, msg, capsys):
    assert cli.main(argv) == 1
    assert msg in capsys.readouterr().err


def test_cli_scrape_statutes_failure(monkeypatch, capsys):
    class Down(FixtureClient):
        def get(self, url, headers):
            return Response(404, b"", {}) if url.endswith("robots.txt") else Response(503, b"", {})

    monkeypatch.setattr(cache, "UrllibClient", Down)
    monkeypatch.setattr(cache.time, "sleep", lambda s: None)
    assert cli.main(["scrape", "statutes", "--version", "v0"]) == 1
    assert "failed" in capsys.readouterr().err


def test_ingest_statutes_needs_the_family_code_row(monkeypatch, capsys):
    # Code review: without the EO 209 row, the 269 repealed articles shipped as unverified.
    class NoFamilyCode(FixtureClient):
        def get(self, url, headers):
            return Response(404, b"", {}) if "eo_209" in url else super().get(url, headers)

    monkeypatch.setattr(cache, "UrllibClient", NoFamilyCode)
    monkeypatch.setattr(cache.time, "sleep", lambda s: None)
    assert cli.main(["scrape", "statutes", "--version", "v0"]) == 1  # the Civil Code row stays
    assert [r.source_id for r in read_sources("data/sources.csv")] == ["lawphil-ra386"]
    assert cli.main(["ingest", "statutes", "--version", "v0"]) == 1
    assert "no Family Code row" in capsys.readouterr().err
    assert not Path("data/statutes_v0.jsonl").exists()


def test_ingest_decisions_refuses_existing_outputs(offline, capsys):
    Path("data").mkdir()
    shutil.copy(FIX / "README.md", "data/decisions_meta_v0.jsonl")
    Path("data/scrape_log_v0.csv").write_text(",".join(ScrapeLogRow.model_fields) + "\n")
    assert cli.main(["ingest", "decisions", "--version", "v0"]) == 1
    assert "already exists" in capsys.readouterr().err


# Month-page quirks found in the v0 crawl (saved pages, 2026-11-03) -------------

WIDE = (dt.date(2025, 1, 1), dt.date(2026, 12, 31))


@pytest.mark.parametrize(
    "month, n, typo_rows",
    [
        # "April 2,2025": no space after the comma
        (("juri2025", "apr2025", "apr2025.html"), 51, {"GR-262376": "2025-04-02"}),
        # "August 6 , 2025" and "August 4 , 2025": a space before the comma
        (
            ("juri2025", "aug2025", "aug2025.html"),
            20,
            {"GR-241587": "2025-08-06", "GR-243317": "2025-08-04"},
        ),
    ],
)
def test_listing_tolerates_date_typos(month, n, typo_rows):
    url = "https://www.lawphil.net/judjuris/" + "/".join(month)
    found = {x.gr_number: str(x.date) for x in listings(url, _read(*month), *WIDE)}
    assert len(found) == n
    assert {k: found.get(k) for k in typo_rows} == typo_rows


def test_rows_without_an_html_page_are_reported_not_fetched():
    month = ("juri2026", "jan2026", "jan2026.html")
    url = "https://www.lawphil.net/judjuris/" + "/".join(month)
    page = _read(*month)
    listed = {x.gr_number for x in listings(url, page, *WIDE)}
    missing = unavailable(url, page, *WIDE)
    assert [x.gr_number for x in missing] == ["GR-261757", "GR-278353", "GR-279413"]
    assert not listed & {x.gr_number for x in missing}
    assert missing[0].url.endswith("/jan2026/gr_261757_2026.html")
    assert str(missing[0].date) == "2026-01-29"


def _row(cell):
    return f'<tr class="xy"><td>{cell}</td><td>FAKE A vs. FAKE B</td></tr>'


def test_rows_the_parser_cannot_read_are_reported_not_dropped():
    # Code review: such rows were not fetched, logged or noted, and the card replays the parser.
    url = "https://www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html"
    page = "".join(
        _row(cell + " <br />January 6, 2025")
        for cell in (
            '<a href="gr_000001_2025.html">G.R. No. 000001</a>',
            '<a href="gr_000002_2025.html">G.R. Nos. 000002 AND 000003</a>',  # readable now
            '<a target="_blank" href="gr_000004_2025.html">G.R. No. 000004</a>',
            '<a href="gr_000005_2025.html">G.R No. 000005</a>',
            '<a href="am_000006_2025.html">A.M. No. 000006</a>',  # not a G.R. case
        )
    ) + _row('<a href="gr_000007_2025.html">G.R. No. 000007</a> <br />Janury 6, 2025')
    assert [x.gr_number for x in listings(url, page, *WIDE)] == ["GR-000001", "GR-000002"]
    bad = unreadable(url, page)
    assert [b.split(": ", 1)[0] for b in bad] == [url] * 3
    assert ["000004" in bad[0], "000005" in bad[1], "000007" in bad[2]] == [True] * 3


def test_cli_reports_rows_it_cannot_read(offline, monkeypatch, capsys):
    class OddRow(FixtureClient):
        def get(self, url, headers):
            r = super().get(url, headers)
            if url.endswith("/jan2025/jan2025.html"):
                odd = '<a target="_blank" href="gr_000004_2025.html">G.R. No. 000004</a>'
                r = Response(200, r.body + _row(odd + " <br />January 27, 2025").encode(), {})
            return r

    monkeypatch.setattr(cache, "UrllibClient", OddRow)
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0"]
    assert cli.main(["scrape", "decisions", *args]) == 1
    err = capsys.readouterr().err
    assert "1 G.R. rows could not be read" in err and "G.R. No. 000004" in err


def test_crawl_collects_rows_without_a_page(tmp_path):
    jan = (dt.date(2026, 1, 1), dt.date(2026, 1, 31))
    notes = CrawlNotes()
    got = list(crawl(fetcher(tmp_path), *jan, notes))
    assert len(got) == 3 and [x.gr_number for x in notes.no_page] == ["GR-261757", "GR-279413"]
    assert notes.failed_pages == []


def test_crawl_skips_a_failed_month_page_and_goes_on(tmp_path):
    class NoFeb(FixtureClient):
        def get(self, url, headers):
            if url.endswith("/feb2026/feb2026.html"):
                self.calls.append(url)
                return Response(503, b"", {})
            return super().get(url, headers)

    notes = CrawlNotes()
    got = list(crawl(fetcher(tmp_path, NoFeb()), dt.date(2026, 1, 1), dt.date(2026, 4, 30), notes))
    # Jan is listed; Feb fails (503) and the crawl goes on to Apr (not saved: 404).
    assert {x.url.rsplit("/", 2)[1] for x in got} == {"jan2026"}
    assert [w.split("/")[-1] for w in notes.failed_pages] == [
        "feb2026.html: failed (HTTP 503)",
        "apr2026.html: failed (HTTP 404)",
    ]


def test_cli_reports_failed_listing_pages(offline, monkeypatch, capsys):
    class NoFeb(FixtureClient):
        def get(self, url, headers):
            if url.endswith("/feb2026/feb2026.html"):
                return Response(503, b"", {})
            return super().get(url, headers)

    monkeypatch.setattr(cache, "UrllibClient", NoFeb)
    args = ["--from", "2026-02-01", "--to", "2026-02-28", "--version", "v0"]
    assert cli.main(["scrape", "decisions", *args]) == 1
    err = capsys.readouterr().err
    assert "listing page skipped" in err and "1 listing pages failed; rerun to resume" in err


def test_cli_index_failure_is_a_clean_error(offline, monkeypatch, capsys):
    class NoIndex(FixtureClient):
        def get(self, url, headers):
            if url.endswith("/judjuris.html"):
                return Response(500, b"", {})
            return super().get(url, headers)

    monkeypatch.setattr(cache, "UrllibClient", NoIndex)
    args = ["--from", "2026-02-01", "--to", "2026-02-28", "--version", "v0"]
    assert cli.main(["scrape", "decisions", *args]) == 1
    assert "error: index page" in capsys.readouterr().err


def test_cli_reports_rows_without_a_page(offline, capsys):
    args = ["--from", "2026-01-01", "--to", "2026-01-31", "--version", "v0"]
    assert cli.main(["scrape", "decisions", *args]) == 0
    out = capsys.readouterr().out
    assert "3 decisions logged" in out and "2 listed without an HTML page" in out
    assert "GR-261757 2026-01-29" in out and "GR-279413 2026-01-14" in out


def test_listing_keeps_a_letter_prefixed_gr_number():
    month = ("juri2025", "nov2025", "nov2025.html")
    url = "https://www.lawphil.net/judjuris/" + "/".join(month)
    found = {x.gr_number: x for x in listings(url, _read(*month), *WIDE)}
    assert len(found) == 10  # "November 3,2025" typo rows included
    e = found["GR-E-01837"]
    assert str(e.date) == "2025-11-03" and e.url.endswith("/nov2025/gr_01837_2025.html")


def test_crawl_skips_a_failed_year_page_and_goes_on(tmp_path):
    class No2025(FixtureClient):
        def get(self, url, headers):
            if url.endswith("/juri2025/juri2025.html"):
                return Response(503, b"", {})
            return super().get(url, headers)

    notes = CrawlNotes()
    got = list(
        crawl(fetcher(tmp_path, No2025()), dt.date(2025, 12, 1), dt.date(2026, 1, 31), notes)
    )
    assert {x.url.rsplit("/", 2)[1] for x in got} == {"jan2026"}  # 2026 still crawled
    assert [w.split("/")[-1] for w in notes.failed_pages] == ["juri2025.html: failed (HTTP 503)"]


# Listing pages: one snapshot per data version ----------------------------------

LISTING_PAGES = ("judjuris.html", "juri2025.html", "jan2025.html")


def test_listing_pages_are_kept_per_version(tmp_path):
    f = fetcher(tmp_path)
    v0 = tmp_path / "raw" / "_listings" / "v0"
    scrape_decisions(f, JAN27, JAN27, tmp_path / "scrape_log_v0.csv", listing_root=v0)
    jj = Path("www.lawphil.net", "judjuris")
    # Listing pages in the version's snapshot; decision pages in the shared cache.
    assert (v0 / jj / "judjuris.html").exists() and (
        v0 / jj / "juri2025/jan2025/jan2025.html"
    ).exists()
    assert not (tmp_path / "raw" / jj / "judjuris.html").exists()
    assert (tmp_path / "raw" / jj / "juri2025/jan2025/gr_251903_2025.html").exists()

    def listing_calls():
        return sum(u.endswith(LISTING_PAGES) for u in f.client.calls)

    def decision_calls():
        return sum("/gr_" in u for u in f.client.calls)

    assert listing_calls() == 3
    n_dec = decision_calls()
    # Resuming the same version reuses its listing snapshot.
    scrape_decisions(f, JAN27, JAN27, tmp_path / "scrape_log_v0.csv", listing_root=v0)
    assert listing_calls() == 3
    # A new version fetches the listing pages once more; ok decision pages are never
    # refetched (only the 4 that failed with 404 are tried again).
    v1 = tmp_path / "raw" / "_listings" / "v1"
    scrape_decisions(f, JAN27, JAN27, tmp_path / "scrape_log_v1.csv", listing_root=v1)
    assert listing_calls() == 6 and (v1 / jj / "judjuris.html").exists()
    assert decision_calls() == n_dec + 4 + 4  # the v0 resume and the v1 run each retry 4


def test_listing_snapshot_shares_the_rate_limit(tmp_path):
    t = []
    f = Fetcher(tmp_path / "raw", client=FixtureClient(), sleep=t.append, clock=lambda: 0.0)
    f.fetch(INDEX_URL, root=tmp_path / "listings")
    f.fetch("https://www.lawphil.net/judjuris/juri2025/jan2025/gr_251903_2025.html")
    assert t == [5.0, 5.0]  # robots.txt, then each page waits its turn, whichever cache


def test_cli_keeps_listing_pages_per_version(offline, capsys):
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0"]
    assert cli.main(["scrape", "decisions", *args]) == 0
    raw = Path("data", "raw", "decisions")
    assert (raw / "_listings/v0/www.lawphil.net/judjuris/judjuris.html").exists()
    assert not (raw / "www.lawphil.net/judjuris/judjuris.html").exists()
    assert cli.main(["scrape", "decisions", *args, "--dry-run"]) == 0
    # Path() so the check holds on Windows too, where the CLI prints data\raw\...
    assert str(Path("_listings", "v0")) in capsys.readouterr().out


def test_cli_never_adds_to_a_version_without_its_listing_snapshot(offline, capsys):
    # Code review: v0/v0b keep their listings in the shared cache, and a rerun fetched new
    # listing pages and appended rows to their finished scrape logs.
    log = Path("data/scrape_log_v0b.csv")
    log.parent.mkdir()
    log.write_text(",".join(ScrapeLogRow.model_fields) + "\nGR-000001,u,ok,200,1,t,p\n")
    before = log.read_bytes()
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0b"]
    for dry in (["--dry-run"], []):
        assert cli.main(["scrape", "decisions", *args, *dry]) == 1
        assert "cannot resume" in capsys.readouterr().err
    assert log.read_bytes() == before
    assert not Path("data/raw").exists()


def test_cli_resumes_a_version_whose_log_has_only_its_header(offline):
    # A crawl that failed on the main index leaves a header-only log and no snapshot.
    Path("data").mkdir()
    Path("data/scrape_log_v0.csv").write_text(",".join(ScrapeLogRow.model_fields) + "\n")
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0"]
    assert cli.main(["scrape", "decisions", *args]) == 0
    assert len(Path("data/scrape_log_v0.csv").read_text().splitlines()) > 1


@pytest.mark.parametrize("version", ["../v0", "v0/x", "", ".hidden"])
def test_cli_rejects_a_version_that_is_not_a_plain_name(offline, capsys, version):
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", version]
    assert cli.main(["scrape", "decisions", *args]) == 1
    assert "must be a plain name" in capsys.readouterr().err
    assert not Path("data").exists()


@pytest.mark.parametrize("command", ["statutes", "decisions", "links"])
@pytest.mark.parametrize("version", ["x/../raw/statutes/evil", "v1 final", "..", ""])
def test_ingest_rejects_a_version_that_is_not_a_plain_name(capsys, command, version):
    # Code review: "x/../raw/statutes/evil" made `ingest statutes` write into data/raw/.
    for dry in ([], ["--dry-run"]):
        assert cli.main(["ingest", command, "--version", version, *dry]) == 1
        assert "must be a plain name" in capsys.readouterr().err
    assert not Path("data").exists()


# Re-parsing another version's saved pages (--pages-from, 2026-11-05) ---------


def _crawl_v0(run, capsys):
    assert run(["scrape", "statutes", "--version", "v0"]) == 0
    assert run(["ingest", "statutes", "--version", "v0"]) == 0
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0"]
    assert run(["scrape", "decisions", *args]) == 0
    assert run(["ingest", "decisions", "--version", "v0"]) == 0
    assert run(["ingest", "links", "--version", "v0"]) == 0
    capsys.readouterr()


def test_pages_from_reparses_the_same_pages_without_the_network(offline, monkeypatch, capsys):
    run = cli.main
    _crawl_v0(run, capsys)

    class NoNetwork:
        def __init__(self, *a, **k):
            pass

        def get(self, url, headers):
            raise AssertionError(f"--pages-from contacted {url}")

    monkeypatch.setattr(cache, "UrllibClient", NoNetwork)
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 0
    out = capsys.readouterr().out
    assert "pages from v0: copied data/scrape_log_v0.csv (7 rows)" in out.replace("\\", "/")
    assert "3 decisions" in out and "0 failed to parse" in out
    data = Path("data")
    # Same pages, same code: the copied log and both outputs match v0 byte for byte.
    for name in ("scrape_log_{}.csv", "decisions_meta_{}.jsonl", "decisions_{}.jsonl"):
        assert (data / name.format("v0c")).read_bytes() == (data / name.format("v0")).read_bytes()
    assert run(["ingest", "statutes", "--version", "v0c"]) == 0
    assert run(["ingest", "links", "--version", "v0c"]) == 0
    for name in ("statutes_{}.jsonl", "graph_{}.json"):
        assert (data / name.format("v0c")).read_bytes() == (data / name.format("v0")).read_bytes()


def test_pages_from_never_overwrites_and_is_never_crawled_into(offline, capsys):
    run = cli.main
    _crawl_v0(run, capsys)
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 0
    before = Path("data/decisions_v0c.jsonl").read_bytes()
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 1
    assert "already exists" in capsys.readouterr().err
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0c"]
    assert run(["scrape", "decisions", *args]) == 1  # no listing snapshot of its own
    assert Path("data/decisions_v0c.jsonl").read_bytes() == before


def test_pages_from_refuses_a_version_that_already_has_a_log(offline, capsys):
    run = cli.main
    _crawl_v0(run, capsys)
    Path("data/scrape_log_v0c.csv").write_text(",".join(ScrapeLogRow.model_fields) + "\n")
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 1
    assert "scrape_log_v0c.csv already exists" in capsys.readouterr().err.replace("\\", "/")
    assert not Path("data/decisions_v0c.jsonl").exists()


@pytest.mark.parametrize(
    "argv, msg",
    [
        (["--version", "v0c", "--pages-from", "v0"], "--pages-from needs that version's"),
        (["--version", "v0", "--pages-from", "v0"], "must name another version"),
        (["--version", "v0c", "--pages-from", "../v0"], "--pages-from '../v0' must be"),
    ],
)
def test_pages_from_errors(argv, msg, capsys):
    assert cli.main(["ingest", "decisions", *argv]) == 1
    assert msg in capsys.readouterr().err
    assert not Path("data").exists()


def test_pages_from_writes_nothing_when_a_saved_page_is_missing(offline, capsys):
    run = cli.main
    _crawl_v0(run, capsys)
    rows = io.read_csv(Path("data/scrape_log_v0.csv"), ScrapeLogRow)
    Path(next(r.raw_path for r in rows if r.status == "ok")).unlink()
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 1
    assert "a saved page is missing" in capsys.readouterr().err
    for name in ("scrape_log_v0c.csv", "decisions_meta_v0c.jsonl", "decisions_v0c.jsonl"):
        assert not (Path("data") / name).exists()


def test_pages_from_dry_run_touches_nothing(capsys):
    argv = ["ingest", "decisions", "--version", "v0c", "--pages-from", "v0b", "--dry-run"]
    assert cli.main(argv) == 0
    out = capsys.readouterr().out.replace("\\", "/")
    assert "would copy data/scrape_log_v0b.csv to data/scrape_log_v0c.csv" in out
    assert not Path("data").exists()


def test_a_failed_write_keeps_nothing_so_it_can_be_rerun(offline, monkeypatch, capsys):
    run = cli.main
    _crawl_v0(run, capsys)
    real = io.write_jsonl

    def full_disk(path, records):
        if "decisions_v0c" in str(path):
            Path(path).write_text("partial")
            raise OSError(28, "No space left on device")
        return real(path, records)

    monkeypatch.setattr(io, "write_jsonl", full_disk)
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 1
    assert "nothing kept, so it can be rerun" in capsys.readouterr().err
    for name in ("scrape_log_v0c.csv", "decisions_meta_v0c.jsonl", "decisions_v0c.jsonl"):
        assert not (Path("data") / name).exists()
    monkeypatch.setattr(io, "write_jsonl", real)
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 0
