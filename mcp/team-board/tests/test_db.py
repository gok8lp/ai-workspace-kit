import time

import pytest

from team_board import db


@pytest.fixture()
def path(tmp_path):
    file = tmp_path / "team.db"
    db.init(file)
    return file


def test_send_and_inbox(path):
    message_id = db.add(path, "claude", "codex", "job-1", "please review")
    messages = db.inbox(path, "codex")
    assert [m["id"] for m in messages] == [message_id]
    assert messages[0]["from"] == "claude"
    assert messages[0]["topic"] == "job-1"


def test_inbox_marks_read(path):
    db.add(path, "claude", "codex", "job-1", "one")
    assert len(db.inbox(path, "codex")) == 1
    assert db.inbox(path, "codex") == []
    assert len(db.inbox(path, "codex", unread_only=False)) == 1


def test_broadcast_reaches_others_not_sender(path):
    db.add(path, "claude", "all", "news", "hello team")
    assert len(db.inbox(path, "codex")) == 1
    assert len(db.inbox(path, "gemini")) == 1
    assert db.inbox(path, "claude") == []


def test_other_recipient_not_shown(path):
    db.add(path, "claude", "gemini", "job", "only for gemini")
    assert db.inbox(path, "codex") == []


def test_inbox_order_oldest_first(path):
    first = db.add(path, "a", "b", "t", "1")
    second = db.add(path, "a", "b", "t", "2")
    assert [m["id"] for m in db.inbox(path, "b")] == [first, second]


def test_retention_removes_old(path):
    old = time.time() - (db.KEEP_DAYS + 1) * 86400
    db.add(path, "a", "b", "t", "old", now=old)
    db.add(path, "a", "b", "t", "new")
    assert [m["text"] for m in db.inbox(path, "b", unread_only=False)] == ["new"]


def test_topics(path):
    db.add(path, "claude", "codex", "job-1", "x")
    db.add(path, "codex", "claude", "job-1", "y")
    db.add(path, "claude", "all", "job-2", "z")
    result = {t["topic"]: t for t in db.topics(path)}
    assert result["job-1"]["messages"] == 2
    assert result["job-1"]["participants"] == ["claude", "codex"]


@pytest.mark.parametrize("bad", ["", "a b", "../x", "x" * 41, None])
def test_bad_names_refused(path, bad):
    with pytest.raises(ValueError):
        db.add(path, bad, "codex", "t", "x")


def test_empty_text_refused(path):
    with pytest.raises(ValueError):
        db.add(path, "a", "b", "t", "")


def test_db_file_private(path):
    assert path.stat().st_mode & 0o077 == 0
