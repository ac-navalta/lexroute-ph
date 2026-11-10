"""Progress on screen for long commands (Build specs: Tooling, Screen output).

One `Progress` per loop over items (seeds, decisions). On a live terminal it draws a `rich`
bar: a line with a green tick or red cross for each finished item, and a moving line for the
current one with the count, the time so far and an estimate of the time left. Colab's
`!lexroute` counts as a live terminal and shows the bar (seen 2026-11-10). Anywhere else (a log
file, the tests), or with `LEXROUTE_PLAIN=1`, it prints two plain lines per item instead:

    [7/26] S0008 (glm-5.2) working ...
    [7/26] S0008 (glm-5.2) done in 21 s; saved; about 9 min left

It only writes to the screen: no data file, log or fingerprint depends on it.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.progress import Progress as RichProgress
from rich.text import Text

PLAIN_ENV = "LEXROUTE_PLAIN"


def time_left(seconds: float) -> str:
    """'under a minute left', 'about 9 min left', 'about 1 h 25 min left'."""
    if seconds < 60:
        return "under a minute left"
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"about {minutes} min left"
    return f"about {minutes // 60} h {minutes % 60} min left"


def took(seconds: float) -> str:
    """'21 s', '3 min 05 s'."""
    s = round(seconds)
    return f"{s} s" if s < 60 else f"{s // 60} min {s % 60:02d} s"


class Progress:
    """Count items through a loop; see the module docstring.

    Use as a context manager: `start(label, doing)` before an item, then exactly one of
    `done(note)`, `failed(note)` or `stopped(note)`.
    """

    def __init__(
        self,
        total: int,
        *,
        console: Console | None = None,
        fancy: bool | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.total = total
        self.console = console or Console(highlight=False)
        if fancy is None:
            isatty = getattr(self.console.file, "isatty", lambda: False)
            fancy = self.console.is_terminal and isatty() and os.environ.get(PLAIN_ENV) != "1"
        self.fancy = fancy
        self.clock = clock
        self.n = 0
        self.finished: list[float] = []
        self._label = ""
        self._start = 0.0
        self._bar: RichProgress | None = None
        self._task = None

    # -- the estimate -------------------------------------------------------------------------

    def eta(self) -> str:
        """The mean time of the items finished so far × the items still to do."""
        left = self.total - len(self.finished)
        if not self.finished or left <= 0:
            return ""
        return time_left(sum(self.finished) / len(self.finished) * left)

    # -- the loop -----------------------------------------------------------------------------

    def __enter__(self) -> Progress:
        if self.fancy:
            self._bar = RichProgress(
                SpinnerColumn(style="cyan"),
                TextColumn("{task.fields[current]}", markup=False),
                BarColumn(bar_width=28, complete_style="green", finished_style="green"),
                MofNCompleteColumn(),
                TaskProgressColumn(),
                TextColumn("•"),
                TimeElapsedColumn(),
                TextColumn("•"),
                TextColumn("[dim]{task.fields[eta]}"),
                console=self.console,
                transient=True,  # the moving line goes; the per-item lines stay
            )
            self._bar.__enter__()
            self._task = self._bar.add_task("", total=self.total, current="", eta="")
        return self

    def __exit__(self, *exc) -> None:
        if self._bar is not None:
            self._bar.__exit__(*exc)
            self._bar = None

    def _tag(self) -> str:
        return f"[{self.n}/{self.total}] {self._label}"

    def start(self, label: str, doing: str = "working") -> None:
        self.n += 1
        self._label = label
        self._start = self.clock()
        if self._bar is not None:
            self._bar.update(self._task, current=f"{label}  {doing}…", eta=self.eta())
        else:
            print(f"{self._tag()} {doing} ...", flush=True)

    def _end(self, mark: str, style: str, word: str, note: str, count: bool) -> None:
        secs = self.clock() - self._start
        if count:
            self.finished.append(secs)
        if self._bar is not None:
            line = Text.assemble(
                (f" {mark} ", style),
                (self._label, "bold"),
                (f"  {took(secs)}", "dim"),
                (f"  {note}" if note else "", "red" if style == "red" else ""),
            )
            self._bar.console.print(line)
            if count:
                self._bar.update(self._task, advance=1, eta=self.eta())
            return
        eta = self.eta() if count else ""
        sep = ": " if word != "done" else "; "
        print(
            f"{self._tag()} {word} {'after' if word == 'stopped' else 'in'} {took(secs)}"
            + (f"{sep}{note}" if note else "")
            + (f"; {eta}" if eta else ""),
            flush=True,
        )

    def done(self, note: str = "") -> None:
        self._end("✓", "green", "done", note, count=True)

    def failed(self, note: str) -> None:
        self._end("✗", "red", "FAILED", note, count=True)

    def stopped(self, note: str = "") -> None:
        self._end("■", "yellow", "stopped", note, count=False)
