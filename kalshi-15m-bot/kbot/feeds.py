"""Fuentes de precio spot (velas de 1 minuto) usadas como proxy del índice CF Benchmarks."""

from __future__ import annotations

import csv
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import requests

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Candle:
    ts: int        # inicio de la vela, segundos Unix (UTC)
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class CandleArrays:
    ts: np.ndarray
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray

    @classmethod
    def from_candles(cls, candles: list[Candle]) -> "CandleArrays":
        return cls(
            ts=np.array([c.ts for c in candles], dtype=np.int64),
            open=np.array([c.open for c in candles], dtype=float),
            high=np.array([c.high for c in candles], dtype=float),
            low=np.array([c.low for c in candles], dtype=float),
            close=np.array([c.close for c in candles], dtype=float),
            volume=np.array([c.volume for c in candles], dtype=float),
        )

    def __len__(self) -> int:
        return len(self.ts)


def _dedupe_sort(candles: list[Candle]) -> list[Candle]:
    by_ts = {c.ts: c for c in candles}
    return [by_ts[t] for t in sorted(by_ts)]


def fill_gaps(candles: list[Candle]) -> list[Candle]:
    """Rellena minutos sin operaciones con una vela plana (precio anterior, volumen 0)."""
    if not candles:
        return candles
    out = [candles[0]]
    for c in candles[1:]:
        prev = out[-1]
        t = prev.ts + 60
        while t < c.ts:
            out.append(Candle(t, prev.close, prev.close, prev.close, prev.close, 0.0))
            t += 60
        out.append(c)
    return out


class PriceFeed:
    name = "base"
    max_per_request = 300

    def __init__(self, session: requests.Session | None = None, timeout: float = 10.0):
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": "kbot/0.1"})
        self.timeout = timeout

    def _get(self, url: str, params: dict | None = None):
        for attempt in range(4):
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise requests.HTTPError(f"{resp.status_code}")
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as exc:
                if attempt == 3:
                    raise
                wait = 0.5 * 2**attempt
                log.warning("%s: error %s, reintento en %.1fs", self.name, exc, wait)
                time.sleep(wait)

    # Las subclases implementan estos dos.
    def _fetch(self, symbol: str, start: int, end: int) -> list[Candle]:
        raise NotImplementedError

    def spot(self, symbol: str) -> float:
        raise NotImplementedError

    def candles(self, symbol: str, start: int, end: int) -> list[Candle]:
        """Velas de 1 minuto con inicio en [start, end). Pagina automáticamente."""
        out: list[Candle] = []
        cursor = start - start % 60
        while cursor < end:
            chunk_end = min(end, cursor + self.max_per_request * 60)
            chunk = self._fetch(symbol, cursor, chunk_end)
            out.extend(c for c in chunk if start <= c.ts < end)
            cursor = chunk_end
        return fill_gaps(_dedupe_sort(out))

    def recent(self, symbol: str, minutes: int) -> list[Candle]:
        """Últimas ``minutes`` velas COMPLETAS (la vela en curso se descarta)."""
        now = int(time.time())
        end = now - now % 60
        return self.candles(symbol, end - minutes * 60, end)


class CoinbaseFeed(PriceFeed):
    name = "coinbase"
    base = "https://api.exchange.coinbase.com"
    max_per_request = 300

    def _fetch(self, symbol, start, end):
        iso = lambda t: datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        # Coinbase incluye ambos extremos; pedimos hasta end-60.
        rows = self._get(
            f"{self.base}/products/{symbol}/candles",
            {"granularity": 60, "start": iso(start), "end": iso(end - 60)},
        )
        # [time, low, high, open, close, volume], de más reciente a más antigua
        return [Candle(int(r[0]), float(r[3]), float(r[2]), float(r[1]), float(r[4]), float(r[5])) for r in rows]

    def spot(self, symbol):
        return float(self._get(f"{self.base}/products/{symbol}/ticker")["price"])


class KrakenFeed(PriceFeed):
    name = "kraken"
    base = "https://api.kraken.com/0/public"
    max_per_request = 720

    @staticmethod
    def _result(data):
        if data.get("error"):
            raise RuntimeError(f"Kraken: {data['error']}")
        res = data["result"]
        key = next(k for k in res if k != "last")
        return res[key]

    def _fetch(self, symbol, start, end):
        # Kraken solo sirve las últimas 720 velas de 1m; sirve para el bot en vivo, no para backtests largos.
        rows = self._result(self._get(f"{self.base}/OHLC", {"pair": symbol, "interval": 1, "since": start - 60}))
        # [time, open, high, low, close, vwap, volume, count]
        return [Candle(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[6])) for r in rows]

    def candles(self, symbol, start, end):
        rows = self._fetch(symbol, start, end)
        return fill_gaps(_dedupe_sort([c for c in rows if start <= c.ts < end]))

    def spot(self, symbol):
        return float(self._result(self._get(f"{self.base}/Ticker", {"pair": symbol}))["c"][0])


class BinanceFeed(PriceFeed):
    name = "binance"
    base = "https://api.binance.com"
    max_per_request = 1000

    def _fetch(self, symbol, start, end):
        rows = self._get(
            f"{self.base}/api/v3/klines",
            {"symbol": symbol, "interval": "1m", "startTime": start * 1000, "endTime": end * 1000 - 1, "limit": 1000},
        )
        return [Candle(int(r[0]) // 1000, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in rows]

    def spot(self, symbol):
        return float(self._get(f"{self.base}/api/v3/ticker/price", {"symbol": symbol})["price"])


class BinanceUSFeed(BinanceFeed):
    name = "binanceus"
    base = "https://api.binance.us"


FEEDS = {"coinbase": CoinbaseFeed, "kraken": KrakenFeed, "binance": BinanceFeed, "binanceus": BinanceUSFeed}


def make_feed(source: str) -> PriceFeed:
    return FEEDS[source]()


# ----------------------------------------------------------------- caché CSV
def load_history(feed: PriceFeed, symbol: str, start: int, end: int, cache_dir: Path) -> list[Candle]:
    """Descarga velas históricas reutilizando un CSV local para no repetir descargas."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f"candles_{feed.name}_{symbol.replace('/', '')}.csv"
    cached: list[Candle] = []
    if path.exists():
        with path.open() as fh:
            cached = [Candle(int(r[0]), *map(float, r[1:6])) for r in csv.reader(fh) if r and r[0] != "ts"]
    have = {c.ts for c in cached}
    need_start, need_end = start - start % 60, end - end % 60
    missing = [t for t in range(need_start, need_end, 60) if t not in have]
    if missing:
        lo, hi = missing[0], missing[-1] + 60
        log.info("Descargando %s %s: %d velas", feed.name, symbol, (hi - lo) // 60)
        cached.extend(feed.candles(symbol, lo, hi))
        cached = _dedupe_sort(cached)
        with path.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["ts", "open", "high", "low", "close", "volume"])
            for c in cached:
                w.writerow([c.ts, c.open, c.high, c.low, c.close, c.volume])
    return fill_gaps([c for c in cached if need_start <= c.ts < need_end])
