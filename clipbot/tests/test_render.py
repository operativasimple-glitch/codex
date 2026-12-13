import pytest

from clipbot.clips.audio import loudness_per_second
from clipbot.clips.moments import Moment, Word
from clipbot.clips.render import build_ass, render_clip
from conftest import ffprobe


def test_build_ass_groups_and_times():
    ws = [Word("hola", 10.0, 10.3), Word("qué", 10.3, 10.5), Word("tal", 10.5, 10.8),
          Word("amigo.", 10.8, 11.2), Word("{x}", 13.0, 13.4), Word("fuera", 25.0, 25.5)]
    ass = build_ass(ws, 10.0, 20.0)
    assert "PlayResX: 1080" in ass and "PlayResY: 1920" in ass
    lines = [ln for ln in ass.splitlines() if ln.startswith("Dialogue:")]
    assert len(lines) == 3
    assert lines[0].endswith("HOLA QUÉ TAL") and "0:00:00.00,0:00:00.80" in lines[0]
    assert lines[1].endswith("AMIGO.") and lines[2].endswith("X")


def test_loudness(sample_video):
    lv = loudness_per_second(sample_video)
    assert len(lv) == 30 and max(lv) == pytest.approx(1.0)


def test_render_clip_is_vertical(sample_video, tmp_path):
    out = render_clip(sample_video, Moment(5, 10, 1.0, ""), [Word("hey", 5.2, 5.6)], tmp_path / "c.mp4")
    w, h, dur = ffprobe(out)
    assert (w, h) == (1080, 1920) and abs(dur - 5) < 0.3


def test_render_clip_bad_source_raises(tmp_path):
    bad = tmp_path / "bad.mp4"
    bad.write_text("not a video")
    with pytest.raises(RuntimeError):
        render_clip(bad, Moment(0, 2, 1.0, ""), [], tmp_path / "o.mp4")
