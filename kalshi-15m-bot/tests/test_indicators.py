import numpy as np
import pytest

from kbot.feeds import CandleArrays, Candle, fill_gaps
from kbot.indicators import COMPONENTS, SignalParams, ema, latest, rma, rsi

from conftest import random_walk_candles


def test_ema_matches_definition():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    a = 2 / 4
    expected = [1.0]
    for v in x[1:]:
        expected.append(a * v + (1 - a) * expected[-1])
    assert np.allclose(ema(x, 3), expected)


def test_rma_seeded_with_sma():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    out = rma(x, 3)
    assert np.isnan(out[:2]).all()
    assert out[2] == pytest.approx(2.0)
    assert out[3] == pytest.approx(2.0 + (4.0 - 2.0) / 3)


def test_rsi_bounds_and_direction():
    up = np.linspace(100, 110, 50)
    assert rsi(up, 14)[-1] == pytest.approx(100.0)
    down = np.linspace(110, 100, 50)
    assert rsi(down, 14)[-1] == pytest.approx(0.0)
    noisy = 100 + np.random.default_rng(0).normal(0, 1, 200).cumsum()
    r = rsi(noisy, 14)
    assert np.nanmin(r) >= 0 and np.nanmax(r) <= 100


def _trend(n, step):
    ts0 = 1_764_000_000
    out, p = [], 100.0
    rng = np.random.default_rng(3)
    for i in range(n):
        c = p * (1 + step + rng.normal(0, 0.0003))
        out.append(Candle(ts0 + 60 * i, p, max(p, c), min(p, c), c, 10.0))
        p = c
    return CandleArrays.from_candles(out)


def test_score_sign_follows_trend():
    p = SignalParams(weights={k: 1.0 for k in COMPONENTS})
    assert latest(_trend(300, 0.0006), p).score > 0.3
    assert latest(_trend(300, -0.0006), p).score < -0.3


def test_score_bounded_and_needs_warmup():
    p = SignalParams(weights={k: 1.0 for k in COMPONENTS})
    snap = latest(CandleArrays.from_candles(random_walk_candles(400)), p)
    assert -1 <= snap.score <= 1
    assert snap.sigma > 0
    with pytest.raises(ValueError):
        latest(CandleArrays.from_candles(random_walk_candles(20)), p)


def test_negative_weight_flips_component():
    arr = _trend(300, 0.0006)
    pos = latest(arr, SignalParams(weights={"rsi": 1.0})).score
    neg = latest(arr, SignalParams(weights={"rsi": -1.0})).score
    assert pos == pytest.approx(-neg)


def test_fill_gaps():
    c = [Candle(0, 1, 1, 1, 1, 1), Candle(180, 2, 2, 2, 2, 1)]
    filled = fill_gaps(c)
    assert [x.ts for x in filled] == [0, 60, 120, 180]
    assert filled[1].close == 1 and filled[1].volume == 0
