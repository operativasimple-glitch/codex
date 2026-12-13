"""Video → transcript → best moments → vertical clips."""
from __future__ import annotations

from pathlib import Path

from .audio import loudness_per_second
from .moments import Moment, pick_moments
from .render import render_clip
from .transcribe import transcribe  # noqa: F401  (looked up as pipeline.transcribe by the CLI and worker)


def make_clip_set(src: Path, out_dir: Path, transcriber, n: int = 8, min_len: float = 20,
                  max_len: float = 60, subtitles: bool = True) -> list[tuple[Path, Moment]]:
    """Render clip_01.mp4… into out_dir and return (file, moment) pairs; [] and no folder when no moments.

    subtitles=False leaves the words out of the render, for videos that already carry their own text.
    """
    src, out_dir = Path(src), Path(out_dir)
    words = transcriber(src)
    moments = pick_moments(words, loudness_per_second(src), n=n, min_len=min_len, max_len=max_len)
    if not moments:
        return []
    out_dir.mkdir(parents=True, exist_ok=True)
    shown = words if subtitles else []
    return [(render_clip(src, m, shown, out_dir / f"clip_{i:02d}.mp4"), m) for i, m in enumerate(moments, 1)]


def _mmss(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 60}:{s % 60:02d}"


def make_clips(src: Path, out_dir: Path, transcriber, n: int = 8, min_len: float = 20,
               max_len: float = 60) -> list[Path]:
    """Like make_clip_set, plus clips.txt with each clip's times and text."""
    pairs = make_clip_set(src, out_dir, transcriber, n=n, min_len=min_len, max_len=max_len)
    if not pairs:
        return []
    notes = [f"{p.name}  {_mmss(m.start)}–{_mmss(m.end)}\n{m.text}\n" for p, m in pairs]
    (Path(out_dir) / "clips.txt").write_text("\n".join(notes), encoding="utf-8")
    return [p for p, _ in pairs]
