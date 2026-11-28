import base64
import json

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa

from kbot.kalshi import KalshiClient, KalshiError, Signer


def _pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())


def test_rsa_signature_covers_timestamp_method_and_full_path_without_query():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    s = Signer("kid", _pem(key))
    h = s.headers("get", "https://api.elections.kalshi.com/trade-api/v2/portfolio/positions?ticker=X", 1700000000123)
    assert h["KALSHI-ACCESS-KEY"] == "kid"
    assert h["KALSHI-ACCESS-TIMESTAMP"] == "1700000000123"
    msg = b"1700000000123GET/trade-api/v2/portfolio/positions"
    key.public_key().verify(
        base64.b64decode(h["KALSHI-ACCESS-SIGNATURE"]), msg,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH), hashes.SHA256(),
    )


def test_ed25519_signature():
    key = ed25519.Ed25519PrivateKey.generate()
    s = Signer("kid", _pem(key))
    h = s.headers("POST", "https://demo-api.kalshi.co/trade-api/v2/portfolio/events/orders", 42)
    key.public_key().verify(base64.b64decode(h["KALSHI-ACCESS-SIGNATURE"]),
                            b"42POST/trade-api/v2/portfolio/events/orders")


class FakeResp:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload
        self.content = json.dumps(payload).encode()
        self.text = self.content.decode()

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.headers = {}

    def request(self, method, url, params=None, json=None, headers=None, timeout=None):
        self.calls.append({"method": method, "url": url, "params": params, "json": json, "headers": headers})
        return self.responses.pop(0)


def test_create_order_v2_body(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    p = tmp_path / "k.pem"
    p.write_bytes(_pem(key))
    sess = FakeSession([FakeResp(201, {"order_id": "o1", "fill_count": "3.00", "remaining_count": "0.00",
                                        "ts_ms": 1})])
    k = KalshiClient("demo", "kid", str(p), session=sess)
    resp = k.create_order("KXBTC15M-26NOV281800-00", "ask", 0.47, 3, client_order_id="abc")
    call = sess.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == "https://demo-api.kalshi.co/trade-api/v2/portfolio/events/orders"
    assert call["json"] == {
        "ticker": "KXBTC15M-26NOV281800-00", "client_order_id": "abc", "side": "ask", "count": "3.00",
        "price": "0.4700", "time_in_force": "immediate_or_cancel", "self_trade_prevention_type": "taker_at_cross",
    }
    assert "KALSHI-ACCESS-SIGNATURE" in call["headers"]
    assert resp["fill_count"] == "3.00"


def test_errors_and_validation():
    sess = FakeSession([FakeResp(404, {"error": "not found"})])
    k = KalshiClient("prod", session=sess)
    with pytest.raises(KalshiError) as e:
        k.get_market("NOPE")
    assert e.value.status == 404
    with pytest.raises(RuntimeError):
        k.get_balance()          # sin credenciales
    with pytest.raises(ValueError):
        k.create_order("T", "buy", 0.5, 1)


def test_public_get_has_no_auth_headers():
    sess = FakeSession([FakeResp(200, {"market": {"ticker": "T"}})])
    k = KalshiClient("prod", session=sess)
    assert k.get_market("T") == {"ticker": "T"}
    assert sess.calls[0]["headers"] == {}
    assert sess.calls[0]["url"] == "https://api.elections.kalshi.com/trade-api/v2/markets/T"
