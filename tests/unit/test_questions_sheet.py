"""sheet push / pull against a fake sheet client (Build specs: The question sheet)."""

from collections import Counter
from pathlib import Path

import pytest
from conftest import write_plan_corpus
from test_questions_checks import CHECK, PLAN, A, B, Varied, use

from lexroute import cli
from lexroute.questions import load_seeds, report
from lexroute.questions import sheet as sh

RATERS = ["CN", "LC", "EE"]
PUSH = ["sheet", "push", "--version", "v0"]
PULL = ["sheet", "pull", "--version", "v0"]
RATE = ["--tab", "rate", "--raters", "CN,LC,EE"]


@pytest.fixture
def fake(tmp_path, repo_configs, monkeypatch):
    write_plan_corpus(Path("data"), "vt")
    use(monkeypatch, lambda k: Varied(model=k))
    for cmd in (PLAN, A, B, CHECK):
        assert cli.main(cmd) == 0
    client = sh.FakeSheet()
    monkeypatch.setattr(sh, "make_client", lambda: client)
    return client


def rows(client, tab):
    data = client.read(tab)
    return [dict(zip(data[0], r, strict=True)) for r in data[1:]]


def edit(client, tab, seed_id, **cells):
    data = client.read(tab)
    head = data[0]
    for r in data[1:]:
        if r[0] == seed_id:
            for k, v in cells.items():
                r[head.index(k)] = v
    client.data[tab] = data


# The questions and review tabs ----------------------------------------------------------


def test_push_questions_twice_changes_nothing(fake, capsys):
    assert cli.main(PUSH) == 0
    assert "changed: questions" in capsys.readouterr().out
    got = rows(fake, "questions")
    assert len(got) == 55 and list(got[0]) == sh.COLUMNS
    s = load_seeds("v0")[0]
    assert got[0]["seed_id"] == s.seed_id and got[0]["status"] == "PASS"
    assert got[0]["en_text"] == s.questions.EN.text
    writes = fake.writes
    assert cli.main(PUSH) == 0
    assert "nothing (the sheet was up to date)" in capsys.readouterr().out
    assert fake.writes == writes and fake.formatted == ["questions"]


def test_answer_points_cell_format(fake):
    sh.push_questions(fake, load_seeds("v0"))
    s = next(x for x in load_seeds("v0") if x.spec.level == "L2")
    cell = next(r for r in rows(fake, "questions") if r["seed_id"] == s.seed_id)["answer_points"]
    assert cell == "; ".join(f"{p.point} [{p.source}]" for p in s.stage_a.answer_points)


def test_review_edits_survive_push_and_pull_changes_only_review_fields(fake, capsys):
    assert cli.main([*PUSH, "--tab", "review"]) == 0
    seeds = load_seeds("v0")
    s = seeds[0]
    edit(
        fake,
        "review",
        s.seed_id,
        naturalness="fix",
        equivalent="yes",
        reviewer="CN",
        fil_text="Pwede ba akong paalisin agad ng may-ari? FAKE-9",
        situation="HACKED",
    )
    assert cli.main([*PUSH, "--tab", "review"]) == 0
    row = next(r for r in rows(fake, "review") if r["seed_id"] == s.seed_id)
    assert row["naturalness"] == "fix" and row["fil_text"].endswith("FAKE-9")
    assert row["situation"] == s.stage_a.situation  # command columns are refreshed
    capsys.readouterr()
    assert cli.main([*PULL, "--tab", "review"]) == 0
    out = capsys.readouterr().out
    assert "1 seeds changed" in out and "questions check --changed-only" in out
    after = load_seeds("v0")[0]
    assert after.review.naturalness == "fix" and after.review.equivalent is True
    assert after.review.edited and after.questions.FIL.text.endswith("FAKE-9")
    assert after.questions.FIL.generated == s.questions.FIL.generated
    assert after.stage_a.situation == s.stage_a.situation
    assert after.history[-1].change.startswith("sheet pull: naturalness fix")
    assert cli.main([*PULL, "--tab", "review"]) == 0  # nothing new
    assert "0 seeds changed" in capsys.readouterr().out


def test_a_regenerated_row_takes_the_new_text(fake):
    seeds = load_seeds("v0")
    sh.push_review(fake, seeds)
    edit(fake, "review", seeds[0].seed_id, fil_text="an old edit")
    seeds[0].questions.FIL.text = seeds[0].questions.FIL.generated = "Bagong tanong ito?"
    sh.push_review(fake, seeds)
    row = next(r for r in rows(fake, "review") if r["seed_id"] == seeds[0].seed_id)
    assert row["fil_text"] == "Bagong tanong ito?"


def test_bad_cells_and_headers_are_refused(fake, capsys):
    sh.push_review(fake, load_seeds("v0"))
    sid = load_seeds("v0")[1].seed_id
    edit(fake, "review", sid, naturalness="maybe")
    before = Path("data/questions_v0.jsonl").read_bytes()
    assert cli.main([*PULL, "--tab", "review"]) == 1
    assert "is not pass, fix or reject; nothing written" in capsys.readouterr().err
    assert Path("data/questions_v0.jsonl").read_bytes() == before
    fake.data["review"][0][0] = "id"
    assert cli.main([*PULL, "--tab", "review"]) == 1
    assert "header row" in capsys.readouterr().err


# The blind rating tabs ------------------------------------------------------------------


def test_rate_tabs_are_blind_balanced_and_shuffled(fake, capsys):
    assert cli.main([*PUSH, *RATE]) == 0
    out = capsys.readouterr().out
    assert "55 of 55 seeds are PASS" in out and "changed: rate_CN, rate_LC, rate_EE" in out
    seeds = {s.seed_id: s for s in load_seeds("v0")}
    seen = Counter()
    for r in RATERS:
        data = fake.read(f"rate_{r}")
        assert data[0] == sh.RATE_COLUMNS  # no writer, level, band, book, persona, situation
        ids = [row[0] for row in data[1:]]
        assert ids != sorted(ids)
        seen.update(ids)
        per_writer = Counter(seeds[i].spec.writer for i in ids)
        assert 36 <= len(ids) <= 38 and max(per_writer.values()) - min(per_writer.values()) <= 1
    assert set(seen.values()) == {2} and len(seen) == 55
    orders = [[row[0] for row in fake.read(f"rate_{r}")[1:]] for r in RATERS]
    assert orders[0][:5] != orders[1][:5]
    writes = fake.writes
    assert cli.main([*PUSH, *RATE]) == 0 and fake.writes == writes


def fill(client, rater, seed_id, en="pass", fil="pass", eq="yes", minutes="2"):
    edit(
        client,
        f"rate_{rater}",
        seed_id,
        naturalness_en=en,
        naturalness_fil=fil,
        equivalent=eq,
        minutes=minutes,
    )


def test_ratings_settle_and_a_disagreement_goes_to_the_third_member(fake, capsys):
    seeds = load_seeds("v0")
    sh.push_rate(fake, seeds, RATERS)
    pair = sh.assignment(seeds, RATERS)
    for s in seeds:
        a, b = pair[s.seed_id]
        fill(fake, a, s.seed_id)
        fill(fake, b, s.seed_id)
    first = seeds[0].seed_id
    a, b = pair[first]
    third = next(r for r in RATERS if r not in (a, b))
    fill(fake, b, first, fil="reject", eq="no")
    capsys.readouterr()
    assert cli.main([*PULL, *RATE]) == 0
    out = capsys.readouterr().out
    assert "55 seeds changed" in out and "waiting for ratings: 0" in out
    assert f"need a settling vote: 1 ({first})" in out
    s = load_seeds("v0")[0]
    assert [r.rater for r in s.review.ratings] == [x for x in RATERS if x in (a, b)]
    assert s.review.naturalness is None and s.review.equivalent is None
    # The next push adds the seed at the end of the third member's tab only.
    before = [row[0] for row in fake.read(f"rate_{third}")[1:]]
    assert cli.main([*PUSH, *RATE]) == 0
    assert f"changed: rate_{third}" in capsys.readouterr().out
    assert [row[0] for row in fake.read(f"rate_{third}")[1:]] == [*before, first]
    fill(fake, third, first, fil="reject", eq="no")
    assert cli.main([*PULL, *RATE]) == 0
    assert "need a settling vote: 0" in capsys.readouterr().out
    s = load_seeds("v0")[0]
    assert (s.review.naturalness, s.review.equivalent) == ("reject", False)
    assert s.review.reviewer == f"{a}+{b}+{third}"
    others = [x for x in load_seeds("v0")[1:]]
    assert all(x.review.naturalness == "pass" and x.review.equivalent for x in others)
    # Now every seed is settled, so the writer report gives a decision.
    capsys.readouterr()
    assert cli.main(["questions", "report", "--version", "v0"]) == 0
    out = capsys.readouterr().out
    bars = {w: report.writer_bars(load_seeds("v0"), w) for w in ("glm-5.2", "minimax-m3")}
    assert all(b.n_rated == b.n_seeds for b in bars.values())
    assert "Not decided yet" not in out


def test_half_filled_ratings_wait(fake, capsys):
    seeds = load_seeds("v0")
    sh.push_rate(fake, seeds, RATERS)
    a, _ = sh.assignment(seeds, RATERS)[seeds[0].seed_id]
    fill(fake, a, seeds[0].seed_id, eq="")
    assert cli.main([*PULL, *RATE]) == 0
    assert "waiting for ratings: 55" in capsys.readouterr().out
    s = load_seeds("v0")[0]
    assert s.review.ratings[0].equivalent is None and s.review.ratings[0].minutes == 2.0


@pytest.mark.parametrize(
    "cells, msg",
    [
        ({"equivalent": "maybe"}, "is not yes or no"),
        ({"minutes": "two"}, "is not a number"),
        ({"minutes": "-1"}, "cannot be negative"),
    ],
)
def test_bad_rating_cells(fake, capsys, cells, msg):
    seeds = load_seeds("v0")
    sh.push_rate(fake, seeds, RATERS)
    a, _ = sh.assignment(seeds, RATERS)[seeds[0].seed_id]
    edit(fake, f"rate_{a}", seeds[0].seed_id, naturalness_en="pass", **cells)
    assert cli.main([*PULL, *RATE]) == 1
    assert msg in capsys.readouterr().err


def test_minutes_accept_a_decimal_comma(fake):
    seeds = load_seeds("v0")
    sh.push_rate(fake, seeds, RATERS)
    a, _ = sh.assignment(seeds, RATERS)[seeds[0].seed_id]
    fill(fake, a, seeds[0].seed_id, minutes="1,5")
    sh.pull_rate(fake, seeds, RATERS)
    assert seeds[0].review.ratings[0].minutes == 1.5


def test_unknown_seed_in_a_tab(fake, capsys):
    sh.push_rate(fake, load_seeds("v0"), RATERS)
    fake.data["rate_CN"].append(["S9999", "", "", "pass", "", "", "", ""])
    assert cli.main([*PULL, *RATE]) == 1
    assert "no such seed" in capsys.readouterr().err


def test_only_pass_seeds_are_rated(fake):
    seeds = load_seeds("v0")
    seeds[0].checks.status = "REGENERATE"
    members = sh.rate_members(seeds, RATERS)
    assert all(seeds[0].seed_id not in ids for ids in members.values())


def test_option_errors(fake, capsys):
    assert cli.main([*PUSH, "--tab", "rate"]) == 1
    assert "needs --raters" in capsys.readouterr().err
    assert cli.main([*PUSH, "--tab", "rate", "--raters", "CN,LC"]) == 1
    assert "three different initials" in capsys.readouterr().err
    assert cli.main([*PULL, "--tab", "grading"]) == 1
    assert "not implemented yet" in capsys.readouterr().err
    assert cli.main([*PUSH, "--dry-run"]) == 0 and cli.main([*PULL, "--dry-run"]) == 0


# Prompt set v2: the brief's two columns, only in a v2 version ------------------------------


def _seed(prompts, ask=None, facts=()):
    from lexroute.schemas import AnswerPoint, Seed, SeedSpec, StageA

    s = Seed(
        seed_id="S0056",
        spec=SeedSpec(
            writer="glm-5.2",
            level="L1",
            source_units=["CC-9101"],
            persona="tenant",
            question_type="permission",
            fil_band_target="low",
        ),
        stage_a=StageA(
            situation="FAKE situation.",
            legal_issue="FAKE issue.",
            answer_points=[AnswerPoint(point="FAKE", source="CC-9101")],
            ask=ask,
            key_facts=list(facts),
        ),
    )
    s.provenance.prompts = prompts
    return s


def test_v2_columns_hold_the_brief_and_v1_columns_are_unchanged():
    v2 = _seed("v2", "FAKE: can he?", ["FAKE fact one", "FAKE fact two"])
    client = sh.FakeSheet()
    assert sh.push_questions(client, [v2])
    head, row = client.read("questions")
    assert head == sh.COLUMNS_V2 and head.index("ask") == head.index("situation") + 1
    got = dict(zip(head, row, strict=True))
    assert got["ask"] == "FAKE: can he?" and got["key_facts"] == "FAKE fact one; FAKE fact two"
    assert sh.columns_for([_seed("v1")]) == sh.COLUMNS and "ask" not in sh.COLUMNS
    # The review tab round-trips with the v2 header.
    assert sh.push_review(client, [v2]) and not sh.pull_review(client, [v2]).changed


# Opening the sheet: gspread's errors become one plain line (RS-07) ------------------------


class _FakeGspread:
    """Stands in for the gspread module: `service_account(...).open_by_key(...)` raises."""

    class exceptions:
        class APIError(Exception):
            pass

        class SpreadsheetNotFound(Exception):
            pass

    def __init__(self, error):
        self.error = error

    def service_account(self, filename):
        if isinstance(self.error, FileNotFoundError):
            raise self.error
        outer = self

        class _Client:
            def open_by_key(self, key):
                if outer.error is None:
                    return f"book {key}"
                raise outer.error

        return _Client()


@pytest.mark.parametrize(
    "error, says",
    [
        (FileNotFoundError("nope"), "the key file C:/keys/k.json was not found"),
        (_FakeGspread.exceptions.SpreadsheetNotFound(), "no sheet with ID 'ABC' that the service"),
        (PermissionError(), "the service account may not open sheet 'ABC'"),
        (_FakeGspread.exceptions.APIError("quota"), "Google Sheets refused the request: quota"),
    ],
)
def test_opening_the_sheet_explains_what_to_check(error, says):
    with pytest.raises(sh.SheetError, match=says) as e:
        sh.open_book(_FakeGspread(error), "C:/keys/k.json", "ABC")
    if not isinstance(error, (FileNotFoundError, _FakeGspread.exceptions.APIError)):
        assert "client_email" in str(e.value)
    assert sh.open_book(_FakeGspread(None), "k.json", "ABC") == "book ABC"


# Wrong sheet, and a tab that lost its ratings (RS-07 / RS-08 for v0d, 2026-11-13) ----------


def _rate_and_pull(fake):
    seeds = load_seeds("v0")
    sh.push_rate(fake, seeds, RATERS)
    pair = sh.assignment(seeds, RATERS)
    for s in seeds:
        a, b = pair[s.seed_id]
        fill(fake, a, s.seed_id, minutes="1.5")
        fill(fake, b, s.seed_id, minutes="2")
    first = seeds[0].seed_id
    fill(fake, pair[first][1], first, fil="reject", eq="no")
    assert cli.main([*PULL, *RATE]) == 0
    return first, pair


def test_a_rate_tab_that_lost_its_ratings_gets_them_back_from_the_seed_file(fake, capsys):
    first, pair = _rate_and_pull(fake)
    rated = {t: {r[0]: r for r in fake.read(t)[1:]} for t in ("rate_CN", "rate_LC", "rate_EE")}
    # What happened on 2026-11-13: the tabs were rewritten with blank rows in a new order.
    for t in rated:
        head, *rows = fake.read(t)
        fake.data[t] = [head] + [r[:3] + [""] * 5 for r in reversed(rows)]
    capsys.readouterr()
    assert cli.main([*PUSH, *RATE]) == 0
    third = next(r for r in RATERS if r not in pair[first])
    for t, before in rated.items():
        after = {r[0]: r for r in fake.read(t)[1:]}
        for sid, row in before.items():
            assert after[sid] == row, (t, sid)  # every first-round rating is back
    # The settling row is added, blank, for the third member only.
    assert fake.read(f"rate_{third}")[-1][0] == first
    assert fake.read(f"rate_{third}")[-1][3:] == [""] * 5
    # Pushing again changes nothing, and a pull still settles as before.
    assert cli.main([*PUSH, *RATE]) == 0
    assert "changed: nothing" in capsys.readouterr().out


def test_a_push_refuses_a_sheet_holding_another_versions_seeds(fake, capsys):
    seeds = load_seeds("v0")
    for tab in ("questions", "rate_LC"):
        client = sh.FakeSheet()
        client.data[tab] = [["seed_id", "x"], ["S9001", "y"], ["S9002", "z"]]
        writes = client.writes
        with pytest.raises(sh.SheetError, match=rf"tab {tab} holds 2 seeds that aren't in"):
            if tab == "questions":
                sh.push_questions(client, seeds)
            else:
                sh.push_rate(client, seeds, RATERS)
        assert client.writes == writes  # nothing written, not even the other rate tabs
    capsys.readouterr()
    fake.data["review"] = [sh.COLUMNS, ["S9001"] + [""] * (len(sh.COLUMNS) - 1)]
    assert cli.main([*PUSH, "--tab", "review"]) == 1
    err = capsys.readouterr().err
    assert "may point to another version's sheet; nothing written" in err
