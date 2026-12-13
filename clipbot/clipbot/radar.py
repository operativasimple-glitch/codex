"""One pass of the campaign radar: fetch, parse, filter, rank, alert new ones."""
from __future__ import annotations

import re
from pathlib import Path

from . import browser
from .browser import RawCard  # noqa: F401  (re-exported for callers)
from .campaign import Campaign, parse_card, passes, score
from .config import Config
from .notify import format_alert, notify
from .store import Store

fetch_cards = browser.fetch_cards


def _html_name(url: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", url).strip("_")[:120] + ".html"


def run_once(
    config: Config,
    store: Store,
    fetch=None,
    send=notify,
    save_html_dir: Path | None = None,
) -> list[Campaign]:
    """Check every source once; return the new (or better-paying) campaigns, best first.

    Only the best `config.max_alerts` of them are sent as alerts, so the first run
    doesn't flood Telegram; all of them are remembered.
    """
    fetch = fetch or fetch_cards
    found: dict[str, Campaign] = {}
    for source in config.sources:
        for url in source.urls():
            kwargs = {}
            if save_html_dir is not None:
                kwargs["save_html"] = Path(save_html_dir) / _html_name(url)
            try:
                cards = fetch(url, **kwargs)
            except Exception as e:  # one bad page must not stop the radar
                print(f"Error leyendo {url}: {e}")
                continue
            for card in cards:
                c = parse_card(card.text, card.url, source.name, card.label)
                if c is not None and passes(c, config.filters):
                    found.setdefault(c.id, c)

    new = [c for c in sorted(found.values(), key=score, reverse=True) if store.is_new_or_better(c)]
    for i, c in enumerate(new):
        if i < config.max_alerts:
            send(format_alert(c))
        store.mark_seen(c)
    return new
