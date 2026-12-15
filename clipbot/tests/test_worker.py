import shutil
from pathlib import Path

from clipbot.browser import Page, RawCard
from clipbot.clips.moments import Word
from clipbot.config import Config, Filters, Source
from clipbot.detail import parse_detail
from clipbot.store import Store
import pytest

from clipbot.worker import RulesError, Settings, process_campaign, process_manual, read_rules, run_cycle

FIX = Path(__file__).parent / "fixtures"
UNO = (FIX / "detail_uno.txt").read_text(encoding="utf-8")
FP = (FIX / "detail_fundingpips.txt").read_text(encoding="utf-8")
JOINED = ("Acme pays creators $2.00 per 1,000 views. Platforms: TikTok. $900.00 of $1,000.00 budget left.\n"
          "Content requirements\nTag @acme and use #acme in the caption.\nReference materials\nPodcast ep 12")


def cfg(max_alerts=10):
    return Config(sources=[Source("CR", "https://cr/list")], filters=Filters(min_rate=1.0, min_remaining=0),
                  max_alerts=max_alerts)


def cards():
    return [RawCard("A\n$1K\n/$5K\n$4/1K", "https://cr/c/uno", "Preview UNO"),
            RawCard("A\n$2K\n/$4K\n$5/1K", "https://cr/c/fp", "Preview Fundingpips"),
            RawCard("A\n$1K\n/$9K\n$2/1K", "https://cr/c/other", "Preview Other")]


def settings(tmp_path, **kw):
    return Settings(data_dir=tmp_path, clips_per_video=1, clip_min=10, clip_max=15, **kw)


def test_run_cycle_dismisses_private_and_sends_one_summary(tmp_path):
    store, pages, notes = Store(tmp_path / "db"), [], []

    def fetch_page(url, **k):
        pages.append(url)
        return Page(UNO if url.endswith("uno") else FP, [], "", url)

    out = run_cycle(cfg(), store, settings(tmp_path), fetch=lambda url, **k: cards(), fetch_page=fetch_page,
                    notify=lambda t, b, u: notes.append((t, b, u)))
    assert out["new"] == 3
    assert store.get_campaign("https://cr/c/uno")["dismissed"]
    assert len(notes) == 1 and notes[0][0] == "2 campañas nuevas"
    assert "Fundingpips" in notes[0][1] and "UNO" not in notes[0][1]
    assert sorted(pages) == ["https://cr/c/fp", "https://cr/c/other", "https://cr/c/uno"]
    out2 = run_cycle(cfg(), store, settings(tmp_path), fetch=lambda url, **k: cards(), fetch_page=fetch_page,
                     notify=lambda t, b, u: notes.append((t, b, u)))
    assert out2["new"] == 0 and len(notes) == 1 and len(pages) == 3
    assert store.kv_get("last_cycle")["new"] == 0


def test_run_cycle_survives_detail_errors(tmp_path):
    store = Store(tmp_path / "db")

    def boom(url, **k):
        raise RuntimeError("timeout")

    out = run_cycle(cfg(), store, settings(tmp_path), fetch=lambda url, **k: cards(), fetch_page=boom,
                    notify=lambda *a: None)
    assert out["new"] == 3 and store.campaigns_needing_detail(10)


def joined_store(tmp_path):
    store = Store(tmp_path / "db")
    run_cycle(cfg(), store, settings(tmp_path), fetch=lambda url, **k: cards()[2:],
              fetch_page=lambda url, **k: Page(FP, [], "", url), notify=lambda *a: None)
    store.set_status("https://cr/c/other", "joined")
    (tmp_path / "cr_session.json").write_text("{}")
    return store


def fake_words(path):
    return [Word(f"w{i}." if i % 10 == 9 else f"w{i}", i * 0.5, i * 0.5 + 0.4) for i in range(58)]


def test_no_session_file_asks_to_connect(tmp_path):
    store = joined_store(tmp_path)
    (tmp_path / "cr_session.json").unlink()
    assert process_campaign("https://cr/c/other", store, settings(tmp_path)) == "needs_session"


def test_locked_page_means_join_first(tmp_path):
    store = joined_store(tmp_path)
    status = process_campaign("https://cr/c/other", store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page("All campaigns\n" + FP, [], "", url))
    assert status == "needs_join"


def test_logged_out_page_means_session_expired(tmp_path):
    store = joined_store(tmp_path)
    status = process_campaign("https://cr/c/other", store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page("Discover\nSign in\nCreate Account\n" + FP, [], "", url))
    assert status == "needs_session"


def test_no_video_links_means_no_material(tmp_path):
    store = joined_store(tmp_path)
    status = process_campaign("https://cr/c/other", store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page(JOINED, ["https://acme.com"], "", url))
    assert status == "no_material"


def test_download_error_means_no_material_with_reason(tmp_path):
    store = joined_store(tmp_path)

    def bad_download(url, dest):
        raise RuntimeError("Private video")

    status = process_campaign("https://cr/c/other", store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page(JOINED, ["https://youtu.be/x"], "", url),
                              download=bad_download)
    assert status == "no_material"
    assert "Private video" in store.get_campaign("https://cr/c/other")["status_msg"]


def test_happy_path_makes_clips_with_caption_and_notifies(tmp_path, sample_video):
    store, notes = joined_store(tmp_path), []

    def download(url, dest):
        dest.mkdir(parents=True, exist_ok=True)
        return [Path(shutil.copy(sample_video, dest / "ep.mp4"))]

    status = process_campaign("https://cr/c/other", store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page(JOINED, ["https://youtu.be/x"], "", url),
                              download=download, transcriber=fake_words,
                              notify=lambda t, b, u: notes.append((t, b, u)))
    assert status == "ready"
    clips = store.list_clips("https://cr/c/other")
    assert len(clips) == 1
    assert (tmp_path / "clips" / clips[0]["file"]).exists()
    assert clips[0]["caption"].endswith("@acme #acme") and clips[0]["caption"].startswith("w")
    assert notes and notes[0][0].startswith("Clips listos")
    assert not list((tmp_path / "work").rglob("*.mp4"))  # downloads are cleaned up


def test_manual_file_makes_clips(tmp_path, sample_video):
    store = joined_store(tmp_path)
    upload = tmp_path / "up.mp4"
    shutil.copy(sample_video, upload)
    status = process_manual("https://cr/c/other", upload, store, settings(tmp_path), transcriber=fake_words,
                            notify=lambda *a: None)
    assert status == "ready" and len(store.list_clips("https://cr/c/other")) == 1


def test_scheduler_runs_queued_jobs_once(tmp_path):
    import time as _t

    from clipbot.worker import Scheduler

    store = joined_store(tmp_path)
    done = []
    sched = Scheduler(settings(tmp_path), cfg(), store,
                      campaign_job=lambda cid, st, se, notify=None: done.append(("c", cid)),
                      manual_job=lambda cid, src, st, se, notify=None: done.append(("m", cid, src)))
    sched.start(run_cycles=False)  # the joined campaign is picked up at start
    sched.enqueue("https://cr/c/other", source="https://youtu.be/x")
    for _ in range(50):
        if len(done) == 2:
            break
        _t.sleep(0.05)
    assert done == [("c", "https://cr/c/other"), ("m", "https://cr/c/other", "https://youtu.be/x")]


def test_cleanup_deletes_old_clip_files_and_rows(tmp_path):
    from clipbot.worker import cleanup_clips

    s = settings(tmp_path, keep_days=10)
    store = Store(s.db_file)
    old_file = s.clips_dir / "aa" / "old.mp4"
    new_file = s.clips_dir / "bb" / "new.mp4"
    for f in (old_file, new_file):
        f.parent.mkdir(parents=True)
        f.write_bytes(b"x")
    old = store.add_clip("c1", "aa/old.mp4", 0, 20, "t", "t")
    store.add_clip("c1", "bb/new.mp4", 0, 20, "t", "t")
    post = store.add_post("Acme", "https://tiktok.com/v/1", 2.0)
    store.link_clip_post(old, post)
    store._exec("UPDATE clips SET created = '2026-11-01T00:00:00+00:00' WHERE id = ?", (old,))

    assert cleanup_clips(store, s, now="2026-12-13T00:00:00+00:00") == 1
    assert not old_file.exists() and not old_file.parent.exists()
    assert new_file.exists()
    assert [c["file"] for c in store.list_clips()] == ["bb/new.mp4"]
    assert store.posts_list()[0]["url"] == "https://tiktok.com/v/1"  # earnings keep the post


def test_cleanup_hides_campaigns_left_without_clips(tmp_path):
    from clipbot.campaign import Campaign
    from clipbot.worker import cleanup_clips

    s = settings(tmp_path, keep_days=10)
    store = Store(s.db_file)
    store.upsert_campaign(Campaign("c1", "Acme", "c1", 2.0, 1000.0, 0.0, [], "CR"))
    store.set_status("c1", "ready", "1 clips listos")
    cid = store.add_clip("c1", "aa/old.mp4", 0, 20, "t", "t")  # file already gone: still cleaned
    store._exec("UPDATE clips SET created = '2026-11-01T00:00:00+00:00' WHERE id = ?", (cid,))
    cleanup_clips(store, s, now="2026-12-13T00:00:00+00:00")
    assert store.get_campaign("c1")["status"] == "done"


OTHER = "https://cr/c/other"


def _store_with_old_clips(tmp_path):
    """The campaign has clip A (published) and clip B (not), both with files on disk."""
    store = joined_store(tmp_path)
    for name in ("a", "b"):
        f = tmp_path / "clips" / "old" / f"{name}.mp4"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"x")
    a = store.add_clip(OTHER, "old/a.mp4", 0, 20, "a", "a")
    store.link_clip_post(a, store.add_post("Other", "https://tt/1", 2.0))
    b = store.add_clip(OTHER, "old/b.mp4", 0, 20, "b", "b")
    return store, a, b


def _copy_download(sample_video):
    def download(url, dest):
        dest.mkdir(parents=True, exist_ok=True)
        return [Path(shutil.copy(sample_video, dest / "ep.mp4"))]
    return download


def _spy_subtitles(monkeypatch):
    import clipbot.worker as worker

    seen = []
    real = worker.make_clip_set

    def spy(*a, **k):
        seen.append(k.get("subtitles"))
        return real(*a, **k)

    monkeypatch.setattr(worker, "make_clip_set", spy)
    return seen


def test_redo_without_subtitles_replaces_unposted_clips(tmp_path, sample_video, monkeypatch):
    store, a, b = _store_with_old_clips(tmp_path)
    seen = _spy_subtitles(monkeypatch)
    store.set_redo(OTHER, False)
    status = process_campaign(OTHER, store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page(JOINED, ["https://youtu.be/x"], "", url),
                              download=_copy_download(sample_video), transcriber=fake_words, notify=lambda *x: None)
    assert status == "ready" and seen == [False]
    ids = [c["id"] for c in store.list_clips(OTHER)]
    assert a in ids and b not in ids and len(ids) == 2
    assert (tmp_path / "clips" / "old" / "a.mp4").exists()
    assert not (tmp_path / "clips" / "old" / "b.mp4").exists()
    assert store.get_campaign(OTHER)["redo_upto"] is None


def test_replaced_clips_leave_no_empty_folder(tmp_path, sample_video):
    store = joined_store(tmp_path)
    f = tmp_path / "clips" / "old" / "b.mp4"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"x")
    store.add_clip(OTHER, "old/b.mp4", 0, 20, "b", "b")
    store.set_redo(OTHER, True)
    process_campaign(OTHER, store, settings(tmp_path),
                     fetch_page=lambda url, **k: Page(JOINED, ["https://youtu.be/x"], "", url),
                     download=_copy_download(sample_video), transcriber=fake_words, notify=lambda *x: None)
    assert not (tmp_path / "clips" / "old").exists()


def test_failed_redo_keeps_old_clips(tmp_path):
    store, a, b = _store_with_old_clips(tmp_path)
    store.set_redo(OTHER, False)

    def bad_download(url, dest):
        raise RuntimeError("Private video")

    status = process_campaign(OTHER, store, settings(tmp_path),
                              fetch_page=lambda url, **k: Page(JOINED, ["https://youtu.be/x"], "", url),
                              download=bad_download)
    assert status == "no_material"
    assert [c["id"] for c in store.list_clips(OTHER)] == [a, b]
    assert (tmp_path / "clips" / "old" / "b.mp4").exists()
    assert store.get_campaign(OTHER)["redo_upto"] is not None


def test_manual_video_respects_subtitles_off(tmp_path, sample_video, monkeypatch):
    store = joined_store(tmp_path)
    seen = _spy_subtitles(monkeypatch)
    store.set_redo(OTHER, False)
    upload = tmp_path / "up.mp4"
    shutil.copy(sample_video, upload)
    status = process_manual(OTHER, upload, store, settings(tmp_path), transcriber=fake_words,
                            notify=lambda *x: None)
    assert status == "ready" and seen == [False]


OTHER = "https://cr/c/other"


def test_read_rules_saves_detail_with_rules(tmp_path):
    store, s, seen = joined_store(tmp_path), settings(tmp_path), []

    def fetch_page(url, **k):
        seen.append(k)
        return Page(JOINED, [], "", url)

    assert read_rules(OTHER, store, s, fetch_page=fetch_page) == ["Tag @acme and use #acme in the caption."]
    assert store.get_campaign(OTHER)["detail"]["rules"] == ["Tag @acme and use #acme in the caption."]
    assert seen[0]["storage_state"] == s.session_file


def test_read_rules_needs_session(tmp_path):
    store = joined_store(tmp_path)
    (tmp_path / "cr_session.json").unlink()
    with pytest.raises(RulesError, match="Conecta tu cuenta de Content Rewards en Ajustes."):
        read_rules(OTHER, store, settings(tmp_path), fetch_page=lambda url, **k: Page(JOINED, [], "", url))


def test_read_rules_expired_session_keeps_old_detail(tmp_path):
    store = joined_store(tmp_path)
    before = store.get_campaign(OTHER)["detail"]
    with pytest.raises(RulesError, match="caducado"):
        read_rules(OTHER, store, settings(tmp_path),
                   fetch_page=lambda url, **k: Page("Discover\nSign in\nCreate Account\n" + JOINED, [], "", url))
    assert store.get_campaign(OTHER)["detail"] == before


def test_read_rules_locked_page_keeps_old_detail(tmp_path):
    store = joined_store(tmp_path)
    store.set_detail(OTHER, parse_detail(JOINED))
    before = store.get_campaign(OTHER)["detail"]
    with pytest.raises(RulesError, match="apuntado"):
        read_rules(OTHER, store, settings(tmp_path), fetch_page=lambda url, **k: Page(FP, [], "", url))
    assert store.get_campaign(OTHER)["detail"] == before
