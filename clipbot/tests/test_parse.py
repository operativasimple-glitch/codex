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


CR_CARD = "ClippedIn\n·\n1w\nSamsung Galaxy Foldable Phone Clipping Campaign\n$3.4K\n/$15K\n69\n$2/1K"


def test_contentrewards_card():
    c = parse_card(CR_CARD, "https://contentrewards.com/c/campaigns/491167cf",
                   label="Preview Samsung Galaxy Foldable Phone Clipping Campaign")
    assert c.title == "Samsung Galaxy Foldable Phone Clipping Campaign"
    assert (c.rate, c.paid, c.budget) == (2.0, 3400.0, 15000.0)
    assert c.platforms == []


def test_amounts_with_k_suffix():
    c = parse_card("Show\n$0.5 / 1K\n$1.2K of $5K paid out", None)
    assert (c.paid, c.budget) == (1200.0, 5000.0)


def test_platform_word_in_title_is_not_a_platform():
    assert parse_card("Theinsidedeal X Ryan Serhant Clipping\n$2/1K", None).platforms == []
    c = parse_card("Gym X Brand\nInstagram giveaway ends soon\n$2/1K\nPlatforms: TikTok", None)
    assert c.platforms == ["tiktok"]


def test_money_in_title_does_not_override_card_figures():
    c = parse_card("Agency\n·\n1w\nPromo $9 per 1K views | $50K Budget\n$1K\n/$8K\n12\n$2/1K", None,
                   label="Preview Promo $9 per 1K views | $50K Budget")
    assert (c.rate, c.paid, c.budget) == (2.0, 1000.0, 8000.0)


def test_rate_only_in_title_is_still_used():
    c = parse_card("Agency\nKeytom – $5 per 1,000 views", None, label="Keytom – $5 per 1,000 views")
    assert c.rate == 5.0
