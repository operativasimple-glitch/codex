"""Decide si comprar YES (sube), NO (baja) o nada, y cuántos contratos."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .model import fee_per_contract


@dataclass
class Quote:
    """Mejor precio del libro, siempre desde el lado YES (en dólares)."""

    yes_bid: float | None
    yes_ask: float | None
    yes_bid_size: float = 0.0
    yes_ask_size: float = 0.0

    @property
    def no_ask(self) -> float | None:
        return None if self.yes_bid is None else round(1.0 - self.yes_bid, 6)

    @property
    def no_ask_size(self) -> float:
        return self.yes_bid_size

    @property
    def spread(self) -> float | None:
        if self.yes_bid is None or self.yes_ask is None:
            return None
        return self.yes_ask - self.yes_bid

    @classmethod
    def from_market(cls, m: dict) -> "Quote":
        def f(key):
            v = m.get(key)
            return None if v in (None, "") else float(v)

        bid, ask = f("yes_bid_dollars"), f("yes_ask_dollars")
        # Kalshi usa 0 / 1 cuando no hay órdenes en un lado.
        if bid is not None and bid <= 0:
            bid = None
        if ask is not None and ask >= 1:
            ask = None
        return cls(bid, ask, f("yes_bid_size_fp") or 0.0, f("yes_ask_size_fp") or 0.0)


@dataclass
class Decision:
    action: str                 # buy_yes | buy_no | none
    price: float = 0.0          # coste por contrato del lado comprado
    p_yes: float = 0.5
    edge: float = 0.0           # ventaja esperada por contrato, ya restada la comisión
    reasons: list[str] = field(default_factory=list)
    available: float = 0.0      # contratos disponibles al mejor precio

    @property
    def side(self) -> str:
        return {"buy_yes": "yes", "buy_no": "no"}.get(self.action, "")


def evaluate(
    p_yes: float,
    score: float,
    quote: Quote,
    sec_elapsed: float,
    sec_remaining: float,
    cfg: dict,
    fee_rate: float = 0.07,
    fee_mult: float = 1.0,
    ref_count: int = 10,
) -> Decision:
    d = Decision("none", p_yes=p_yes)
    if sec_elapsed < cfg["min_seconds_elapsed"]:
        d.reasons.append(f"ventana recién abierta ({sec_elapsed:.0f}s)")
    if sec_remaining < cfg["min_seconds_remaining"]:
        d.reasons.append(f"quedan {sec_remaining:.0f}s")
    if quote.spread is not None and quote.spread > cfg["max_spread"]:
        d.reasons.append(f"spread {quote.spread:.2f} > {cfg['max_spread']}")
    if d.reasons:
        return d

    cands = []
    for action, price, size, p_win in (
        ("buy_yes", quote.yes_ask, quote.yes_ask_size, p_yes),
        ("buy_no", quote.no_ask, quote.no_ask_size, 1.0 - p_yes),
    ):
        if price is None or size <= 0:
            continue
        if not cfg["min_price"] <= price <= cfg["max_price"]:
            continue
        edge = p_win - price - fee_per_contract(price, ref_count, fee_rate, fee_mult)
        cands.append((action, price, size, edge))

    if not cands:
        d.reasons.append("sin precios operables")
        return d

    if cfg["type"] == "indicator":
        # Modo simple: el indicador decide la dirección; solo exige precio máximo.
        thr, cap = cfg["indicator_threshold"], cfg["indicator_max_price"]
        want = "buy_yes" if score >= thr else "buy_no" if score <= -thr else None
        if want is None:
            d.reasons.append(f"|score| {abs(score):.2f} < umbral {thr}")
            return d
        match = [c for c in cands if c[0] == want and c[1] <= cap]
        if not match:
            d.reasons.append(f"precio de {want} por encima de {cap}")
            return d
        action, price, size, edge = match[0]
    else:
        action, price, size, edge = max(cands, key=lambda c: c[3])
        if edge < cfg["min_edge"]:
            d.reasons.append(f"ventaja {edge:+.3f} < {cfg['min_edge']}")
            d.edge = edge
            return d

    d.action, d.price, d.edge, d.available = action, price, edge, size
    return d


def size_order(
    decision: Decision,
    risk: dict,
    bankroll: float,
    spent_on_market: float,
    open_cost: float,
    fee_rate: float = 0.07,
    fee_mult: float = 1.0,
) -> int:
    """Número de contratos respetando todos los límites de coste."""
    price = decision.price
    unit = price + fee_per_contract(price, 1, fee_rate, fee_mult)
    budget = min(
        risk["max_cost_per_trade"],
        risk["max_cost_per_market"] - spent_on_market,
        risk["max_open_cost"] - open_cost,
        bankroll,
    )
    if risk["sizing"] == "kelly":
        p_win = decision.p_yes if decision.side == "yes" else 1.0 - decision.p_yes
        kelly = max(0.0, (p_win - unit) / (1.0 - unit)) if unit < 1 else 0.0
        budget = min(budget, bankroll * kelly * risk["kelly_fraction"])
    if budget <= 0 or unit <= 0:
        return 0
    n = min(int(math.floor(budget / unit)), risk["max_contracts_per_trade"], int(decision.available))
    # La comisión se redondea por orden: recalcula con el tamaño real.
    while n > 0 and n * price + fee_per_contract(price, n, fee_rate, fee_mult) * n > budget + 1e-9:
        n -= 1
    return max(n, 0)
