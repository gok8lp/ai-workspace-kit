"""Tiny TOML reader for Python 3.10, which has no tomllib.

Covers what budgets.toml uses: [tables] (dotted), key = value with strings, integers,
floats, booleans and one-line arrays of those, and # comments.
"""
import re

_KEY = re.compile(r'^([A-Za-z0-9_.-]+)\s*=\s*(.+)$')


def _strip_comment(line):
    out, quote = [], None
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
        elif ch in '"\'':
            quote = ch
            out.append(ch)
        elif ch == '#':
            break
        else:
            out.append(ch)
    return ''.join(out).strip()


def _split_array(body):
    items, cur, quote = [], [], None
    for ch in body:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in '"\'':
            quote = ch
            cur.append(ch)
        elif ch == ',':
            items.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    last = ''.join(cur).strip()
    if last:
        items.append(last)
    return [i for i in items if i]


def _value(text):
    text = text.strip()
    if text.startswith('[') and text.endswith(']'):
        return [_value(i) for i in _split_array(text[1:-1])]
    if len(text) >= 2 and text[0] == text[-1] and text[0] in '"\'':
        body = text[1:-1]
        return body.replace('\\"', '"').replace('\\\\', '\\') if text[0] == '"' else body
    if text in ('true', 'false'):
        return text == 'true'
    try:
        return int(text.replace('_', ''))
    except ValueError:
        return float(text.replace('_', ''))


def loads(text):
    data = {}
    table = data
    for number, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        if line.startswith('[') and line.endswith(']'):
            table = data
            for part in line[1:-1].strip().split('.'):
                table = table.setdefault(part.strip(), {})
            continue
        match = _KEY.match(line)
        if not match:
            raise ValueError(f'budgets.toml line {number}: cannot read {raw!r}')
        try:
            table[match[1]] = _value(match[2])
        except ValueError as exc:
            raise ValueError(f'budgets.toml line {number}: bad value {match[2]!r}') from exc
    return data
