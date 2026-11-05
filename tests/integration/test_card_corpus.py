"""`lexroute card corpus` (P1.7) on a small corpus built offline from the saved pages.

The pipeline runs through the real CLI with a fixture client that serves the saved
LawPhil pages by URL (any other URL answers 404), as in test_scrape_ingest.py.
"""

import datetime as dt
import json
import shutil
from pathlib import Path

import pytest

from lexroute import cards, cli, io
from lexroute.scrape import cache
from lexroute.scrape.cache import Response, cache_path

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "raw"
CARD = Path("docs") / "cards" / "corpus_card_v0.md"
NOTES = Path("docs") / "cards" / "corpus_notes_v0.md"


class FixtureClient:
    def __init__(self, *a, **k):
        pass

    def get(self, url, headers):
        if url.endswith("/robots.txt"):
            return Response(404, b"", {})
        p = cache_path(FIX, url)
        return Response(200, p.read_bytes(), {}) if p.exists() else Response(404, b"", {})


@pytest.fixture
def v0(monkeypatch):
    """A v0 corpus: the whole Civil Code and the decisions dated 2025-01-27 (3 parse)."""
    monkeypatch.setattr(cache, "UrllibClient", FixtureClient)
    monkeypatch.setattr(cache.time, "sleep", lambda s: None)
    run = cli.main
    assert run(["scrape", "statutes", "--version", "v0"]) == 0
    assert run(["ingest", "statutes", "--version", "v0"]) == 0
    args = ["--from", "2025-01-27", "--to", "2025-01-27", "--version", "v0"]
    assert run(["scrape", "decisions", *args]) == 0
    assert run(["ingest", "decisions", "--version", "v0"]) == 0
    assert run(["ingest", "links", "--version", "v0"]) == 0


def _card(**kw):
    return cards.build_card("v0", today=dt.date(2026, 11, 4), commit="abc1234", **kw)


def test_card_corpus_writes_once(v0, capsys):
    capsys.readouterr()
    assert cli.main(["card", "corpus", "--version", "v0", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert f"would write {CARD}" in out and f"{NOTES} not found" in out
    assert not CARD.exists()

    assert cli.main(["card", "corpus", "--version", "v0"]) == 0
    assert f"wrote {CARD}" in capsys.readouterr().out
    first = CARD.read_bytes()
    assert b"\r" not in first and first.startswith(b"# Corpus card: v0\n")

    assert cli.main(["card", "corpus", "--version", "v0"]) == 1
    assert "written once" in capsys.readouterr().err
    assert cli.main(["card", "corpus", "--version", "v0", "--dry-run"]) == 1
    assert CARD.read_bytes() == first


def test_card_contents(v0):
    text = _card()
    sha = io.sha256_file(Path("data") / "statutes_v0.jsonl")
    assert "| `data/statutes_v0.jsonl` |" in text and sha in text
    assert "with lexroute 0.1.0 at `abc1234`" in text and "on 2026-11-04" in text
    # Counts by source and book; validity (first pass).
    assert "| Statute units, CC | 2,270 | 2,270 articles; 0 split parts |" in text
    assert "| CC preliminary (no book) | 36 |" in text and "| CC Book IV | 1,096 |" in text
    assert "| **All** | 2,270 | 1 | 269 | 2,000 |" in text
    assert "Validity status: **first pass**" in text
    # Decisions: window, tags, fallback rate.
    assert "decisions dated 2025-01-27 to 2025-01-27" in text
    assert "- **Fallback rate:** 33.3% (1 of 3 decisions)." in text
    assert "| Criminal caption (`criminal_caption`) | 1 | 33.3% |" in text
    # Citing decisions per book; the graph.
    assert "## Citing decisions per Code book" in text and "| **Any book** |" in text
    assert "**Citation graph** (`graph_v0.json`)" in text
    # Known gaps: the 4 decisions with no saved page failed with 404.
    assert text.count("| failed | 404 | 1 |") == 4  # a 404 is final: one attempt
    assert "Read offline from `data/raw/decisions/_listings/v0`, rows dated 2025-01-27 to" in text
    assert "7 G.R. rows with an HTML page, 0 of them listed more than once." in text
    assert "Every row with an HTML page is in the scrape log." in text
    assert "- Passages that would change: 0 of" in text and "in 0 decisions." in text
    assert "- Decisions whose metadata would change: 0." in text
    assert "None (`docs/cards/corpus_notes_v0.md` does not exist)." in text
    assert "No index of this version" in text
    assert text.count("- [ ] ") == 3
    assert _card() == text  # the same inputs give the same card


def test_card_includes_team_notes_and_index_hashes(v0):
    NOTES.parent.mkdir(parents=True)
    NOTES.write_text("- **FAKE note:** kept as written.\n", encoding="utf-8")
    assert cli.main(["index", "build", "--version", "v0", "--part", "bm25"]) == 0
    text = _card(reparse=False)
    assert "Copied verbatim from `docs/cards/corpus_notes_v0.md`." in text
    assert "- **FAKE note:** kept as written." in text
    sha = io.sha256_file(Path("index") / "bm25_v0" / "postings.jsonl")
    assert "| `index/bm25_v0/postings.jsonl` |" in text and sha in text
    assert "**Re-parse with the current code**\n\nNot checked." in text


def test_reparse_finds_changed_passages_and_metadata(v0):
    data = Path("data")
    metas = [
        json.loads(x)
        for x in (data / "decisions_meta_v0.jsonl").read_text("utf-8").split("\n")
        if x
    ]
    passages = [
        json.loads(x) for x in (data / "decisions_v0.jsonl").read_text("utf-8").split("\n") if x
    ]
    metas[0]["ponente"] = "FAKE, J."
    passages[0]["segment"] = "other" if passages[0]["segment"] != "other" else "facts"
    for name, recs in (("decisions_meta_v0.jsonl", metas), ("decisions_v0.jsonl", passages)):
        (data / name).unlink()
        io.write_jsonl(data / name, recs)
    text = _card()
    assert f"- Decisions whose metadata would change: 1: {metas[0]['cite_id']} (ponente)." in text
    assert f"- Passages that would change: 1 of {len(passages):,}, in 1 decisions: " in text
    assert f"{passages[0]['cite_id']} (1)." in text


def test_listing_gaps_read_the_shared_pages_for_older_versions(v0):
    raw = Path("data") / "raw" / "decisions"
    own = raw / "_listings" / "v0"
    # Before per-version listings, the crawl saved them in the shared cache.
    shutil.copytree(own / "www.lawphil.net", raw / "www.lawphil.net", dirs_exist_ok=True)
    shutil.rmtree(own)
    c = cards.load("v0")
    lg = cards.listing_gaps(c, raw)
    assert lg.shared and lg.root == "data/raw/decisions"
    assert lg.rows == 7 and lg.not_logged == [] and lg.no_page == []
    assert "the shared copies" in cards.gaps_section(c, lg, None)


def test_listing_gaps_find_unlogged_rows(v0):
    raw = Path("data") / "raw" / "decisions"
    log = Path("data") / "scrape_log_v0.csv"
    rows = io.read_csv(log, cards.ScrapeLogRow)
    log.unlink()
    io.write_csv(log, rows[1:], cards.ScrapeLogRow)
    c = cards.load("v0")
    lg = cards.listing_gaps(c, raw)
    assert [x.url for x in lg.not_logged] == [rows[0].url]
    text = cards.gaps_section(c, lg, None)
    assert "Rows the current code reads but this version's scrape log does not have: 1" in text


def test_listing_gaps_report_listing_pages_that_are_not_saved(v0):
    # Code review: a month page the crawl could not fetch was skipped without a word.
    raw = Path("data") / "raw" / "decisions"
    (raw / "_listings/v0/www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html").unlink()
    c = cards.load("v0")
    lg = cards.listing_gaps(c, raw)
    assert lg.missing_pages == ["https://www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html"]
    text = cards.gaps_section(c, lg, None)
    assert "are not saved" in text and "- https://www.lawphil.net/judjuris/juri2025/jan" in text
    assert "Every row with an HTML page is in the scrape log." not in text


def test_listing_gaps_report_rows_the_parser_cannot_read(v0):
    raw = Path("data") / "raw" / "decisions"
    month = raw / "_listings/v0/www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html"
    odd = '<a target="_blank" href="gr_000004_2025.html">G.R. No. 000004</a> <br />January 27, 2025'
    month.write_bytes(month.read_bytes() + f'<tr class="xy"><td>{odd}</td></tr>'.encode())
    c = cards.load("v0")
    lg = cards.listing_gaps(c, raw)
    assert len(lg.unread) == 1 and "G.R. No. 000004" in lg.unread[0]
    assert "cannot read (not fetched): 1" in cards.gaps_section(c, lg, None)


def test_gaps_list_a_failure_only_if_no_row_fetched_it(v0):
    # Code review: a rerun that fetched a failed page still showed it as "not fetched".
    log = Path("data") / "scrape_log_v0.csv"
    rows = io.read_csv(log, cards.ScrapeLogRow)
    ok = next(r for r in rows if r.status == "ok")
    first = ok.model_copy(update={"status": "failed", "http_code": 503, "raw_path": None})
    dead = first.model_copy(update={"gr_number": "GR-000009", "url": "https://x.invalid/9.html"})
    log.unlink()
    io.write_csv(log, [first, dead, *rows, dead], cards.ScrapeLogRow)
    table = cards.gaps_section(cards.load("v0"), None, None).split("**Listed")[0]
    assert ok.gr_number not in table  # fetched by the rerun
    assert table.count("GR-000009") == 1  # a dead link is listed once


def test_no_listing_pages_and_missing_files(v0, capsys):
    shutil.rmtree(Path("data") / "raw" / "decisions" / "_listings")
    c = cards.load("v0")
    assert cards.listing_gaps(c, Path("data") / "raw" / "decisions") is None
    assert "Not checked: no saved listing pages" in cards.gaps_section(c, None, None)
    assert cli.main(["card", "corpus", "--version", "v9"]) == 1
    assert "not found: " in capsys.readouterr().err
    assert cli.main(["card", "corpus", "--version", "../v0"]) == 1


def test_table_escapes_pipes_and_aligns_numbers():
    assert cards._table(["A", "N"], [["x|y", 3]], {1}) == "| A | N |\n| --- | ---: |\n| x\\|y | 3 |"


def test_git_commit_is_unknown_outside_a_repository(monkeypatch):
    def boom(*a, **k):
        raise OSError("no git")

    monkeypatch.setattr(cards.subprocess, "run", boom)
    assert cards.git_commit() == "unknown"


def test_card_for_a_version_reparsed_with_pages_from(v0, capsys):
    """RS-02's path: v0b's listings are in the shared cache, and v0c is re-parsed from v0b."""
    raw = Path("data") / "raw" / "decisions"
    own = raw / "_listings" / "v0"
    shutil.copytree(own / "www.lawphil.net", raw / "www.lawphil.net", dirs_exist_ok=True)
    shutil.rmtree(own)
    run = cli.main
    assert run(["ingest", "statutes", "--version", "v0c"]) == 0
    assert run(["ingest", "decisions", "--version", "v0c", "--pages-from", "v0"]) == 0
    assert run(["ingest", "links", "--version", "v0c"]) == 0
    text = cards.build_card("v0c", today=dt.date(2026, 11, 5), commit="abc1234")
    assert text.startswith("# Corpus card: v0c\n")
    assert "re-parsed from another version's pages" in text
    assert "predates per-version listings, so they are the pages its crawl read" not in text
    assert "Passages that would change: 0 of" in text
