"""Measure the opening context: sizes, budgets, what the opening shows, duplicate instructions."""
import re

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


def view_from_estimate(sim):
    """The priority-order cut simulation in the same shape, labelled as an estimate."""
    states = {'full': 'full', 'cut': 'clipped', 'dropped': 'omitted'}
    rows = [{'name': r['name'], 'file': None, 'chars': r['chars'], 'visible': r['kept'],
             'state': states[r['state']], 'hidden': r['dropped']} for r in sim['files']]
    return {'source': 'estimated', 'budget': sim['limit'], 'files': rows, 'hidden_chars': sim['dropped_chars']}


def view_status(view):
    """Hidden text in an identity/handoff note = over; only Log hidden = warn."""
    hidden = [r['name'] for r in view['files'] if r['state'] != 'full']
    if any(n != 'Log' for n in hidden):
        return 'over'
    return 'warn' if hidden else 'ok'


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


def run(cfg, vault, project=None):
    limits = cfg['limits']
    comp = config.notes_dir(cfg, vault)
    project = project or vault
    files, sizes = [], []
    for key, budget, path in config.note_files(cfg, comp):
        if path is None:
            files.append(dict(_row(cfg, key, 0, budget), status='missing', file=None))
            continue
        chars = len(read(path))
        files.append(dict(_row(cfg, key, chars, budget), file=path.name))
        sizes.append((key, chars))
    opening = _row(cfg, 'opening total', sum(c for _, c in sizes), limits['opening_total'])
    view = view_from_estimate(simulate(sizes, limits['hook_hard_limit']))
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
        'vault': str(vault), 'notes_dir': str(comp), 'config': cfg.get('_path'),
        'files': files, 'opening': opening, 'opening_view': view,
        'instructions': instructions, 'duplicates': dups, 'memory': memory,
        'status': STATUS_BY_CODE[code], 'exit_code': code,
    }


def kchars(n):
    return f'{n / 1000:.1f}k'.replace('.0k', 'k')


def render(res, max_dups=8):
    view = res['opening_view']
    out = [f'context-guard check · notes folder: {res["notes_dir"].rsplit("/", 1)[-1]}', '',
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
    head = (f'opening (estimated: {view["budget"]}-char cut in order '
            + ' > '.join(r['name'] for r in view['files']) + '; VISIBLE is a guess)')
    if not hidden:
        out.append(f'{head}: everything is shown whole.')
    else:
        out.append(f'{head}: {view["hidden_chars"]} chars never reach the model.')
        out += [f'  {r["name"]}: {r["visible"]}/{r["chars"]} shown ({r["state"]})' for r in hidden]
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
        out.append('next: "context-guard fix --dry-run" shows what fix would move; Profile/Rules/Log need a manual edit.')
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
        text += ' (estimated)'
    if res['exit_code'] == 2:
        text += '; run context-guard fix'
    return text
