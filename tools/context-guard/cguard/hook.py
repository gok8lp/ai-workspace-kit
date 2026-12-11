"""Hook mode for Claude Code and Codex (same JSON shapes).

Stop: when the budget is over, block the stop ONCE per session with a reminder.
SessionStart: print a one-line summary that the client adds to the context.
A hook must never break a session: on any error it prints a no-op and exits 0.
"""
import json
import sys
import time

from . import check, config, safety

KEEP_DAYS = 14


def _state_file():
    return config.state_dir() / 'hook-state.json'


def _load_state():
    try:
        return json.loads(_state_file().read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'blocked': {}}


def _save_state(state):
    cutoff = time.time() - KEEP_DAYS * 86400
    state['blocked'] = {k: v for k, v in state.get('blocked', {}).items() if v >= cutoff}
    path = _state_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    safety.atomic_write(path, json.dumps(state, indent=1))


def _session_key(payload):
    sid = payload.get('session_id') or payload.get('conversationId') or ''
    return str(sid) or 'no-session-' + time.strftime('%Y-%m-%d')


def reason(res):
    o = res['opening']
    bad = ', '.join(f'{f["name"]} {f["chars"]}/{f["budget"]}' for f in res['files'] if f['status'] == 'over')
    return (f'context-guard: the opening context is over budget ({o["chars"]}/{o["budget"]} chars'
            + (f'; {bad}' if bad else '') + '). '
            'Before you finish: run `context-guard fix` (moves old Last-Session cards and Threads history '
            'to the archive, deletes nothing), or shorten your Last-Session card and update Threads in place '
            'instead of appending. Core/Rules/Journal are edited by hand only. '
            'This reminder appears once per session.')


def stop(res, payload):
    if res['exit_code'] < 2 or payload.get('stop_hook_active') or payload.get('continuationActive'):
        return {}
    state = _load_state()
    key = _session_key(payload)
    if key in state.get('blocked', {}):
        return {}
    state.setdefault('blocked', {})[key] = time.time()
    _save_state(state)
    return {'decision': 'block', 'reason': reason(res)}


def run(cfg, event, vault_arg=None, fmt='text', stdin=None):
    """Returns the text to print. Never raises."""
    try:
        raw = (stdin if stdin is not None else sys.stdin.read()) or '{}'
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        payload = {}
    try:
        vault = config.vault_path(cfg, vault_arg)
        res = check.run(cfg, vault, doctor_timeout=3)  # the client gives a hook about 5 s
        if event == 'Stop':
            return json.dumps(stop(res, payload), ensure_ascii=False)
        line = check.summary_line(res)
        if fmt == 'json':
            return json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': line}})
        return line
    except (Exception, SystemExit) as exc:
        print(f'context-guard hook: {exc}', file=sys.stderr)
        return '{}' if event == 'Stop' else ''
