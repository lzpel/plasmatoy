"""Build board.kicad_pcb (panel of 5 boards) from the schematic netlist.

Run with KiCad's own Python (it has pcbnew):
    <kicad>/bin/python.exe gen/gen_pcb.py           -> place, then finish
      place:  footprints, nets, outline, mouse bites, silkscreen (always starts from an empty board)
      finish: route, copy the routing of resonant board 1 to 2 and 3, pour GND and collector zones

Panel (mm):   C 20x98 | 1, 2, 3 60x22 each and P 60x26, stacked.  2 mm routed gaps, mouse-bite tabs.
The helpers (netlist, outline, zones, router) come from board01/gen; only their module settings change here.
"""
import importlib.util
import json
import os
import re
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('board01_pcb', os.path.join(os.path.dirname(OUT), 'board01', 'gen', 'gen_pcb.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
from router import G, Router  # noqa: E402  (board01/gen is on sys.path now)

GAP = 2.0
CW, RW, RH, PH = 20.0, 60.0, 22.0, 26.0
RX = CW + GAP
RY = [0.0, RH + GAP, 2 * (RH + GAP)]
PY = 3 * (RH + GAP)
H = PY + PH

base.OUT, base.WORK = OUT, os.environ.get('PCB_WORK', OUT)
base.PCB, base.PRO = os.path.join(OUT, 'board.kicad_pcb'), os.path.join(OUT, 'board.kicad_pro')
base.board_rects = lambda: [(0, 0, CW, H)] + [(RX, y, RX + RW, y + RH) for y in RY] + [(RX, PY, RX + RW, H)]
base.TABS_V = [(CW + GAP / 2, y) for y in (3.5, 18.5, 27.5, 42.5, 51.5, 66.5, PY + 4, PY + 22)]
base.TABS_H = [(RX + x, y - GAP / 2) for y in RY[1:] + [PY] for x in (14, 40)]
# net classes (by pin, so renamed nets follow): 0.8 mm tracks / 2.5 mm clearance
base.POWER_PINS = ['J101.A4', 'F101.2', 'Q102.3', 'U102.8', 'J201.1', 'J210.2', 'J220.2', 'J230.2'] + [
    p % i for i in (3, 4, 5) for p in ('J%d01.1', 'L%d01.2', 'Q%d01.2')]
base.HV_PINS = [p % i for i in (3, 4, 5) for p in ('T%d01.11', 'C%d03.2', 'C%d05.2')]      # output and the taps of the capacitor string
LIGHT_PINS = ['R102.1', 'R104.1', 'C103.1', 'C102.1', 'SW101.2', 'U101.1', 'U101.8', 'R109.1', 'R111.1', 'C106.2', 'R301.1', 'R302.2']   # mA loads
USB_FIRST = [('Net-(U101-DP)', 'J101.A6', 'J101.B6'), ('Net-(U101-DM)', 'J101.A7', 'J101.B7')]     # joined at the connector before anything else
# room kept for the USB signals before the wide tracks go in: (net, layer, points: x from the left edge of P, y on the panel, mm).  D+ joins below the pads, D- above them
USB_KEEP = [('Net-(U101-DP)', 0, [(46.75, 90.0), (46.75, 91.0), (47.75, 91.0), (47.75, 90.0)]),
            ('Net-(U101-DM)', 0, [(46.25, 89.5), (46.25, 88.5), (47.25, 88.5), (47.25, 89.5)]),
            ('Net-(J101-CC1)', 0, [(45.75, 89.5), (45.75, 87.25)]), ('Net-(J101-CC1)', 1, [(45.75, 87.25), (52.75, 87.25), (52.75, 83.0)]),
            ('Net-(J101-CC1)', 0, [(52.75, 83.0), (52.75, 82.0), (51.25, 82.0)])]
USB_VIA = [('Net-(J101-CC1)', 45.75, 87.25), ('Net-(J101-CC1)', 52.75, 83.0)]
PCB, PRO, OX, OY, P, text = base.PCB, base.PRO, base.OX, base.OY, base.P, base.text

# ---------------------------------------------------------------- placement (local mm, rotation deg)
P_PARTS = {
    'J101': (47.0, 21.7, 0), 'U101': (48.5, 9.0, 0), 'C102': (43.6, 6.4, 90), 'R101': (53.6, 8.5, 90),
    'F101': (38.6, 15.2, 180), 'D101': (38.8, 11.0, 0),
    'R102': (43.6, 2.2, 0), 'D102': (47.6, 2.2, 180), 'D103': (52.4, 2.2, 0),
    'SW101': (36.4, 22.3, 0), 'SW102': (26.6, 22.3, 0),
    'Q101': (32.2, 16.6, 90), 'R103': (28.6, 17.2, 180), 'R105': (33.2, 11.6, 90),
    'Q102': (32.0, 3.4, 180), 'R104': (36.8, 1.9, 0), 'C103': (36.8, 3.9, 0),
    'U102': (22.5, 10.5, 180), 'C106': (22.5, 14.7, 180), 'C104': (29.0, 11.2, 0), 'C105': (28.6, 13.8, 0),
    'R106': (24.0, 5.6, 0), 'R107': (28.0, 5.6, 0), 'C107': (28.4, 8.2, 0),
    'R108': (16.6, 9.6, 180), 'C108': (16.6, 7.8, 0), 'C109': (16.6, 11.4, 180),
    'R109': (15.6, 5.2, 0), 'R110': (19.6, 5.2, 0),
    'D104': (16.6, 17.2, 180), 'L101': (10.4, 11.0, 180), 'C110': (9.4, 17.4, 0), 'C111': (9.4, 20.8, 0),
    'R111': (11.6, 2.0, 180), 'D105': (7.4, 2.0, 0), 'J102': (3.0, 8.0, 0),
}
CX = CW - 3.0                               # 5-pin sockets along the right edge of C
C_PARTS = {'J202': (5.0, RY[1] + 18.0, 90), 'J201': (CX, PY + 8.0, 0)}
for n, y in zip((1, 2, 3), RY):             # channel n of the control board
    C_PARTS.update({k % n: (x, y + v, r) for k, (x, v, r) in {
        'J2%d1': (CX, 6.0, 0), 'J2%d0': (7.5, 3.0, 90), 'D2%d0': (9.3, 7.2, 0), 'R2%d0': (3.4, 7.2, 0), 'C2%d0': (3.4, 9.2, 180),
        'D2%d1': (9.3, 10.4, 180), 'D2%d2': (3.6, 13.0, 0)}.items()})
R_PARTS = {       # template refs (3xx); 4xx/5xx reuse the same positions
    'J301': (3.0, 6.0, 0), 'C301': (13.5, 3.0, 180), 'L301': (21.5, 4.9, 0), 'T301': (36.8, 11.0, 0),
    'Q301': (23.5, 12.2, 0), 'D302': (22.8, 18.2, 180), 'R301': (15.0, 8.2, 0), 'D301': (15.0, 10.6, 180),
    'C302': (15.2, 14.6, 0), 'R303': (11.2, 14.6, 0), 'R302': (13.5, 18.5, 0), 'J302': (56.65, 3.5, 0), 'J303': (56.65, 18.5, 0),
    'C303': (47.7, 4.4, 270), 'C305': (47.7, 11.0, 270), 'C307': (47.7, 17.6, 270),        # 10 pF 3 kV, three in series, two strings
    'C304': (50.5, 4.4, 270), 'C306': (50.5, 11.0, 270), 'C308': (50.5, 17.6, 270),        # 2.5 mm from the M3 pads
}
R_GND_X = 27.6                              # GND pour only left of the transformer
COL = (24.2, 9.0, 31.9, 20.5)               # collector copper: heat sink of Q301 and D302


def silk(board):
    for dy, t, z in ((14.0, 'C  CONTROL', 1.2), (16.2, 'plasmatoy board02', 0.9), (18.6, 'RING:', 0.9), (20.2, 'O1-I2 O2-I3 O3-I1', 0.8),
                     (22.2, 'NO WIRE: SOLO x3', 0.8)):
        text(board, t, 6.7, PY + dy, z)
    text(board, 'V+ - G - V+', CX - 2.9, PY + 13, 0.8, rot=90)
    x0, y0, _ = C_PARTS['J202']                  # patch socket: top row OUT, bottom row IN
    for i in range(3):
        text(board, '123'[i], x0 + 2.54 * i, y0 - 2.5, 1.1)
    text(board, 'OUT', x0 - 3.2, y0, 1.1)
    text(board, 'IN', x0 - 2.9, y0 + 2.54, 1.1)
    for i, n in enumerate('123'):
        y0 = RY[i]
        text(board, n, CX, y0 + 20.0, 1.5)
        text(board, 'V+ OUT G IN V+', CX - 2.8, y0 + 11, 0.8, rot=90)
        text(board, 'V+', 2.6, y0 + 3.0, 1.0)
        text(board, 'OSC %s' % n, 8.4, y0 + 14.0, 1.0)
        text(board, n, RX + 3, y0 + 20.0, 1.5)
        text(board, 'V+ OUT G IN V+', RX + 5.9, y0 + 11, 0.8, rot=90)
        text(board, 'HV', RX + 56.65, y0 + 7.7, 1.2)
        text(board, 'GND', RX + 56.65, y0 + 14.3, 1.0)
        text(board, 'DANGER', RX + 56.65, y0 + 10.1, 0.9)
        text(board, 'HV 4kV', RX + 56.65, y0 + 12.0, 0.9)
    text(board, 'P  POWER', RX + 14, PY + 24, 1.2)
    text(board, 'V+ - G - V+', RX + 5.4, PY + 13, 0.8, rot=90)
    text(board, '9V OK', RX + 47.6, PY + 4.2, 0.9)
    text(board, 'V+ ON', RX + 7.4, PY + 4.0, 0.9)
    text(board, 'ON    OFF', RX + 36.4, PY + 19.0, 0.8)
    text(board, '9V     5V', RX + 26.6, PY + 19.0, 0.8)


def place():
    comps, nets = base.read_netlist()
    base.update_project(nets)
    base.write_mousebite()
    if os.path.exists(PCB):
        os.remove(PCB)
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(2)
    netinfo = {}
    for name in nets:
        netinfo[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(netinfo[name])
    pin2net = {(r, p): name for name, pins in nets.items() for r, p in pins}

    def where(ref):
        if ref in P_PARTS:
            x, y, r = P_PARTS[ref]
            return RX + x, PY + y, r
        if ref in C_PARTS:
            return C_PARTS[ref]
        kind, n = re.match(r'([A-Z]+)(\d+)$', ref).groups()
        x, y, r = R_PARTS['%s3%s' % (kind, n[1:])]
        return RX + x, RY[int(n[0]) - 3] + y, r

    for ref, c in sorted(comps.items()):
        fp = base.load_fp(c['fp'])
        x, y, rot = where(ref)
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        fp.SetPath(pcbnew.KIID_PATH(c['path']))
        fp.SetSheetname(c['sheet'])
        if c['lcsc']:
            fp.SetField('LCSC', c['lcsc'])
            fp.GetField('LCSC').SetVisible(False)
        fp.Reference().SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8)))
        fp.Reference().SetTextThickness(FromMM(0.12))
        if ref == 'J202':
            fp.Reference().SetPosition(P(x + 2.54, y + 4.9))
            fp.Reference().SetTextAngleDegrees(0)
        if ref.startswith('SW'):
            fp.Reference().SetPosition(P(x, y))
        if re.match(r'[CJ][345]0[2-8]$', ref) and ref[2:] != '02' or re.match(r'J[345]02$', ref):      # HV corner: text is in the silkscreen
            fp.Reference().SetVisible(False)
        if ref in ('D102', 'D105', 'R104', 'D212', 'D222', 'D232'):            # their label is the silkscreen text
            fp.Reference().SetVisible(False)
        for pad in fp.Pads():
            name = pin2net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(netinfo[name])
        board.Add(fp)
    missing = [r for r in list(P_PARTS) + list(C_PARTS) + list(R_PARTS) if r not in comps]
    assert not missing, missing
    base.edges(board)
    silk(board)
    pcbnew.SaveBoard(PCB, board)
    print('placed %d footprints, %d nets' % (len(comps), len(nets)))


def copy_1_to_23(board):
    """Resonant boards 2 and 3 get exactly the routing of 1."""
    byname = board.GetNetsByName()
    src = [t for t in board.GetTracks() if ToMM(t.GetStart().x) - OX > RX - 0.1 and ToMM(t.GetStart().y) - OY < RH + 0.1]
    for i in (1, 2):
        for t in src:
            c = t.Duplicate()
            c.Move(VECTOR2I(0, FromMM(RY[i])))
            new = t.GetNetname().replace('/R1/', '/R%d/' % (i + 1))
            new = re.sub(r'([A-Z]+)3(\d\d)\b', lambda m: '%s%d%s' % (m.group(1), i + 3, m.group(2)), new)
            assert byname.has_key(new), new
            c.SetNet(byname[new])
            board.Add(c)
    print('copied %d track items from board 1 to 2 and 3' % len(src))


def finish():
    board = pcbnew.LoadBoard(PCB)
    assert not list(board.GetTracks()) and not list(board.Zones()), 'run place first'
    classes = {p['pattern']: p['netclass'] for p in json.load(open(PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
    skip = lambda name: '/R2/' in name or '/R3/' in name or re.search(r'-\([A-Z]+[45]\d\d-', name) is not None
    is_gnd = lambda name: name.startswith('GND') or name.endswith('/GND')
    first, best = set(USB_FIRST), None
    for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '8'))):
        r = Router(board, OX, OY, base.board_rects(), classes, skip, LIGHT_PINS)
        for name, layer, pts in USB_KEEP:
            pts = [(x + RX, y) for x, y in pts]
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                for k in range(int(round((abs(x2 - x1) + abs(y2 - y1)) / G)) + 1):
                    i, j = r.ij(x1 + G * k * ((x2 > x1) - (x2 < x1)), y1 + G * k * ((y2 > y1) - (y2 < y1)))
                    r.stamp(r.netid[name], r.idx(layer, i, j), 0.125, 0.2)
        for name, x, y in USB_VIA:
            for layer in (0, 1):
                r.stamp(r.netid[name], r.idx(layer, *r.ij(x + RX, y)), 0.3, 0.2)
        failed = r.run(first, last=is_gnd, seed=attempt)
        hard = [f for f in failed if not is_gnd(f[0])]       # GND gaps are usually closed by the pour
        print('attempt %d: %d tracks, %d vias, failed: %d signal %s, %d GND' % (
            attempt, len(r.tracks), len(r.vias), len(hard), hard, len(failed) - len(hard)), flush=True)
        if best is None or (len(hard), len(failed)) < (len(best[1]), len(best[2])):
            best = (r, hard, failed)
        if not failed:
            break
        first |= set(hard)
    r = best[0]
    for netname in sorted({f[0] for f in best[2] if is_gnd(f[0])}):
        keys = {k for f in best[2] if f[0] == netname for k in f[1:]}
        print('fanout %s: %d of %d pads' % (netname, r.fanout(netname, keys), len(keys)))
    n = r.stitch('GND_C', (0, 0, CW, H)) + r.stitch('GND_P', (RX, PY, RX + RW, H), pitch=3.0)
    n += r.stitch('/R1/GND', (RX, 0, RX + COL[0], RH), pitch=3.0) + r.stitch('/R1/COL', (RX + COL[0], COL[1], RX + COL[2], COL[3]), pitch=1.5)
    print('stitching vias:', n)
    r.write()
    copy_1_to_23(board)
    both = (pcbnew.F_Cu, pcbnew.B_Cu)
    m = 0.4
    base.zone(board, 'GND_C', m, m, CW - m, H - m, both)
    base.zone(board, 'GND_P', RX + m, PY + m, RX + RW - m, H - m, both)
    for i, y in enumerate(RY, 1):
        base.zone(board, '/R%d/GND' % i, RX + m, y + m, RX + R_GND_X, y + RH - m, both)
        base.zone(board, '/R%d/COL' % i, RX + COL[0], y + COL[1], RX + COL[2], y + COL[3], both).SetAssignedPriority(1)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print('saved', PCB)


if __name__ == '__main__':
    for step in (['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]):
        {'place': place, 'finish': finish}[step]()
