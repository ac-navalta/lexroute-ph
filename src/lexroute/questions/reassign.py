"""A new question version with one writer (Build specs: The generation loop; P2.1).

In: a version's seeds and its call-log lines, and the one writer the new version uses. Out:
the new version's seeds and call-log lines. The rule, per seed:

- Its writer is already that writer: **kept**. The seed is copied whole, with its Stage A,
  questions, call counts and history, and its call-log lines are copied unchanged.
- Any other writer: **reassigned**. The writer changes; Stage A, the questions, the checks
  and the review are left empty and the try goes back to 1, so `stage-a` writes it afresh.
  Its earlier calls stay only in the old version's log.

Every seed keeps its ID, the rest of its spec, its gold units and the corpus it was planned
on. The old version is only read. The command (`questions reassign`) does the file work.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from lexroute.questions import note
from lexroute.schemas import Checks, Questions, Review, Seed

STEP = "P2.1"


class ReassignError(ValueError):
    """The old version can't be turned into a one-writer version as it stands."""


@dataclass
class Reassigned:
    seeds: list[Seed]
    kept: list[str] = field(default_factory=list)  # seed IDs copied whole
    redo: dict[str, str] = field(default_factory=dict)  # seed ID -> the writer it had


def reassign(seeds: list[Seed], writer: str, from_version: str, to_version: str) -> Reassigned:
    """The new version's seeds. Refuses a version that has been checked: a vote or a status
    belongs to the old pairing of writers, so it could not be carried honestly."""
    checked = [s.seed_id for s in seeds if s.checks.status or s.checks.llm_votes]
    if checked:
        raise ReassignError(
            f"{len(checked)} seeds in {from_version} have been checked ({checked[0]} …); "
            "`questions reassign` works only before `questions check`"
        )
    out = Reassigned(seeds=[])
    for old in seeds:
        seed = old.model_copy(deep=True)
        if seed.spec.writer == writer:
            out.kept.append(seed.seed_id)
            note(seed, STEP, f"kept from {from_version} in {to_version} (writer {writer})")
        else:
            out.redo[seed.seed_id] = seed.spec.writer
            was = seed.spec.writer
            seed.spec.writer = writer
            seed.stage_a = None
            seed.questions = Questions()
            seed.checks = Checks()
            seed.review = Review()
            seed.provenance.try_ = 1
            seed.provenance.calls = []
            note(
                seed,
                STEP,
                f"reassigned from {was} to {writer} ({from_version} to {to_version}); "
                f"its Stage A and questions stay in {from_version}",
            )
        out.seeds.append(seed)
    return out


def kept_log_lines(lines: list[bytes], kept: list[str]) -> list[bytes]:
    """The call-log lines of the kept seeds, byte for byte and in order."""
    keep = set(kept)
    out = []
    for n, line in enumerate(lines, 1):
        try:
            sid = json.loads(line)["seed_id"]
        except (ValueError, KeyError, TypeError) as e:
            raise ReassignError(f"call log line {n} is not a call record ({e})") from e
        if sid in keep:
            out.append(line)
    return out


def summary(res: Reassigned, from_version: str, to_version: str, writer: str) -> list[str]:
    """The lines `questions reassign` prints (counts a person checks)."""
    by_id = {s.seed_id: s for s in res.seeds}
    kept = [by_id[i] for i in res.kept]
    a = sum(s.stage_a is not None for s in kept)
    b = sum(s.questions.EN is not None and s.questions.FIL is not None for s in kept)
    lines = [
        f"reassign {from_version} -> {to_version}: every seed's writer becomes {writer}",
        f"  kept as they are: {len(kept)} seeds ({writer}: Stage A {a}, Stage B {b})",
    ]
    was: dict[str, int] = {}
    for w in res.redo.values():
        was[w] = was.get(w, 0) + 1
    shown = ", ".join(f"{w} {n}" for w, n in sorted(was.items())) or "none"
    lines.append(
        f"  to write again:   {len(res.redo)} seeds (were {shown}; their Stage A and "
        "questions are not copied)"
    )
    return lines
