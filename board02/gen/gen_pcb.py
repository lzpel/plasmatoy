"""Build board.kicad_pcb (panel of 4 boards) from the schematic netlist.

Run with KiCad's own Python (it has pcbnew):
    <kicad>/bin/python.exe gen/gen_pcb.py           -> place, then finish
      place:  footprints, nets, outline, mouse bites, silkscreen (always starts from an empty board)
      finish: route, copy A's routing to B/C, pour GND and collector zones

Panel (mm):   P 38x70 | A, B, C 56x22 each, stacked.  2 mm routed gaps, mouse-bite tabs.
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
from router import Router  # noqa: E402  (board01/gen is on sys.path now)

GAP = 2.0
PW, RW, RH = 38.0, 56.0, 22.0
RX = PW + GAP
RY = [0.0, RH + GAP, 2 * (RH + GAP)]
H = RY[2] + RH

base.OUT, base.WORK = OUT, os.environ.get('PCB_WORK', OUT)
base.PCB, base.PRO = os.path.join(OUT, 'board.kicad_pcb'), os.path.join(OUT, 'board.kicad_pro')
base.board_rects = lambda: [(0, 0, PW, H)] + [(RX, y, RX + RW, y + RH) for y in RY]
base.TABS_V = [(PW + GAP / 2, y) for y in (4, 18, 28, 42, 52, 66)]
base.TABS_H = [(RX + x, y - GAP / 2) for y in RY[1:] for x in (14, 38)]
# net classes (by pin, so renamed nets follow): 0.8 mm tracks / 2.5 mm clearance
base.POWER_PINS = ['J101.A4', 'F101.2', 'Q101.3'] + [p % i for i in (2, 3, 4) for p in ('J%d01.1', 'L%d01.2', 'Q%d01.2')]
base.HV_PINS = ['T201.11', 'T301.11', 'T401.11']
LIGHT_PINS = ['R103.1', 'C102.1', 'R105.1'] + ['R%d01.1' % i for i in (2, 3, 4)] + ['R%d02.2' % i for i in (2, 3, 4)]      # mA loads
PCB, PRO, OX, OY, P, text = base.PCB, base.PRO, base.OX, base.OY, base.P, base.text

# ---------------------------------------------------------------- placement (local mm, rotation deg)
P_PARTS = {
    'J101': (19.0, 65.7, 0), 'R101': (12.0, 66.5, 90), 'R102': (10.0, 66.5, 90),
    'F101': (18.5, 56.3, 0), 'D101': (11.0, 57.0, 90), 'C101': (6.5, 57.0, 90),
    'Q101': (10.5, 48.5, 0), 'R103': (10.0, 44.6, 0), 'C102': (10.0, 41.8, 0), 'R104': (10.0, 39.0, 0),
    'SW101': (3.6, 41.0, 270), 'C103': (18.5, 46.0, 0), 'C104': (18.5, 49.5, 0), 'R105': (18.0, 42.0, 0), 'D102': (22.5, 42.0, 0),
    'J110': (33.5, RY[0] + 11, 180), 'J120': (33.5, RY[1] + 11, 180), 'J130': (33.5, RY[2] + 11, 180),
}
R_PARTS = {       # template refs (2xx); 3xx/4xx reuse the same positions
    'J201': (4.5, 11.0, 180), 'C201': (13.5, 3.4, 180), 'L201': (22.5, 4.6, 0), 'T201': (36.8, 11.0, 0),
    'Q201': (23.5, 11.6, 0), 'D202': (22.8, 17.6, 180), 'R201': (15.0, 8.2, 0), 'D201': (15.0, 10.7, 180),
    'C202': (15.0, 15.1, 0), 'R202': (13.5, 18.5, 0), 'J202': (53.0, 7.25, 0),
}
R_GND_X = 27.6                              # GND pour only left of the transformer
COL = (24.2, 8.2, 31.9, 19.9)               # collector copper: heat sink of Q201 and D202


def silk(board):
    text(board, 'plasmatoy board02', 15, 6, 1.4)
    text(board, 'P  POWER', 15, 9.5, 1.4)
    text(board, 'USB-C 5V', 15, 12.5, 1.0)
    text(board, 'RING  A > B > C > A', 15, 20, 1.0)
    text(board, 'ON', 5.5, 35.2, 0.9)
    for i, n in enumerate('ABC'):
        y0 = RY[i]
        text(board, n, 33.5, y0 + 19.8, 1.3)
        text(board, '5V IN G OUT 5V', 29.0, y0 + 11, 0.9, rot=90)
        text(board, n, RX + 4.5, y0 + 19.8, 1.3)
        text(board, '5V IN G OUT 5V', RX + 9.2, y0 + 11, 0.9, rot=90)
        text(board, 'HV 1.3kV', RX + 50.5, y0 + 3.2, 1.0)
        text(board, 'DANGER', RX + 50.5, y0 + 18.5, 1.0)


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
            return P_PARTS[ref]
        kind, n = re.match(r'([A-Z]+)(\d+)$', ref).groups()
        x, y, r = R_PARTS['%s2%s' % (kind, n[1:])]
        return RX + x, RY[int(n[0]) - 2] + y, r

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
        for pad in fp.Pads():
            name = pin2net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(netinfo[name])
        board.Add(fp)
    missing = [r for r in list(P_PARTS) + list(R_PARTS) if r not in comps]
    assert not missing, missing
    base.edges(board)
    silk(board)
    pcbnew.SaveBoard(PCB, board)
    print('placed %d footprints, %d nets' % (len(comps), len(nets)))


def copy_a_to_bc(board):
    """Resonant boards B and C get exactly the routing of A."""
    byname = board.GetNetsByName()
    src = [t for t in board.GetTracks() if ToMM(t.GetStart().x) - OX > RX - 0.1 and ToMM(t.GetStart().y) - OY < RH + 0.1]
    for i, tag in ((1, 'B'), (2, 'C')):
        for t in src:
            c = t.Duplicate()
            c.Move(VECTOR2I(0, FromMM(RY[i])))
            new = t.GetNetname().replace('/A_resonant/', '/%s_resonant/' % tag)
            new = re.sub(r'([A-Z]+)2(\d\d)\b', lambda m: '%s%d%s' % (m.group(1), i + 2, m.group(2)), new)
            assert byname.has_key(new), new
            c.SetNet(byname[new])
            board.Add(c)
    print('copied %d track items from A to B and C' % len(src))


def finish():
    board = pcbnew.LoadBoard(PCB)
    assert not list(board.GetTracks()) and not list(board.Zones()), 'run place first'
    classes = {p['pattern']: p['netclass'] for p in json.load(open(PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
    skip = lambda name: '/B_resonant/' in name or '/C_resonant/' in name or re.search(r'-\([A-Z]+[34]\d\d-', name) is not None
    is_gnd = lambda name: name.startswith('GND') or name.endswith('/GND')
    first, best = set(), None
    for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '8'))):
        r = Router(board, OX, OY, base.board_rects(), classes, skip, LIGHT_PINS)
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
    n = r.stitch('GND_P', (0, 0, PW, H)) + r.stitch('/A_resonant/GND', (RX, 0, RX + COL[0], RH), pitch=3.0)
    n += r.stitch('/A_resonant/COL', (RX + COL[0], COL[1], RX + COL[2], COL[3]), pitch=1.5)
    print('stitching vias:', n)
    r.write()
    copy_a_to_bc(board)
    both = (pcbnew.F_Cu, pcbnew.B_Cu)
    m = 0.4
    base.zone(board, 'GND_P', m, m, PW - m, H - m, both)
    for y, tag in zip(RY, 'ABC'):
        base.zone(board, '/%s_resonant/GND' % tag, RX + m, y + m, RX + R_GND_X, y + RH - m, both)
        base.zone(board, '/%s_resonant/COL' % tag, RX + COL[0], y + COL[1], RX + COL[2], y + COL[3], both).SetAssignedPriority(1)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print('saved', PCB)


if __name__ == '__main__':
    for step in (['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]):
        {'place': place, 'finish': finish}[step]()
