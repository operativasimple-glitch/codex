import copy
import time

import pytest

from kbot.config import DEFAULTS
from kbot.ledger import Fill, Ledger, RiskManager


def fill(ticker="T1", side="yes", count=10, price=0.4, fee=0.17):
    now = time.time()
    return Fill(ticker, "BTC", side, count, price, fee, now, now + 600, "paper")


def test_settle_win_loss_and_persistence(tmp_path):
    led = Ledger.load(tmp_path / "l.json")
    led.add(fill("A", "yes"))
    led.add(fill("B", "no", price=0.55, fee=0.18))
    assert led.open_cost() == pytest.approx(4.17 + 5.68)
    won = led.settle("A", "yes", tmp_path / "t.csv")
    lost = led.settle("B", "yes", tmp_path / "t.csv")
    assert won[0].pnl == pytest.approx(10 - 4.17)
    assert lost[0].pnl == pytest.approx(-5.68)
    again = Ledger.load(tmp_path / "l.json")
    assert again.stats()["operaciones"] == 2
    assert again.realized_pnl() == pytest.approx(10 - 4.17 - 5.68)
    assert (tmp_path / "t.csv").read_text().count("\n") == 3


def test_risk_rules(tmp_path):
    risk = copy.deepcopy(DEFAULTS["risk"])
    led = Ledger(tmp_path / "l.json")
    rm = RiskManager(risk, led, tmp_path / "STOP")
    assert rm.halted() is None
    assert rm.can_trade_market("A", "yes") is None
    led.add(fill("A", "yes"))
    assert "contrario" in rm.can_trade_market("A", "no")
    led.add(fill("A", "yes"))
    assert "máximo" in rm.can_trade_market("A", "yes")
    (tmp_path / "STOP").write_text("")
    assert "parada" in rm.halted()


def test_daily_loss_limit(tmp_path):
    risk = dict(DEFAULTS["risk"], daily_loss_limit=5.0)
    led = Ledger(tmp_path / "l.json")
    led.add(fill("A", "yes", count=10, price=0.5, fee=0.18))
    led.settle("A", "no")
    rm = RiskManager(risk, led, tmp_path / "STOP")
    assert "pérdida diaria" in rm.halted()
