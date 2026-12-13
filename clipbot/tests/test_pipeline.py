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
