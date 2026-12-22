"""SQLite storage (one database per channel) for videos, stats, comments, trends, reports, strategy."""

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
CREATE INDEX IF NOT EXISTS videos_status ON videos(status, created_at);
CREATE INDEX IF NOT EXISTS comments_vid ON comments(youtube_id);
-- 1.4
CREATE TABLE IF NOT EXISTS publications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    platform TEXT NOT NULL,
    remote_id TEXT,
    status TEXT NOT NULL DEFAULT 'queued',   -- queued/uploading/processing/scheduled/live/rejected/failed/cancelled
    detail TEXT,
    due_at REAL,                              -- when it may be posted
    meta TEXT,                                -- platform text (JSON)
    updated_at REAL,
    UNIQUE(video_id, platform)
);
CREATE INDEX IF NOT EXISTS pub_status ON publications(status, due_at);
CREATE TABLE IF NOT EXISTS licenses (
    video_id INTEGER NOT NULL,
    kind TEXT NOT NULL,                       -- stock/music/sfx/sticker/voice/font
    source TEXT, item TEXT, url TEXT, author TEXT, license TEXT,
    added_at REAL
);
CREATE INDEX IF NOT EXISTS licenses_vid ON licenses(video_id);
CREATE TABLE IF NOT EXISTS ab_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL,
    youtube_id TEXT,
    kind TEXT NOT NULL,                       -- title/thumbnail
    variants TEXT NOT NULL,                   -- JSON list
    current INTEGER DEFAULT 0,
    started_at REAL, switched_at REAL,
    results TEXT,                             -- JSON: per variant views/hour
    winner INTEGER,
    done INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ideas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    source TEXT,                              -- comment/news/manual
    votes INTEGER DEFAULT 1,
    added_at REAL,
    used INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    title TEXT, source TEXT, domain TEXT,
    published_at REAL, fetched_at REAL,
    summary TEXT,
    cluster TEXT,                             -- same story from different sources
    trust REAL,                               -- source reliability 0..1
    score REAL,                               -- freshness x reliability x confirmations
    used INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS news_cluster ON news(cluster);
CREATE TABLE IF NOT EXISTS competitors (
    channel_id TEXT NOT NULL,
    taken_at REAL NOT NULL,
    data TEXT
);
CREATE TABLE IF NOT EXISTS faq (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    uses INTEGER DEFAULT 0
);
-- 1.5: inbox, alerts, suggestions waiting for the owner
CREATE TABLE IF NOT EXISTS mails (
    id TEXT PRIMARY KEY,                      -- Gmail message id
    thread_id TEXT,
    received_at REAL,
    from_addr TEXT, from_name TEXT, subject TEXT, snippet TEXT, body TEXT, attachments TEXT,
    category TEXT,                            -- sponsor/collab/fan/business/platform/spam/other
    priority INTEGER DEFAULT 1,               -- 1 normal, 2 important, 3 urgent
    summary TEXT,
    offer TEXT,                               -- JSON: brand, amount, currency, deliverables, deadline
    risk TEXT,                                -- why it may be a scam / phishing ('' = none)
    draft TEXT,                               -- reply draft (the owner sends it)
    status TEXT DEFAULT 'new',                -- new/seen/done
    analyzed INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS mails_time ON mails(received_at);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT UNIQUE,                          -- one alert per problem
    created_at REAL,
    level TEXT,                               -- high/medium/info
    kind TEXT,                                -- rejected/hidden/age/region/mail/token/quota ...
    title TEXT, detail TEXT, link TEXT,
    done INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS suggestions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL,
    kind TEXT NOT NULL,                       -- refresh/community/playlist
    video_id INTEGER,
    youtube_id TEXT,
    data TEXT,                                -- JSON
    status TEXT DEFAULT 'pending'             -- pending/applied/dismissed/failed
);
"""

class DB:
    """One SQLite database per channel."""

    def __init__(self, path):
        self.path = path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        # WAL: safer on power loss and fewer disk writes; NORMAL sync is enough with WAL.
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(SCHEMA)
        cols = {r[1] for r in self._conn.execute("PRAGMA table_info(videos)")}
        # 1.1: format, check_notes · 1.2: series, part, score, first_comment, hashtags
        for col, kind in (("format", "TEXT"), ("check_notes", "TEXT"), ("series", "TEXT"),
                          ("part", "INTEGER"), ("score", "INTEGER"), ("first_comment", "TEXT"),
                          ("hashtags", "TEXT"), ("publish_at", "TEXT"),
                          ("thumb", "TEXT"), ("style", "TEXT"), ("qc", "TEXT"),  # 1.3
                          # 1.4
                          ("kind", "TEXT DEFAULT 'short'"), ("parent_id", "INTEGER"), ("priority", "INTEGER DEFAULT 0"),
                          ("yt_state", "TEXT"), ("yt_publish_at", "TEXT"), ("policy", "TEXT"),
                          ("fingerprint", "TEXT"), ("sensitive", "TEXT"), ("sources", "TEXT"),
                          ("thumb_set", "INTEGER DEFAULT 0"), ("chapters", "TEXT"), ("plan_json", "TEXT"),
                          ("error_count", "INTEGER DEFAULT 0")):
            if col not in cols:
                self._conn.execute(f"ALTER TABLE videos ADD COLUMN {col} {kind}")
        tcols = {r[1] for r in self._conn.execute("PRAGMA table_info(trends)")}
        for col, kind in (("channel_id", "TEXT"), ("multiple", "REAL"), ("score", "REAL"), ("normal", "REAL")):  # 2.0
            if col not in tcols:
                self._conn.execute(f"ALTER TABLE trends ADD COLUMN {col} {kind}")
        ccols = {r[1] for r in self._conn.execute("PRAGMA table_info(comments)")}
        if "replied" not in ccols:  # 1.2: auto replies (NULL = not handled yet, '-' = skipped)
            self._conn.execute("ALTER TABLE comments ADD COLUMN replied TEXT")
        for col in ("category", "moderation", "draft", "draft_status"):  # 1.4: comment management
            if col not in ccols:
                self._conn.execute(f"ALTER TABLE comments ADD COLUMN {col} TEXT")
        self._conn.execute("CREATE INDEX IF NOT EXISTS videos_yt ON videos(youtube_id)")
        self._conn.execute("CREATE INDEX IF NOT EXISTS comments_draft ON comments(draft_status)")
        self._conn.commit()

    def execute(self, sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur

    def executemany(self, sql: str, rows: list) -> None:
        with self._lock:
            self._conn.executemany(sql, rows)
            self._conn.commit()

    def query(self, sql: str, params: tuple | list = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, params).fetchall()]

    def one(self, sql: str, params: tuple | list = ()) -> dict | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def kv_get(self, key: str, default: Any = None) -> Any:
        row = self.one("SELECT value FROM kv WHERE key=?", (key,))
        return json.loads(row["value"]) if row else default

    def kv_set(self, key: str, value: Any) -> None:
        self.execute(
            "INSERT INTO kv(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value, ensure_ascii=False)),
        )

    def add_report(self, kind: str, title: str, body: str, data: Any = None) -> int:
        cur = self.execute(
            "INSERT INTO reports(created_at,kind,title,body,data) VALUES(?,?,?,?,?)",
            (time.time(), kind, title, body, json.dumps(data, ensure_ascii=False) if data else None),
        )
        return cur.lastrowid


_dbs: dict[str, DB] = {}
_dbs_lock = threading.Lock()


def for_channel(channel_id: str) -> DB:
    with _dbs_lock:
        if channel_id not in _dbs:
            _dbs[channel_id] = DB(config.channel_dir(channel_id) / "shortsbot.db")
        return _dbs[channel_id]


def close(channel_id: str) -> None:
    with _dbs_lock:
        d = _dbs.pop(channel_id, None)
        if d:
            d._conn.close()
