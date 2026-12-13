from dataclasses import replace

import pytest

from clipbot.campaign import Campaign, passes, score
from clipbot.config import Filters, load_config


def test_score_prefers_more_remaining():
    a = Campaign("a", "A", None, 1.0, 10000, 1000, [])
    b = Campaign("b", "B", None, 1.0, 2000, 1000, [])
    assert score(a) > score(b)
    assert score(Campaign("c", "C", None, 2.0, None, None, [])) == 1.0


def test_burned_budget_penalised():
    c = Campaign("c", "C", None, 1.0, 1000, 900, [])
    assert score(c) == pytest.approx(1.0 * 100 / 1100 * 0.5)


def test_passes_filters():
    f = Filters(min_rate=1.0, min_remaining=300, platforms=["tiktok"], exclude=["casino"])
    ok = Campaign("1", "Gym", None, 1.5, 5000, 0, ["tiktok", "youtube"])
    assert passes(ok, f)
    assert not passes(replace(ok, rate=0.5), f)
    assert not passes(replace(ok, paid=4900), f)
    assert not passes(replace(ok, platforms=["instagram"]), f)
    assert not passes(replace(ok, title="Casino Royale"), f)
    assert passes(replace(ok, budget=None, paid=None, platforms=[]), f)


def test_load_config_defaults_and_yaml(tmp_path):
    d = load_config(tmp_path / "missing.yaml")
    assert d.sources[0].name == "Content Rewards (Whop)" and len(d.sources[0].urls()) == 8
    assert d.sources[0].urls()[1] == "https://contentrewards.com/c/discover/clipping?page=2"
    p = tmp_path / "c.yaml"
    p.write_text(
        "fuentes:\n  - nombre: Vyro\n    url: https://v/campaigns\n"
        "filtros:\n  pago_minimo: 2\n  redes: [tiktok]\nintervalo_minutos: 5\ncomision: 0\nmax_avisos: 4\n"
    )
    c = load_config(p)
    assert c.sources[0].urls() == ["https://v/campaigns"]
    assert (c.filters.min_rate, c.filters.platforms, c.interval_minutes, c.fee) == (2, ["tiktok"], 5, 0)
    assert c.max_alerts == 4 and d.max_alerts == 10
