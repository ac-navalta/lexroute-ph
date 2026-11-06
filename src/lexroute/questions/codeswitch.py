"""The code-switch counter (Build specs: Code-switch ratio; CONVENTIONS: Code-switch counting).

Decided 2026-11-06 (D4, option B'). Each word is tagged English or Tagalog by comparing its
frequency in wordfreq's Filipino and English lists, with a short homograph list and an affix
rule, and language ID (lingua) only for leftovers. The rule is lopsided on purpose: the
Filipino list is built from Taglish text, so English words Filipinos use often score nearly as
high in Filipino as in English. A word counts as Tagalog only when it is clearly Tagalog.

ratio = English / (English + Tagalog); bands: low < 0.10 <= mid <= 0.30 < high.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from typing import Literal

from wordfreq import zipf_frequency

Tag = Literal["EN", "TL", "UNK"]

TAGALOG_MARGIN = 1.0  # Filipino Zipf at least this far above English -> Tagalog
ENGLISH_FLOOR = 2.5  # an English word (or affixed stem) has at least this English Zipf
LINGUA_MIN = 0.80  # language ID confidence needed for a leftover word
LOW_MAX, MID_MAX = Fraction(1, 10), Fraction(3, 10)

# CONVENTIONS: the homograph list (Tagalog words that are also English words).
HOMOGRAPHS = frozenset(
    "may para na pa ba po ako ko nang ng at man ring sang dating ate bale halo san un ha napa "
    "e nay".split()
)
# CONVENTIONS: the prefixes of the affix rule, longest first so `ipa` is tried before `i`.
PREFIXES = tuple(
    sorted(
        "i ipa ipag mag nag ma na pa mang maka naka pinag mai nai".split(),
        key=lambda p: (-len(p), p),
    )
)

_WORD = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
_SENTENCE_END = re.compile(r"[.?!]\s*$")
_REDUP = re.compile(r"^([^\W\d_]{1,3})-(.+)$")


def zipf(word: str) -> tuple[float, float]:
    """(Filipino Zipf, English Zipf) of a lower-case word without hyphens."""
    return zipf_frequency(word, "fil"), zipf_frequency(word, "en")


def _clearly_tagalog(word: str) -> bool:
    fil, en = zipf(word)
    return fil - en >= TAGALOG_MARGIN


def _english_stem(stem: str) -> bool:
    if len(stem) < 3 or "-" in stem:
        return False
    fil, en = zipf(stem)
    return en >= ENGLISH_FLOOR and fil - en < TAGALOG_MARGIN


@cache
def _detector():
    from lingua import Language, LanguageDetectorBuilder

    return LanguageDetectorBuilder.from_languages(Language.ENGLISH, Language.TAGALOG).build()


def language_of(text: str) -> tuple[Literal["EN", "TL"], float]:
    """lingua, English vs Tagalog only: the likelier language and its confidence."""
    values = _detector().compute_language_confidence_values(text)
    top = values[0]
    return ("EN" if top.language.name == "ENGLISH" else "TL"), float(top.value)


def _affixed_english(word: str) -> str | None:
    for p in PREFIXES:
        if not word.startswith(p) or len(word) <= len(p):
            continue
        rest = word[len(p) :].removeprefix("-")
        candidates = [rest]
        if m := _REDUP.match(rest):
            candidates.append(m.group(2))
        for stem in candidates:
            if _english_stem(stem):
                return f"affix {p}+{stem}"
    return None


def tag_word(word: str) -> tuple[Tag, str]:
    """Tag one lower-case word; returns the tag and the rule that decided it."""
    w = word.casefold()
    hyphen = "-" in w
    if not hyphen and w in HOMOGRAPHS:
        return "TL", "homograph"
    if not hyphen and _clearly_tagalog(w):
        return "TL", "clearly Tagalog"
    if rule := _affixed_english(w):
        return "EN", rule
    if not hyphen:
        fil, en = zipf(w)
        if en >= fil and en >= ENGLISH_FLOOR:
            return "EN", "English"
    else:
        tags = {tag_word(part)[0] for part in w.split("-") if part}
        if len(tags) == 1 and tags != {"UNK"}:
            return tags.pop(), "hyphenated parts agree"
    lang, conf = language_of(w)
    if conf >= LINGUA_MIN:
        return lang, f"language ID {conf:.2f}"
    return "UNK", f"language ID {conf:.2f} (too low)"


@dataclass(frozen=True)
class Word:
    text: str
    tag: Tag | None  # None: skipped (a number, an ID or a name)
    rule: str


@dataclass(frozen=True)
class CodeSwitch:
    words: tuple[Word, ...]

    @property
    def english(self) -> int:
        return sum(w.tag == "EN" for w in self.words)

    @property
    def tagalog(self) -> int:
        return sum(w.tag == "TL" for w in self.words)

    @property
    def unknown(self) -> int:
        return sum(w.tag == "UNK" for w in self.words)

    @property
    def fraction(self) -> Fraction | None:
        total = self.english + self.tagalog
        return Fraction(self.english, total) if total else None

    @property
    def ratio(self) -> float | None:
        f = self.fraction
        return None if f is None else round(float(f), 4)

    @property
    def band(self) -> str | None:
        return band_of(self.fraction)


def band_of(ratio: Fraction | float | None) -> str | None:
    if ratio is None:
        return None
    r = Fraction(ratio).limit_denominator(10**6)
    if r < LOW_MAX:
        return "low"
    return "mid" if r <= MID_MAX else "high"


def words_of(text: str) -> list[tuple[str, bool]]:
    """(word, starts a sentence) for every word, in order."""
    out = []
    for m in _WORD.finditer(text):
        before = text[: m.start()].rstrip()
        out.append((m.group(0), not before or bool(_SENTENCE_END.search(before))))
    return out


def count(text: str) -> CodeSwitch:
    """Tag every word of a question (Build specs: Code-switch ratio, steps 1-2)."""
    words = []
    for word, initial in words_of(text):
        if any(ch.isdigit() for ch in word):
            words.append(Word(word, None, "has digits"))
            continue
        if word[0].isupper() and not initial and word != "I" and "-" not in word:
            words.append(Word(word, None, "name"))
            continue
        tag, rule = tag_word(word)
        words.append(Word(word, tag, rule))
    return CodeSwitch(tuple(words))
