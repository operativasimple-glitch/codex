"""Backtest de TU indicador de TradingView contra los precios reales de Kalshi.

Entrada: un CSV exportado de TradingView, de uno de estos dos tipos:

* **Datos del gráfico** (menú del gráfico → "Exportar datos del gráfico"): columnas
  time, open, high, low, close y una por cada plot de tus indicadores.
* **Lista de operaciones** del Probador de estrategias: columnas tipo "Type"
  ("Entry long", "Exit short"...) y "Date/Time".

Cada señal "sube" se simula como compra de YES y cada "baja" como compra de NO en el
mercado de 15 min abierto en ese momento, al ask real de Kalshi de ese minuto y
con comisiones.
"""

from __future__ import annotations

import collections
import csv
import math
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from .config import Config
from .kalshi import KalshiClient
from .kalshi_backtest import _quote_series, _ts, load_kalshi_data
from .model import fee_per_contract
from .tradingview import normalize_asset, parse_direction

TIME_NAMES = ("time", "date/time", "datetime", "date", "fecha", "fecha/hora", "timestamp", "fecha y hora")
SIGNAL_NAMES = ("señal", "senal", "signal", "kalshi", "kalshi signal", "señal kalshi")
PAIRS = (("buy", "sell"), ("long", "short"), ("compra", "venta"), ("sube", "baja"), ("up", "down"),
         ("comprar", "vender"), ("bull", "bear"))


@dataclass
class Signal:
    ts: float           # momento en que la señal se conoce (UTC)
    direction: int      # +1 sube, -1 baja
    raw: str = ""


@dataclass
class Trade:
    ts: float
    ticker: str
    direction: int
    minute: int
    price: float
    fee: float
    win: bool

    @property
    def pnl(self) -> float:
        return (1.0 if self.win else 0.0) - self.price - self.fee


def _num(v) -> float | None:
    v = (v or "").strip()
    if v == "" or v.lower() in ("nan", "na", "null", "none", "∅", "n/a"):
        return None
    try:
        return float(v)
    except ValueError:
        if "," in v and "." not in v:
            try:
                return float(v.replace(",", "."))
            except ValueError:
                return None
        return None


TIME_FORMATS = ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d %H:%M:%S", "%d/%m/%Y %H:%M",
                "%d/%m/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%b %d, %Y, %H:%M", "%b %d, %Y %H:%M", "%d %b %Y %H:%M")


def parse_time(v: str, tz: ZoneInfo | None) -> float:
    v = (v or "").strip()
    n = _num(v)
    if n is not None:
        return n / 1000.0 if n > 1e11 else n
    try:
        dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        for f in TIME_FORMATS:
            try:
                dt = datetime.strptime(v, f)
                break
            except ValueError:
                continue
        else:
            raise ValueError(f"fecha no reconocida: {v!r}")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz or timezone.utc)
    return dt.timestamp()


def _find(headers: list[str], names) -> str | None:
    low = {h.lower().strip(): h for h in headers}
    for n in names:
        if n in low:
            return low[n]
    return None


def read_tv_csv(path: Path, column: str | None = None, buy_column: str | None = None,
                sell_column: str | None = None, threshold: float = 0.0, mode: str = "change",
                tz: str | None = None) -> tuple[list[Signal], dict]:
    text = path.read_text(encoding="utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    if not rows:
        raise SystemExit(f"{path} está vacío")
    headers = [h for h in rows[0].keys() if h is not None]
    zone = ZoneInfo(tz) if tz else None
    tcol = _find(headers, TIME_NAMES) or next((h for h in headers if re.search(r"time|date|fecha", h, re.I)), None)
    if not tcol:
        raise SystemExit(f"No encuentro la columna de fecha/hora. Columnas: {', '.join(headers)}")
    is_chart = _find(headers, ("close",)) is not None

    # ¿Cómo se lee la señal?
    how = None
    if buy_column or sell_column:
        how = ("pair", buy_column, sell_column)
    elif column:
        if column not in headers:
            raise SystemExit(f"La columna '{column}' no existe. Columnas: {', '.join(headers)}")
        how = ("single", column)
    else:
        type_col = _find(headers, ("type", "tipo"))
        sc = _find(headers, SIGNAL_NAMES)
        if type_col and not is_chart:
            # Lista de operaciones del Probador de estrategias: la dirección está en "Type"
            # ("Entry long"...); su columna "Signal" es solo el nombre de la orden.
            how = ("single", type_col)
        elif sc:
            how = ("single", sc)
        else:
            for b, s in PAIRS:
                bc, scl = _find(headers, (b,)), _find(headers, (s,))
                if bc and scl:
                    how = ("pair", bc, scl)
                    break
    if how is None:
        raise SystemExit("No sé qué columna es tu señal. Usa --column NOMBRE (o --buy-column y --sell-column). "
                         f"Columnas del archivo: {', '.join(headers)}")

    times, dirs, raws = [], [], []
    for r in rows:
        try:
            t = parse_time(r[tcol], zone)
        except (ValueError, TypeError):
            continue
        if how[0] == "pair":
            bv = _num(r.get(how[1]) or "") if how[1] else None
            sv = _num(r.get(how[2]) or "") if how[2] else None
            up = bv is not None and bv != 0
            down = sv is not None and sv != 0
            d = 1 if up and not down else -1 if down and not up else 0
            raw = f"{how[1]}={r.get(how[1])} {how[2]}={r.get(how[2])}"
        else:
            raw = (r.get(how[1]) or "").strip()
            n = _num(raw)
            if n is not None and threshold > 0:
                d = 1 if n >= threshold else -1 if n <= -threshold else 0
            else:
                d = parse_direction(n if n is not None else raw)
        times.append(t); dirs.append(d); raws.append(raw)

    order = np.argsort(times)
    times = [times[i] for i in order]; dirs = [dirs[i] for i in order]; raws = [raws[i] for i in order]
    bar = 0.0
    if is_chart and len(times) > 2:
        diffs = np.diff(times)
        diffs = diffs[diffs > 0]
        bar = float(np.median(diffs)) if len(diffs) else 0.0

    signals, prev = [], 0
    for t, d, raw in zip(times, dirs, raws):
        fire = d != 0 and (mode == "state" or d != prev)
        prev = d
        if fire:
            # En datos del gráfico la vela se marca con su hora de APERTURA: la señal se conoce al cerrar.
            signals.append(Signal(t + bar, d, raw))
    info = {"filas": len(rows), "columna_tiempo": tcol, "lectura": how, "datos_grafico": is_chart,
            "vela_segundos": bar, "señales": len(signals)}
    return signals, info


def simulate_tv(signals: list[Signal], markets: list[dict], kcandles: dict, fee_rate: float = 0.07,
                fee_mult: float = 1.0, delay: float = 5.0, min_price: float = 0.02, max_price: float = 0.98,
                min_remaining: float = 45.0, one_per_market: bool = True) -> tuple[list[Trade], collections.Counter]:
    by_open = {_ts(m["open_time"]): m for m in markets}
    skipped: collections.Counter = collections.Counter()
    trades: list[Trade] = []
    used: set[str] = set()
    quotes_cache: dict[str, dict] = {}
    for s in signals:
        e = s.ts + delay
        open_ts = int(e - e % 900)
        m = by_open.get(open_ts)
        if m is None:
            skipped["sin mercado de Kalshi en esa hora"] += 1
            continue
        close_ts = _ts(m["close_time"])
        if close_ts - e < min_remaining:
            skipped[f"menos de {min_remaining:.0f}s para el cierre"] += 1
            continue
        if one_per_market and m["ticker"] in used:
            skipped["ya había apuesta en esa ventana"] += 1
            continue
        if m["ticker"] not in quotes_cache:
            quotes_cache[m["ticker"]] = _quote_series(kcandles.get(m["ticker"], []), open_ts)
        minute = max(1, math.ceil((e - open_ts) / 60))
        bid, ask = quotes_cache[m["ticker"]][min(minute, 15)]
        price = ask if s.direction > 0 else (1 - bid if np.isfinite(bid) else float("nan"))
        if not np.isfinite(price):
            skipped["sin precio en el libro"] += 1
            continue
        if not min_price <= price <= max_price:
            skipped[f"precio fuera de [{min_price}, {max_price}]"] += 1
            continue
        used.add(m["ticker"])
        win = (m["result"].lower() == "yes") == (s.direction > 0)
        trades.append(Trade(s.ts, m["ticker"], s.direction, minute, price,
                            fee_per_contract(price, 10, fee_rate, fee_mult), win))
    return trades, skipped


def summarize(trades: list[Trade]) -> dict:
    if not trades:
        return {"n": 0}
    pnl = np.array([t.pnl for t in trades])
    n = len(trades)
    hit = float(np.mean([t.win for t in trades]))
    price = float(np.mean([t.price for t in trades]))
    tstat = float(pnl.mean() / (pnl.std(ddof=1) / math.sqrt(n))) if n > 2 and pnl.std() > 0 else float("nan")
    return {"n": n, "acierto": hit, "precio": price, "ventaja": hit - price,
            "comision": float(np.mean([t.fee for t in trades])), "pnl": float(pnl.mean()), "t": tstat,
            "total": float(pnl.sum())}


def _line(name: str, r: dict, contracts: int) -> str:
    if not r.get("n"):
        return f"   {name:26s} {'0':>5s}"
    t = "—" if not math.isfinite(r["t"]) else f"{r['t']:+.1f}"
    return (f"   {name:26s} {r['n']:5d} {r['acierto']:8.1%} {r['precio']:8.3f} {r['ventaja']:+8.3f} "
            f"{r['pnl']:+9.4f} {t:>6s} {r['total'] * contracts:+10.2f}")


def run_tv_backtest(cfg: Config, kalshi: KalshiClient, csv_path: Path, asset_name: str | None, column=None,
                    buy_column=None, sell_column=None, threshold=0.0, mode="change", tz=None, delay=5.0,
                    min_price=0.02, max_price=0.98, contracts=10) -> dict:
    if not asset_name:
        stem = csv_path.stem.split(",")[0]
        asset_name = normalize_asset(stem.split("_")[-1] if "_" in stem else stem)
    asset = next((a for a in cfg.assets if a.name == asset_name.upper()), None)
    if asset is None:
        raise SystemExit(f"Activo '{asset_name}' no configurado. Usa --asset BTC (o ETH, SOL, XRP...).")
    signals, info = read_tv_csv(csv_path, column, buy_column, sell_column, threshold, mode, tz)
    print(f"\n=== Backtest de tu indicador de TradingView en Kalshi · {asset.name} ({asset.series}) ===")
    kind = (f"datos del gráfico, vela de {int(info['vela_segundos'])} s" if info["datos_grafico"]
            else "lista de operaciones / alertas")
    cols = " + ".join(c for c in info["lectura"][1:] if c)
    print(f"Archivo: {csv_path.name} · {info['filas']} filas · tiempo en '{info['columna_tiempo']}' · "
          f"señal en '{cols}' · {kind}")
    if not signals:
        raise SystemExit("No encontré ninguna señal (sube/baja) en el archivo.")
    t0, t1 = signals[0].ts, signals[-1].ts
    fmt = lambda t: datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"Señales: {len(signals)} ({sum(s.direction > 0 for s in signals)} sube / "
          f"{sum(s.direction < 0 for s in signals)} baja) entre {fmt(t0)} y {fmt(t1)}")

    days = (time.time() - t0) / 86400 + 0.5
    markets, kc = load_kalshi_data(cfg, kalshi, asset.series, days, int(days * 96) + 200)
    markets = [m for m in markets if t0 - 900 <= _ts(m["open_time"]) <= t1 + 900]
    try:
        fee_mult = float(kalshi.get_series(asset.series).get("fee_multiplier") or 1.0)
    except Exception:  # noqa: BLE001
        fee_mult = 1.0
    trades, skipped = simulate_tv(signals, markets, kc, cfg.fees["taker_rate"], fee_mult, delay, min_price,
                                  max_price, cfg.strategy["min_seconds_remaining"])
    print(f"Mercados de Kalshi en ese periodo: {len(markets)} · apuestas simuladas: {len(trades)} "
          f"(retraso de ejecución {delay:.0f}s)")
    for reason, n in skipped.most_common():
        print(f"   descartadas: {n:5d} · {reason}")
    if not trades:
        raise SystemExit("Ninguna señal coincidió con un mercado de Kalshi operable.")

    hdr = (f"\n   {'':26s} {'ops':>5s} {'acierto':>8s} {'precio':>8s} {'ventaja':>8s} {'PnL/contr':>9s} "
           f"{'t':>6s} {'PnL x' + str(contracts):>10s}")
    print(hdr)
    print(_line("TOTAL", summarize(trades), contracts))
    print(_line("señales SUBE (compra YES)", summarize([t for t in trades if t.direction > 0]), contracts))
    print(_line("señales BAJA (compra NO)", summarize([t for t in trades if t.direction < 0]), contracts))
    for lo, hi in ((1, 5), (6, 10), (11, 15)):
        print(_line(f"minuto {lo}-{hi} de la ventana", summarize([t for t in trades if lo <= t.minute <= hi]), contracts))
    for lo, hi, name in ((0, 0.4, "precio < 0,40"), (0.4, 0.6, "precio 0,40-0,60"), (0.6, 1.01, "precio > 0,60")):
        print(_line(name, summarize([t for t in trades if lo <= t.price < hi]), contracts))
    half = len(trades) // 2
    first, second = summarize(trades[:half]), summarize(trades[half:])
    print(_line("1ª mitad del periodo", first, contracts))
    print(_line("2ª mitad del periodo", second, contracts))

    tot = summarize(trades)
    print("\n   'acierto' solo no basta: si aciertas el 70 % pagando 0,72 $ pierdes. Lo que cuenta es")
    print("   'ventaja' = acierto − precio medio pagado, y que supere la comisión (~1-2 ¢).")
    if tot["n"] < 50:
        verdict = "Muy pocas apuestas para sacar conclusiones: exporta un periodo más largo."
    elif tot["pnl"] > 0 and tot["t"] >= 2 and first.get("pnl", 0) > 0 and second.get("pnl", 0) > 0:
        verdict = ("Tu indicador muestra ventaja estadística sobre el precio de Kalshi en este periodo. "
                   "Siguiente paso: modo papel varias semanas antes de arriesgar dinero.")
    elif tot["pnl"] > 0:
        verdict = "Resultado positivo pero NO se distingue del azar (t < 2 o una mitad negativa)."
    else:
        verdict = "Con este indicador habrías perdido dinero frente a los precios reales de Kalshi."
    print(f"\n   VEREDICTO: {verdict}")

    out = cfg.data_dir / f"backtest_tv_{asset.name}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["senal_utc", "ticker", "direccion", "minuto", "precio", "comision", "gana", "pnl"])
        for t in trades:
            w.writerow([fmt(t.ts), t.ticker, "sube" if t.direction > 0 else "baja", t.minute, round(t.price, 4),
                        round(t.fee, 4), int(t.win), round(t.pnl, 4)])
    print(f"   Detalle de cada apuesta en {out}")
    return {"info": info, "summary": tot, "skipped": dict(skipped), "trades": len(trades)}
