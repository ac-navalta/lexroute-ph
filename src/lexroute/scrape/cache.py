"""Polite, cached page fetching shared by every scraper (ETHICS.md; P1.1, P1.3).

* **Robots first.** Each host's robots.txt is read once per Fetcher before any
  other request. Disallowed URLs are skipped and logged as `skipped_robots`.
  A missing robots.txt (404 and other 4xx) allows everything. A 401 or 403
  disallows everything (as the standard library's parser does). An unreachable
  one (5xx or a network error, after one retry) disallows everything for that
  host, to stay on the safe side.
* **Rate limit.** One request at a time, at least `min_interval` seconds apart
  per host; a longer robots.txt Crawl-delay wins.
* **Cache.** Every page is saved raw under the cache root, mirroring the URL
  path, and is never fetched twice or overwritten. It is written to a `.part`
  file and then moved into place, so a stopped crawl never leaves half a page
  in the cache. A cache hit reports the time the page was saved (the file's
  modification time) as `fetched_at`. A copy made with a tool that resets file
  times would change that, so archives of `data/raw/` are made with tar, which
  keeps them; the scrape log and `sources.csv` hold the first fetch time of
  every page a version uses.
* **Retry once, transient failures only.** A network error (including a
  response cut off mid-transfer, http.client.IncompleteRead), HTTP 429 or 5xx is
  retried once after `backoff` seconds (or the server's Retry-After). Any other
  answer (404, 410, ...) is final and is not requested again.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import http.client
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol
from urllib.parse import quote, urlsplit
from urllib.robotparser import RobotFileParser

from lexroute.io import sha256_bytes
from lexroute.registry import now_iso

USER_AGENT = "LexRoute-PH thesis research scraper"
MIN_INTERVAL = 5.0
BACKOFF = 30.0
MAX_ATTEMPTS = 2  # the first try plus one retry

Status = Literal["ok", "failed", "skipped_robots"]


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes
    headers: dict[str, str]


class HttpClient(Protocol):
    def get(self, url: str, headers: dict[str, str]) -> Response: ...


class UrllibClient:
    """The live client. Honours HTTPS_PROXY. Only used when a person starts a scrape."""

    def __init__(self, timeout: float = 60.0) -> None:
        self.timeout = timeout

    def get(self, url: str, headers: dict[str, str]) -> Response:  # pragma: no cover - network
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return Response(r.status, r.read(), dict(r.headers))
        except urllib.error.HTTPError as e:
            return Response(e.code, e.read() or b"", dict(e.headers or {}))


@dataclass(frozen=True)
class FetchResult:
    url: str
    status: Status
    http_code: int | None
    attempts: int
    fetched_at: str
    raw_path: str | None
    sha256: str | None
    from_cache: bool

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def _saved_at(path: Path) -> str:
    t = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.UTC)
    return t.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _transient(resp: Response | None) -> bool:
    """Worth one retry: a network error, 429 or 5xx. Other answers are final."""
    return resp is None or resp.status == 429 or resp.status >= 500


def cache_path(root: Path, url: str) -> Path:
    """Mirror the URL under root: https://host/a/b.html -> root/host/a/b.html.

    A path ending in "/" becomes index.html; a query string adds a short hash.
    """
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"not an http(s) URL: {url}")
    path = parts.path or "/"
    if path.endswith("/"):
        path += "index.html"
    segments = [
        quote(s, safe="-_.~") for s in path.strip("/").split("/") if s not in ("", ".", "..")
    ]
    p = root / parts.netloc.lower() / Path(*segments)
    if parts.query:
        digest = hashlib.sha256(parts.query.encode()).hexdigest()[:12]
        p = p.with_name(f"{p.stem}__{digest}{p.suffix}")
    return p


class Fetcher:
    def __init__(
        self,
        cache_root: str | Path,
        client: HttpClient | None = None,
        user_agent: str = USER_AGENT,
        min_interval: float = MIN_INTERVAL,
        backoff: float = BACKOFF,
        clock: Callable[[], float] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.root = Path(cache_root)
        self.client = client or UrllibClient()
        self.user_agent = user_agent
        self.min_interval = min_interval
        self.backoff = backoff
        self.clock = clock or time.monotonic
        self.sleep = sleep or time.sleep
        self._robots: dict[str, RobotFileParser | None] = {}  # None = disallow all
        self._last: dict[str, float] = {}
        self.requests = 0

    # -- politeness ---------------------------------------------------------

    def _headers(self) -> dict[str, str]:
        return {"User-Agent": self.user_agent}

    def _wait_turn(self, host: str) -> None:
        interval = self.min_interval
        rp = self._robots.get(host)
        if rp is not None:
            delay = rp.crawl_delay(self.user_agent)
            if delay is not None:
                interval = max(interval, float(delay))
        last = self._last.get(host)
        if last is not None:
            wait = interval - (self.clock() - last)
            if wait > 0:
                self.sleep(wait)
        self._last[host] = self.clock()

    def _request(self, host: str, url: str) -> Response | None:
        self._wait_turn(host)
        self.requests += 1
        try:
            return self.client.get(url, self._headers())
        except (OSError, http.client.HTTPException):  # also a body cut off mid-transfer
            return None

    def robots(self, url: str) -> RobotFileParser | None:
        parts = urlsplit(url)
        host = parts.netloc.lower()
        if host not in self._robots:
            url = f"{parts.scheme}://{parts.netloc}/robots.txt"
            resp = self._request(host, url)
            if _transient(resp):
                self.sleep(_retry_after(resp, self.backoff))
                resp = self._request(host, url)
            if resp is None or resp.status >= 500 or resp.status in (401, 403, 429):
                self._robots[host] = None  # unreachable or refused: disallow all
            else:
                rp = RobotFileParser()
                if 400 <= resp.status < 500:
                    rp.parse([])  # no robots.txt: everything allowed
                else:
                    rp.parse(resp.body.decode("utf-8", errors="replace").splitlines())
                self._robots[host] = rp
        return self._robots[host]

    def allowed(self, url: str) -> bool:
        rp = self.robots(url)
        return rp is not None and rp.can_fetch(self.user_agent, url)

    # -- fetching -----------------------------------------------------------

    def fetch(self, url: str, root: str | Path | None = None) -> FetchResult:
        """Fetch through the cache under `root` (default: the Fetcher's cache root).
        Robots, rate limit and retries are the same whichever root is used."""
        path = cache_path(Path(root) if root is not None else self.root, url)
        if path.exists():
            digest = sha256_bytes(path.read_bytes())
            return FetchResult(url, "ok", 200, 0, _saved_at(path), str(path), digest, True)
        if not self.allowed(url):
            return FetchResult(url, "skipped_robots", None, 0, now_iso(), None, None, False)

        host = urlsplit(url).netloc.lower()
        code: int | None = None
        attempt = 0
        while attempt < MAX_ATTEMPTS:
            attempt += 1
            resp = self._request(host, url)
            code = resp.status if resp is not None else None
            if resp is not None and resp.status == 200:
                path.parent.mkdir(parents=True, exist_ok=True)
                # Written whole or not at all: to a `.part` file first, then moved into
                # place. A stop in mid-write used to leave a cut-off page that the cache
                # then trusted for good. Add-only still holds: `fetch` returns a cached
                # page before it ever gets here, so this never replaces one.
                part = path.with_name(path.name + ".part")
                part.write_bytes(resp.body)
                part.replace(path)
                digest = sha256_bytes(resp.body)
                return FetchResult(url, "ok", 200, attempt, now_iso(), str(path), digest, False)
            if not _transient(resp):
                break  # 404, 410, ...: final, never requested again
            if attempt < MAX_ATTEMPTS:
                self.sleep(_retry_after(resp, self.backoff))
        return FetchResult(url, "failed", code, attempt, now_iso(), None, None, False)


def _retry_after(resp: Response | None, default: float) -> float:
    if resp is None:
        return default
    value = {k.lower(): v for k, v in resp.headers.items()}.get("retry-after")
    try:
        return max(float(value), 0.0) if value is not None else default
    except ValueError:
        return default
