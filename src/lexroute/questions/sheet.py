"""The question sheet: `sheet push` and `sheet pull` (Build specs: The question sheet).

The JSONL seed file is the source of truth; the Google Sheet is where people work.

* `questions` tab: every column, written by commands; people only read it.
* `review` tab: the same columns; people fill the review columns and may edit `fil_text`.
  Push refreshes the command columns and keeps what people wrote.
* `rate_<initials>` tabs (M0 scale): one per member, blind (no writer, level, band, book,
  persona or situation), rows in the tab's own shuffled order. Push gives each PASS seed to a
  pair of raters and, once the two disagree, adds it to the third member's tab.

Pushing twice changes nothing. Pull changes only the review fields and the Filipino text.
The client is a small interface, so tests use `FakeSheet` and only `GspreadClient` talks to
Google (optional extra `sheets`).
"""

from __future__ import annotations

import hashlib
import os
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from lexroute.questions import BRIEF_SETS, note
from lexroute.questions.report import settle
from lexroute.schemas import Rating, Seed

SPEC = [
    "seed_id",
    "writer",
    "level",
    "source_units",
    "primary_article",
    "persona",
    "question_type",
    "book",
    "topic",
    "fil_band_target",
    "out_of_scope",
]
STAGE_A = ["situation", "legal_issue", "answer_points", "banned_terms"]
STAGE_B = ["en_text", "fil_text", "fil_generated"]
CHECKS = [
    "banned_terms_ok",
    "necessity",
    "answerable",
    "near_duplicate_of",
    "language_ok",
    "cs_ratio",
    "cs_band",
    "band_match",
    "overlap_en",
    "overlap_fil",
    "overlap_top10",
    "status",
]
SPLIT = ["split"]
REVIEW = ["naturalness", "equivalent", "reviewer", "notes"]
COLUMNS = SPEC + STAGE_A + STAGE_B + CHECKS + SPLIT + REVIEW
# Prompt set v2 adds the brief after the situation. A version's columns follow its seeds'
# prompt set, so a v1 version's sheet keeps the header it was first pushed with.
STAGE_A_V2 = ["situation", "ask", "key_facts", "legal_issue", "answer_points", "banned_terms"]
COLUMNS_V2 = SPEC + STAGE_A_V2 + STAGE_B + CHECKS + SPLIT + REVIEW


def columns_for(seeds: list[Seed]) -> list[str]:
    return COLUMNS_V2 if any(s.provenance.prompts in BRIEF_SETS for s in seeds) else COLUMNS


PEOPLE = set(REVIEW) | {"fil_text"}  # what people may change in the review tab
RATE_COLUMNS = [
    "seed_id",
    "en_text",
    "fil_text",
    "naturalness_en",
    "naturalness_fil",
    "equivalent",
    "minutes",
    "notes",
]
RATING_CELLS = RATE_COLUMNS[3:]
NATURALNESS = ("pass", "fix", "reject")
RATE_SEED = 2026


class SheetError(ValueError):
    """The sheet holds something pull cannot read, or push was asked for something wrong."""


class SheetClient(Protocol):
    def read(self, tab: str) -> list[list[str]]: ...  # header row first; [] if no such tab
    def write(self, tab: str, rows: list[list[str]]) -> None: ...  # replace the tab's values
    def format(self, tab: str, columns: list[str]) -> None: ...  # dropdowns, colours (once)
    def tabs(self) -> list[str]: ...


@dataclass
class FakeSheet:
    """An in-memory sheet for tests; counts writes so "push twice changes nothing" shows."""

    data: dict[str, list[list[str]]] = field(default_factory=dict)
    writes: int = 0
    formatted: list[str] = field(default_factory=list)

    def read(self, tab):
        return [list(r) for r in self.data.get(tab, [])]

    def write(self, tab, rows):
        self.writes += 1
        self.data[tab] = [list(r) for r in rows]

    def format(self, tab, columns):
        self.formatted.append(tab)

    def tabs(self):
        return list(self.data)


# Cells ---------------------------------------------------------------------------------------


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)


def seed_row(s: Seed, columns: list[str] | None = None) -> dict[str, str]:
    sp, a, q, c, r = s.spec, s.stage_a, s.questions, s.checks, s.review
    row = {
        "seed_id": s.seed_id,
        "writer": sp.writer,
        "level": sp.level,
        "source_units": "; ".join(sp.source_units),
        "primary_article": sp.primary_article,
        "persona": sp.persona,
        "question_type": sp.question_type,
        "book": sp.book,
        "topic": sp.topic,
        "fil_band_target": sp.fil_band_target,
        "out_of_scope": s.out_of_scope,
        "situation": a.situation if a else None,
        "ask": a.ask if a else None,
        "key_facts": "; ".join(a.key_facts) if a else None,
        "legal_issue": a.legal_issue if a else None,
        "answer_points": "; ".join(
            f"{p.point} [{p.source}]" if p.source else p.point for p in a.answer_points
        )
        if a
        else None,
        "banned_terms": "; ".join(a.banned_terms) if a else None,
        "en_text": q.EN.text if q.EN else None,
        "fil_text": q.FIL.text if q.FIL else None,
        "fil_generated": q.FIL.generated if q.FIL else None,
        "cs_ratio": q.FIL.cs_ratio if q.FIL else None,
        "cs_band": q.FIL.cs_band if q.FIL else None,
        "split": s.split,
        "naturalness": r.naturalness,
        "equivalent": None if r.equivalent is None else ("yes" if r.equivalent else "no"),
        "reviewer": r.reviewer,
        "notes": r.notes,
    }
    for k in CHECKS:
        if k not in row:
            row[k] = getattr(c, k)
    return {k: _cell(row[k]) for k in (columns or columns_for([s]))}


def _as_dicts(rows: list[list[str]], columns: list[str], tab: str) -> list[dict[str, str]]:
    if not rows:
        return []
    head = rows[0]
    if head != columns:
        raise SheetError(
            f"tab {tab}: the header row is not the expected columns; it may have "
            "been edited (columns must stay as `sheet push` wrote them)"
        )
    return [dict(zip(head, r + [""] * (len(head) - len(r)), strict=False)) for r in rows[1:]]


def _grid(columns: list[str], dicts: list[dict[str, str]]) -> list[list[str]]:
    return [columns] + [[d.get(c, "") for c in columns] for d in dicts]


def _write_if_changed(client: SheetClient, tab: str, rows: list[list[str]], columns) -> bool:
    if client.read(tab) == rows:
        return False
    first = tab not in client.tabs()
    client.write(tab, rows)
    if first:
        client.format(tab, columns)
    return True


# Push ----------------------------------------------------------------------------------------


def _refuse_other_version(client: SheetClient, tab: str, seeds: list[Seed]) -> None:
    """A tab that already holds seed IDs not in this version belongs to another version's
    sheet (LEXROUTE_SHEET_ID pointing at the wrong sheet). Writing would replace that
    version's rows, and on a rate tab its ratings, so refuse before anything is written."""
    ids = {s.seed_id for s in seeds}
    rows = client.read(tab)
    foreign = [r[0] for r in rows[1:] if r and r[0] and r[0] not in ids]
    if foreign:
        shown = ", ".join(foreign[:3]) + (" …" if len(foreign) > 3 else "")
        raise SheetError(
            f"tab {tab} holds {len(foreign)} seeds that aren't in this version ({shown}): "
            "LEXROUTE_SHEET_ID in .env may point to another version's sheet; nothing written"
        )


def push_questions(client: SheetClient, seeds: list[Seed]) -> bool:
    _refuse_other_version(client, "questions", seeds)
    cols = columns_for(seeds)
    return _write_if_changed(
        client, "questions", _grid(cols, [seed_row(s, cols) for s in seeds]), cols
    )


def push_review(client: SheetClient, seeds: list[Seed]) -> bool:
    """Command columns from the JSONL; review columns and fil_text kept from the sheet for a
    row whose generated Filipino is unchanged (a regenerated row takes the new text)."""
    _refuse_other_version(client, "review", seeds)
    cols = columns_for(seeds)
    old = {d["seed_id"]: d for d in _as_dicts(client.read("review"), cols, "review")}
    rows = []
    for s in seeds:
        row = seed_row(s, cols)
        prev = old.get(s.seed_id)
        if prev:
            for k in REVIEW:
                if prev[k]:
                    row[k] = prev[k]
            if prev["fil_generated"] == row["fil_generated"] and prev["fil_text"]:
                row["fil_text"] = prev["fil_text"]
        rows.append(row)
    return _write_if_changed(client, "review", _grid(cols, rows), cols)


def pairs(raters: list[str]) -> list[tuple[str, str]]:
    a, b, c = raters
    return [(a, b), (b, c), (c, a)]


def assignment(seeds: list[Seed], raters: list[str]) -> dict[str, tuple[str, str]]:
    """Each seed's two raters: the pairs cycle over each writer's seeds in seed-ID order.
    Seed IDs never change, so a seed keeps its raters even if it is relabelled."""
    if len(raters) != 3 or len(set(raters)) != 3:
        raise SheetError("--raters needs three different initials, e.g. CN,LC,EE")
    out: dict[str, tuple[str, str]] = {}
    for w in sorted({s.spec.writer for s in seeds}):
        mine = sorted((s for s in seeds if s.spec.writer == w), key=lambda s: s.seed_id)
        for i, s in enumerate(mine):
            out[s.seed_id] = pairs(raters)[i % 3]
    return out


def rate_tab(rater: str) -> str:
    return f"rate_{rater}"


def _shuffled(ids: list[str], tab: str) -> list[str]:
    salt = int(hashlib.sha256(tab.encode()).hexdigest()[:8], 16)
    ids = sorted(ids)
    random.Random(RATE_SEED + salt).shuffle(ids)
    return ids


def rate_members(seeds: list[Seed], raters: list[str]) -> dict[str, list[str]]:
    """The seed IDs on each rater's tab: PASS seeds for their pair, plus settling votes."""
    pair = assignment(seeds, raters)
    tabs: dict[str, list[str]] = {r: [] for r in raters}
    for s in seeds:
        if s.checks.status != "PASS":
            continue
        a, b = pair[s.seed_id]
        tabs[a].append(s.seed_id)
        tabs[b].append(s.seed_id)
        if settle(_ordered(s, pair[s.seed_id], raters)).needs_third:
            third = next(r for r in raters if r not in (a, b))
            tabs[third].append(s.seed_id)
    return tabs


def _saved_cells(seed: Seed, rater: str) -> dict[str, str]:
    """The rater's rating of this seed as already pulled into the seed file, as cells."""
    r = next((x for x in seed.review.ratings if x.rater == rater), None)
    if r is None:
        return {}
    eq = None if r.equivalent is None else ("yes" if r.equivalent else "no")
    return {
        "naturalness_en": r.naturalness_en or "",
        "naturalness_fil": r.naturalness_fil or "",
        "equivalent": eq or "",
        "minutes": _cell(r.minutes),
        "notes": r.notes or "",
    }


def push_rate(client: SheetClient, seeds: list[Seed], raters: list[str]) -> list[str]:
    """Write every rater's tab; existing rows keep their place and their ratings, new rows
    are added at the end in the tab's shuffled order. A cell the sheet has blank but the
    seed file holds (a rating already pulled) is filled from the seed file, so a tab that
    lost its ratings gets them back. Returns the tabs that changed."""
    by_id = {s.seed_id: s for s in seeds}
    members = rate_members(seeds, raters)
    for rater in members:  # check every tab before writing any
        _refuse_other_version(client, rate_tab(rater), seeds)
    changed = []
    for rater, ids in members.items():
        tab = rate_tab(rater)
        old = _as_dicts(client.read(tab), RATE_COLUMNS, tab)
        kept = [d["seed_id"] for d in old if d["seed_id"] in ids]
        new = [i for i in _shuffled(ids, tab) if i not in kept]
        prev = {d["seed_id"]: d for d in old}
        rows = []
        for sid in kept + new:
            s = by_id[sid]
            saved = _saved_cells(s, rater)
            row = {
                c: prev.get(sid, {}).get(c, "").strip() or saved.get(c, "") for c in RATING_CELLS
            }
            row.update(seed_id=sid, en_text=s.questions.EN.text, fil_text=s.questions.FIL.text)
            rows.append(row)
        if _write_if_changed(client, tab, _grid(RATE_COLUMNS, rows), RATE_COLUMNS):
            changed.append(tab)
    return changed


# Pull ----------------------------------------------------------------------------------------


@dataclass
class PullResult:
    changed: list[str] = field(default_factory=list)
    edited_fil: list[str] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)  # still need a first or second rating
    need_third: list[str] = field(default_factory=list)


def _naturalness(v: str, where: str) -> str | None:
    v = v.strip().lower()
    if not v:
        return None
    if v not in NATURALNESS:
        raise SheetError(f"{where}: '{v}' is not pass, fix or reject")
    return v


def _yes_no(v: str, where: str) -> bool | None:
    v = v.strip().lower()
    if not v:
        return None
    if v not in ("yes", "no"):
        raise SheetError(f"{where}: '{v}' is not yes or no")
    return v == "yes"


def _minutes(v: str, where: str) -> float | None:
    v = v.strip().replace(",", ".")
    if not v:
        return None
    try:
        m = float(v)
    except ValueError:
        raise SheetError(f"{where}: minutes '{v}' is not a number") from None
    if m < 0:
        raise SheetError(f"{where}: minutes cannot be negative")
    return m


def _ordered(seed: Seed, pair: tuple[str, str], raters: list[str]) -> list[Rating]:
    """The seed's ratings in settling order: its pair first, then the third member."""
    by = {r.rater: r for r in seed.review.ratings}
    third = [r for r in raters if r not in pair]
    return [by[r] for r in [*pair, *third] if r in by]


def _apply_settled(seed: Seed, pair: tuple[str, str], raters: list[str]) -> bool:
    st = settle(_ordered(seed, pair, raters))
    rv = seed.review
    before = (rv.naturalness, rv.equivalent, rv.reviewer)
    rv.naturalness = st.naturalness
    rv.equivalent = st.equivalent
    rv.reviewer = "+".join(r.rater for r in _ordered(seed, pair, raters)) or None
    return (rv.naturalness, rv.equivalent, rv.reviewer) != before


def pull_rate(client: SheetClient, seeds: list[Seed], raters: list[str]) -> PullResult:
    pair = assignment(seeds, raters)
    by_id = {s.seed_id: s for s in seeds}
    found: dict[str, dict[str, Rating]] = {}
    for rater in raters:
        tab = rate_tab(rater)
        for n, d in enumerate(_as_dicts(client.read(tab), RATE_COLUMNS, tab), 2):
            where = f"{tab} row {n} ({d['seed_id']})"
            if d["seed_id"] not in by_id:
                raise SheetError(f"{where}: no such seed")
            if not any(d[c].strip() for c in RATING_CELLS):
                continue
            found.setdefault(d["seed_id"], {})[rater] = Rating(
                rater=rater,
                naturalness_en=_naturalness(d["naturalness_en"], where),
                naturalness_fil=_naturalness(d["naturalness_fil"], where),
                equivalent=_yes_no(d["equivalent"], where),
                minutes=_minutes(d["minutes"], where),
                notes=d["notes"].strip() or None,
            )
    res = PullResult()
    for s in seeds:
        if s.checks.status != "PASS":
            continue
        new = found.get(s.seed_id, {})
        old = {r.rater: r for r in s.review.ratings}
        merged = {**old, **new}
        ratings = [merged[r] for r in raters if r in merged]
        changed = ratings != s.review.ratings
        s.review.ratings = ratings
        if _apply_settled(s, pair[s.seed_id], raters) or changed:
            res.changed.append(s.seed_id)
            note(s, "P2.4a", f"ratings pulled ({', '.join(r.rater for r in ratings) or 'none'})")
        st = settle(_ordered(s, pair[s.seed_id], raters))
        complete = all(
            getattr(r, c) is not None
            for r in _ordered(s, pair[s.seed_id], raters)[:2]
            for c in ("naturalness_en", "naturalness_fil", "equivalent")
        )
        if len(_ordered(s, pair[s.seed_id], raters)) < 2 or not complete:
            res.waiting.append(s.seed_id)
        elif st.needs_third:
            res.need_third.append(s.seed_id)
    return res


def pull_review(client: SheetClient, seeds: list[Seed]) -> PullResult:
    res = PullResult()
    by_id = {s.seed_id: s for s in seeds}
    for n, d in enumerate(_as_dicts(client.read("review"), columns_for(seeds), "review"), 2):
        where = f"review row {n} ({d['seed_id']})"
        s = by_id.get(d["seed_id"])
        if s is None:
            raise SheetError(f"{where}: no such seed")
        rv, changes = s.review, []
        if v := _naturalness(d["naturalness"], where):
            if v != rv.naturalness:
                rv.naturalness = v
                changes.append(f"naturalness {v}")
        if (eq := _yes_no(d["equivalent"], where)) is not None and eq != rv.equivalent:
            rv.equivalent = eq
            changes.append(f"equivalent {d['equivalent'].strip().lower()}")
        for k in ("reviewer", "notes"):
            if d[k].strip() and d[k].strip() != (getattr(rv, k) or ""):
                setattr(rv, k, d[k].strip())
                changes.append(k)
        fil = s.questions.FIL
        text = d["fil_text"].strip()
        if fil is not None and text and text != fil.text:
            fil.text = text
            rv.edited = text != fil.generated
            changes.append("fil_text")
            res.edited_fil.append(s.seed_id)
        if changes:
            res.changed.append(s.seed_id)
            note(s, "P2.6", "sheet pull: " + ", ".join(changes))
    return res


# The real client -----------------------------------------------------------------------------


def make_client(environ=None) -> SheetClient:  # pragma: no cover - needs Google; RS-07
    from lexroute.llm.api_backend import read_dotenv

    env = os.environ if environ is None else environ
    read_dotenv(environ=env)
    key, sheet_id = env.get("LEXROUTE_SHEETS_KEY_FILE"), env.get("LEXROUTE_SHEET_ID")
    if not key or not sheet_id:
        raise SheetError("set LEXROUTE_SHEETS_KEY_FILE and LEXROUTE_SHEET_ID in .env (RS-07)")
    return GspreadClient(key, sheet_id)


def open_book(gspread, key_file: str, sheet_id: str):
    """Open the sheet with the service account, turning gspread's errors into one plain line
    that says what to check (RS-07, step 3)."""
    share = (
        "the sheet is shared with the service account's email (the `client_email` line in "
        "the key file) as Editor"
    )
    try:
        return gspread.service_account(filename=key_file).open_by_key(sheet_id)
    except FileNotFoundError as e:
        raise SheetError(
            f"the key file {key_file} was not found: check LEXROUTE_SHEETS_KEY_FILE in .env "
            "(RS-07, step 3)"
        ) from e
    except gspread.exceptions.SpreadsheetNotFound as e:
        raise SheetError(
            f"no sheet with ID {sheet_id!r} that the service account can open. Check that "
            "LEXROUTE_SHEET_ID in .env is only the part of the sheet's URL between /d/ and "
            "/edit, that it is the only uncommented LEXROUTE_SHEET_ID line (the first one "
            f"counts), and that {share} (RS-07, steps 2-3)"
        ) from e
    except PermissionError as e:
        raise SheetError(
            f"the service account may not open sheet {sheet_id!r}: check that {share} "
            "(RS-07, step 2)"
        ) from e
    except gspread.exceptions.APIError as e:
        raise SheetError(f"Google Sheets refused the request: {e}") from e


class GspreadClient:  # pragma: no cover - live Google Sheets; first used in RS-07
    """gspread with a service account. Dropdowns, colour rules and the hidden column are
    added the first time a tab is written."""

    DROPDOWNS: dict[str, list[str]] = {
        "naturalness": list(NATURALNESS),
        "naturalness_en": list(NATURALNESS),
        "naturalness_fil": list(NATURALNESS),
        "equivalent": ["yes", "no"],
    }
    RED_IF = {
        "banned_terms_ok": "false",
        "language_ok": "false",
        "band_match": "false",
        "answerable": "false",
        "necessity": "fail",
    }

    def __init__(self, key_file: str, sheet_id: str):
        try:
            import gspread
        except ImportError as e:
            raise SheetError("the `sheets` extra is not installed: uv sync --extra sheets") from e
        self.book = open_book(gspread, key_file, sheet_id)

    def tabs(self):
        return [ws.title for ws in self.book.worksheets()]

    def _ws(self, tab, create=False):
        import gspread

        try:
            return self.book.worksheet(tab)
        except gspread.WorksheetNotFound:
            if not create:
                return None
            return self.book.add_worksheet(title=tab, rows=200, cols=40)

    def read(self, tab):
        ws = self._ws(tab)
        return ws.get_all_values() if ws else []

    def write(self, tab, rows):
        ws = self._ws(tab, create=True)
        ws.clear()
        ws.update(values=rows, range_name="A1", value_input_option="RAW")

    def format(self, tab, columns):
        ws = self._ws(tab)
        sid, n = ws.id, 1000
        reqs = [
            {
                "updateSheetProperties": {
                    "properties": {"sheetId": sid, "gridProperties": {"frozenRowCount": 1}},
                    "fields": "gridProperties.frozenRowCount",
                }
            }
        ]

        def col_range(i):
            return {
                "sheetId": sid,
                "startRowIndex": 1,
                "endRowIndex": n,
                "startColumnIndex": i,
                "endColumnIndex": i + 1,
            }

        for i, c in enumerate(columns):
            if c in self.DROPDOWNS:
                reqs.append(
                    {
                        "setDataValidation": {
                            "range": col_range(i),
                            "rule": {
                                "condition": {
                                    "type": "ONE_OF_LIST",
                                    "values": [{"userEnteredValue": v} for v in self.DROPDOWNS[c]],
                                },
                                "strict": True,
                                "showCustomUi": True,
                            },
                        }
                    }
                )
            colour = None
            if c in self.RED_IF:
                colour, value = {"red": 0.96, "green": 0.8, "blue": 0.8}, self.RED_IF[c]
            elif c == "near_duplicate_of":
                colour, value = {"red": 0.96, "green": 0.8, "blue": 0.8}, None
            elif c == "overlap_top10":
                colour, value = {"red": 1, "green": 0.95, "blue": 0.7}, "true"
            elif c == "status":
                colour, value = {"red": 0.8, "green": 0.94, "blue": 0.8}, "PASS"
            if colour:
                cond = (
                    {"type": "NOT_BLANK"}
                    if value is None
                    else {"type": "TEXT_EQ", "values": [{"userEnteredValue": value}]}
                )
                reqs.append(
                    {
                        "addConditionalFormatRule": {
                            "index": 0,
                            "rule": {
                                "ranges": [col_range(i)],
                                "booleanRule": {
                                    "condition": cond,
                                    "format": {"backgroundColor": colour},
                                },
                            },
                        }
                    }
                )
            if c == "fil_generated":
                reqs.append(
                    {
                        "updateDimensionProperties": {
                            "range": {
                                "sheetId": sid,
                                "dimension": "COLUMNS",
                                "startIndex": i,
                                "endIndex": i + 1,
                            },
                            "properties": {"hiddenByUser": True},
                            "fields": "hiddenByUser",
                        }
                    }
                )
        self.book.batch_update({"requests": reqs})


Factory = Callable[[], SheetClient]
