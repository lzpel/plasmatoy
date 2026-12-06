"""Tiny KiCad schematic writer with real wires.

Coordinates in the API are in grid units (1 u = 2.54 mm).
"""
import re
import uuid as _uuid
from sexp import S, Sym, dump
from symlib import load, pins as lib_pins

U = 2.54
PROJECT = 'board'
NS = _uuid.UUID('6f1f2a52-7d0e-4c55-9d5c-20261206bb01')
DATE, REV = '2026-12-07', '1.1'
EXTRA_LIBS = {}


def inst_ref(ref, idx):
    m = re.match(r'([A-Z]+)(\d+)$', ref)
    return m.group(1) + str(idx * 100 + int(m.group(2)))


def uid(*key):
    return str(_uuid.uuid5(NS, '/'.join(str(k) for k in key)))


def mm(v):
    return round(v * U, 4)


def key(p):
    return (round(p[0] * 100), round(p[1] * 100))


def _tw(text):
    """Rough text width in u for 1.27 mm font."""
    return sum(0.85 if ord(c) > 255 else 0.42 for c in text)


def _font(size=1.27, justify=None, hide=False):
    e = S('effects', S('font', S('size', size, size)))
    if justify:
        e.append(S('justify', *[Sym(j) for j in justify.split()]))
    if hide:
        e.append(S('hide', Sym('yes')))
    return e


class Part:
    def __init__(self, sheet, libid, ref, value, x, y, rot, mirror, fp, dnp, rp, vp, bom, unit=1):
        self.sheet, self.libid, self.ref, self.value = sheet, libid, ref, value
        self.x, self.y, self.rot, self.mirror = x, y, rot, mirror
        self.fp, self.dnp, self.rp, self.vp, self.bom = fp, dnp, rp, vp, bom
        self.unit = unit
        self.lcsc = ''
        allp = lib_pins(sheet.libsym(libid))
        multi = len({v[6] for v in allp.values() if v[6]}) > 1
        self.lp = {n: v for n, v in allp.items() if not multi or v[6] in (0, unit)}

    def _tf(self, px, py):
        dx, dy = px / U, -py / U
        if self.mirror == 'y':
            dx = -dx
        elif self.mirror == 'x':
            dy = -dy
        r = self.rot % 360
        if r == 90:
            dx, dy = dy, -dx
        elif r == 180:
            dx, dy = -dx, -dy
        elif r == 270:
            dx, dy = -dy, dx
        return dx, dy

    def off(self, num):
        p = self.lp[str(num)]
        return self._tf(p[0], p[1])

    def p(self, num):
        dx, dy = self.off(num)
        return (round(self.x + dx, 3), round(self.y + dy, 3))

    __getitem__ = p


class Sheet:
    def __init__(self, name, file, paper='A4', title='', comments=()):
        self.name, self.file, self.paper = name, file, paper
        self.title, self.comments = title, comments
        self.uuid = uid('sheet', file)
        self.parts, self.wires, self.ncs, self.labels = [], [], [], []
        self.texts, self.gfx, self.subsheets, self.pwrs = [], [], [], []
        self._libs = {}
        self._npwr = 0

    # ---- library
    def libsym(self, libid):
        if libid not in self._libs:
            self._libs[libid] = load(libid, EXTRA_LIBS)
        return self._libs[libid]

    # ---- placement
    def sym(self, libid, ref, value, at=None, rot=0, mirror=None, fp='', pin=None,
            dnp=False, rp=None, vp=None, bom=True, unit=1):
        part = Part(self, libid, ref, value, 0, 0, rot, mirror, fp, dnp, rp, vp, bom, unit)
        if pin is not None:
            num, pt = pin
            dx, dy = part.off(num)
            part.x, part.y = round(pt[0] - dx, 3), round(pt[1] - dy, 3)
        else:
            part.x, part.y = at
        self.parts.append(part)
        return part

    def pwr(self, kind, at, value=None, rot=0, vp=None):
        """Power symbol with its pin at `at`. kind: GND, +5V, +9V, +3V3, PWR_FLAG"""
        self._npwr += 1
        prefix = '#FLG' if kind == 'PWR_FLAG' else '#PWR'
        part = Part(self, 'power:' + kind, prefix + '?', value or kind, at[0], at[1],
                    rot, None, '', False, None, vp, False)
        part.is_pwr = True
        self.pwrs.append(part)
        return part

    def gnd(self, at, rot=0):
        return self.pwr('GND', at, self.gnd_name, rot)

    def wire(self, *pts):
        pts = [tuple(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if key(a) == key(b):
                continue
            assert abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6, ('diagonal wire', self.name, a, b)
            self.wires.append((a, b))

    def nc(self, *pts):
        self.ncs.extend(tuple(p) for p in pts)

    def label(self, name, at, rot=0):
        self.labels.append((name, tuple(at), rot))

    def text(self, s, at, size=1.27):
        self.texts.append((s, tuple(at), size))

    def line(self, *pts, dash=True):
        self.gfx.append(([tuple(p) for p in pts], dash))

    def shift(self, dx, dy):
        """Move everything placed so far."""
        for p in self.parts + self.pwrs:
            p.x, p.y = round(p.x + dx, 3), round(p.y + dy, 3)
        mv = lambda q: (round(q[0] + dx, 3), round(q[1] + dy, 3))
        self.wires = [(mv(a), mv(b)) for a, b in self.wires]
        self.ncs = [mv(p) for p in self.ncs]
        self.labels = [(n, mv(a), r) for n, a, r in self.labels]
        self.texts = [(t, mv(a), z) for t, a, z in self.texts]
        self.gfx = [([mv(p) for p in pts], d) for pts, d in self.gfx]

    # ---- wire normalisation: split at connection points, add junctions
    def _normalise(self):
        nodes = {}
        for p in self.parts + self.pwrs:
            for num in p.lp:
                nodes.setdefault(key(p.p(num)), 0)
        for a, b in self.wires:
            nodes.setdefault(key(a), 0)
            nodes.setdefault(key(b), 0)
        for _, at, _ in self.labels:
            nodes.setdefault(key(at), 0)
        segs = []
        for a, b in self.wires:
            ka, kb = key(a), key(b)
            cuts = [ka, kb]
            for n in nodes:
                if n in (ka, kb):
                    continue
                if ka[0] == kb[0] == n[0] and min(ka[1], kb[1]) < n[1] < max(ka[1], kb[1]):
                    cuts.append(n)
                elif ka[1] == kb[1] == n[1] and min(ka[0], kb[0]) < n[0] < max(ka[0], kb[0]):
                    cuts.append(n)
            cuts.sort()
            for c, d in zip(cuts, cuts[1:]):
                segs.append((c, d))
        segs = sorted(set(segs))
        count = {}
        for c, d in segs:
            count[c] = count.get(c, 0) + 1
            count[d] = count.get(d, 0) + 1
        pinpts = {}
        for p in self.parts + self.pwrs:
            seen = set()
            for num in p.lp:
                k = key(p.p(num))
                if k not in seen:      # stacked pins count once
                    seen.add(k)
                    pinpts[k] = pinpts.get(k, 0) + 1
        junc = [k for k, c in count.items() if c + pinpts.get(k, 0) >= 3]
        return segs, junc

    # ---- output
    def _prop(self, name, value, x, y, ang=0, hide=False, justify=None):
        p = S('property', name, value, S('at', mm(x), mm(y), ang))
        p.append(_font(hide=hide, justify=justify))
        return p

    def _fields(self, part):
        """Default reference/value positions (u, absolute)."""
        nums = list(part.lp)
        two = len(nums) == 2 and not getattr(part, 'is_pwr', False)
        ang = 90 if part.rot % 180 == 90 else 0
        if getattr(part, 'is_pwr', False):
            r = part.rot % 360
            w = _tw(part.value)
            if part.libid.endswith(':GND'):
                d = {0: (0, 1.9), 90: (1.6 + w / 2, 0), 180: (0, -1.9), 270: (-1.6 - w / 2, 0)}[r]
            else:
                d = {0: (0, -1.6), 90: (-1.6 - w / 2, 0), 180: (0, 1.6), 270: (1.6 + w / 2, 0)}[r]
            if part.vp:
                d = part.vp
            return (part.x, part.y, 0, True), (part.x + d[0], part.y + d[1], ang, part.libid.endswith(':GND'))
        if two:
            a, b = part.off(nums[0]), part.off(nums[1])
            vertical = abs(a[0] - b[0]) < 1e-6
            if vertical:
                rp = (1.0 + _tw(part.ref) / 2, -0.55)
                vp = (1.0 + _tw(part.value) / 2, 0.55)
            else:
                rp, vp = (0, -1.25), (0, 1.25)
        else:
            xs, ys = [], []
            for num, (px, py, pa, pl, *_r) in part.lp.items():
                import math
                ex = px + pl * math.cos(math.radians(pa))
                ey = py + pl * math.sin(math.radians(pa))
                dx, dy = part._tf(ex, ey)
                xs.append(dx)
                ys.append(dy)
            rp = (min(xs) + _tw(part.ref) / 2, min(ys) - 0.6)
            vp = (min(xs) + _tw(part.value) / 2, max(ys) + 0.6)
        if part.rp:
            rp = part.rp
        if part.vp:
            vp = part.vp
        return (part.x + rp[0], part.y + rp[1], ang, False), (part.x + vp[0], part.y + vp[1], ang, False)

    def _symbol(self, part, paths):
        s = S('symbol', S('lib_id', part.libid), S('at', mm(part.x), mm(part.y), part.rot))
        if part.mirror:
            s.append(S('mirror', Sym(part.mirror)))
        s += [S('unit', part.unit), S('exclude_from_sim', Sym('no')),
              S('in_bom', Sym('yes' if part.bom else 'no')), S('on_board', Sym('yes')),
              S('dnp', Sym('yes' if part.dnp else 'no')),
              S('uuid', self.symbol_uuid(part))]
        (rx, ry, ra, rh), (vx, vy, va, vh) = self._fields(part)
        s.append(self._prop('Reference', paths[0][1], rx, ry, ra, hide=rh))
        s.append(self._prop('Value', part.value, vx, vy, va, hide=vh))
        s.append(self._prop('Footprint', part.fp, part.x, part.y, 0, hide=True))
        s.append(self._prop('Datasheet', '', part.x, part.y, 0, hide=True))
        s.append(self._prop('Description', '', part.x, part.y, 0, hide=True))
        if part.lcsc:
            s.append(self._prop('LCSC', part.lcsc, part.x, part.y, 0, hide=True))
        for num in part.lp:
            s.append(S('pin', num, S('uuid', uid(self.file, 'pin', part.ref, num))))
        inst = S('project', PROJECT)
        for path, ref in paths:
            inst.append(S('path', path, S('reference', ref), S('unit', part.unit)))
        s.append(S('instances', inst))
        return s

    def build(self, instances, root_uuid, page=None):
        """instances: list of (sheet_path, ref_fn) ; ref_fn maps template ref -> instance ref"""
        doc = S('kicad_sch', S('version', 20260306), S('generator', 'eeschema'),
                S('generator_version', '10.0'), S('uuid', self.uuid), S('paper', self.paper))
        tb = S('title_block', S('title', self.title), S('date', DATE), S('rev', REV))
        for i, c in enumerate(self.comments):
            tb.append(S('comment', i + 1, c))
        doc.append(tb)
        # number power symbols
        for i, p in enumerate(self.pwrs):
            p.ref = ('#FLG%02d' if p.libid.endswith('PWR_FLAG') else '#PWR%02d') % (i + 1)
        libs = S('lib_symbols')
        for part in self.parts + self.pwrs:
            self.libsym(part.libid)
        for lid in sorted(self._libs):
            libs.append(self._libs[lid])
        doc.append(libs)
        segs, junc = self._normalise()
        for k in sorted(junc):
            doc.append(S('junction', S('at', round(k[0] * U / 100, 4), round(k[1] * U / 100, 4)),
                         S('diameter', 0), S('color', 0, 0, 0, 0), S('uuid', uid(self.file, 'j', k))))
        for p in self.ncs:
            doc.append(S('no_connect', S('at', mm(p[0]), mm(p[1])), S('uuid', uid(self.file, 'nc', key(p)))))
        for c, d in segs:
            doc.append(S('wire', S('pts', S('xy', round(c[0] * U / 100, 4), round(c[1] * U / 100, 4)),
                                   S('xy', round(d[0] * U / 100, 4), round(d[1] * U / 100, 4))),
                         S('stroke', S('width', 0), S('type', Sym('default'))),
                         S('uuid', uid(self.file, 'w', c, d))))
        for pts, dash in self.gfx:
            doc.append(S('polyline', S('pts', *[S('xy', mm(x), mm(y)) for x, y in pts]),
                         S('stroke', S('width', 0.3 if not dash else 0.2), S('type', Sym('dash' if dash else 'solid'))),
                         S('fill', S('type', Sym('none'))), S('uuid', uid(self.file, 'g', str(pts)))))
        for s, at, size in self.texts:
            doc.append(S('text', s, S('exclude_from_sim', Sym('no')), S('at', mm(at[0]), mm(at[1]), 0),
                         _font(size, 'left'), S('uuid', uid(self.file, 't', s, at))))
        for name, at, rot in self.labels:
            doc.append(S('label', name, S('at', mm(at[0]), mm(at[1]), rot),
                         _font(justify='left bottom'), S('uuid', uid(self.file, 'l', name, at))))
        for part in self.parts + self.pwrs:
            paths = []
            for spath, idx in instances:
                if getattr(part, 'is_pwr', False):
                    ref = part.ref[:4] + str(idx) + part.ref[4:]
                else:
                    ref = inst_ref(part.ref, idx)
                paths.append((spath, ref))
            doc.append(self._symbol(part, paths))
        for sh in self.subsheets:
            doc.append(sh)
        if page is not None:
            doc.append(S('sheet_instances', S('path', '/', S('page', page))))
        doc.append(S('embedded_fonts', Sym('no')))
        return doc

    def symbol_uuid(self, part):
        return uid(self.file, 'sym', part.ref) if part.unit == 1 else uid(self.file, 'sym', part.ref, part.unit)

    def add_sheet(self, name, file, sheet_uuid, at, size, page, root_uuid):
        x, y = at
        w, h = size
        s = S('sheet', S('at', mm(x), mm(y)), S('size', mm(w), mm(h)),
              S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')),
              S('dnp', Sym('no')),
              S('stroke', S('width', 0.25), S('type', Sym('solid'))),
              S('fill', S('color', 255, 255, 194, 1.0)),
              S('uuid', sheet_uuid),
              S('property', 'Sheetname', name, S('at', mm(x), mm(y - 0.3), 0), _font(1.5, 'left bottom')),
              S('property', 'Sheetfile', file, S('at', mm(x), mm(y + h + 0.3), 0), _font(1.0, 'left top')),
              S('instances', S('project', PROJECT, S('path', '/' + root_uuid, S('page', page)))))
        self.subsheets.append(s)


def write(path, doc):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(dump(doc) + '\n')
