#!/usr/bin/env python3
"""Lane supervisor for Linux/POSIX; Python 3 standard library only.

Each lane gets its own detached supervisor that writes the exit code to atomic JSON. "Stuck" is
only a suspicion: a healthy process that does not write logs is never killed for it. The timeout
counts from the start, even when nobody runs `wait`. When the lane's main command ends, child
processes left in its group are cleaned up with TERM/KILL; the main command's exit code is kept,
and the lane is not finished until the cleanup is done.

Commands:
  start  --name N --timeout SECONDS --log-dir DIR -- command ...
  status --log-dir DIR [--stale-minutes N]
  wait   --log-dir DIR
  stop   --name N --log-dir DIR
"""

import argparse
import fcntl
import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

POLL = 0.1
TERM_GRACE = 1.0


def atomic(path, value):
    fd, name = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        dirfd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextmanager
def locked(directory, name):
    with (directory / ("." + name + ".lock")).open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(pid):
    """Tell PID reuse apart with the process start time from /proc (Linux).

    Without /proc (macOS) fall back to "process exists", which cannot detect PID reuse.
    """
    stat = Path("/proc", str(pid), "stat")
    if Path("/proc").is_dir():
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
            if fields[0] == "Z":
                return None
            return fields[19]
        except (OSError, IndexError, TypeError):
            return None
    try:
        os.kill(pid, 0)
        return "alive"
    except (OSError, TypeError):
        return None


def alive(pid, token):
    return pid is not None and token is not None and identity(pid) == token


def terminate(proc):
    # The command leads its own session/process group, so its children stop too.
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.monotonic() + TERM_GRACE
    # Give children that ignore TERM some time even when the main command already ended.
    while time.monotonic() < deadline:
        proc.poll()
        try:
            os.killpg(proc.pid, 0)
        except ProcessLookupError:
            break
        time.sleep(POLL)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def supervise(directory, name, run_id):
    path = directory / (name + ".json")
    control = directory / ("." + name + ".control.json")
    with locked(directory, name):
        record = read(path)
        if record["run_id"] != run_id:
            return
        # Make sure we are the supervisor the starter recorded.
        if record["supervisor_pid"] != os.getpid():
            return
    proc = None
    rc = 127
    reason = "could not start"
    with open(record["log"], "ab", buffering=0) as log:
        try:
            proc = subprocess.Popen(record["command"], stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            with locked(directory, name):
                record.update(pid=proc.pid, pid_start=identity(proc.pid), state="running")
                atomic(path, record)
            while True:
                rc = proc.poll()
                if rc is not None:
                    # Keep the main command's result; children it left behind still
                    # cannot escape the lane's life cycle and time limit.
                    terminate(proc)
                    reason = "finished"
                    break
                # The monotonic clock is not affected by wall clock changes on the same boot.
                if time.monotonic() >= record["deadline_monotonic"]:
                    terminate(proc)
                    rc, reason = 124, "timeout"
                    break
                if control.exists() and read(control).get("run_id") == run_id:
                    terminate(proc)
                    rc, reason = 143, "stopped"
                    break
                time.sleep(POLL)
        except Exception as exc:
            log.write(("Supervisor error: " + str(exc) + "\n").encode())
            if proc is not None:
                terminate(proc)
            rc, reason = 127, "could not start / supervisor error"
        finally:
            with locked(directory, name):
                record.update(state="finished", rc=rc, reason=reason,
                              finished_at=datetime.now(timezone.utc).isoformat())
                atomic(path, record)


def start(args, directory):
    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise ValueError("a command is needed after --")
    path = directory / (args.name + ".json")
    with locked(directory, args.name):
        # Never overwrite an old record by mistake.
        if path.exists():
            raise ValueError("lane record already exists; use a new --name or --log-dir")
        now = time.time()
        record = dict(name=args.name, run_id=uuid.uuid4().hex, state="starting", pid=None,
                      started_at=datetime.now(timezone.utc).isoformat(), started_epoch=now,
                      timeout_seconds=args.timeout,
                      deadline_monotonic=time.monotonic() + args.timeout,
                      log=str(directory / (args.name + ".log")), command=command,
                      supervisor_pid=None, supervisor_start=None, rc=None)
        Path(record["log"]).touch(exist_ok=False)
        atomic(path, record)
        try:
            supervisor = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "_run", "--name", args.name,
                 "--log-dir", str(directory), "--run-id", record["run_id"]],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
            record.update(supervisor_pid=supervisor.pid, supervisor_start=identity(supervisor.pid))
            atomic(path, record)
        except OSError:
            record.update(state="finished", rc=127, reason="supervisor could not start")
            atomic(path, record)
            raise
    # Short ready handshake so the PID is in the printed record.
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        record = read(path)
        if record["state"] != "starting":
            break
        time.sleep(POLL)
    print(json.dumps(record, ensure_ascii=False))


def records(directory):
    for path in sorted(directory.glob("*.json")):
        if not path.name.startswith("."):
            # The start record and the supervisor identity are published under the same lock;
            # do not mistake the short 'starting/pid=None' view for a lost process.
            with locked(directory, path.stem):
                record = read(path)
            yield record


def status(record, stale_minutes):
    if record["state"] == "finished":
        if record["rc"] == 124:
            return "timeout (rc=124)"
        return "finished (rc={}) - {}".format(record["rc"], record.get("reason", ""))
    if not alive(record["supervisor_pid"], record["supervisor_start"]):
        return "finished (rc=unknown) - supervisor lost; check the process separately"
    if record["state"] == "starting":
        return "running (starting)"
    if time.monotonic() >= record["deadline_monotonic"]:
        return "timeout (stopping)"
    age = max(0, time.time() - Path(record["log"]).stat().st_mtime)
    if age >= stale_minutes * 60:
        return "stuck? (log did not grow for {:.1f} minutes; suspicion only)".format(age / 60)
    return "running"


def stop(args, directory):
    path = directory / (args.name + ".json")
    with locked(directory, args.name):
        record = read(path)
        if record["state"] == "finished":
            print(args.name + ": " + status(record, 10))
            return 0
        if not alive(record["supervisor_pid"], record["supervisor_start"]):
            raise ValueError("supervisor lost; no signal sent because the PID may be reused")
        atomic(directory / ("." + args.name + ".control.json"), {"run_id": record["run_id"]})
    deadline = time.monotonic() + TERM_GRACE + 5
    while time.monotonic() < deadline:
        record = read(path)
        if record["state"] == "finished":
            print(args.name + ": " + status(record, 10))
            return 0
        time.sleep(POLL)
    raise ValueError("stop could not be confirmed; check the supervisor")


def wait(directory):
    while True:
        current = list(records(directory))
        lost = [r for r in current if r["state"] != "finished" and
                not alive(r["supervisor_pid"], r["supervisor_start"])]
        if lost:
            raise ValueError("supervisor lost: " + ", ".join(r["name"] for r in lost))
        if all(r["state"] == "finished" for r in current):
            for record in current:
                print(record["name"] + ": " + status(record, 10))
            return 1 if any(r["rc"] != 0 for r in current) else 0
        time.sleep(POLL)


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("a finite number above zero is needed")
    return number


def lane(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value):
        raise argparse.ArgumentTypeError("lane: 1-80 letters/digits/_/-; first character a letter or digit")
    return value


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    helps = {"start": "start in the background", "status": "show lane states",
             "wait": "wait until all lanes finish", "stop": "stop with SIGTERM",
             "_run": "internal supervisor (do not call by hand)"}
    for action, text in helps.items():
        item = sub.add_parser(action, help=text)
        item.add_argument("--log-dir", required=True, type=Path)
        if action in ("start", "stop", "_run"):
            item.add_argument("--name", required=True, type=lane)
        if action == "start":
            item.add_argument("--timeout", required=True, type=positive, metavar="SECONDS")
            item.add_argument("command", nargs=argparse.REMAINDER)
        if action == "status":
            item.add_argument("--stale-minutes", type=positive, default=10, metavar="N",
                              help="log silence threshold for the stuck suspicion (default: 10)")
        if action == "_run":
            item.add_argument("--run-id", required=True)
    return parser


def main():
    args = build_parser().parse_args()
    try:
        directory = args.log_dir.resolve()
        if args.action == "start":
            directory.mkdir(parents=True, exist_ok=True)
            start(args, directory)
        elif not directory.is_dir():
            raise ValueError("log folder does not exist")
        elif args.action == "_run":
            supervise(directory, args.name, args.run_id)
        elif args.action == "status":
            for record in records(directory):
                print(record["name"] + ": " + status(record, args.stale_minutes))
        elif args.action == "stop":
            return stop(args, directory)
        else:
            return wait(directory)
    except (OSError, ValueError, KeyError) as exc:
        print("Error: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
