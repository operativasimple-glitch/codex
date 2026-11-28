"""Receptor de alertas webhook de TradingView.

El script Pine envía en cada cierre de vela un JSON como::

    {"secret": "...", "asset": "BTC", "score": 0.42, "price": 91234.5, "time": 1764370800000}

El bot guarda el último score por activo y lo usa si es reciente.
"""

from __future__ import annotations

import hmac
import json
import logging
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

log = logging.getLogger(__name__)


@dataclass
class TVSignal:
    asset: str
    score: float
    price: float | None
    bar_time: float | None
    received: float


class SignalStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._data: dict[str, TVSignal] = {}

    def put(self, sig: TVSignal) -> None:
        with self._lock:
            self._data[sig.asset] = sig

    def get(self, asset: str, max_age: float) -> TVSignal | None:
        with self._lock:
            sig = self._data.get(asset.upper())
        if sig and time.time() - sig.received <= max_age:
            return sig
        return None


def parse_alert(body: bytes, secret: str) -> TVSignal:
    data = json.loads(body.decode("utf-8"))
    if not secret:
        raise PermissionError("Define TV_WEBHOOK_SECRET para aceptar alertas")
    if not hmac.compare_digest(str(data.get("secret", "")), secret):
        raise PermissionError("secreto incorrecto")
    score = float(data["score"])
    if not -1.0 <= score <= 1.0:
        raise ValueError("score fuera de [-1, 1]")
    price = data.get("price")
    bar_time = data.get("time")
    return TVSignal(
        asset=str(data["asset"]).upper(),
        score=score,
        price=float(price) if price is not None else None,
        bar_time=float(bar_time) / 1000.0 if bar_time else None,
        received=time.time(),
    )


def make_handler(store: SignalStore, secret: str):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            if self.path.rstrip("/") != "/webhook":
                self.send_error(404)
                return
            length = min(int(self.headers.get("Content-Length", 0)), 10_000)
            try:
                sig = parse_alert(self.rfile.read(length), secret)
            except PermissionError as exc:
                log.warning("Alerta TradingView rechazada: %s", exc)
                self.send_error(403)
                return
            except (ValueError, KeyError, json.JSONDecodeError) as exc:
                log.warning("Alerta TradingView no válida: %s", exc)
                self.send_error(400)
                return
            store.put(sig)
            log.info("TradingView %s score=%+.3f", sig.asset, sig.score)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def do_GET(self):  # noqa: N802
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"kbot webhook activo")

        def log_message(self, fmt, *args):
            log.debug("webhook: " + fmt, *args)

    return Handler


def start_server(store: SignalStore, host: str, port: int, secret: str) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(store, secret))
    threading.Thread(target=server.serve_forever, daemon=True, name="tv-webhook").start()
    log.info("Webhook de TradingView escuchando en http://%s:%d/webhook", host, port)
    return server
