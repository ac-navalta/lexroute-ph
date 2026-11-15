"""Checking the code-switch counter against people (Build specs: Code-switch ratio, the
hand check; review guide RG-04; added 2026-11-15).

The counter (`codeswitch.py`) decides each Filipino question's band, feeds the router's
`cs_ratio` and is the variable H5 analyses, but until now only fixture words tested it. This
module writes a sample of real questions one word per row, each with the counter's tag and
an empty `hand` column for a person to fill, and scores a filled file: how often the
counter and the person agree on a word, Cohen's kappa, and how often the question's band
comes out the same from the hand tags.
"""

from __future__ import annotations

import csv
import random
from collections.abc import Iterable
from pathlib import Path

from lexroute.eval.stats import cohen_kappa, wilson
from lexroute.questions.codeswitch import band_of, count
from lexroute.schemas import Seed

COLUMNS = ("seed_id", "position", "word", "counter", "rule", "hand")
HAND_TAGS = ("EN", "TL")  # what a person writes; anything else (blank, "skip") is not counted


def sample(seeds: Iterable[Seed], n: int, seed: int) -> list[Seed]:
    """`n` PASS seeds with a Filipino question (all of them when there are fewer), drawn with
    the project seed from the seeds in ID order, returned in ID order."""
    pool = sorted(
        (s for s in seeds if s.checks.status == "PASS" and s.questions.FIL is not None),
        key=lambda s: s.seed_id,
    )
    if n < 1:
        raise ValueError("--n must be at least 1")
    chosen = pool if len(pool) <= n else random.Random(seed).sample(pool, n)
    return sorted(chosen, key=lambda s: s.seed_id)


def rows(seeds: Iterable[Seed]) -> list[dict[str, str]]:
    """One row per word of each Filipino question, with the counter's tag (`EN`, `TL`, `UNK`,
    or `skip` for a number or a name) and the rule that gave it."""
    out = []
    for s in seeds:
        for i, w in enumerate(count(s.questions.FIL.text).words, start=1):
            out.append({
                "seed_id": s.seed_id, "position": str(i), "word": w.text,
                "counter": w.tag or "skip", "rule": w.rule, "hand": "",
            })  # fmt: skip
    return out


def write(path: Path, records: list[dict[str, str]]) -> Path:
    if path.exists():
        raise FileExistsError(f"{path} already exists; versions are never overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    return path


def read(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError(f"{path}: columns must be {', '.join(COLUMNS)}")
        return list(reader)


def score(records: list[dict[str, str]]) -> list[str]:
    """The report lines for a hand-tagged file. Words the person tagged EN or TL are compared
    with the counter's tag; a question's hand ratio is hand EN / (hand EN + hand TL)."""
    tagged = [r for r in records if r["hand"].strip().upper() in HAND_TAGS]
    if not tagged:
        raise ValueError("no word has EN or TL in the hand column yet")
    hand = [r["hand"].strip().upper() for r in tagged]
    counter = [r["counter"] for r in tagged]
    same = sum(h == c for h, c in zip(hand, counter, strict=True))
    low, high = wilson(same, len(tagged))
    kappa = cohen_kappa(hand, counter)
    by_seed: dict[str, list[dict[str, str]]] = {}
    for r in records:
        by_seed.setdefault(r["seed_id"], []).append(r)
    bands = []
    for sid, rs in sorted(by_seed.items()):
        h = [r["hand"].strip().upper() for r in rs if r["hand"].strip().upper() in HAND_TAGS]
        c = [r["counter"] for r in rs if r["counter"] in HAND_TAGS]
        if not h or not c:
            continue
        bands.append((sid, band_of(h.count("EN") / len(h)), band_of(c.count("EN") / len(c))))
    agree = sum(a == b for _, a, b in bands)
    lines = [
        f"words tagged by hand: {len(tagged)} in {len(by_seed)} questions",
        f"counter agrees with the hand tag on {same} of {len(tagged)} words "
        f"({100 * same / len(tagged):.1f}%; 95% interval {100 * low:.1f}% to {100 * high:.1f}%); "
        f"kappa {'undefined' if kappa is None else f'{kappa:.2f}'}",
        f"same band from the hand tags as from the counter: {agree} of {len(bands)} questions",
    ]
    lines += [f"  band differs: {sid} (hand {a}, counter {b})" for sid, a, b in bands if a != b]
    missed = [r for r, h, c in zip(tagged, hand, counter, strict=True) if h != c]
    lines += [
        f"  word differs: {r['seed_id']} #{r['position']} {r['word']!r}: hand "
        f"{r['hand'].strip().upper()}, counter {r['counter']} ({r['rule']})"
        for r in missed[:40]
    ]
    if len(missed) > 40:
        lines.append(f"  ... and {len(missed) - 40} more")
    return lines
