from pathlib import Path

import pytest

pytest.importorskip("playwright")
from clipbot.browser import fetch_cards  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.browser
def test_fetch_cards_from_js_page():
    cards = fetch_cards((FIXTURES / "listing.html").as_uri(), scrolls=1)
    assert len(cards) == 2
    assert cards[0].url.endswith("/c/1") and "$0.9 / 1K" in cards[0].text
    assert cards[1].url.endswith("/c/2") and "Gym Brand" in cards[1].text


@pytest.mark.browser
def test_fetch_cards_saves_html(tmp_path):
    dest = tmp_path / "page.html"
    fetch_cards((FIXTURES / "listing.html").as_uri(), scrolls=0, save_html=dest)
    assert "Dracula Nights" in dest.read_text(encoding="utf-8")
