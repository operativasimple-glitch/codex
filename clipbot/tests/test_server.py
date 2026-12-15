import pytest
from fastapi.testclient import TestClient

from clipbot.campaign import Campaign
from clipbot.config import Config, Filters, Source
from clipbot.detail import Detail
from clipbot.server import create_app
from clipbot.store import Store
from clipbot.worker import Settings, short_id

CID = "https://cr/c/1"


class FakeScheduler:
    def __init__(self):
        self.calls = []

    def enqueue(self, cid, source=None):
        self.calls.append((cid, source))


class FakeRelay:
    def __init__(self):
        self.sent = []

    def send_code(self, email):
        self.sent.append(email)

    def verify(self, code):
        return code == "123456"


@pytest.fixture
def env(tmp_path):
    settings = Settings(data_dir=tmp_path, app_password="secreto")
    store = Store(settings.db_file)
    store.upsert_campaign(Campaign(CID, "Acme", CID, 2.0, 5000.0, 1000.0, [], "CR"))
    store.set_detail(CID, Detail(rate=2.0, max_payout=100.0, category="Tech"))
    (settings.clips_dir / "abc").mkdir(parents=True)
    (settings.clips_dir / "abc" / "clip_01.mp4").write_bytes(b"0123456789" * 100)
    store.add_clip(CID, "abc/clip_01.mp4", 1.0, 25.0, "hola mundo", "hola mundo #acme")
    sched, relay, pushes = FakeScheduler(), FakeRelay(), []
    config = Config(sources=[Source("CR", "https://cr")], filters=Filters())
    app = create_app(settings, store, config, scheduler=sched, relay=relay,
                     push_sender=lambda t, b, u: pushes.append((t, b, u)) or 1)
    client = TestClient(app)
    return client, store, sched, relay, pushes, settings


def login(client):
    assert client.post("/api/login", json={"password": "secreto"}).status_code == 200


def test_login_wrong_password_and_protected_routes(env):
    client, *_ = env
    assert client.post("/api/login", json={"password": "nope"}).status_code == 401
    for path in ["/api/campaigns", "/api/clips", "/api/earnings", "/api/status", "/clips/abc/clip_01.mp4"]:
        assert client.get(path).status_code == 401, path
    assert client.get("/api/health").json() == {"ok": True}
    assert "Clipbot" in client.get("/").text


def test_campaigns_and_join(env):
    client, store, sched, *_ = env
    login(client)
    rows = client.get("/api/campaigns").json()
    assert rows[0]["title"] == "Acme" and rows[0]["detail"]["max_payout"] == 100.0
    key = rows[0]["key"]
    assert key == short_id(CID)
    assert client.post(f"/api/campaigns/{key}/joined").status_code == 200
    assert sched.calls == [(CID, None)]
    assert client.post("/api/campaigns/nope/joined").status_code == 404


def test_dismiss_hides_campaign(env):
    client, store, *_ = env
    login(client)
    key = short_id(CID)
    client.post(f"/api/campaigns/{key}/dismiss")
    assert client.get("/api/campaigns").json() == []


def test_material_by_link_and_upload(env):
    client, store, sched, relay, pushes, settings = env
    login(client)
    key = short_id(CID)
    assert client.post(f"/api/campaigns/{key}/material", data={"url": "https://youtu.be/x"}).status_code == 200
    r = client.post(f"/api/campaigns/{key}/material", files={"video": ("ep.mp4", b"data", "video/mp4")})
    assert r.status_code == 200
    assert sched.calls[0] == (CID, "https://youtu.be/x")
    uploaded = sched.calls[1][1]
    assert uploaded.exists() and uploaded.read_bytes() == b"data"
    assert client.post(f"/api/campaigns/{key}/material", data={}).status_code == 400


def test_clips_listing_posting_and_earnings(env):
    client, store, *_ = env
    login(client)
    store.set_status(CID, "ready", "1 clips listos")
    groups = client.get("/api/clips").json()
    assert groups[0]["title"] == "Acme" and groups[0]["status"] == "ready"
    clip = groups[0]["clips"][0]
    assert clip["url"] == "/clips/abc/clip_01.mp4" and clip["caption"] == "hola mundo #acme"
    assert client.post(f"/api/clips/{clip['id']}/posted", json={"url": "https://tiktok.com/@me/video/1"}).status_code == 200
    assert client.get("/api/clips").json()[0]["clips"][0]["post_url"] == "https://tiktok.com/@me/video/1"
    posts = client.get("/api/earnings").json()["posts"]
    assert client.post(f"/api/posts/{posts[0]['id']}/views", json={"views": 50000}).status_code == 200
    rows = client.get("/api/earnings").json()["rows"]
    assert rows[0]["campaign"] == "Acme" and rows[0]["gross"] == 100.0 and rows[0]["net"] == 90.0


def test_clip_file_supports_ranges_and_blocks_traversal(env):
    client, *_ = env
    login(client)
    full = client.get("/clips/abc/clip_01.mp4")
    assert full.status_code == 200 and len(full.content) == 1000
    part = client.get("/clips/abc/clip_01.mp4", headers={"Range": "bytes=0-9"})
    assert part.status_code == 206 and part.content == b"0123456789"
    assert client.get("/clips/../clipbot.db").status_code in (403, 404)
    assert client.get("/clips/..%2Fclipbot.db").status_code in (403, 404)


def test_content_rewards_login_relay(env):
    client, store, sched, relay, *_ = env
    login(client)
    assert client.post("/api/cr/send-code", json={"email": "me@x.com"}).status_code == 200
    assert relay.sent == ["me@x.com"]
    assert client.post("/api/cr/verify", json={"code": "000000"}).json() == {"ok": False}
    store.set_status(CID, "needs_session", "Conecta")
    assert client.post("/api/cr/verify", json={"code": "123456"}).json() == {"ok": True}
    assert (CID, None) in sched.calls  # campaigns waiting for the session are retried


def test_push_subscribe_key_and_test(env):
    client, store, sched, relay, pushes, settings = env
    login(client)
    key = client.get("/api/push/key").json()["key"]
    assert len(key) > 80
    sub = {"endpoint": "https://push/1", "keys": {"p256dh": "a", "auth": "b"}}
    assert client.post("/api/push/subscribe", json=sub).status_code == 200
    assert store.list_push_subs() == [sub]
    assert client.post("/api/push/test").json() == {"sent": 1}
    assert pushes[0][0].startswith("Clipbot")


def test_status_and_filters(env):
    client, store, *_ = env
    login(client)
    st = client.get("/api/status").json()
    assert st["session"] is False and st["filters"]["min_rate"] == 1.0
    assert client.post("/api/filters", json={"min_rate": 2.5, "min_remaining": 100, "exclude": ["casino"]}).status_code == 200
    assert client.get("/api/status").json()["filters"]["min_rate"] == 2.5
    assert store.kv_get("filters")["exclude"] == ["casino"]


def test_login_locks_after_too_many_wrong_passwords(env):
    client, *_ = env
    for _ in range(8):
        assert client.post("/api/login", json={"password": "nope"}).status_code == 401
    r = client.post("/api/login", json={"password": "secreto"})
    assert r.status_code == 429
    assert "intentos" in r.json()["detail"]
    other = {"x-forwarded-for": "203.0.113.9"}
    assert client.post("/api/login", json={"password": "secreto"}, headers=other).status_code == 200


def test_login_screenshot_is_behind_the_password(env):
    client, *_, settings = env
    assert client.get("/api/debug/login.png").status_code == 401
    login(client)
    assert client.get("/api/debug/login.png").status_code == 404
    settings.debug_dir.mkdir(parents=True, exist_ok=True)
    (settings.debug_dir / "login.png").write_bytes(b"\x89PNG fake")
    r = client.get("/api/debug/login.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"


def test_send_code_does_not_freeze_the_app(tmp_path):
    import asyncio
    import threading

    import httpx

    release = threading.Event()

    class SlowRelay(FakeRelay):
        def send_code(self, email):
            release.wait(5)

    settings = Settings(data_dir=tmp_path, app_password="secreto")
    app = create_app(settings, Store(settings.db_file), Config(sources=[], filters=Filters()), relay=SlowRelay())

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            await c.post("/api/login", json={"password": "secreto"})
            slow = asyncio.create_task(c.post("/api/cr/send-code", json={"email": "me@x.com"}))
            await asyncio.sleep(0.2)
            health = await c.get("/api/health")
            still_waiting = not slow.done()
            release.set()
            return health.status_code, still_waiting, (await slow).status_code

    assert asyncio.run(run()) == (200, True, 200)


def test_redo_sets_subtitles_and_queues(env):
    client, store, sched, *_ = env
    login(client)
    group = client.get("/api/clips").json()[0]
    assert group["subtitles"] is True
    assert client.post(f"/api/campaigns/{group['key']}/redo", json={"subtitles": False}).json() == {"ok": True}
    assert store.get_campaign(CID)["subtitles"] is False and sched.calls == [(CID, None)]
    assert client.get("/api/clips").json()[0]["subtitles"] is False
    assert client.post("/api/campaigns/nope/redo", json={"subtitles": False}).status_code == 404


def test_rules_route_reads_and_marks(tmp_path):
    from clipbot.browser import Page

    settings = Settings(data_dir=tmp_path, app_password="secreto")
    store = Store(settings.db_file)
    store.upsert_campaign(Campaign(CID, "Acme", CID, 2.0, 5000.0, 1000.0, [], "CR"))
    store.set_status(CID, "ready")
    settings.session_file.write_text("{}")
    page = "Content requirements\n2 rules\nTag @acme.\nNo paid promotion.\nReference materials"
    app = create_app(settings, store, Config(sources=[], filters=Filters()),
                     fetch_page=lambda url, **k: Page(page, [], "", url))
    client = TestClient(app)
    login(client)
    key = client.get("/api/clips").json()[0]["key"]
    assert client.get("/api/clips").json()[0]["rules"] is None
    r = client.post(f"/api/campaigns/{key}/rules")
    assert r.json() == {"rules": [{"text": "Tag @acme.", "paid": False}, {"text": "No paid promotion.", "paid": True}]}
    assert client.get("/api/clips").json()[0]["rules"][1]["paid"] is True


def test_rules_route_reports_missing_session(env):
    client, *_ = env
    login(client)
    key = client.get("/api/clips").json()[0]["key"]
    r = client.post(f"/api/campaigns/{key}/rules")
    assert r.status_code == 400 and r.json()["detail"] == "Conecta tu cuenta de Content Rewards en Ajustes."
    assert client.post("/api/campaigns/nope/rules").status_code == 404
