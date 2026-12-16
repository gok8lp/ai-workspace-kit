import pytest

from team_board import vault


@pytest.fixture()
def root(tmp_path):
    base = tmp_path / "vault"
    (base / "knowledge").mkdir(parents=True)
    (base / "knowledge/decisions.md").write_text("# Decisions\nUse SQLite for the board.\n")
    (base / "knowledge/secret.md").write_text("---\nremote_allowed: false\n---\nSQLite secret\n")
    (base / ".claude").mkdir()
    (base / ".claude/x.md").write_text("SQLite hidden")
    (base / "_arsiv").mkdir()
    (base / "_arsiv/r.md").write_text("SQLite archived")
    (base / "_archive").mkdir()
    (base / "_archive/old.md").write_text("SQLite old")
    (tmp_path / "outside.md").write_text("outside")
    return base


def test_read_note(root):
    assert "Use SQLite" in vault.read_note(root, "knowledge/decisions.md")


@pytest.mark.parametrize("path", [
    "../outside.md", "/etc/passwd", ".claude/x.md", "_arsiv/r.md", "_archive/old.md",
    "knowledge/../../outside.md", "",
])
def test_closed_paths(root, path):
    with pytest.raises(ValueError):
        vault.read_note(root, path)


def test_private_note_refused(root):
    with pytest.raises(ValueError, match="private"):
        vault.read_note(root, "knowledge/secret.md")


def test_symlink_out_of_vault_refused(root, tmp_path):
    (root / "knowledge/link.md").symlink_to(tmp_path / "outside.md")
    with pytest.raises(ValueError, match="leaves the vault"):
        vault.read_note(root, "knowledge/link.md")


def test_plain_search_skips_closed_and_private(root, monkeypatch):
    monkeypatch.setattr(vault.shutil, "which", lambda name: None)
    result = vault.search(root, "sqlite board")
    assert "facts" not in result
    assert result["method"] == "plain text search"
    sources = [r["source"] for r in result["results"]]
    assert sources == ["knowledge/decisions.md"]


def test_hafiza_facts_added(root, tmp_path, monkeypatch):
    tool = tmp_path / "hafiza"
    tool.write_text("#!/bin/sh\necho 'board runs on SQLite (source: knowledge/decisions.md)'\n")
    tool.chmod(0o755)
    monkeypatch.setattr(vault.shutil, "which", lambda name: str(tool))
    result = vault.search(root, "sqlite")
    assert result["facts"] == ["board runs on SQLite (source: knowledge/decisions.md)"]


def test_hafiza_failure_ignored(root, tmp_path, monkeypatch):
    tool = tmp_path / "hafiza"
    tool.write_text("#!/bin/sh\nexit 4\n")
    tool.chmod(0o755)
    monkeypatch.setattr(vault.shutil, "which", lambda name: str(tool))
    assert "facts" not in vault.search(root, "sqlite")


def test_empty_query(root):
    with pytest.raises(ValueError):
        vault.search(root, "  ")


def test_find_vault_from_env(monkeypatch, tmp_path):
    monkeypatch.setenv("AI_KIT_VAULT", str(tmp_path))
    assert vault.find_vault() == tmp_path
    assert vault.find_vault("/x") == vault.Path("/x")
