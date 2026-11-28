from datetime import datetime, timezone

import pytest

from kbot.bot import Bot
from kbot.config import load_config

from conftest import FakeFeed, random_walk_candles


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeKalshi:
    authenticated = True

    def __init__(self, open_ts, close_ts, strike, bid="0.30", ask="0.32"):
        self.market = {
            "ticker": "KXBTC15M-TEST", "event_ticker": "KXBTC15M-TEST", "open_time": iso(open_ts),
            "close_time": iso(close_ts), "status": "active", "strike_type": "greater_or_equal",
            "floor_strike": strike, "yes_bid_dollars": bid, "yes_ask_dollars": ask,
            "yes_bid_size_fp": "50.00", "yes_ask_size_fp": "50.00", "result": "", "rules_primary": "test",
        }
        self.orders = []

    def get_markets(self, **kw):
        return [self.market]

    def get_market(self, ticker):
        return dict(self.market)

    def get_series(self, s):
        return {"fee_multiplier": 1, "fee_type": "quadratic"}

    def get_balance(self):
        return {"balance": 50_000}

    def create_order(self, ticker, side, price, count, tif):
        self.orders.append((ticker, side, price, count, tif))
        return {"order_id": "o1", "fill_count": f"{count}.00", "remaining_count": "0.00",
                "average_fill_price": f"{price:.4f}", "average_fee_paid": "0.0150", "ts_ms": 1}


def make_bot(tmp_path, live=False, bid="0.30", ask="0.32", spot_above=True):
    candles = random_walk_candles(400)
    last = candles[-1]
    now = last.ts + 60
    open_ts = now - now % 900
    close_ts = open_ts + 900
    if now - open_ts < 120:                       # garantiza estar a mitad de ventana
        open_ts -= 300
        close_ts -= 300
    strike = last.close * (0.998 if spot_above else 1.002)
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('[general]\ndata_dir = "data"\nmode = "live"\n[risk]\nkill_switch_file = "%s"\n'
                        % (tmp_path / "STOP"))
    cfg = load_config(cfg_path)
    fk = FakeKalshi(open_ts, close_ts, strike, bid, ask)
    bot = Bot(cfg, live=live, kalshi=fk, feed=FakeFeed(candles))
    return bot, fk, now


def test_paper_buy_yes_and_settle(tmp_path, monkeypatch):
    bot, fk, now = make_bot(tmp_path)
    asset = bot.cfg.enabled_assets()[0]
    ev = bot.evaluate_asset(asset, now=now)
    assert ev is not None and ev.p_yes > 0.6
    assert ev.decision.action == "buy_yes"
    fill = bot.execute(asset, ev)
    assert fill.side == "yes" and fill.count > 0 and fill.mode == "paper"
    assert fk.orders == []
    # Cierre y liquidación
    fk.market["result"] = "yes"
    monkeypatch.setattr("kbot.bot.time.time", lambda: fill.close_ts + 60)
    bot.settle_positions()
    assert bot.ledger.fills[0].pnl == pytest.approx(fill.count - fill.cost)


def test_live_buy_no_sends_ask_at_yes_bid(tmp_path):
    bot, fk, now = make_bot(tmp_path, live=True, bid="0.70", ask="0.72", spot_above=False)
    asset = bot.cfg.enabled_assets()[0]
    ev = bot.evaluate_asset(asset, now=now)
    assert ev.decision.action == "buy_no"
    fill = bot.execute(asset, ev)
    ticker, side, price, count, tif = fk.orders[0]
    assert side == "ask" and price == pytest.approx(0.70) and tif == "immediate_or_cancel"
    assert fill.side == "no" and fill.price == pytest.approx(0.30) and fill.fee == pytest.approx(0.015 * count)


def test_rejects_mismatched_symbol(tmp_path):
    bot, fk, now = make_bot(tmp_path)
    fk.market["floor_strike"] = 3.5            # p. ej. strike de XRP con precio de BTC
    assert bot.evaluate_asset(bot.cfg.enabled_assets()[0], now=now) is None
