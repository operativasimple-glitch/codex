# Clipbot servidor + app Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run clipbot as one Railway service that finds campaigns, makes clips for joined campaigns, and delivers them to an installable Spanish web app with push notifications.

**Architecture:** FastAPI app (`clipbot.server`) serving a JSON API + static PWA (`clipbot/web/`), a background scheduler thread running `worker.run_cycle` every N minutes and a single clip-job thread, SQLite + files in a data dir (`/data` on Railway). Playwright is used from dedicated threads only (sync API is per-thread).

**Tech Stack:** FastAPI, uvicorn, python-multipart, httpx (tests), pywebpush + py-vapid, gdown, yt-dlp, faster-whisper, Playwright, ffmpeg, vanilla JS PWA, Docker.

**Spec:** `docs/superpowers/specs/2026-12-13-clipbot-servidor-design.md`

## Global Constraints

- All new code under `clipbot/`; user-facing text Spanish, identifiers English.
- Never auto-join campaigns, never post to social networks.
- Every API route except `GET /`, static assets, `POST /api/login` and `GET /api/health` requires the signed session cookie; clip files too.
- Secrets (`secret_key`, VAPID keys) auto-generated into the data dir if not given by env; `cr_session.json` is never served.
- Limits: 3 source videos per campaign, 90 min per video, 8 clips per video, one clip job at a time, ≤10 push alerts per cycle, ≤30 detail-page reads per cycle.
- Default filters drop private campaigns.

## Review Focus

- Wrong/missing password → 401 on every protected route and on `/clips/...` files.
- Campaign page still locked ("Visible once you join") → status `needs_join`, not an error; retried next cycle.
- Material link that fails to download → campaign gets `no_material` with a message, the cycle continues with other campaigns.
- Same campaign seen across cycles → stored once; detail fetched once.
- Server restarts mid-job → a campaign stuck in `processing` is put back to `joined` at startup.

---

### Task 1: Campaign detail page parsing + browser page reader

**Files:** Create `clipbot/clipbot/detail.py`; Modify `clipbot/clipbot/browser.py`; Test `clipbot/tests/test_detail.py`

**Interfaces:**
- `@dataclass Detail(rate: float | None, platforms: list[str], budget_left: float | None, budget: float | None, min_payout: float | None, max_payout: float | None, category: str | None, private: bool, locked: bool, requirements: str, tags: list[str])`
- `parse_detail(text: str) -> Detail` — from the page's innerText. Summary sentence `"<X> pays creators $4.00 per 1,000 views. Platforms: TikTok, Instagram, YouTube. $5,000.00 of $5,000.00 budget left."`; first `Min payout\n$N` / `Max payout\n$N`; category = the line after `Launched … ago`; `private` if `Private campaign` or `Only pages \d+K` (case-insensitive) appears; `locked` if `Visible once you join` appears; `requirements` = text after `Creator requirements` up to the next blank-ish section line (≤300 chars); `tags` = unique `#\w+` and `@[\w.]+` tokens.
- `browser.fetch_page(url: str, storage_state: str | Path | None = None, save_html: Path | None = None) -> Page` with `@dataclass Page(text: str, links: list[str], html: str, final_url: str)`; waits for DOMContentLoaded + 5 s.

**Tests:** real texts captured 2026-12-13 for UNO (private, $4, $5,000 left of $5,000, min 40, max 1000, category Entertainment, locked) and Fundingpips ($5, $1,261.25 left of $4,000, max 100, not private, locked); a joined-page fixture text with `#fundingpips @fundingpips` → tags.

### Task 2: Library tables in Store

**Files:** Modify `clipbot/clipbot/store.py`; Test `clipbot/tests/test_library.py`

**Interfaces (Store methods):**
- tables `campaigns(id PK, title, url, rate, budget, paid, source, first_seen, detail_json, status DEFAULT 'new', status_msg, dismissed INT DEFAULT 0)`, `clips(id PK AUTOINCREMENT, campaign_id, file, start, end, text, caption, created, post_id)`, `push_subs(endpoint PK, data)`, `kv(key PK, value)`.
- `upsert_campaign(c: Campaign) -> bool` (True if new; updates rate/budget/paid otherwise)
- `set_detail(cid: str, d: Detail)`, `get_campaign(cid) -> dict | None`, `list_campaigns(statuses: list[str] | None = None, include_dismissed=False) -> list[dict]` (dict has Campaign fields + `detail` dict or None + `status`, `status_msg`, `score`), sorted by score desc.
- `set_status(cid, status, msg="")`, `dismiss(cid)`, `campaigns_needing_detail(limit) -> list[dict]`, `reset_processing()` (processing → joined).
- `add_clip(cid, file, start, end, text, caption) -> int`, `list_clips(cid=None) -> list[dict]`, `get_clip(id)`, `link_clip_post(clip_id, post_id)`.
- `add_push_sub(endpoint, data: dict)`, `remove_push_sub(endpoint)`, `list_push_subs() -> list[dict]`, `kv_get(key, default=None)`, `kv_set(key, value)`.
- `posts_list() -> list[dict]` (for the earnings screen).

**Tests:** upsert new/existing; detail round-trip; list sorted by score and hides dismissed; status transitions; reset_processing; clip add/list/link; push subs; kv.

### Task 3: Material links and downloads

**Files:** Create `clipbot/clipbot/materials.py`; Test `clipbot/tests/test_materials.py`

**Interfaces:**
- `find_material_links(links: list[str]) -> list[str]` — keep, in order and unique, links whose host is in {youtube.com, youtu.be, drive.google.com, dropbox.com, vimeo.com, twitch.tv, kick.com, x.com, twitter.com, streamable.com, crusercontent.com} or path ends with `.mp4/.mov/.m4v/.webm`; drop contentrewards.com, the campaign creator's social profile roots (`youtube.com/@x` without `/watch`, `x.com/user` without `/status`, `tiktok.com`, `instagram.com`).
- `download_material(url: str, dest: Path) -> list[Path]` — Google Drive via `gdown` (file or folder), direct video URLs via `requests` streaming, everything else via `clips.download.download`. Returns only files whose name ends with a video extension.
- `video_duration(path: Path) -> float` via ffprobe.

**Tests:** link filtering cases; direct download from a local HTTP server; drive/yt dispatch with monkeypatched `gdown.download`/`download`.

### Task 4: Push notifications

**Files:** Create `clipbot/clipbot/push.py`; Test `clipbot/tests/test_push.py`

**Interfaces:**
- `load_vapid(data_dir: Path) -> tuple[str, str]` (private PEM path content, public key urlsafe-b64); generates + stores `vapid_private.pem`/`vapid_public.txt` once.
- `send_push(store: Store, data_dir: Path, title: str, body: str, url: str = "/", webpush=pywebpush.webpush) -> int` — sends to every sub; on HTTP 404/410 removes the sub; returns count delivered.

**Tests:** keys stable across calls; sends JSON payload `{"title","body","url"}`; 410 removes sub.

### Task 5: Worker: cycle + clip jobs

**Files:** Create `clipbot/clipbot/worker.py`; Test `clipbot/tests/test_worker.py`

**Interfaces:**
- `@dataclass Settings(data_dir: Path, app_password: str, interval_minutes: int = 30, whisper_model: str = "small", clips_per_video: int = 8, max_videos: int = 3, max_video_minutes: float = 90, detail_limit: int = 30)` with `clips_dir`, `debug_dir`, `session_file`, `db_file` properties.
- `run_cycle(config: Config, store: Store, settings: Settings, fetch=None, fetch_page=None, notify=None) -> dict` — radar fetch/parse/filter → `upsert_campaign`; details for `campaigns_needing_detail(detail_limit)`; private ones → `dismiss`; filter by `config.filters` again with detail rate; `notify(title, body, url)` for up to `config.max_alerts` new non-private ones; returns `{"new": n, "alerted": k}` and stores `kv last_cycle` JSON.
- `process_campaign(cid: str, store, settings, fetch_page=None, download=None, make_clips=None, notify=None) -> str` — status flow `joined → processing → ready | needs_join | no_material | error`; caption = `first sentence of clip text (≤120 chars) + " " + " ".join(detail tags)`; clips written to `clips_dir/<cid-short>/`.
- `process_manual(cid, source: str | Path, ...)` — same from a pasted URL or uploaded file.
- `class Scheduler(settings, config, store)` with `start()` (cycle thread + job thread draining a queue), `enqueue(cid, source=None)`; at start calls `store.reset_processing()` and enqueues `joined` campaigns.

**Tests:** run_cycle with fake fetchers (private dismissed, alert cap, detail only once); process_campaign locked → needs_join; no links → no_material; happy path with fake download/make_clips → ready + clips rows + caption with tags + notify called; download error → no_material msg.

### Task 6: Content Rewards login relay

**Files:** Create `clipbot/clipbot/login.py`; Test `clipbot/tests/test_login.py`, fixture `clipbot/tests/fixtures/login.html`

**Interfaces:**
- `class LoginRelay(session_file: Path, login_url: str = "https://contentrewards.com/login?role=creator")` with `send_code(email) -> None` and `verify(code) -> bool`, both blocking calls served by one dedicated Playwright thread; idle timeout 10 min. `send_code` fills `input[type=email]`, clicks the button whose text contains "Send code"; `verify` focuses the first visible text/tel/number input and types the code, presses Enter, waits ≤20 s for the URL to leave `/login`, then saves `storage_state` to `session_file`.

**Tests:** fixture page that shows a 6-box code form after "Send code" and navigates to `/done` on code `123456` (served by local HTTP server) → `verify("123456")` True and session file written; wrong code → False.

### Task 7: FastAPI server

**Files:** Create `clipbot/clipbot/server.py`; Modify `clipbot/pyproject.toml` (extra `server = [fastapi, uvicorn[standard], python-multipart, pywebpush, gdown, httpx]`); Test `clipbot/tests/test_server.py`

**Interfaces:** `create_app(settings: Settings, store: Store, config: Config, scheduler=None, relay=None) -> FastAPI`. Routes:
- `POST /api/login {password}` → sets cookie `cb` (HMAC-SHA256 of "ok" + timestamp with `secret_key`), 401 if wrong. `GET /api/health` → `{"ok": true}`.
- `GET /api/campaigns` (status new, not dismissed), `POST /api/campaigns/{cid}/joined`, `POST /api/campaigns/{cid}/dismiss`, `POST /api/campaigns/{cid}/material` (form `url` or file `video`).
- `GET /api/clips` → campaigns with status in joined/processing/ready/needs_join/no_material/error, each with its clips (file URL `/clips/<path>`).
- `POST /api/clips/{id}/posted {url}` → `store.add_post(title, url, rate)` + link. `GET /api/earnings` → report rows + posts; `POST /api/posts/{id}/views {views}`.
- `GET /api/status` → last cycle, session connected (file exists), push key, filters. `POST /api/filters`.
- `POST /api/cr/send-code {email}`, `POST /api/cr/verify {code}`.
- `GET /api/push/key`, `POST /api/push/subscribe`, `POST /api/push/test`.
- `GET /clips/{path}` (auth, path confined to clips_dir). Static `web/` at `/`.

**Tests:** login ok/wrong; 401 without cookie on API and clips; campaigns list; joined enqueues; material url enqueues; posted creates post; views update; path traversal blocked; static index served.

### Task 8: Web app (PWA)

**Files:** Create `clipbot/clipbot/web/index.html`, `app.js`, `sw.js`, `manifest.json`, `icon-192.png`, `icon-512.png`; Test `clipbot/tests/test_web.py` (Playwright against a live uvicorn with seeded data)

Screens per spec (login, Campañas, Clips, Ganancias, Ajustes). Share: on opening the Clips tab, each clip's blob is fetched lazily; "Compartir" uses `navigator.share({files:[new File([blob], name, {type:"video/mp4"})], text: caption})` when `navigator.canShare({files})`, else falls back to download. Service worker: cache shell, `push` → `showNotification`, `notificationclick` → open url.

**Tests:** login flow shows campaigns; Clips tab lists a seeded clip with a working `<video src>` and "Copiar texto"; screenshot check at 390x844 by eye.

### Task 9: Entrypoint, Docker, Railway, docs

**Files:** Modify `clipbot/clipbot/cli.py` (`servidor [--datos DIR] [--host] [--port]`), Create `clipbot/Dockerfile`, `clipbot/railway.json`, `clipbot/.dockerignore`, Modify `clipbot/README.md` (sección "En un servidor (Railway)")

**Interfaces:** `servidor` reads env `APP_PASSWORD` (required; exits 1 with Spanish message if missing), `PORT`, `DATA_DIR` (default `/data`), `WHISPER_MODEL`, `INTERVALO_MINUTOS`; builds Settings/Store/Config (config from `DATA_DIR/config.yaml` or defaults), starts Scheduler and LoginRelay, runs uvicorn.

**Tests:** CLI exits 1 without APP_PASSWORD; `servidor` boots on a free port with a temp data dir and `/api/health` answers (scheduler disabled via env `CLIPBOT_NO_SCHEDULER=1` in the test).
