"""Probabilidad justa de que el mercado de 15 min se resuelva YES, y comisiones.

Regla del mercado (KXBTC15M y hermanos): YES si la media de 60 s del índice
CF Benchmarks en el último minuto de la ventana es >= el "precio a batir"
(la media de 60 s en el minuto anterior a la apertura, ``floor_strike``).

Modelo: el log-precio sigue un paseo aleatorio con volatilidad ``sigma`` por
minuto y una deriva pequeña ``drift`` que aporta el indicador. Como liquida una
MEDIA de 60 s, la varianza efectiva es menor que la del precio puntual:

* faltan tau >= a minutos (a = 1):  Var = sigma² · (tau − a + a/3)
* ya dentro del minuto final:       parte de la media ya está observada.
"""

from __future__ import annotations

import math


def norm_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def _avg_distribution(
    spot: float,
    sec_remaining: float,
    sigma: float,
    drift: float,
    avg_seconds: float,
    observed_avg: float | None,
) -> tuple[float, float]:
    """Media y varianza del log de la media de liquidación."""
    tau = max(sec_remaining, 0.0) / 60.0
    a = avg_seconds / 60.0
    x = math.log(spot)
    if a <= 0:
        return x + drift * tau, sigma * sigma * tau
    if tau >= a:
        return x + drift * (tau - a / 2.0), sigma * sigma * (tau - a + a / 3.0)
    f_obs = (a - tau) / a                      # fracción del minuto final ya transcurrida
    obs = math.log(observed_avg if observed_avg else spot)
    rem_mean = x + drift * tau / 2.0
    mean = f_obs * obs + (1.0 - f_obs) * rem_mean
    var = (1.0 - f_obs) ** 2 * sigma * sigma * tau / 3.0
    return mean, var


def prob_above(
    spot: float,
    strike: float,
    sec_remaining: float,
    sigma: float,
    drift: float = 0.0,
    avg_seconds: float = 60.0,
    observed_avg: float | None = None,
) -> float:
    """P(media de liquidación >= strike)."""
    mean, var = _avg_distribution(spot, sec_remaining, sigma, drift, avg_seconds, observed_avg)
    k = math.log(strike)
    if var <= 1e-18:
        return 1.0 if mean >= k else 0.0
    return norm_cdf((mean - k) / math.sqrt(var))


def prob_yes(market: dict, spot: float, sec_remaining: float, sigma: float, drift: float = 0.0,
             avg_seconds: float = 60.0, observed_avg: float | None = None) -> float | None:
    """Probabilidad YES según el ``strike_type`` del mercado. None si no se reconoce."""
    st = (market.get("strike_type") or "greater_or_equal").lower()
    floor, cap = market.get("floor_strike"), market.get("cap_strike")
    args = dict(spot=spot, sec_remaining=sec_remaining, sigma=sigma, drift=drift,
                avg_seconds=avg_seconds, observed_avg=observed_avg)
    if st in ("greater", "greater_or_equal", "above") and floor:
        return prob_above(strike=float(floor), **args)
    if st in ("less", "less_or_equal", "below") and cap:
        return 1.0 - prob_above(strike=float(cap), **args)
    if st == "between" and floor and cap:
        return max(0.0, prob_above(strike=float(floor), **args) - prob_above(strike=float(cap), **args))
    return None


def strike_of(market: dict) -> float | None:
    st = (market.get("strike_type") or "greater_or_equal").lower()
    if st in ("less", "less_or_equal", "below"):
        v = market.get("cap_strike")
    else:
        v = market.get("floor_strike")
    return float(v) if v else None


# ---------------------------------------------------------------- comisiones
def taker_fee(price: float, count: float, rate: float = 0.07, multiplier: float = 1.0) -> float:
    """Comisión total de una orden taker: ceil_al_centavo(rate · M · C · P · (1 − P))."""
    raw = rate * multiplier * count * price * (1.0 - price)
    return math.ceil(raw * 100.0 - 1e-9) / 100.0


def fee_per_contract(price: float, count: float, rate: float = 0.07, multiplier: float = 1.0) -> float:
    if count <= 0:
        return 0.0
    return taker_fee(price, count, rate, multiplier) / count
