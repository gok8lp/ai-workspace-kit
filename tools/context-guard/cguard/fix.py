"""`context-guard fix`: move old session cards and topic history to the archive. Deletes nothing."""
import time
from pathlib import Path

from . import check, compact, config, safety

HANDS_OFF = ('Rules', 'Profile', 'Log')  # user-owned notes: report only


class Rollback(Exception):
    pass


def _plans(cfg, comp, today):
    files = {key: (budget, path) for key, budget, path in config.note_files(cfg, comp)}
    fix, warn = cfg['fix'], cfg['limits']['warn_ratio']
    plans = []
    budget, path = files['Sessions']
    if path:
        plans.append((path, compact.sessions(check.read(path), budget, fix['target_ratio'], path.name)))
    budget, path = files['Topics']
    if path:
        plans.append((path, compact.topics(check.read(path), budget, warn, fix['closed_markers'],
                                           int(fix['topics_keep_log_entries']), today, path.name)))
    return plans


def _append(path, chunk, today):
    old = path.read_text(encoding='utf-8') if path.exists() else (
        f'<!-- context-guard archive: text below was moved verbatim from the memory notes -->\n')
    sep = '' if old.endswith('\n') else '\n'
    return old + sep + f'<!-- context-guard: moved on {today} -->\n' + chunk


def _apply(plans, archive, today):
    archive.mkdir(exist_ok=True)
    pending = {}
    for path, plan in plans:
        if not plan.changed:
            continue
        if check.read(path) != plan.source:
            raise Rollback(f'{path.name} changed while fix was running')
        for name, chunk in plan.archive.items():
            target = archive / name
            pending[target] = _append(target, chunk, today) if target not in pending else pending[target] + chunk
    for target, text in pending.items():  # archive first: if we stop here, nothing was removed yet
        safety.atomic_write(target, text)
    for path, plan in plans:
        if plan.changed:
            safety.atomic_write(path, plan.text)


def run(cfg, vault, dry_run=False, project=None):
    today = time.strftime('%Y-%m-%d')
    comp = config.notes_dir(cfg, vault)
    before = check.run(cfg, vault, project)
    report = {'dry_run': dry_run, 'archive_dir': config.archive_dir(cfg, comp).name, 'files': [],
              'manual': [f for f in before['files'] if f['name'] in HANDS_OFF and f['status'] in ('warn', 'over')],
              'backup': None, 'rolled_back': None, 'check_before': before, 'check_after': None}

    if dry_run:
        report['files'] = [_describe(p) for _, p in _plans(cfg, comp, today)]
        return report

    snap = safety.snapshot(comp)
    report['backup'] = str(safety.backup(comp, config.state_dir(), snap))
    try:
        archive = config.archive_dir(cfg, comp)
        report['archive_dir'] = archive.name
        plans = _plans(cfg, comp, today)
        _apply(plans, archive, today)
        report['files'] = [_describe(p) for _, p in plans]
        after = safety.snapshot(comp)
        lost = safety.lost_lines(snap, after)
        if lost:
            raise Rollback(f'{len(lost)} line(s) would be lost')
        report['check_after'] = check.run(cfg, vault, project)
        grew = [f['name'] for a, f in zip(before['files'], report['check_after']['files'])
                if f['name'] in ('Sessions', 'Topics') and f['chars'] > a['chars']]
        if grew:
            raise Rollback('grew after fix: ' + ', '.join(grew))
    except Exception as exc:  # anything unexpected: put every byte back
        safety.restore(comp, snap)
        report['rolled_back'] = str(exc)
    return report


def _describe(plan):
    return {'name': plan.name, 'before': plan.before, 'after': plan.after, 'changed': plan.changed,
            'archive': sorted(plan.archive), 'moved': plan.moved, 'note': plan.note}


def exit_code(report):
    if report['rolled_back']:
        return 3
    if report['dry_run']:
        return 0
    return report['check_after']['exit_code'] if report['check_after'] else report['check_before']['exit_code']


def render(report):
    head = 'context-guard fix --dry-run: nothing is written' if report['dry_run'] else 'context-guard fix'
    out = [head]
    verb = 'would move' if report['dry_run'] else 'moved'
    for f in report['files']:
        if f['changed']:
            what = ', '.join(f'{v} {k.replace("_", " ")}' for k, v in f['moved'].items() if k != 'kept')
            what += f' ({f["moved"]["kept"]} kept)' if 'kept' in f['moved'] else ''
            out.append(f'{f["name"]}: {f["before"]} -> {f["after"]} chars; {verb} {what} '
                       f'to {report["archive_dir"]}/{", ".join(f["archive"])}')
        else:
            out.append(f'{f["name"]}: no change')
        if f['note']:
            out.append(f'  note: {f["note"]}')
    for f in report['manual']:
        out.append(f'{f["name"]}: {f["chars"]}/{f["budget"]} ({f["status"]}) - not touched by fix; shorten it by hand.')
    if report['backup']:
        out.append(f'backup: {report["backup"]}')
    if report['rolled_back']:
        out.append(f'ROLLED BACK: {report["rolled_back"]}. Every file is as it was before.')
    elif report['check_after']:
        out += ['', check.render(report['check_after'])]
    return '\n'.join(out)
