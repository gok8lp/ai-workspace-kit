"""SQLite message store for the team board (stdlib only).

One file, default ~/.local/share/team-board/team.db (override with TEAM_BOARD_DB).
Messages older than KEEP_DAYS are removed on open and on every send.
Every function opens its own short connection, so calls from different threads are safe.
"""

import os
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

KEEP_DAYS = 90
BROADCAST = "all"
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$")
MAX_TOPIC = 120
MAX_TEXT = 20000

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created REAL NOT NULL,
    sender TEXT NOT NULL,
    recipient TEXT NOT NULL,
    topic TEXT NOT NULL,
    text TEXT NOT NULL,
    reply_to INTEGER
);
CREATE TABLE IF NOT EXISTS reads (
    message_id INTEGER NOT NULL,
    reader TEXT NOT NULL,
    PRIMARY KEY (message_id, reader)
);
CREATE INDEX IF NOT EXISTS messages_recipient ON messages (recipient, id);
CREATE INDEX IF NOT EXISTS messages_topic ON messages (topic);
"""


def default_path():
    env = os.environ.get("TEAM_BOARD_DB")
    if env:
        return Path(env)
    return Path.home() / ".local/share/team-board/team.db"


def check_name(value, field):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError(f"{field} must be 1-40 letters, digits, '_', '.' or '-' (got {value!r})")
    return value


def connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def init(path):
    """Create tables if needed and remove old messages."""
    with closing(connect(path)) as connection, connection:
        connection.executescript(SCHEMA)
    os.chmod(path, 0o600)
    purge(path)


def purge(path, days=KEEP_DAYS, now=None):
    limit = (now or time.time()) - days * 86400
    with closing(connect(path)) as connection, connection:
        old = [row[0] for row in connection.execute("SELECT id FROM messages WHERE created < ?", (limit,))]
        connection.executemany("DELETE FROM reads WHERE message_id = ?", [(i,) for i in old])
        connection.execute("DELETE FROM messages WHERE created < ?", (limit,))
    return len(old)


def as_dict(row):
    return {
        "id": row["id"],
        "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(row["created"])),
        "from": row["sender"],
        "to": row["recipient"],
        "topic": row["topic"],
        "text": row["text"],
        "reply_to": row["reply_to"],
    }


def add(path, sender, recipient, topic, text, reply_to=None, now=None):
    check_name(sender, "sender")
    check_name(recipient, "to")
    topic = (topic or "").strip()
    if not topic or len(topic) > MAX_TOPIC:
        raise ValueError(f"topic must be 1-{MAX_TOPIC} characters")
    if not text or len(text) > MAX_TEXT:
        raise ValueError(f"text must be 1-{MAX_TEXT} characters")
    purge(path)
    with closing(connect(path)) as connection, connection:
        cursor = connection.execute(
            "INSERT INTO messages (created, sender, recipient, topic, text, reply_to) VALUES (?, ?, ?, ?, ?, ?)",
            (now or time.time(), sender, recipient, topic, text, reply_to))
        return cursor.lastrowid


def get(path, message_id):
    with closing(connect(path)) as connection:
        row = connection.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
    return as_dict(row) if row else None


def inbox(path, reader, unread_only=True, limit=20):
    """Messages to `reader` or to everyone, oldest first; the returned ones are marked read."""
    check_name(reader, "who")
    limit = max(1, min(int(limit), 200))
    query = ("SELECT m.* FROM messages m WHERE m.recipient IN (?, ?) AND m.sender != ? "
             + ("AND NOT EXISTS (SELECT 1 FROM reads r WHERE r.message_id = m.id AND r.reader = ?) "
                if unread_only else "")
             + "ORDER BY m.id DESC LIMIT ?")
    params = [reader, BROADCAST, reader] + ([reader] if unread_only else []) + [limit]
    with closing(connect(path)) as connection, connection:
        rows = connection.execute(query, params).fetchall()
        connection.executemany("INSERT OR IGNORE INTO reads (message_id, reader) VALUES (?, ?)",
                               [(row["id"], reader) for row in rows])
    return [as_dict(row) for row in reversed(rows)]


def topics(path, limit=50):
    query = ("SELECT topic, COUNT(*) AS count, MAX(created) AS last, "
             "GROUP_CONCAT(DISTINCT sender) AS senders FROM messages "
             "GROUP BY topic ORDER BY last DESC LIMIT ?")
    with closing(connect(path)) as connection:
        rows = connection.execute(query, (limit,)).fetchall()
    return [{"topic": r["topic"], "messages": r["count"],
             "last": time.strftime("%Y-%m-%d %H:%M", time.localtime(r["last"])),
             "participants": sorted(set((r["senders"] or "").split(",")) - {""})} for r in rows]
