"""Bucle principal: busca el mercado de 15 min abierto de cada activo, calcula la
probabilidad justa con el indicador y opera cuando hay ventaja tras comisiones."""

from __future__ import annotations

import collections
import csv
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .config import Asset, Config
from .feeds import CandleArrays, PriceFeed, make_feed
from .indicators import SignalParams, Snapshot, latest
from .kalshi import KalshiClient, KalshiError
from .ledger import Fill, Ledger, RiskManager
from .model import prob_yes, strike_of, taker_fee
from .strategy import Decision, Quote, evaluate, size_order
from .tradingview import SignalStore, start_server

log = logging.getLogger(__name__)


def parse_ts(value: str) -> float:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


@dataclass
class AssetState:
    market: dict | None = None
    candles: CandleArrays | None = None
    candles_at: float = 0.0
    spots: collections.deque = field(default_factory=lambda: collections.deque(maxlen=200))
    last_log: float = 0.0
    warned: set = field(default_factory=set)


@dataclass
class Evaluation:
    asset: str
    ticker: str
    sec_elapsed: float
    sec_remaining: float
    spot: float
    strike: float
    snapshot: Snapshot
    score: float
    score_source: str
    p_yes: float
    quote: Quote
    decision: Decision
    signal_id: int = 0          # id de la alerta de TradingView usada (0 = ninguna)


class Bot:
    def __init__(self, cfg: Config, live: bool = False, kalshi: KalshiClient | None = None,
                 feed: PriceFeed | None = None):
        self.cfg = cfg
        self.live = live
        self.mode = "live" if live else "paper"
        # En papel leemos los datos públicos de producción (los mercados de 15 min reales);
        # general.environment solo decide a qué entorno van las órdenes reales.
        self.kalshi = kalshi or KalshiClient(
            environment=cfg.general["environment"] if live else "prod",
            key_id=cfg.kalshi["key_id"] if live else "",
            private_key_path=cfg.kalshi["private_key_path"] if live else "",
            base_url=cfg.kalshi["base_url"],
        )
        if live and not self.kalshi.authenticated:
            raise SystemExit("Modo real sin credenciales: define KALSHI_API_KEY_ID y KALSHI_PRIVATE_KEY_PATH")
        self.feed = feed or make_feed(cfg.feed["source"])
        self.params = SignalParams.from_config(cfg.signal, cfg.model)
        data = cfg.data_dir
        data.mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger.load(data / f"ledger_{self.mode}.json")
        self.trades_csv = data / f"trades_{self.mode}.csv"
        self.risk = RiskManager(cfg.risk, self.ledger, Path(cfg.risk["kill_switch_file"]))
        self.state: dict[str, AssetState] = {a.name: AssetState() for a in cfg.enabled_assets()}
        self.fee_mult: dict[str, float] = {}
        self.tv_store = SignalStore()
        self._balance = (0.0, 0.0)  # (valor, momento)
        self._last_settle_check: dict[str, float] = {}
        self._used_signals: set[int] = set()   # alertas de TradingView que ya generaron apuesta
        self._reported_signals: set[int] = set()

    # ------------------------------------------------------------ utilidades
    def fee_multiplier(self, series: str) -> float:
        if not self.cfg.fees["use_series_multiplier"]:
            return 1.0
        if series not in self.fee_mult:
            try:
                s = self.kalshi.get_series(series)
                self.fee_mult[series] = float(s.get("fee_multiplier") or 1.0)
                log.info("Serie %s: fee_type=%s fee_multiplier=%s", series, s.get("fee_type"), s.get("fee_multiplier"))
            except Exception as exc:  # noqa: BLE001
                log.warning("No pude leer la serie %s (%s); uso multiplicador 1.0", series, exc)
                self.fee_mult[series] = 1.0
        return self.fee_mult[series]

    def bankroll(self) -> float:
        if not self.live:
            return self.ledger.paper_cash(self.cfg.general["paper_bankroll"])
        value, at = self._balance
        if time.time() - at > 60:
            bal = self.kalshi.get_balance()
            value = float(bal.get("balance", 0)) / 100.0
            self._balance = (value, time.time())
        return value

    def current_market(self, asset: Asset, st: AssetState, now: float) -> dict | None:
        m = st.market
        if m and parse_ts(m["open_time"]) <= now < parse_ts(m["close_time"]):
            return m
        markets = self.kalshi.get_markets(series_ticker=asset.series, status="open", limit=50)
        live = [x for x in markets if parse_ts(x["open_time"]) <= now < parse_ts(x["close_time"])]
        st.market = min(live, key=lambda x: parse_ts(x["close_time"])) if live else None
        if st.market:
            key = ("rules", asset.series)
            if key not in st.warned:
                st.warned.add(key)
                log.info("[%s] Reglas: %s", asset.name, st.market.get("rules_primary", "")[:400])
        return st.market

    def refresh_candles(self, asset: Asset, st: AssetState, now: float) -> CandleArrays:
        fresh = now - st.candles_at < self.cfg.feed["candle_refresh_seconds"]
        if st.candles is None or not fresh:
            sym = asset.symbol(self.cfg.feed["source"])
            st.candles = CandleArrays.from_candles(self.feed.recent(sym, self.cfg.feed["history_minutes"]))
            st.candles_at = now
        return st.candles

    def pick_score(self, asset: Asset, local: float, window_open: float) -> tuple[float | None, str, int]:
        src = self.cfg.signal["source"]
        if src == "local":
            return local, "local", 0
        tv = self.tv_store.get(asset.name, self.cfg.signal["tradingview_max_age_seconds"])
        if tv is not None and tv.received < window_open:
            tv = None                     # cada alerta solo vale para la ventana en la que llega
        if src == "tradingview":
            if tv is None:
                return None, "tradingview (sin alerta en esta ventana)", 0
            return tv.score, f"tradingview #{tv.id}", tv.id
        if tv is None:
            return local, "local (sin TradingView)", 0
        return (local + tv.score) / 2.0, "local+tradingview", 0

    # -------------------------------------------------------------- evaluar
    def evaluate_asset(self, asset: Asset, now: float | None = None) -> Evaluation | None:
        now = now or time.time()
        st = self.state.setdefault(asset.name, AssetState())
        market = self.current_market(asset, st, now)
        if not market:
            log.debug("[%s] sin mercado abierto", asset.name)
            return None
        m = self.kalshi.get_market(market["ticker"])   # precios frescos
        strike = strike_of(m)
        if strike is None:
            if ("strike", m["ticker"]) not in st.warned:
                st.warned.add(("strike", m["ticker"]))
                log.warning("[%s] %s sin strike todavía (strike_type=%s)", asset.name, m["ticker"], m.get("strike_type"))
            return None
        sym = asset.symbol(self.cfg.feed["source"])
        candles = self.refresh_candles(asset, st, now)
        spot = self.feed.spot(sym)
        st.spots.append((now, spot))
        snap = latest(candles, self.params)

        close_ts, open_ts = parse_ts(m["close_time"]), parse_ts(m["open_time"])
        sec_remaining, sec_elapsed = close_ts - now, now - open_ts
        dist = abs(spot / strike - 1.0)
        if dist > self.cfg.model["max_strike_distance"]:
            log.warning("[%s] spot %.4f y strike %.4f difieren %.1f%%: ¿símbolo equivocado?",
                        asset.name, spot, strike, dist * 100)
            return None

        score, source, signal_id = self.pick_score(asset, snap.score, open_ts)
        mcfg = self.cfg.model
        sigma = max(snap.sigma * mcfg["vol_multiplier"], mcfg["vol_floor"])
        drift = mcfg["drift_weight"] * (score or 0.0) * sigma
        avg_s = mcfg["settlement_avg_seconds"]
        window = [p for t, p in st.spots if t >= close_ts - avg_s]
        observed = sum(window) / len(window) if window and sec_remaining < avg_s else None
        p = prob_yes(m, spot, sec_remaining, sigma, drift, avg_s, observed)
        if p is None:
            log.warning("[%s] strike_type '%s' no soportado", asset.name, m.get("strike_type"))
            return None

        quote = Quote.from_market(m)
        mult = self.fee_multiplier(asset.series)
        decision = evaluate(p, score or 0.0, quote, sec_elapsed, sec_remaining, self.cfg.strategy,
                            self.cfg.fees["taker_rate"], mult)
        if score is None:
            decision = Decision("none", p_yes=p, reasons=[f"sin señal: {source}"])
        elif signal_id and signal_id in self._used_signals:
            decision = Decision("none", p_yes=p, reasons=[f"alerta #{signal_id} ya usada"])
        return Evaluation(asset.name, m["ticker"], sec_elapsed, sec_remaining, spot, strike, snap,
                          score or 0.0, source, p, quote, decision, signal_id)

    # -------------------------------------------------------------- ejecutar
    def execute(self, asset: Asset, ev: Evaluation) -> Fill | None:
        d = ev.decision
        why = self.risk.can_trade_market(ev.ticker, d.side)
        if why:
            log.info("[%s] %s: no opero (%s)", asset.name, d.action, why)
            return None
        rate, mult = self.cfg.fees["taker_rate"], self.fee_multiplier(asset.series)
        n = size_order(d, self.cfg.risk, self.bankroll(), self.ledger.spent_on_market(ev.ticker),
                       self.ledger.open_cost(), rate, mult)
        if n < 1:
            log.info("[%s] %s: tamaño 0 por límites de riesgo/saldo", asset.name, d.action)
            return None
        close_ts = parse_ts(self.state[asset.name].market["close_time"])

        if not self.live:
            fill = Fill(ev.ticker, asset.name, d.side, n, d.price, taker_fee(d.price, n, rate, mult), time.time(),
                        close_ts, "paper", ev.p_yes, d.edge, ev.score)
        else:
            # V2: bid = comprar YES al precio YES; ask = vender YES (comprar NO) al precio YES = 1 - coste NO.
            side, yes_price = ("bid", d.price) if d.side == "yes" else ("ask", round(1.0 - d.price, 4))
            try:
                resp = self.kalshi.create_order(ev.ticker, side, yes_price, n, "immediate_or_cancel")
            except KalshiError as exc:
                log.error("[%s] orden rechazada: %s", asset.name, exc)
                return None
            filled = float(resp.get("fill_count") or 0)
            if filled <= 0:
                log.info("[%s] orden IOC sin ejecutar (el precio se movió)", asset.name)
                return None
            avg_yes = float(resp.get("average_fill_price") or yes_price)
            price = avg_yes if d.side == "yes" else 1.0 - avg_yes
            fee_avg = resp.get("average_fee_paid")
            fee = float(fee_avg) * filled if fee_avg is not None else taker_fee(price, filled, rate, mult)
            fill = Fill(ev.ticker, asset.name, d.side, filled, price, fee, time.time(), close_ts, "live",
                        ev.p_yes, d.edge, ev.score, order_id=resp.get("order_id", ""))
        self.ledger.add(fill)
        if ev.signal_id:
            self._used_signals.add(ev.signal_id)
        log.info("[%s] %s %s x%g a %.2f (p_yes=%.3f, ventaja=%+.3f, comisión=%.2f) [%s]",
                 asset.name, "COMPRA YES (sube)" if d.side == "yes" else "COMPRA NO (baja)", ev.ticker,
                 fill.count, fill.price, ev.p_yes, d.edge, fill.fee, self.mode)
        return fill

    # ------------------------------------------------------------- liquidar
    def settle_positions(self) -> None:
        now = time.time()
        pending = {f.ticker for f in self.ledger.open_fills()
                   if f.close_ts + self.cfg.general["settle_delay_seconds"] <= now}
        for ticker in pending:
            if now - self._last_settle_check.get(ticker, 0) < 15:
                continue
            self._last_settle_check[ticker] = now
            try:
                m = self.kalshi.get_market(ticker)
            except KalshiError as exc:
                if exc.status != 404:
                    raise
                m = self.kalshi.get_historical_market(ticker)
            result = (m.get("result") or "").lower()
            if result in ("yes", "no", "void"):
                for f in self.ledger.settle(ticker, result, self.trades_csv):
                    log.info("[%s] LIQUIDADO %s: resultado %s, PnL %+.2f $", f.asset, ticker, result.upper(), f.pnl)
                log.info("Resumen %s: %s", self.mode, self.ledger.stats())

    # ------------------------------------------------------------ registros
    def log_signal(self, ev: Evaluation) -> None:
        path = self.cfg.data_dir / f"signals_{datetime.now(timezone.utc):%Y%m%d}.csv"
        new = not path.exists()
        with path.open("a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["utc", "asset", "ticker", "sec_remaining", "spot", "strike", "sigma", "score",
                            "source", "p_yes", "yes_bid", "yes_ask", "action", "edge", "reasons"])
            w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), ev.asset, ev.ticker,
                        round(ev.sec_remaining), ev.spot, ev.strike, round(ev.snapshot.sigma, 6),
                        round(ev.score, 4), ev.score_source, round(ev.p_yes, 4), ev.quote.yes_bid,
                        ev.quote.yes_ask, ev.decision.action, round(ev.decision.edge, 4),
                        "; ".join(ev.decision.reasons)])

    def describe(self, ev: Evaluation) -> str:
        q = ev.quote
        fmt = lambda v: "--" if v is None else f"{v:.2f}"
        return (f"[{ev.asset}] {ev.ticker} quedan {ev.sec_remaining:4.0f}s | spot {ev.spot:.4f} vs strike "
                f"{ev.strike:.4f} | score {ev.score:+.2f} ({ev.score_source}) | P(sube) {ev.p_yes:.3f} | "
                f"YES {fmt(q.yes_bid)}/{fmt(q.yes_ask)} NO ask {fmt(q.no_ask)} | "
                f"{ev.decision.action}{' ' + '; '.join(ev.decision.reasons) if ev.decision.reasons else ''}")

    # ---------------------------------------------------------------- bucle
    def step(self) -> None:
        self.settle_positions()
        halted = self.risk.halted()
        for asset in self.cfg.enabled_assets():
            try:
                ev = self.evaluate_asset(asset)
            except Exception as exc:  # noqa: BLE001 - un activo no debe tumbar el bot
                log.exception("[%s] error evaluando: %s", asset.name, exc)
                continue
            if ev is None:
                continue
            st = self.state[asset.name]
            act = ev.decision.action != "none"
            new_alert = bool(ev.signal_id) and ev.signal_id not in self._reported_signals
            if new_alert:
                self._reported_signals.add(ev.signal_id)
                if not act:
                    log.info("[%s] Alerta #%d recibida pero NO se apuesta: %s", asset.name, ev.signal_id,
                             "; ".join(ev.decision.reasons) or "sin precio operable")
            if act or new_alert or time.time() - st.last_log >= self.cfg.general["signal_log_seconds"]:
                st.last_log = time.time()
                log.info(self.describe(ev))
                self.log_signal(ev)
            if act:
                if halted:
                    log.warning("Bot detenido: %s", halted)
                else:
                    self.execute(asset, ev)
                if ev.signal_id:
                    self._used_signals.add(ev.signal_id)   # un solo intento por alerta

    def run(self) -> None:
        if self.cfg.signal["source"] in ("tradingview", "both"):
            start_server(self.tv_store, self.cfg.signal["webhook_host"], self.cfg.signal["webhook_port"],
                         self.cfg.signal["webhook_secret"])
        if self.live:
            log.warning("MODO REAL en %s. Saldo: %.2f $", self.cfg.general["environment"], self.bankroll())
        else:
            log.info("Modo papel (sin dinero real). Bankroll simulado: %.2f $", self.bankroll())
        log.info("Activos: %s | estrategia %s | señal %s", ", ".join(self.state), self.cfg.strategy["type"],
                 self.cfg.signal["source"])
        while True:
            t0 = time.time()
            try:
                self.step()
            except KeyboardInterrupt:
                raise
            except Exception as exc:  # noqa: BLE001
                log.exception("Error en el bucle: %s", exc)
            wait = max(0.5, self.cfg.general["poll_seconds"] - (time.time() - t0))
            if self.cfg.signal["source"] in ("tradingview", "both"):
                self.tv_store.wait(wait)        # se despierta en cuanto llega una alerta
            else:
                time.sleep(wait)
