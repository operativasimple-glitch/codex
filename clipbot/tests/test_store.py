import sqlite3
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


def test_old_database_gets_the_new_columns(tmp_path):
    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE campaigns (id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT, rate REAL NOT NULL, "
                "budget REAL, paid REAL, source TEXT, first_seen TEXT NOT NULL, detail_json TEXT, "
                "status TEXT NOT NULL DEFAULT 'new', status_msg TEXT NOT NULL DEFAULT '', "
                "dismissed INTEGER NOT NULL DEFAULT 0)")
    con.execute("INSERT INTO campaigns (id, title, rate, first_seen) VALUES ('c1', 'Old', 2.0, '2026-12-01')")
    con.commit()
    con.close()
    c = Store(db).get_campaign("c1")
    assert c["title"] == "Old" and c["subtitles"] is True and c["redo_upto"] is None


def test_redo_marks_unposted_clips_for_replacement(tmp_path):
    s = Store(tmp_path / "db.sqlite")
    s.upsert_campaign(Campaign("c1", "Acme", "c1", 2.0, 1000.0, 0.0, [], "CR"))
    s.upsert_campaign(Campaign("c2", "Other", "c2", 2.0, 1000.0, 0.0, [], "CR"))
    posted = s.add_clip("c1", "a.mp4", 0, 20, "a", "a")
    s.link_clip_post(posted, s.add_post("Acme", "https://tt/1", 2.0))
    unposted = s.add_clip("c1", "b.mp4", 0, 20, "b", "b")
    s.add_clip("c2", "x.mp4", 0, 20, "x", "x")
    assert s.get_campaign("c1")["subtitles"] is True and s.clips_to_replace("c1") == []
    s.set_redo("c1", False)
    s.add_clip("c1", "c.mp4", 0, 20, "c", "c")  # made by the redo itself
    assert s.get_campaign("c1")["subtitles"] is False
    assert [c["id"] for c in s.clips_to_replace("c1")] == [unposted]
    s.clear_redo("c1")
    assert s.clips_to_replace("c1") == [] and s.get_campaign("c1")["redo_upto"] is None
    assert s.get_campaign("c1")["subtitles"] is False
