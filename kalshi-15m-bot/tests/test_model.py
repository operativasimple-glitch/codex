import math

import numpy as np
import pytest

from kbot.model import fee_per_contract, prob_above, prob_yes, strike_of, taker_fee


def test_at_the_money_is_half():
    assert prob_above(100.0, 100.0, 600, 0.001) == pytest.approx(0.5)


def test_monotonic_in_spot_and_drift():
    lo = prob_above(99.9, 100.0, 600, 0.001)
    hi = prob_above(100.1, 100.0, 600, 0.001)
    assert lo < 0.5 < hi
    assert prob_above(100.0, 100.0, 600, 0.001, drift=0.0002) > 0.5
    assert prob_above(100.0, 100.0, 600, 0.001, drift=-0.0002) < 0.5


def test_less_time_means_more_certainty():
    far = prob_above(100.1, 100.0, 840, 0.001)
    near = prob_above(100.1, 100.0, 120, 0.001)
    assert near > far


def _mc_prob(spot, strike, sec_remaining, sigma_min, n=40000, seed=0, observed=None, obs_secs=0):
    """Monte Carlo con pasos de 1 s: P(media de los últimos 60 s >= strike)."""
    rng = np.random.default_rng(seed)
    steps = int(sec_remaining)
    s_sec = sigma_min / math.sqrt(60.0)
    paths = math.log(spot) + np.cumsum(rng.normal(0, s_sec, size=(n, steps)), axis=1)
    if steps >= 60:
        avg = np.exp(paths[:, -60:]).mean(axis=1)
    else:
        future = np.exp(paths).sum(axis=1)
        avg = (observed * obs_secs + future) / (obs_secs + steps)
    return float((avg >= strike).mean())


@pytest.mark.parametrize("sec", [600, 180, 75])
def test_matches_monte_carlo_with_60s_average(sec):
    sigma = 0.001
    spot, strike = 100.0, 100.0 * math.exp(0.0006)
    analytic = prob_above(spot, strike, sec, sigma)
    assert analytic == pytest.approx(_mc_prob(spot, strike, sec, sigma), abs=0.012)


def test_inside_final_minute_uses_observed_average():
    sigma = 0.001
    # 30 s dentro del minuto final, la media observada ya está por encima del strike.
    p = prob_above(100.0, 99.99, 30, sigma, observed_avg=100.02)
    mc = _mc_prob(100.0, 99.99, 30, sigma, observed=100.02, obs_secs=30)
    assert p == pytest.approx(mc, abs=0.02)
    assert p > 0.75


def test_prob_yes_strike_types():
    base = {"floor_strike": 100.0, "strike_type": "greater_or_equal"}
    assert prob_yes(base, 101.0, 300, 0.001) > 0.9
    assert prob_yes({"cap_strike": 100.0, "strike_type": "less"}, 101.0, 300, 0.001) < 0.1
    assert prob_yes({"strike_type": "custom"}, 100, 300, 0.001) is None
    assert strike_of(base) == 100.0
    assert strike_of({"strike_type": "greater"}) is None


def test_fees_match_published_examples():
    assert taker_fee(0.50, 100) == pytest.approx(1.75)
    assert taker_fee(0.50, 1) == pytest.approx(0.02)     # 1,75 ¢ redondeado hacia arriba
    assert taker_fee(0.10, 10) == pytest.approx(0.07)    # 0,07·10·0,1·0,9 = 0,063 -> 0,07
    assert fee_per_contract(0.5, 100) == pytest.approx(0.0175)
    assert taker_fee(0.5, 100, multiplier=0.5) == pytest.approx(0.88)
