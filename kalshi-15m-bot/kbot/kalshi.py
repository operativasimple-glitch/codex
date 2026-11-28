"""Cliente mínimo de la Trade API v2 de Kalshi.

Detalles verificados contra el SDK oficial ``kalshi_python_sync`` 3.38:

* Firma: ``timestamp_ms + MÉTODO + ruta`` (la ruta incluye ``/trade-api/v2`` y
  NO incluye la query string), firmada con RSA-PSS/SHA-256 (salt = longitud del
  digest) o Ed25519, en base64. Cabeceras ``KALSHI-ACCESS-KEY``,
  ``KALSHI-ACCESS-TIMESTAMP`` y ``KALSHI-ACCESS-SIGNATURE``.
* Órdenes: ``POST /portfolio/events/orders`` (V2). Los antiguos endpoints de
  escritura ``/portfolio/orders`` devuelven 410 Gone. En V2 todo se cotiza desde
  el lado YES: ``bid`` = comprar YES, ``ask`` = vender YES (equivale a comprar NO
  a ``1 - precio``).
* Precios en strings de dólares (``"0.56"``) y cantidades en strings ``"10.00"``.
"""

from __future__ import annotations

import base64
import logging
import time
import uuid
from typing import Any, Iterator
from urllib.parse import urlparse

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey

log = logging.getLogger(__name__)

HOSTS = {
    "prod": "https://api.elections.kalshi.com/trade-api/v2",
    "demo": "https://demo-api.kalshi.co/trade-api/v2",
}


class KalshiError(RuntimeError):
    def __init__(self, status: int, body: str, path: str):
        super().__init__(f"Kalshi {status} en {path}: {body[:500]}")
        self.status = status
        self.body = body
        self.path = path


class Signer:
    def __init__(self, key_id: str, private_key_pem: bytes):
        key = serialization.load_pem_private_key(private_key_pem, password=None)
        if not isinstance(key, (RSAPrivateKey, Ed25519PrivateKey)):
            raise ValueError("La clave privada debe ser RSA o Ed25519")
        self.key_id = key_id
        self.key = key

    @classmethod
    def from_file(cls, key_id: str, path: str) -> "Signer":
        with open(path, "rb") as fh:
            return cls(key_id, fh.read())

    def sign(self, message: bytes) -> bytes:
        if isinstance(self.key, Ed25519PrivateKey):
            return self.key.sign(message)
        return self.key.sign(
            message,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH),
            hashes.SHA256(),
        )

    def headers(self, method: str, url: str, timestamp_ms: int | None = None) -> dict[str, str]:
        ts = str(timestamp_ms if timestamp_ms is not None else int(time.time() * 1000))
        path = urlparse(url).path if url.startswith("http") else url.split("?")[0]
        signature = self.sign((ts + method.upper() + path).encode("utf-8"))
        return {
            "KALSHI-ACCESS-KEY": self.key_id,
            "KALSHI-ACCESS-TIMESTAMP": ts,
            "KALSHI-ACCESS-SIGNATURE": base64.b64encode(signature).decode("ascii"),
        }


def dollars(value: Any) -> float | None:
    """Convierte un string de dólares de Kalshi a float (None si falta)."""
    if value is None or value == "":
        return None
    return float(value)


class KalshiClient:
    def __init__(
        self,
        environment: str = "demo",
        key_id: str = "",
        private_key_path: str = "",
        base_url: str = "",
        timeout: float = 10.0,
        session: requests.Session | None = None,
    ):
        self.base_url = (base_url or HOSTS[environment]).rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update({"Accept": "application/json", "User-Agent": "kbot/0.1"})
        self.signer: Signer | None = None
        if key_id and private_key_path:
            self.signer = Signer.from_file(key_id, private_key_path)

    @property
    def authenticated(self) -> bool:
        return self.signer is not None

    # ------------------------------------------------------------------ HTTP
    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        auth: bool = False,
        retries: int = 3,
    ) -> dict[str, Any]:
        url = self.base_url + path
        params = {k: v for k, v in (params or {}).items() if v is not None}
        for attempt in range(retries + 1):
            headers = {}
            if auth:
                if not self.signer:
                    raise RuntimeError(
                        "Este endpoint necesita API key: define KALSHI_API_KEY_ID y KALSHI_PRIVATE_KEY_PATH"
                    )
                headers = self.signer.headers(method, url)
            try:
                resp = self.session.request(
                    method, url, params=params, json=json, headers=headers, timeout=self.timeout
                )
            except requests.RequestException as exc:
                if attempt >= retries:
                    raise
                wait = 0.5 * 2**attempt
                log.warning("Error de red con Kalshi (%s); reintento en %.1fs", exc, wait)
                time.sleep(wait)
                continue
            # No reintentar órdenes ante 5xx: podrían haberse ejecutado.
            retryable = resp.status_code == 429 or (resp.status_code >= 500 and method == "GET")
            if retryable and attempt < retries:
                wait = 0.5 * 2**attempt
                log.warning("Kalshi %s en %s; reintento en %.1fs", resp.status_code, path, wait)
                time.sleep(wait)
                continue
            if resp.status_code >= 400:
                raise KalshiError(resp.status_code, resp.text, path)
            return resp.json() if resp.content else {}
        raise RuntimeError("inalcanzable")

    # ------------------------------------------------------------ Mercados
    def get_series(self, series_ticker: str) -> dict[str, Any]:
        return self.request("GET", f"/series/{series_ticker}")["series"]

    def list_series(self, category: str | None = None) -> list[dict[str, Any]]:
        return self.request("GET", "/series", params={"category": category}).get("series", [])

    def iter_markets(self, max_pages: int = 20, **params: Any) -> Iterator[dict[str, Any]]:
        cursor = None
        for _ in range(max_pages):
            data = self.request("GET", "/markets", params={**params, "cursor": cursor, "limit": params.get("limit", 200)})
            yield from data.get("markets", [])
            cursor = data.get("cursor")
            if not cursor:
                break

    def get_markets(self, **params: Any) -> list[dict[str, Any]]:
        return list(self.iter_markets(max_pages=1, **params))

    def get_market(self, ticker: str) -> dict[str, Any]:
        return self.request("GET", f"/markets/{ticker}")["market"]

    def get_historical_market(self, ticker: str) -> dict[str, Any]:
        return self.request("GET", f"/historical/markets/{ticker}")["market"]

    def iter_historical_markets(self, max_pages: int = 20, **params: Any) -> Iterator[dict[str, Any]]:
        cursor = None
        for _ in range(max_pages):
            data = self.request(
                "GET", "/historical/markets", params={**params, "cursor": cursor, "limit": params.get("limit", 200)}
            )
            yield from data.get("markets", [])
            cursor = data.get("cursor")
            if not cursor:
                break

    def get_orderbook(self, ticker: str, depth: int = 10) -> dict[str, Any]:
        return self.request("GET", f"/markets/{ticker}/orderbook", params={"depth": depth}).get("orderbook_fp", {})

    def get_candlesticks(
        self, series_ticker: str, ticker: str, start_ts: int, end_ts: int, period_interval: int = 1
    ) -> list[dict[str, Any]]:
        """Velas de 1 minuto del mercado. Normaliza el formato histórico al actual."""
        params = {"start_ts": start_ts, "end_ts": end_ts, "period_interval": period_interval}
        try:
            data = self.request("GET", f"/series/{series_ticker}/markets/{ticker}/candlesticks", params=params)
            candles = data.get("candlesticks", [])
            if candles:
                return candles
        except KalshiError as exc:
            if exc.status not in (400, 404):
                raise
        data = self.request("GET", f"/historical/markets/{ticker}/candlesticks", params=params)
        out = []
        for c in data.get("candlesticks", []):
            norm = {"end_period_ts": c["end_period_ts"]}
            for side in ("yes_bid", "yes_ask"):
                norm[side] = {f"{k}_dollars": v for k, v in (c.get(side) or {}).items()}
            out.append(norm)
        return out

    # ----------------------------------------------------------- Cartera
    def get_balance(self) -> dict[str, Any]:
        return self.request("GET", "/portfolio/balance", auth=True)

    def get_positions(self, ticker: str | None = None) -> list[dict[str, Any]]:
        data = self.request("GET", "/portfolio/positions", params={"ticker": ticker}, auth=True)
        return data.get("market_positions", [])

    def create_order(
        self,
        ticker: str,
        side: str,
        price: float,
        count: int,
        time_in_force: str = "immediate_or_cancel",
        client_order_id: str | None = None,
    ) -> dict[str, Any]:
        """Orden límite V2. ``side='bid'`` compra YES; ``side='ask'`` vende YES (= compra NO).

        ``price`` es SIEMPRE el precio del lado YES en dólares.
        """
        if side not in ("bid", "ask"):
            raise ValueError("side debe ser 'bid' o 'ask'")
        if not 0.0 < price < 1.0:
            raise ValueError(f"precio fuera de rango: {price}")
        if count < 1:
            raise ValueError("count debe ser >= 1")
        body = {
            "ticker": ticker,
            "client_order_id": client_order_id or str(uuid.uuid4()),
            "side": side,
            "count": f"{int(count)}.00",
            "price": f"{price:.4f}",
            "time_in_force": time_in_force,
            "self_trade_prevention_type": "taker_at_cross",
        }
        return self.request("POST", "/portfolio/events/orders", json=body, auth=True, retries=0)
