import json
from types import SimpleNamespace

from pywebpush import WebPushException

from clipbot.push import load_vapid, send_push
from clipbot.store import Store


def test_vapid_keys_are_created_once(tmp_path):
    priv1, pub1 = load_vapid(tmp_path)
    priv2, pub2 = load_vapid(tmp_path)
    assert (priv1, pub1) == (priv2, pub2)
    assert "PRIVATE KEY" in priv1 and len(pub1) > 80 and "=" not in pub1


def test_send_push_payload_and_cleanup(tmp_path):
    store = Store(tmp_path / "db")
    store.add_push_sub("https://push/ok", {"endpoint": "https://push/ok", "keys": {"p256dh": "a", "auth": "b"}})
    store.add_push_sub("https://push/gone", {"endpoint": "https://push/gone", "keys": {"p256dh": "a", "auth": "b"}})
    sent = []

    def fake_webpush(subscription_info, data, vapid_private_key, vapid_claims):
        if subscription_info["endpoint"].endswith("gone"):
            raise WebPushException("gone", response=SimpleNamespace(status_code=410))
        sent.append((subscription_info["endpoint"], json.loads(data), vapid_claims["sub"]))

    n = send_push(store, tmp_path, "Clips listos", "8 clips de Acme", "/#clips", webpush=fake_webpush)
    assert n == 1
    assert sent[0][1] == {"title": "Clips listos", "body": "8 clips de Acme", "url": "/#clips"}
    assert sent[0][2].startswith(("mailto:", "https://"))
    assert [s["endpoint"] for s in store.list_push_subs()] == ["https://push/ok"]


def test_send_push_other_errors_keep_subscription(tmp_path):
    store = Store(tmp_path / "db")
    store.add_push_sub("https://push/x", {"endpoint": "https://push/x", "keys": {}})

    def flaky(**k):
        raise WebPushException("boom", response=SimpleNamespace(status_code=500))

    assert send_push(store, tmp_path, "t", "b", webpush=lambda **k: flaky(**k)) == 0
    assert len(store.list_push_subs()) == 1


def test_real_webpush_encrypts_and_signs(tmp_path, monkeypatch):
    import base64
    import os

    import pywebpush
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    browser_key = ec.generate_private_key(ec.SECP256R1())
    p256dh = base64.urlsafe_b64encode(browser_key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)).decode().rstrip("=")
    auth = base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip("=")
    store = Store(tmp_path / "db")
    store.add_push_sub("https://web.push.apple.com/abc", {"endpoint": "https://web.push.apple.com/abc",
                                                          "keys": {"p256dh": p256dh, "auth": auth}})
    posted = []

    def fake_post(url, data=None, headers=None, timeout=None, **k):
        posted.append((url, headers))
        return SimpleNamespace(status_code=201, text="", headers={})

    monkeypatch.setattr(pywebpush.requests, "post", fake_post)
    assert send_push(store, tmp_path, "Hola", "Prueba") == 1
    url, headers = posted[0]
    assert url == "https://web.push.apple.com/abc"
    assert headers["Authorization"].startswith("vapid t=")
