"""Query language detection.

PLACEHOLDER: a function-word heuristic so the pipeline runs end to end.
Replace with a proper detector or classifier and report its accuracy in the paper.
"""

from __future__ import annotations

import re

FILIPINO_MARKERS = {
    "ang", "ng", "sa", "mga", "ba", "ko", "ako", "ikaw", "siya", "kami", "tayo",
    "kung", "hindi", "pwede", "puwede", "paano", "bakit", "ano", "sino", "saan",
    "kailan", "may", "wala", "ay", "naman", "lang", "po", "yung", "nang", "kapag",
}


def detect_language(query: str) -> str:
    """Return 'en', 'fil' or 'mixed' (Taglish)."""
    tokens = re.findall(r"[a-zA-Z']+", query.lower())
    if not tokens:
        return "en"
    ratio = sum(t in FILIPINO_MARKERS for t in tokens) / len(tokens)
    if ratio >= 0.25:
        return "fil"
    if ratio > 0.05:
        return "mixed"
    return "en"
