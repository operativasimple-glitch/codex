"""Download a video from a link (YouTube, TikTok, X, Twitch…) with yt-dlp."""
from __future__ import annotations

from pathlib import Path


def is_url(s: str) -> bool:
    return s.startswith(("http://", "https://"))


def download(url: str, dest_dir: Path) -> Path:
    """Download the video at url into dest_dir (at most 1080p, mp4) and return its path."""
    import yt_dlp

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    opts = {
        "format": "bv*[height<=?1080]+ba/b[height<=?1080]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(dest_dir / "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "noprogress": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        done = info.get("requested_downloads") or []
        path = Path(done[0]["filepath"]) if done and done[0].get("filepath") else Path(ydl.prepare_filename(info))
    return path
