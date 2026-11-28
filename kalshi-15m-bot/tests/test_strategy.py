import copy

import pytest

from kbot.config import DEFAULTS
from kbot.strategy import Decision, Quote, evaluate, size_order

S = copy.deepcopy(DEFAULTS["strategy"])
R = copy.deepcopy(DEFAULTS["risk"])


def q(bid, ask, size=100):
    return Quote(bid, ask, size, size)


def test_buys_yes_when_model_above_ask():
    d = evaluate(0.70, 0.5, q(0.58, 0.60), 300, 400, S)
    assert d.action == "buy_yes"
    assert d.price == pytest.approx(0.60)
    assert d.edge == pytest.approx(0.70 - 0.60 - 0.017, abs=0.002)


def test_buys_no_when_model_below_bid():
    d = evaluate(0.30, -0.5, q(0.40, 0.42), 300, 400, S)
    assert d.action == "buy_no"
    assert d.price == pytest.approx(0.60)       # NO ask = 1 - YES bid


def test_no_trade_without_edge_or_outside_timing():
    assert evaluate(0.52, 0.0, q(0.49, 0.51), 300, 400, S).action == "none"
    assert evaluate(0.90, 0.0, q(0.49, 0.51), 10, 800, S).action == "none"    # recién abierta
    assert evaluate(0.90, 0.0, q(0.49, 0.51), 860, 30, S).action == "none"    # casi cerrada
    assert evaluate(0.90, 0.0, q(0.30, 0.50), 300, 400, S).action == "none"   # spread enorme
    assert evaluate(0.90, 0.0, Quote(None, None), 300, 400, S).action == "none"


def test_indicator_mode():
    cfg = dict(S, type="indicator")
    assert evaluate(0.5, 0.5, q(0.50, 0.52), 300, 400, cfg).action == "buy_yes"
    assert evaluate(0.5, -0.5, q(0.48, 0.50), 300, 400, cfg).action == "buy_no"
    assert evaluate(0.5, 0.1, q(0.50, 0.52), 300, 400, cfg).action == "none"
    assert evaluate(0.5, 0.9, q(0.70, 0.72), 300, 400, cfg).action == "none"  # demasiado caro


def test_quote_from_market_handles_empty_sides():
    qq = Quote.from_market({"yes_bid_dollars": "0.0000", "yes_ask_dollars": "1.0000",
                            "yes_bid_size_fp": "0.00", "yes_ask_size_fp": "0.00"})
    assert qq.yes_bid is None and qq.yes_ask is None and qq.no_ask is None
    qq = Quote.from_market({"yes_bid_dollars": "0.4400", "yes_ask_dollars": "0.4600",
                            "yes_bid_size_fp": "12.00", "yes_ask_size_fp": "7.00"})
    assert qq.no_ask == pytest.approx(0.56) and qq.no_ask_size == 12 and qq.spread == pytest.approx(0.02)


def test_sizing_respects_limits():
    d = Decision("buy_yes", price=0.50, p_yes=0.6, edge=0.08, available=1000)
    n = size_order(d, R, bankroll=1000, spent_on_market=0, open_cost=0)
    assert n == 9                                  # 5 $ por operación / (0,50 + comisión)
    assert size_order(d, R, 1000, spent_on_market=9.8, open_cost=0) == 0
    assert size_order(d, R, 1000, 0, open_cost=29.9) == 0
    assert size_order(d, R, bankroll=1.2, spent_on_market=0, open_cost=0) == 2
    d.available = 3
    assert size_order(d, R, 1000, 0, 0) == 3


def test_kelly_sizing():
    r = dict(R, sizing="kelly", kelly_fraction=0.5)
    d = Decision("buy_yes", price=0.50, p_yes=0.6, edge=0.08, available=1000)
    n = size_order(d, r, bankroll=100, spent_on_market=0, open_cost=0)
    assert 0 < n <= 9
    d_bad = Decision("buy_yes", price=0.50, p_yes=0.5, edge=-0.02, available=1000)
    assert size_order(d_bad, r, 100, 0, 0) == 0
