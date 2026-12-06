"""Build board.kicad_pcb (panel of 5 boards) from the schematic netlist.

Run with KiCad's own Python (it has pcbnew):
    <kicad>/bin/python.exe gen/gen_pcb.py           -> place, then finish
      place:  footprints, nets, outline, mouse bites, silkscreen (always starts from an empty board)
      finish: route (gen/router.py), copy A's routing to B/C, pour GND zones

Panel (mm):   M 54x92 | A, B, C 46x22 each and P 46x20, stacked.  2 mm routed gaps, mouse-bite tabs.
"""
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from router import Router  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
KICAD = os.path.dirname(os.path.dirname(sys.executable))
FPDIR = os.path.join(KICAD, 'share', 'kicad', 'footprints')
CLI = os.path.join(KICAD, 'bin', 'kicad-cli.exe')
PCB = os.path.join(OUT, 'board.kicad_pcb')
PRO = os.path.join(OUT, 'board.kicad_pro')
WORK = os.environ.get('PCB_WORK', OUT)

OX, OY = 30.0, 30.0            # panel position on the page
GAP = 2.0
MW, RW = 54.0, 46.0
RH, PH = 22.0, 20.0
MX, RX = 0.0, MW + GAP
RY = [0.0, RH + GAP, 2 * (RH + GAP)]
PY = 3 * (RH + GAP)
H = PY + PH
PANEL_W = RX + RW

# ---------------------------------------------------------------- placement (local mm, rotation deg)
P_PARTS = {
    'J101': (36.0, 15.7, 0), 'R101': (29.0, 17.2, 90), 'R102': (27.0, 17.2, 90),
    'F101': (35.5, 6.5, 0), 'D101': (28.5, 6.75, 90), 'C101': (23.6, 12.2, 0),
    'Q101': (22.5, 5.5, 0), 'R103': (22.5, 2.2, 0), 'C102': (18.8, 2.2, 0), 'R104': (26.4, 2.2, 0),
    'SW101': (42.4, 5.5, 90), 'C103': (15.0, 10.5, 0), 'C104': (15.0, 13.75, 0), 'R105': (10.5, 3.0, 0), 'D102': (14.4, 3.0, 0),
    'J102': (4.5, 10.0, 0),
}
M_PARTS = {
    'U201': (12.5, 27.5, 0), 'R205': (25.75, 21.25, 0),
    'D201': (21.5, 57.0, 0), 'C204': (15.5, 57.0, 0),
    'J201': (49.5, PY + 10.0, 0), 'C201': (39.5, PY + 13.0, 0), 'C207': (39.5, PY + 16.25, 0),
    'U202': (27.0, 78.5, 0), 'C202': (27.0, 82.0, 0), 'C203': (27.0, 75.25, 0),
    'R201': (21.5, 75.0, 0), 'R202': (21.5, 77.0, 0), 'C205': (21.5, 80.0, 0),
    'RV201': (8.0, 63.0, 0), 'R203': (13.5, 61.5, 0), 'C206': (13.5, 63.25, 0), 'R204': (13.5, 65.0, 0),
}
CX0 = 24.5
# channel template: suffix -> (u, v, rot); refs are <prefix><channel><suffix>
CH = {
    'J%d0': (25.0, 11.0, 180), 'U%d0': (18.5, 11.0, 180), 'C%d0': (19.0, 15.0, 270), 'C%d1': (15.0, 13.0, 180),
    'R%d9': (11.5, 7.5, 0), 'R4%d': (11.5, 4.5, 0), 'U%d1': (4.0, 6.0, 0), 'C%d2': (4.75, 1.5, 180),
    'R%d1': (1.5, 10.25, 0), 'C%d3': (6.0, 10.25, 0),
    'R%d2': (1.5, 12.75, 0), 'R%d4': (6.0, 12.75, 0), 'R%d0': (11.0, 12.0, 0),
    'R%d5': (1.5, 15.25, 0), 'R%d3': (6.0, 15.25, 0), 'D%d0': (11.0, 14.5, 0),
    'R%d8': (1.5, 17.75, 0), 'C%d4': (6.0, 17.75, 0), 'R%d6': (11.0, 17.25, 0),
    'R%d7': (6.0, 20.25, 0), 'C%d5': (11.0, 20.0, 0),
}
for n, y0 in zip((1, 2, 3), RY):
    for pat, (u, v, r) in CH.items():
        M_PARTS[pat[0] + '2' + pat[1:] % n] = (CX0 + u, y0 + v, r)
R_PARTS = {       # template refs (3xx); 4xx/5xx reuse the same positions
    'J301': (4.5, 11.0, 180), 'C301': (10.8, 19.8, 0), 'L301': (13.6, 15.0, 0), 'T301': (26.8, 11.0, 0),
    'R301': (12.5, 9.2, 180), 'D301': (13.2, 2.9, 180), 'C302': (38.8, 11.0, 270), 'J302': (43.0, 7.25, 0),
}
R_GND_X = 13.5      # GND pour on resonant boards only on the low-voltage end (x < this)
FINE_PITCH = ('U210', 'U220', 'U230')    # 0.5 mm pitch: pad gap is below the default clearance

# tabs: panel coordinates of tab centres, 5 mm long
TABS_V = [(MW + GAP / 2, y) for y in (4, 18, 28, 42, 52, 66, PY + 4, PY + 16)]
TABS_H = [(RX + x, y - GAP / 2) for y in (RY[1], RY[2], PY) for x in (12, 30)]
TAB = 5.0

POWER_PINS = ['J101.A4', 'F101.2', 'Q101.3', 'J201.1',
              'U210.2', 'U210.3', 'U220.2', 'U220.3', 'U230.2', 'U230.3']
for i in (3, 4, 5):
    POWER_PINS += ['J%d01.1' % i, 'J%d01.5' % i, 'C%d01.2' % i, 'T%d01.4' % i]
LIGHT_PINS = ['U202.3', 'C202.1', 'D201.2'] + [p % n for n in (1, 2, 3) for p in ('U2%d1.8', 'C2%d2.1')]   # mA loads on +5V_M
HV_PINS = ['T301.11', 'T401.11', 'T501.11']


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def read_netlist():
    env = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(KICAD, 'config'))
    xml = os.path.join(WORK, 'board_netlist.xml')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', xml,
                    os.path.join(OUT, 'board.kicad_sch')], check=True, env=env, stdout=subprocess.DEVNULL)
    root = ET.parse(xml).getroot()
    comps = {}
    for c in root.find('components'):
        sp = c.find('sheetpath')
        props = {p.get('name'): p.get('value') for p in c.findall('property')}
        comps[c.get('ref')] = dict(
            value=c.findtext('value'), fp=c.findtext('footprint'),
            path=sp.get('tstamps') + c.findtext('tstamps').split()[0], sheet=sp.get('names'),
            dnp='dnp' in props, lcsc=props.get('LCSC', ''))
    nets = {}
    for n in root.find('nets'):
        nets[n.get('name')] = [(x.get('ref'), x.get('pin')) for x in n]
    os.remove(xml)
    return comps, nets


def update_project(nets):
    """Net classes and schematic root live in the project file."""
    d = json.load(open(PRO, encoding='utf-8'))
    ru = None
    with open(os.path.join(OUT, 'board.kicad_sch'), encoding='utf-8') as f:
        for line in f:
            if '(uuid' in line:
                ru = line.split('"')[1]
                break
    d['schematic']['top_level_sheets'] = [{'filename': 'board.kicad_sch', 'name': 'board', 'uuid': ru}]
    d['meta']['filename'] = 'board.kicad_pro'
    base = dict(d['net_settings']['classes'][0])
    base.update(name='Default', clearance=0.2, track_width=0.25, via_diameter=0.6, via_drill=0.3)
    power = dict(base, name='Power', track_width=0.8, via_diameter=0.8, via_drill=0.4, priority=0)
    hv = dict(base, name='HV', clearance=2.5, track_width=0.4, priority=1)
    pin2net = {'%s.%s' % (r, p): name for name, pins in nets.items() for r, p in pins}
    pats = [{'netclass': 'Power', 'pattern': pin2net[p]} for p in POWER_PINS]
    pats += [{'netclass': 'HV', 'pattern': pin2net[p]} for p in HV_PINS]
    d['net_settings']['classes'] = [base, power, hv]
    d['net_settings']['netclass_patterns'] = pats
    rules = d['board']['design_settings']['rules']
    rules.update(min_copper_edge_clearance=0.3, min_hole_to_hole=0.25, min_track_width=0.2,
                 min_clearance=0.12, min_via_diameter=0.5, min_through_hole_diameter=0.3)
    sev = d['board']['design_settings']['rule_severities']
    sev.update(lib_footprint_issues='ignore', lib_footprint_mismatch='ignore',
               silk_overlap='ignore', silk_over_copper='ignore', silk_edge_clearance='ignore',
               text_height='ignore', text_thickness='ignore')
    json.dump(d, open(PRO, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    return {p['pattern']: p['netclass'] for p in pats}


def write_mousebite():
    """Two rows of five 0.5 mm unplated holes for a 2 mm gap (tab runs along local y)."""
    rows = []
    for x in (-0.8, 0.8):
        for y in (-2, -1, 0, 1, 2):
            rows.append('\t(pad "" np_thru_hole circle (at %s %s) (size 0.5 0.5) (drill 0.5) (layers "*.Cu" "*.Mask"))' % (x, y))
    txt = ('(footprint "MouseBite_2x5" (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")\n'
           '\t(descr "mouse-bite break tab: 2 x 5 holes d0.5 pitch 1.0 for a 2 mm routed gap")\n'
           '\t(property "Reference" "REF**" (at 0 -3.5 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
           '\t(property "Value" "MouseBite_2x5" (at 0 3.5 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
           '\t(attr board_only exclude_from_pos_files exclude_from_bom allow_missing_courtyard)\n' + '\n'.join(rows) + '\n)\n')
    with open(os.path.join(OUT, 'board.pretty', 'MouseBite_2x5.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(txt)


def load_fp(fpid):
    lib, name = fpid.split(':')
    d = os.path.join(OUT, 'board.pretty') if lib == 'board' else os.path.join(FPDIR, lib + '.pretty')
    fp = pcbnew.FootprintLoad(d, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def text(board, s, x, y, size=1.2, layer=None, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(pcbnew.F_SilkS if layer is None else layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(size * 0.15))
    if rot:
        t.SetTextAngleDegrees(rot)
    board.Add(t)
    return t


def board_rects():
    return [(MX, 0, MX + MW, H)] + [(RX, y, RX + RW, y + RH) for y in RY] + [(RX, PY, RX + RW, PY + PH)]


def edges(board):
    ps = pcbnew.SHAPE_POLY_SET()

    def rect(x1, y1, x2, y2):
        ps.NewOutline()
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            ps.Append(FromMM(OX + x), FromMM(OY + y))

    for r in board_rects():
        rect(*r)
    for x, y in TABS_V:
        rect(x - GAP / 2, y - TAB / 2, x + GAP / 2, y + TAB / 2)
    for x, y in TABS_H:
        rect(x - TAB / 2, y - GAP / 2, x + TAB / 2, y + GAP / 2)
    ps.Simplify()

    def chain(ch):
        n = ch.PointCount()
        pts = [ch.CPoint(i) for i in range(n)]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(VECTOR2I(a.x, a.y))
            s.SetEnd(VECTOR2I(b.x, b.y))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(FromMM(0.1))
            board.Add(s)

    for i in range(ps.OutlineCount()):
        chain(ps.Outline(i))
        for j in range(ps.HoleCount(i)):
            chain(ps.Hole(i, j))
    print('outline: %d outlines, %d cutouts' % (ps.OutlineCount(), sum(ps.HoleCount(i) for i in range(ps.OutlineCount()))))
    n = 0
    for x, y in TABS_V:
        fp = load_fp('board:MouseBite_2x5')
        n += 1
        fp.SetReference('MB%d' % n)
        fp.SetPosition(P(x, y))
        board.Add(fp)
    for x, y in TABS_H:
        fp = load_fp('board:MouseBite_2x5')
        n += 1
        fp.SetReference('MB%d' % n)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(90)
        board.Add(fp)


def silk(board):
    text(board, 'M  CONTROL', MX + 12.5, 70, 1.3)
    text(board, 'plasmatoy board01', MX + 12.5, 88, 1.2)
    text(board, '5V G 5V', MX + 45.4, PY + 10, 0.9, rot=90)
    text(board, 'LIMIT', MX + 8, 67.2, 0.9)
    for i, n in enumerate('ABC'):
        y0 = RY[i]
        text(board, 'CH%d' % (i + 1), MX + 49.5, y0 + 20.2, 1.0)
        text(board, 'B G S G A', MX + 45.4, y0 + 11, 0.9, rot=90)
        text(board, '%s  RESONANT' % n, RX + 22, y0 + 21.0, 1.0)
        text(board, 'B G S G A', RX + 8.9, y0 + 8.5, 0.9, rot=90)
        text(board, 'HV 1.5kV', RX + 40.5, y0 + 3.2, 1.0)
        text(board, 'DANGER', RX + 40.5, y0 + 18.5, 1.0)
    text(board, 'P  POWER', RX + 8, PY + 18.3, 1.2)
    text(board, '5V G 5V', RX + 8.9, PY + 10, 0.9, rot=90)
    text(board, 'ON', RX + 38.6, PY + 2.2, 0.9)


def place():
    comps, nets = read_netlist()
    update_project(nets)
    write_mousebite()
    if os.path.exists(PCB):
        os.remove(PCB)
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(2)
    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    pin2net = {(r, p): name for name, pins in nets.items() for r, p in pins}

    def where(ref):
        if ref in P_PARTS:
            x, y, r = P_PARTS[ref]
            return RX + x, PY + y, r
        if ref in M_PARTS:
            x, y, r = M_PARTS[ref]
            return MX + x, y, r
        n = int(ref.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
        idx = n // 100
        t = ref.rstrip('0123456789') + str(300 + n % 100)
        x, y, r = R_PARTS[t]
        return RX + x, RY[idx - 3] + y, r

    for ref, c in sorted(comps.items()):
        fp = load_fp(c['fp'])
        x, y, rot = where(ref)
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        fp.SetPath(pcbnew.KIID_PATH(c['path']))
        fp.SetSheetname(c['sheet'])
        if ref in FINE_PITCH:
            fp.SetLocalClearance(FromMM(0.12))
        if c['dnp']:
            fp.SetDNP(True)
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
    missing = [r for r in list(P_PARTS) + list(M_PARTS) if r not in comps]
    assert not missing, missing
    edges(board)
    silk(board)
    pcbnew.SaveBoard(PCB, board)
    print('placed %d footprints, %d nets' % (len(comps), len(nets)))


def copy_a_to_bc(board):
    """Resonant boards B and C get exactly the routing of A."""
    def region(i):
        return (OX + RX, OY + RY[i], OX + RX + RW, OY + RY[i] + RH)

    def inside(t, r):
        x, y = ToMM(t.GetStart().x), ToMM(t.GetStart().y)
        return r[0] - 0.1 <= x <= r[2] + 0.1 and r[1] - 0.1 <= y <= r[3] + 0.1

    tracks = list(board.GetTracks())
    for i in (1, 2):
        for t in [t for t in tracks if inside(t, region(i))]:
            board.Remove(t)
    src = [t for t in tracks if inside(t, region(0))]
    byname = board.GetNetsByName()
    count = 0
    for i, tag in ((1, 'B'), (2, 'C')):
        dy = FromMM(RY[i])
        for t in src:
            c = t.Duplicate()
            c.Move(VECTOR2I(0, dy))
            new = t.GetNetname().replace('/A_resonant/', '/%s_resonant/' % tag)
            new = re.sub(r'([A-Z]+)3(\d\d)\b', lambda m: '%s%d%s' % (m.group(1), i + 3, m.group(2)), new)
            assert byname.has_key(new), new
            c.SetNet(byname[new])
            board.Add(c)
            count += 1
    print('copied %d track items from A to B and C' % count)


def zone(board, net, x1, y1, x2, y2, layers):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetNet(board.GetNetsByName()[net])
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        ol.Append(FromMM(OX + x), FromMM(OY + y))
    z.SetMinThickness(FromMM(0.25))
    z.SetLocalClearance(FromMM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(0)
    board.Add(z)
    return z


def finish():
    board = pcbnew.LoadBoard(PCB)
    for t in list(board.GetTracks()):
        board.Remove(t)
    for z in list(board.Zones()):
        board.Remove(z)
    classes = {p['pattern']: p['netclass'] for p in json.load(open(PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
    rects = board_rects()
    skip = lambda name: '/B_resonant/' in name or '/C_resonant/' in name or re.search(r'-\([A-Z]+[45]\d\d-', name) is not None
    is_gnd = lambda name: name.startswith('GND') or name.endswith('/GND')
    first, best = set(), None
    for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '14'))):
        r = Router(board, OX, OY, rects, classes, skip, LIGHT_PINS)
        failed = r.run(first, last=is_gnd, seed=attempt)
        hard = [f for f in failed if not is_gnd(f[0])]       # GND gaps are usually closed by the pour
        print('attempt %d: %d tracks, %d vias, failed: %d signal %s, %d GND' % (
            attempt, len(r.tracks), len(r.vias), len(hard), hard, len(failed) - len(hard)))
        sys.stdout.flush()
        if best is None or (len(hard), len(failed)) < (len(best[1]), len(best[2])):
            best = (r, hard, failed)
        if not failed:
            break
        first |= set(hard)
    r = best[0]
    # GND pads the router could not reach get their own via to the pour on the other side
    for netname in sorted({f[0] for f in best[2] if is_gnd(f[0])}):
        keys = {k for f in best[2] if f[0] == netname for k in f[1:]}
        print('fanout %s: %d of %d pads' % (netname, r.fanout(netname, keys), len(keys)))
    n = r.stitch('GND_M', (MX, 0, MX + MW, H)) + r.stitch('GND_P', (RX, PY, RX + RW, PY + PH))
    n += r.stitch('/A_resonant/GND', (RX, RY[0], RX + R_GND_X, RY[0] + RH), pitch=3.0)
    print('stitching vias:', n)
    r.write()
    copy_a_to_bc(board)
    both = (pcbnew.F_Cu, pcbnew.B_Cu)
    m = 0.4
    zone(board, 'GND_M', MX + m, m, MX + MW - m, H - m, both)
    zone(board, 'GND_P', RX + m, PY + m, RX + RW - m, PY + PH - m, both)
    for i, tag in enumerate('ABC'):
        zone(board, '/%s_resonant/GND' % tag, RX + m, RY[i] + m, RX + R_GND_X, RY[i] + RH - m, both)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print('saved', PCB)


if __name__ == '__main__':
    for step in (['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]):
        {'place': place, 'finish': finish}[step]()
