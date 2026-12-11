#!/usr/bin/env python3
"""Merge the kit's hook entries into a Claude Code or Codex settings file, or take them out again.

Usage:
  merge_hooks.py --example settings/claude-settings.example.json --target ~/.claude/settings.json \
                 --vault ~/ai-workspace/brain [--backup-dir DIR] [--dry-run]
  merge_hooks.py ... --remove     take the kit's entries out (other hooks stay)
  merge_hooks.py ... --check      exit 0 if every kit entry is present, 1 if not

- __VAULT__ in the example is replaced with --vault, __HOME__ with --home (default: your home folder).
- Idempotent: an entry whose command already exists under the same event and matcher is skipped.
- Before any write the target is copied to --backup-dir (if given). --dry-run writes nothing.
- Only the "hooks" key is touched; all other settings stay as they are.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path


def load_example(path, vault, home=None):
    text = Path(path).read_text(encoding="utf-8").replace("__VAULT__", str(vault))
    text = text.replace("__HOME__", str(home or Path.home()))
    return json.loads(text).get("hooks", {})


def load_target(path):
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    return json.loads(text) if text.strip() else {}


def commands(group):
    return [h.get("command") for h in group.get("hooks", []) if isinstance(h, dict)]


def has_command(groups, matcher, command):
    return any(g.get("matcher") == matcher and command in commands(g) for g in groups)


def merge(settings, example):
    """Add missing kit groups. Returns the number of added hook commands."""
    hooks = settings.setdefault("hooks", {})
    added = 0
    for event, groups in example.items():
        current = hooks.setdefault(event, [])
        for group in groups:
            missing = [h for h in group.get("hooks", []) if not has_command(current, group.get("matcher"), h["command"])]
            if missing:
                new_group = {k: v for k, v in group.items() if k != "hooks"}
                new_group["hooks"] = missing
                current.append(new_group)
                added += len(missing)
    return added


def remove(settings, example):
    """Take out every hook command that the example defines. Returns the number removed."""
    hooks = settings.get("hooks", {})
    kit_commands = {h["command"] for groups in example.values() for g in groups for h in g.get("hooks", [])}
    removed = 0
    for event in list(hooks):
        kept_groups = []
        for group in hooks[event]:
            entries = group.get("hooks", [])
            kept = [h for h in entries if not (isinstance(h, dict) and h.get("command") in kit_commands)]
            removed += len(entries) - len(kept)
            if kept:
                kept_groups.append(dict(group, hooks=kept))
        if kept_groups:
            hooks[event] = kept_groups
        else:
            del hooks[event]
    if not hooks and "hooks" in settings:
        del settings["hooks"]
    return removed


def missing_count(settings, example):
    hooks = settings.get("hooks", {})
    return sum(1 for event, groups in example.items() for g in groups for h in g.get("hooks", [])
               if not has_command(hooks.get(event, []), g.get("matcher"), h["command"]))


def backup(target, backup_dir):
    if not backup_dir or not target.exists():
        return None
    folder = Path(backup_dir)
    folder.mkdir(parents=True, exist_ok=True)
    copy = folder / (str(target).strip("/").replace("/", "__"))
    shutil.copy2(target, copy)
    return copy


def write(target, settings):
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + ".tmp-kit")
    temp.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--example", required=True)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--vault", required=True)
    parser.add_argument("--home", help="replaces __HOME__ (default: your home folder)")
    parser.add_argument("--backup-dir")
    parser.add_argument("--dry-run", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--remove", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    example = load_example(args.example, args.vault, args.home)
    target = args.target.expanduser()
    try:
        settings = load_target(target)
    except ValueError as exc:
        print(f"{target}: not valid JSON ({exc}); not changed", file=sys.stderr)
        return 2

    if args.check:
        missing = missing_count(settings, example)
        print(f"{target}: {'all kit hooks present' if not missing else f'{missing} kit hooks missing'}")
        return 0 if not missing else 1

    changed = remove(settings, example) if args.remove else merge(settings, example)
    verb = "removed" if args.remove else "added"
    if not changed:
        print(f"{target}: nothing to change")
        return 0
    if args.dry_run:
        print(f"{target}: would have {verb} {changed} hook commands (dry run)")
        return 0
    saved = backup(target, args.backup_dir)
    write(target, settings)
    print(f"{target}: {verb} {changed} hook commands" + (f" (backup: {saved})" if saved else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
