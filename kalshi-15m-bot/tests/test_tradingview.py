import json
import time
import urllib.error
import urllib.request

import pytest

from kbot.tradingview import SignalStore, parse_alert, start_server


def test_parse_alert():
    body = json.dumps({"secret": "s3", "asset": "btc", "score": -0.42, "price": 9e4, "time": 1764370800000}).encode()
    sig = parse_alert(body, "s3")
    assert sig.asset == "BTC" and sig.score == -0.42 and sig.bar_time == 1764370800.0
    with pytest.raises(PermissionError):
        parse_alert(body, "otro")
    with pytest.raises(PermissionError):
        parse_alert(body, "")
    with pytest.raises(ValueError):
        parse_alert(json.dumps({"secret": "s3", "asset": "BTC", "score": 3}).encode(), "s3")


def test_store_expiry():
    st = SignalStore()
    sig = parse_alert(json.dumps({"secret": "x", "asset": "ETH", "score": 0.1}).encode(), "x")
    st.put(sig)
    assert st.get("eth", 60) is sig
    sig.received = time.time() - 120
    assert st.get("ETH", 60) is None


def test_webhook_server_roundtrip():
    st = SignalStore()
    srv = start_server(st, "127.0.0.1", 0, "abc")
    port = srv.server_address[1]
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/webhook", method="POST",
                                     data=json.dumps({"secret": "abc", "asset": "SOL", "score": 0.5}).encode())
        assert urllib.request.urlopen(req, timeout=5).read() == b"ok"
        assert st.get("SOL", 60).score == 0.5
        bad = urllib.request.Request(f"http://127.0.0.1:{port}/webhook", method="POST",
                                     data=json.dumps({"secret": "no", "asset": "SOL", "score": 0.5}).encode())
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(bad, timeout=5)
        assert e.value.code == 403
    finally:
        srv.shutdown()


from kbot.tradingview import Ignored, normalize_asset, parse_direction  # noqa: E402


@pytest.mark.parametrize("value,expected", [
    ("up", 1), ("BUY", 1), ("long", 1), ("Sube", 1), ("Entry long", 1), ("Entrada larga", 1), (1, 1), ("1", 1),
    ("down", -1), ("sell", -1), ("short", -1), ("baja", -1), ("Entry short", -1), (-1, -1), ("-0.5", -1),
    ("flat", 0), ("Exit long", 0), ("Salida corta", 0), ("", 0), (None, 0), (0, 0), ("hola", 0),
])
def test_parse_direction(value, expected):
    assert parse_direction(value) == expected


@pytest.mark.parametrize("raw,expected", [
    ("BTC", "BTC"), ("btc", "BTC"), ("COINBASE:BTCUSD", "BTC"), ("BINANCE:ETHUSDT", "ETH"),
    ("BTCUSDT.P", "BTC"), ("XBTUSD", "BTC"), ("SOLUSD", "SOL"), ("KRAKEN:XRPUSD", "XRP"),
])
def test_normalize_asset(raw, expected):
    assert normalize_asset(raw) == expected


def test_parse_alert_from_own_indicator_or_strategy():
    sig = parse_alert(json.dumps({"secret": "s", "ticker": "COINBASE:BTCUSD", "signal": "buy"}).encode(), "s")
    assert sig.asset == "BTC" and sig.score == 1.0
    sig = parse_alert(json.dumps({"secret": "s", "asset": "ETHUSD", "signal": "short"}).encode(), "s")
    assert sig.asset == "ETH" and sig.score == -1.0
    with pytest.raises(Ignored):
        parse_alert(json.dumps({"secret": "s", "asset": "BTC", "signal": "flat"}).encode(), "s")
    with pytest.raises(KeyError):
        parse_alert(json.dumps({"secret": "s", "asset": "BTC"}).encode(), "s")


def test_store_assigns_increasing_ids():
    st = SignalStore()
    a = parse_alert(json.dumps({"secret": "x", "asset": "BTC", "signal": "up"}).encode(), "x")
    b = parse_alert(json.dumps({"secret": "x", "asset": "BTC", "signal": "down"}).encode(), "x")
    st.put(a); st.put(b)
    assert b.id > a.id and st.get("BTC", 60) is b
