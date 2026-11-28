from datetime import datetime, timezone

import numpy as np
import pytest

from kbot.feeds import CandleArrays
from kbot.indicators import COMPONENTS, SignalParams
from kbot.kalshi_backtest import (_batches, _quote_series, build_kdata, fv_rule, indicator_rule, model_p,
                                  price_band_rule, simulate)

from conftest import random_walk_candles


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_quote_series_forward_fills_and_drops_empty_sides():
    o = 1_000_000 * 900
    cs = [{"end_period_ts": o + 60, "yes_bid": {"close_dollars": "0.4500"}, "yes_ask": {"close_dollars": "0.4600"}},
          {"end_period_ts": o + 180, "yes_bid": {"close_dollars": "0.0000"}, "yes_ask": {"close_dollars": "1.0000"}}]
    q = _quote_series(cs, o)
    assert q[1] == (0.45, 0.46) and q[2] == (0.45, 0.46)
    assert np.isnan(q[3][0]) and np.isnan(q[3][1])


def test_batches_respect_period_limit():
    o = 1_000_000 * 900
    ms = [{"open_time": iso(o + 900 * k), "close_time": iso(o + 900 * (k + 1))} for k in range(200)]
    groups = _batches(ms)
    assert sum(len(g) for g in groups) == 200
    for g in groups:
        assert len(g) <= 100
        span = (900 * len(g)) // 60 + 1
        assert span * len(g) <= 9000


def _synthetic(market_skill: float):
    """Mercados sintéticos: el mercado cotiza P real con ruido; ``market_skill`` alto = mercado eficiente."""
    candles = random_walk_candles(4000, seed=7)
    a = CandleArrays.from_candles(candles)
    p = SignalParams(weights={k: 1.0 for k in COMPONENTS})
    t0 = int(a.ts[0])
    rng = np.random.default_rng(0)
    markets, kc = [], {}
    first = t0 + (p.warmup + 5) * 60
    first += (-first) % 900
    for w in range(first, int(a.ts[-1]) - 900, 900):
        ik, ie = (w - 60 - t0) // 60, (w + 840 - t0) // 60
        strike = float(a.close[ik])
        settle = float(a.close[ie])
        res = "yes" if settle >= strike else "no"
        tk = f"T{w}"
        markets.append({"ticker": tk, "open_time": iso(w), "close_time": iso(w + 900), "floor_strike": strike,
                        "strike_type": "greater_or_equal", "result": res, "expiration_value": str(settle)})
        cs = []
        for m in range(1, 16):
            truth = 1.0 if res == "yes" else 0.0
            mid = np.clip((m / 15) * market_skill * truth + (1 - (m / 15) * market_skill) * 0.5
                          + rng.normal(0, 0.02), 0.02, 0.98)
            cs.append({"end_period_ts": w + 60 * m, "yes_bid": {"close_dollars": f"{mid - 0.005:.4f}"},
                       "yes_ask": {"close_dollars": f"{mid + 0.005:.4f}"}})
        kc[tk] = cs
    return build_kdata(markets, kc, a, p)


def test_build_kdata_and_proxy_diagnostics():
    d = _synthetic(0.9)
    assert d.n_markets > 20
    assert d.proxy["acuerdo_resultado"] > 0.9
    assert set(np.unique(d.minute)) <= set(range(1, 15))
    assert np.all(np.isfinite(d.ask[d.minute == 5]))


def test_simulate_strategies():
    d = _synthetic(0.9)
    p = model_p(d, 1.0, 0.0)
    # Un mercado que "sabe" el resultado: comprar el favorito tarde gana; el contrario pierde.
    fav = simulate(d, price_band_rule(0.6, 0.95), p, range(10, 14), False, 0.07, 1.0)
    assert fav["n"] > 10 and fav["pnl"] > 0
    longshot = simulate(d, price_band_rule(0.05, 0.4), p, range(10, 14), False, 0.07, 1.0)
    assert longshot["pnl"] < 0
    # Cada mercado opera como mucho una vez
    fv = simulate(d, fv_rule(0.0, 0.07, 1.0), p, range(2, 14), True, 0.07, 1.0)
    assert fv["n"] <= d.n_markets
    ind = simulate(d, indicator_rule(0.0, 0.99), p, range(2, 3), False, 0.07, 1.0)
    assert ind["n"] == pytest.approx(d.n_markets, abs=2)
