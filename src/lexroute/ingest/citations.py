"""Find statute citations in decision text (Build specs: Decision metadata `cites`,
`civil_relevance`; Decision passage `cites`; P1.4, P1.5).

Recognised forms (case-insensitive), for the M0 sources:

* Civil Code: "Article 1673 of the (New) Civil Code", "Arts. 1670 and 1687 of the
  Civil Code", "Article 1670 in relation to Article 1687 of the Civil Code" (both),
  "Article 1673, Civil Code", "CIVIL CODE, art. 1673", "Civil Code,
  Article 1673", and with a comma before "of": "Article 1159, of the Civil
  Code", "Article 2176, in relation to Article 2180, of the Civil Code". Also
  "Article 1724 and Article 1725 of the Civil Code" (both), a paragraph number
  ("Article 2208 (11) of the Civil Code" -> CC-2208), and ranges ("Articles 1156
  to 1162", "Articles 1156-1162": every article in between, at most MAX_RANGE;
  a longer range keeps its two ends). An article number with no Civil Code named
  next to it is not counted (it may belong to another law, e.g. the Family Code),
  nor is "Civil Code, Article 26 of the Family Code": a number with its own "of"
  belongs to the law named there. The short form "NCC" (New Civil Code) counts
  wherever "Civil Code" may stand: "Art. 1191, NCC", "Article 1191 of the NCC",
  "NCC, Art. 1191" (added 2026-11-15). Known misses, left on purpose because the
  sentence before would have to be read: "Article 1456 of the same Code",
  "Article 448 thereof", and "The Civil Code is clear. Article 1403 provides ...".
  What they cost is measured by review guide RG-05 (recall on 10 decisions).
* Rule 70 of the Rules of Court: "Rule 70, Section 2", "Section 2, Rule 70",
  "Section 2 of Rule 70" -> ROC70-2.
* RA 9653: "Section 9 of Republic Act No. 9653", "Sec. 9, R.A. No. 9653" -> RA9653-9.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

CC_MAX = 2270
MAX_RANGE = 20  # as in articles.cross_refs
_N = r"\d+(?:-[A-Z])?"
_ART = r"(?:articles?|arts?\.)"
_ITEM = rf"{_N}(?:\s*\(\s*[0-9a-z]{{1,3}}\s*\))?"  # "2208 (11)": the paragraph is skipped
_REL = rf"in\s+relation\s+to\s+{_ART}"
_SEP = rf"(?:,\s*(?:and|or|{_REL})?|and|or|&|to|[-–]|{_REL})\s*(?:{_ART}\s*)?"
# Atomic: a list is read once and never re-split, so a long list that is not followed
# by "Civil Code" fails at once instead of backtracking exponentially.
_LIST = rf"(?>{_ITEM}(?:\s*{_SEP}{_ITEM})*)"
_ARTS = rf"\b{_ART}\s*({_LIST})"
# "NCC" (New Civil Code) is the usual short form in decisions and their footnotes
# ("Art. 1191, NCC"); added 2026-11-15, where the link regex found none of them.
_CIVIL = r"(?:(?:new\s+|philippine\s+)?civil\s+code(?:\s+of\s+the\s+philippines)?|NCC\b)"

_OF = r"of\s+(?:the\s+|our\s+)?"
_CC_AFTER = re.compile(rf"{_ARTS}(?:\s*,\s*(?:{_OF})?|\s+{_OF}){_CIVIL}", re.I)
# A number followed by its own "of ..." belongs to that law ("Civil Code, Article 26 of
# the Family Code"), or is already counted by _CC_AFTER ("... of the Civil Code").
_CC_BEFORE = re.compile(rf"\b{_CIVIL}\s*,\s*{_ARTS}(?!\s*,?\s*of\b)", re.I)
_PARA = re.compile(r"\(\s*[0-9a-z]{1,3}\s*\)", re.I)
_RANGE = re.compile(rf"({_N})(?:\s*(?:(?i:to)|[-–])\s*(\d+))?")
_SECS = r"\b(?:sections?|secs?\.)\s*(\d+(?:\s*(?:,|and|&)\s*\d+)*)"
_ROC70 = re.compile(
    rf"\brule\s+70\s*,\s*{_SECS}|{_SECS}\s*(?:,\s*|\s+of\s+(?:the\s+)?)rule\s+70\b", re.I
)
_RA = r"(?:republic\s+act|r\.\s*a\.|ra)\s*(?:no\.\s*)?9653\b"
_RA9653 = re.compile(rf"{_SECS}\s*(?:,\s*|\s+of\s+(?:the\s+)?){_RA}", re.I)


def _nums(group: str) -> list[str]:
    return re.findall(_N, group)


def _article_nums(group: str) -> list[str]:
    """Article numbers in a matched list, ranges expanded (at most MAX_RANGE)."""
    out: list[str] = []
    for m in _RANGE.finditer(_PARA.sub(" ", group)):
        first, last = m.groups()
        out.append(first)
        if last is None:
            continue
        if first.isdigit() and 0 < int(last) - int(first) <= MAX_RANGE:
            out += [str(n) for n in range(int(first) + 1, int(last) + 1)]
        else:
            out.append(last)
    return out


def find_citations(text: str) -> list[str]:
    """Every statute citation, in order of appearance, with repeats (one per mention)."""
    hits: list[tuple[int, str]] = []
    for rx in (_CC_AFTER, _CC_BEFORE):
        for m in rx.finditer(text):
            for n in _article_nums(m.group(1)):
                if n.split("-")[0].isdigit() and 1 <= int(n.split("-")[0]) <= CC_MAX:
                    hits.append((m.start(), f"CC-{n}"))
    for m in _ROC70.finditer(text):
        for n in _nums(m.group(1) or m.group(2)):
            hits.append((m.start(), f"ROC70-{n}"))
    for m in _RA9653.finditer(text):
        for n in _nums(m.group(1)):
            hits.append((m.start(), f"RA9653-{n}"))
    hits.sort(key=lambda h: h[0])
    return [cid for _, cid in hits]


def unique(cites: Iterable[str]) -> list[str]:
    out: list[str] = []
    for c in cites:
        if c not in out:
            out.append(c)
    return out


def civil_relevance(texts: Iterable[str]) -> int:
    """Count of Civil Code citations (every mention) across the given texts."""
    return sum(c.startswith("CC-") for t in texts for c in find_citations(t))


def build_graph(statutes, metas):
    """The citation graph (Build specs: Citation graph; P1.5).

    article_to_decisions and decision_to_articles come from each decision's
    `cites` (statute IDs that exist in the corpus); cross_refs from the statutes.
    Lists keep first-seen order.
    """
    from lexroute.schemas import CitationGraph

    known = {s.cite_id for s in statutes}
    a2d: dict[str, list[str]] = {}
    d2a: dict[str, list[str]] = {}
    for m in metas:
        arts = [c for c in m.cites if c in known]
        if arts:
            d2a[m.cite_id] = arts
        for a in arts:
            a2d.setdefault(a, [])
            if m.cite_id not in a2d[a]:
                a2d[a].append(m.cite_id)
    xrefs = {s.cite_id: list(s.cross_refs) for s in statutes if s.cross_refs}
    return CitationGraph(article_to_decisions=a2d, decision_to_articles=d2a, cross_refs=xrefs)
