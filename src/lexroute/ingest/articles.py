"""Parse the LawPhil Civil Code page into statute units (Build specs: Statute unit; P1.2).

Page structure (checked on the saved copy, 2026-11-03):

* Each article starts a `<p>` with a bold `Article N.`. Sixteen articles instead
  appear as plain `ARTICLE N.` text, some in the middle of the previous
  article's paragraph (e.g. 213 inside 212). Both forms start a new article.
* An article continues over the following `<p>` paragraphs and `<dir>` lists
  until the next article marker or heading.
* The Code ends at "Approved: June 18, 1949."; the page's footnotes after it
  (editorial notes such as "New, except articles 2164 and 2165") and the
  footnote markers inside the text are not part of any article.
* Centred `<p>` blocks are headings: `BOOK I`, `TITLE III`, `CHAPTER 2`,
  `SECTION 1` (each resets the levels below it), plus three unnumbered ones
  (PRELIMINARY TITLE, TRANSITIONAL PROVISIONS, REPEALING CLAUSE) that sit outside
  any book. Other centred lines (book names, "General Provisions") are captions
  and do not change the hierarchy.

Cleaning follows Build specs: NFC, whitespace collapsed inside each paragraph,
paragraphs joined with a newline. The text is never reworded; the source's
derivation notes such as "(1569a)" and "(n)" are kept as printed.
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from lexroute.ingest.validity import apply_repeal, family_code_repeal
from lexroute.schemas import StatuteUnit

LAW = "CC"
ENCODING = "cp1252"  # the page declares windows-1252

_P = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
# LawPhil hides an obfuscated "lawphil" watermark in <cite> tags (e.g. "(awÞhi(");
# it is not source text and is removed before parsing.
WATERMARK = re.compile(r"<cite>.*?</cite>", re.S | re.I)
_BR = re.compile(r"<br\s*/?>", re.I)
_LEVEL = re.compile(r"^(BOOK|TITLE|CHAPTER|SECTION)\s+([0-9IVXLC]+)\.?$")
_UNNUMBERED_TITLES = ("PRELIMINARY TITLE", "TRANSITIONAL PROVISIONS", "REPEALING CLAUSE")
# An article marker: bold "Article N." at the start of a paragraph, or plain "ARTICLE N."
_MARKER = re.compile(r"(?:^Article|(?<![A-Za-z])ARTICLE)\s+(\d+(?:-[A-Z])?)\.\s*")
_AMENDED = re.compile(r"\((As amended by [^)]*)\)")
# Footnote links (<a class="nt" ...>*</a>) are editorial markers, not law text.
_FOOTNOTE_MARK = re.compile(r"<a\s+class=\"?nt\"?[^>]*>.*?</a>", re.S | re.I)
# The enactment line ends the Code; the page's footnotes follow it.
_END = re.compile(r"^Approved:")


def clean(text: str) -> str:
    """NFC, unescape entities, collapse whitespace. Never rewords."""
    text = unicodedata.normalize("NFC", html.unescape(text)).replace("\xa0", " ")
    return " ".join(text.split())


def _text(fragment: str) -> str:
    """Line breaks become spaces; inline tags (<b>, <i>) vanish without adding space."""
    return clean(_TAG.sub("", _BR.sub(" ", fragment)))


@dataclass
class _Place:
    book: str | None = None
    title: str | None = None
    chapter: str | None = None
    section: str | None = None

    def enter(self, level: str, value: str) -> None:
        if level == "BOOK":
            self.book, self.title, self.chapter, self.section = value, None, None, None
        elif level == "TITLE":
            self.title, self.chapter, self.section = value, None, None
        elif level == "CHAPTER":
            self.chapter, self.section = value, None
        else:
            self.section = value


@dataclass
class _Draft:
    article: str
    place: _Place
    paragraphs: list[str] = field(default_factory=list)


def _heading(block_html: str) -> tuple[str, str] | None:
    """('TITLE', 'III') for a numbered heading; ('UNNUMBERED', name) for the three others."""
    first = _text(_BR.split(block_html)[0])
    m = _LEVEL.match(first)
    if m:
        return m.group(1), m.group(2)
    if first in _UNNUMBERED_TITLES:
        return "UNNUMBERED", first
    return None


def parse_articles(raw: bytes | str) -> list[tuple[str, _Place, list[str]]]:
    """(article number, hierarchy, paragraphs) in page order."""
    page = raw.decode(ENCODING) if isinstance(raw, bytes) else raw
    page = WATERMARK.sub("", page)
    place = _Place()
    drafts: list[_Draft] = []
    current: _Draft | None = None
    for m in _P.finditer(page):
        attrs, inner = m.group(1).lower(), _FOOTNOTE_MARK.sub("", m.group(2))
        if 'align="center"' in attrs:
            h = _heading(inner)
            if h is not None:
                current = None
                if h[0] == "UNNUMBERED":
                    place = _Place(title=h[1])
                else:
                    place = _Place(**vars(place))
                    place.enter(*h)
            continue
        text = _text(inner)
        if not text:
            continue
        if _END.match(text):
            break
        pieces = _split_markers(text)
        for number, piece in pieces:
            if number is not None:
                current = _Draft(number, _Place(**vars(place)))
                drafts.append(current)
            if current is not None and piece:
                current.paragraphs.append(piece)
    return [(d.article, d.place, d.paragraphs) for d in drafts]


def _split_markers(text: str) -> list[tuple[str | None, str]]:
    """Split one paragraph at article markers: [(None, before), (number, after), ...]."""
    out: list[tuple[str | None, str]] = []
    pos, number = 0, None
    for m in _MARKER.finditer(text):
        before = text[pos : m.start()].strip()
        if before or number is not None:
            out.append((number, before))
        number, pos = m.group(1), m.end()
    out.append((number, text[pos:].strip()))
    return [(n, t) for n, t in out if n is not None or t]


# Cross-references -----------------------------------------------------------

_SEP = r"(?:,\s*(?:and|or)?|and|or|to|&)"
_REF = re.compile(r"\barticles?\s+(\d+(?:-[A-Z])?(?:\s*" + _SEP + r"\s*\d+(?:-[A-Z])?)*)", re.I)
_NUM = re.compile(r"\d+(?:-[A-Z])?")
_OTHER_LAW = re.compile(r"^\s*(?:,\s*)?of\s+(?:the\s+)?(?!this\b)[A-Z]", re.S)
MAX_RANGE = 20


def cross_refs(text: str, self_id: str, known: set[str]) -> list[str]:
    """cite_ids of other Civil Code articles this text refers to, in order, deduplicated.

    "articles 1682 and 1687" gives both; "articles 1682 to 1687" expands a range
    of at most MAX_RANGE articles. A reference followed by "of the <Other Law>"
    is skipped (it points outside the Code). Only articles that exist are kept.
    """
    out: list[str] = []
    for m in _REF.finditer(text):
        if _OTHER_LAW.match(text[m.end() : m.end() + 60]):
            continue
        group = m.group(1)
        nums = _NUM.findall(group)
        ids: list[str] = []
        seps = re.findall(r"\d(?:-[A-Z])?\s*(" + _SEP + r")\s*(?=\d)", group, re.I)
        for a, b, sep in zip(nums[:-1], nums[1:], seps, strict=True):
            is_range = sep.strip().lower() == "to" and a.isdigit() and b.isdigit()
            if is_range and 0 < int(b) - int(a) <= MAX_RANGE:
                ids += [str(n) for n in range(int(a), int(b))]
            else:
                ids.append(a)
        ids.append(nums[-1])
        for n in ids:
            cid = f"{LAW}-{n}"
            if cid != self_id and cid in known and cid not in out:
                out.append(cid)
    return out


# Units ----------------------------------------------------------------------


def to_units(
    raw: bytes | str, *, source_url: str, retrieved_at: str, source_sha256: str
) -> list[StatuteUnit]:
    """Whole-article statute units with hierarchy, cross-references and first-pass validity.

    Validity here comes only from the source's own notes: "(As amended by ...)"
    marks an article `amended`; every other article is `unverified`. The Family
    Code rule is applied separately (`ingest.validity`).
    """
    parsed = parse_articles(raw)
    known = {f"{LAW}-{n}" for n, _, _ in parsed}
    units: list[StatuteUnit] = []
    for number, place, paragraphs in parsed:
        cid = f"{LAW}-{number}"
        text = "\n".join(paragraphs)
        notes = _AMENDED.findall(text)
        units.append(
            StatuteUnit(
                unit_id=cid,
                cite_id=cid,
                law=LAW,
                article=number,
                part=None,
                book=place.book,
                title=place.title,
                chapter=place.chapter,
                section=place.section,
                heading=None,  # Civil Code articles have no captions on this page
                text=text,
                cross_refs=cross_refs(text, cid, known),
                validity="amended" if notes else "unverified",
                validity_note="; ".join(notes) if notes else None,
                source_url=source_url,
                retrieved_at=retrieved_at,
                source_sha256=source_sha256,
            )
        )
    return units


def ingest_statutes(sources) -> list[StatuteUnit]:
    """Build the statute units from logged sources (data/sources.csv rows).

    The Civil Code page gives the units; the Family Code page gives the
    first-pass repeal flags (ingest.validity). Each source's latest row is used.
    """

    latest = {r.source_id: r for r in sources}
    cc = latest.get("lawphil-ra386")
    if cc is None:
        raise ValueError("sources.csv has no Civil Code row (lawphil-ra386); run `scrape statutes`")
    units = to_units(
        Path(cc.raw_path).read_bytes(),
        source_url=cc.url,
        retrieved_at=cc.retrieved_at,
        source_sha256=cc.sha256,
    )
    fc = latest.get("lawphil-eo209")
    if fc is not None:
        units = apply_repeal(units, family_code_repeal(Path(fc.raw_path).read_bytes()))
    return units
