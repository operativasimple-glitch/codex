"""The app's server: JSON API, clip files and the installable web app."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import Config, Filters
from .detail import talks_about_paying
from .push import load_vapid
from .store import Store
from .worker import RulesError, Settings, read_rules, short_id

WEB_DIR = Path(__file__).parent / "web"
COOKIE = "cb"
_COOKIE_DAYS = 180
_OPEN_PATHS = {"/api/login", "/api/health"}
_LOGIN_MAX_FAILS = 8
_LOGIN_WINDOW = 15 * 60
_CLIP_STATUSES = ["joined", "processing", "ready", "needs_join", "needs_session", "no_material", "error"]


def _secret(settings: Settings) -> bytes:
    f = settings.data_dir / "secret_key"
    if not f.exists():
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        f.write_text(secrets.token_hex(32))
        f.chmod(0o600)
    return f.read_text().strip().encode()


def _sign(secret: bytes, ts: str) -> str:
    return hmac.new(secret, ts.encode(), hashlib.sha256).hexdigest()


def _valid(secret: bytes, cookie: str | None) -> bool:
    if not cookie or "." not in cookie:
        return False
    ts, sig = cookie.split(".", 1)
    if not hmac.compare_digest(sig, _sign(secret, ts)):
        return False
    try:
        return time.time() - int(ts) < _COOKIE_DAYS * 86400
    except ValueError:
        return False


def _client_ip(request: Request) -> str:
    # Railway's edge appends the real address last; earlier entries can be forged by the client.
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded.strip():
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "?"


def apply_filters(config: Config, data: dict) -> None:
    f = config.filters
    config.filters = Filters(
        min_rate=float(data.get("min_rate", f.min_rate)),
        min_remaining=float(data.get("min_remaining", f.min_remaining)),
        platforms=list(data.get("platforms", f.platforms)),
        exclude=[w for w in data.get("exclude", f.exclude) if str(w).strip()],
    )


def _marked(rules: list[str] | None) -> list[dict] | None:
    """Each rule with a flag for whether it talks about paid promotion; None if not read yet."""
    if rules is None:
        return None
    return [{"text": r, "paid": talks_about_paying(r)} for r in rules]


def create_app(settings: Settings, store: Store, config: Config, scheduler=None, relay=None,
               push_sender=None, fetch_page=None) -> FastAPI:
    app = FastAPI(title="Clipbot", docs_url=None, redoc_url=None)
    secret = _secret(settings)
    login_fails: dict[str, list[float]] = {}
    saved = store.kv_get("filters")
    if saved:
        apply_filters(config, saved)

    @app.middleware("http")
    async def require_login(request: Request, call_next):
        path = request.url.path
        protected = (path.startswith("/api/") and path not in _OPEN_PATHS) or path.startswith("/clips/")
        if protected and not _valid(secret, request.cookies.get(COOKIE)):
            return JSONResponse({"error": "Inicia sesión"}, status_code=401)
        return await call_next(request)

    def by_key(key: str) -> dict:
        for row in store.list_campaigns(include_dismissed=True):
            if short_id(row["id"]) == key:
                return row
        raise HTTPException(404, "No encuentro esa campaña")

    def campaign_json(row: dict) -> dict:
        out = {k: row[k] for k in ("title", "url", "rate", "budget", "paid", "remaining", "status", "status_msg")}
        out["key"] = short_id(row["id"])
        out["subtitles"] = row["subtitles"]
        out["detail"] = row["detail"]
        out["rules"] = _marked((row["detail"] or {}).get("rules"))
        return out

    # --- session ---------------------------------------------------------------

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.post("/api/login")
    async def login(request: Request, response: Response):
        body = await request.json()
        ip, now = _client_ip(request), time.time()
        fails = [t for t in login_fails.get(ip, []) if now - t < _LOGIN_WINDOW]
        if len(fails) >= _LOGIN_MAX_FAILS:
            raise HTTPException(429, "Demasiados intentos. Espera 15 minutos y vuelve a probar.")
        if not hmac.compare_digest(str(body.get("password", "")).encode(), settings.app_password.encode()):
            login_fails[ip] = fails + [now]
            raise HTTPException(401, "Contraseña incorrecta")
        login_fails.pop(ip, None)
        ts = str(int(time.time()))
        secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
        response.set_cookie(COOKIE, f"{ts}.{_sign(secret, ts)}", max_age=_COOKIE_DAYS * 86400,
                            httponly=True, samesite="lax", secure=secure)
        return {"ok": True}

    # --- campaigns ---------------------------------------------------------------

    @app.get("/api/campaigns")
    def campaigns():
        return [campaign_json(r) for r in store.list_campaigns(["new"])]

    @app.post("/api/campaigns/{key}/joined")
    def joined(key: str):
        row = by_key(key)
        if scheduler:
            scheduler.enqueue(row["id"])
        return {"ok": True}

    @app.post("/api/campaigns/{key}/redo")
    async def redo(key: str, request: Request):
        row = by_key(key)
        store.set_redo(row["id"], bool((await request.json()).get("subtitles", True)))
        if scheduler:
            scheduler.enqueue(row["id"])
        return {"ok": True}

    @app.post("/api/campaigns/{key}/rules")
    async def rules(key: str):
        row = by_key(key)
        try:
            found = await run_in_threadpool(read_rules, row["id"], store, settings, fetch_page)
        except RulesError as e:
            raise HTTPException(400, str(e))
        return {"rules": _marked(found)}

    @app.post("/api/campaigns/{key}/dismiss")
    def dismiss(key: str):
        store.dismiss(by_key(key)["id"])
        return {"ok": True}

    @app.post("/api/campaigns/{key}/material")
    async def material(key: str, url: str = Form(""), video: UploadFile | None = File(None)):
        row = by_key(key)
        if video is not None and video.filename:
            uploads = settings.data_dir / "uploads"
            uploads.mkdir(parents=True, exist_ok=True)
            dest = uploads / f"{uuid.uuid4().hex}{Path(video.filename).suffix.lower() or '.mp4'}"
            with open(dest, "wb") as f:
                while chunk := await video.read(1 << 20):
                    f.write(chunk)
            source = dest
        elif url.strip().startswith("http"):
            source = url.strip()
        else:
            raise HTTPException(400, "Pega un enlace o elige un vídeo")
        if scheduler:
            scheduler.enqueue(row["id"], source=source)
        return {"ok": True}

    # --- clips -------------------------------------------------------------------

    @app.get("/api/clips")
    def clips():
        posts = {p["id"]: p for p in store.posts_list()}
        by_campaign: dict[str, list[dict]] = {}
        for c in store.list_clips():
            by_campaign.setdefault(c["campaign_id"], []).append(c)
        groups = []
        for row in store.list_campaigns(include_dismissed=True):
            items = by_campaign.get(row["id"], [])
            if row["status"] not in _CLIP_STATUSES and not items:
                continue
            g = campaign_json(row)
            g["clips"] = [
                {
                    "id": c["id"],
                    "url": f"/clips/{c['file']}",
                    "caption": c["caption"],
                    "text": c["text"],
                    "duration": round(c["end"] - c["start"], 1),
                    "post_url": posts.get(c["post_id"], {}).get("url") if c["post_id"] else None,
                }
                for c in reversed(items)
            ]
            groups.append(g)
        groups.sort(key=lambda g: (g["status"] != "processing", not g["clips"]))
        return groups

    @app.post("/api/clips/{clip_id}/posted")
    async def posted(clip_id: int, request: Request):
        clip = store.get_clip(clip_id)
        if not clip:
            raise HTTPException(404, "No encuentro ese clip")
        url = str((await request.json()).get("url", "")).strip()
        if not url.startswith("http"):
            raise HTTPException(400, "Pega el enlace del post")
        row = store.get_campaign(clip["campaign_id"])
        rate = ((row.get("detail") or {}).get("rate")) or row["rate"]
        store.link_clip_post(clip_id, store.add_post(row["title"], url, rate))
        return {"ok": True}

    @app.get("/clips/{path:path}")
    def clip_file(path: str):
        base = settings.clips_dir.resolve()
        target = (base / path).resolve()
        if base not in target.parents or not target.is_file():
            raise HTTPException(404, "No existe")
        return FileResponse(target, media_type="video/mp4")

    # --- earnings ----------------------------------------------------------------

    @app.get("/api/earnings")
    def earnings():
        return {"rows": [asdict(r) for r in store.report(config.fee)], "posts": store.posts_list(), "fee": config.fee}

    @app.post("/api/posts/{post_id}/views")
    async def views(post_id: int, request: Request):
        n = int((await request.json()).get("views", 0))
        try:
            store.set_views(post_id, max(n, 0))
        except KeyError:
            raise HTTPException(404, "No encuentro ese post")
        return {"ok": True}

    # --- settings ----------------------------------------------------------------

    @app.get("/api/status")
    def status():
        return {
            "last_cycle": store.kv_get("last_cycle"),
            "session": settings.session_file.exists(),
            "queue": scheduler.jobs.qsize() if scheduler is not None and hasattr(scheduler, "jobs") else 0,
            "filters": asdict(config.filters),
        }

    @app.post("/api/filters")
    async def filters(request: Request):
        data = await request.json()
        apply_filters(config, data)
        store.kv_set("filters", asdict(config.filters))
        return {"ok": True}

    @app.post("/api/cr/send-code")
    async def cr_send_code(request: Request):
        email = str((await request.json()).get("email", "")).strip()
        if "@" not in email or relay is None:
            raise HTTPException(400, "Escribe tu email")
        try:
            await run_in_threadpool(relay.send_code, email)
        except Exception as e:
            raise HTTPException(400, str(e))
        return {"ok": True}

    @app.post("/api/cr/verify")
    async def cr_verify(request: Request):
        code = str((await request.json()).get("code", "")).strip()
        try:
            ok = bool(relay and await run_in_threadpool(relay.verify, code))
        except Exception as e:
            raise HTTPException(400, str(e))
        if ok and scheduler:
            for row in store.list_campaigns(["needs_session"], include_dismissed=True):
                scheduler.enqueue(row["id"])
        return {"ok": ok}

    @app.get("/api/debug/login.png")
    def debug_login_png():
        shot = settings.debug_dir / "login.png"
        if not shot.exists():
            raise HTTPException(404, "Todavía no hay captura de la página de Content Rewards")
        return FileResponse(shot, media_type="image/png", headers={"Cache-Control": "no-store"})

    @app.get("/api/push/key")
    def push_key():
        return {"key": load_vapid(settings.data_dir)[1]}

    @app.post("/api/push/subscribe")
    async def push_subscribe(request: Request):
        sub = await request.json()
        if not sub.get("endpoint"):
            raise HTTPException(400, "Suscripción no válida")
        store.add_push_sub(sub["endpoint"], sub)
        return {"ok": True}

    @app.post("/api/push/test")
    def push_test():
        sent = push_sender("Clipbot funciona", "Así te llegarán los avisos.", "/") if push_sender else 0
        return {"sent": sent}

    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app
