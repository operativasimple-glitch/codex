from dataclasses import replace

from clipbot.campaign import Campaign
from clipbot.detail import Detail
from clipbot.store import Store


def camp(i, rate=1.0, budget=5000.0, paid=0.0):
    return Campaign(f"https://cr/c/{i}", f"C{i}", f"https://cr/c/{i}", rate, budget, paid, [], "CR")


def test_upsert_new_then_update(tmp_path):
    s = Store(tmp_path / "db")
    assert s.upsert_campaign(camp(1)) is True
    assert s.upsert_campaign(replace(camp(1), paid=1000.0, rate=2.0)) is False
    c = s.get_campaign("https://cr/c/1")
    assert (c["rate"], c["paid"], c["status"], c["detail"]) == (2.0, 1000.0, "new", None)


def test_detail_roundtrip_and_needing_detail(tmp_path):
    s = Store(tmp_path / "db")
    s.upsert_campaign(camp(1, rate=3.0))
    s.upsert_campaign(camp(2, rate=1.0))
    assert [c["id"] for c in s.campaigns_needing_detail(1)] == ["https://cr/c/1"]
    s.set_detail("https://cr/c/1", Detail(rate=3.0, max_payout=100.0, tags=["#a"]))
    assert s.get_campaign("https://cr/c/1")["detail"]["max_payout"] == 100.0
    assert [c["id"] for c in s.campaigns_needing_detail(5)] == ["https://cr/c/2"]


def test_list_sorted_by_score_hides_dismissed(tmp_path):
    s = Store(tmp_path / "db")
    for i, r in [(1, 1.0), (2, 3.0), (3, 2.0)]:
        s.upsert_campaign(camp(i, rate=r))
    s.dismiss("https://cr/c/3")
    rows = s.list_campaigns(["new"])
    assert [r["title"] for r in rows] == ["C2", "C1"]
    assert rows[0]["score"] > rows[1]["score"]


def test_status_and_reset_processing(tmp_path):
    s = Store(tmp_path / "db")
    s.upsert_campaign(camp(1))
    s.set_status("https://cr/c/1", "processing", "Haciendo clips")
    s.reset_processing()
    c = s.get_campaign("https://cr/c/1")
    assert (c["status"], c["status_msg"]) == ("joined", "")
    s.set_status("https://cr/c/1", "no_material", "Sin vídeos")
    assert [c["id"] for c in s.list_campaigns(["no_material"])] == ["https://cr/c/1"]


def test_clips_and_posts(tmp_path):
    s = Store(tmp_path / "db")
    s.upsert_campaign(camp(1, rate=1.5))
    cid = s.add_clip("https://cr/c/1", "c1/clip_01.mp4", 1.0, 30.0, "hola", "hola #a")
    assert s.list_clips("https://cr/c/1")[0]["caption"] == "hola #a"
    post = s.add_post("C1", "https://tt/1", 1.5)
    s.link_clip_post(cid, post)
    assert s.get_clip(cid)["post_id"] == post
    assert s.posts_list()[0]["url"] == "https://tt/1"


def test_push_subs_and_kv(tmp_path):
    s = Store(tmp_path / "db")
    s.add_push_sub("https://push/1", {"endpoint": "https://push/1", "keys": {}})
    s.add_push_sub("https://push/1", {"endpoint": "https://push/1", "keys": {"a": 1}})
    assert s.list_push_subs() == [{"endpoint": "https://push/1", "keys": {"a": 1}}]
    s.remove_push_sub("https://push/1")
    assert s.list_push_subs() == []
    assert s.kv_get("x", "d") == "d"
    s.kv_set("x", {"n": 1})
    assert s.kv_get("x") == {"n": 1}
