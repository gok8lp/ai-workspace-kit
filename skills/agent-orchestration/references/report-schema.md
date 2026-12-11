# Sub-agent delivery report

Use about 30 lines at most. Do not paste raw logs; give the allowed path of the full log and the few lines that matter. File:line shows where the evidence is; for evidence outside files write the command and log location.

```text
Finding: <result against the goal; "done" stays a claim until checked>
File:line: <FULL paths of changed/new files and the relevant start lines>
Diff summary: <which behaviour changed; main parts removed/added>
Suggestion map: <suggestion no -> full file/section; every suggestion covered>
Evidence: <verify command; exit code; short real output / last lines>
Acceptance: <for each criterion pass / fail / not verified; link to evidence>
Decision needed: <no / options, their effects and the decision needed>
Uncertainty: <what was not tested, sources not reachable, remaining risk and open work>
```

If there are several parallel findings, repeat `Finding / File:line / Evidence / Decision needed / Uncertainty` in short items; give the shared diff and test results once.

## Acceptance gate

- The builder gives the changed full paths, the diff summary, the verify command **and its real output**. A command that was not run is not evidence.
- A fresh checker different from the builder starts only with the goal, sources and acceptance criteria and derives the result from the files and its own tests. Its call also passes the quota gate.
- The check result is `accept`, `reject` or `missing evidence`, with the failing criteria and command output attached. After a fix the related criteria are checked again.
- A quiet log or a process exit alone is not a successful delivery; open items are handed over as brain tasks.
