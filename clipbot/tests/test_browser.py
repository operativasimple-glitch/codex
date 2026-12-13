from pathlib import Path

import pytest

pytest.importorskip("playwright")
from clipbot.browser import fetch_cards  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.browser
def test_fetch_cards_from_js_page():
    cards = fetch_cards((FIXTURES / "listing.html").as_uri(), scrolls=1)
    assert len(cards) == 3
    assert cards[0].url.endswith("/c/1") and "$0.9 / 1K" in cards[0].text
    assert cards[1].url.endswith("/c/2") and "Gym Brand" in cards[1].text
    assert cards[0].label == "Preview Dracula Nights"


@pytest.mark.browser
def test_card_whose_title_mentions_a_rate_stays_whole():
    cards = fetch_cards((FIXTURES / "listing.html").as_uri(), scrolls=0)
    keytom = [c for c in cards if c.url.endswith("/c/3")]
    assert len(keytom) == 1
    assert "Keytom" in keytom[0].text and "$1K of $2K paid out" in keytom[0].text


@pytest.mark.browser
def test_fetch_cards_saves_html(tmp_path):
    dest = tmp_path / "page.html"
    fetch_cards((FIXTURES / "listing.html").as_uri(), scrolls=0, save_html=dest)
    assert "Dracula Nights" in dest.read_text(encoding="utf-8")


_LIVE_PAGE = b"""<!DOCTYPE html><html><body><main id="grid"></main><script>
fetch("/poll");  // a connection that never closes, like live-update sockets on real sites
setTimeout(() => {
  for (const [href, t] of [["/c/1", "Alpha\\n$2 / 1K"], ["/c/2", "Beta\\n$1.5 / 1K"]]) {
    const a = document.createElement("a"); a.href = href; a.className = "card";
    for (const line of t.split("\\n")) { const d = document.createElement("div"); d.textContent = line; a.appendChild(d); }
    document.getElementById("grid").appendChild(a);
  }
}, 1500);  // cards arrive after the page has loaded
</script></body></html>"""


@pytest.mark.browser
def test_fetch_cards_does_not_hang_on_open_connections():
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/poll":
                time.sleep(90)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(_LIVE_PAGE)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        t0 = time.monotonic()
        cards = fetch_cards(f"http://127.0.0.1:{server.server_port}/", scrolls=0)
        assert [c.text.splitlines()[0] for c in cards] == ["Alpha", "Beta"]
        assert time.monotonic() - t0 < 30
    finally:
        server.shutdown()


@pytest.mark.browser
def test_fetch_page_text_links_and_saved_html(tmp_path):
    from clipbot.browser import fetch_page

    dest = tmp_path / "p.html"
    page = fetch_page((FIXTURES / "listing.html").as_uri(), save_html=dest, wait_ms=0)
    assert "Dracula Nights" in page.text
    assert any(link.endswith("/c/1") for link in page.links)
    assert "Gym Brand" in dest.read_text(encoding="utf-8")


@pytest.mark.browser
def test_fetch_page_sends_saved_session_cookie(tmp_path):
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from clipbot.browser import fetch_page

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = ("<html><body>cookie=" + (self.headers.get("Cookie") or "none") + "</body></html>").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"cookies": [{"name": "sid", "value": "abc", "domain": "127.0.0.1", "path": "/",
                                              "expires": -1, "httpOnly": True, "secure": False, "sameSite": "Lax"}],
                                 "origins": []}))
    try:
        page = fetch_page(f"http://127.0.0.1:{server.server_port}/", storage_state=state, wait_ms=0)
        assert "cookie=sid=abc" in page.text
    finally:
        server.shutdown()
