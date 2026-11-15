"""Citation regex. Sentences are synthetic: they show citation formats, not law."""

import time
from pathlib import Path

import pytest

from lexroute.ingest.citations import civil_relevance, find_citations, unique


@pytest.mark.parametrize(
    "text, cites",
    [
        ("under Article 1673 of the Civil Code", ["CC-1673"]),
        ("Article 1673 of the New Civil Code", ["CC-1673"]),
        ("Arts. 1670 and 1687 of the Civil Code", ["CC-1670", "CC-1687"]),
        ("Articles 19, 20, and 21 of the Civil Code", ["CC-19", "CC-20", "CC-21"]),
        ("Article 1673, Civil Code", ["CC-1673"]),
        ("CIVIL CODE, art. 1146.", ["CC-1146"]),
        ("Civil Code, Article 1159", ["CC-1159"]),
        ("Article 1670 in relation to Article 1687 of the Civil Code", ["CC-1670", "CC-1687"]),
        ("Article 1159, of the Civil Code", ["CC-1159"]),
        (
            "Article 2176, in relation to Article 2180, of the Civil Code",
            ["CC-2176", "CC-2180"],
        ),
        ("Articles 19, 20, and 21, of the New Civil Code", ["CC-19", "CC-20", "CC-21"]),
        ("Article 36, of the Family Code", []),
        ("Article 36 of the Family Code", []),
        ("Article 9999 of the Civil Code", []),
        ("Rule 70, Section 2 of the Rules of Court", ["ROC70-2"]),
        ("Section 1, Rule 70", ["ROC70-1"]),
        ("Sections 1 and 2 of Rule 70", ["ROC70-1", "ROC70-2"]),
        ("Rule 10, Section 3 of the Rules of Court", []),
        ("Section 9 of Republic Act No. 9653", ["RA9653-9"]),
        ("Sec. 9, R.A. No. 9653", ["RA9653-9"]),
        ("Section 9 of RA 9652", []),
        # A number with its own "of <law>" after "Civil Code," belongs to that law,
        # and "... of the Civil Code" twice counts each article once (code review).
        ("Article 1159 of the Civil Code, Article 26 of the Family Code", ["CC-1159"]),
        ("the Civil Code, Article 13 of the Labor Code", []),
        ("Article 1159 of the Civil Code, Article 1160 of the Civil Code", ["CC-1159", "CC-1160"]),
        ("Civil Code, Articles 19 and 20 of the Labor Code", []),
        # Ranges, paragraph numbers, a repeated "Article" (code review)
        ("Articles 1156 to 1159 of the Civil Code", ["CC-1156", "CC-1157", "CC-1158", "CC-1159"]),
        ("Articles 1156-1158 of the Civil Code", ["CC-1156", "CC-1157", "CC-1158"]),
        ("Articles 1 to 30 of the Civil Code", ["CC-1", "CC-30"]),  # over MAX_RANGE: the ends
        ("Article 2208 (11) of the Civil Code", ["CC-2208"]),
        ("Article 2208(2) of the Civil Code", ["CC-2208"]),
        ("Article 1724 and Article 1725 of the Civil Code", ["CC-1724", "CC-1725"]),
        # "NCC", the usual short form in decisions and footnotes (added 2026-11-15)
        ("as provided in Art. 1191, NCC", ["CC-1191"]),
        ("Article 1191 of the NCC", ["CC-1191"]),
        ("NCC, Arts. 19 and 21", ["CC-19", "CC-21"]),
        ("the NCCP ruling under Article 5 of the Labor Code", []),  # not the word NCC
        # Known misses: the sentence before would have to be read (RG-05 measures them)
        ("Article 1456 of the same Code", []),
        ("Article 448 thereof", []),
    ],
)  # fmt: skip
def test_forms(text, cites):
    assert find_citations(text) == cites


def test_a_long_list_of_another_law_is_read_quickly():
    # Before the list was read atomically, each extra item doubled the time (22: ~3 s).
    items = ", ".join(str(n) for n in range(100, 160))
    start = time.perf_counter()
    assert find_citations(f"Articles {items} of the Family Code") == []
    assert len(find_citations(f"Articles {items} of the Civil Code")) == 60
    assert time.perf_counter() - start < 1.0


def test_order_repeats_and_unique():
    text = (
        "Article 1673 of the Civil Code ... Rule 70, Section 2 ... Article 1673 of the Civil Code"
    )
    found = find_citations(text)
    assert found == ["CC-1673", "ROC70-2", "CC-1673"]
    assert unique(found) == ["CC-1673", "ROC70-2"]
    assert civil_relevance([text, "CIVIL CODE, arts. 1, 2"]) == 4


def test_real_fixture_decisions_cite_no_civil_code():
    # The three saved decisions cite the Rules of Court (Rules 10, 43, 45, ...) but
    # no Civil Code article and no Rule 70 section.
    d = (
        Path(__file__).resolve().parents[1]
        / "fixtures/raw/www.lawphil.net/judjuris/juri2025/jan2025"
    )
    for f in d.glob("gr_*.html"):
        assert find_citations(f.read_bytes().decode("cp1252")) == [], f.name
