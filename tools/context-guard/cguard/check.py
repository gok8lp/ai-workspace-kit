"""Measure the opening context: sizes, budgets, what the opening shows, duplicate instructions."""
import json
import re
import subprocess
import sys

from . import config

SEVERITY = {'ok': 0, 'missing': 0, 'warn': 1, 'over': 2}
STATUS_BY_CODE = {0: 'ok', 1: 'warn', 2: 'over'}


def classify(chars, budget, warn_ratio):
    if budget <= 0:
        return 'ok'
    ratio = chars / budget
    return 'over' if ratio > 1 else 'warn' if ratio > warn_ratio else 'ok'


def read(path):
    return path.read_text(encoding='utf-8', errors='replace')


def _row(cfg, label, chars, budget):
    limits = cfg['limits']
    return {
        'name': label, 'chars': chars, 'budget': budget,
        'percent': round(100 * chars / budget) if budget else 0,
        'tokens': round(chars / limits['chars_per_token']),
        'status': classify(chars, budget, limits['warn_ratio']),
    }


def simulate(sizes, limit):
    """Fill `limit` characters in priority order; the first file that does not fit is cut there."""
    left, rows, cut_at = limit, [], None
    for key, chars in sizes:
        kept = min(chars, left)
        state = 'full' if kept == chars else 'cut' if kept > 0 else 'dropped'
        if state != 'full' and cut_at is None:
            cut_at = key
        rows.append({'name': key, 'chars': chars, 'kept': kept, 'dropped': chars - kept, 'state': state})
        left -= kept
    return {'limit': limit, 'files': rows, 'cut_at': cut_at, 'dropped_chars': sum(r['dropped'] for r in rows)}


def beyin_opening(cfg, vault, timeout=None):
    """(`companion_opening` from `beyin.py doctor --json` (avenoxbeyin), why-not text).

    The opening is None when the vault has no beyin.py, [beyin] use_doctor is false, or doctor
    fails, times out or does not report the opening; the caller then falls back to the estimate.
    The text says why doctor was not used (None when there is no beyin.py or it is switched off).
    """
    opts = cfg.get('beyin') or {}
    script = vault / 'beyin.py'
    if not opts.get('use_doctor', True) or not script.is_file():
        return None, None
    limit = float(opts.get('doctor_timeout', 20))
    try:
        proc = subprocess.run([sys.executable, str(script), '--vault', str(vault), 'doctor', '--json'],
                              capture_output=True, text=True, timeout=min(limit, timeout) if timeout else limit)
        data = json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return None, 'beyin doctor timed out; showing estimate'
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, 'beyin doctor gave no readable JSON; showing estimate'
    opening = data.get('companion_opening') if isinstance(data, dict) else None
    if isinstance(opening, dict) and opening.get('status') == 'context_off':
        return None, 'beyin context is off (doctor: context_off); showing estimate'
    if not isinstance(opening, dict) or not isinstance(opening.get('files'), dict) or not opening['files']:
        # A brand-new vault has no runtime store until the first session, so upstream doctor
        # reports companion_opening {"status": "unavailable", "error": "ValueError"}.
        return None, 'beyin doctor gave no opening measurement (new vault?); showing estimate'
    return opening, None


def _key_by_file(cfg):
    return {n: key for key, spec in cfg['companion']['files'].items() for n in spec['names']}


def view_from_beyin(cfg, opening):
    """Per-file share the real opening gives each note (beyin spreads its budget; it does not cut at one file)."""
    keys, order = _key_by_file(cfg), cfg['companion']['priority']
    rows = []
    for fname, entry in opening['files'].items():
        if not isinstance(entry, dict):
            continue
        chars = int(entry.get('chars') or 0)
        visible = int(entry.get('rendered_chars', entry.get('share', 0)) or 0)
        state = 'omitted' if entry.get('omitted') else 'clipped' if entry.get('clipped') else 'full'
        rows.append({'name': keys.get(fname, fname[:-3] if fname.endswith('.md') else fname), 'file': fname,
                     'chars': chars, 'visible': visible, 'state': state,
                     'hidden': max(0, chars - visible) if state != 'full' else 0})
    rows.sort(key=lambda r: order.index(r['name']) if r['name'] in order else len(order))
    budget = int(opening.get('budget') or 0)
    units = opening.get('client_units')
    return {'source': 'beyin doctor', 'budget': budget, 'rendered_chars': opening.get('rendered_chars'),
            'client_units': units, 'client_unit': opening.get('client_unit') or 'utf-16',
            'units_over': bool(budget and isinstance(units, int) and units > budget),
            'files': rows, 'hidden_chars': sum(r['hidden'] for r in rows)}


def view_from_estimate(sim):
    """The priority-order cut simulation in the same shape, labelled as an estimate."""
    states = {'full': 'full', 'cut': 'clipped', 'dropped': 'omitted'}
    rows = [{'name': r['name'], 'file': None, 'chars': r['chars'], 'visible': r['kept'],
             'state': states[r['state']], 'hidden': r['dropped']} for r in sim['files']]
    return {'source': 'estimated', 'budget': sim['limit'], 'rendered_chars': None, 'client_units': None,
            'client_unit': None, 'units_over': False, 'files': rows, 'hidden_chars': sim['dropped_chars']}


def view_status(view):
    """Hidden text in an identity/handoff note = over; only Journal hidden, or UTF-16 units past the budget = warn."""
    hidden = [r['name'] for r in view['files'] if r['state'] != 'full']
    if any(n != 'Journal' for n in hidden):
        return 'over'
    return 'warn' if hidden or view['units_over'] else 'ok'


_MARK = re.compile(r'^(?:[-*+>]\s+|\d+[.)]\s+|#+\s+|\[[ xX]\]\s+)+')


def normalize(line):
    text = _MARK.sub('', line.strip())
    text = re.sub(r'[*_`]', '', text).casefold()
    return re.sub(r'\s+', ' ', text).strip(' .:;')


def duplicates(named_texts, min_len):
    """Normalized lines that appear in two or more different files."""
    where = {}
    for name, text in named_texts:
        for line in text.splitlines():
            norm = normalize(line)
            if len(norm) >= min_len:
                where.setdefault(norm, {}).setdefault(name, 0)
                where[norm][name] += 1
    out = []
    for norm, files in where.items():
        if len(files) > 1:
            count = sum(files.values())
            out.append({'text': norm, 'files': sorted(files), 'count': count, 'wasted_chars': len(norm) * (count - 1)})
    return sorted(out, key=lambda d: -d['wasted_chars'])


def run(cfg, vault, project=None, doctor_timeout=None):
    limits = cfg['limits']
    comp = config.companion_dir(cfg, vault)
    project = project or vault
    files, sizes = [], []
    for key, budget, path in config.companion_files(cfg, comp):
        if path is None:
            files.append(dict(_row(cfg, key, 0, budget), status='missing', file=None))
            continue
        chars = len(read(path))
        files.append(dict(_row(cfg, key, chars, budget), file=path.name))
        sizes.append((key, chars))
    opening = _row(cfg, 'opening total', sum(c for _, c in sizes), limits['opening_total'])
    beyin, why_estimate = beyin_opening(cfg, vault, doctor_timeout)
    view = view_from_beyin(cfg, beyin) if beyin else view_from_estimate(simulate(sizes, limits['hook_hard_limit']))
    view['why_estimate'] = why_estimate
    shown = {r['name']: r['visible'] for r in view['files']}
    for f in files:
        f['visible'] = shown.get(f['name'])

    instr = [(name, read(path)) for name, path in config.instruction_files(cfg, project)]
    instructions = dict(_row(cfg, 'instructions', sum(len(t) for _, t in instr), cfg['instructions']['total']),
                        files=[{'name': n, 'chars': len(t)} for n, t in instr])
    dups = duplicates(instr, cfg['instructions']['min_duplicate_len'])

    memory = None
    mem_path = config.memory_file(cfg, project)
    if mem_path:
        lines = len(read(mem_path).splitlines())
        memory = {'name': 'MEMORY.md', 'lines': lines, 'max_lines': cfg['memory']['max_lines'],
                  'status': classify(lines, cfg['memory']['max_lines'], limits['warn_ratio'])}

    statuses = [f['status'] for f in files] + [opening['status'], instructions['status']]
    statuses += [memory['status']] if memory else []
    statuses.append(view_status(view))
    code = max(SEVERITY[s] for s in statuses)
    return {
        'vault': str(vault), 'companion_dir': str(comp), 'config': cfg.get('_path'),
        'files': files, 'opening': opening, 'opening_view': view,
        'instructions': instructions, 'duplicates': dups, 'memory': memory,
        'status': STATUS_BY_CODE[code], 'exit_code': code,
    }


def kchars(n):
    return f'{n / 1000:.1f}k'.replace('.0k', 'k')


def render(res, max_dups=8):
    view = res['opening_view']
    out = [f'context-guard check · companion folder: {res["companion_dir"].rsplit("/", 1)[-1]}', '',
           f'{"FILE":<16}{"CHARS":>7}{"BUDGET":>8}{"USE":>6}{"~TOK":>7}{"VISIBLE":>9}  STATUS']

    def line(r, visible=''):
        return (f'{r["name"]:<16}{r["chars"]:>7}{r["budget"]:>8}{r["percent"]:>5}%{r["tokens"]:>7}'
                f'{visible:>9}  {r["status"]}')

    out += [line(r, '' if r.get('visible') is None else str(r['visible'])) for r in res['files']]
    out += ['-' * 61, line(res['opening']), line(res['instructions'])]
    if res['memory']:
        m = res['memory']
        out.append(f'{"MEMORY.md lines":<16}{m["lines"]:>7}{m["max_lines"]:>8}'
                   f'{round(100 * m["lines"] / m["max_lines"]):>5}%{"":>16}  {m["status"]}')
    out.append('')
    hidden = [r for r in view['files'] if r['state'] != 'full']
    if view['source'] == 'beyin doctor':
        units = f', {view["client_units"]} {view["client_unit"]} units' if view['client_units'] is not None else ''
        head = f'opening (beyin doctor, budget {view["budget"]} chars{units}; VISIBLE = what the model sees)'
    else:
        head = (f'opening (estimated: {view["budget"]}-char cut in order '
                + ' > '.join(r['name'] for r in view['files']) + '; VISIBLE is a guess)')
    if view.get('why_estimate'):
        out.append(f'note: {view["why_estimate"]}')
    if not hidden:
        out.append(f'{head}: everything is shown whole.')
    else:
        out.append(f'{head}: {view["hidden_chars"]} chars never reach the model.')
        out += [f'  {r["name"]}: {r["visible"]}/{r["chars"]} shown ({r["state"]})' for r in hidden]
    if view['units_over']:
        out.append(f'  warning: the rendered opening is {view["client_units"]} {view["client_unit"]} units, '
                   f'over its {view["budget"]} budget; the client may cut its tail.')
    if res['instructions']['files']:
        out.append('instruction files: ' + ', '.join(f'{f["name"]} {f["chars"]}' for f in res['instructions']['files']))
    dups = res['duplicates']
    if dups:
        wasted = sum(d['wasted_chars'] for d in dups)
        out.append(f'duplicate instruction lines: {len(dups)} (~{wasted} chars loaded twice)')
        for d in dups[:max_dups]:
            text = d['text'] if len(d['text']) <= 60 else d['text'][:57] + '...'
            out.append(f'  x{d["count"]} {", ".join(d["files"])}: "{text}"')
    out += ['', f'result: {res["status"].upper()} (exit {res["exit_code"]})']
    if res['exit_code']:
        out.append('next: "context-guard fix --dry-run" shows what fix would move; Core/Rules/Journal need a manual edit.')
    return '\n'.join(out)


def summary_line(res):
    """One line for SessionStart: `context: 7.2k/8k ok`."""
    o = res['opening']
    text = f'context: {kchars(o["chars"])}/{kchars(o["budget"])} {res["status"]}'
    bad = [f for f in res['files'] if f['status'] in ('warn', 'over')]
    if bad:
        text += ' (' + ', '.join(f'{f["name"]} {f["percent"]}%' for f in bad) + ')'
    hidden = [r['name'] for r in res['opening_view']['files'] if r['state'] != 'full']
    if hidden:
        text += '; opening clips ' + ', '.join(hidden)
        text += '' if res['opening_view']['source'] == 'beyin doctor' else ' (estimated)'
    if res['exit_code'] == 2:
        text += '; run context-guard fix'
    return text
