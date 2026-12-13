"""Campaign model and parsing of the visible text of a campaign card."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_MONEY = r"\$\s?(\d[\d,]*(?:\.\d+)?)"
_AMOUNT = r"\$\s?(\d[\d,]*(?:\.\d+)?\s?[KkMm]?)\b"  # money that may be written as $3.4K
_RATE_RE = re.compile(
    _MONEY + r"\s*(?:/|per)\s*(1\s?k|1,?000,?000|1,?000|1\s?m|million|thousand)\b",
    re.IGNORECASE,
)
_CPM_RE = re.compile(r"CPM:?\s*" + _MONEY + r"|" + _MONEY + r"\s*CPM\b", re.IGNORECASE)
_PAID_OF_RE = re.compile(_AMOUNT + r"\s+of\s+" + _AMOUNT + r"\s+paid", re.IGNORECASE)
_PAID_SLASH_RE = re.compile(_AMOUNT + r"\s*/\s*" + _AMOUNT)  # "$3.4K /$15K" (paid / budget)
_BUDGET_RE = re.compile(
    r"budget:?\s*" + _AMOUNT + r"|" + _AMOUNT + r"\s+(?:total\s+)?budget\b", re.IGNORECASE
)
_LABEL_PREFIX_RE = re.compile(r"^(preview|view|open|ver)\s+", re.IGNORECASE)

PLATFORMS = ("tiktok", "instagram", "youtube", "x")
_PLATFORM_RES = {
    "tiktok": re.compile(r"\btik\s?tok\b", re.IGNORECASE),
    "instagram": re.compile(r"\b(instagram|reels)\b", re.IGNORECASE),
    "youtube": re.compile(r"\b(youtube|shorts)\b", re.IGNORECASE),
    "x": re.compile(r"\b(X|Twitter)\b"),
}
_NOT_TITLE = re.compile(r"^(clipping|ugc|logo|\d+\s?%)$", re.IGNORECASE)


@dataclass
class Campaign:
    id: str
    title: str
    url: str | None
    rate: float  # dollars per 1,000 views
    budget: float | None
    paid: float | None
    platforms: list[str] = field(default_factory=list)
    source: str = ""

    @property
    def remaining(self) -> float | None:
        if self.budget is None:
            return None
        return self.budget - (self.paid or 0.0)


def _num(s: str) -> float:
    s = s.replace(",", "").replace(" ", "")
    mult = {"k": 1_000, "m": 1_000_000}.get(s[-1:].lower(), 1)
    return float(s.rstrip("KkMm")) * mult


def _parse_rate(text: str) -> float | None:
    m = _RATE_RE.search(text)
    if m:
        value, unit = _num(m.group(1)), m.group(2).lower().replace(" ", "")
        per_million = unit in ("1m", "million") or unit.replace(",", "") == "1000000"
        return round(value / 1000, 6) if per_million else value
    m = _CPM_RE.search(text)
    if m:
        return _num(m.group(1) or m.group(2))
    return None


def _parse_budget(text: str) -> tuple[float | None, float | None]:
    m = _PAID_OF_RE.search(text) or _PAID_SLASH_RE.search(text)
    if m:
        return _num(m.group(2)), _num(m.group(1))
    m = _BUDGET_RE.search(text)
    if m:
        return _num(m.group(1) or m.group(2)), None
    return None, None


def _platforms_in(line: str) -> list[str]:
    return [p for p in PLATFORMS if _PLATFORM_RES[p].search(line)]


def _is_platform_line(line: str) -> bool:
    rest = re.sub(r"platforms?:", "", line, flags=re.IGNORECASE)
    for p in PLATFORMS:
        rest = _PLATFORM_RES[p].sub("", rest)
    return bool(_platforms_in(line)) and not re.sub(r"[\s,·|/]", "", rest)


def parse_card(text: str, url: str | None, source: str = "", label: str | None = None) -> Campaign | None:
    """Turn the visible text of a campaign card into a Campaign, or None if it has no rate.

    `label` is the card link's accessible name (e.g. "Preview <campaign name>"), the
    most reliable title when the site provides one.
    """
    rate = _parse_rate(text)
    if rate is None:
        return None
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = _LABEL_PREFIX_RE.sub("", (label or "").strip()) or next(
        (
            ln
            for ln in lines
            if "$" not in ln and not _is_platform_line(ln) and not _NOT_TITLE.match(ln)
        ),
        "",
    )
    platforms: list[str] = []
    for ln in lines:
        if not _is_platform_line(ln):
            continue  # only lines that list platforms, so "X" or "Instagram" in a title doesn't count
        for p in _platforms_in(ln):
            if p not in platforms:
                platforms.append(p)
    platforms.sort(key=PLATFORMS.index)
    # Titles often advertise money ("$5 per 1K views", "$50K Budget"); the card's own
    # figures are what counts, so read rate and budget without the title line.
    body = "\n".join(ln for ln in lines if ln != title)
    rate = _parse_rate(body) or rate
    budget, paid = _parse_budget(body)
    return Campaign(
        id=url or f"title:{title.lower()}",
        title=title,
        url=url,
        rate=rate,
        budget=budget,
        paid=paid,
        platforms=platforms,
        source=source,
    )


def score(c: Campaign) -> float:
    """Higher is better: pay per 1K, weighted by how much budget is left."""
    remaining = c.remaining
    factor = 0.5 if remaining is None else max(remaining, 0.0) / (max(remaining, 0.0) + 1000)
    burned = bool(c.budget and c.paid and c.paid / c.budget > 0.8)
    return c.rate * factor * (0.5 if burned else 1.0)


def passes(c: Campaign, f) -> bool:
    """Whether a campaign meets the user's filters (a clipbot.config.Filters)."""
    if c.rate < f.min_rate:
        return False
    if c.remaining is not None and c.remaining < f.min_remaining:
        return False
    if c.platforms and not set(c.platforms) & set(f.platforms):
        return False
    title = c.title.lower()
    return not any(w.lower() in title for w in f.exclude)
