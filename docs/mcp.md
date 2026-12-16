# MCP servers

## context7
Up-to-date library documentation for agents. Remote HTTP server: `https://mcp.context7.com/mcp`. `install.sh` registers it for Claude Code (user scope) when it is missing. Codex and Gemini entries: `settings/codex-config.example.toml`, `settings/gemini-mcp.example.json`.

## team-board (local)
A message board for the agents on one computer, plus read-only access to the brain vault. It is a stdio MCP server written in Python with the official `mcp` package (FastMCP API, `mcp>=1.2,<2`), started with `uv`. There is no network server: every client starts its own process, and all of them share one SQLite file.

```text
mcp/team-board/
  pyproject.toml
  team_board/server.py   tools, argument parsing
  team_board/db.py       SQLite store, 90 day retention
  team_board/vault.py    note reading and search, with the closed paths
  tests/                 pytest: store, vault rules, end-to-end over stdio
```

### Tools
| Tool | Arguments | Result |
|---|---|---|
| `send` | `to`, `topic`, `text`, `sender=""` | `{id, to, topic}` |
| `inbox` | `who=""`, `unread_only=true`, `limit=20` | messages to `who` and to `all`, oldest first; marked read for `who` |
| `reply` | `message_id`, `text`, `sender=""` | answer to the original sender, same topic |
| `topics` | none | topic, message count, last time, participants |
| `brain_search` | `query`, `limit=5` | plain text search results, plus `facts` from `hafiza facts search` when hafiza is installed |
| `read_note` | `path` (vault-relative) | note text |

Names are 1-40 letters, digits, `_`, `.` or `-`. `all` is the broadcast name. The client's own name comes from `--who`; `sender` exists for sub-agents without their own registration.

### Data and privacy
- Database: `~/.local/share/team-board/team.db` (mode 600), or `--db` / `TEAM_BOARD_DB`.
- Messages older than 90 days are deleted when the server starts and on every send.
- `read_note` and `brain_search` refuse: paths outside the vault (also through symlinks), the `.claude`, `.git`, `_archive`, `_arsiv` and `claude-memory` folders, files other than `.md` / `.txt`, and notes whose front matter says `remote_allowed: false` or `visibility: private`.
- Remember that whatever an agent reads is sent to that agent's provider.

### Registration
Claude Code (what `install.sh` runs; see `settings/claude-mcp.example.sh`):

```bash
claude mcp add --scope user team-board -- \
  uv run --quiet --directory <kit>/mcp/team-board python -m team_board.server --who claude --vault <vault>
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.team-board]
command = "uv"
args = ["run", "--quiet", "--directory", "<kit>/mcp/team-board", "python", "-m", "team_board.server", "--who", "codex", "--vault", "<vault>"]
```

Gemini / agy: `settings/gemini-mcp.example.json`. Headless agy also needs `"mcp(team-board/*)"` in `permissions.allow`.

### Tests
```bash
cd mcp/team-board
uv run pytest
```
