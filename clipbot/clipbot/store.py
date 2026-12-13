"""SQLite storage: campaigns already alerted, and posts for the earnings registry."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .campaign import Campaign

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
        self.db = sqlite3.connect(str(path))
        self.db.executescript(_SCHEMA)

    def is_new_or_better(self, c: Campaign) -> bool:
        row = self.db.execute("SELECT rate FROM seen WHERE id = ?", (c.id,)).fetchone()
        return row is None or c.rate > row[0]

    def mark_seen(self, c: Campaign) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO seen (id, rate, first_seen) VALUES (?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET rate = excluded.rate",
                (c.id, c.rate, _now()),
            )

    def add_post(self, campaign: str, url: str, rate: float) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO posts (campaign, url, rate, created) VALUES (?, ?, ?, ?)",
                (campaign, url, rate, _now()),
            )
        return int(cur.lastrowid)

    def set_views(self, post_id: int, views: int) -> None:
        with self.db:
            cur = self.db.execute("UPDATE posts SET views = ? WHERE id = ?", (views, post_id))
        if cur.rowcount == 0:
            raise KeyError(post_id)

    def report(self, fee: float) -> list[ReportRow]:
        rows = self.db.execute(
            "SELECT campaign, COUNT(*), SUM(views), SUM(views / 1000.0 * rate) "
            "FROM posts GROUP BY campaign"
        ).fetchall()
        out = [
            ReportRow(name, n, int(views), round(gross, 2), round(gross * (1 - fee), 2))
            for name, n, views, gross in rows
        ]
        return sorted(out, key=lambda r: r.net, reverse=True)
