# Skills

A skill is a folder with a `SKILL.md` that tells an agent the best known way to do one kind of task. All skills live in `<vault>/.agents/skills/`; `skill-sync` links them into each agent's skill folder.

## The kit's own skills

| Skill | What it is for |
|---|---|
| `skill-manager` | The task -> skill table every agent reads first; installing and reviewing new skills; the skill router hook; update and usage scripts |
| `ai-team` | How Claude Code, Codex and Gemini call each other as sub-agents; `brain-search` |
| `agent-orchestration` | Leader mode: split work into lanes, pick models by quota, independent checks; leader guard, finish guard, fleet supervisor |
| `original-work` | Creative work without generic "AI slop"; slop sign list; unslop step for UI |
| `brain-maintenance` | Weekly brain upkeep: questions for the user, jobs for the agent |
| `brain-audit` | Read-only check that the memory notes (topic cards, session cards, rules, tasks) are still true; only when the user asks |
| `brain-doctor` | Health check of the brain setup: commands on PATH, skill links, hooks, memory budget, timers, device sync |
| `brain-sync` | Keep the vault in sync with a private git remote across devices; shared Claude memory |
| `team-board` | Using the local team-board MCP (messages between agents, brain search) |
| `context-budget` | How agents keep the start-of-session notes short (goes with `context-guard`) |

## Third-party skills

They are not stored in this repo. `scripts/third-party-skills.sh --vault <vault>` reads `skills/skill-manager/references/skill-sources.json`, clones each repo with `git clone --filter=blob:none --sparse`, checks out the **recorded commit**, copies the skill folder and the repo's LICENSE file. `install.sh` runs it unless you pass `--no-skills`.

Options: `--dry-run` (list only), `--only owner/repo`, `--update` (replace installed copies; old ones go to the backup folder).

Keep them current with `skill-source-update --dry-run` (in `skill-manager/scripts/`). It compares each installed skill with upstream and applies only safe changes (Markdown only, no risky pattern, no local edits) when run without `--dry-run`.

The license of every source is in the table at the end of the main README.

## skill-sync

```bash
skill-sync --check   # list missing, broken or indirect links
skill-sync           # fix them
```

Targets: `~/.claude/skills` (or `$CLAUDE_CONFIG_DIR/skills`), `~/.codex/skills`, `~/.gemini/config/skills`, plus `SKILL_SYNC_TARGETS`. A target is used only if its agent folder exists. Real folders are never touched; broken links are renamed, not deleted.

## Skill router

`skill-manager/scripts/skill_router.py` runs on every user message (see [hooks.md](hooks.md)). It matches the message against `skill_rules.py` (English and Turkish keywords) and adds a short line such as:

```text
Skill router: for this request first open them with the Skill tool: systematic-debugging, verification-before-completion. Why: find the root cause before fixing.
```

To add your own language or rule, add a tuple to `RULES` in `skill_rules.py` and a test to `test_skill_router.py`, then run `python3 -m unittest discover -s skills/skill-manager/scripts`.

The router never blocks the agent; on any error it prints `{}`. It logs only time, agent and matched skill names (not the message) to `~/.local/state/skill-router/log.jsonl`. `skill_usage.py` reads that log and the session transcripts to show which skills are really used.

## Writing a new skill
Follow `skill-manager` "Installing a new skill" for outside skills. For your own: create `<vault>/.agents/skills/<name>/SKILL.md` with `name` and `description` front matter, add a row to the skill-manager table and, if it should be suggested automatically, a rule in `skill_rules.py`. Run `skill-sync`.
