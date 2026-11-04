"""Safety net for every test (CLAUDE.md hard rules 1 and 2).

* **No network.** Opening any socket fails unless the test is marked `network`
  (CI skips those). This stops a test from ever starting a live scrape.
* **No writes into the repo's data/.** Every test runs with its own temporary
  directory as the working directory, so commands that default to `data/`,
  `runs/` or `index/` write there instead.
"""

import socket

import pytest


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def _no_network(request, monkeypatch):
    if request.node.get_closest_marker("network"):
        return

    def refuse(*args, **kwargs):
        raise NetworkBlocked("network access is blocked in tests (mark the test `network`)")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture(autouse=True)
def _isolated_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
