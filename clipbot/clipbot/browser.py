"""Open a campaign listing in headless Chromium and pull out every campaign card."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)

# Finds the smallest blocks that each hold exactly one "pay per 1K" figure.
# Blocks that don't repeat on the page (a header banner, a promo) are dropped
# when there are repeated ones, because listing cards always come in a series.
_FIND_CARDS_JS = r"""
() => {
  const rate = () => /\$\s?[\d.,]+\s*(\/|per)\s*1\s?(k|m|,?000)|cpm/gi;
  const count = (t) => ((t || "").match(rate()) || []).length;
  const hidden = "script,style,noscript,template";
  const leaves = [...document.querySelectorAll("body *")].filter(el =>
    !el.closest(hidden) && count(el.textContent) > 0 && ![...el.children].some(ch => count(ch.textContent) > 0));
  const cards = new Set();
  for (let el of leaves) {
    // A link is a natural card boundary: start from it, so a title that itself
    // mentions a rate ("$5 per 1,000 views") doesn't split the card in two.
    const a = el.closest("a");
    if (a && count(a.innerText) <= 3 && (a.innerText || "").length < 2000) el = a;
    const own = Math.max(count(el.innerText), 1);
    while (el.parentElement && el.parentElement !== document.body &&
           count(el.parentElement.innerText) <= own &&
           (el.parentElement.innerText || "").length < 2000) {
      el = el.parentElement;
    }
    cards.add(el);
  }
  const sig = (el) => el.tagName + "." + (typeof el.className === "string" ? el.className : "");
  const groups = {};
  for (const el of cards) (groups[sig(el)] = groups[sig(el)] || []).push(el);
  const repeated = Object.values(groups).filter(g => g.length > 1).flat();
  const keep = repeated.length ? repeated : [...cards];
  const ordered = [...cards].filter(el => keep.includes(el));
  return ordered.map(el => {
    const a = el.closest("a") || el.querySelector("a");
    const label = a ? (a.getAttribute("aria-label") || a.getAttribute("title")) : null;
    return {text: el.innerText, url: a ? a.href : null, label};
  });
}
"""


_HAS_RATE_JS = r"""
() => /\$\s?[\d.,]+\s*(\/|per)\s*1\s?(k|m|,?000)|cpm/i.test(document.body ? document.body.innerText : "")
"""


@dataclass
class RawCard:
    text: str
    url: str | None
    label: str | None = None  # the card link's accessible name, often the campaign title


def fetch_cards(url: str, scrolls: int = 6, save_html: Path | None = None) -> list[RawCard]:
    """Render the page, scroll to load more, and return one RawCard per campaign card."""
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeout
        from playwright.sync_api import sync_playwright
    except ImportError as e:  # pragma: no cover - depends on the install
        raise RuntimeError(
            "Falta Playwright. Instálalo con: pip install 'clipbot[radar]' && playwright install chromium"
        ) from e

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=os.environ.get("CLIPBOT_CHROMIUM") or None)
        try:
            page = browser.new_context(user_agent=_USER_AGENT, viewport={"width": 1366, "height": 900}).new_page()
            # Listing sites keep connections open (live updates), so "network idle" may
            # never come. Load the page, then wait until a pay-per-1K figure shows up.
            page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            try:
                page.wait_for_function(_HAS_RATE_JS, timeout=20_000)
            except PlaywrightTimeout:
                pass  # no campaigns on this page; the caller gets an empty list
            for _ in range(scrolls):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(800)
            if save_html is not None:
                Path(save_html).parent.mkdir(parents=True, exist_ok=True)
                Path(save_html).write_text(page.content(), encoding="utf-8")
            found = page.evaluate(_FIND_CARDS_JS)
        finally:
            browser.close()

    cards, seen = [], set()
    for item in found:
        text = (item.get("text") or "").strip()
        if text and text not in seen:
            seen.add(text)
            cards.append(RawCard(text, item.get("url"), item.get("label")))
    return cards


@dataclass
class Page:
    text: str
    links: list[str]
    html: str
    final_url: str


def fetch_page(
    url: str,
    storage_state: str | Path | None = None,
    save_html: Path | None = None,
    wait_ms: int = 5000,
) -> Page:
    """Open one page (optionally with a saved login session) and return its text, links and HTML."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:  # pragma: no cover - depends on the install
        raise RuntimeError(
            "Falta Playwright. Instálalo con: pip install 'clipbot[radar]' && playwright install chromium"
        ) from e

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=os.environ.get("CLIPBOT_CHROMIUM") or None)
        try:
            context = browser.new_context(
                user_agent=_USER_AGENT,
                viewport={"width": 1366, "height": 900},
                storage_state=str(storage_state) if storage_state else None,
            )
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            if wait_ms:
                page.wait_for_timeout(wait_ms)
            html = page.content()
            if save_html is not None:
                Path(save_html).parent.mkdir(parents=True, exist_ok=True)
                Path(save_html).write_text(html, encoding="utf-8")
            text = page.evaluate("document.body ? document.body.innerText : ''")
            links = page.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.href)")
            final_url = page.url
        finally:
            browser.close()
    return Page(text=text, links=list(dict.fromkeys(links)), html=html, final_url=final_url)
