"""SQLite storage for videos, stats, comments, trends, reports and strategy."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    topic TEXT NOT NULL,
    angle TEXT,
    hook TEXT,
    script TEXT,
    title TEXT,
    description TEXT,
    tags TEXT,
    file TEXT,
    status TEXT NOT NULL DEFAULT 'planned',  -- planned/generating/ready/uploaded/failed
    error TEXT,
    youtube_id TEXT UNIQUE,
    uploaded_at REAL,
    source TEXT                               -- trend/strategy/comment/list
);
CREATE TABLE IF NOT EXISTS stats (
    youtube_id TEXT NOT NULL,
    taken_at REAL NOT NULL,
    views INTEGER, likes INTEGER, comments INTEGER,
    avg_view_duration REAL, avg_view_pct REAL, subs_gained INTEGER
);
CREATE INDEX IF NOT EXISTS stats_vid ON stats(youtube_id, taken_at);
CREATE TABLE IF NOT EXISTS comments (
    comment_id TEXT PRIMARY KEY,
    youtube_id TEXT NOT NULL,
    author TEXT, text TEXT, likes INTEGER, published_at TEXT, fetched_at REAL
);
CREATE TABLE IF NOT EXISTS trends (
    youtube_id TEXT NOT NULL,
    scanned_at REAL NOT NULL,
    title TEXT, channel TEXT, query TEXT,
    views INTEGER, likes INTEGER, comments INTEGER,
    published_at TEXT, age_hours REAL, views_per_hour REAL, tags TEXT
);
CREATE INDEX IF NOT EXISTS trends_scan ON trends(scanned_at);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    kind TEXT NOT NULL,
    title TEXT, body TEXT, data TEXT
);
CREATE TABLE IF NOT EXISTS kv (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS topics_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    source TEXT,
    added_at REAL,
    used INTEGER DEFAULT 0
);
"""

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            config.ensure_dirs()
            _conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.executescript(SCHEMA)
            _conn.commit()
        return _conn


def execute(sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
    with _lock:
        cur = conn().execute(sql, params)
        conn().commit()
        return cur


def executemany(sql: str, rows: list) -> None:
    with _lock:
        conn().executemany(sql, rows)
        conn().commit()


def query(sql: str, params: tuple | list = ()) -> list[dict]:
    with _lock:
        return [dict(r) for r in conn().execute(sql, params).fetchall()]


def one(sql: str, params: tuple | list = ()) -> dict | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def kv_get(key: str, default: Any = None) -> Any:
    row = one("SELECT value FROM kv WHERE key=?", (key,))
    return json.loads(row["value"]) if row else default


def kv_set(key: str, value: Any) -> None:
    execute(
        "INSERT INTO kv(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, json.dumps(value, ensure_ascii=False)),
    )


def add_report(kind: str, title: str, body: str, data: Any = None) -> int:
    cur = execute(
        "INSERT INTO reports(created_at,kind,title,body,data) VALUES(?,?,?,?,?)",
        (time.time(), kind, title, body, json.dumps(data, ensure_ascii=False) if data else None),
    )
    return cur.lastrowid
