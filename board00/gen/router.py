"""Small grid maze router for the plasmatoy panel (2 layers, orthogonal tracks).

Not a general tool: it knows this board is five rectangles and that every part sits at a
multiple of 90 degrees. Obstacles are inflated per track class so that any cell the search
may enter is already clear of every other net.

  narrow  0.25 mm track, 0.2 mm clearance   (signals, GND)
  wide    0.60 mm track                     (Power class; necks down to narrow next to its own pads)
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
H_N, H_W, H_HV = 0.125, 0.3, 0.2
VIA_R, VIA_DRILL = 0.3, 0.3
STEP, TURN, VIA_COST = 10, 6, 220
NECK = 2.0               # a Power net may be narrow within this distance of its own pads


class Router:
    def __init__(self, board, ox, oy, rects, classes, skip=lambda name: False):
        self.b, self.ox, self.oy = board, ox, oy
        w = max(r[2] for r in rects)
        h = max(r[3] for r in rects)
        self.nx = int(round(w / G)) + 1 + 2 * PAD
        self.ny = int(round(h / G)) + 1 + 2 * PAD
        self.plane = self.nx * self.ny
        self.classes, self.skip = classes, skip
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
            local = fp.GetLocalClearance()
            local = ToMM(local) if local else None
            for p in fp.Pads():
                layers = [l for l, kl in ((0, pcbnew.F_Cu), (1, pcbnew.B_Cu)) if p.IsOnLayer(kl)]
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
                    s = 0.3 * min(hx, hy) if round_ else min(0.08, min(hx, hy) - 0.01)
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
        nx, plane, padflat = self.nx, self.plane, self.padflat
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
        limit = 900000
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
                if not padflat[lo] and not padflat[lo + plane] and \
                        fw[lo] in (0, net) and fw[lo + plane] in (0, net):
                    ng = g + VIA_COST
                    ns = nq * 5 + 4
                    if ng < best.get(ns, 1 << 60):
                        best[ns] = ng
                        parent[ns] = s
                        heapq.heappush(heap, (ng + hfun(nq), ng, ns))
        return None

    def commit(self, net, cls, path):
        fw = self.flat['w']
        cl = 2.5 if cls == 'HV' else CL
        wide = lambda q: cls == 'Power' and fw[q] in (0, net)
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
    def run(self, first=()):
        """Route connection by connection (MST edges of every net), shortest first.

        `first`: connections (net name, pad a, pad b) that failed last time; they go right after HV.
        Returns the list of connections that could not be routed.
        """
        conns = []
        state = {}
        for net, pads in self.pads.items():
            name = self.netname[net]
            if len(pads) < 2 or self.skip(name):
                continue
            cls = self.classes.get(name, 'Default')
            acc = [set(self.access(net, p, 'h' if cls == 'HV' else 'n')) for p in pads]
            root = list(range(len(pads)))
            neck = set()
            if cls == 'Power':
                r = int(NECK / G)
                for p in pads:
                    i, j = self.ij(p['cx'], p['cy'])
                    for l in (0, 1):
                        for dj in range(-r, r + 1):
                            for di in range(-r, r + 1):
                                neck.add(self.idx(l, i + di, j + dj))
            state[net] = dict(cls=cls, acc=acc, root=root, cells=[set(a) for a in acc], neck=neck)
            dist = lambda u, v: abs(pads[u]['cx'] - pads[v]['cx']) + abs(pads[u]['cy'] - pads[v]['cy'])
            intree, rest = [0], list(range(1, len(pads)))
            while rest:                                   # Prim
                u, v = min(((u, v) for u in intree for v in rest), key=lambda e: dist(*e))
                rest.remove(v)
                intree.append(v)
                key = (name, '%s.%s' % (pads[u]['ref'], pads[u]['num']), '%s.%s' % (pads[v]['ref'], pads[v]['num']))
                rank = 0 if cls == 'HV' else (1 if key in first else 2)
                conns.append((rank, dist(u, v), net, u, v, key))
        conns.sort(key=lambda c: c[:2])
        failed = []
        for rank, _, net, u, v, key in conns:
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
                path = self.search(net, st['cls'], src, st['cells'][ru], goal, st['neck']) if src else None
                if path is None:
                    src = [q for q in self.access(net, pads[u], 'h' if st['cls'] == 'HV' else 'n')]
                    goal = [(pads[v]['cx'], pads[v]['cy'])]
                    path = self.search(net, st['cls'], src, st['cells'][rv], goal, st['neck']) if src else None
                if path is None:
                    failed.append(key)
                    continue
                self.commit(net, st['cls'], path)
                st['cells'][ru] |= set(path)
            st['cells'][ru] |= st['cells'][rv]
            st['root'][rv] = ru
        return failed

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
        for net, x, y in self.vias:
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
