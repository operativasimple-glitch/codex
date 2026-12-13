import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytest.importorskip("playwright")
from clipbot.login import LoginError, LoginRelay  # noqa: E402

PAGE = (Path(__file__).parent / "fixtures" / "login.html").read_bytes()
OTHER_PAGE = (
    "<!DOCTYPE html><html><head><title>Entrar</title></head><body><h1>Inicia sesión</h1>"
    "<input type=\"email\" placeholder=\"Email\"><button>Continuar con el email</button>"
    "<button>Google</button></body></html>"
).encode()


@pytest.fixture
def site():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            if self.path.startswith("/done"):
                self.send_header("Set-Cookie", "sid=logged-in; Path=/")
                body = b"<html><body>Dashboard</body></html>"
            elif self.path.startswith("/otra"):
                body = OTHER_PAGE
            else:
                body = PAGE
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/login"
    server.shutdown()


@pytest.mark.browser
def test_login_with_code_saves_session(site, tmp_path):
    relay = LoginRelay(tmp_path / "s.json", login_url=site, wait_seconds=5)
    relay.send_code("me@example.com")
    assert relay.verify("000000") is False  # wrong code, can retry
    assert relay.verify("123456") is True
    cookies = json.loads((tmp_path / "s.json").read_text())["cookies"]
    assert any(c["name"] == "sid" and c["value"] == "logged-in" for c in cookies)
    relay.close()


@pytest.mark.browser
def test_verify_without_send_code_fails(tmp_path, site):
    relay = LoginRelay(tmp_path / "s.json", login_url=site, wait_seconds=2)
    with pytest.raises(LoginError):
        relay.verify("123456")
    relay.close()


@pytest.mark.browser
def test_send_code_failure_says_what_the_page_shows(site, tmp_path):
    relay = LoginRelay(tmp_path / "s.json", login_url=site.replace("/login", "/otra"), wait_seconds=1,
                       debug_dir=tmp_path / "debug")
    with pytest.raises(LoginError) as err:
        relay.send_code("me@example.com")
    msg = str(err.value)
    assert "Send code" in msg and "Entrar" in msg
    assert "Continuar con el email" in msg and "Google" in msg and "email" in msg
    assert (tmp_path / "debug" / "login.png").stat().st_size > 0
    relay.close()
