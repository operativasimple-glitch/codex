# Per-campaign subtitles Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each campaign remembers whether its clips get subtitles, and a "Rehacer sin/con subtítulos" button remakes its clips from the material, replacing the unpublished ones.

**Architecture:** Two new `campaigns` columns (`subtitles`, `redo_upto`) added by a startup migration. The worker reads `subtitles` when it cuts clips and, after a run that made clips, deletes the campaign's unpublished clips with `id <= redo_upto`. A new API route sets both and queues the campaign; the app shows the button on campaigns that have clips.

**Tech Stack:** Python 3.12, SQLite, FastAPI, vanilla JS app, pytest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-13-clipbot-subtitulos-por-campana-design.md`

## Global Constraints

- Default is subtitles on (`subtitles = 1`) for every existing and new campaign.
- Clips with a `post_id` are never deleted by a redo.
- If a redo run makes no clips, the old clips stay and `redo_upto` stays set.
- Button copy, exactly: «Rehacer sin subtítulos» when on, «Rehacer con subtítulos» when off; busy label «Guardando…».
- Run tests from `clipbot/` with `python -m pytest -q`.

## Review Focus

- Railway's existing database has no new columns: opening it must add them without losing rows (Task 1 test).
- Redo whose download fails: old clips and their files stay, redo still pending (Task 2 test).
- Published clip of a redone campaign: row and file stay (Task 2 test).
- Replaced clip files leave no empty folders behind under `clips/` (Task 2 test).
- «Añadir vídeo» / «Más clips con otro vídeo» on a campaign with subtitles off cuts without subtitles (Task 2 test).

---

### Task 1: Store columns, migration and redo bookkeeping

**Files:**
- Modify: `clipbot/clipbot/store.py`
- Test: `clipbot/tests/test_store.py`

**Interfaces:**
- Produces:
  - `campaign dict["subtitles"] -> bool` (from `get_campaign` / `list_campaigns`), `campaign dict["redo_upto"] -> int | None`
  - `Store.set_redo(cid: str, subtitles: bool) -> None` — sets `subtitles`, and `redo_upto` = highest clip id of that campaign (0 when none)
  - `Store.clips_to_replace(cid: str) -> list[dict]` — clips of `cid` with `post_id IS NULL` and `id <= redo_upto`; `[]` when `redo_upto` is NULL
  - `Store.clear_redo(cid: str) -> None`

- [ ] **Step 1: Write the failing tests**

```python
def test_old_database_gets_the_new_columns(tmp_path):
    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE campaigns (id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT, rate REAL NOT NULL, budget REAL, paid REAL, source TEXT, first_seen TEXT NOT NULL, detail_json TEXT, status TEXT NOT NULL DEFAULT 'new', status_msg TEXT NOT NULL DEFAULT '', dismissed INTEGER NOT NULL DEFAULT 0)")
    con.execute("INSERT INTO campaigns (id, title, rate, first_seen) VALUES ('c1', 'Old', 2.0, '2026-12-01')")
    con.commit(); con.close()
    c = Store(db).get_campaign("c1")
    assert c["title"] == "Old" and c["subtitles"] is True and c["redo_upto"] is None

def test_redo_marks_unposted_clips_for_replacement(tmp_path):
    # campaign with clips a (posted) and b (not); set_redo(cid, False); add clip c afterwards
    # -> subtitles False; clips_to_replace == [b]; clear_redo -> clips_to_replace == []
```

- [ ] **Step 2: Run** `python -m pytest -q tests/test_store.py` — Expected: FAIL (`KeyError: 'subtitles'`, no `set_redo`).
- [ ] **Step 3: Implement** — in `Store.__init__` after the schema, read `PRAGMA table_info(campaigns)` and `ALTER TABLE campaigns ADD COLUMN subtitles INTEGER NOT NULL DEFAULT 1` / `ADD COLUMN redo_upto INTEGER` when missing (also put both columns in `_SCHEMA`); `_campaign_dict` turns `subtitles` into `bool`; add the three methods.
- [ ] **Step 4: Run** `python -m pytest -q tests/test_store.py` — Expected: PASS.
- [ ] **Step 5: Commit** `clipbot: remember subtitles and pending redo per campaign`.

### Task 2: Cut without subtitles and replace old clips after a redo

**Files:**
- Modify: `clipbot/clipbot/clips/pipeline.py`, `clipbot/clipbot/worker.py`
- Test: `clipbot/tests/test_pipeline.py`, `clipbot/tests/test_worker.py`

**Interfaces:**
- Consumes: Task 1's `subtitles`, `clips_to_replace`, `clear_redo`.
- Produces: `make_clip_set(src, out_dir, transcriber, n=8, min_len=20, max_len=60, subtitles: bool = True)` — when `False`, `render_clip` gets `[]` as words. `make_clips` unchanged.

- [ ] **Step 1: Write the failing tests**

```python
# test_pipeline.py
def test_make_clip_set_without_subtitles_renders_no_words(sample_video, tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr("clipbot.clips.pipeline.render_clip", lambda s, m, w, o: seen.append(w) or o)
    make_clip_set(sample_video, tmp_path, fake_transcriber, n=1, min_len=10, max_len=15, subtitles=False)
    assert seen == [[]]

# test_worker.py (reuse joined_store, settings, fake_words, the happy-path download)
def test_redo_without_subtitles_replaces_unposted_clips(tmp_path, sample_video, monkeypatch):
    # campaign has clip A (posted, file exists) and clip B (unposted, file in clips/old/b.mp4)
    # store.set_redo(cid, False); spy on worker.make_clip_set to record subtitles kwarg
    # process_campaign(...) -> "ready"; subtitles kwarg False; A row+file kept; B row gone,
    # B file gone and clips/old/ removed; new clip present; redo_upto back to None
def test_failed_redo_keeps_old_clips(tmp_path):
    # same setup, download raises -> "no_material"; A and B rows+files kept; redo_upto still set
def test_manual_video_respects_subtitles_off(tmp_path, sample_video, monkeypatch):
    # campaign subtitles off via set_redo(cid, False); process_manual(upload) -> make_clip_set got subtitles=False
```

- [ ] **Step 2: Run** `python -m pytest -q tests/test_pipeline.py tests/test_worker.py` — Expected: FAIL.
- [ ] **Step 3: Implement** — `make_clip_set` passes `words if subtitles else []`; `_clips_from_videos` reads `store.get_campaign(cid)["subtitles"]`, passes `subtitles=` to `make_clip_set`, and when `made > 0` deletes `clips_to_replace(cid)` (rows and files, removing empty folders — move the file-removal loop of `cleanup_clips` into a helper `_delete_clips(store, settings, clips)` used by both) then `clear_redo(cid)`.
- [ ] **Step 4: Run** `python -m pytest -q` — Expected: all pass.
- [ ] **Step 5: Commit** `clipbot: cut clips without subtitles and replace old ones after a redo`.

### Task 3: Redo route and button

**Files:**
- Modify: `clipbot/clipbot/server.py`, `clipbot/clipbot/web/app.js`
- Test: `clipbot/tests/test_server.py`, `clipbot/tests/test_web.py`

**Interfaces:**
- Consumes: Task 1's `set_redo`, campaign `subtitles`.
- Produces: `POST /api/campaigns/{key}/redo` body `{"subtitles": bool}` → `{"ok": true}` (404 unknown key); every `/api/clips` group has `"subtitles": bool`.

- [ ] **Step 1: Write the failing tests**

```python
# test_server.py
def test_redo_sets_subtitles_and_queues(env):
    client, store, sched, *_ = env
    login(client)
    group = client.get("/api/clips").json()[0]
    assert group["subtitles"] is True
    assert client.post(f"/api/campaigns/{group['key']}/redo", json={"subtitles": False}).json() == {"ok": True}
    assert store.get_campaign(CID)["subtitles"] is False and sched.calls == [(CID, None)]
    assert client.post("/api/campaigns/nope/redo", json={"subtitles": False}).status_code == 404

# test_web.py — the READY group (Fundingpips, has a clip)
def test_redo_button_flips_subtitles(live):
    # Clips tab: Fundingpips shows «Rehacer sin subtítulos»; click (wait for the /redo response)
    # -> sched.calls == [(READY, None)], store subtitles False; after the list re-renders with
    # the campaign set back to "ready", the button reads «Rehacer con subtítulos»
```

- [ ] **Step 2: Run** `python -m pytest -q tests/test_server.py tests/test_web.py` — Expected: FAIL.
- [ ] **Step 3: Implement** — route next to `/joined`; `campaign_json` adds `subtitles`; in `app.js` clip card actions, when `g.clips.length` and status not `joined`/`processing`, a `btn line` button with the copy above that posts `{subtitles: !g.subtitles}` via `busy(…, "Guardando…", …)` then `renderClips()`.
- [ ] **Step 4: Run** `python -m pytest -q` — Expected: all pass.
- [ ] **Step 5: Commit** `clipbot: «Rehacer sin subtítulos» button per campaign`, then push the branch.
