# Context budget and context-guard

## In short

Every session starts by loading the same notes into the model: the memory notes in `<vault>/memory/`
(Rules, Profile, Topics, Sessions, Log) through a hook, plus AGENTS.md / CLAUDE.md. **Claude Code cuts
hook-added context at 10,000 characters.** Anything past that line never reaches the model, and
because the newest handoff usually loads last, it is the first thing lost.

Several agents append to these notes every day, so they only grow. `context-guard` measures them,
stops a session once when they are over budget, and shrinks them **without deleting a line**:

```sh
context-guard check        # sizes, budgets, how much of each note the opening shows; exit 0 ok / 1 warn / 2 over
context-guard fix          # old session cards + topic history -> the archive folder (backup, verify, rollback)
```

Measured: characters per file, share of its budget, estimated tokens (chars / 3.5), how many
characters of each note the opening really shows (VISIBLE), duplicate instruction lines between AGENTS.md / CLAUDE.md / onboarding pages, and
MEMORY.md line count.

---

## Limits that apply at session start

| What | Limit | Where it comes from | What happens past it |
|---|---|---|---|
| Hook-added context (Claude Code) | 10,000 characters | client | cut; the rest is dropped silently |
| context-guard opening budget | 8,000 (all memory notes) | `budgets.toml` | `check` says over, Stop hook reminds once |
| MEMORY.md | first 200 lines loaded | Claude Code auto memory | lines after 200 are not loaded; guard warns at 150 |
| Skills | only name + description loaded | client | full SKILL.md loads when the skill is used |
| MCP tool schemas | deferred; names only until fetched | client tool search | full schema loads on demand |

Default per-file budgets (`tools/context-guard/budgets.toml`, user-editable):

| File | Budget | `fix` touches it? |
|---|---|---|
| Rules.md | 800 | no, report only |
| Profile.md | 2,500 | no, report only |
| Topics.md | 2,000 | yes |
| Sessions.md | 1,500 | yes |
| Log.md | 400 | no, report only |
| **All memory notes** | **8,000** (hard limit 10,000) | |
| AGENTS.md + CLAUDE.md + CLAUDE.local.md + global CLAUDE.md | 8,000 | no, report only |
| MEMORY.md | 150 lines | no, report only |

Load priority (also the order of the estimated cut): Rules > Profile > Topics > Sessions > Log.

## Why a bigger budget is not the fix

- The 10,000 cut is in the client; no setting moves it.
- Each character loaded at start is paid in every session and every turn, and pushes the actual task
  further from the model's attention.
- Growth is the problem, not the size. Notes grown to 15k would grow to 25k with a 20k budget.
  Archiving old history keeps it in the vault and searchable without loading it each time.

## check

`context-guard check [--vault P] [--project P] [--json] [--config F]`

- Status per budget: `ok` ≤ 85 %, `warn` > 85 %, `over` > 100 %. Exit code is the worst one.
- Opening view (the VISIBLE column): an estimate, labelled as one. 10,000 characters are filled in
  priority order; the first note that does not fit is cut there, later notes are dropped.
- Status of the opening: a clipped or dropped Rules/Profile/Topics/Sessions note is `over`; only Log
  clipped is `warn`.
- Duplicates: lines normalized (bullets, numbering, `*`, `` ` ``, case and spaces removed) that appear
  in two or more instruction files; shorter than 24 characters are ignored. Add onboarding pages under
  `[instructions] extra`.
- `--project` picks the folder whose AGENTS.md / CLAUDE.md are measured (default: the vault). MEMORY.md is
  looked up at `~/.claude/projects/<project path with non-alphanumerics as ->/memory/MEMORY.md`.

## fix

`context-guard fix [--dry-run] [--vault P] [--json]`

It acts only on a file above 85 % of its budget, and only moves text:

- **Sessions:** keeps the newest dated session cards (`## YYYY-MM-DD ...`) that fit 85 % of the budget, always
  at least one; older cards go verbatim to `<archive>/Sessions-YYYY-MM.md` (month of the card).
  Non-card sections stay.
- **Topics:** in each `### ` topic card, keeps the newest dated `Status`/`Durum` line and the newest
  `Next`/`Sonraki adım` line, plus the newest 2 dated log lines (`- YYYY-MM-DD ...`); older ones move,
  with their indented continuation lines, to `<archive>/Topics-YYYY-MM.md` (month of the move). Undated lines stay. Cards
  under a `## Closed` section, with `(Closed)` / `(Kapandı)` / `(Bitti)` / `(Done)` in the heading, or
  whose newest status starts with one of those words move there whole.
- **Profile / Rules / Log / instruction files:** never changed; listed for a manual edit.
- `hafiza ram --drain` (layered-agent-memory) also moves old session cards verbatim; either tool is fine.
- `<archive>` is an archive folder that already exists in the notes folder (`archive_dir_candidates`:
  `Arşiv`, `Archive`, `Arsiv`, `_arsiv`, `_archive`; case and Unicode form ignored), else a new `Archive/`.
  Existing month files are appended to, never overwritten.

Safety, in order: copy every Markdown file of the notes folder to
`~/.local/state/context-guard/backup-<timestamp>/` with a SHA-256 manifest and verify the copy; refuse
if a file changed while planning; write archives first, then the shortened notes, each via temp file +
rename; verify that every non-blank line from before still exists (kept or archived); re-run `check`.
If a line is missing, a note grew, or anything fails, every file is restored from the snapshot and
files created by the run are removed (exit 3). `--dry-run` writes nothing, not even a backup. A second
run changes nothing.

## hook

`context-guard hook --event Stop|SessionStart` for Claude Code and Codex: SessionStart prints one line
(`context: 7.2k/8k ok`); Stop blocks once per session when over budget with a reminder to run `fix` or
shorten the card. `install.sh` adds both to `~/.claude/settings.json` and `~/.codex/hooks.json`;
the JSON is in `tools/context-guard/INTEGRATION.md`.

## Weekly run

`tools/context-guard/schedulers/`: systemd user timer, macOS launchd plist, crontab line. Each runs
`fix` then `check` on Sunday morning. `./install.sh --with-timer` installs the timer (Linux) or the plist
(macOS); `uninstall.sh` removes it.

## Configuration

Copy `tools/context-guard/budgets.toml` to `~/.config/context-guard/budgets.toml` and keep only the keys
you change (`install.sh` writes one with only `[notes] vault` and never overwrites it). File names per
note are lists, so other names work too (for example `names = ["Rules.md", "Kurallar.md"]`). The notes folder is `[notes] dir` (default `memory`).
