"""Subtitles and the vertical 1080x1920 render."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .moments import Moment, Word

MAX_WORDS = 3
LINE_GAP = 0.6

_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, \
Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, \
MarginV, Encoding
Style: Default,DejaVu Sans,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,6,0,2,60,60,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ts(seconds: float) -> str:
    cs = max(0, round(seconds * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _clean(text: str) -> str:
    return text.replace("{", "").replace("}", "").replace("\\", "").strip().upper()


def build_ass(words: list[Word], start: float, end: float) -> str:
    """ASS subtitles for [start, end]: up to 3 words a line, times relative to start."""
    inside = [w for w in words if w.end > start and w.start < end and _clean(w.text)]
    groups: list[list[Word]] = []
    cur: list[Word] = []
    for i, w in enumerate(inside):
        cur.append(w)
        nxt = inside[i + 1] if i + 1 < len(inside) else None
        if (len(cur) >= MAX_WORDS or w.text.rstrip().endswith((".", "?", "!", ","))
                or nxt is None or nxt.start - w.end > LINE_GAP):
            groups.append(cur)
            cur = []
    lines = [
        f"Dialogue: 0,{_ts(g[0].start - start)},{_ts(min(g[-1].end, end) - start)},Default,,0,0,0,,"
        + " ".join(_clean(w.text) for w in g)
        for g in groups
    ]
    return _HEADER + "".join(line + "\n" for line in lines)


def render_clip(src: Path, moment: Moment, words: list[Word], out: Path) -> Path:
    """Cut the moment, fill a 1080x1920 frame (blurred copy behind), burn the subtitles."""
    src, out = Path(src).resolve(), Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    duration = moment.end - moment.start
    graph = (
        "[0:v]split=2[bgsrc][fgsrc];"
        "[bgsrc]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];"
        "[fgsrc]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,ass=subs.ass[v]"
    )
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "subs.ass").write_text(build_ass(words, moment.start, moment.end), encoding="utf-8")
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{moment.start:.3f}", "-t", f"{duration:.3f}",
             "-i", str(src), "-filter_complex", graph, "-map", "[v]", "-map", "0:a?",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)],
            cwd=tmp, capture_output=True, text=True, errors="replace",
        )
    if r.returncode != 0 or not out.exists():
        raise RuntimeError("ffmpeg no ha podido hacer el clip: " + r.stderr.strip()[-800:])
    return out
