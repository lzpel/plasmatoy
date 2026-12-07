"""Small grid maze router for the plasmatoy panel (2 layers, orthogonal tracks).

Not a general tool: it knows this board is five rectangles and that every part sits at a
multiple of 90 degrees. Obstacles are inflated per track class so that any cell the search
may enter is already clear of every other net.

  narrow  0.25 mm track, 0.2 mm clearance   (signals, GND)
  wide    0.80 mm track                     (Power class; necks down to narrow next to its own pads)
  hv      0.40 mm track, 2.5 mm clearance   (HV class, routed first, top layer only)
"""
import heapq
import math

import numpy as np
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

G = 0.25                 # grid pitch (mm)
PAD = 16                 # border cells around the panel
CL, EDGE_CL, HOLE_CL = 0.2, 0.3, 0.25
EPS = 0.02               # safety added to every inflation
H_N, H_W, H_HV = 0.125, 0.4, 0.2
VIA_R, VIA_DRILL = 0.3, 0.3
STEP, TURN, VIA_COST = 10, 6, 220
SEARCH_LIMIT = 900000
TIGHT = 1.5               # a Power net stays narrow this close to its own fine-pitch pads
NECK = 2.0               # a Power net may be narrow within this distance of its own pads


class Router:
    def __init__(self, board, ox, oy, rects, classes, skip=lambda name: False, light=()):
        self.b, self.ox, self.oy = board, ox, oy
        w = max(r[2] for r in rects)
        h = max(r[3] for r in rects)
        self.nx = int(round(w / G)) + 1 + 2 * PAD
        self.ny = int(round(h / G)) + 1 + 2 * PAD
        self.plane = self.nx * self.ny
        self.classes, self.skip = classes, skip
        self.light = set(light)        # 'REF.PAD' on Power nets that only draw mA: leaf branches with a narrow track
        shape = (2, self.ny, self.nx)
        self.m = {k: np.full(shape, -1, dtype=np.int32) for k in 'nwh'}
        self.hk = {'n': H_N, 'w': H_W, 'h': H_HV}
        xs = (np.arange(self.nx) - PAD) * G
        ys = (np.arange(self.ny) - PAD) * G
        self.X, self.Y = np.meshgrid(xs, ys)
        for k in 'nwh':
            d = self.hk[k] + EDGE_CL + EPS
            for x1, y1, x2, y2 in rects:
                ok = (self.X >= x1 + d - 1e-9) & (self.X <= x2 - d + 1e-9) & (self.Y >= y1 + d - 1e-9) & (self.Y <= y2 - d + 1e-9)
                self.m[k][:, ok] = 0
        self.netid, self.netname = {}, {}
        self.pads = {}            # net -> list of pad dicts
        self.padcell = np.zeros(shape, dtype=bool)
        self._collect()
        self.flat = {k: self.m[k].reshape(-1).tolist() for k in 'nwh'}
        self.padflat = self.padcell.reshape(-1).tolist()
        self._disc = {}
        self.tracks, self.vias = [], []
        self.novia = set()        # layer-0 cells too close to an existing via for another drill
        self.cells = {}           # net -> set of flat indexes carrying copper

    # ------------------------------------------------------------ geometry helpers
    def ij(self, x, y):
        return int(round(x / G)) + PAD, int(round(y / G)) + PAD

    def idx(self, l, i, j):
        return (l * self.ny + j) * self.nx + i

    def xy(self, idx):
        r = idx % self.plane
        return (r % self.nx - PAD) * G, (r // self.nx - PAD) * G, idx // self.plane

    def _stamp_np(self, k, layers, cx, cy, hx, hy, r, net):
        dx = np.maximum(np.abs(self.X - cx) - hx, 0)
        dy = np.maximum(np.abs(self.Y - cy) - hy, 0)
        mask = dx * dx + dy * dy <= r * r + 1e-9
        for l in layers:
            a = self.m[k][l]
            if net < 0:
                a[mask] = -1
            else:
                a[mask & (a != 0) & (a != net)] = -1
                a[mask & (a == 0)] = net

    def _collect(self):
        nid = 0
        for fp in self.b.GetFootprints():
            for z in fp.Zones():
                if not z.GetIsRuleArea():
                    continue
                bb = z.GetBoundingBox()
                cx = ToMM(bb.GetCenter().x) - self.ox
                cy = ToMM(bb.GetCenter().y) - self.oy
                hx, hy = ToMM(bb.GetWidth()) / 2, ToMM(bb.GetHeight()) / 2
                layers = [l for l, kl in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if z.IsOnLayer(kl)]
                for k in 'nwh':
                    self._stamp_np(k, layers, cx, cy, hx, hy, self.hk[k] + VIA_R + EPS, -1)
            local = fp.GetLocalClearance()
            local = ToMM(local) if local else None
            for p in fp.Pads():
                layers = [l for l, kl in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if p.IsOnLayer(kl)]
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:      # some footprints list only the mask layers for a hole
                    layers = [0, 1]
                if not layers:
                    continue
                bb = p.GetBoundingBox()
                cx = ToMM(bb.GetCenter().x) - self.ox
                cy = ToMM(bb.GetCenter().y) - self.oy
                hx, hy = ToMM(bb.GetWidth()) / 2, ToMM(bb.GetHeight()) / 2
                name = p.GetNetname()
                npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                if name and not npth:
                    if name not in self.netid:
                        nid += 1
                        self.netid[name] = nid
                        self.netname[nid] = name
                    net = self.netid[name]
                else:
                    net = -1
                cl = HOLE_CL if npth else (local if local is not None else CL)
                is_hv = self.classes.get(name) == 'HV'
                round_ = p.GetShape(pcbnew.F_Cu) in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL)
                for k in 'nwh':
                    if k == 'h':
                        c = cl if is_hv else 2.5      # an HV track keeps 2.5 mm from everything else
                    else:
                        c = 2.5 if is_hv else cl      # everything else keeps 2.5 mm from HV pads
                    self._stamp_np(k, layers, cx, cy, hx, hy, self.hk[k] + c + EPS, net)
                inside = (np.abs(self.X - cx) <= hx + 1e-9) & (np.abs(self.Y - cy) <= hy + 1e-9)
                for l in layers:
                    self.padcell[l][inside] = True
                if net > 0:
                    rect = p.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_RECT
                    s = min(0.08, min(hx, hy) - 0.01) if rect else 0.45 * min(hx, hy)
                    self.pads.setdefault(net, []).append(dict(
                        ref=fp.GetReference(), num=p.GetNumber(), cx=cx, cy=cy, hx=hx - s, hy=hy - s, layers=layers))

    def disc(self, r):
        key = round(r, 4)
        if key not in self._disc:
            n = int(r / G) + 1
            self._disc[key] = [dj * self.nx + di for dj in range(-n, n + 1) for di in range(-n, n + 1)
                               if (di * G) ** 2 + (dj * G) ** 2 <= r * r + 1e-9]
        return self._disc[key]

    def stamp(self, net, idx, hw, cl):
        for k in 'nw':
            f = self.flat[k]
            for off in self.disc(hw + cl + self.hk[k] + EPS):
                q = idx + off
                v = f[q]
                if v == 0:
                    f[q] = net
                elif v != net:
                    f[q] = -1

    def access(self, net, pad, k):
        f = self.flat[k]
        out = []
        i0, j0 = self.ij(pad['cx'] - pad['hx'], pad['cy'] - pad['hy'])
        i1, j1 = self.ij(pad['cx'] + pad['hx'], pad['cy'] + pad['hy'])
        for l in pad['layers']:
            for j in range(j0 - 1, j1 + 2):
                for i in range(i0 - 1, i1 + 2):
                    x, y = (i - PAD) * G, (j - PAD) * G
                    if abs(x - pad['cx']) <= pad['hx'] + 1e-6 and abs(y - pad['cy']) <= pad['hy'] + 1e-6:
                        q = self.idx(l, i, j)
                        if f[q] in (0, net):
                            out.append(q)
        return out

    # ------------------------------------------------------------ search
    def search(self, net, cls, sources, targets, goal_pts, neck):
        fn, fw, fh = self.flat['n'], self.flat['w'], self.flat['h']
        nx, plane, padflat, novia = self.nx, self.plane, self.padflat, self.novia
        offs = (1, -1, nx, -nx)
        gp = [(int(round(x / G)) + PAD, int(round(y / G)) + PAD) for x, y in goal_pts]

        def hfun(q):
            r = q % plane
            i, j = r % nx, r // nx
            return STEP * min(abs(i - a) + abs(j - b) for a, b in gp)

        if cls == 'HV':
            ok = lambda q: fh[q] == 0 or fh[q] == net
        elif cls == 'Power':
            ok = lambda q: (fw[q] == 0 or fw[q] == net) or ((fn[q] == 0 or fn[q] == net) and q in neck)
        else:
            ok = lambda q: fn[q] == 0 or fn[q] == net
        best, parent, heap = {}, {}, []
        for q in sources:
            s = q * 5 + 4
            best[s] = 0
            heapq.heappush(heap, (hfun(q), 0, s))
        limit = SEARCH_LIMIT
        while heap and limit:
            limit -= 1
            f, g, s = heapq.heappop(heap)
            if best.get(s, 1 << 60) < g:
                continue
            q, d = divmod(s, 5)
            if q in targets:
                path = [q]
                while s in parent:
                    s = parent[s]
                    path.append(s // 5)
                return path[::-1]
            for nd, off in enumerate(offs):
                nq = q + off
                if not ok(nq):
                    continue
                ng = g + STEP + (TURN if d != nd and d != 4 else 0)
                ns = nq * 5 + nd
                if ng < best.get(ns, 1 << 60):
                    best[ns] = ng
                    parent[ns] = s
                    heapq.heappush(heap, (ng + hfun(nq), ng, ns))
            if cls != 'HV':
                nq = q + plane if q < plane else q - plane
                lo = q if q < plane else nq
                if not padflat[lo] and not padflat[lo + plane] and lo not in novia and \
                        fw[lo] in (0, net) and fw[lo + plane] in (0, net):
                    ng = g + VIA_COST
                    ns = nq * 5 + 4
                    if ng < best.get(ns, 1 << 60):
                        best[ns] = ng
                        parent[ns] = s
                        heapq.heappush(heap, (ng + hfun(nq), ng, ns))
        return None

    def commit(self, net, cls, path, tight=()):
        fw = self.flat['w']
        cl = 2.5 if cls == 'HV' else CL
        wide = lambda q: cls == 'Power' and fw[q] in (0, net) and q not in tight
        hw = [H_HV if cls == 'HV' else (H_W if wide(q) else H_N) for q in path]
        plane = self.plane
        # segments
        start = 0
        for n in range(1, len(path) + 1):
            if n < len(path):
                a, b = path[n - 1], path[n]
                if abs(a - b) == plane:                 # via between n-1 and n
                    self._emit(net, path[start:n], hw[start:n])
                    lo = min(a, b)
                    x, y, _ = self.xy(lo)
                    self.vias.append((net, x, y))
                    self._mark_via(lo)
                    start = n
            else:
                self._emit(net, path[start:n], hw[start:n])
        for q, h in zip(path, hw):
            self.stamp(net, q, h, cl)
        for a, b in zip(path, path[1:]):
            if abs(a - b) == plane:
                lo = min(a, b)
                self.stamp(net, lo, VIA_R, CL)
                self.stamp(net, lo + plane, VIA_R, CL)

    def _emit(self, net, cells, hw):
        if len(cells) < 2:
            return
        pts = [self.xy(q) for q in cells]
        layer = pts[0][2]
        s = 0
        for n in range(1, len(cells)):
            w = min(hw[n - 1], hw[n])
            last = n == len(cells) - 1
            if not last:
                w2 = min(hw[n], hw[n + 1])
                d1 = (pts[n][0] - pts[n - 1][0], pts[n][1] - pts[n - 1][1])
                d2 = (pts[n + 1][0] - pts[n][0], pts[n + 1][1] - pts[n][1])
                same = abs(d1[0] - d2[0]) < 1e-9 and abs(d1[1] - d2[1]) < 1e-9 and w2 == w
            if last or not same:
                self.tracks.append((net, layer, pts[s][0], pts[s][1], pts[n][0], pts[n][1], 2 * w))
                s = n

    # ------------------------------------------------------------ all nets
    def run(self, first=(), last=lambda name: False, seed=0):
        """Route connection by connection (MST edges of every net), shortest first.

        `first`: connections (net name, pad a, pad b) that failed last time; they go right after HV.
        Returns the list of connections that could not be routed.
        """
        import random
        rnd = random.Random(seed)
        conns = []
        state = {}
        for net, pads in self.pads.items():
            name = self.netname[net]
            if len(pads) < 2 or self.skip(name):
                continue
            cls = self.classes.get(name, 'Default')
            acc = [set(self.access(net, p, 'h' if cls == 'HV' else 'n')) for p in pads]
            root = list(range(len(pads)))
            neck, tight = set(), set()
            if cls == 'Power':
                r = int(NECK / G)
                rt = int(TIGHT / G)
                for p in pads:
                    i, j = self.ij(p['cx'], p['cy'])
                    for l in (0, 1):
                        for dj in range(-r, r + 1):
                            for di in range(-r, r + 1):
                                neck.add(self.idx(l, i + di, j + dj))
                        if min(p['hx'], p['hy']) < 0.12:          # fine-pitch pad: leave room for its neighbours
                            for dj in range(-rt, rt + 1):
                                for di in range(-rt, rt + 1):
                                    tight.add(self.idx(l, i + di, j + dj))
            state[net] = dict(cls=cls, acc=acc, root=root, cells=[set(a) for a in acc], neck=neck, tight=tight)
            dist = lambda u, v: abs(pads[u]['cx'] - pads[v]['cx']) + abs(pads[u]['cy'] - pads[v]['cy'])
            islight = [cls == 'Power' and '%s.%s' % (p['ref'], p['num']) in self.light for p in pads]
            intree = [islight.index(False)]
            rest = [i for i in range(len(pads)) if i != intree[0]]
            while rest:                                   # Prim; light pads join last, so they never feed others
                heavy = [v for v in rest if not islight[v]]
                u, v = min(((u, v) for u in intree for v in (heavy or rest)), key=lambda e: dist(*e))
                rest.remove(v)
                intree.append(v)
                key = (name, '%s.%s' % (pads[u]['ref'], pads[u]['num']), '%s.%s' % (pads[v]['ref'], pads[v]['num']))
                rank = 0 if cls == 'HV' else (3 if last(name) else (1 if key in first else 2))
                if islight.count(True) and rank < 3:      # wide part of a mixed net before its narrow branches
                    rank = 2 if islight[v] else 0.5
                elif cls == 'Power' and self.light:       # driver outputs before the 5 V trunk walls them in
                    rank = 0.4
                jitter = rnd.uniform(0.85, 1.15) if seed else 1.0      # vary the order between attempts
                conns.append((rank, dist(u, v) * jitter, net, u, v, key, 'Default' if islight[v] else cls))
        conns.sort(key=lambda c: c[:2])
        failed = []
        for rank, _, net, u, v, key, cls in conns:
            st = state[net]
            pads = self.pads[net]

            def find(x):
                while st['root'][x] != x:
                    x = st['root'][x]
                return x
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            if st['cells'][ru] & st['cells'][rv]:        # overlapping pads (USB-C A/B rows)
                path = None
            else:
                src = [q for q in self.access(net, pads[v], 'h' if st['cls'] == 'HV' else 'n')]
                goal = [(pads[u]['cx'], pads[u]['cy'])]
                path = self.search(net, cls, src, st['cells'][ru], goal, st['neck']) if src else None
                if path is None:
                    src = [q for q in self.access(net, pads[u], 'h' if st['cls'] == 'HV' else 'n')]
                    goal = [(pads[v]['cx'], pads[v]['cy'])]
                    path = self.search(net, cls, src, st['cells'][rv], goal, st['neck']) if src else None
                if path is None:
                    failed.append(key)
                    continue
                self.commit(net, cls, path, st['tight'])
                st['cells'][ru] |= set(path)
            st['cells'][ru] |= st['cells'][rv]
            st['root'][rv] = ru
        return failed

    def _via_ok(self, q, net):
        """A via of `net` fits at layer-0 cell q: both layers free with some room, and no other via close by."""
        fw, pad, plane, nx = self.flat['w'], self.padflat, self.plane, self.nx
        for off in (0, 2, -2, 2 * nx, -2 * nx):
            c = q + off
            if fw[c] not in (0, net) or fw[c + plane] not in (0, net) or pad[c] or pad[c + plane]:
                return False
        if q in self.novia:
            return False
        x, y, _ = self.xy(q)
        return all((x - vx) ** 2 + (y - vy) ** 2 >= 1.0 for _, vx, vy in self.vias)

    def _mark_via(self, lo):
        """No second drill within 0.9 mm of this one (the same spot may be reused by the same net)."""
        for dj in range(-3, 4):
            for di in range(-3, 4):
                if (di or dj) and di * di + dj * dj <= 13:
                    self.novia.add(lo + dj * self.nx + di)

    def _add_via(self, q, net):
        x, y, _ = self.xy(q)
        self.vias.append((net, x, y))
        self._mark_via(q)
        self.stamp(net, q, VIA_R, CL)
        self.stamp(net, q + self.plane, VIA_R, CL)

    def stitch(self, name, rect, pitch=4.0):
        """Vias that tie the two layers of a poured net together, on a coarse grid inside rect."""
        net = self.netid.get(name)
        if net is None:
            return 0
        n = 0
        x1, y1, x2, y2 = rect
        y = y1 + 1.5
        while y <= y2 - 1.5:
            x = x1 + 1.5 + (pitch / 2 if int(round((y - y1) / pitch)) % 2 else 0)
            while x <= x2 - 1.5:
                i, j = self.ij(x, y)
                cand = sorted((abs(di) + abs(dj), self.idx(0, i + di, j + dj))
                              for dj in range(-3, 4) for di in range(-3, 4))
                for _, q in cand:
                    if self._via_ok(q, net):
                        self._add_via(q, net)
                        n += 1
                        break
                x += pitch
            y += pitch
        return n

    def fanout(self, name, keys, reach=5.0):
        """Give the named pads (REF.PIN) of a poured net a short track to their own via."""
        net = self.netid.get(name)
        if net is None:
            return 0
        n = 0
        r = int(reach / G)
        for pad in self.pads[net]:
            if '%s.%s' % (pad['ref'], pad['num']) not in keys or len(pad['layers']) > 1:
                continue
            src = self.access(net, pad, 'n')
            if not src:
                continue
            i, j = self.ij(pad['cx'], pad['cy'])
            targets = set()
            for dj in range(-r, r + 1):
                for di in range(-r, r + 1):
                    q = self.idx(0, i + di, j + dj)
                    if self._via_ok(q, net):
                        targets.add(q)
            if not targets:
                continue
            path = self.search(net, 'Default', src, targets, [(pad['cx'], pad['cy'])], set())
            if path is None:
                continue
            self.commit(net, 'Default', path)
            end = path[-1] if path[-1] < self.plane else path[-1] - self.plane
            if self._via_ok(end, net):
                self._add_via(end, net)
            n += 1
        return n

    def write(self):
        b = self.b
        byname = b.GetNetsByName()
        for net, layer, x1, y1, x2, y2, w in self.tracks:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(VECTOR2I(FromMM(self.ox + x1), FromMM(self.oy + y1)))
            t.SetEnd(VECTOR2I(FromMM(self.ox + x2), FromMM(self.oy + y2)))
            t.SetWidth(FromMM(w))
            t.SetLayer(pcbnew.B_Cu if layer else pcbnew.F_Cu)
            t.SetNet(byname[self.netname[net]])
            b.Add(t)
        seen = set()
        for net, x, y in self.vias:
            if (net, round(x, 3), round(y, 3)) in seen:      # two connections of one net may share a via
                continue
            seen.add((net, round(x, 3), round(y, 3)))
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(VECTOR2I(FromMM(self.ox + x), FromMM(self.oy + y)))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            try:
                v.SetWidth(pcbnew.F_Cu, FromMM(2 * VIA_R))
            except TypeError:
                v.SetWidth(FromMM(2 * VIA_R))
            v.SetDrill(FromMM(VIA_DRILL))
            v.SetNet(byname[self.netname[net]])
            b.Add(v)
