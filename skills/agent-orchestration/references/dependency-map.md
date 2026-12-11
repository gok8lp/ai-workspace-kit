# Dependency map

Write down which part of the setup needs which other part, so nobody stops or moves a shared piece without knowing what breaks. This file is a template with the kit's own chains; add your own. It is not proof that anything runs: verify each chain read-only before stopping, moving or syncing it.

| Chain | Relation | How to verify |
|---|---|---|
| `brain-sync` -> git remote of the vault | vault sync between devices | `python3 <vault>/.agents/skills/brain-sync/scripts/check.py --short` |
| `ai-limits` -> `codexbar` CLI | quota data for model choice | `ai-limits --refresh` shows percentages, not errors |
| Skill links (below) | shared skill source | `skill-sync --check` prints `total missing: 0, broken: 0, indirect: 0` |
| Claude hooks -> vault scripts | router, leader guard, brain bridge | `python3 scripts/merge_hooks.py --check` in the kit, then start a Claude session |
| `team-board` MCP -> SQLite file | shared messages | `claude mcp list` shows `team-board` connected |

```text
~/.claude/skills ────────┐
~/.codex/skills ─────────┼→ <vault>/.agents/skills
~/.gemini/config/skills ─┘
```

## New dependency record

```text
Component / full path:
Direct dependencies (A -> B = A needs B):
Consumers / affected lanes:
Source and date (user statement / file:line / command output):
Verification: verified <evidence> / not verified <what is missing>
Read-only check command and expected result:
Effect of stopping/changing it, owner and permission limit:
Rollback / restart precondition:
Next check:
```

Do not fill an unknown node with an imagined path; write `not verified`. Before fixing a sync error, find which link of the chain is broken. This map is not permission for network access or server changes.
