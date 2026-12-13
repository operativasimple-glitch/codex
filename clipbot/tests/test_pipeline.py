from types import SimpleNamespace

from clipbot.cli import main
from clipbot.clips.download import is_url
from clipbot.clips.moments import Word
from clipbot.clips.pipeline import make_clips
from clipbot.clips.transcribe import words_from_segments


def test_words_from_segments():
    seg = SimpleNamespace(words=[SimpleNamespace(word=" Hola", start=0.0, end=0.4),
                                 SimpleNamespace(word=" ", start=0.4, end=0.5)])
    assert words_from_segments([seg]) == [Word("Hola", 0.0, 0.4)]


def test_words_from_segments_without_words():
    assert words_from_segments([SimpleNamespace(words=None)]) == []


def test_is_url():
    assert is_url("https://youtu.be/x") and is_url("http://a.b/c")
    assert not is_url("video.mp4") and not is_url("/home/me/https.mp4")


def fake_transcriber(path):
    return [Word(f"w{i}." if i % 10 == 9 else f"w{i}", i * 0.5, i * 0.5 + 0.4) for i in range(58)]


def test_make_clips_with_fake_transcriber(sample_video, tmp_path):
    paths = make_clips(sample_video, tmp_path, fake_transcriber, n=2, min_len=10, max_len=15)
    assert 1 <= len(paths) <= 2 and all(p.exists() for p in paths)
    assert [p.name for p in paths] == [f"clip_0{i}.mp4" for i in range(1, len(paths) + 1)]
    assert (tmp_path / "clips.txt").read_text(encoding="utf-8").count("clip_0") == len(paths)


def test_make_clips_no_moments_writes_nothing(sample_video, tmp_path):
    assert make_clips(sample_video, tmp_path / "o", lambda p: [], n=2) == []
    assert not (tmp_path / "o").exists()


def test_cli_clips_no_speech(sample_video, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("clipbot.clips.pipeline.transcribe", lambda p, **k: [])
    assert main(["clips", str(sample_video), "--salida", str(tmp_path / "o")]) == 0
    assert "No he encontrado momentos con voz de al menos 20 s." in capsys.readouterr().out


def test_cli_clips_makes_files(sample_video, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("clipbot.clips.pipeline.transcribe", lambda p, **k: fake_transcriber(p))
    out = tmp_path / "o"
    assert main(["clips", str(sample_video), "--salida", str(out), "--n", "1", "--min", "10", "--max", "15"]) == 0
    assert (out / "clip_01.mp4").exists()
    assert "1 clips" in capsys.readouterr().out


def test_cli_clips_missing_file(tmp_path, capsys):
    assert main(["clips", str(tmp_path / "nope.mp4")]) == 1
    assert "No encuentro" in capsys.readouterr().out


def test_make_clip_set_returns_moments(sample_video, tmp_path):
    from clipbot.clips.pipeline import make_clip_set

    pairs = make_clip_set(sample_video, tmp_path, fake_transcriber, n=1, min_len=10, max_len=15)
    assert len(pairs) == 1
    path, moment = pairs[0]
    assert path.exists() and moment.text.startswith("w") and 10 <= moment.end - moment.start <= 15


def test_load_audio_is_mono_16k_samples(sample_video):
    from clipbot.clips.transcribe import load_audio

    audio = load_audio(sample_video)
    assert audio.dtype.name == "float32" and abs(len(audio) / 16000 - 30) < 0.1
    assert 0.1 < abs(audio).max() <= 1.0


def test_video_without_sound_has_no_words(tmp_path):
    import subprocess

    from clipbot.clips.transcribe import load_audio, transcribe

    silent = tmp_path / "mudo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:duration=2",
                    "-c:v", "libx264", "-preset", "ultrafast", str(silent)], check=True)
    assert len(load_audio(silent)) == 0
    assert transcribe(silent) == []  # without loading the speech model


def test_transcribe_hands_whisper_the_samples_not_the_file(sample_video, monkeypatch):
    # faster-whisper's own file reader breaks with new PyAV releases (open() got 'metadata_errors').
    import sys

    import numpy as np

    from clipbot.clips.transcribe import transcribe

    got = {}

    class FakeWhisper:
        def __init__(self, name, **kw):
            got["model"] = name

        def transcribe(self, audio, **kw):
            got["audio"], got["kw"] = audio, kw
            seg = SimpleNamespace(words=[SimpleNamespace(word=" Hola", start=0.0, end=0.4)])
            return iter([seg]), None

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeWhisper))
    assert transcribe(sample_video, model="base", language="es") == [Word("Hola", 0.0, 0.4)]
    assert got["model"] == "base" and isinstance(got["audio"], np.ndarray) and len(got["audio"]) > 16000 * 29
    assert got["kw"]["language"] == "es" and got["kw"]["word_timestamps"] and got["kw"]["vad_filter"]


def test_make_clip_set_without_subtitles_renders_no_words(sample_video, tmp_path, monkeypatch):
    from clipbot.clips.pipeline import make_clip_set

    seen = []
    monkeypatch.setattr("clipbot.clips.pipeline.render_clip", lambda s, m, w, o: seen.append(w) or o)
    make_clip_set(sample_video, tmp_path, fake_transcriber, n=1, min_len=10, max_len=15, subtitles=False)
    assert seen == [[]]
