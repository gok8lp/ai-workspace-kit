# Lane card (required before starting)

Fill this card for every independent job. Never start an agent with empty ownership or acceptance criteria.

```text
Lane name: <unique short name>
Sender / reason: <leader, user request>
Goal: <one observable result>
Inputs: <full source paths, relevant sections and version/date>
Working folder: <full path>
OWNS: <only the full file/folder paths this lane may write>
DO-NOT-TOUCH: <forbidden paths, including other lanes' files>
Isolation: <single writer / separate worktree if allowed; who creates it>
Dependencies: <lanes that must finish first, services to verify>
Acceptance criteria: <each one measurable with a command and expected behaviour>
Model and quota: <output of ai-limits --pick ... right before the call>
Time limit: <seconds; progress check interval and stop condition>
Run id / PID: <output of fleet.py start>
Log / report: <full paths; allowed log folder>
Delivery: <references/report-schema.md; about 30 lines at most>
Checker: <fresh agent different from the builder; also passes the quota gate>
Handoff: <on timeout or blocker: handoff-template.md and a brain task>
Rollback plan: <commit/backup to return to on failure and the undo command, e.g. git revert <sha> or git restore --source=<sha> <path>, or restore from <file>.bak (+sha256)>
```

- Before starting, compare the OWNS sets. If files overlap, pick one writer; the other lane only makes read-only suggestions. A worktree does not remove the ownership rule.
- Compare file lists / diff summaries at start and delivery. A change outside the limits stops acceptance; do not fix it by deleting another lane's work. The leader re-splits the work.
- When the scope is done, stop; do not create new work. Timeout, access block or scope change is not success.
- If permission for this task was already given, do not ask again; never get around a sandbox block with another agent or provider.
- **Scan content for secrets before sending data to an outside model.** Every package for Codex/Gemini first goes through a content scan such as
  `grep -E "PRIVATE KEY-----|\"d\"\s*:\s*\"[A-Za-z0-9_-]{16,}|(api[_-]?key|token|secret|password)\s*[:=]\s*[^*\s]"`.
  If something matches, the package is not sent; mask it first. Checking only file names is not enough: key files often have names that do not look secret.
