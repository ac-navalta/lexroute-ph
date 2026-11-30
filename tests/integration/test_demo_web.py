"""`lexroute demo --web` on the FAKE fixture corpus with the stub LLM (Build specs: demo,
`--web`). A real server on a free port, in a thread; requests with the standard library."""

import json
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from conftest import NetworkBlocked, build_run_workspace

from lexroute import cli, demo
from lexroute.llm import LLMError
from lexroute.routes import r3

# The real socket calls, kept before conftest's autouse fixture replaces them.
_CONNECT, _CREATE = socket.socket.connect, socket.create_connection
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
# No proxy for the test server (an HTTP_PROXY in the environment would catch 127.0.0.1).
OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

EN = "FAKE: when must the rupati kupapo the roto?"
FIL_COMPLEX = "FAKE: kailan dapat i-kupapo ng rupati ang roto at pwede bang bayaran kung wala pa?"


@pytest.fixture(autouse=True)
def _loopback_only(_no_network, monkeypatch):
    """The page server is on 127.0.0.1: allow that, and still refuse every other host."""

    def check(address):
        if not (isinstance(address, tuple) and address[0] in LOOPBACK):
            raise NetworkBlocked(f"only the local test server may be reached, not {address}")

    def connect(self, address):
        check(address)
        return _CONNECT(self, address)

    def create_connection(address, *args, **kwargs):
        check(address)
        return _CREATE(address, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "create_connection", create_connection)


def test_other_hosts_stay_blocked():
    with pytest.raises(NetworkBlocked):
        socket.create_connection(("example.invalid", 80))


@pytest.fixture
def overlay(tmp_path, monkeypatch):
    return build_run_workspace(tmp_path, monkeypatch)


@pytest.fixture
def serve(overlay):
    """Start a page server for the given conditions; return its base URL."""
    servers = []

    def start(*conditions):
        d = demo.Demo(
            [f"configs/{c}.yaml" for c in conditions], overlay=str(overlay), backend="stub"
        )
        srv = demo.make_server(d, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}"

    yield start
    for srv in servers:
        srv.shutdown()
        srv.server_close()


def get(url):
    with OPEN(url) as r:
        return r.status, r.headers["Content-Type"], r.read()


def post(url, body: bytes):
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with OPEN(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def ask(base, question):
    return post(f"{base}/ask", json.dumps({"question": question}).encode())


def files_under(root: Path) -> dict[str, int]:
    return {str(p.relative_to(root)): p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}


def test_the_page_and_health(serve):
    base = serve("c5")
    status, kind, body = get(f"{base}/")
    assert status == 200 and kind.startswith("text/html")
    page = body.decode()
    assert "<title>LexRoute-PH Demo</title>" in page and 'fetch("ask"' in page
    assert ".innerHTML" not in page and "insertAdjacentHTML" not in page  # text only
    # A chat that keeps no memory says so (Build specs: demo, --web).
    assert "Each question is answered on its own" in page and ">New chat<" in page
    # The redesigned page (2026-11-19): the route trace shown, the numbers folded.
    assert "What the search found" in page and "All numbers" in page
    assert body == demo.page()  # the packaged file, as served
    status, kind, body = get(f"{base}/health")
    assert json.loads(body) == {
        "ready": True,
        "conditions": ["C5"],
        "model": "gemma-4-31b",
        "corpus": "vt",
        "samples": 0,
    }


def test_c5_stages_by_hand(serve, tmp_path):
    base = serve("c5")
    before = files_under(tmp_path)
    status, data = ask(base, f"  {EN}  ")
    assert files_under(tmp_path) == before  # writes nothing
    assert status == 200 and data["question"] == EN  # trimmed
    (c,) = data["conditions"]
    assert c["condition"] == "C5" and c["model"] == "gemma-4-31b" and "error" not in c
    assert c["language"] == {
        "lang": "English",
        "cs_ratio": 0.83,
        "words": 8,
        "connectives": ["when"],
        "qtype": "other",
        "qtype_cue": None,
    }
    assert c["router"] == {"route": "R1", "name": "Single-step hybrid search", "reason": "English"}
    assert c["searched"] == [] and c["lists"] == ["bm25", "dense"]
    assert [f["rank"] for f in c["found"]] == [1, 2, 3, 4, 5]
    top = c["found"][0]
    assert top["cite_id"] == "CC-9001" and top["kind"] == "statute"
    assert top["snippet"].startswith("The kidu of a rupati") and top["snippet"].endswith("…")
    assert top["found_by"] == [{"list": "bm25", "rank": 1}, {"list": "dense", "rank": 1}]
    assert c["context"] == {"statutes": 5, "passages": 3, "evidence": 1.0, "abstained": False}
    assert c["answer"]["citations"] == [{"id": "CC-9001", "in_context": True, "exists": True}]
    assert c["answer"]["text"].endswith("This is legal information, not legal advice.")
    assert c["cost"]["llm_calls"] == 1 and c["cost"]["searches"] == 2


def test_c5_r3_and_c0_c1_columns(serve):
    base = serve("c0", "c1", "c5")
    status, data = ask(base, FIL_COMPLEX)
    c0, c1, c5 = data["conditions"]
    assert [x["condition"] for x in data["conditions"]] == ["C0", "C1", "C5"]
    # C0: no router, no search, no context
    assert c0["router"] == {
        "route": "none",
        "name": "No search (closed book)",
        "reason": "no router: this condition answers from the model alone",
    }
    assert c0["found"] == [] and c0["lists"] == [] and c0["context"] is None
    # C1: R1's code with the dense list only, and no router
    assert c1["router"]["name"] == "Conventional RAG: dense search only"
    assert c1["router"]["reason"] == "no router: this condition always searches this way"
    assert c1["lists"] == ["dense"]
    # C5 on a complex Filipino question: R3, its sub-queries, the Filipino closing line
    assert c5["router"] == {
        "route": "R3",
        "name": "Multi-step search",
        "reason": "complex: 2 connectives, 15 words",
    }
    assert c5["searched"] == [
        {"name": "sub1", "text": "FAKE STUB rule"},
        {"name": "sub2", "text": "FAKE STUB exception"},
    ]
    assert "links" in c5["lists"]
    assert c5["answer"]["text"].endswith("Ito ay impormasyong legal, hindi legal na payo.")
    assert c5["cost"]["llm_calls"] == 2


def test_a_failed_condition_shows_its_error_and_the_rest_answer(serve, monkeypatch):
    def broken(*a, **k):
        raise LLMError("decompose_v1: no valid JSON after 2 retries")

    monkeypatch.setattr(r3, "run", broken)
    base = serve("c1", "c5")
    status, data = ask(base, FIL_COMPLEX)
    c1, c5 = data["conditions"]
    assert status == 200 and "error" not in c1 and c1["answer"]["text"]
    assert c5 == {
        "condition": "C5",
        "model": "gemma-4-31b",
        "error": "decompose_v1: no valid JSON after 2 retries",
    }


def test_an_unexpected_error_is_sent_to_the_page(serve, monkeypatch):
    base = serve("c5")

    def boom(self, text, sample=None):
        raise RuntimeError("the GPU went away")

    monkeypatch.setattr(demo.Demo, "ask_json", boom)
    assert ask(base, EN) == (500, {"error": "RuntimeError: the GPU went away"})


@pytest.mark.parametrize(
    ("body", "error"),
    [
        (b'{"question": "   "}', "the question is empty"),
        (b"{}", "the question is empty"),
        (b"not json", 'send JSON like {"question": "..."}'),
        (b'["a list"]', 'send JSON like {"question": "..."}'),
    ],
)
def test_a_bad_request_is_refused(serve, body, error):
    base = serve("c5")
    assert post(f"{base}/ask", body) == (400, {"error": error})


def test_unknown_pages(serve):
    base = serve("c5")
    with pytest.raises(urllib.error.HTTPError) as e:
        get(f"{base}/runs/registry.csv")
    assert e.value.code == 404
    assert post(f"{base}/health", b"{}") == (404, {"error": "no page /health"})


def test_web_takes_no_question_flag(overlay, capsys):
    argv = ["demo", "--overlay", str(overlay), "--backend", "stub", "--web", "--question", EN]
    assert cli.main(argv) == 1
    assert "--web takes its questions on the page" in capsys.readouterr().err
