"""Building the bilingual question set (P2): plan, Stage A and B, checks, report, sheet.

This module holds what every P2 command shares: the file names of a question version, and
reading and rewriting its seed file. `questions plan` writes the seed file once; the later
commands fill their own fields in it, rewriting it whole after every seed (Build specs: The
generation loop), so a killed command loses nothing it finished.
"""

from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path

from lexroute import io
from lexroute.schemas import HistoryEntry, Seed

DATA = Path("data")
CARDS = Path("docs/cards")
# Prompt sets (Build specs: Prompt sets). Set v3 is set v2 with the check prompt `check_v2`,
# whose required points are shown without their source IDs (added 2026-11-15).
PROMPT_SETS = ("v1", "v2", "v3")
BRIEF_SETS = ("v2", "v3")  # Stage A writes the brief; the v2 banned terms and L3 rules apply
CHECK_PROMPT = {"v1": "check_v1", "v2": "check_v1", "v3": "check_v2"}
_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def seeds_path(version: str, data: Path = DATA) -> Path:
    return data / f"questions_{version}.jsonl"


def plan_path(version: str, data: Path = DATA) -> Path:
    return data / f"generation_plan_{version}.csv"


def calls_path(version: str, data: Path = DATA) -> Path:
    return data / f"qgen_calls_{version}.jsonl"


def now() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_seeds(version: str, data: Path = DATA) -> list[Seed]:
    p = seeds_path(version, data)
    if not p.exists():
        raise FileNotFoundError(f"{p} not found; run `lexroute questions plan` first")
    return io.read_jsonl(p, Seed)


def save_seeds(version: str, seeds: list[Seed], data: Path = DATA) -> Path:
    """Rewrite the version's seed file whole: a temporary file, then swapped in."""
    p = seeds_path(version, data)
    io.guard_read(p)  # never a sealed test_ file
    tmp = p.with_name(p.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for s in seeds:
            f.write(io._jsonl_line(s))
    os.replace(tmp, p)
    return p


def load_prompt(name: str) -> str:
    """A prompt file by name (`qgen_a_v1`): the repo's `prompts/` in a checkout, or the copy
    inside the installed package (pyproject: force-include)."""
    here = Path(__file__).resolve().parent.parent  # src/lexroute
    for p in (here.parent.parent / "prompts" / f"{name}.txt", here / "prompts" / f"{name}.txt"):
        if p.is_file():
            return p.read_text(encoding="utf-8")
    raise FileNotFoundError(f"prompt {name}.txt not found")


def fill(template: str, **values: str) -> str:
    """Fill `{name}` placeholders. Plain replacement, because the templates also hold JSON
    braces; every named placeholder must be given and used."""
    for key in values:
        if "{" + key + "}" not in template:
            raise KeyError(f"the prompt has no {{{key}}}")
    # One pass, so a filled-in value that happens to contain "{name}" is left as it is.
    return _PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), template)


def note(seed: Seed, step: str, change: str) -> None:
    seed.history.append(HistoryEntry(at=now(), step=step, change=change))
