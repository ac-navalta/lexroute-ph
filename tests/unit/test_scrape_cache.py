"""Offline tests for the polite fetcher: robots, rate limit, cache, retry. No network."""

import pytest

from lexroute.scrape.cache import Fetcher, Response, cache_path

HOST = "https://example.invalid"


class FakeClient:
    """Serves canned responses per URL; a list is consumed in order (last one repeats)."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, headers):
        self.calls.append((url, headers))
        r = self.routes.get(url, Response(404, b"", {}))
        if isinstance(r, list):
            r = r.pop(0) if len(r) > 1 else r[0]
        if isinstance(r, Exception):
            raise r
        return r


class FakeTime:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s


ROBOTS = Response(200, b"User-agent: *\nDisallow: /private/\n", {})


def make(tmp_path, routes, **kw):
    t = FakeTime()
    client = FakeClient({f"{HOST}/robots.txt": ROBOTS, **routes})
    f = Fetcher(tmp_path / "raw", client=client, clock=t.clock, sleep=t.sleep, **kw)
    return f, client, t


def page(body=b"<html>FAKE</html>"):
    return Response(200, body, {})


def test_cache_path_mirrors_url(tmp_path):
    root = tmp_path
    assert cache_path(root, "https://WWW.Example.invalid/a/b.html") == (
        root / "www.example.invalid" / "a" / "b.html"
    )
    assert cache_path(root, "https://example.invalid/dir/") == (
        root / "example.invalid" / "dir" / "index.html"
    )
    q = cache_path(root, "https://example.invalid/s.php?id=1")
    assert q.parent == root / "example.invalid" and q.name.startswith("s__")
    assert q != cache_path(root, "https://example.invalid/s.php?id=2")
    # No escaping the cache root.
    assert ".." not in cache_path(root, "https://example.invalid/../../etc/x").parts
    with pytest.raises(ValueError):
        cache_path(root, "ftp://example.invalid/x")


def test_robots_read_first_and_disallowed_url_skipped(tmp_path):
    f, client, _ = make(tmp_path, {f"{HOST}/private/x.html": page()})
    r = f.fetch(f"{HOST}/private/x.html")
    assert r.status == "skipped_robots" and r.raw_path is None
    assert [u for u, _ in client.calls] == [f"{HOST}/robots.txt"]  # page never requested


def test_fetch_saves_raw_and_second_fetch_hits_cache(tmp_path):
    body = b"<html>FAKE page</html>"
    f, client, _ = make(tmp_path, {f"{HOST}/a.html": page(body)})
    first = f.fetch(f"{HOST}/a.html")
    assert first.ok and not first.from_cache and first.attempts == 1
    assert open(first.raw_path, "rb").read() == body
    n = len(client.calls)
    second = f.fetch(f"{HOST}/a.html")
    assert second.from_cache and second.sha256 == first.sha256 and second.attempts == 0
    assert len(client.calls) == n  # no new request


def test_cache_hit_reports_when_the_page_was_saved(tmp_path):
    import os

    f, _, _ = make(tmp_path, {f"{HOST}/a.html": page()})
    first = f.fetch(f"{HOST}/a.html")
    saved = 1_762_192_620  # 2025-11-03T17:57:00Z
    os.utime(first.raw_path, (saved, saved))
    assert f.fetch(f"{HOST}/a.html").fetched_at == "2025-11-03T17:57:00Z"


def test_user_agent_sent(tmp_path):
    f, client, _ = make(tmp_path, {f"{HOST}/a.html": page()})
    f.fetch(f"{HOST}/a.html")
    assert all(h["User-Agent"] == "LexRoute-PH thesis research scraper" for _, h in client.calls)


def test_rate_limit_spaces_requests_per_host(tmp_path):
    f, _, t = make(tmp_path, {f"{HOST}/a.html": page(), f"{HOST}/b.html": page()})
    f.fetch(f"{HOST}/a.html")  # robots.txt at t=0, then a.html must wait 5 s
    f.fetch(f"{HOST}/b.html")  # another 5 s
    assert t.sleeps == [5.0, 5.0]


def test_longer_crawl_delay_wins(tmp_path):
    robots = Response(200, b"User-agent: *\nCrawl-delay: 12\n", {})
    f, _, t = make(tmp_path, {f"{HOST}/robots.txt": robots, f"{HOST}/a.html": page()})
    f.fetch(f"{HOST}/a.html")
    assert t.sleeps == [12.0]


def test_retry_once_after_server_error(tmp_path):
    routes = {f"{HOST}/a.html": [Response(503, b"", {"Retry-After": "7"}), page()]}
    f, _, t = make(tmp_path, routes, backoff=30)
    r = f.fetch(f"{HOST}/a.html")
    assert r.ok and r.attempts == 2
    assert 7.0 in t.sleeps  # honoured Retry-After


def test_two_failures_logged_as_failed(tmp_path):
    routes = {f"{HOST}/a.html": [Response(500, b"", {"Retry-After": "soon"})]}
    f, _, t = make(tmp_path, routes, backoff=30)
    r = f.fetch(f"{HOST}/a.html")
    assert (r.status, r.http_code, r.attempts, r.raw_path) == ("failed", 500, 2, None)
    assert 30 in t.sleeps  # unparseable Retry-After -> default backoff


@pytest.mark.parametrize("code", [404, 410, 403])
def test_final_answers_are_not_retried(tmp_path, code):
    f, client, t = make(tmp_path, {f"{HOST}/gone.html": Response(code, b"", {})})
    r = f.fetch(f"{HOST}/gone.html")
    assert (r.status, r.http_code, r.attempts) == ("failed", code, 1)
    assert sum(u.endswith("gone.html") for u, _ in client.calls) == 1
    assert t.sleeps == [5.0]  # only the rate-limit wait after robots.txt; no backoff


def test_network_error_counts_as_failure(tmp_path):
    f, _, t = make(tmp_path, {f"{HOST}/a.html": [OSError("reset")]}, backoff=30)
    r = f.fetch(f"{HOST}/a.html")
    assert r.status == "failed" and r.http_code is None and r.attempts == 2
    assert 30 in t.sleeps  # a network error is transient: backoff, then one retry


def test_a_cut_off_response_is_retried_like_a_network_error(tmp_path):
    # Code review: IncompleteRead is an HTTPException, not an OSError, and aborted the crawl.
    import http.client

    cut = http.client.IncompleteRead(b"<html>", 1000)
    f, _, _ = make(tmp_path, {f"{HOST}/a.html": [cut, page()]})
    r = f.fetch(f"{HOST}/a.html")
    assert r.ok and r.attempts == 2
    f, _, _ = make(tmp_path / "2", {f"{HOST}/a.html": [cut]})
    r = f.fetch(f"{HOST}/a.html")
    assert r.status == "failed" and r.http_code is None and r.attempts == 2


def test_missing_robots_allows_everything(tmp_path):
    f, _, _ = make(
        tmp_path, {f"{HOST}/robots.txt": Response(404, b"", {}), f"{HOST}/a.html": page()}
    )
    assert f.fetch(f"{HOST}/a.html").ok


@pytest.mark.parametrize("robots", [Response(503, b"", {}), OSError("down")])
def test_unreachable_robots_disallows_host(tmp_path, robots):
    f, client, _ = make(tmp_path, {f"{HOST}/robots.txt": robots, f"{HOST}/a.html": page()})
    assert f.fetch(f"{HOST}/a.html").status == "skipped_robots"
    assert [u for u, _ in client.calls] == [f"{HOST}/robots.txt"] * 2  # one retry, no page


@pytest.mark.parametrize("code", [401, 403])
def test_refused_robots_disallows_host(tmp_path, code):
    routes = {f"{HOST}/robots.txt": Response(code, b"", {}), f"{HOST}/a.html": page()}
    f, client, _ = make(tmp_path, routes)
    assert f.fetch(f"{HOST}/a.html").status == "skipped_robots"
    assert len(client.calls) == 1  # refused is an answer: no retry, no page


def test_robots_retried_once_after_a_blip(tmp_path):
    robots = [Response(503, b"", {"Retry-After": "2"}), ROBOTS]
    f, client, t = make(tmp_path, {f"{HOST}/robots.txt": robots, f"{HOST}/a.html": page()})
    assert f.fetch(f"{HOST}/a.html").ok
    assert 2.0 in t.sleeps and sum(u.endswith("robots.txt") for u, _ in client.calls) == 2


def test_robots_fetched_once_per_host(tmp_path):
    f, client, _ = make(tmp_path, {f"{HOST}/a.html": page(), f"{HOST}/b.html": page()})
    f.fetch(f"{HOST}/a.html")
    f.fetch(f"{HOST}/b.html")
    assert sum(u.endswith("robots.txt") for u, _ in client.calls) == 1
    assert f.requests == 3


def test_a_page_is_written_whole_or_not_at_all(tmp_path):
    """The page goes to a `.part` file and is then moved into place (2026-11-15). A leftover
    `.part` from a stopped crawl is not a cache hit: the page is fetched again."""
    body = b"<html>FAKE page</html>"
    f, client, _ = make(tmp_path, {f"{HOST}/a.html": page(body)})
    target = cache_path(tmp_path / "raw", f"{HOST}/a.html")
    target.parent.mkdir(parents=True)
    target.with_name(target.name + ".part").write_bytes(b"<html>FAKE pa")  # a cut-off write
    r = f.fetch(f"{HOST}/a.html")
    assert r.ok and not r.from_cache and target.read_bytes() == body
    assert not target.with_name(target.name + ".part").exists()
