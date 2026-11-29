from datetime import datetime, timezone

import pytest

from kbot.backtest_tv import Signal, parse_time, read_tv_csv, simulate_tv, summarize

T0 = 1_795_900_500 - 1_795_900_500 % 900      # inicio de una ventana de 15 min


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def market(k, result, bid="0.45", ask="0.47"):
    o = T0 + 900 * k
    m = {"ticker": f"KXBTC15M-T{k}", "open_time": iso(o), "close_time": iso(o + 900), "floor_strike": 100.0,
         "strike_type": "greater_or_equal", "result": result}
    candles = [{"end_period_ts": o + 60 * i, "yes_bid": {"close_dollars": bid}, "yes_ask": {"close_dollars": ask}}
               for i in range(1, 16)]
    return m, candles


def test_parse_time_formats():
    assert parse_time("1795900500", None) == 1795900500
    assert parse_time("1795900500000", None) == 1795900500
    assert parse_time("2026-11-28T18:45:00-05:00", None) == parse_time("2026-11-28T23:45:00Z", None)
    assert parse_time("2026-11-28 23:45", None) == parse_time("2026-11-28T23:45:00Z", None)
    from zoneinfo import ZoneInfo
    assert parse_time("2026-11-28 18:45", ZoneInfo("America/New_York")) == parse_time("2026-11-28T23:45:00Z", None)


def test_read_chart_export_with_bridge_column(tmp_path):
    p = tmp_path / "COINBASE_BTCUSD, 1.csv"
    rows = ["time,open,high,low,close,Señal Kalshi,Sube,Baja"]
    vals = [0, 1, 1, 0, -1, 0, 0, 1]
    for i, v in enumerate(vals):
        rows.append(f"{T0 + 60 * i},1,1,1,1,{v},{'1' if v > 0 else 'NaN'},{'1' if v < 0 else 'NaN'}")
    p.write_text("\n".join(rows))
    sig, info = read_tv_csv(p)
    assert info["datos_grafico"] and info["vela_segundos"] == 60 and info["lectura"] == ("single", "Señal Kalshi")
    # cambios: +1 (vela 1), -1 (vela 4), +1 (vela 7); la señal se conoce al CIERRE de la vela
    assert [(s.ts - T0, s.direction) for s in sig] == [(120, 1), (300, -1), (480, 1)]
    state, _ = read_tv_csv(p, mode="state")
    assert len(state) == 4


def test_read_buy_sell_columns_and_strategy_trades(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("time;close;Buy;Sell\n"
                 f"{T0};1;NaN;NaN\n{T0 + 60};1;105,5;NaN\n{T0 + 120};1;NaN;99\n")
    sig, info = read_tv_csv(p)
    assert info["lectura"] == ("pair", "Buy", "Sell")
    assert [s.direction for s in sig] == [1, -1]

    t = tmp_path / "trades.csv"
    t.write_text("Trade #,Type,Signal,Date/Time,Price USD\n"
                 "1,Entry long,EMA,2026-11-28 23:46,100\n1,Exit long,EMA,2026-11-28 23:50,101\n"
                 "2,Entry short,EMA,2026-11-28 23:52,101\n2,Exit short,EMA,2026-11-28 23:58,100\n")
    sig, info = read_tv_csv(t)
    assert not info["datos_grafico"] and info["lectura"] == ("single", "Type")
    assert [s.direction for s in sig] == [1, -1]
    assert sig[0].ts == parse_time("2026-11-28T23:46:00Z", None)


def test_read_requires_known_column(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(f"time,close,Foo\n{T0},1,2\n")
    with pytest.raises(SystemExit):
        read_tv_csv(p)
    sig, _ = read_tv_csv(p, column="Foo")
    assert sig[0].direction == 1


def test_simulate_prices_fees_and_one_bet_per_window():
    m0, c0 = market(0, "yes")
    m1, c1 = market(1, "no", bid="0.30", ask="0.32")
    markets, kc = [m0, m1], {m0["ticker"]: c0, m1["ticker"]: c1}
    signals = [Signal(T0 + 100, 1), Signal(T0 + 200, -1),            # 2ª en la misma ventana -> descartada
               Signal(T0 + 900 + 120, -1),                          # NO a 1 - 0,30 = 0,70, gana
               Signal(T0 + 900 + 880, 1),                           # a 15 s del cierre -> descartada
               Signal(T0 + 5000, 1)]                                # sin mercado
    trades, skipped = simulate_tv(signals, markets, kc, delay=5)
    assert len(trades) == 2
    assert trades[0].price == pytest.approx(0.47) and trades[0].win
    assert trades[1].price == pytest.approx(0.70) and trades[1].win and trades[1].direction == -1
    assert trades[0].pnl == pytest.approx(1 - 0.47 - trades[0].fee)
    assert sum(skipped.values()) == 3
    r = summarize(trades)
    assert r["n"] == 2 and r["acierto"] == 1.0 and r["ventaja"] == pytest.approx(1 - (0.47 + 0.70) / 2)


def test_simulate_respects_price_limits():
    m0, c0 = market(0, "yes", bid="0.10", ask="0.90")
    trades, skipped = simulate_tv([Signal(T0 + 100, 1)], [m0], {m0["ticker"]: c0}, max_price=0.6)
    assert trades == [] and "precio fuera" in next(iter(skipped))
