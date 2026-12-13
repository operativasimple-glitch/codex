"""Sign in to Content Rewards from the server: email → 6-digit code, then keep the session.

Playwright's sync API must stay on one thread, and the browser has to stay open
between "send me a code" and "here is the code", so a dedicated thread owns it.
"""
from __future__ import annotations

import os
import queue
import threading
from concurrent.futures import Future
from pathlib import Path

LOGIN_URL = "https://contentrewards.com/login?role=creator"
_IDLE_SECONDS = 600
_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)


class LoginError(RuntimeError):
    pass


class LoginRelay:
    def __init__(self, session_file: Path, login_url: str = LOGIN_URL, wait_seconds: float = 20,
                 debug_dir: Path | None = None):
        self.session_file = Path(session_file)
        self.login_url = login_url
        self.debug_dir = Path(debug_dir) if debug_dir else self.session_file.parent / "debug"
        self.wait_ms = int(wait_seconds * 1000)
        self._cmds: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    # --- public, called from web requests ------------------------------------------

    def send_code(self, email: str) -> None:
        """Open the login page, enter the email and ask for the code."""
        self._call("send", email)

    def verify(self, code: str) -> bool:
        """Type the code; True when signed in (the session is then saved)."""
        return self._call("verify", code)

    def close(self) -> None:
        if self._thread and self._thread.is_alive():
            self._call("close", None)

    # --- the browser thread -----------------------------------------------------

    def _call(self, kind: str, arg):
        with self._lock:
            if not (self._thread and self._thread.is_alive()):
                self._thread = threading.Thread(target=self._run, daemon=True, name="clipbot-login")
                self._thread.start()
        fut: Future = Future()
        self._cmds.put((kind, arg, fut))
        return fut.result(timeout=120)

    def _run(self) -> None:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=os.environ.get("CLIPBOT_CHROMIUM") or None)
            page = None
            try:
                while True:
                    try:
                        kind, arg, fut = self._cmds.get(timeout=_IDLE_SECONDS)
                    except queue.Empty:
                        return  # nobody finished the login; drop the browser
                    try:
                        if kind == "close":
                            fut.set_result(None)
                            return
                        if kind == "send":
                            if page is not None:
                                page.context.close()
                            page = browser.new_context(user_agent=_USER_AGENT).new_page()
                            self._send(page, arg)
                            fut.set_result(None)
                        elif kind == "verify":
                            if page is None:
                                raise LoginError("Primero pide el código con tu email.")
                            ok = self._verify(page, arg)
                            if ok:
                                self.session_file.parent.mkdir(parents=True, exist_ok=True)
                                page.context.storage_state(path=str(self.session_file))
                                self.session_file.chmod(0o600)
                                page.context.close()
                                page = None
                            fut.set_result(ok)
                    except Exception as e:
                        fut.set_exception(e if isinstance(e, LoginError) else LoginError(str(e)))
            finally:
                browser.close()

    def _send(self, page, email: str) -> None:
        step = "abrir la página de entrada"
        try:
            page.goto(self.login_url, wait_until="domcontentloaded", timeout=60_000)
            try:
                page.wait_for_load_state("load", timeout=self.wait_ms)
            except Exception:
                pass  # slow extras; the retries below cover a page that is still starting
            box = page.locator("input[type=email]").first
            for _ in range(_SEND_TRIES):
                step = "escribir el email"
                box.fill(email, timeout=self.wait_ms)
                step = "pulsar el botón «Send code»"
                page.get_by_role("button", name="Send code").first.click(timeout=self.wait_ms)
                step = "esperar la casilla del código"
                try:
                    page.wait_for_selector(_CODE_INPUT, state="visible", timeout=min(_TRY_MS, self.wait_ms))
                    return
                except Exception:
                    # The site clears the field while it starts up, and then the click sends nothing.
                    # Type again only then: if the field still has the email, the code may be on its way.
                    if _holds(box, email):
                        break
            page.wait_for_selector(_CODE_INPUT, state="visible", timeout=self.wait_ms)
        except Exception as e:
            raise LoginError(f"No he podido pedir el código al {step}. {self._describe(page)}") from e

    def _describe(self, page) -> str:
        """What the page shows, for the error message; also saves login.png and login.html in debug_dir."""
        try:
            self.debug_dir.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(self.debug_dir / "login.png"), full_page=True, timeout=10_000)
            (self.debug_dir / "login.html").write_text(page.content(), encoding="utf-8")
            seen = page.evaluate(_DESCRIBE_JS)
        except Exception as e:  # never hide the original error behind this one
            return f"(No he podido leer la página: {str(e)[:120]})"
        parts = [f"Página: {page.url} («{seen['title']}»).",
                 "Botones: " + (", ".join(f"«{b}»" for b in seen["buttons"]) or "ninguno") + ".",
                 "Casillas: " + (", ".join(seen["inputs"]) or "ninguna") + "."]
        if seen["frames"]:
            parts.append("Marcos: " + ", ".join(seen["frames"]) + ".")
        return " ".join(parts)

    def _verify(self, page, code: str) -> bool:
        box = page.locator(_CODE_INPUT).first
        box.click(timeout=self.wait_ms)
        page.keyboard.type(code.strip(), delay=60)
        page.keyboard.press("Enter")
        try:
            page.wait_for_url(lambda url: "/login" not in url, timeout=self.wait_ms)
            return True
        except Exception:
            pass
        for label in ("Verify", "Continue", "Confirm", "Sign in", "Log in"):
            button = page.get_by_role("button", name=label)
            if button.count():
                button.first.click()
                try:
                    page.wait_for_url(lambda url: "/login" not in url, timeout=self.wait_ms)
                    return True
                except Exception:
                    break
        self._describe(page)  # keeps login.png of the code step, for /api/debug/login.png
        return False


_SEND_TRIES = 3
_TRY_MS = 4000


def _holds(box, email: str) -> bool:
    try:
        return box.is_visible() and box.input_value(timeout=2000) == email
    except Exception:
        return False


_DESCRIBE_JS = """() => {
  const shown = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const text = v => (v || "").replace(/\\s+/g, " ").trim().slice(0, 40);
  const buttons = [...document.querySelectorAll("button, [role=button], input[type=submit], input[type=button]")]
    .filter(shown).map(e => text(e.innerText || e.value || e.getAttribute("aria-label"))).filter(Boolean);
  const inputs = [...document.querySelectorAll("input, textarea")].filter(shown)
    .map(e => [e.type, e.name, e.placeholder].filter(Boolean).join("/"));
  const frames = [...document.querySelectorAll("iframe")].map(e => { try { return new URL(e.src).host; } catch { return "?"; } });
  return { title: text(document.title), buttons: [...new Set(buttons)].slice(0, 12), inputs: inputs.slice(0, 8),
           frames: [...new Set(frames)].slice(0, 5) };
}"""

_CODE_INPUT = (
    "input:visible:not([type=email]):not([type=hidden]):not([type=checkbox]):not([type=submit])"
)
