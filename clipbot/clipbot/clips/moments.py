"""Pick the moments of a transcript that make the best clips."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Moment:
    start: float
    end: float
    score: float
    text: str


HOOK_WORDS = {"nadie", "nunca", "secreto", "increíble", "never", "nobody", "secret", "insane", "crazy"}
SENTENCE_GAP = 1.0  # a pause longer than this ends a sentence
SILENCE_GAP = 1.5  # pauses longer than this count as dead air
HOOK_SECONDS = 3.0


def _sentences(words: list[Word]) -> list[list[Word]]:
    out: list[list[Word]] = []
    cur: list[Word] = []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if w.text.rstrip().endswith((".", "?", "!")) or nxt is None or nxt.start - w.end > SENTENCE_GAP:
            out.append(cur)
            cur = []
    return out


def _has_hook(words: list[Word], start: float) -> bool:
    for w in words:
        if w.start >= start + HOOK_SECONDS:
            break
        if "?" in w.text or "!" in w.text or any(c.isdigit() for c in w.text):
            return True
        if re.sub(r"[^\w]", "", w.text.lower()) in HOOK_WORDS:
            return True
    return False


def _score(words: list[Word], loudness: list[float]) -> float:
    start, end = words[0].start, words[-1].end
    duration = end - start
    wps = len(words) / duration
    hook = 1.0 if _has_hook(words, start) else 0.0
    window = loudness[int(start):int(end) + 1]
    mean_loud = sum(window) / len(window) if window else 0.0
    silence = sum(g for g in (b.start - a.end for a, b in zip(words, words[1:])) if g > SILENCE_GAP)
    return 0.4 * min(wps / 3, 1) + 0.3 * hook + 0.3 * mean_loud - 0.5 * (silence / duration)


def pick_moments(words: list[Word], loudness: list[float], n: int = 8,
                 min_len: float = 20, max_len: float = 60) -> list[Moment]:
    """Best non-overlapping runs of whole sentences lasting min_len..max_len seconds, best first."""
    sentences = _sentences(words)
    candidates: list[Moment] = []
    for i in range(len(sentences)):
        run: list[Word] = []
        for sentence in sentences[i:]:
            run = run + sentence
            span = run[-1].end - run[0].start
            if span > max_len:
                break
            if span >= min_len and span > 0:
                candidates.append(Moment(run[0].start, run[-1].end, _score(run, loudness),
                                         " ".join(w.text for w in run)))
    candidates.sort(key=lambda m: m.score, reverse=True)
    picked: list[Moment] = []
    for m in candidates:
        if len(picked) >= n:
            break
        if all(m.end <= p.start or p.end <= m.start for p in picked):
            picked.append(m)
    return picked
