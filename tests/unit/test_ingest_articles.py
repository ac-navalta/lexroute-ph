"""Statute parser, tested on the saved LawPhil Civil Code page (P1.2)."""

import json
import re
from pathlib import Path

import pytest

from lexroute import io
from lexroute.ingest.articles import _split_markers, cross_refs, parse_articles, to_units

FIX = Path(__file__).resolve().parents[1] / "fixtures"
PAGE = FIX / "raw" / "lawphil.net" / "statutes" / "repacts" / "ra1949" / "ra_386_1949.html"
PROV = dict(source_url="https://lawphil.net/statutes/repacts/ra1949/ra_386_1949.html",
            retrieved_at="2026-11-03T17:14:00Z", source_sha256="h")  # fmt: skip


@pytest.fixture(scope="module")
def units():
    return {u.unit_id: u for u in to_units(PAGE.read_bytes(), **PROV)}


def test_all_2270_articles_in_order(units):
    assert list(units) == [f"CC-{n}" for n in range(1, 2271)]


def test_art_1673_golden(units):
    got = units["CC-1673"].model_dump(mode="json")
    for k in PROV:
        got.pop(k)
    assert got == json.loads((FIX / "golden" / "cc_1673.json").read_text(encoding="utf-8"))


def test_art_1673_parses_whole(units):
    text = units["CC-1673"].text
    assert text.startswith("The lessor may judicially eject the lessee")
    assert all(f"({i})" in text for i in range(1, 5))  # the four causes in the <dir> list
    assert text.endswith("governed by special laws. (1569a)")


@pytest.mark.parametrize("n", [213, 437, 1644, 1645, 1946])
def test_unbolded_articles_split_out(units, n):
    # On this page these appear as plain "ARTICLE N." text, some inside the previous paragraph.
    assert units[f"CC-{n}"].text
    assert f"ARTICLE {n}." not in units[f"CC-{n - 1}"].text


def test_mid_paragraph_split_example(units):
    assert units["CC-212"].text.endswith("shall supplement the marriage settlements.")
    assert units["CC-213"].text.startswith("Separation of property may refer to present or future")


def test_no_markers_footer_or_footnotes_leak(units):
    for u in units.values():
        assert not re.search(r"\bARTICLE \d+\.", u.text), u.unit_id
        assert "Approved:" not in u.text and "Footnotes" not in u.text
        assert "Lawphil" not in u.text
    assert units["CC-2270"].text.endswith("inconsistent with this Code. (n)")
    assert units["CC-2270"].cross_refs == []  # footnote references are not the article's


@pytest.mark.parametrize(
    "cid, book, title, chapter, section",
    [
        ("CC-1", None, "PRELIMINARY TITLE", "1", None),
        ("CC-36", None, "PRELIMINARY TITLE", "2", None),
        ("CC-37", "I", "I", "1", None),
        ("CC-1163", "IV", "I", "2", None),  # "CHAPTER 2" and its name in separate <p>s
        ("CC-1673", "IV", "VIII", "2", "2"),
        ("CC-2073", "IV", "XV", "2", "3"),  # heading written "SECTION 3."
        ("CC-2252", None, "TRANSITIONAL PROVISIONS", None, None),
        ("CC-2270", None, "REPEALING CLAUSE", None, None),
    ],
)
def test_hierarchy(units, cid, book, title, chapter, section):
    u = units[cid]
    assert (u.book, u.title, u.chapter, u.section) == (book, title, chapter, section)


def test_books_cover_the_code(units):
    books = {u.book for u in units.values()}
    assert books == {None, "I", "II", "III", "IV"}


def test_first_pass_validity_from_source_notes(units):
    assert units["CC-1146"].validity == "amended"
    assert units["CC-1146"].validity_note == "As amended by PD No. 1755, Dec. 24, 1980."
    others = [u for cid, u in units.items() if cid != "CC-1146"]
    assert {u.validity for u in others} == {"unverified"}


def test_no_article_is_split(units):
    # The longest article is under 500 words, well inside the embedder's limit.
    assert all(u.part is None and "#" not in u.unit_id for u in units.values())
    assert max(len(u.text.split()) for u in units.values()) < 500


def test_parse_is_idempotent(tmp_path):
    a = io.write_jsonl(tmp_path / "a.jsonl", to_units(PAGE.read_bytes(), **PROV))
    b = io.write_jsonl(tmp_path / "b.jsonl", to_units(PAGE.read_bytes(), **PROV))
    assert io.sha256_file(a) == io.sha256_file(b)


def test_string_input_and_unicode_cleaning():
    page = (
        '<p align="center"><b>BOOK IX<br />FAKE</b></p>'
        '<p align="justify"><b>Article 9001.</b> FAKE&nbsp;text  with\r\n  breaks &amp; café.</p>'
    )
    [(n, place, paras)] = parse_articles(page)
    assert n == "9001" and place.book == "IX" and paras == ["FAKE text with breaks & café."]


# Cross-references (synthetic text; no law content) --------------------------

KNOWN = {f"CC-{n}" for n in range(1, 2271)}


@pytest.mark.parametrize(
    "text, refs",
    [
        ("Article 1670 in relation to Article 1687", ["CC-1670", "CC-1687"]),
        ("under articles 1682 and 1687", ["CC-1682", "CC-1687"]),
        ("articles 2200, 2201, 2209, and 2212", ["CC-2200", "CC-2201", "CC-2209", "CC-2212"]),
        ("articles 1682 to 1684", ["CC-1682", "CC-1683", "CC-1684"]),
        ("articles 1 to 100", ["CC-1", "CC-100"]),  # range too long: endpoints only
        ("article 5 or 6", ["CC-5", "CC-6"]),
        ("No. 2 of article 1657", ["CC-1657"]),
        ("article 12 of this Code", ["CC-12"]),
        ("article 315 of the Revised Penal Code", []),
        ("article 1673 itself", []),  # self-reference dropped
        ("article 9999", []),  # not in the Code
        ("articles 10 and 10", ["CC-10"]),
    ],
)
def test_cross_refs(text, refs):
    assert cross_refs(text, "CC-1673", KNOWN) == refs


def test_split_markers():
    assert _split_markers("Article 7. A. ARTICLE 8. B.") == [("7", "A."), ("8", "B.")]
    assert _split_markers("continued text") == [(None, "continued text")]
    assert _split_markers("tail. ARTICLE 9. new") == [(None, "tail."), ("9", "new")]


def test_lawphil_watermarks_removed(units):
    # The page hides "<cite>" watermarks inside Arts. 1039 and 2153.
    assert units["CC-1039"].text.endswith("law of the nation of the decedent. (n)")
    assert units["CC-2153"].text.endswith("insolvency of the owner or the officious manager. (n)")
    for u in units.values():
        assert not re.search(r"[Ѐ-ӿͰ-Ͽ⌀-⏿⍰-⍿]", u.text)
