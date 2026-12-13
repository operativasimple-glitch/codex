import itertools

import pytest

from clipbot.clips.moments import Word, pick_moments


def speech(start, n_words, wps=3.0, first="hello", end_punct="."):
    """n_words evenly spaced words from `start`; the last one ends the sentence."""
    step = 1.0 / wps
    words = []
    for i in range(n_words):
        text = first if i == 0 else "word"
        if i == n_words - 1:
            text += end_punct
        s = start + i * step
        words.append(Word(text, s, s + step * 0.8))
    return words


def test_picks_non_overlapping_windows_within_bounds():
    words = speech(0, 90) + speech(30, 90) + speech(60, 90)  # three 30 s sentences
    ms = pick_moments(words, [0.5] * 100, n=8, min_len=20, max_len=60)
    assert ms and all(20 <= m.end - m.start <= 60 for m in ms)
    assert all(a.end <= b.start or b.end <= a.start for a, b in itertools.combinations(ms, 2))
    assert ms == sorted(ms, key=lambda m: m.score, reverse=True)


def test_hook_wins():
    words = speech(0, 75) + speech(25.5, 75, first="Nobody")
    ms = pick_moments(words, [0.5] * 60, n=1, min_len=20, max_len=30)
    assert ms[0].start == pytest.approx(25.5)


def test_louder_wins_when_otherwise_equal():
    words = speech(0, 75) + speech(25.5, 75)
    loud = [0.1] * 25 + [1.0] * 35
    ms = pick_moments(words, loud, n=1, min_len=20, max_len=30)
    assert ms[0].start == pytest.approx(25.5)


def test_moment_text_is_the_transcript():
    ms = pick_moments(speech(0, 75, first="Nobody"), [0.5] * 30, n=1, min_len=20, max_len=30)
    assert ms[0].text.startswith("Nobody word")


def test_empty_and_too_short():
    assert pick_moments([], [], n=3) == []
    assert pick_moments(speech(0, 15), [1.0] * 10, n=3, min_len=20) == []
