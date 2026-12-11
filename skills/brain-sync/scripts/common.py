"""brain-sync shared helpers (stdlib only). Works on Linux, macOS and Windows."""

import json
import os
import re
import subprocess
import time
from pathlib import Path

GIT_TIMEOUT = 25  # upper limit for one git command, seconds
CONFIG = Path.home() / ".config/ai-workspace-kit/config.env"


def config_value(key):
    """Environment first, then ~/.config/ai-workspace-kit/config.env (KEY=VALUE lines)."""
    if os.environ.get(key):
        return os.environ[key]
    try:
        for line in CONFIG.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == key:
                return value.strip().strip('"')
    except OSError:
        pass
    return None


def vault():
    """Vault folder: $AI_KIT_VAULT, otherwise from this script's place (vault/.agents/skills/brain-sync/scripts)."""
    env = os.environ.get("AI_KIT_VAULT")
    return Path(env) if env else Path(__file__).resolve().parents[4]


def workspace():
    """Folder where Claude Code is usually started; its memory folder is linked into the vault."""
    value = config_value("AI_KIT_WORKSPACE")
    return Path(value) if value else vault().parent


def memory_dir():
    return vault() / ".agents" / "claude-memory"


def project_slug(path):
    """Claude Code names a project folder by replacing every non letter/digit with '-'."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def state_path():
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    else:
        base = Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state")))
    return base / "brain-sync" / "state.json"


def read_state():
    try:
        return json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(data):
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temp, path)


def run(args, cwd=None, timeout=GIT_TIMEOUT):
    """Return (code, stdout). Timeout gives 124, a missing command 127."""
    env = dict(os.environ)
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    if args and args[0] == "git":
        env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o ConnectTimeout=8")
    hidden = {"creationflags": 0x08000000} if os.name == "nt" else {}  # no console window on Windows
    try:
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env, **hidden)
        return result.returncode, (result.stdout or "").strip()
    except subprocess.TimeoutExpired:
        return 124, ""
    except OSError:
        return 127, ""


def git(*args, timeout=GIT_TIMEOUT):
    return run(["git", *args], cwd=str(vault()), timeout=timeout)


def now():
    return int(time.time())


def human_time(seconds):
    if seconds < 120:
        return f"{seconds} s"
    if seconds < 7200:
        return f"{seconds // 60} min"
    return f"{seconds // 3600} h"
