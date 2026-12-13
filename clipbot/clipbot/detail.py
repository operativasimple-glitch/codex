"""Facts from a campaign's own page (its visible text)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .campaign import PLATFORMS

_MONEY = r"\$\s?(\d[\d,]*(?:\.\d+)?)"
_SUMMARY_RATE = re.compile(r"pays creators " + _MONEY + r" per 1,?000 views", re.IGNORECASE)
_SUMMARY_PLATFORMS = re.compile(r"Platforms:\s*([^.\n]+)", re.IGNORECASE)
_SUMMARY_BUDGET = re.compile(_MONEY + r" of " + _MONEY + r" budget left", re.IGNORECASE)
_MIN_PAYOUT = re.compile(r"Min payout\s*\n\s*" + _MONEY, re.IGNORECASE)
_MAX_PAYOUT = re.compile(r"Max payout\s*\n\s*" + _MONEY, re.IGNORECASE)
_LAUNCHED = re.compile(r"^Launched .+ ago$", re.IGNORECASE)
_PRIVATE = re.compile(r"private campaign|only pages \d+\s?k", re.IGNORECASE)
_LOCKED = re.compile(r"visible once you join", re.IGNORECASE)
_TAG = re.compile(r"(?<![\w/])([#@][A-Za-z0-9_][\w.]*)")
_SECTION_END = re.compile(r"^(—|views|reference materials|brief|content requirements|top clippers)$", re.IGNORECASE)


@dataclass
class Detail:
    rate: float | None = None
    platforms: list[str] = field(default_factory=list)
    budget_left: float | None = None
    budget: float | None = None
    min_payout: float | None = None
    max_payout: float | None = None
    category: str | None = None
    private: bool = False
    locked: bool = False
    requirements: str = ""
    tags: list[str] = field(default_factory=list)


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _first(rx: re.Pattern, text: str) -> float | None:
    m = rx.search(text)
    return _num(m.group(1)) if m else None


def parse_detail(text: str) -> Detail:
    d = Detail()
    d.rate = _first(_SUMMARY_RATE, text)
    m = _SUMMARY_PLATFORMS.search(text)
    if m:
        names = m.group(1).lower()
        found = {"tiktok": "tiktok" in names, "instagram": "instagram" in names,
                 "youtube": "youtube" in names, "x": bool(re.search(r"\b(x|twitter)\b", names))}
        d.platforms = [p for p in PLATFORMS if found[p]]
    m = _SUMMARY_BUDGET.search(text)
    if m:
        d.budget_left, d.budget = _num(m.group(1)), _num(m.group(2))
    d.min_payout = _first(_MIN_PAYOUT, text)
    d.max_payout = _first(_MAX_PAYOUT, text)

    lines = [ln.strip() for ln in text.splitlines()]
    nonempty = [ln for ln in lines if ln]
    for i, ln in enumerate(nonempty):
        if _LAUNCHED.match(ln) and i + 1 < len(nonempty):
            d.category = nonempty[i + 1]
            break
    for i, ln in enumerate(nonempty):
        if ln.lower() == "creator requirements":
            req = []
            for nxt in nonempty[i + 1 :]:
                if _SECTION_END.match(nxt):
                    break
                req.append(nxt)
            d.requirements = " ".join(req)[:300]
            break

    d.private = bool(_PRIVATE.search(text))
    d.locked = bool(_LOCKED.search(text))
    tags: list[str] = []
    for t in _TAG.findall(text):
        t = t.rstrip(".")
        if t not in tags:
            tags.append(t)
    d.tags = tags
    return d
