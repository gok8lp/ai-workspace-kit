"""Pure text planning: which Last-Session cards and Threads lines move to the archive.

Nothing here touches the disk. Every function returns the new text plus the exact text
to append to each archive file; the moved text is byte-for-byte what was removed.
"""
import re
from dataclasses import dataclass, field

DATE = re.compile(r'(\d{4}-\d{2}-\d{2})(?:[ T,]+(\d{1,2}:\d{2}))?')
CARD = re.compile(r'^## +(\d{4}-\d{2}-\d{2})')
FIELD = re.compile(r'^[-*]\s+\*\*(?P<key>[^*:(]+?)\s*(?:\([^)]*\))?\s*:?\s*\*\*:?\s*(?P<value>.*)$')
LOG = re.compile(r'^[-*]\s+(?:\*\*)?\d{4}-\d{2}-\d{2}')
STATUS_KEYS = {'durum': 'status', 'status': 'status', 'state': 'status',
               'sonraki adim': 'next', 'next': 'next', 'next step': 'next', 'next steps': 'next'}
CLOSED_SECTION = re.compile(r'\b(closed|kapan\w*|bitti|done|tamamlan\w*|archived?)\b')


@dataclass
class Plan:
    name: str
    before: int
    after: int
    text: str
    archive: dict = field(default_factory=dict)  # archive file name -> text to append
    moved: dict = field(default_factory=dict)    # what moved, as counts
    note: str = ''
    source: str = ''  # the text the plan was made from


    @property
    def changed(self):
        return bool(self.archive)


def fold(text):
    """Case-insensitive match that also treats Turkish I/İ/ı as i."""
    return text.replace('İ', 'i').replace('I', 'i').replace('ı', 'i').casefold()


def _lines(text):
    """Lines with endings, plus a flag per line: True when inside a ``` fence."""
    out, fenced = [], False
    for line in text.splitlines(keepends=True):
        is_fence = line.lstrip().startswith('```')
        out.append((line, fenced and not is_fence))
        if is_fence:
            fenced = not fenced
    return out


def _stamp(line):
    match = DATE.search(line[:80])
    return (match[1], (match[2] or '').zfill(5)) if match else None


def _sections(text, level):
    """Split at headings of exactly `level` '#'s outside fences: (preamble, [section lines])."""
    head = '#' * level + ' '
    pre, sections = [], []
    for line, fenced in _lines(text):
        if not fenced and line.startswith(head):
            sections.append([line])
        elif sections:
            sections[-1].append(line)
        else:
            pre.append(line)
    return ''.join(pre), [''.join(s) for s in sections]


def _with_newline(text):
    return text if text.endswith('\n') else text + '\n'


def last_session(text, budget, target_ratio, name='Last-Session.md'):
    """Keep the newest cards that fit target_ratio*budget (always at least one); move the rest."""
    target = int(budget * target_ratio)
    plan = Plan(name, len(text), len(text), text, source=text)
    if len(text) <= target:
        return plan
    pre, sections = _sections(text, 2)
    cards = [(i, s, CARD.match(s)) for i, s in enumerate(sections)]
    cards = [(i, s, _stamp(s.split('\n', 1)[0])) for i, s, m in cards if m]
    if len(cards) < 2:
        plan.note = 'only one dated card; shorten it by hand'
        return plan
    fixed = len(pre) + sum(len(s) for s in sections) - sum(len(s) for _, s, _ in cards)
    newest_first = sorted(cards, key=lambda c: (c[2], -c[0]), reverse=True)
    keep, used = set(), fixed
    for i, s, _ in newest_first:
        if keep and used + len(s) > target:
            break
        keep.add(i)
        used += len(s)
    move = [(i, s, st) for i, s, st in cards if i not in keep]
    if not move:
        return plan
    remaining = pre + ''.join(s for i, s in enumerate(sections) if i not in {m[0] for m in move})
    for _, s, st in move:  # original order inside each month file
        month = st[0][:7]
        plan.archive.setdefault(f'{name[:-3]}-{month}.md', '')
        plan.archive[f'{name[:-3]}-{month}.md'] += _with_newline(s)
    plan.text, plan.after = remaining, len(remaining)
    plan.moved = {'cards': len(move), 'kept': len(keep)}
    if plan.after > budget:
        plan.note = 'newest card alone is over budget; shorten it by hand'
    return plan


def _entries(lines):
    """Group a thread body into entries: a top-level bullet plus its indented continuation lines."""
    entries = []
    for line, fenced in lines:
        if entries and (fenced or (line[:1] in ' \t' and line.strip())):
            entries[-1].append(line)
        else:
            entries.append([line])
    return entries


def _closed(heading, entries, markers, in_closed_section):
    if in_closed_section:
        return True
    words = '|'.join(re.escape(fold(m)) for m in markers)
    h = fold(heading[4:].strip())
    if re.search(rf'[(\[]\s*({words})\b', h) or re.search(rf'[-—:|]\s*({words})\s*$', h) or h.startswith(('✅', '[x]')):
        return True
    status = [(_stamp(e[0]) or ('', ''), fold(FIELD.match(e[0])['value'])) for e in entries
              if FIELD.match(e[0]) and STATUS_KEYS.get(fold(FIELD.match(e[0])['key']).strip()) == 'status']
    if status:
        value = max(status)[1]
        return bool(re.match(rf'^\W*({words})\b', value))
    return False


def _old_entries(entries, keep_log):
    """Indexes of entries to move: older dated Status/Next lines, and dated log lines beyond keep_log."""
    groups = {}
    for idx, entry in enumerate(entries):
        first = entry[0].lstrip()
        stamp = _stamp(first)
        if not stamp:
            continue
        match = FIELD.match(first)
        kind = STATUS_KEYS.get(fold(match['key']).strip()) if match else None
        if kind is None and LOG.match(first):
            kind = 'log'
        if kind:
            groups.setdefault(kind, []).append((stamp, idx))
    move = set()
    for kind, items in groups.items():
        items.sort(key=lambda t: (t[0], -t[1]), reverse=True)
        if kind == 'log':
            move.update(idx for _, idx in items[keep_log:])
        else:
            newest = items[0][0]
            move.update(idx for stamp, idx in items if stamp < newest)
    return move


def threads(text, budget, warn_ratio, markers, keep_log, today, name='Threads.md'):
    """Archive closed threads whole, and old dated Status/Next/log lines of open threads."""
    plan = Plan(name, len(text), len(text), text, source=text)
    if len(text) <= int(budget * warn_ratio):
        return plan
    out, chunks, closed_n, lines_n = [], [], 0, 0
    section_closed, thread = False, None

    def flush():
        nonlocal closed_n, lines_n
        if thread is None:
            return
        heading, body = thread[0][0], thread[1:]
        entries = _entries(body)
        label = heading.strip().replace('--', '-')
        if _closed(heading, entries, markers, section_closed):
            closed_n += 1
            chunks.append(f'<!-- context-guard: closed thread moved from {name} on {today}: {label} -->\n'
                          + _with_newline(''.join(l for l, _ in thread)))
            return
        move = _old_entries(entries, keep_log)
        out.append(heading)
        moved = []
        for idx, entry in enumerate(entries):
            (moved if idx in move else out).extend(entry)
        if moved:
            lines_n += len(move)
            chunks.append(f'<!-- context-guard: older lines moved from {name} on {today}: {label} -->\n'
                          + _with_newline(''.join(moved)))

    for line, fenced in _lines(text):
        if not fenced and line.startswith('### '):
            flush()
            thread = [(line, fenced)]
        elif not fenced and line.startswith(('## ', '# ')):
            flush()
            thread = None
            section_closed = line.startswith('## ') and bool(CLOSED_SECTION.search(fold(line)))
            out.append(line)
        elif thread is not None:
            thread.append((line, fenced))
        else:
            out.append(line)
    flush()
    if not chunks:
        plan.note = 'no closed threads or older dated lines; rewrite by hand' if len(text) > budget else ''
        return plan
    plan.text = ''.join(out)
    plan.after = len(plan.text)
    plan.archive = {f'{name[:-3]}-{today[:7]}.md': ''.join(chunks)}  # Threads-YYYY-MM.md, month of the move
    plan.moved = {'closed_threads': closed_n, 'old_lines': lines_n}
    if plan.after > budget:
        plan.note = 'still over budget after moving history; rewrite open threads by hand'
    return plan
