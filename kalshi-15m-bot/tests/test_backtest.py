import numpy as np
import pytest

from kbot.backtest import build_dataset, fit, logloss, model_probs, prob_above_vec, run_spot_backtest
from kbot.config import load_config
from kbot.indicators import COMPONENTS, SignalParams
from kbot.model import prob_above

from conftest import FakeFeed, random_walk_candles


def test_vectorized_prob_matches_scalar():
    v = prob_above_vec(np.array([100.0, 101.0]), np.array([100.5, 100.0]), np.array([600, 120]),
                       np.array([0.001, 0.002]), np.array([0.0, 0.0001]))
    assert v[0] == pytest.approx(prob_above(100.0, 100.5, 600, 0.001))
    assert v[1] == pytest.approx(prob_above(101.0, 100.0, 120, 0.002, drift=0.0001))


def test_dataset_alignment():
    candles = random_walk_candles(2000)
    p = SignalParams(weights={k: 1.0 for k in COMPONENTS})
    ds = build_dataset(candles, p, [5, 10])
    assert len(ds) > 0
    assert np.all(ds.w0 % 900 == 0)
    assert set(np.unique(ds.sec_remaining)) == {600.0, 300.0}
    assert set(np.unique(ds.y)) <= {0.0, 1.0}


def test_random_walk_has_no_edge_but_trends_do():
    p = SignalParams(weights={k: 1.0 for k in COMPONENTS})
    rw = build_dataset(random_walk_candles(30000, seed=5), p, [5])
    v, d = fit(rw)
    gain_rw = logloss(model_probs(rw, v, 0), rw.y) - logloss(model_probs(rw, v, d), rw.y)
    assert abs(gain_rw) < 0.01
    assert 0.8 <= v <= 1.25                       # el modelo de volatilidad está bien calibrado

    mom = build_dataset(random_walk_candles(30000, seed=5, regime=0.2), p, [5])
    v2, d2 = fit(mom)
    gain_mom = logloss(model_probs(mom, v2, 0), mom.y) - logloss(model_probs(mom, v2, d2), mom.y)
    assert d2 > 0.05 and gain_mom > 0.003 and gain_mom > 5 * abs(gain_rw)


def test_run_spot_backtest_end_to_end(tmp_path, capsys, monkeypatch):
    candles = random_walk_candles(6000, start_ts=1_700_000_000)
    monkeypatch.setattr("kbot.backtest.time.time", lambda: candles[-1].ts + 60)
    cfg = load_config(None)
    cfg.general["data_dir"] = str(tmp_path)
    res = run_spot_backtest(cfg, FakeFeed(candles), cfg.assets[0], days=3.5, entry_minutes=[3, 8],
                            out_dir=tmp_path)
    out = capsys.readouterr().out
    assert "Fuera de muestra" in out and "Calibración" in out
    assert (tmp_path / "backtest_spot_BTC.csv").exists()
    assert "drift_weight" in res
