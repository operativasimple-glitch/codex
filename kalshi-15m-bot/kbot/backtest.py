"""Backtests.

1. ``spot``: con velas de 1 min del exchange reconstruye cada ventana de 15 min
   (alineadas a :00/:15/:30/:45) y mide si el indicador predice "sube/baja"
   mejor que un paseo aleatorio. Calibra ``vol_multiplier`` y ``drift_weight``
   en el 70 % inicial y evalúa en el 30 % final (fuera de muestra).

2. ``kalshi``: usa los mercados ya liquidados de Kalshi y sus velas de precio
   de 1 min para simular las compras al ask real y calcular el PnL con comisiones.
"""

from __future__ import annotations

import csv
import logging
import math
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import Asset, Config
from .feeds import Candle, CandleArrays, PriceFeed, load_history
from .indicators import COMPONENTS, SignalParams, composite, feature_series
from .model import fee_per_contract
from .strategy import Quote, evaluate

log = logging.getLogger(__name__)
WINDOW = 900
_erfc = np.vectorize(math.erfc)


def prob_above_vec(spot, strike, sec_remaining, sigma, drift, avg_seconds=60.0):
    """Versión vectorizada de model.prob_above para tau >= minuto de promedio."""
    tau = np.asarray(sec_remaining, dtype=float) / 60.0
    a = avg_seconds / 60.0
    mean = np.log(spot) + drift * (tau - a / 2.0)
    std = sigma * np.sqrt(np.maximum(tau - a + a / 3.0, 1e-9))
    z = (mean - np.log(strike)) / std
    return 0.5 * _erfc(-z / math.sqrt(2.0))


def brier(p, y) -> float:
    return float(np.mean((p - y) ** 2))


def logloss(p, y) -> float:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def ohlc4(a: CandleArrays, i):
    return (a.open[i] + a.high[i] + a.low[i] + a.close[i]) / 4.0


@dataclass
class Dataset:
    w0: np.ndarray          # inicio de ventana (ts)
    minute: np.ndarray      # minuto de entrada dentro de la ventana
    spot: np.ndarray
    strike: np.ndarray
    sec_remaining: np.ndarray
    sigma: np.ndarray
    score: np.ndarray
    comps: dict
    y: np.ndarray           # 1 si terminó >= strike

    def subset(self, mask) -> "Dataset":
        return Dataset(self.w0[mask], self.minute[mask], self.spot[mask], self.strike[mask],
                       self.sec_remaining[mask], self.sigma[mask], self.score[mask],
                       {k: v[mask] for k, v in self.comps.items()}, self.y[mask])

    def __len__(self):
        return len(self.y)


def build_dataset(candles: list[Candle], params: SignalParams, entry_minutes: list[int]) -> Dataset:
    a = CandleArrays.from_candles(candles)
    if len(a) == 0:
        raise ValueError("sin velas")
    f = feature_series(a.open, a.high, a.low, a.close, a.volume, params)
    score = composite(f, params.weights or {k: 1.0 for k in COMPONENTS})
    t0 = int(a.ts[0])
    idx = lambda ts: (ts - t0) // 60
    rows = {k: [] for k in ("w0", "minute", "spot", "strike", "sec", "sigma", "score", "y")}
    comps = {k: [] for k in COMPONENTS}
    first = t0 + (params.warmup + 1) * 60
    first += (-first) % WINDOW
    for w0 in range(first, int(a.ts[-1]) - WINDOW + 60, WINDOW):
        ik, iset = idx(w0 - 60), idx(w0 + WINDOW - 60)
        if iset >= len(a):
            break
        k, settle = ohlc4(a, ik), ohlc4(a, iset)
        y = 1.0 if settle >= k else 0.0
        for m in entry_minutes:
            i = idx(w0 + 60 * m) - 1      # última vela cerrada antes de entrar
            rows["w0"].append(w0); rows["minute"].append(m); rows["spot"].append(a.close[i])
            rows["strike"].append(k); rows["sec"].append(WINDOW - 60 * m); rows["sigma"].append(f["sigma"][i])
            rows["score"].append(score[i]); rows["y"].append(y)
            for c in COMPONENTS:
                comps[c].append(f[c][i])
    arr = {k: np.array(v, dtype=float) for k, v in rows.items()}
    return Dataset(arr["w0"], arr["minute"], arr["spot"], arr["strike"], arr["sec"], arr["sigma"],
                   arr["score"], {k: np.array(v) for k, v in comps.items()}, arr["y"])


def model_probs(ds: Dataset, vol_mult: float, drift_w: float, score=None, avg_seconds=60.0):
    s = ds.score if score is None else score
    sigma = ds.sigma * vol_mult
    return prob_above_vec(ds.spot, ds.strike, ds.sec_remaining, sigma, drift_w * s * sigma, avg_seconds)


def fit(ds: Dataset, avg_seconds=60.0) -> tuple[float, float]:
    vols = np.round(np.arange(0.6, 1.81, 0.05), 3)
    best_v = min(vols, key=lambda v: logloss(model_probs(ds, v, 0.0, avg_seconds=avg_seconds), ds.y))
    drifts = np.round(np.arange(-0.30, 0.301, 0.01), 3)
    best_d = min(drifts, key=lambda d: logloss(model_probs(ds, best_v, d, avg_seconds=avg_seconds), ds.y))
    return float(best_v), float(best_d)


def calibration_table(p, y, bins=10) -> list[tuple[str, int, float, float]]:
    edges = np.linspace(0, 1, bins + 1)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi if hi < 1 else p <= hi)
        if m.sum():
            out.append((f"{lo:.1f}-{hi:.1f}", int(m.sum()), float(p[m].mean()), float(y[m].mean())))
    return out


def hit_rate(signal, y, thr) -> tuple[int, float]:
    m = np.abs(signal) >= thr
    if not m.any():
        return 0, float("nan")
    return int(m.sum()), float(np.mean((signal[m] > 0) == (y[m] > 0.5)))


def simulate_proxy(ds: Dataset, p_market, p_model, scfg: dict, half_spread: float, fee_rate: float,
                   fee_mult: float) -> dict:
    """PnL por contrato si el mercado cotizara la probabilidad de paseo aleatorio ± medio spread."""
    pnl, wins, n, edges = 0.0, 0, 0, []
    traded = set()
    for i in range(len(ds)):
        w = ds.w0[i]
        if w in traded:
            continue
        ask = min(0.99, round(p_market[i] + half_spread, 2))
        bid = max(0.01, round(p_market[i] - half_spread, 2))
        q = Quote(bid, ask, 1e9, 1e9)
        sec_el = WINDOW - ds.sec_remaining[i]
        d = evaluate(float(p_model[i]), float(ds.score[i]), q, sec_el, ds.sec_remaining[i], scfg, fee_rate, fee_mult, 1)
        if d.action == "none":
            continue
        traded.add(w)
        win = (ds.y[i] > 0.5) == (d.side == "yes")
        pnl += (1.0 if win else 0.0) - d.price - fee_per_contract(d.price, 1, fee_rate, fee_mult)
        wins += win
        n += 1
        edges.append(d.edge)
    return {"operaciones": n, "aciertos": wins, "tasa": wins / n if n else float("nan"),
            "pnl_por_contrato": pnl / n if n else 0.0, "pnl_total_1_contrato": pnl,
            "ventaja_media_esperada": float(np.mean(edges)) if edges else 0.0}


def _fmt(x, nd=4):
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def run_spot_backtest(cfg: Config, feed: PriceFeed, asset: Asset, days: float, entry_minutes: list[int],
                      half_spread: float = 0.01, out_dir: Path | None = None) -> dict:
    params = SignalParams.from_config(cfg.signal, cfg.model)
    end = int(time.time()) // 60 * 60
    start = end - int(days * 86400) - params.warmup * 60 - 3600
    sym = asset.symbol(cfg.feed["source"])
    candles = load_history(feed, sym, start, end, cfg.data_dir / "cache")
    ds = build_dataset(candles, params, entry_minutes)
    if len(ds) < 50:
        raise SystemExit(f"Muy pocos datos ({len(ds)} filas). Aumenta --days.")
    avg_s = cfg.model["settlement_avg_seconds"]
    windows = np.unique(ds.w0)
    cut = windows[int(len(windows) * 0.7)]
    train, test = ds.subset(ds.w0 < cut), ds.subset(ds.w0 >= cut)
    vol_m, drift_w = fit(train, avg_s)

    p0 = model_probs(test, vol_m, 0.0, avg_seconds=avg_s)
    p1 = model_probs(test, vol_m, drift_w, avg_seconds=avg_s)
    pc = model_probs(test, cfg.model["vol_multiplier"], cfg.model["drift_weight"], avg_seconds=avg_s)
    thr = cfg.strategy["indicator_threshold"]
    fee_rate = cfg.fees["taker_rate"]

    print(f"\n=== Backtest spot {asset.name} ({cfg.feed['source']} {sym}) — {days:g} días, "
          f"{len(windows)} ventanas de 15 min ===")
    print(f"Tasa base 'sube': {ds.y[ds.minute == entry_minutes[0]].mean():.3f}")
    print(f"Calibrado en entrenamiento (70 %): vol_multiplier={vol_m:.2f}  drift_weight={drift_w:+.2f}")
    print(f"\nFuera de muestra (30 % final, {len(np.unique(test.w0))} ventanas):")
    print(f"  {'modelo':38s} {'Brier':>8s} {'LogLoss':>8s}")
    for name, p in (("paseo aleatorio (sin indicador)", p0), ("con indicador (calibrado)", p1),
                    ("con indicador (tu config)", pc)):
        print(f"  {name:38s} {brier(p, test.y):8.4f} {logloss(p, test.y):8.4f}")
    gain = logloss(p0, test.y) - logloss(p1, test.y)
    print(f"  Mejora de log-loss del indicador: {gain:+.5f} "
          f"({'aporta algo' if gain > 0.002 else 'prácticamente nada; trátalo como ruido'})")

    print("\nPor minuto de entrada (fuera de muestra):")
    print(f"  {'min':>3s} {'N':>5s} {'Brier RW':>9s} {'Brier ind':>9s} {'acierto |score|>=thr':>22s}")
    for m in entry_minutes:
        mk = test.minute == m
        n, hr = hit_rate(test.score[mk], test.y[mk], thr)
        print(f"  {m:3d} {mk.sum():5d} {brier(p0[mk], test.y[mk]):9.4f} {brier(p1[mk], test.y[mk]):9.4f} "
              f"{_fmt(hr, 3):>12s} (n={n})")

    print("\nCada componente por separado (todas las entradas, fuera de muestra):")
    print(f"  {'comp':5s} {'acierto |c|>=0.3':>18s} {'corr(c, y-p_rw)':>16s}")
    resid = test.y - p0
    for c in COMPONENTS:
        n, hr = hit_rate(test.comps[c], test.y, 0.3)
        corr = float(np.corrcoef(test.comps[c], resid)[0, 1]) if np.std(test.comps[c]) > 0 else float("nan")
        print(f"  {c:5s} {_fmt(hr, 3):>10s} (n={n:5d}) {_fmt(corr, 4):>16s}")

    print("\nCalibración del modelo con indicador (fuera de muestra):")
    print(f"  {'rango p':9s} {'N':>6s} {'p media':>8s} {'real':>8s}")
    for rng, n, pm, ym in calibration_table(p1, test.y):
        print(f"  {rng:9s} {n:6d} {pm:8.3f} {ym:8.3f}")

    scfg = dict(cfg.strategy)
    sim = simulate_proxy(test, p0, p1, scfg, half_spread, fee_rate, 1.0)
    print(f"\nSimulación aproximada (mercado = paseo aleatorio ± {half_spread:.2f}, estrategia "
          f"{scfg['type']}, 1 contrato, 1 operación por ventana):")
    for k, v in sim.items():
        print(f"  {k}: {_fmt(v) if isinstance(v, float) else v}")
    print("  OJO: es un proxy. El mercado real de Kalshi suele ser más eficiente; usa 'backtest-kalshi'.")

    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"backtest_spot_{asset.name}.csv"
        with path.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["w0", "minute", "spot", "strike", "sec_remaining", "sigma", "score", *COMPONENTS, "y"])
            for i in range(len(ds)):
                w.writerow([int(ds.w0[i]), int(ds.minute[i]), ds.spot[i], ds.strike[i], int(ds.sec_remaining[i]),
                            ds.sigma[i], ds.score[i], *[ds.comps[c][i] for c in COMPONENTS], int(ds.y[i])])
        print(f"\nFilas guardadas en {path}")
    return {"vol_multiplier": vol_m, "drift_weight": drift_w, "logloss_gain": gain, "sim": sim}

