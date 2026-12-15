"""Background work for the server: find campaigns, read joined ones, make clips."""
from __future__ import annotations

import hashlib
import queue
import re
import shutil
import subprocess
import threading
import time
import traceback
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import browser
from . import radar
from .campaign import parse_card, passes
from .clips.pipeline import make_clip_set
from .config import Config
from .detail import parse_detail
from .materials import download_material, find_material_links, video_duration
from .store import Store


@dataclass
class Settings:
    data_dir: Path
    app_password: str = ""
    interval_minutes: int = 30
    whisper_model: str = "small"
    clips_per_video: int = 8
    max_videos: int = 3
    max_video_minutes: float = 90
    detail_limit: int = 30
    clip_min: float = 20
    clip_max: float = 60
    keep_days: int = 10

    def __post_init__(self):
        self.data_dir = Path(self.data_dir)

    @property
    def clips_dir(self) -> Path:
        return self.data_dir / "clips"

    @property
    def work_dir(self) -> Path:
        return self.data_dir / "work"

    @property
    def debug_dir(self) -> Path:
        return self.data_dir / "debug"

    @property
    def session_file(self) -> Path:
        return self.data_dir / "cr_session.json"

    @property
    def db_file(self) -> Path:
        return self.data_dir / "clipbot.db"


def short_id(cid: str) -> str:
    return hashlib.sha1(cid.encode()).hexdigest()[:10]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _alert_text(rows: list[dict]) -> tuple[str, str]:
    n = len(rows)
    title = "1 campaña nueva" if n == 1 else f"{n} campañas nuevas"
    lines = [f"{r['title']} · ${(r['detail'] or {}).get('rate') or r['rate']:g}/1K" for r in rows[:3]]
    if n > 3:
        lines.append(f"y {n - 3} más")
    return title, "\n".join(lines)


def run_cycle(config: Config, store: Store, settings: Settings, fetch=None, fetch_page=None, notify=None) -> dict:
    """One radar pass: store new campaigns, read the best ones' pages, send one summary alert."""
    fetch = fetch or radar.fetch_cards
    fetch_page = fetch_page or browser.fetch_page
    new_ids: list[str] = []
    for source in config.sources:
        for url in source.urls():
            try:
                cards = fetch(url)
            except Exception as e:
                print(f"Error leyendo {url}: {e}")
                continue
            for card in cards:
                c = parse_card(card.text, card.url, source.name, card.label)
                if c is not None and passes(c, config.filters) and store.upsert_campaign(c):
                    new_ids.append(c.id)

    for row in store.campaigns_needing_detail(settings.detail_limit):
        try:
            page = fetch_page(row["url"])
        except Exception as e:
            print(f"Error leyendo la campaña {row['url']}: {e}")
            continue
        detail = parse_detail(page.text)
        store.set_detail(row["id"], detail)
        if detail.private:
            store.dismiss(row["id"])

    fresh = set(new_ids)
    alert = [r for r in store.list_campaigns(["new"]) if r["id"] in fresh and r["detail"] is not None]
    alert = alert[: config.max_alerts]
    if alert and notify:
        title, body = _alert_text(alert)
        notify(title, body, "/#campanas")
    store.kv_set("last_cycle", {"at": _now(), "new": len(new_ids), "alerted": len(alert)})
    return {"new": len(new_ids), "alerted": len(alert)}


def _caption(text: str, tags: list[str]) -> str:
    first = re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0][:120].strip()
    return (first + " " + " ".join(tags)).strip()


def _trim(src: Path, seconds: float, dest: Path) -> Path:
    out = dest / f"{src.stem}_corto{src.suffix}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-t", f"{seconds:.0f}", "-c", "copy", str(out)],
                   check=True)
    return out


def _default_transcriber(settings: Settings):
    from .clips import pipeline

    return lambda p: pipeline.transcribe(p, model=settings.whisper_model)


def _clips_from_videos(cid, videos, store, settings, transcriber, tags) -> int:
    made = 0
    base = settings.clips_dir / short_id(cid)
    subtitles = store.get_campaign(cid)["subtitles"]
    for k, video in enumerate(videos):
        out_dir = base / f"{int(time.time())}_{k}"
        pairs = make_clip_set(video, out_dir, transcriber, n=settings.clips_per_video,
                              min_len=settings.clip_min, max_len=settings.clip_max, subtitles=subtitles)
        for path, m in pairs:
            rel = path.relative_to(settings.clips_dir).as_posix()
            store.add_clip(cid, rel, m.start, m.end, m.text, _caption(m.text, tags))
            made += 1
    if made:  # a pending «Rehacer» replaces the unpublished clips only once new ones exist
        _delete_clips(store, settings, store.clips_to_replace(cid))
        store.clear_redo(cid)
    return made


def _prepare(video: Path, settings: Settings, work: Path) -> Path:
    limit = settings.max_video_minutes * 60
    return _trim(video, limit, work) if video_duration(video) > limit else video


def _finish(cid, store, made, errors, notify, title) -> str:
    if made:
        store.set_status(cid, "ready", f"{made} clips listos")
        if notify:
            notify(f"Clips listos: {title}", f"{made} clips para publicar", "/#clips")
        return "ready"
    msg = "No he podido sacar clips del material."
    if errors:
        msg += " " + " · ".join(errors)[:250]
    store.set_status(cid, "no_material", msg + " Pega un enlace o sube el vídeo.")
    return "no_material"


_NO_SESSION = "Conecta tu cuenta de Content Rewards en Ajustes."
_EXPIRED = "Tu sesión de Content Rewards ha caducado. Vuelve a conectarla en Ajustes."


class RulesError(Exception):
    """Why a campaign's rules could not be read, in words for the app."""


def _signed_out(text: str) -> bool:
    head = "\n".join(text.splitlines()[:12])
    return bool(re.search(r"^\s*sign in\s*$", head, re.IGNORECASE | re.MULTILINE))


def read_rules(cid: str, store: Store, settings: Settings, fetch_page=None) -> list[str]:
    """Open a joined campaign's page with the saved session and keep its rules; makes no clips."""
    fetch_page = fetch_page or browser.fetch_page
    if not settings.session_file.exists():
        raise RulesError(_NO_SESSION)
    c = store.get_campaign(cid)
    page = fetch_page(c["url"], storage_state=settings.session_file,
                      save_html=settings.debug_dir / f"{short_id(cid)}.html")
    if _signed_out(page.text):
        raise RulesError(_EXPIRED)
    detail = parse_detail(page.text)
    if detail.locked:
        raise RulesError("Content Rewards dice que no estás apuntado a esta campaña.")
    store.set_detail(cid, detail)
    return detail.rules


def process_campaign(cid, store: Store, settings: Settings, fetch_page=None, download=None,
                     transcriber=None, notify=None) -> str:
    """Read a joined campaign with the user's session, download its videos and make clips."""
    fetch_page = fetch_page or browser.fetch_page
    download = download or download_material
    transcriber = transcriber or _default_transcriber(settings)
    c = store.get_campaign(cid)
    if not settings.session_file.exists():
        store.set_status(cid, "needs_session", _NO_SESSION)
        return "needs_session"
    store.set_status(cid, "processing", "Buscando el material…")
    work = settings.work_dir / short_id(cid)
    try:
        page = fetch_page(c["url"], storage_state=settings.session_file,
                          save_html=settings.debug_dir / f"{short_id(cid)}.html")
        if _signed_out(page.text):
            store.set_status(cid, "needs_session", _EXPIRED)
            return "needs_session"
        detail = parse_detail(page.text)
        store.set_detail(cid, detail)
        if detail.locked:
            store.set_status(cid, "needs_join", "Apúntate en Content Rewards y vuelve a pulsar «Ya me he apuntado».")
            return "needs_join"
        links = find_material_links(page.links)
        if not links:
            store.set_status(cid, "no_material", "No he encontrado vídeos en el material. Pega un enlace o sube el vídeo.")
            return "no_material"
        store.set_status(cid, "processing", "Descargando el material…")
        videos, errors = [], []
        for i, link in enumerate(links):
            if len(videos) >= settings.max_videos:
                break
            try:
                got = download(link, work / f"m{i}")
            except Exception as e:
                errors.append(f"{link}: {e}"[:160])
                continue
            for v in got[: settings.max_videos - len(videos)]:
                videos.append(_prepare(v, settings, work))
        store.set_status(cid, "processing", "Haciendo clips…")
        made = _clips_from_videos(cid, videos, store, settings, transcriber, detail.tags)
        return _finish(cid, store, made, errors, notify, c["title"])
    except Exception as e:
        traceback.print_exc()
        store.set_status(cid, "error", f"Error: {e}"[:300])
        return "error"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def process_manual(cid, source, store: Store, settings: Settings, download=None, transcriber=None,
                   notify=None) -> str:
    """Make clips for a campaign from a pasted link or an uploaded file."""
    download = download or download_material
    transcriber = transcriber or _default_transcriber(settings)
    c = store.get_campaign(cid)
    store.set_status(cid, "processing", "Preparando tu vídeo…")
    work = settings.work_dir / f"{short_id(cid)}_manual"
    errors: list[str] = []
    try:
        if isinstance(source, Path) or not str(source).startswith("http"):
            videos = [Path(source)]
        else:
            try:
                videos = download(str(source), work)[: settings.max_videos]
            except Exception as e:
                errors.append(str(e)[:160])
                videos = []
        videos = [_prepare(v, settings, work) for v in videos]
        store.set_status(cid, "processing", "Haciendo clips…")
        tags = ((c.get("detail") or {}).get("tags")) or []
        made = _clips_from_videos(cid, videos, store, settings, transcriber, tags)
        return _finish(cid, store, made, errors, notify, c["title"])
    except Exception as e:
        traceback.print_exc()
        store.set_status(cid, "error", f"Error: {e}"[:300])
        return "error"
    finally:
        shutil.rmtree(work, ignore_errors=True)
        if isinstance(source, Path) and settings.data_dir in Path(source).parents:
            Path(source).unlink(missing_ok=True)  # uploads are kept only until clipped


def _delete_clips(store: Store, settings: Settings, clips: list[dict]) -> None:
    """Remove the clips' rows and files, and any folders left empty under clips/."""
    base = settings.clips_dir.resolve()
    for clip in clips:
        f = (base / clip["file"]).resolve()
        if base in f.parents:
            f.unlink(missing_ok=True)
            d = f.parent
            while d != base and base in d.parents and d.is_dir() and not any(d.iterdir()):
                d.rmdir()
                d = d.parent
        store.delete_clip(clip["id"])


def cleanup_clips(store: Store, settings: Settings, now: str | None = None) -> int:
    """Delete clips older than settings.keep_days so the disk doesn't fill up; returns how many."""
    ref = datetime.fromisoformat(now) if now else datetime.now(timezone.utc)
    cutoff = (ref - timedelta(days=settings.keep_days)).isoformat(timespec="seconds")
    old = store.clips_created_before(cutoff)
    _delete_clips(store, settings, old)
    touched = {clip["campaign_id"] for clip in old}
    for cid in touched:
        row = store.get_campaign(cid)
        if row and row["status"] == "ready" and not store.list_clips(cid):
            store.set_status(cid, "done", "")
    return len(old)


class Scheduler:
    """Runs the radar every few minutes and one clip job at a time, in background threads."""

    def __init__(self, settings: Settings, config: Config, store: Store, notify=None,
                 cycle=run_cycle, campaign_job=process_campaign, manual_job=process_manual):
        self.settings, self.config, self.store, self.notify = settings, config, store, notify
        self._cycle, self._campaign_job, self._manual_job = cycle, campaign_job, manual_job
        self.jobs: queue.Queue = queue.Queue()
        self._pending: set[str] = set()
        self._lock = threading.Lock()

    def enqueue(self, cid: str, source=None) -> None:
        with self._lock:
            if source is None and cid in self._pending:
                return
            if source is None:
                self._pending.add(cid)
        self.store.set_status(cid, "joined", "En cola…")
        self.jobs.put((cid, source))

    def start(self, run_cycles: bool = True) -> None:
        self.store.reset_processing()
        for row in self.store.list_campaigns(["joined"], include_dismissed=True):
            self.enqueue(row["id"])
        threading.Thread(target=self._job_loop, daemon=True, name="clipbot-jobs").start()
        if run_cycles:
            threading.Thread(target=self._cycle_loop, daemon=True, name="clipbot-radar").start()

    def _cycle_loop(self) -> None:
        while True:
            try:
                self._cycle(self.config, self.store, self.settings, notify=self.notify)
                for row in self.store.list_campaigns(["needs_join"], include_dismissed=True):
                    self.enqueue(row["id"])  # maybe joined since
            except Exception:
                traceback.print_exc()
            try:
                cleanup_clips(self.store, self.settings)
            except Exception:
                traceback.print_exc()
            time.sleep(self.settings.interval_minutes * 60)

    def _job_loop(self) -> None:
        while True:
            cid, source = self.jobs.get()
            try:
                if source is None:
                    self._campaign_job(cid, self.store, self.settings, notify=self.notify)
                else:
                    self._manual_job(cid, source, self.store, self.settings, notify=self.notify)
            except Exception:
                traceback.print_exc()
            finally:
                with self._lock:
                    self._pending.discard(cid)
                self.jobs.task_done()
