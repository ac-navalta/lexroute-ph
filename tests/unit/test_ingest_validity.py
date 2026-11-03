"""First-pass validity, from the saved Civil Code and Family Code pages (P1.2)."""

from collections import Counter
from pathlib import Path

import pytest

from lexroute.ingest.articles import to_units
from lexroute.ingest.validity import apply_repeal, family_code_repeal

RAW = Path(__file__).resolve().parents[1] / "fixtures" / "raw" / "lawphil.net"
CC = RAW / "statutes" / "repacts" / "ra1949" / "ra_386_1949.html"
FC = RAW / "executive" / "execord" / "eo1987" / "eo_209_1987.html"
PROV = dict(source_url="u", retrieved_at="t", source_sha256="h")


@pytest.fixture(scope="module")
def repeal():
    return family_code_repeal(FC.read_bytes())


@pytest.fixture(scope="module")
def units(repeal):
    return {u.unit_id: u for u in apply_repeal(to_units(CC.read_bytes(), **PROV), repeal)}


def test_repeal_clause_read_from_family_code_page(repeal):
    assert repeal.article == "253"
    assert repeal.titles == ("III", "IV", "V", "VI", "VIII", "IX", "XI", "XV")
    assert repeal.note == (
        "Repealed by the Family Code (EO 209), Art. 253 "
        "(Titles III, IV, V, VI, VIII, IX, XI, XV of Book I)"
    )


def test_articles_in_repealed_titles_are_repealed(units, repeal):
    for u in units.values():
        in_scope = u.book == "I" and u.title in repeal.titles
        assert (u.validity == "repealed") == in_scope, u.unit_id
        if in_scope:
            assert u.validity_note == repeal.note


@pytest.mark.parametrize(
    "cid, validity",
    [
        ("CC-37", "unverified"),  # Book I, Title I: not repealed
        ("CC-52", "repealed"),  # Book I, Title III (Marriage)
        ("CC-212", "repealed"),  # Book I, Title VI
        ("CC-1146", "amended"),  # the page's own note
        ("CC-1673", "unverified"),  # Book IV
    ],
)
def test_examples(units, cid, validity):
    assert units[cid].validity == validity


def test_counts_are_reported(units):
    c = Counter(u.validity for u in units.values())
    assert c["amended"] == 1 and c["repealed"] > 0
    assert sum(c.values()) == 2270


def test_missing_clause_raises():
    with pytest.raises(ValueError, match="repealing clause"):
        family_code_repeal("<p>Article 1. FAKE.</p>")
