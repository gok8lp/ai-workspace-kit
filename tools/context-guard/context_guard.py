#!/usr/bin/env python3
"""context-guard: keep the session-opening context inside its budget.

  context-guard check [--vault P] [--project P] [--json]   measure; exit 0 ok, 1 warn, 2 over
  context-guard fix [--vault P] [--dry-run] [--json]       move old history to the archive (deletes nothing)
  context-guard hook --event Stop|SessionStart             for Claude Code / Codex hooks
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cguard import check, config, fix, hook  # noqa: E402


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--config', help='budgets.toml to use (default: ~/.config/context-guard/budgets.toml, then the bundled one)')
    common.add_argument('--vault', help='notes folder (default: $CONTEXT_GUARD_VAULT or [companion] vault)')
    parser = argparse.ArgumentParser(prog='context-guard', description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('check', parents=[common], help='measure the opening context')
    p.add_argument('--project', help='folder whose AGENTS.md/CLAUDE.md are measured (default: the vault)')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('fix', parents=[common], help='archive old Last-Session cards and Threads history')
    p.add_argument('--project', help='as for check')
    p.add_argument('--dry-run', action='store_true', help='show what would move; write nothing')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('hook', parents=[common], help='hook mode (reads the hook JSON on stdin)')
    p.add_argument('--event', required=True, choices=['Stop', 'SessionStart'])
    p.add_argument('--format', choices=['text', 'json'], default='text',
                   help='SessionStart output: plain line (default) or hookSpecificOutput JSON')
    args = parser.parse_args(argv)

    cfg = config.load(args.config)
    if args.command == 'hook':
        text = hook.run(cfg, args.event, args.vault, args.format)
        if text:
            print(text)
        return 0
    vault = config.vault_path(cfg, args.vault)
    project = Path(args.project).expanduser().resolve() if args.project else None
    if args.command == 'check':
        res = check.run(cfg, vault, project)
        print(json.dumps(res, indent=1, ensure_ascii=False) if args.json else check.render(res))
        return res['exit_code']
    report = fix.run(cfg, vault, args.dry_run, project)
    print(json.dumps(report, indent=1, ensure_ascii=False) if args.json else fix.render(report))
    return fix.exit_code(report)


if __name__ == '__main__':
    sys.exit(main())
