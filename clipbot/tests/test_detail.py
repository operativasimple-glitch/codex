from pathlib import Path

import pytest

from clipbot.detail import parse_detail

FIX = Path(__file__).parent / "fixtures"


def test_private_big_pages_campaign():
    d = parse_detail((FIX / "detail_uno.txt").read_text(encoding="utf-8"))
    assert d.rate == 4.0
    assert d.platforms == ["tiktok", "instagram", "youtube"]
    assert (d.budget_left, d.budget) == (5000.0, 5000.0)
    assert (d.min_payout, d.max_payout) == (40.0, 1000.0)
    assert d.category == "Entertainment"
    assert d.private and d.locked
    assert "ONLY BIG PAGES" in d.requirements


def test_open_campaign_with_payout_cap():
    d = parse_detail((FIX / "detail_fundingpips.txt").read_text(encoding="utf-8"))
    assert (d.rate, d.budget_left, d.budget, d.max_payout) == (5.0, 1261.25, 4000.0, 100.0)
    assert d.platforms == ["tiktok", "instagram", "youtube"]
    assert d.category == "Technology"
    assert not d.private and d.locked


def test_joined_page_tags_and_unlocked():
    text = ("Acme pays creators $2.00 per 1,000 views. Platforms: TikTok. $900.00 of $1,000.00 budget left.\n"
            "Content requirements\nTag @acme.app and use #acme #clips in the caption. #acme again\n"
            "Reference materials\nPodcast ep 12")
    d = parse_detail(text)
    assert not d.locked
    assert d.tags == ["@acme.app", "#acme", "#clips"]


def test_unknown_text_gives_empty_detail():
    d = parse_detail("Nothing here")
    assert d.rate is None and d.platforms == [] and not d.private and d.max_payout is None
