"""Speech to words with timestamps (faster-whisper)."""
from __future__ import annotations

from pathlib import Path

from .moments import Word


def words_from_segments(segments) -> list[Word]:
    out: list[Word] = []
    for seg in segments:
        for w in getattr(seg, "words", None) or []:
            text = (w.word or "").strip()
            if text:
                out.append(Word(text, float(w.start), float(w.end)))
    return out


def transcribe(path: Path, model: str = "small", language: str | None = None) -> list[Word]:
    from faster_whisper import WhisperModel

    whisper = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _info = whisper.transcribe(str(path), language=language, word_timestamps=True, vad_filter=True)
    return words_from_segments(segments)
