"""Minimal S-expression reader/writer for KiCad files."""
import re

BS = chr(92)
QT = chr(34)


class Sym(str):
    """Bare (unquoted) atom."""


_TOK = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def _unesc(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == BS and i + 1 < len(s):
            n = s[i + 1]
            out.append('\n' if n == 'n' else n)
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def _esc(s):
    return s.replace(BS, BS + BS).replace(QT, BS + QT).replace('\n', BS + 'n')


def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOK.match(text, pos)
        if not m:
            break
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            x = stack.pop()
            stack[-1].append(x)
        elif m.group(3) is not None:
            stack[-1].append(_unesc(m.group(3)))
        else:
            stack[-1].append(Sym(m.group(4)))
    return stack[0][0]


def _atom(a):
    if isinstance(a, Sym):
        return str(a)
    if isinstance(a, str):
        return QT + _esc(a) + QT
    if isinstance(a, float):
        s = ('%.4f' % a).rstrip('0').rstrip('.')
        return '0' if s in ('-0', '') else s
    return str(a)


def dump(x, ind=0):
    if not isinstance(x, list):
        return _atom(x)
    if all(not isinstance(i, list) for i in x):
        return '(' + ' '.join(_atom(i) for i in x) + ')'
    pad = '\t' * (ind + 1)
    out = '(' + _atom(x[0])
    for i in x[1:]:
        if isinstance(i, list):
            out += '\n' + pad + dump(i, ind + 1)
        else:
            out += ' ' + _atom(i)
    return out + '\n' + '\t' * ind + ')'


def S(*a):
    return [Sym(a[0])] + list(a[1:])


def find(x, name):
    return [i for i in x[1:] if isinstance(i, list) and i and i[0] == name]


def first(x, name):
    r = find(x, name)
    return r[0] if r else None
