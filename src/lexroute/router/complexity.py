"""Query complexity estimation.

PLACEHOLDER: a length/conjunction heuristic. The thesis version should be a
trained classifier (e.g. on labeled simple vs. multi-hop legal questions).
"""

from __future__ import annotations

import re

MULTI_HOP_CUES = {"and", "at", "also", "pati", "both", "compare", "difference", "versus", "vs"}


def estimate_complexity(query: str) -> str:
    """Return 'simple' or 'complex'."""
    tokens = re.findall(r"[a-zA-Z']+", query.lower())
    cues = sum(t in MULTI_HOP_CUES for t in tokens)
    if len(tokens) > 30 or cues >= 2 or query.count("?") > 1:
        return "complex"
    return "simple"
