"""SQLite storage: campaigns already alerted, and posts for the earnings registry."""
from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .campaign import Campaign, score

_SCHEMA = """
CREATE TABLE IF NOT EXISTS seen (id TEXT PRIMARY KEY, rate REAL NOT NULL, first_seen TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campaign TEXT NOT NULL,
    url TEXT NOT NULL,
    rate REAL NOT NULL,
    views INTEGER NOT NULL DEFAULT 0,
    created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS campaigns (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT,
    rate REAL NOT NULL,
    budget REAL,
    paid REAL,
    source TEXT,
    first_seen TEXT NOT NULL,
    detail_json TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    status_msg TEXT NOT NULL DEFAULT '',
    dismissed INTEGER NOT NULL DEFAULT 0,
    subtitles INTEGER NOT NULL DEFAULT 1,
    redo_upto INTEGER
);
CREATE TABLE IF NOT EXISTS clips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campaign_id TEXT NOT NULL,
    file TEXT NOT NULL,
    start REAL NOT NULL,
    end REAL NOT NULL,
    text TEXT NOT NULL,
    caption TEXT NOT NULL,
    created TEXT NOT NULL,
    post_id INTEGER
);
CREATE TABLE IF NOT EXISTS push_subs (endpoint TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


@dataclass
class ReportRow:
    campaign: str
    posts: int
    views: int
    gross: float
    net: float


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str | Path):
        # Shared by the web server and the worker threads; the lock serialises access.
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self.db.executescript(_SCHEMA)
        self._add_missing_columns()

    def _add_missing_columns(self) -> None:
        """Databases made before a column existed (Railway's volume) get it with its default."""
        have = {r["name"] for r in self.db.execute("PRAGMA table_info(campaigns)")}
        for name, decl in (("subtitles", "INTEGER NOT NULL DEFAULT 1"), ("redo_upto", "INTEGER")):
            if name not in have:
                self.db.execute(f"ALTER TABLE campaigns ADD COLUMN {name} {decl}")
        self.db.commit()

    def is_new_or_better(self, c: Campaign) -> bool:
        with self._lock:
            row = self.db.execute("SELECT rate FROM seen WHERE id = ?", (c.id,)).fetchone()
        return row is None or c.rate > row[0]

    def mark_seen(self, c: Campaign) -> None:
        with self._lock, self.db:
            self.db.execute(
                "INSERT INTO seen (id, rate, first_seen) VALUES (?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET rate = excluded.rate",
                (c.id, c.rate, _now()),
            )

    def add_post(self, campaign: str, url: str, rate: float) -> int:
        with self._lock, self.db:
            cur = self.db.execute(
                "INSERT INTO posts (campaign, url, rate, created) VALUES (?, ?, ?, ?)",
                (campaign, url, rate, _now()),
            )
        return int(cur.lastrowid)

    def set_views(self, post_id: int, views: int) -> None:
        with self._lock, self.db:
            cur = self.db.execute("UPDATE posts SET views = ? WHERE id = ?", (views, post_id))
        if cur.rowcount == 0:
            raise KeyError(post_id)

    def report(self, fee: float) -> list[ReportRow]:
        with self._lock:
            rows = self.db.execute(
                "SELECT campaign, COUNT(*), SUM(views), SUM(views / 1000.0 * rate) "
                "FROM posts GROUP BY campaign"
            ).fetchall()
        out = [
            ReportRow(name, n, int(views), round(gross, 2), round(gross * (1 - fee), 2))
            for name, n, views, gross in rows
        ]
        return sorted(out, key=lambda r: r.net, reverse=True)

    # --- library for the server app -------------------------------------------------

    def _exec(self, sql: str, args: tuple = ()) -> sqlite3.Cursor:
        with self._lock, self.db:
            return self.db.execute(sql, args)

    def _rows(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self.db.execute(sql, args).fetchall()

    def upsert_campaign(self, c: Campaign) -> bool:
        """Store a campaign; True if it is new. Existing ones get fresh rate and budget."""
        with self._lock:
            exists = self.db.execute("SELECT 1 FROM campaigns WHERE id = ?", (c.id,)).fetchone()
            if exists:
                self._exec(
                    "UPDATE campaigns SET title = ?, rate = ?, budget = ?, paid = ? WHERE id = ?",
                    (c.title, c.rate, c.budget, c.paid, c.id),
                )
                return False
            self._exec(
                "INSERT INTO campaigns (id, title, url, rate, budget, paid, source, first_seen) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (c.id, c.title, c.url, c.rate, c.budget, c.paid, c.source, _now()),
            )
            return True

    def _campaign_dict(self, row: sqlite3.Row) -> dict:
        d = dict(row)
        d["detail"] = json.loads(d.pop("detail_json")) if row["detail_json"] else None
        c = Campaign(d["id"], d["title"], d["url"], d["rate"], d["budget"], d["paid"], [], d["source"] or "")
        d["remaining"] = c.remaining
        d["score"] = score(c)
        d["dismissed"] = bool(d["dismissed"])
        d["subtitles"] = bool(d["subtitles"])
        return d

    def get_campaign(self, cid: str) -> dict | None:
        rows = self._rows("SELECT * FROM campaigns WHERE id = ?", (cid,))
        return self._campaign_dict(rows[0]) if rows else None

    def list_campaigns(self, statuses: list[str] | None = None, include_dismissed: bool = False) -> list[dict]:
        rows = [self._campaign_dict(r) for r in self._rows("SELECT * FROM campaigns")]
        rows = [r for r in rows if (statuses is None or r["status"] in statuses)]
        if not include_dismissed:
            rows = [r for r in rows if not r["dismissed"]]
        return sorted(rows, key=lambda r: r["score"], reverse=True)

    def set_detail(self, cid: str, detail) -> None:
        self._exec("UPDATE campaigns SET detail_json = ? WHERE id = ?", (json.dumps(asdict(detail)), cid))

    def campaigns_needing_detail(self, limit: int) -> list[dict]:
        rows = [r for r in self.list_campaigns(["new"]) if r["detail"] is None]
        return rows[:limit]

    def set_status(self, cid: str, status: str, msg: str = "") -> None:
        self._exec("UPDATE campaigns SET status = ?, status_msg = ? WHERE id = ?", (status, msg, cid))

    def dismiss(self, cid: str) -> None:
        self._exec("UPDATE campaigns SET dismissed = 1 WHERE id = ?", (cid,))

    def reset_processing(self) -> None:
        self._exec("UPDATE campaigns SET status = 'joined', status_msg = '' WHERE status = 'processing'")

    def set_redo(self, cid: str, subtitles: bool) -> None:
        """Remake this campaign's clips: remember the choice and which clips the new ones replace."""
        self._exec(
            "UPDATE campaigns SET subtitles = ?, "
            "redo_upto = (SELECT COALESCE(MAX(id), 0) FROM clips WHERE campaign_id = ?) WHERE id = ?",
            (int(subtitles), cid, cid),
        )

    def clips_to_replace(self, cid: str) -> list[dict]:
        """Unposted clips made before the pending redo; [] when no redo is pending."""
        return [dict(r) for r in self._rows(
            "SELECT clips.* FROM clips JOIN campaigns ON campaigns.id = clips.campaign_id "
            "WHERE clips.campaign_id = ? AND clips.post_id IS NULL AND clips.id <= campaigns.redo_upto "
            "ORDER BY clips.id", (cid,))]

    def clear_redo(self, cid: str) -> None:
        self._exec("UPDATE campaigns SET redo_upto = NULL WHERE id = ?", (cid,))

    def add_clip(self, cid: str, file: str, start: float, end: float, text: str, caption: str) -> int:
        cur = self._exec(
            "INSERT INTO clips (campaign_id, file, start, end, text, caption, created) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (cid, file, start, end, text, caption, _now()),
        )
        return int(cur.lastrowid)

    def list_clips(self, cid: str | None = None) -> list[dict]:
        if cid is None:
            return [dict(r) for r in self._rows("SELECT * FROM clips ORDER BY id")]
        return [dict(r) for r in self._rows("SELECT * FROM clips WHERE campaign_id = ? ORDER BY id", (cid,))]

    def get_clip(self, clip_id: int) -> dict | None:
        rows = self._rows("SELECT * FROM clips WHERE id = ?", (clip_id,))
        return dict(rows[0]) if rows else None

    def clips_created_before(self, iso: str) -> list[dict]:
        return [dict(r) for r in self._rows("SELECT * FROM clips WHERE created < ? ORDER BY id", (iso,))]

    def delete_clip(self, clip_id: int) -> None:
        self._exec("DELETE FROM clips WHERE id = ?", (clip_id,))

    def link_clip_post(self, clip_id: int, post_id: int) -> None:
        self._exec("UPDATE clips SET post_id = ? WHERE id = ?", (post_id, clip_id))

    def posts_list(self) -> list[dict]:
        return [dict(r) for r in self._rows("SELECT * FROM posts ORDER BY id DESC")]

    def add_push_sub(self, endpoint: str, data: dict) -> None:
        self._exec(
            "INSERT INTO push_subs (endpoint, data) VALUES (?, ?) ON CONFLICT(endpoint) DO UPDATE SET data = excluded.data",
            (endpoint, json.dumps(data)),
        )

    def remove_push_sub(self, endpoint: str) -> None:
        self._exec("DELETE FROM push_subs WHERE endpoint = ?", (endpoint,))

    def list_push_subs(self) -> list[dict]:
        return [json.loads(r["data"]) for r in self._rows("SELECT data FROM push_subs")]

    def kv_get(self, key: str, default=None):
        rows = self._rows("SELECT value FROM kv WHERE key = ?", (key,))
        return json.loads(rows[0]["value"]) if rows else default

    def kv_set(self, key: str, value) -> None:
        self._exec(
            "INSERT INTO kv (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )
