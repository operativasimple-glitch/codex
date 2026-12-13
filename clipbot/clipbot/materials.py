"""Find the campaign's reference videos among a page's links and download them."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import requests

from .clips.download import download as yt_download

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
_MEDIA_HOSTS = (
    "youtube.com", "youtu.be", "drive.google.com", "dropbox.com", "vimeo.com", "twitch.tv",
    "kick.com", "x.com", "twitter.com", "streamable.com", "crusercontent.com",
)


def _host(url: str) -> str:
    h = urlparse(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def _is_video_path(url: str) -> bool:
    return urlparse(url).path.lower().endswith(VIDEO_EXT)


def _is_profile(url: str) -> bool:
    """A brand's social profile, not a piece of content."""
    host, path = _host(url), urlparse(url).path
    if host.endswith("youtube.com"):
        return not (path.startswith("/watch") or path.startswith("/shorts/") or path.startswith("/live/"))
    if host in ("x.com", "twitter.com"):
        return "/status/" not in path
    if host in ("twitch.tv", "kick.com"):
        return path.count("/") < 2 and "videos" not in path
    return False


def find_material_links(links: list[str]) -> list[str]:
    out: list[str] = []
    for link in links:
        host = _host(link)
        if not link.startswith("http") or host.endswith("contentrewards.com"):
            continue
        media = any(host == h or host.endswith("." + h) for h in _MEDIA_HOSTS)
        if not (media or _is_video_path(link)) or _is_profile(link):
            continue
        if link not in out:
            out.append(link)
    return out


def _gdown_folder(url, output, quiet, use_cookies=False):  # pragma: no cover - network
    import gdown

    return gdown.download_folder(url, output=output, quiet=quiet, use_cookies=use_cookies)


def _gdown_file(url, output, quiet):  # pragma: no cover - network
    import gdown

    return gdown.download(url, output=output, quiet=quiet, fuzzy=True)


def _direct(url: str, dest: Path) -> Path:
    if "dropbox.com" in _host(url):
        parts = urlparse(url)
        q = parse_qs(parts.query)
        q["dl"] = ["1"]
        url = urlunparse(parts._replace(query=urlencode(q, doseq=True)))
    name = re.sub(r"[^\w.-]+", "_", Path(urlparse(url).path).name) or "video.mp4"
    out = dest / name
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return out


def download_material(url: str, dest: Path) -> list[Path]:
    """Download one material link into dest; return the video files it produced."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    host = _host(url)
    if host == "drive.google.com":
        if "/folders/" in url:
            try:
                got = _gdown_folder(url, output=str(dest), quiet=True) or []
            except Exception:
                # gdown raises at the end when any one item failed, after downloading the rest: keep those.
                got = sorted(p for p in dest.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXT)
                if not got:
                    raise
        else:
            got = [_gdown_file(url, output=str(dest) + "/", quiet=True)]
        files = [Path(p) for p in got if p]
    elif _is_video_path(url):
        files = [_direct(url, dest)]
    else:
        files = [Path(yt_download(url, dest))]
    return [f for f in files if f.suffix.lower() in VIDEO_EXT and f.exists()]


def video_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(json.loads(r.stdout)["format"]["duration"])
    except (KeyError, ValueError, json.JSONDecodeError):
        return 0.0
