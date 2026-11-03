"""Citation regex. Sentences are synthetic: they show citation formats, not law."""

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
    ],
)
def test_forms(text, cites):
    assert find_citations(text) == cites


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
