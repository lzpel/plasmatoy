"""Load KiCad library symbols, flattening `extends`."""
import copy, os
from sexp import parse, find, first, Sym

SYMDIR = os.path.expanduser('~/bin/out/kicad-10.0.8-portable/share/kicad/symbols')
_cache = {}

def _lib(lib, extra=None):
    if lib not in _cache:
        path = (extra or {}).get(lib) or os.path.join(SYMDIR, lib + '.kicad_sym')
        t = parse(open(path, encoding='utf-8').read())
        _cache[lib] = {s[1]: s for s in find(t, 'symbol')}
    return _cache[lib]

def load(libid, extra=None):
    """Return a flattened (symbol "lib:name" ...) node ready for lib_symbols."""
    lib, name = libid.split(':')
    d = _lib(lib, extra)
    s = copy.deepcopy(d[name])
    ext = first(s, 'extends')
    if ext:
        base = copy.deepcopy(d[ext[1]])
        props = {p[1]: p for p in find(s, 'property')}
        out = []
        for i in base[2:]:
            if isinstance(i, list) and i[0] == 'property':
                out.append(props.pop(i[1], i))
            elif isinstance(i, list) and i[0] == 'symbol':
                i[1] = name + i[1][len(ext[1]):]
                out.append(i)
            else:
                out.append(i)
        idx = max(k for k, i in enumerate(out) if isinstance(i, list) and i[0] == 'property') + 1
        out[idx:idx] = list(props.values())
        s = [Sym('symbol'), name] + out
    s[1] = libid
    return s

def pins(sym):
    """{number: (x, y, angle, length, name, type)} over all units (lib coords, y up)."""
    r = {}
    for u in find(sym, 'symbol'):
        unit = int(u[1].rsplit('_', 2)[-2])
        for p in find(u, 'pin'):
            at = first(p, 'at')
            num = first(p, 'number')[1]
            r[num] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0,
                      float(first(p, 'length')[1]), first(p, 'name')[1], str(p[1]), unit)
    return r
