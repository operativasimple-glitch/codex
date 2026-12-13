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
    def __init__(self, session_file: Path, login_url: str = LOGIN_URL, wait_seconds: float = 20):
        self.session_file = Path(session_file)
        self.login_url = login_url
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
        page.goto(self.login_url, wait_until="domcontentloaded", timeout=60_000)
        page.fill("input[type=email]", email, timeout=self.wait_ms)
        page.get_by_role("button", name="Send code").first.click(timeout=self.wait_ms)
        try:
            page.wait_for_selector(_CODE_INPUT, state="visible", timeout=self.wait_ms)
        except Exception as e:
            raise LoginError("No ha aparecido la casilla del código. Revisa el email e inténtalo otra vez.") from e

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
        return False


_CODE_INPUT = (
    "input:visible:not([type=email]):not([type=hidden]):not([type=checkbox]):not([type=submit])"
)
