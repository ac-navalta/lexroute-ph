"""Overlap with the source (Build specs: Overlap; P2.4).

ROUGE-L measured against the question: the longest common subsequence of the question's
tokens and its source text's tokens, divided by the question's token count. Tokens are the
BM25 tokens (casefolded runs of letters and digits) with the BM25 stopwords dropped. The top
10% are flagged separately for English and Filipino.
"""

from __future__ import annotations

import math

from lexroute.index.bm25 import tokenize


def lcs_length(a: list[str], b: list[str]) -> int:
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def rouge_l(question: str, source: str) -> float:
    q = tokenize(question)
    if not q:
        return 0.0
    return round(lcs_length(q, tokenize(source)) / len(q), 4)


def top_share(values: dict[str, float], share: float = 0.10) -> set[str]:
    """The keys in the top `share` by value: the k = ceil(share x n) highest; a tie at the
    cut is flagged too. Zero values are never flagged."""
    if not values:
        return set()
    k = max(1, math.ceil(share * len(values)))
    cut = sorted(values.values(), reverse=True)[k - 1]
    return {key for key, v in values.items() if v >= cut and v > 0}
