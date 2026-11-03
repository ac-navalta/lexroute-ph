"""First-pass statute validity (Build specs: First-pass statute validity; P1.2).

The Family Code's repealing clause is read from the saved Family Code page, so
the list of repealed Civil Code Titles always traces to a source document.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from lexroute.schemas import StatuteUnit

_TAG = re.compile(r"<[^>]+>")
# "Article 253. Titles III, IV, ... and XV of Book 1 of Republic Act No. 386"
_CLAUSE = re.compile(
    r"Article\s+(\d+)\.\s+Titles\s+([IVXLC,\s]+?(?:and\s+[IVXLC]+))\s+of\s+Book\s+(?:1|I)\s+of\s+"
    r"Republic\s+Act\s+No\.\s*386",
    re.S,
)


@dataclass(frozen=True)
class Repeal:
    law: str  # the repealing law, as named in notes
    article: str  # its repealing article
    book: str  # Civil Code book, roman numeral
    titles: tuple[str, ...]

    @property
    def note(self) -> str:
        return (
            f"Repealed by the {self.law}, Art. {self.article} "
            f"(Titles {', '.join(self.titles)} of Book {self.book})"
        )


def family_code_repeal(raw: bytes | str) -> Repeal:
    """Read the Civil Code Titles the Family Code repeals from its saved page."""
    page = raw.decode("cp1252") if isinstance(raw, bytes) else raw
    text = " ".join(html.unescape(_TAG.sub(" ", page)).split())
    m = _CLAUSE.search(text)
    if m is None:
        raise ValueError("Family Code page: repealing clause for RA 386 Titles not found")
    titles = tuple(t for t in re.split(r"[,\s]+|\band\b", m.group(2)) if t)
    return Repeal("Family Code (EO 209)", m.group(1), "I", titles)


def apply_repeal(units: list[StatuteUnit], repeal: Repeal) -> list[StatuteUnit]:
    """Mark Civil Code articles in the repealed Titles as repealed (this wins over amended)."""
    out = []
    for u in units:
        if u.law == "CC" and u.book == repeal.book and u.title in repeal.titles:
            u = u.model_copy(update={"validity": "repealed", "validity_note": repeal.note})
        out.append(u)
    return out
