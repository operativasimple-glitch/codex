from pathlib import Path

import pytest

from clipbot.detail import parse_detail, talks_about_paying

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


def test_joined_page_rules_skip_count_and_stop_at_next_section():
    text = ("Content requirements\n4 rules\nTag @acme in the caption.\n\nNo paid promotion or boosting.\n"
            "Reference materials\nPodcast ep 12")
    assert parse_detail(text).rules == ["Tag @acme in the caption.", "No paid promotion or boosting."]


def test_locked_or_public_page_has_no_rules():
    assert parse_detail((FIX / "detail_fundingpips.txt").read_text(encoding="utf-8")).rules is None


def test_joined_page_without_rules_section_gives_empty_list():
    assert parse_detail("Acme pays creators $2.00 per 1,000 views.").rules == []


def test_rules_are_capped():
    d = parse_detail("Content requirements\n" + "\n".join("x" * 900 for _ in range(40)) + "\nBrief")
    assert len(d.rules) == 30 and all(len(r) == 500 for r in d.rules)


@pytest.mark.parametrize("rule,flag", [
    ("No paid promotion.", True), ("Do not boost posts", True), ("No Spark Ads", True),
    ("Buying views is banned", True), ("No bots or fake engagement", True),
    ("Use #ad in the caption", False), ("Tag @acme", False)])
def test_talks_about_paying(rule, flag):
    assert talks_about_paying(rule) is flag
