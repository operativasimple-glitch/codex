"""How loud each second of a video is."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

RATE = 8000


def loudness_per_second(path: Path) -> list[float]:
    """RMS of each second of audio, divided by the loudest second; [] when there is no audio."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
        capture_output=True,
    )
    if r.returncode != 0 or not r.stdout:
        return []
    samples = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32)
    seconds = len(samples) // RATE
    if len(samples) - seconds * RATE >= RATE // 2:  # keep a last partial second if it is at least half
        seconds += 1
        samples = np.pad(samples, (0, seconds * RATE - len(samples)))
    if seconds == 0:
        return []
    rms = np.sqrt((samples[: seconds * RATE].reshape(seconds, RATE) ** 2).mean(axis=1))
    peak = float(rms.max())
    if peak <= 0:
        return [0.0] * seconds
    return (rms / peak).tolist()
