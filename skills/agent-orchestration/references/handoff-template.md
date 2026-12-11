# Handoff and unfinished-work template

80-90% progress is not a close. Fill the card below with links to sources; turn the remaining work into a brain task with `task-create`. If writing tasks or companion notes is outside the current lane's OWNS, hand those steps to the leader instead.

```text
Lane / goal / who takes over:
Finished work: <only proven results>
Touched files: <full paths and a short diff summary>
Verification: <command, rc, short output and evidence path>
Remaining acceptance criteria: <numbered, measurable list>
Blockers: <reason, evidence, needed permission or outside condition>
Next step: <one concrete action, precondition and duration>
Brain task: <id, source, revision, status; if not opened, say so>
```

## Opening a brain task

Search for a similar task first; if one exists use `task-update` with the `expected_revision` you read instead of a new copy. For a new task put UTF-8 JSON in a temporary file; replace the id, owner and sources with the real handoff. The task description is `text`, the frontmatter fields go in `metadata`.

```json
{
  "source": "tasks/agent-fleet-handoff-example.md",
  "text": "Finished: lane card ready.\nTouched: .agents/skills/agent-orchestration/references/lane-card.md\nVerification: fields checked by hand; process tests not run yet.\nRemaining: run the fleet tests and check the delivery.\nBlocker: waiting for an independent check.\nNext: a fresh checker runs the tests.",
  "metadata": {
    "id": "agent-fleet-handoff-example",
    "title": "Agent fleet independent check handoff",
    "kind": "task",
    "revision": 1,
    "status": "waiting",
    "owner": "user",
    "visibility": "internal",
    "project": "agent-orchestration",
    "next_action": "Verify the remaining criteria with an independent check"
  }
}
```

```bash
# In the vault root; the JSON file must exist before this command.
python3 beyin.py --vault <vault> task-create --file /tmp/agent-handoff.json
```

Check the returned `source`, `id`, `kind`, `revision`, `status` and `owner` against the request, not only the exit code. A failed write or a blocker stays open; creating a task does not mean the work is done. The exact fields come from the upstream brain; check `python3 beyin.py --help` for your version.
