from dataclasses import replace

import pytest

from clipbot.campaign import Campaign
from clipbot.store import ReportRow, Store


def test_seen_new_then_better(tmp_path):
    s = Store(tmp_path / "db.sqlite")
    c = Campaign("u", "T", None, 1.0, None, None, [])
    assert s.is_new_or_better(c)
    s.mark_seen(c)
    assert not s.is_new_or_better(c)
    assert s.is_new_or_better(replace(c, rate=1.2))


def test_seen_persists_across_instances(tmp_path):
    c = Campaign("u", "T", None, 1.0, None, None, [])
    Store(tmp_path / "db.sqlite").mark_seen(c)
    assert not Store(tmp_path / "db.sqlite").is_new_or_better(c)


def test_registry_report(tmp_path):
    s = Store(tmp_path / "db.sqlite")
    a = s.add_post("Gym", "https://tt/1", 1.5)
    b = s.add_post("Gym", "https://tt/2", 1.5)
    s.add_post("Pod", "https://tt/3", 1.0)
    s.set_views(a, 100_000)
    s.set_views(b, 20_000)
    rows = s.report(fee=0.10)
    assert rows[0] == ReportRow("Gym", 2, 120_000, 180.0, 162.0)
    assert rows[1].views == 0
    with pytest.raises(KeyError):
        s.set_views(999, 1)
