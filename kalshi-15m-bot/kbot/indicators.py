"""Indicadores técnicos y score compuesto en [-1, 1].

Las fórmulas replican las de Pine Script (``ta.ema``, ``ta.rma``, ``ta.rsi``,
``ta.macd``) para que el script de ``tradingview/kalshi_15m_signal.pine`` y el
bot produzcan el mismo score con los mismos datos.

Score > 0  -> el indicador apunta a que el precio SUBE.
Score < 0  -> apunta a que BAJA.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

COMPONENTS = ("ema", "macd", "rsi", "vwap", "mom")


def ema(x: np.ndarray, n: int) -> np.ndarray:
    """Igual que ``ta.ema``: se inicializa con el primer valor."""
    alpha = 2.0 / (n + 1)
    out = np.empty_like(x, dtype=float)
    acc = x[0]
    for i, v in enumerate(x):
        acc = v if i == 0 else alpha * v + (1 - alpha) * acc
        out[i] = acc
    return out


def rma(x: np.ndarray, n: int) -> np.ndarray:
    """Igual que ``ta.rma`` (Wilder): semilla = media simple de los primeros n valores."""
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    acc = float(np.mean(x[:n]))
    out[n - 1] = acc
    alpha = 1.0 / n
    for i in range(n, len(x)):
        acc = alpha * x[i] + (1 - alpha) * acc
        out[i] = acc
    return out


def rsi(close: np.ndarray, n: int = 14) -> np.ndarray:
    diff = np.diff(close, prepend=np.nan)
    up = np.where(diff > 0, diff, 0.0)
    down = np.where(diff < 0, -diff, 0.0)
    up[0] = down[0] = np.nan
    out = np.full(len(close), np.nan)
    if len(close) <= n:
        return out
    ru = rma(up[1:], n)
    rd = rma(down[1:], n)
    with np.errstate(divide="ignore", invalid="ignore"):
        val = np.where(rd == 0, 100.0, np.where(ru == 0, 0.0, 100.0 - 100.0 / (1.0 + ru / rd)))
    out[1:] = val
    return out


def macd_hist(close: np.ndarray, fast: int, slow: int, signal: int) -> np.ndarray:
    line = ema(close, fast) - ema(close, slow)
    return line - ema(line, signal)


def rolling_vwap(high, low, close, volume, n: int) -> np.ndarray:
    typical = (high + low + close) / 3.0
    pv = np.convolve(typical * volume, np.ones(n), mode="full")[: len(close)]
    vv = np.convolve(volume, np.ones(n), mode="full")[: len(close)]
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(vv > 0, pv / vv, close)
    out[: n - 1] = np.nan
    return out


def ewma_vol(close: np.ndarray, halflife: float) -> np.ndarray:
    """Volatilidad por minuto (desv. típica del log-retorno) con media exponencial."""
    r = np.diff(np.log(close), prepend=np.nan)
    alpha = 1.0 - math.exp(math.log(0.5) / halflife)
    out = np.full(len(close), np.nan)
    var = None
    for i in range(1, len(close)):
        rr = r[i] * r[i]
        var = rr if var is None else (1 - alpha) * var + alpha * rr
        out[i] = math.sqrt(var)
    return out


@dataclass
class SignalParams:
    ema_fast: int = 9
    ema_slow: int = 21
    rsi_len: int = 14
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    vwap_len: int = 60
    mom_len: int = 5
    vol_halflife: float = 30.0
    vol_floor: float = 0.0002
    weights: dict | None = None

    @classmethod
    def from_config(cls, signal: dict, model: dict) -> "SignalParams":
        return cls(
            ema_fast=signal["ema_fast"], ema_slow=signal["ema_slow"], rsi_len=signal["rsi_len"],
            macd_fast=signal["macd_fast"], macd_slow=signal["macd_slow"], macd_signal=signal["macd_signal"],
            vwap_len=signal["vwap_len"], mom_len=signal["mom_len"],
            vol_halflife=model["vol_halflife_minutes"], vol_floor=model["vol_floor"],
            weights=dict(signal["weights"]),
        )

    @property
    def warmup(self) -> int:
        return max(self.ema_slow * 3, self.macd_slow * 3, self.vwap_len, self.rsi_len * 3, 60)


def feature_series(o, h, l, c, v, p: SignalParams) -> dict[str, np.ndarray]:
    """Componentes normalizados en [-1, 1] para todas las velas + ``sigma`` por minuto."""
    sigma = np.maximum(np.nan_to_num(ewma_vol(c, p.vol_halflife), nan=p.vol_floor), p.vol_floor)
    feats = {"sigma": sigma}
    feats["ema"] = np.tanh(((ema(c, p.ema_fast) - ema(c, p.ema_slow)) / c / sigma) / 2.0)
    feats["macd"] = np.tanh(macd_hist(c, p.macd_fast, p.macd_slow, p.macd_signal) / c / sigma)
    feats["rsi"] = np.tanh((np.nan_to_num(rsi(c, p.rsi_len), nan=50.0) - 50.0) / 20.0)
    vw = rolling_vwap(h, l, c, v, p.vwap_len)
    vw = np.where(np.isnan(vw), c, vw)
    feats["vwap"] = np.tanh((c - vw) / c / (sigma * math.sqrt(p.vwap_len)) * 1.5)
    lagged = np.concatenate([np.full(p.mom_len, np.nan), c[: -p.mom_len]]) if len(c) > p.mom_len else np.full(len(c), np.nan)
    mom = np.log(c / lagged) / (sigma * math.sqrt(p.mom_len)) / 1.5
    feats["mom"] = np.tanh(np.nan_to_num(mom, nan=0.0))
    return feats


def composite(feats: dict[str, np.ndarray], weights: dict[str, float]) -> np.ndarray:
    total = sum(abs(weights.get(k, 0.0)) for k in COMPONENTS)
    if total == 0:
        return np.zeros_like(feats["sigma"])
    acc = sum(weights.get(k, 0.0) * feats[k] for k in COMPONENTS)
    return np.clip(acc / total, -1.0, 1.0)


@dataclass
class Snapshot:
    score: float
    sigma: float
    components: dict[str, float]
    last_close: float
    last_ts: int


def latest(candles, p: SignalParams) -> Snapshot:
    """Score y volatilidad en la última vela completa (para el bot en vivo)."""
    if len(candles) < p.warmup:
        raise ValueError(f"Se necesitan al menos {p.warmup} velas, hay {len(candles)}")
    f = feature_series(candles.open, candles.high, candles.low, candles.close, candles.volume, p)
    s = composite(f, p.weights or {k: 1.0 for k in COMPONENTS})
    return Snapshot(
        score=float(s[-1]),
        sigma=float(f["sigma"][-1]),
        components={k: float(f[k][-1]) for k in COMPONENTS},
        last_close=float(candles.close[-1]),
        last_ts=int(candles.ts[-1]),
    )
