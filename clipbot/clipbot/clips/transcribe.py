"""Speech to words with timestamps (faster-whisper)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from .moments import Word

SAMPLE_RATE = 16000


def words_from_segments(segments) -> list[Word]:
    out: list[Word] = []
    for seg in segments:
        for w in getattr(seg, "words", None) or []:
            text = (w.word or "").strip()
            if text:
                out.append(Word(text, float(w.start), float(w.end)))
    return out


def load_audio(path: Path) -> np.ndarray:
    """Mono 16 kHz float32 samples read with ffmpeg; empty when the video has no sound.

    faster-whisper's own reader breaks with new PyAV releases (open() got 'metadata_errors'),
    so it gets the samples instead of the file.
    """
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "-"],
        capture_output=True,
    )
    if r.returncode != 0:
        err = r.stderr.decode(errors="replace").strip()
        if "does not contain any stream" in err:
            return np.zeros(0, dtype=np.float32)
        raise RuntimeError("ffmpeg no ha podido leer el audio: " + err[-300:])
    return np.frombuffer(r.stdout, dtype=np.float32)


def transcribe(path: Path, model: str = "small", language: str | None = None) -> list[Word]:
    audio = load_audio(path)
    if audio.size == 0:
        return []
    from faster_whisper import WhisperModel

    whisper = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _info = whisper.transcribe(audio, language=language, word_timestamps=True, vad_filter=True)
    return words_from_segments(segments)
