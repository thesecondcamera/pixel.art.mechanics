"""SQLite database of the championship paddock (independent of Blender and of the renderer).

One file, `paddock_data/paddock.sqlite3`. Nothing is ever deleted: comments are kept as received,
manual changes go to the audit log, karts never change once assigned.
"""
from __future__ import annotations

import json
import os
import sqlite3

from . import settings

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS media_posts (
    id INTEGER PRIMARY KEY,
    ig_media_id TEXT UNIQUE NOT NULL,
    label TEXT,
    role TEXT NOT NULL DEFAULT 'registration' CHECK (role IN ('registration', 'episode')),
    episode INTEGER,
    registration_open INTEGER NOT NULL DEFAULT 1,
    permalink TEXT, media_type TEXT, posted_at TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    added_at TEXT NOT NULL,
    last_poll_at TEXT, last_sweep_at TEXT, last_metrics_at TEXT, last_error TEXT
);

CREATE TABLE IF NOT EXISTS participants (
    id INTEGER PRIMARY KEY,
    ig_user_id TEXT UNIQUE NOT NULL,              -- Instagram-scoped user id (stable when the username changes)
    username TEXT NOT NULL,                       -- current username
    username_history TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'registered' CHECK (status IN ('registered', 'suspended', 'withdrawn')),
    referral_code TEXT UNIQUE NOT NULL,
    referred_by INTEGER REFERENCES participants(id),
    registered_at TEXT NOT NULL,                  -- time of the registration comment
    registration_comment TEXT NOT NULL,           -- ig_comment_id
    media_post_id INTEGER REFERENCES media_posts(id),
    like_status TEXT NOT NULL DEFAULT 'not_verified' CHECK (like_status IN ('not_verified', 'manually_checked')),
    follow_status TEXT NOT NULL DEFAULT 'not_verified' CHECK (follow_status IN ('not_verified', 'manually_checked')),
    check_note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS karts (
    id INTEGER PRIMARY KEY,
    participant_id INTEGER UNIQUE NOT NULL REFERENCES participants(id),
    kart_number INTEGER UNIQUE NOT NULL,
    color TEXT NOT NULL,
    decal_text TEXT NOT NULL,                     -- the username printed on the kart, fixed at assignment
    status TEXT NOT NULL DEFAULT 'assigned',
    assigned_at TEXT NOT NULL,
    assigned_by TEXT NOT NULL DEFAULT 'auto'      -- 'auto' or 'organiser'
);

CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY,
    ig_comment_id TEXT UNIQUE NOT NULL,
    media_post_id INTEGER REFERENCES media_posts(id),
    ig_user_id TEXT, username TEXT, text TEXT,
    parent_ig_comment_id TEXT,
    timestamp TEXT,
    hidden INTEGER NOT NULL DEFAULT 0,
    like_count INTEGER,
    parse TEXT,                                   -- colour parser result (json)
    outcome TEXT,                                 -- registered | engagement | ambiguous | soft | no_color | own |
                                                  -- hidden | closed | not_registering | suspended
    reason TEXT,
    participant_id INTEGER REFERENCES participants(id),
    first_seen_at TEXT NOT NULL,
    processed_at TEXT
);
CREATE INDEX IF NOT EXISTS comments_user ON comments(ig_user_id);
CREATE INDEX IF NOT EXISTS comments_media ON comments(media_post_id, timestamp);

CREATE TABLE IF NOT EXISTS referrals (
    id INTEGER PRIMARY KEY,
    referrer_id INTEGER NOT NULL REFERENCES participants(id),
    referee_id INTEGER UNIQUE NOT NULL REFERENCES participants(id),
    code TEXT NOT NULL,
    comment_id TEXT,
    status TEXT NOT NULL CHECK (status IN ('validated', 'flagged', 'rejected')),
    flags TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,                     -- time of the comment that carried the code
    reviewed_at TEXT, note TEXT
);
CREATE INDEX IF NOT EXISTS referrals_referrer ON referrals(referrer_id, created_at);

CREATE TABLE IF NOT EXISTS review_queue (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,                           -- ambiguous | soft_emoji | referral_flagged | earlier_color |
                                                  -- registration_hidden
    ig_comment_id TEXT,
    participant_id INTEGER REFERENCES participants(id),
    details TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved', 'dismissed')),
    created_at TEXT NOT NULL,
    resolved_at TEXT, resolution TEXT, note TEXT,
    UNIQUE (kind, ig_comment_id)
);

CREATE TABLE IF NOT EXISTS replies (
    id INTEGER PRIMARY KEY,
    comment_id TEXT NOT NULL,                     -- the comment this answers (one reply of each kind, ever)
    post_to TEXT NOT NULL,                        -- the top-level comment the reply is posted under
    participant_id INTEGER REFERENCES participants(id),
    kind TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'sent', 'failed', 'skipped')),
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TEXT NOT NULL,
    sent_at TEXT, reply_ig_id TEXT,
    UNIQUE (comment_id, kind)
);

CREATE TABLE IF NOT EXISTS engagement_snapshots (
    id INTEGER PRIMARY KEY,
    media_post_id INTEGER NOT NULL REFERENCES media_posts(id),
    fetched_at TEXT NOT NULL,
    like_count INTEGER, comments_count INTEGER,
    metrics TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS poll_runs (
    id INTEGER PRIMARY KEY,
    media_post_id INTEGER REFERENCES media_posts(id),
    mode TEXT, started_at TEXT, finished_at TEXT,
    pages INTEGER NOT NULL DEFAULT 0, fetched INTEGER NOT NULL DEFAULT 0,
    new INTEGER NOT NULL DEFAULT 0, registered INTEGER NOT NULL DEFAULT 0,
    error TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
    entity TEXT, entity_id TEXT, before TEXT, after TEXT, note TEXT
);
"""


class DB:
    def __init__(self, path: str | None = None):
        self.path = path or os.path.join(settings.data_dir(), "paddock.sqlite3")
        self.con = sqlite3.connect(self.path, timeout=30, isolation_level=None, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON")
        if self.path != ":memory:":
            self.con.execute("PRAGMA journal_mode = WAL")
        self.con.executescript(SCHEMA)
        if self.meta("schema_version") is None:
            self.set_meta("schema_version", str(SCHEMA_VERSION))

    # ------------------------------------------------------------------ basics
    def q(self, sql, *args):
        return self.con.execute(sql, args).fetchall()

    def one(self, sql, *args):
        return self.con.execute(sql, args).fetchone()

    def run(self, sql, *args):
        return self.con.execute(sql, args)

    def tx(self):
        """`with db.tx():` one immediate transaction (kart numbers are allocated inside it)."""
        return _Tx(self.con)

    def meta(self, key, default=None):
        r = self.one("SELECT value FROM meta WHERE key = ?", key)
        return r["value"] if r else default

    def set_meta(self, key, value):
        self.run("INSERT INTO meta(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                 key, value)

    def audit(self, actor, action, entity=None, entity_id=None, before=None, after=None, note=None):
        self.run("INSERT INTO audit_log(at, actor, action, entity, entity_id, before, after, note) "
                 "VALUES(?, ?, ?, ?, ?, ?, ?, ?)", settings.now(), actor, action, entity,
                 None if entity_id is None else str(entity_id),
                 None if before is None else json.dumps(before, ensure_ascii=False),
                 None if after is None else json.dumps(after, ensure_ascii=False), note)

    # ------------------------------------------------------------------ media
    def add_media(self, ig_media_id, label=None, role="registration", episode=None, permalink=None,
                  media_type=None, posted_at=None, registration_open=True):
        self.run("INSERT INTO media_posts(ig_media_id, label, role, episode, permalink, media_type, posted_at, "
                 "registration_open, added_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?) "
                 "ON CONFLICT(ig_media_id) DO UPDATE SET label = COALESCE(excluded.label, label), "
                 "role = excluded.role, episode = excluded.episode, "
                 "permalink = COALESCE(excluded.permalink, permalink), "
                 "media_type = COALESCE(excluded.media_type, media_type), "
                 "posted_at = COALESCE(excluded.posted_at, posted_at), "
                 "registration_open = excluded.registration_open, active = 1",
                 str(ig_media_id), label, role, episode, permalink, media_type, posted_at,
                 1 if registration_open else 0, settings.now())
        return self.one("SELECT * FROM media_posts WHERE ig_media_id = ?", str(ig_media_id))

    def active_media(self):
        return self.q("SELECT * FROM media_posts WHERE active = 1 ORDER BY id")

    # ------------------------------------------------------------------ participants
    def participant_by_user(self, ig_user_id):
        return self.one("SELECT * FROM participants WHERE ig_user_id = ?", str(ig_user_id))

    def participant(self, pid):
        return self.one("SELECT * FROM participants WHERE id = ?", pid)

    def participant_by_code(self, code):
        return self.one("SELECT * FROM participants WHERE referral_code = ?", code)

    def kart_of(self, pid):
        return self.one("SELECT * FROM karts WHERE participant_id = ?", pid)

    def next_kart_number(self, first=1):
        r = self.one("SELECT MAX(kart_number) AS m FROM karts")
        return max(first, (r["m"] or 0) + 1)

    def codes(self):
        return {r["referral_code"] for r in self.q("SELECT referral_code FROM participants")}

    def roster(self, include_inactive=False):
        sql = ("SELECT p.*, k.kart_number, k.color, k.decal_text, k.assigned_at, k.assigned_by, "
               "r.username AS referrer_username, "
               "(SELECT COUNT(*) FROM referrals x WHERE x.referrer_id = p.id AND x.status = 'validated') AS referrals, "
               "(SELECT COUNT(*) FROM referrals x WHERE x.referrer_id = p.id AND x.status = 'flagged') AS referrals_flagged "
               "FROM participants p JOIN karts k ON k.participant_id = p.id "
               "LEFT JOIN participants r ON r.id = p.referred_by ")
        if not include_inactive:
            sql += "WHERE p.status = 'registered' "
        return self.q(sql + "ORDER BY k.kart_number")

    # ------------------------------------------------------------------ review queue
    def add_review(self, kind, ig_comment_id=None, participant_id=None, details=None):
        self.run("INSERT OR IGNORE INTO review_queue(kind, ig_comment_id, participant_id, details, created_at) "
                 "VALUES(?, ?, ?, ?, ?)", kind, ig_comment_id, participant_id,
                 json.dumps(details or {}, ensure_ascii=False), settings.now())

    def open_reviews(self):
        return self.q("SELECT * FROM review_queue WHERE status = 'open' ORDER BY id")

    def stats(self):
        g = lambda sql, *a: self.one(sql, *a)[0]
        by_color = {r["color"]: r["n"] for r in self.q(
            "SELECT k.color, COUNT(*) AS n FROM karts k JOIN participants p ON p.id = k.participant_id "
            "WHERE p.status = 'registered' GROUP BY k.color")}
        return {
            "participants": g("SELECT COUNT(*) FROM participants WHERE status = 'registered'"),
            "suspended": g("SELECT COUNT(*) FROM participants WHERE status != 'registered'"),
            "comments": g("SELECT COUNT(*) FROM comments"),
            "open_reviews": g("SELECT COUNT(*) FROM review_queue WHERE status = 'open'"),
            "referrals": g("SELECT COUNT(*) FROM referrals WHERE status = 'validated'"),
            "referrals_flagged": g("SELECT COUNT(*) FROM referrals WHERE status = 'flagged'"),
            "replies_queued": g("SELECT COUNT(*) FROM replies WHERE status = 'queued'"),
            "replies_sent": g("SELECT COUNT(*) FROM replies WHERE status = 'sent'"),
            "by_color": by_color,
        }


class _Tx:
    def __init__(self, con):
        self.con = con

    def __enter__(self):
        self.con.execute("BEGIN IMMEDIATE")
        return self.con

    def __exit__(self, et, ev, tb):
        self.con.execute("COMMIT" if et is None else "ROLLBACK")
        return False
