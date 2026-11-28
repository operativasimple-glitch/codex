"""Backtest con precios REALES de Kalshi.

Descarga los mercados de 15 min ya liquidados y sus velas de 1 min (bid/ask
YES), los cruza con las velas spot del exchange y simula varias estrategias
comprando al ask real, con comisiones. Responde a tres preguntas:

1. ¿Predice el mercado mejor que nuestro modelo? (Brier del precio medio vs modelo)
2. ¿Es rentable alguna estrategia tras comisiones? ¿Con retraso de ejecución?
3. ¿Es fiable el precio spot como proxy del índice de liquidación?
"""

from __future__ import annotations

import json
import logging
import math
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

import numpy as np

from .backtest import brier, logloss, prob_above_vec
from .config import Asset, Config
from .feeds import CandleArrays, PriceFeed, load_history
from .indicators import COMPONENTS, SignalParams, composite, feature_series
from .kalshi import KalshiClient, KalshiError
from .model import fee_per_contract

log = logging.getLogger(__name__)
MAX_PERIODS = 9000          # el endpoint por lotes admite 10.000 velas por petición


def _ts(s: str) -> int:
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


# ---------------------------------------------------------------- descarga
def fetch_settled_markets(kalshi: KalshiClient, series: str, since: int, max_markets: int) -> list[dict]:
    out: dict[str, dict] = {}
    sources = (
        lambda: kalshi.iter_markets(max_pages=100, series_ticker=series, status="settled"),
        lambda: kalshi.iter_historical_markets(max_pages=100, series_ticker=series),
    )
    for src in sources:
        try:
            for m in src():
                if _ts(m["close_time"]) < since:
                    break
                if (m.get("result") or "").lower() in ("yes", "no") and m.get("floor_strike"):
                    out.setdefault(m["ticker"], m)
                if len(out) >= max_markets:
                    break
        except KalshiError as exc:
            log.warning("No pude listar mercados (%s)", exc)
        if len(out) >= max_markets:
            break
    return sorted(out.values(), key=lambda m: _ts(m["open_time"]))


def _batches(markets: list[dict]) -> list[list[dict]]:
    groups, cur = [], []
    for m in markets:
        trial = cur + [m]
        span = (_ts(trial[-1]["close_time"]) - _ts(trial[0]["open_time"])) // 60 + 1
        if cur and (len(trial) > 100 or span * len(trial) > MAX_PERIODS):
            groups.append(cur)
            cur = [m]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    return groups


def fetch_candles(kalshi: KalshiClient, series: str, markets: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    groups = _batches(markets)
    for gi, grp in enumerate(groups):
        start, end = _ts(grp[0]["open_time"]), _ts(grp[-1]["close_time"])
        try:
            data = kalshi.request("GET", "/markets/candlesticks", params={
                "market_tickers": ",".join(m["ticker"] for m in grp),
                "start_ts": start, "end_ts": end, "period_interval": 1})
            for mk in data.get("markets", []):
                out[mk["market_ticker"]] = mk.get("candlesticks", [])
        except KalshiError as exc:
            log.warning("Lote %d falló (%s); pido mercado a mercado", gi, exc)
            for m in grp:
                try:
                    out[m["ticker"]] = kalshi.get_candlesticks(series, m["ticker"], _ts(m["open_time"]),
                                                               _ts(m["close_time"]), 1)
                except KalshiError as exc2:
                    log.warning("%s sin velas (%s)", m["ticker"], exc2)
        if gi % 10 == 0:
            log.info("Velas Kalshi: lote %d/%d", gi + 1, len(groups))
        time.sleep(0.35)        # respeta el límite de peticiones público
    return out


def load_kalshi_data(cfg: Config, kalshi: KalshiClient, series: str, days: float,
                     max_markets: int) -> tuple[list[dict], dict[str, list[dict]]]:
    """Mercados + velas con caché en data/cache/kalshi_<serie>.json."""
    path = cfg.data_dir / "cache" / f"kalshi_{series}.json"
    cache = {"markets": {}, "candles": {}}
    if path.exists():
        cache = json.loads(path.read_text())
    since = int(time.time() - days * 86400)
    markets = fetch_settled_markets(kalshi, series, since, max_markets)
    for m in markets:
        cache["markets"][m["ticker"]] = {k: m.get(k) for k in (
            "ticker", "open_time", "close_time", "floor_strike", "strike_type", "result", "expiration_value",
            "volume_fp")}
    missing = [m for m in markets if m["ticker"] not in cache["candles"]]
    if missing:
        log.info("Descargando velas de %d mercados de %s", len(missing), series)
        cache["candles"].update(fetch_candles(kalshi, series, missing))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cache))
    sel = [cache["markets"][m["ticker"]] for m in markets if m["ticker"] in cache["candles"]]
    return sel, cache["candles"]


# ---------------------------------------------------------------- dataset
@dataclass
class KData:
    mkt: np.ndarray          # índice del mercado
    minute: np.ndarray       # minuto dentro de la ventana (1..14)
    sec_rem: np.ndarray
    spot: np.ndarray
    strike: np.ndarray
    sigma: np.ndarray
    score: np.ndarray
    comps: dict
    bid: np.ndarray          # mejor bid YES al cierre del minuto (nan si no hay)
    ask: np.ndarray          # mejor ask YES al cierre del minuto
    bid_next: np.ndarray     # un minuto después (para simular retraso)
    ask_next: np.ndarray
    y: np.ndarray
    n_markets: int
    proxy: dict


def _quote_series(candles: list[dict], open_ts: int) -> dict[int, tuple[float, float]]:
    """Minuto -> (bid, ask) con relleno hacia delante."""
    raw = {}
    for c in candles:
        m = (int(c["end_period_ts"]) - open_ts) // 60
        b = c.get("yes_bid", {}).get("close_dollars")
        a = c.get("yes_ask", {}).get("close_dollars")
        raw[m] = (float(b) if b not in (None, "") else np.nan, float(a) if a not in (None, "") else np.nan)
    out, last = {}, (np.nan, np.nan)
    for m in range(1, 16):
        last = raw.get(m, last)
        b, a = last
        out[m] = (b if b and b > 0 else np.nan, a if a and a < 1 else np.nan)
    return out


def build_kdata(markets: list[dict], kcandles: dict, a: CandleArrays, params: SignalParams) -> KData:
    f = feature_series(a.open, a.high, a.low, a.close, a.volume, params)
    score = composite(f, params.weights)
    t0 = int(a.ts[0])
    cols = {k: [] for k in ("mkt", "minute", "sec", "spot", "strike", "sigma", "score", "bid", "ask", "bidn",
                            "askn", "y")}
    comps = {k: [] for k in COMPONENTS}
    proxy_diff, proxy_agree = [], []
    for j, m in enumerate(markets):
        o, c = _ts(m["open_time"]), _ts(m["close_time"])
        strike, y = float(m["floor_strike"]), 1.0 if m["result"].lower() == "yes" else 0.0
        q = _quote_series(kcandles.get(m["ticker"], []), o)
        last_i = (c - 60 - t0) // 60
        if 0 <= last_i < len(a) and m.get("expiration_value"):
            settle_proxy = (a.open[last_i] + a.high[last_i] + a.low[last_i] + a.close[last_i]) / 4
            ev = float(m["expiration_value"])
            proxy_diff.append(abs(settle_proxy / ev - 1) * 1e4)
            proxy_agree.append((settle_proxy >= strike) == (y > 0.5))
        for mi in range(1, 15):
            t = o + 60 * mi
            i = (t - t0) // 60 - 1
            if not params.warmup <= i < len(a):
                continue
            b, k = q[mi]
            bn, kn = q[mi + 1]
            for key, val in (("mkt", j), ("minute", mi), ("sec", c - t), ("spot", a.close[i]), ("strike", strike),
                             ("sigma", f["sigma"][i]), ("score", score[i]), ("bid", b), ("ask", k), ("bidn", bn),
                             ("askn", kn), ("y", y)):
                cols[key].append(val)
            for cc in COMPONENTS:
                comps[cc].append(f[cc][i])
    arr = {k: np.array(v, dtype=float) for k, v in cols.items()}
    pd_ = np.array(proxy_diff)
    proxy = {"n": len(pd_), "bps_mediana": float(np.median(pd_)) if len(pd_) else float("nan"),
             "bps_p95": float(np.percentile(pd_, 95)) if len(pd_) else float("nan"),
             "acuerdo_resultado": float(np.mean(proxy_agree)) if proxy_agree else float("nan")}
    return KData(arr["mkt"].astype(int), arr["minute"].astype(int), arr["sec"], arr["spot"], arr["strike"],
                 arr["sigma"], arr["score"], {k: np.array(v) for k, v in comps.items()}, arr["bid"], arr["ask"],
                 arr["bidn"], arr["askn"], arr["y"], len(markets), proxy)


def model_p(d: KData, vol_mult: float, drift_w: float, avg_s: float = 60.0) -> np.ndarray:
    sig = d.sigma * vol_mult
    return prob_above_vec(d.spot, d.strike, d.sec_rem, sig, drift_w * d.score * sig, avg_s)


# ------------------------------------------------------------- simulación
Rule = Callable[[KData, int, np.ndarray], "tuple[str, float] | None"]


def simulate(d: KData, rule: Rule, p: np.ndarray, minutes: range, delay: bool, fee_rate: float, fee_mult: float,
             mask_markets: np.ndarray | None = None) -> dict:
    """Primera señal de cada mercado -> compra 1 contrato al ask (ahora o 1 min después)."""
    pnls, prices, wins = [], [], 0
    order = np.lexsort((d.minute, d.mkt))
    seen = set()
    for i in order:
        mk = d.mkt[i]
        if mk in seen or d.minute[i] not in minutes:
            continue
        if mask_markets is not None and not mask_markets[mk]:
            continue
        sig = rule(d, i, p)
        if sig is None:
            continue
        side, price = sig
        seen.add(mk)
        if delay:
            price = d.ask_next[i] if side == "yes" else 1 - d.bid_next[i]
            if not np.isfinite(price) or not 0 < price < 1:
                continue
        win = (d.y[i] > 0.5) == (side == "yes")
        pnl = (1.0 if win else 0.0) - price - fee_per_contract(price, 10, fee_rate, fee_mult)
        pnls.append(pnl); prices.append(price); wins += win
    n = len(pnls)
    arr = np.array(pnls)
    t = float(arr.mean() / (arr.std(ddof=1) / math.sqrt(n))) if n > 2 and arr.std() > 0 else float("nan")
    return {"n": n, "acierto": wins / n if n else float("nan"), "precio": float(np.mean(prices)) if n else float("nan"),
            "pnl": float(arr.mean()) if n else float("nan"), "t": t, "total": float(arr.sum()) if n else 0.0}


def fv_rule(min_edge: float, fee_rate: float, fee_mult: float, lo=0.05, hi=0.95) -> Rule:
    def rule(d, i, p):
        best = None
        for side, price, pw in (("yes", d.ask[i], p[i]), ("no", 1 - d.bid[i], 1 - p[i])):
            if not np.isfinite(price) or not lo <= price <= hi:
                continue
            edge = pw - price - fee_per_contract(price, 10, fee_rate, fee_mult)
            if edge >= min_edge and (best is None or edge > best[2]):
                best = (side, price, edge)
        return None if best is None else best[:2]
    return rule


def indicator_rule(thr: float, max_price: float, contrarian: bool = False) -> Rule:
    def rule(d, i, p):
        s = -d.score[i] if contrarian else d.score[i]
        if s >= thr and np.isfinite(d.ask[i]) and d.ask[i] <= max_price:
            return "yes", d.ask[i]
        if s <= -thr and np.isfinite(d.bid[i]) and 1 - d.bid[i] <= max_price:
            return "no", 1 - d.bid[i]
        return None
    return rule


def price_band_rule(lo: float, hi: float) -> Rule:
    """Compra el lado cuyo precio está en [lo, hi] (favorito si lo alto, 'longshot' si lo bajo)."""
    def rule(d, i, p):
        if np.isfinite(d.ask[i]) and lo <= d.ask[i] <= hi:
            return "yes", d.ask[i]
        if np.isfinite(d.bid[i]) and lo <= 1 - d.bid[i] <= hi:
            return "no", 1 - d.bid[i]
        return None
    return rule


def _f(x, nd=3, signed=False):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    return f"{x:+.{nd}f}" if signed else f"{x:.{nd}f}"


def fit_on(d: KData, mask_rows: np.ndarray, avg_s: float) -> tuple[float, float]:
    sub = lambda arr: arr[mask_rows]
    dd = KData(sub(d.mkt), sub(d.minute), sub(d.sec_rem), sub(d.spot), sub(d.strike), sub(d.sigma), sub(d.score),
               {k: sub(v) for k, v in d.comps.items()}, sub(d.bid), sub(d.ask), sub(d.bid_next), sub(d.ask_next),
               sub(d.y), d.n_markets, d.proxy)
    vols = np.round(np.arange(0.6, 1.81, 0.05), 3)
    v = min(vols, key=lambda x: logloss(model_p(dd, x, 0.0, avg_s), dd.y))
    drifts = np.round(np.arange(-0.30, 0.301, 0.01), 3)
    w = min(drifts, key=lambda x: logloss(model_p(dd, v, x, avg_s), dd.y))
    return float(v), float(w)


def run_kalshi_backtest(cfg: Config, kalshi: KalshiClient, feed: PriceFeed, asset: Asset, days: float,
                        max_markets: int = 2000, out_dir: Path | None = None, contracts: int = 10) -> dict:
    params = SignalParams.from_config(cfg.signal, cfg.model)
    markets, kc = load_kalshi_data(cfg, kalshi, asset.series, days, max_markets)
    if len(markets) < 20:
        raise SystemExit(f"Muy pocos mercados liquidados de {asset.series} ({len(markets)})")
    t_min, t_max = _ts(markets[0]["open_time"]), _ts(markets[-1]["close_time"])
    sym = asset.symbol(cfg.feed["source"])
    candles = load_history(feed, sym, t_min - (params.warmup + 120) * 60, t_max + 60, cfg.data_dir / "cache")
    a = CandleArrays.from_candles(candles)
    d = build_kdata(markets, kc, a, params)
    fee_rate, avg_s = cfg.fees["taker_rate"], cfg.model["settlement_avg_seconds"]
    try:
        fee_mult = float(kalshi.get_series(asset.series).get("fee_multiplier") or 1.0)
    except Exception:  # noqa: BLE001
        fee_mult = 1.0

    # Mitad 1 = calibración, mitad 2 = evaluación fuera de muestra
    half = d.n_markets // 2
    rows_train = d.mkt < half
    m_train = np.arange(d.n_markets) < half
    m_test = ~m_train
    vol_m, drift_fit = fit_on(d, rows_train, avg_s)

    p_rw = model_p(d, vol_m, 0.0, avg_s)
    p_ind = model_p(d, vol_m, drift_fit, avg_s)
    p_cfg = model_p(d, cfg.model["vol_multiplier"], cfg.model["drift_weight"], avg_s)
    mid = (d.bid + d.ask) / 2
    ok = np.isfinite(mid)

    days_span = (t_max - t_min) / 86400
    print(f"\n{'=' * 78}\nBacktest con precios REALES de Kalshi · {asset.series} · {d.n_markets} mercados "
          f"({days_span:.1f} días)\n{'=' * 78}")
    print(f"Tasa de 'sube' (YES): {d.y[d.minute == 1].mean():.3f}   comisión: {fee_rate} × {fee_mult}")
    print(f"Proxy {cfg.feed['source']} vs índice de liquidación: diferencia mediana {_f(d.proxy['bps_mediana'], 2)} pb, "
          f"p95 {_f(d.proxy['bps_p95'], 2)} pb; el proxy acierta el resultado en "
          f"{_f(d.proxy['acuerdo_resultado'] * 100, 1)} % de los mercados")
    print(f"Calibrado en la 1ª mitad: vol_multiplier={vol_m:.2f} drift_weight={drift_fit:+.2f}")

    print("\n1) ¿Quién predice mejor? Brier (más bajo = mejor), solo 2ª mitad")
    print(f"   {'min':>3s} {'N':>5s} {'mercado':>8s} {'modelo RW':>9s} {'modelo+ind':>10s} {'spread':>7s}")
    test_rows = ~rows_train & ok
    for mi in (2, 4, 6, 8, 10, 12, 14):
        mk = test_rows & (d.minute == mi)
        if mk.sum() < 5:
            continue
        print(f"   {mi:3d} {mk.sum():5d} {brier(mid[mk], d.y[mk]):8.4f} {brier(p_rw[mk], d.y[mk]):9.4f} "
              f"{brier(p_ind[mk], d.y[mk]):10.4f} {np.nanmean((d.ask - d.bid)[mk]):7.3f}")
    allm = test_rows
    print(f"   {'tot':>3s} {allm.sum():5d} {brier(mid[allm], d.y[allm]):8.4f} {brier(p_rw[allm], d.y[allm]):9.4f} "
          f"{brier(p_ind[allm], d.y[allm]):10.4f}")

    print("\n   Calibración del precio de mercado (todas las filas): ¿paga lo que cotiza?")
    print(f"   {'precio YES':>10s} {'N':>6s} {'real':>6s} {'sesgo':>7s}")
    for lo in np.arange(0, 1, 0.1):
        mk = ok & (mid >= lo) & (mid < lo + 0.1)
        if mk.sum() >= 20:
            print(f"   {lo:4.1f}-{lo + 0.1:3.1f} {mk.sum():6d} {d.y[mk].mean():6.3f} {d.y[mk].mean() - mid[mk].mean():+7.3f}")

    strategies: list[tuple[str, Rule, np.ndarray, range]] = []
    early = range(2, 14)
    for e in (0.03, 0.05, 0.08, 0.12):
        strategies.append((f"Valor justo sin indicador, ventaja≥{e:.2f}", fv_rule(e, fee_rate, fee_mult), p_rw, early))
    strategies.append((f"Valor justo + indicador calibrado ({drift_fit:+.2f}), ≥0.05",
                       fv_rule(0.05, fee_rate, fee_mult), p_ind, early))
    strategies.append((f"Valor justo + tu config ({cfg.model['drift_weight']:+.2f}), ≥{cfg.strategy['min_edge']:.2f}",
                       fv_rule(cfg.strategy["min_edge"], fee_rate, fee_mult), p_cfg, early))
    thr, cap = cfg.strategy["indicator_threshold"], cfg.strategy["indicator_max_price"]
    strategies.append((f"Indicador puro (tendencia), |score|≥{thr}", indicator_rule(thr, cap), p_rw, early))
    strategies.append((f"Indicador al revés (contrarian), |score|≥{thr}", indicator_rule(thr, cap, True), p_rw, early))
    strategies.append(("Favorito 0.80-0.95 a partir del min 10", price_band_rule(0.80, 0.95), p_rw, range(10, 14)))
    strategies.append(("Longshot 0.05-0.20 a partir del min 10", price_band_rule(0.05, 0.20), p_rw, range(10, 14)))
    strategies.append(("Siempre YES en el min 2 (referencia)", lambda d_, i, p_: ("yes", d_.ask[i])
                       if np.isfinite(d_.ask[i]) else None, p_rw, range(2, 3)))

    print("\n2) Estrategias (1 operación por mercado, PnL en $ por contrato tras comisiones). Columnas:")
    print("   'inst.' = compra al ask del mismo minuto · '+1min' = compra 1 minuto después (latencia realista)")
    print("   'fuera' = solo 2ª mitad (fuera de muestra) · t = estadístico t (|t|<2 ≈ indistinguible de suerte)")
    hdr = f"   {'estrategia':52s} {'ops':>5s} {'acierto':>7s} {'precio':>6s} {'PnL inst.':>9s} {'t':>5s} " \
          f"{'PnL +1min':>9s} {'t':>5s} {'PnL fuera':>9s}"
    print(hdr)
    results = {}
    for name, rule, p, mins in strategies:
        r0 = simulate(d, rule, p, mins, False, fee_rate, fee_mult)
        r1 = simulate(d, rule, p, mins, True, fee_rate, fee_mult)
        rt = simulate(d, rule, p, mins, True, fee_rate, fee_mult, m_test)
        results[name] = {"inst": r0, "delay": r1, "test_delay": rt}
        print(f"   {name[:52]:52s} {r0['n']:5d} {_f(r0['acierto'], 2):>7s} {_f(r0['precio'], 2):>6s} "
              f"{_f(r0['pnl'], 4, True):>9s} {_f(r0['t'], 1, True):>5s} {_f(r1['pnl'], 4, True):>9s} "
              f"{_f(r1['t'], 1, True):>5s} {_f(rt['pnl'], 4, True):>9s}")
    # Probar muchas estrategias y quedarse con la mejor fabrica "ganadores" por azar: exige
    # PnL > 0 con |t| >= 2 tanto con retraso como fuera de muestra.
    robust = [(n, r) for n, r in results.items()
              if r["delay"]["n"] >= 30 and r["delay"]["pnl"] > 0 and r["delay"]["t"] >= 2
              and r["test_delay"]["pnl"] > 0]
    if robust:
        print("\n   Estrategias con ventaja estadística (t≥2 con retraso y positivas fuera de muestra):")
        for n, r in robust:
            print(f"   - {n}: {r['delay']['pnl']:+.4f} $/contrato → {r['delay']['total'] * contracts:+.2f} $ "
                  f"con {contracts} contratos en {r['delay']['n']} operaciones")
    else:
        print("\n   Ninguna estrategia muestra ventaja estadística (PnL > 0 con t ≥ 2 tras retraso y fuera de "
              "muestra). Los positivos sueltos son compatibles con el azar.")

    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"backtest_kalshi_{asset.name}.csv"
        cols = ["mkt", "minute", "sec_rem", "spot", "strike", "sigma", "score", "bid", "ask", "bid_next",
                "ask_next", "y"]
        with path.open("w") as fh:
            fh.write(",".join(cols + ["p_rw", "p_ind"]) + "\n")
            for i in range(len(d.y)):
                fh.write(",".join(str(getattr(d, c)[i]) for c in cols) + f",{p_rw[i]:.5f},{p_ind[i]:.5f}\n")
        print(f"   Filas guardadas en {path}")
    return {"markets": d.n_markets, "proxy": d.proxy, "vol_multiplier": vol_m, "drift_weight": drift_fit,
            "results": results}
