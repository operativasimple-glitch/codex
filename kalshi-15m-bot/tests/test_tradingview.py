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
