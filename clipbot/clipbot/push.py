"""Web Push notifications to the app (works on an iPhone once the app is on the home screen)."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

from .store import Store


def load_vapid(data_dir: Path) -> tuple[str, str]:
    """(private key PEM, public key for the browser); created once and kept in data_dir."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    data_dir = Path(data_dir)
    priv_file, pub_file = data_dir / "vapid_private.pem", data_dir / "vapid_public.txt"
    if not priv_file.exists():
        data_dir.mkdir(parents=True, exist_ok=True)
        key = ec.generate_private_key(ec.SECP256R1())
        pem = key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        ).decode()
        raw = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        priv_file.write_text(pem)
        priv_file.chmod(0o600)
        pub_file.write_text(base64.urlsafe_b64encode(raw).decode().rstrip("="))
    return priv_file.read_text(), pub_file.read_text().strip()


def send_push(store: Store, data_dir: Path, title: str, body: str, url: str = "/", webpush=None) -> int:
    """Send a notification to every subscribed device; returns how many got it."""
    from pywebpush import WebPushException
    from pywebpush import webpush as real_webpush

    webpush = webpush or real_webpush
    load_vapid(data_dir)  # make sure the keys exist
    key_file = str(Path(data_dir) / "vapid_private.pem")  # pywebpush reads PEM from a file path
    # Push services want a contact URL (no path). On Railway the app's own domain is set for us.
    domain = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "localhost")
    claims = {"sub": os.environ.get("VAPID_SUB", f"https://{domain}")}
    payload = json.dumps({"title": title, "body": body, "url": url})
    delivered = 0
    for sub in store.list_push_subs():
        try:
            webpush(subscription_info=sub, data=payload, vapid_private_key=key_file, vapid_claims=dict(claims))
            delivered += 1
        except WebPushException as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            if status in (404, 410):  # the device unsubscribed
                store.remove_push_sub(sub.get("endpoint", ""))
        except Exception:
            pass
    return delivered
