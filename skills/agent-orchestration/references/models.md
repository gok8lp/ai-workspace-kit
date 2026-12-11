# Model table (single source)

When a plan or model changes, update only this file; other skills link here. `ai-limits --pick <level>` reads the same levels from `~/.config/ai-workspace-kit/models.json` (see `bin/ai-limits --help`), so keep both in step.

Always run `ai-limits --pick <level>` first.

## How to fill it
- Claude Code sub-agents (`Agent` tool) take the aliases `haiku`, `sonnet`, `opus` (and newer aliases your Claude Code version lists).
- Codex: model names come from your plan; check `codex` → `/model`, or the error message when a model is not allowed. Free plans usually allow only one small model.
- Gemini: `agy models` (Antigravity) or `gemini --help` (Gemini CLI).
- Never write a name you did not see in one of these lists.

## Levels

| Level | What for | Claude (`Agent`) | Codex (`codex exec -m`) | Gemini (`agy --model`) |
|---|---|---|---|---|
| simple | reading, cleaning, format change, summary | `haiku` | small model, effort `low` | fast/medium model |
| medium | code, tests, debugging | `sonnet` | main model, effort `medium`/`high` | strong model |
| heavy | architecture, security, big refactor, review | `opus` | strongest allowed model, effort `high` | strongest model |
| image | image generation | none | only on plans that allow it | only if your plan allows it |

## Task -> model
| Task | Model |
|---|---|
| Simple / reading | the `simple` level of the provider with more room |
| Medium code / tests | `medium` |
| Heavy / architecture | `heavy` |
| Check | a model different from the builder |

Rule: a small free model is weak; do not make it the leader or give it multi-step work. Give it only single-step lanes with clear acceptance criteria (reading, small scripts, format change).
