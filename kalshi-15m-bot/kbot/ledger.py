"""Registro de posiciones del bot (papel o real), liquidación y control de riesgo."""

from __future__ import annotations

import csv
import json
import logging
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass
class Fill:
    ticker: str
    asset: str
    side: str               # yes | no
    count: float
    price: float            # coste medio por contrato del lado comprado
    fee: float              # comisión total
    ts: float
    close_ts: float
    mode: str               # paper | live
    p_yes: float = 0.0
    edge: float = 0.0
    score: float = 0.0
    order_id: str = ""
    result: str = ""        # yes | no | void (cuando liquida)
    pnl: float | None = None
    settled_ts: float | None = None

    @property
    def cost(self) -> float:
        return self.count * self.price + self.fee


def utc_day(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


@dataclass
class Ledger:
    path: Path
    fills: list[Fill] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path) -> "Ledger":
        led = cls(path)
        if path.exists():
            data = json.loads(path.read_text())
            led.fills = [Fill(**f) for f in data.get("fills", [])]
        return led

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"fills": [asdict(f) for f in self.fills]}, indent=1))
        tmp.replace(self.path)

    # ------------------------------------------------------------ consultas
    def open_fills(self) -> list[Fill]:
        return [f for f in self.fills if f.pnl is None]

    def open_cost(self) -> float:
        return sum(f.cost for f in self.open_fills())

    def market_fills(self, ticker: str) -> list[Fill]:
        return [f for f in self.fills if f.ticker == ticker]

    def spent_on_market(self, ticker: str) -> float:
        return sum(f.cost for f in self.market_fills(ticker))

    def realized_pnl(self, day: str | None = None) -> float:
        return sum(
            f.pnl for f in self.fills
            if f.pnl is not None and (day is None or utc_day(f.settled_ts or f.ts) == day)
        )

    def paper_cash(self, bankroll: float) -> float:
        return bankroll + self.realized_pnl() - self.open_cost()

    # --------------------------------------------------------- operaciones
    def add(self, fill: Fill) -> None:
        self.fills.append(fill)
        self.save()

    def settle(self, ticker: str, result: str, trades_csv: Path | None = None) -> list[Fill]:
        done = []
        for f in self.fills:
            if f.ticker != ticker or f.pnl is not None:
                continue
            if result == "void":
                payout = f.count * f.price          # se devuelve el precio pagado
            else:
                payout = f.count if result == f.side else 0.0
            f.result, f.pnl, f.settled_ts = result, round(payout - f.cost, 6), time.time()
            done.append(f)
        if done:
            self.save()
            if trades_csv:
                write_trades(trades_csv, done)
        return done

    def stats(self) -> dict:
        closed = [f for f in self.fills if f.pnl is not None]
        wins = [f for f in closed if f.pnl > 0]
        return {
            "operaciones": len(closed),
            "abiertas": len(self.open_fills()),
            "aciertos": len(wins),
            "tasa_acierto": (len(wins) / len(closed)) if closed else 0.0,
            "pnl_total": round(sum(f.pnl for f in closed), 2),
            "comisiones": round(sum(f.fee for f in self.fills), 2),
            "coste_abierto": round(self.open_cost(), 2),
        }


def write_trades(path: Path, fills: list[Fill]) -> None:
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["opened_utc", "settled_utc", "mode", "asset", "ticker", "side", "count", "price",
                        "fee", "p_yes", "edge", "score", "result", "pnl"])
        for f in fills:
            iso = lambda t: datetime.fromtimestamp(t, tz=timezone.utc).isoformat(timespec="seconds") if t else ""
            w.writerow([iso(f.ts), iso(f.settled_ts), f.mode, f.asset, f.ticker, f.side, f.count,
                        round(f.price, 4), round(f.fee, 4), round(f.p_yes, 4), round(f.edge, 4),
                        round(f.score, 4), f.result, f.pnl])


class RiskManager:
    def __init__(self, risk: dict, ledger: Ledger, kill_switch: Path):
        self.risk = risk
        self.ledger = ledger
        self.kill_switch = kill_switch

    def halted(self) -> str | None:
        if self.kill_switch.exists():
            return f"interruptor de parada activo ({self.kill_switch})"
        today = utc_day(time.time())
        pnl = self.ledger.realized_pnl(today)
        if pnl <= -abs(self.risk["daily_loss_limit"]):
            return f"límite de pérdida diaria alcanzado ({pnl:.2f} $)"
        return None

    def can_trade_market(self, ticker: str, side: str) -> str | None:
        fills = self.ledger.market_fills(ticker)
        if len(fills) >= self.risk["max_trades_per_market"]:
            return "máximo de operaciones en este mercado"
        if any(f.side != side for f in fills):
            return "ya hay posición en el lado contrario"
        if self.ledger.spent_on_market(ticker) >= self.risk["max_cost_per_market"]:
            return "presupuesto del mercado agotado"
        if self.ledger.open_cost() >= self.risk["max_open_cost"]:
            return "exposición abierta máxima alcanzada"
        return None
