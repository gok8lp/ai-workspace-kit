#!/usr/bin/env python3
"""brain-sync check: is the vault's git sync, the Claude memory link and the timers healthy?

Exit code: 0 ok, 1 problem, 2 no check timer on this device.
  --short           one line summary (for session start)
  --json            details as JSON
  --notify          send a desktop notice once the problem lasted long enough (the timer uses this)
  --after-min N     minutes a problem must last before a notice (default 20; 0 for tests)
  --fake-age MIN    test only: pretend the last good sync was MIN minutes ago
  --no-timer-ok     do not report "no check system" when the timer is missing
"""

import argparse
import json
import sys

import checks
import notify
import timer
from common import human_time, now, read_state, write_state

STALE = 20 * 60          # no good sync for this long = problem
TIMER_STALE = 45 * 60    # timer record older than this = timer is dead
REPEAT = 6 * 3600        # repeat interval for the same problem's notice


def run_checks(fake_age=None):
    state = read_state()
    results = {}
    remote = checks.remote_name()
    branch = checks.branch_name()
    if not remote:
        results["remote"] = (False, "no git remote (add one: git remote add origin <url>)")
    else:
        access = checks.fetch_remote(remote, branch)
        results["remote"] = access
        if access[0]:
            results["sync"] = checks.in_sync(remote, branch)
    results["operation"] = checks.unfinished_operation()
    results["conflicts"] = checks.conflict_copies()
    results["memory"] = checks.memory_link()
    results["timers"] = checks.dead_timers()
    if results.get("sync", (False,))[0] and results["remote"][0]:
        state["last_good"] = now()
    if fake_age is not None:
        state["last_good"] = now() - int(fake_age * 60)
    age = now() - state["last_good"] if state.get("last_good") else None
    detail = "last good sync " + (human_time(age) + " ago" if age is not None else "never")
    results["age"] = (age is not None and age < STALE, detail)
    return results, state


def summary(results):
    problems = [f"{k}: {v[1]}" for k, v in results.items() if not v[0]]
    return ("ok" if not problems else "problem"), problems


def notice_due(state, key, after_seconds):
    problem = state.setdefault("problem", {})
    if problem.get("key") != key:
        problem.clear()
        problem.update(key=key, first=now(), notified=0)
    lasted = now() - problem["first"] >= after_seconds
    return lasted and now() - problem["notified"] >= REPEAT


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--notify", action="store_true")
    parser.add_argument("--after-min", type=float, default=20)
    parser.add_argument("--fake-age", type=float)
    parser.add_argument("--no-timer-ok", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    if not args.notify and not args.no_timer_ok and not timer.installed():
        print("no check system: the brain-sync check timer is not installed on this device. "
              "Tell the user and suggest .agents/skills/brain-sync/scripts/install-timer.sh.")
        return 2

    results, state = run_checks(args.fake_age)
    status, problems = summary(results)
    state.update(last_check=now(), trigger="timer" if args.notify else "manual", status=status, problems=problems)
    timer_seen = state.get("last_timer", 0)
    if args.notify:
        state["last_timer"] = now()
    elif timer_seen and now() - timer_seen > TIMER_STALE and not args.no_timer_ok:
        status = "problem"
        problems.append(f"timer last ran {human_time(now() - timer_seen)} ago: stale")
        state["status"] = status

    if status == "problem" and args.notify:
        key = "-".join(sorted(k for k, v in results.items() if not v[0])) or "timer"
        if notice_due(state, key, args.after_min * 60):
            ok, channel = notify.desktop("brain sync problem", "; ".join(problems))
            state["last_notice"] = {"time": now(), "ok": ok, "channel": channel}
            state["problem"]["notified"] = now()
    elif status == "ok":
        state.pop("problem", None)
    write_state(state)

    if args.json:
        details = {k: v[1] for k, v in results.items()}
        print(json.dumps({"status": status, "problems": problems, "details": details}, ensure_ascii=False))
    elif args.short:
        print("ok: sync is healthy." if status == "ok" else "problem: " + "; ".join(problems))
    else:
        for key, (ok, detail) in results.items():
            print(f"{'ok     ' if ok else 'PROBLEM'} {key}: {detail}")
        print(status)
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
