"""Progress on screen (Build specs: Tooling, Screen output). Times are hand-computed."""

import io

import pytest
from rich.console import Console

from lexroute.progress import PLAIN_ENV, Progress, time_left, took


class Clock:
    """A fake clock: each read returns the next value."""

    def __init__(self, *times):
        self.times = list(times)

    def __call__(self):
        return self.times.pop(0)


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (0, "under a minute left"),
        (59.4, "under a minute left"),
        (60, "about 1 min left"),
        (89, "about 1 min left"),  # 1.48 min rounds to 1
        (91, "about 2 min left"),
        (540, "about 9 min left"),
        (3600, "about 1 h 0 min left"),
        (5100, "about 1 h 25 min left"),
    ],
)
def test_time_left(seconds, text):
    assert time_left(seconds) == text


@pytest.mark.parametrize(
    ("seconds", "text"), [(0.4, "0 s"), (21.2, "21 s"), (59.6, "1 min 00 s"), (185, "3 min 05 s")]
)
def test_took(seconds, text):
    assert took(seconds) == text


def test_plain_lines_with_the_estimate(capsys):
    # Three items: 20 s and 40 s finished, so the mean is 30 s; one left -> 30 s -> under a
    # minute; after the second, one left at mean (20 + 40) / 2 = 30 s.
    # Clock reads: start 0, done 20, start 20, failed 60, start 60, done 160.
    with Progress(3, fancy=False, clock=Clock(0, 20, 20, 60, 60, 160)) as bar:
        bar.start("S0001 (glm-5.2)")
        bar.done("saved")
        bar.start("S0002 (glm-5.2)")
        bar.failed("invalid JSON")
        bar.start("S0003 (glm-5.2)", "checking")
        bar.done()
    assert capsys.readouterr().out.splitlines() == [
        "[1/3] S0001 (glm-5.2) working ...",
        # 20 s done, 2 left at 20 s each = 40 s
        "[1/3] S0001 (glm-5.2) done in 20 s; saved; under a minute left",
        "[2/3] S0002 (glm-5.2) working ...",
        # mean (20 + 40) / 2 = 30 s, 1 left = 30 s
        "[2/3] S0002 (glm-5.2) FAILED in 40 s: invalid JSON; under a minute left",
        "[3/3] S0003 (glm-5.2) checking ...",
        "[3/3] S0003 (glm-5.2) done in 1 min 40 s",
    ]


def test_estimate_in_minutes(capsys):
    # 2 of 26 done in 30 s and 60 s: mean 45 s x 24 left = 1,080 s = 18 min.
    bar = Progress(26, fancy=False, clock=Clock(0, 30, 30, 90))
    bar.start("a")
    bar.done()
    bar.start("b")
    bar.done()
    assert bar.eta() == "about 18 min left"
    assert (
        capsys.readouterr().out.splitlines()[-1] == "[2/26] b done in 1 min 00 s; about 18 min left"
    )


def test_a_stopped_item_has_no_estimate_and_does_not_count(capsys):
    bar = Progress(5, fancy=False, clock=Clock(0, 7))
    bar.start("S0001 (glm-5.2)")
    bar.stopped()
    assert bar.finished == [] and bar.eta() == ""
    assert capsys.readouterr().out.splitlines()[-1] == "[1/5] S0001 (glm-5.2) stopped after 7 s"


class Tty(io.StringIO):
    def isatty(self):
        return True


def test_plain_when_not_a_terminal_or_when_asked(monkeypatch):
    monkeypatch.delenv(PLAIN_ENV)  # set for every test by conftest
    monkeypatch.setenv("FORCE_COLOR", "1")
    # FORCE_COLOR alone (as a Colab pipe may carry) is not a terminal.
    assert Progress(1, console=Console(file=io.StringIO())).fancy is False
    term = Console(file=Tty(), force_terminal=True)
    assert Progress(1, console=term).fancy is True
    monkeypatch.setenv(PLAIN_ENV, "1")
    assert Progress(1, console=term).fancy is False


def test_fancy_lines_keep_a_tick_or_cross_per_item():
    out = io.StringIO()
    term = Console(file=out, force_terminal=True, width=110, color_system=None)
    with Progress(2, console=term, fancy=True, clock=Clock(0, 21, 21, 79)) as bar:
        bar.start("S0003 (glm-5.2)")
        bar.done("saved")
        bar.start("S0007 (glm-5.2)")
        bar.failed("the situation uses banned terms: lessee [FAKE]")
    text = out.getvalue()
    assert " ✓ S0003 (glm-5.2)  21 s  saved" in text
    # Square brackets in a note are printed as they are, not read as styling.
    assert " ✗ S0007 (glm-5.2)  58 s  the situation uses banned terms: lessee [FAKE]" in text
