"""Parse a saved LawPhil decision page into metadata and passages
(Build specs: Decision metadata, Decision passage, Decision segmentation; P1.4).

Page structure (checked on three saved decisions, 2026-11-03):

* Header: "Manila", the division, the G.R. line ("[ G.R. No. 251903, January 27,
  2025 ]", "[ G.R. Nos. 262727-28, ... ]", sometimes without brackets), the
  caption, the spaced title "D E C I S I O N" (or "R E S O L U T I O N"), then
  the ponente ("GAERLAN, J.:").
* Header variants seen in the v0 crawl (2026-11-03): a plain title ("DECISION",
  "RESOLUTION"), a title with a note ("D E C I S I O N (BASED ON COMPROMISE
  AGREEMENT)"), no title, the title after the ponente, "(Formerly UDK No. 17094)"
  inside the G.R. line, a "SPECIAL THIRD DIVISION", "ACTING C.J." ponentes, and
  dates typed as "April 2,2025" or "August 6 , 2025".
* Consolidated cases (found in the PR #2 review): further G.R. lines between the
  caption parts, bracketed or not ("[G.R. No. 257940]", "G.R. No. 238852"), and
  two numbers in the first line ("G.R. No. 260233 and G.R. No. 266039, August 12,
  2025"). Every number goes into `all_gr_numbers`, the first printed is the
  `cite_id`, and the G.R. lines stay out of the caption.
* Body paragraphs until the last "SO ORDERED", then the concurrence line, then
  a "Footnotes" heading and the footnotes. Footnote markers are `<nt>N</nt>`.
* Section headings are centred blocks (class "cb", "c" or "c i").
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

from lexroute.ingest.citations import find_citations, unique
from lexroute.ingest.pages import BR as _BR
from lexroute.ingest.pages import ENCODING, WATERMARK, clean
from lexroute.ingest.pages import TAG as _TAG
from lexroute.ingest.pages import P as _P
from lexroute.io import sha256_bytes
from lexroute.schemas import DecisionMeta, DecisionPassage

PASSAGE_WORDS = 250  # default; confirm in M0
HEADING_MAX_WORDS = 12

_CLASS = re.compile(r'class\s*=\s*"?([^">]*)"?', re.I)
_NT = re.compile(r"<nt>(.*?)</nt>", re.S | re.I)
_MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
)
# LawPhil sometimes types "April 2,2025" or "August 6 , 2025".
_LONG_DATE = re.compile(rf"(?P<month>{_MONTH})\s+(?P<day>\d{{1,2}})\s*,\s*(?P<year>\d{{4}})", re.I)
_GR_PREFIX = r"G\.\s*R\.\s*Nos?\.\s*"
_GR_NUMS = r"(?:[A-Z]{1,3}\s*[-–]\s*)?\d[\d\s,&\-–and]*?"
# One line can hold several prefixed groups: "G.R. No. 260233 and G.R. No. 266039".
_GR_GROUPS = rf"{_GR_NUMS}(?:{_GR_PREFIX}{_GR_NUMS})*"
_FORMERLY = r"(?:[(\[]\s*formerly\b[^)\]]*[)\]]\s*)?"  # "(Formerly UDK No. 17094)"
_DATE = rf"{_MONTH}\s+\d{{1,2}}\s*,\s*\d{{4}}"
_GR_LINE = re.compile(
    rf"{_GR_PREFIX}(?P<nums>{_GR_GROUPS})\s*{_FORMERLY},\s*(?P<date>{_DATE})", re.I
)
# A consolidated case prints each further G.R. line before its own caption part,
# bracketed or not and usually without a date: "[G.R. No. 257940]", "G.R. No. 238852",
# "[G.R. No. 239542 and G.R. Nos. 239554-61]", "[G.R. No. 259593 (FORMERLY UDK No. 17265)]".
_GR_SUB = re.compile(
    rf"^\[?\s*{_GR_PREFIX}(?P<nums>{_GR_GROUPS})\s*{_FORMERLY}(?:,\s*{_DATE}\s*)?\]?\.?$",
    re.I,
)
# A special division is recorded as the division it is drawn from.
_DIVISION = re.compile(r"^(?:EN BANC|(?:SPECIAL )?(FIRST|SECOND|THIRD) DIVISION)$", re.I)
# The title is spaced ("D E C I S I O N") on most pages and plain ("DECISION",
# "RESOLUTION") on a second page layout, sometimes with a note in parentheses. A spaced
# title may start with a spaced qualifier ("A M E N D E D D E C I S I O N").
_TITLE = re.compile(
    r"^(?:(?:[A-Z] )*D E C I S I O N|(?:[A-Z] )*R E S O L U T I O N|DECISION|RESOLUTION)"
    r"(?:\s*\([^)]*\))?$"
)
_PONENTE = re.compile(
    r"^(?P<name>.+?,\s*(?:S\.?A\.?J|(?:ACTING\s+)?C\.\s*J|J)\.|PER CURIAM)\s*:?\s*$", re.I
)
_SO_ORDERED = re.compile(r"^(?:IT IS )?SO ORDERED\b", re.I)
_DISPOSITION = re.compile(r"^(?:WHEREFORE|ACCORDINGLY)\b", re.I)

_RULING = re.compile(
    # "the Court" alone is the Supreme Court; "the Court of Appeals" is a lower court.
    r"\bruling of (?:this|the) (?:honorable )?(?:supreme )?court\b(?!\s+of\b)"
    r"|\bour ruling\b|\bthe court'?s ruling\b|^(?:the )?ruling$|^this court'?s ruling\b",
    re.I,
)
_LOWER = re.compile(
    r"\b(?:ruling|rulings|decision|decisions|proceedings?|judgment)s?\s+(?:of|before)\s+"
    # The Supreme Court check comes before the optional "the", so backtracking over
    # "the" cannot slip past it ("Ruling of the Supreme Court" is not a lower court).
    r"(?!(?:the\s+)?(?:this\s+|honorable\s+|supreme\s+)*court\b(?!\s+of\b))"
    r"(?:the\s+)?\S+",
    re.I,
)
_FACTS = re.compile(r"antecedent|\bfacts?\b|factual|^(?:the )?case$", re.I)
# A heading that only numbers items: a roman numeral, a single letter or a number.
_ENUMERATOR = re.compile(r"M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})|[A-Z]|\d+")
_ISSUES = re.compile(r"\bissues?\b", re.I)


def parse_long_date(text: str) -> dt.date:
    """'January 27, 2025' -> date; also accepts 'April 2,2025' and 'August 6 , 2025'."""
    m = _LONG_DATE.fullmatch(" ".join(text.split()))
    if m is None:
        raise ValueError(f"not a date: {text!r}")
    month = m.group("month").capitalize()
    return dt.datetime.strptime(f"{month} {m.group('day')} {m.group('year')}", "%B %d %Y").date()


@dataclass
class _Block:
    classes: tuple[str, ...]
    text: str
    markers: list[str] = field(default_factory=list)

    @property
    def centred(self) -> bool:
        return bool({"c", "cb"} & set(self.classes))


def _blocks(page: str) -> list[_Block]:
    out = []
    for m in _P.finditer(page):
        cm = _CLASS.search(m.group(1))
        classes = tuple(cm.group(1).split()) if cm else ()
        inner = m.group(2)
        markers = [clean(_TAG.sub("", x)) for x in _NT.findall(inner)]
        # Line breaks become spaces; inline tags and footnote markers vanish without
        # adding space, so "<b>WHEREFORE</b>," stays "WHEREFORE," (never reworded).
        text = clean(_TAG.sub("", _BR.sub(" ", _NT.sub("", inner))))
        if text:
            out.append(_Block(classes, text, markers))
    return out


MAX_GR_RANGE = 20  # a longer "range" is read as two separate numbers


def gr_numbers(spec: str) -> list[str]:
    """'251903' -> [GR-251903]; '262727-28' -> [GR-262727, GR-262728]; '1 & 2' -> both;
    'E-01837' -> [GR-E-01837] (a letter prefix is kept, digits as printed, and carries
    to the bare numbers after it: 'E-01837 & 01838' -> both with the prefix, but not
    past a new "G.R. No.": 'E-01837 and G.R. No. 2' -> GR-E-01837, GR-2). "and" and
    the prefix letters are read in any case ('1 AND 2'; 'e-01837' -> GR-E-01837)."""
    out: list[str] = []
    for group in re.split(_GR_PREFIX, spec, flags=re.I):  # "1 and G.R. No. 2": two groups
        prefix = ""
        for part in re.split(r"\s*(?:,|&|\band\b)\s*", group.strip(), flags=re.I):
            m = re.fullmatch(
                r"(?:([A-Z]{1,3})\s*[-–]\s*)?(\d+)(?:\s*[-–]\s*(\d+))?", part.strip(), re.I
            )
            if m is None:
                continue
            letters, first, second = m.groups()
            if letters:
                prefix = f"{letters.upper()}-"
            out += [f"GR-{prefix}{n}" for n in _gr_range(first, second)]
    return list(dict.fromkeys(out))


def _gr_range(first: str, second: str | None) -> list[str]:
    """Expand 'first-second'. A short second part replaces the last digits of the first
    ('262727-28'); if that is not larger, the digits before it carry ('262799-01' ->
    262799..262801). A number that would have to be guessed is never made up: an
    unusable short suffix keeps the first number only."""
    if second is None:
        return [first]
    width = len(first)

    def span(last: str) -> list[str] | None:
        if len(last) == width and 0 < int(last) - int(first) <= MAX_GR_RANGE:
            return [str(n).zfill(width) for n in range(int(first), int(last) + 1)]
        return None

    if len(second) >= width:  # two full numbers, as printed
        return span(second) or [first, second]
    head = first[: width - len(second)]
    last = head + second
    if int(last) > int(first):
        return span(last) or [first, last]
    carried = str(int(head) + 1).zfill(len(head)) + second
    return span(carried) or [first]


def segment_of(heading: str) -> str:
    # LawPhil pages use the curly apostrophe (cp1252 0x92): "The Court’s Ruling".
    h = heading.strip().rstrip(":").replace("\u2019", "'")
    if _RULING.search(h):
        return "ruling"
    if _LOWER.search(h) or _FACTS.search(h):
        return "facts"
    if _ISSUES.search(h):
        return "issues"
    return "other"


def _is_heading(b: _Block) -> bool:
    return b.centred and len(b.text.split()) <= HEADING_MAX_WORDS and not b.text.endswith(".")


@dataclass
class ParsedDecision:
    meta: DecisionMeta
    passages: list[DecisionPassage]


def parse_decision(
    raw: bytes | str,
    *,
    source_url: str,
    retrieved_at: str,
    source_sha256: str,
    passage_words: int = PASSAGE_WORDS,
) -> ParsedDecision:
    page = raw.decode(ENCODING) if isinstance(raw, bytes) else raw
    blocks = _blocks(WATERMARK.sub("", page))

    # Header ---------------------------------------------------------------
    gr_i = next((i for i, b in enumerate(blocks) if _GR_LINE.search(b.text)), None)
    if gr_i is None:
        raise ValueError(f"{source_url}: no G.R. line found")
    gm = _GR_LINE.search(blocks[gr_i].text)
    numbers = gr_numbers(gm.group("nums"))
    if not numbers:  # e.g. a typo such as "G.R. No. 2 61757": never guessed
        raise ValueError(f"{source_url}: no G.R. number readable in {gm.group(0)!r}")
    date = parse_long_date(gm.group("date"))
    division_m = next(
        (m for b in blocks[:gr_i] if (m := _DIVISION.match(b.text)) is not None), None
    )
    if division_m is None:
        raise ValueError(f"{source_url}: no division line before the G.R. line")
    division = division_m.group(1).lower() if division_m.group(1) else "en_banc"
    pon_i = next((i for i in range(gr_i + 1, len(blocks)) if _PONENTE.match(blocks[i].text)), None)
    if pon_i is None:
        raise ValueError(f"{source_url}: no ponente line")
    ponente = _PONENTE.match(blocks[pon_i].text).group("name")
    # The title usually sits between the caption and the ponente; some pages put it
    # just after the ponente, and some have none. It is never part of the caption.
    title_i = next((i for i in range(gr_i + 1, pon_i) if _TITLE.match(blocks[i].text)), pon_i)
    # A consolidated case's further G.R. lines join `all_gr_numbers` (first printed
    # number first) and stay out of the caption, which keeps every party line in order.
    header = range(gr_i + 1, title_i)
    sub_lines = {i: m for i in header if (m := _GR_SUB.match(blocks[i].text)) is not None}
    for m in sub_lines.values():
        numbers += gr_numbers(m.group("nums"))
    numbers = list(dict.fromkeys(numbers))
    caption = " ".join(blocks[i].text for i in header if i not in sub_lines)
    body_start = pon_i + 1
    if body_start < len(blocks) and _TITLE.match(blocks[body_start].text):
        body_start += 1

    # Footnotes ------------------------------------------------------------
    fn_i = next(
        (i for i, b in enumerate(blocks) if b.text == "Footnotes" and i > pon_i), len(blocks)
    )
    footnotes: list[str] = []
    fn_by_marker: dict[str, str] = {}
    for b in blocks[fn_i + 1 :]:
        if b.markers:
            footnotes.append(f"{b.markers[0]} {b.text}")
            fn_by_marker[b.markers[0]] = b.text
            last = b.markers[0]
        elif footnotes:
            footnotes[-1] += "\n" + b.text
            fn_by_marker[last] += "\n" + b.text

    # Body -----------------------------------------------------------------
    end = max(
        (i for i in range(pon_i + 1, fn_i) if _SO_ORDERED.match(blocks[i].text)), default=fn_i - 1
    )
    body = blocks[body_start : end + 1]

    labelled: list[tuple[str, _Block]] = []
    current = "other"
    cue_found = False
    for b in body:
        if _is_heading(b):
            seg = segment_of(b.text)
            # Numbering ("I", "II", "A") and a sub-heading of the Court's ruling keep the
            # current segment (Build specs: Decision segmentation, item 3).
            if not (_ENUMERATOR.fullmatch(b.text) or (seg == "other" and current == "ruling")):
                current = seg
                cue_found = cue_found or current != "other"
            continue
        labelled.append((current, b))
    if not cue_found:
        disp = max(
            (i for i, (_, b) in enumerate(labelled) if _DISPOSITION.match(b.text)), default=None
        )
        labelled = [
            ("ruling" if disp is not None and i >= disp else "other", b)
            for i, (_, b) in enumerate(labelled)
        ]

    # Passages ---------------------------------------------------------------
    cite_id = numbers[0]
    parts: dict[str, int] = {}
    passages: list[DecisionPassage] = []
    group: list[_Block] = []
    group_seg: str | None = None

    def flush() -> None:
        nonlocal group
        if not group:
            return
        parts[group_seg] = parts.get(group_seg, 0) + 1
        text = "\n".join(b.text for b in group)
        fn_text = [fn_by_marker[m] for b in group for m in b.markers if m in fn_by_marker]
        cites = unique(find_citations(text) + [c for t in fn_text for c in find_citations(t)])
        passages.append(
            DecisionPassage(
                unit_id=f"{cite_id}:{group_seg}:{parts[group_seg]}",
                cite_id=cite_id,
                segment=group_seg,
                part=parts[group_seg],
                text=text,
                cites=cites,
            )
        )
        group = []

    words = 0
    for seg, b in labelled:
        n = len(b.text.split())
        if seg != group_seg or (group and words + n > passage_words):
            flush()
            group_seg, words = seg, 0
        group.append(b)
        words += n
    flush()

    all_text = [b.text for b in body] + footnotes
    all_cites = [c for t in all_text for c in find_citations(t)]  # one scan, with repeats
    meta = DecisionMeta(
        cite_id=cite_id,
        all_gr_numbers=numbers,
        date=date,
        division=division,
        ponente=ponente,
        caption=caption,
        criminal_caption=caption.upper().startswith("PEOPLE OF THE PHILIPPINES"),
        civil_relevance=sum(c.startswith("CC-") for c in all_cites),
        cites=unique(all_cites),
        segmentation="cues" if cue_found else "fallback",
        footnotes=footnotes,
        source_url=source_url,
        retrieved_at=retrieved_at,
        source_sha256=source_sha256,
    )
    return ParsedDecision(meta, passages)


@dataclass
class IngestResult:
    metas: list[DecisionMeta]
    passages: list[DecisionPassage]
    duplicates: list[str]  # URLs skipped because their G.R. number was already taken
    errors: list[tuple[str, str]]  # (URL, reason) for pages that failed to parse

    @property
    def fallback_rate(self) -> float:
        n = len(self.metas)
        return sum(m.segmentation == "fallback" for m in self.metas) / n if n else 0.0


def ingest_decisions(log_rows, passage_words: int = PASSAGE_WORDS) -> IngestResult:
    """Parse every `ok` page in the scrape log, in log order.

    Deduplicated by G.R. number: a page whose numbers overlap an earlier page's
    is skipped (the first one in the log is kept).
    """
    res = IngestResult([], [], [], [])
    taken: set[str] = set()
    for row in log_rows:
        if row.status != "ok" or not row.raw_path:
            continue
        raw = Path(row.raw_path).read_bytes()  # read once: parsed and hashed
        try:
            d = parse_decision(
                raw,
                source_url=row.url,
                retrieved_at=row.fetched_at,
                source_sha256=sha256_bytes(raw),
                passage_words=passage_words,
            )
        except ValueError as e:
            res.errors.append((row.url, str(e)))
            continue
        if taken & set(d.meta.all_gr_numbers):
            res.duplicates.append(row.url)
            continue
        taken |= set(d.meta.all_gr_numbers)
        res.metas.append(d.meta)
        res.passages.extend(d.passages)
    return res
