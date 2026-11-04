"""The conftest safety net itself: tests cannot reach the network or the repo's data/."""

import socket
import urllib.request
from pathlib import Path

import pytest

from lexroute.scrape.cache import UrllibClient

REPO = Path(__file__).resolve().parents[2]


def test_sockets_blocked():
    with pytest.raises(RuntimeError, match="network access is blocked"):
        socket.create_connection(("example.invalid", 443))


def test_urllib_blocked():
    with pytest.raises(Exception, match="blocked"):
        urllib.request.urlopen("https://example.invalid/", timeout=1)


def test_live_client_blocked():
    with pytest.raises(Exception, match="blocked"):
        UrllibClient(timeout=1).get("https://example.invalid/", {})


def test_working_directory_is_not_the_repo():
    assert Path.cwd().resolve() != REPO
    assert not str(Path.cwd().resolve()).startswith(str(REPO))
