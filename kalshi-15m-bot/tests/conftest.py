import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kbot.feeds import Candle, PriceFeed  # noqa: E402


def random_walk_candles(n: int, start_ts: int = 1_764_000_000, sigma: float = 0.0008, drift_ar: float = 0.0,
                        seed: int = 1, price: float = 90_000.0, regime: float = 0.0,
                        regime_len: int = 60) -> list[Candle]:
    """Velas de 1 min sintéticas.

    ``drift_ar`` > 0 añade autocorrelación; ``regime`` > 0 añade tendencias persistentes
    (cada ``regime_len`` minutos una deriva nueva ~ N(0, regime·sigma)).
    """
    rng = np.random.default_rng(seed)
    start_ts -= start_ts % 900
    out, prev_r, mu = [], 0.0, 0.0
    for i in range(n):
        if regime and i % regime_len == 0:
            mu = rng.normal(0, regime * sigma)
        r = mu + drift_ar * prev_r + rng.normal(0, sigma)
        prev_r = r
        o = price
        c = price * math.exp(r)
        hi, lo = max(o, c) * (1 + abs(rng.normal(0, sigma / 4))), min(o, c) * (1 - abs(rng.normal(0, sigma / 4)))
        out.append(Candle(start_ts + 60 * i, o, hi, lo, c, float(rng.uniform(5, 15))))
        price = c
    return out


class FakeFeed(PriceFeed):
    name = "fake"

    def __init__(self, candles: list[Candle]):
        super().__init__()
        self._candles = candles

    def _fetch(self, symbol, start, end):
        return [c for c in self._candles if start <= c.ts < end]

    def spot(self, symbol):
        return self._candles[-1].close

    def recent(self, symbol, minutes):
        return self._candles[-minutes:]


@pytest.fixture
def rw_candles():
    return random_walk_candles(3000)
