"""Load budgets.toml and resolve the folders context-guard works with."""
import os
import unicodedata
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    tomllib = None

from . import tomlmini

TOOL_DIR = Path(__file__).resolve().parent.parent
BUNDLED = TOOL_DIR / 'budgets.toml'


def parse_toml(text):
    return tomllib.loads(text) if tomllib else tomlmini.loads(text)


def config_path(explicit=None):
    """--config, then $CONTEXT_GUARD_CONFIG, then ~/.config/context-guard/budgets.toml, then the bundled file."""
    if explicit:
        return Path(explicit).expanduser()
    env = os.environ.get('CONTEXT_GUARD_CONFIG')
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    user = base / 'context-guard' / 'budgets.toml'
    return user if user.is_file() else BUNDLED


def load(explicit=None):
    path = config_path(explicit)
    cfg = parse_toml(path.read_text(encoding='utf-8'))
    if path != BUNDLED:  # a user file only needs the keys it changes
        cfg = _merge(parse_toml(BUNDLED.read_text(encoding='utf-8')), cfg)
    cfg['_path'] = str(path)
    return cfg


def _merge(base, over):
    out = dict(base)
    for key, value in over.items():
        out[key] = _merge(base[key], value) if isinstance(value, dict) and isinstance(base.get(key), dict) else value
    return out


def state_dir():
    env = os.environ.get('CONTEXT_GUARD_STATE_DIR')
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state')
    return base / 'context-guard'


def vault_path(cfg, explicit=None):
    raw = explicit or os.environ.get('CONTEXT_GUARD_VAULT') or cfg['notes'].get('vault') or ''
    if not raw:
        raise SystemExit('context-guard: no vault. Pass --vault, set CONTEXT_GUARD_VAULT, '
                         'or set [notes] vault in budgets.toml.')
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise SystemExit(f'context-guard: vault folder not found: {path}')
    return path


def notes_dir(cfg, vault):
    """The folder holding the memory notes: [notes] dir (default memory/), else the vault itself when it
    holds Profile.md + Sessions.md. Exits with a clear message otherwise."""
    configured = cfg['notes'].get('dir') or 'memory'
    path = (vault / configured).resolve()
    if path.is_dir():
        return path
    if (vault / 'Profile.md').is_file() and (vault / 'Sessions.md').is_file():
        return vault
    raise SystemExit(f'context-guard: notes folder not found: {path}. '
                     'Run the kit\'s install.sh, or set [notes] dir in budgets.toml.')


def _fold_name(name):
    return unicodedata.normalize('NFC', name).casefold()


def archive_dir(cfg, comp_dir):
    """An archive folder that already exists (archive_dir_candidates, in order), else <archive_dir>/ (not created here)."""
    present = {}
    for path in sorted(p for p in comp_dir.iterdir() if p.is_dir()):
        present.setdefault(_fold_name(path.name), path)
    for name in cfg['notes'].get('archive_dir_candidates') or []:
        hit = present.get(_fold_name(name))
        if hit:
            return hit
    return comp_dir / (cfg['notes'].get('archive_dir') or 'Archive')


def note_files(cfg, comp_dir):
    """[(key, budget, Path-or-None)] in priority order."""
    specs = cfg['notes']['files']
    out = []
    for key in cfg['notes']['priority']:
        spec = specs[key]
        path = next((comp_dir / n for n in spec['names'] if (comp_dir / n).is_file()), None)
        out.append((key, int(spec['budget']), path))
    return out


def instruction_files(cfg, project):
    names = list(cfg['instructions']['files']) + list(cfg['instructions'].get('extra') or [])
    seen, out = set(), []
    for name in names:
        path = Path(name).expanduser()
        path = path if path.is_absolute() else project / path
        if path.is_file() and path.resolve() not in seen:
            seen.add(path.resolve())
            out.append((name, path))
    return out


def memory_file(cfg, project):
    """Claude Code keeps per-project memory under ~/.claude/projects/<path with non-alphanumerics as '-'>/."""
    slug = ''.join(c if c.isascii() and c.isalnum() else '-' for c in str(project.resolve()))
    path = Path(cfg['memory']['claude_projects']).expanduser() / slug / 'memory' / 'MEMORY.md'
    return path if path.is_file() else None
