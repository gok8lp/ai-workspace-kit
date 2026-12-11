"""End-to-end: start the real server over stdio with the MCP client and call every tool."""

import json
import sys
from pathlib import Path

import anyio
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT = Path(__file__).resolve().parents[1]


def payload(result):
    """Tool results come back as text content holding JSON (or plain text)."""
    assert not result.isError, result.content
    text = "".join(part.text for part in result.content if getattr(part, "type", "") == "text")
    try:
        return json.loads(text)
    except ValueError:
        return text


async def call_all(tmp_path):
    vault = tmp_path / "vault"
    (vault / "knowledge").mkdir(parents=True)
    (vault / "knowledge/decisions.md").write_text("# Decisions\nUse a local board.\n")
    db_file = tmp_path / "team.db"

    def params(who):
        return StdioServerParameters(
            command=sys.executable,
            args=["-m", "team_board.server", "--who", who, "--vault", str(vault), "--db", str(db_file)],
            cwd=str(PROJECT))

    results = {}
    async with stdio_client(params("claude")) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            results["tools"] = sorted(t.name for t in tools.tools)
            results["send"] = payload(await session.call_tool("send", {"to": "codex", "topic": "job-1", "text": "review it"}))
            results["note"] = payload(await session.call_tool("read_note", {"path": "knowledge/decisions.md"}))
            results["search"] = payload(await session.call_tool("brain_search", {"query": "local board"}))
            escape = await session.call_tool("read_note", {"path": "../team.db"})
            results["escape_error"] = escape.isError
    async with stdio_client(params("codex")) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            results["inbox"] = payload(await session.call_tool("inbox", {}))
            message_id = results["send"]["id"]
            results["reply"] = payload(await session.call_tool("reply", {"message_id": message_id, "text": "done"}))
            results["topics"] = payload(await session.call_tool("topics", {}))
    return results


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    return anyio.run(call_all, tmp_path_factory.mktemp("board"))


def test_tool_list(results):
    assert results["tools"] == ["brain_search", "inbox", "read_note", "reply", "send", "topics"]


def test_send_and_inbox(results):
    messages = results["inbox"] if isinstance(results["inbox"], list) else [results["inbox"]]
    assert messages[0]["from"] == "claude"
    assert messages[0]["text"] == "review it"


def test_reply_goes_back(results):
    assert results["reply"]["to"] == "claude"
    assert results["reply"]["topic"] == "job-1"


def test_topics(results):
    topics = results["topics"] if isinstance(results["topics"], list) else [results["topics"]]
    assert topics[0]["messages"] == 2


def test_read_note_and_search(results):
    assert "local board" in results["note"]
    assert results["search"]["results"][0]["source"] == "knowledge/decisions.md"


def test_escape_is_error(results):
    assert results["escape_error"] is True
