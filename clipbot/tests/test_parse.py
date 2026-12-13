from clipbot.campaign import parse_card


def test_whop_card_rate_and_paid_out():
    c = parse_card(
        "Dracula Nights\nClipping\n$0.9 / 1K\n$718.56 of $962.78 paid out\nTikTok Instagram YouTube",
        "https://w/c/1",
    )
    assert (c.title, c.rate, c.paid, c.budget) == ("Dracula Nights", 0.9, 718.56, 962.78)
    assert round(c.remaining, 2) == 244.22
    assert c.platforms == ["tiktok", "instagram", "youtube"]
    assert c.id == "https://w/c/1"


def test_budget_and_cpm_lines():
    c = parse_card(
        "Gym Brand\nBudget: $6,000\nCPM: $1.75 per 1,000 views\nPlatforms: TikTok, Instagram, YouTube, X",
        None,
    )
    assert (c.rate, c.budget, c.paid, c.remaining) == (1.75, 6000.0, None, 6000.0)
    assert c.platforms == ["tiktok", "instagram", "youtube", "x"]
    assert c.id == "title:gym brand"


def test_per_million_is_normalised():
    c = parse_card("MrBeast Clips\n$1,500 per 1M views\n$20,000 budget", None)
    assert (c.rate, c.budget) == (1.5, 20000.0)


def test_rate_only_card():
    c = parse_card("Podcast X\n$2/1k", None)
    assert c.rate == 2.0 and c.budget is None and c.remaining is None


def test_no_rate_returns_none():
    assert parse_card("Sign up today\n$50 bonus", None) is None
