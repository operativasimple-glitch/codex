"""Receptor de alertas webhook de TradingView.

Acepta tanto el score numérico del script incluido como las señales de
cualquier indicador o estrategia tuya. Ejemplos de mensaje válidos::

    {"secret": "...", "asset": "BTC", "score": 0.42}
    {"secret": "...", "asset": "BTC", "signal": "up"}            # up/down, buy/sell, long/short, sube/baja
    {"secret": "...", "ticker": "{{ticker}}", "signal": "{{strategy.market_position}}"}

``flat`` / ``exit`` / ``close`` se ignoran (no abren apuesta). Cada alerta
recibida tiene un ``id`` para que el bot apueste como mucho una vez por alerta.
"""

from __future__ import annotations

import hmac
import itertools
import json
import logging
import re
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

log = logging.getLogger(__name__)

UP_WORDS = {"up", "sube", "subir", "buy", "long", "yes", "si", "sí", "alcista", "bull", "bullish", "compra",
            "comprar", "call", "arriba", "largo", "larga", "alza", "1", "+1"}
DOWN_WORDS = {"down", "baja", "bajar", "sell", "short", "no", "bajista", "bear", "bearish", "venta", "vender",
              "put", "abajo", "corto", "corta", "-1"}
IGNORE_WORDS = {"flat", "exit", "close", "closed", "salida", "cerrar", "cierre", "neutral", "none", "0"}
ALIASES = {"XBT": "BTC", "XDG": "DOGE"}


class Ignored(Exception):
    """La alerta es válida pero no implica apuesta (p. ej. estrategia en 'flat')."""


def parse_direction(value) -> int:
    """+1 sube, -1 baja, 0 ignorar. Acepta números o texto (es/en)."""
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return 1 if value > 0 else -1 if value < 0 else 0
    text = str(value).strip().lower()
    try:
        num = float(text)
        return 1 if num > 0 else -1 if num < 0 else 0
    except ValueError:
        pass
    tokens = set(re.findall(r"[a-záéíóúñ]+", text))
    if tokens & IGNORE_WORDS:
        return 0
    if tokens & UP_WORDS:
        return 1
    if tokens & DOWN_WORDS:
        return -1
    return 0


def normalize_asset(raw: str) -> str:
    """'COINBASE:BTCUSD', 'BTCUSDT.P', 'btc' -> 'BTC'."""
    s = str(raw).upper().split(":")[-1].split(".")[0]
    s = re.sub(r"[^A-Z0-9]", "", s)
    for suffix in ("PERP", "USDT", "USDC", "USD", "EUR"):
        if s.endswith(suffix) and len(s) > len(suffix):
            s = s[: -len(suffix)]
            break
    return ALIASES.get(s, s)


@dataclass
class TVSignal:
    asset: str
    score: float
    price: float | None
    bar_time: float | None
    received: float
    id: int = 0
    raw: str = ""


class SignalStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._data: dict[str, TVSignal] = {}
        self._ids = itertools.count(1)
        self.arrived = threading.Event()

    def put(self, sig: TVSignal) -> None:
        with self._lock:
            sig.id = next(self._ids)
            self._data[sig.asset] = sig
        self.arrived.set()

    def get(self, asset: str, max_age: float) -> TVSignal | None:
        with self._lock:
            sig = self._data.get(asset.upper())
        if sig and time.time() - sig.received <= max_age:
            return sig
        return None

    def wait(self, timeout: float) -> None:
        """Duerme hasta ``timeout`` segundos o hasta que llegue una alerta nueva."""
        self.arrived.wait(timeout)
        self.arrived.clear()


def parse_alert(body: bytes, secret: str) -> TVSignal:
    text = body.decode("utf-8").strip()
    data = json.loads(text)
    if not secret:
        raise PermissionError("Define TV_WEBHOOK_SECRET para aceptar alertas")
    if not hmac.compare_digest(str(data.get("secret", "")), secret):
        raise PermissionError("secreto incorrecto")
    asset_raw = data.get("asset") or data.get("ticker") or data.get("symbol")
    if not asset_raw:
        raise KeyError("falta 'asset' o 'ticker'")
    if data.get("score") is not None:
        score = float(data["score"])
        if not -1.0 <= score <= 1.0:
            raise ValueError("score fuera de [-1, 1]")
    else:
        sig = data.get("signal", data.get("action", data.get("side")))
        if sig is None:
            raise KeyError("falta 'score' o 'signal'")
        direction = parse_direction(sig)
        if direction == 0:
            raise Ignored(f"señal '{sig}' no abre apuesta")
        score = float(direction)
    price = data.get("price")
    bar_time = data.get("time")
    try:
        bar_time = float(bar_time) / 1000.0 if bar_time else None
    except (TypeError, ValueError):
        bar_time = None
    return TVSignal(
        asset=normalize_asset(asset_raw),
        score=score,
        price=float(price) if price not in (None, "") else None,
        bar_time=bar_time,
        received=time.time(),
        raw=text[:300],
    )


def make_handler(store: SignalStore, secret: str):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code: int, body: bytes = b"") -> None:
            self.send_response(code)
            self.end_headers()
            if body:
                self.wfile.write(body)

        def do_POST(self):  # noqa: N802
            if self.path.rstrip("/") != "/webhook":
                self._reply(404)
                return
            length = min(int(self.headers.get("Content-Length", 0)), 10_000)
            try:
                sig = parse_alert(self.rfile.read(length), secret)
            except Ignored as exc:
                log.info("Alerta TradingView ignorada: %s", exc)
                self._reply(200, b"ignored")
                return
            except PermissionError as exc:
                log.warning("Alerta TradingView rechazada: %s", exc)
                self._reply(403)
                return
            except (ValueError, KeyError, json.JSONDecodeError) as exc:
                log.warning("Alerta TradingView no válida: %s", exc)
                self._reply(400)
                return
            store.put(sig)
            log.info("TradingView %s -> %s (score %+.2f, alerta #%d)", sig.asset,
                     "SUBE" if sig.score > 0 else "BAJA" if sig.score < 0 else "neutral", sig.score, sig.id)
            self._reply(200, b"ok")

        def do_GET(self):  # noqa: N802
            self._reply(200, b"kbot webhook activo")

        def log_message(self, fmt, *args):
            log.debug("webhook: " + fmt, *args)

    return Handler


def start_server(store: SignalStore, host: str, port: int, secret: str) -> ThreadingHTTPServer:
    try:
        server = ThreadingHTTPServer((host, port), make_handler(store, secret))
    except OSError as exc:
        raise SystemExit(f"No puedo abrir el puerto {port} para el webhook ({exc}). ¿Hay otro bot "
                         f"corriendo? Cambia signal.webhook_port o cierra el otro proceso.") from exc
    threading.Thread(target=server.serve_forever, daemon=True, name="tv-webhook").start()
    log.info("Webhook de TradingView escuchando en http://%s:%d/webhook", host, server.server_address[1])
    return server
