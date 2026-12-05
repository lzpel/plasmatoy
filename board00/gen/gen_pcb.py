"""Build board.kicad_pcb (panel of 5 boards) from the schematic netlist.

Run with KiCad's own Python (it has pcbnew):
    <kicad>/bin/python.exe gen/gen_pcb.py           -> place, then finish
      place:  footprints, nets, outline, mouse bites, silkscreen (always starts from an empty board)
      finish: route (gen/router.py), copy A's routing to B/C, pour GND zones

Panel (mm):   P 24x94 | M 46x94 | A, B, C 47x30 each, stacked.  2 mm routed gaps, mouse-bite tabs.
"""
import json
import os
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
PW, MW, RW = 24.0, 46.0, 47.0
H, RH = 94.0, 30.0
PX, MX, RX = 0.0, PW + GAP, PW + GAP + MW + GAP
RY = [0.0, RH + GAP, 2 * (RH + GAP)]
PANEL_W = RX + RW

# ---------------------------------------------------------------- placement (local mm, rotation deg)
P_PARTS = {
    'J101': (12, 89.7, 0), 'F101': (6, 81, 90), 'D101': (12, 80.6, 90), 'C101': (6, 75.5, 0),
    'U101': (7, 70, 0), 'R108': (13.5, 67.5, 0), 'R101': (13.5, 69.3, 180), 'C102': (13.5, 71.1, 0),
    'R102': (13.5, 72.9, 0), 'D103': (5, 64.8, 0), 'R103': (9, 64.8, 0), 'J102': (20, 75, 0),
    'L101': (5.5, 58.5, 90), 'U102': (12.5, 58.5, 0), 'U103': (19, 62.5, 0), 'C106': (17.5, 57.5, 0),
    'C107': (12.5, 62.6, 0), 'D102': (8, 51, 0), 'R104': (16, 50.2, 0), 'R105': (16, 52, 0),
    'C103': (6, 46.5, 0), 'C104': (12, 46.5, 0), 'Q101': (8, 41.5, 0), 'R106': (13.5, 40.2, 0),
    'C105': (13.5, 42, 0), 'R107': (13.5, 43.8, 0), 'SW101': (3.6, 34, 270),
}
M_PARTS = {
    'U201': (13.5, 28.5, 0), 'R221': (27.3, 31, 90),
    'J201': (4.5, 75, 0), 'J205': (4.5, 62, 0), 'C201': (15.5, 61.5, 0), 'C202': (12.5, 68, 0),
    'R220': (18.5, 67.2, 0), 'D210': (18.5, 69, 0), 'D201': (12.5, 71.5, 0), 'C203': (18.5, 71.8, 0),
    'U202': (11.5, 76, 0), 'C204': (16, 75.2, 0), 'C205': (16, 77, 0),
    'U203': (11.5, 81.5, 0), 'U204': (18, 81.5, 0), 'C207': (11.5, 84.6, 0), 'C208': (18, 84, 0),
    'RV201': (5, 88, 0), 'R204': (11.5, 87.5, 0), 'C206': (11.5, 89.5, 0),
}
CX = 31.5
for cy, (u, cb, ca, ri, ra, rb, j, d, rs, cs) in zip((15, 47, 79), (
        ('U205', 'C211', 'C210', 'R211', 'R205', 'R206', 'J202', 'D203', 'R214', 'C216'),
        ('U206', 'C213', 'C212', 'R212', 'R207', 'R208', 'J203', 'D204', 'R215', 'C217'),
        ('U207', 'C215', 'C214', 'R213', 'R209', 'R210', 'J204', 'D205', 'R216', 'C218'))):
    M_PARTS.update({
        u: (CX, cy, 0), cb: (CX + 1.5, cy + 4.3, 180), ca: (CX + 1.5, cy + 6.4, 180),
        ri: (CX - 2.88, cy + 4.3, 270), ra: (CX - 1.5, cy - 4.0, 0), rb: (CX - 1.5, cy - 5.8, 0),
        j: (42, cy, 0), d: (CX - 1.5, cy + 10.5, 0), rs: (CX + 3.0, cy + 9.6, 0), cs: (CX + 3.0, cy + 11.4, 0)})
R_PARTS = {       # template refs (3xx); 4xx/5xx reuse the same positions
    'J301': (4.5, 15, 0), 'C301': (9, 4.2, 90), 'T301': (27.5, 9.5, 180), 'J302': (43.5, 20.5, 0),
    'C302': (37.5, 25, 180), 'R301': (12, 17.6, 0), 'D301': (19, 18.4, 0), 'D302': (12, 20.6, 0),
    'C303': (12, 23.4, 0), 'R302': (16, 23.4, 0), 'R303': (12, 25.6, 0),
}
R_GND_X = 14.5      # GND pour on resonant boards only on the low-voltage end (x < this)

# tabs: (x, y, vertical_gap?) panel coordinates of tab centres, 5 mm long
TABS_V = [(PW + GAP / 2, y) for y in (10, 40, 88)] + \
         [(RX - GAP / 2, y) for y in (4, 26, 36, 58, 68, 90)]
TABS_H = [(RX + x, RY[i] - GAP / 2) for i in (1, 2) for x in (8, 28)]
TAB = 5.0

POWER_PINS = ['J101.A4', 'F101.2', 'L101.2', 'D102.1', 'Q101.3', 'U103.3',
              'J201.1', 'J201.3', 'U201.39',
              'U205.6', 'U205.8', 'U206.6', 'U206.8', 'U207.6', 'U207.8',
              'J301.1', 'J301.5', 'T301.2', 'J401.1', 'J401.5', 'T401.2', 'J501.1', 'J501.5', 'T501.2']
HV_PINS = ['T301.7', 'T401.7', 'T501.7']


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
            path=sp.get('tstamps') + c.findtext('tstamps'), sheet=sp.get('names'),
            dnp='dnp' in props)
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
    power = dict(base, name='Power', track_width=0.6, via_diameter=0.8, via_drill=0.4, priority=0)
    hv = dict(base, name='HV', clearance=2.5, track_width=0.4, priority=1)
    pin2net = {'%s.%s' % (r, p): name for name, pins in nets.items() for r, p in pins}
    pats = [{'netclass': 'Power', 'pattern': pin2net[p]} for p in POWER_PINS]
    pats += [{'netclass': 'HV', 'pattern': pin2net[p]} for p in HV_PINS]
    d['net_settings']['classes'] = [base, power, hv]
    d['net_settings']['netclass_patterns'] = pats
    rules = d['board']['design_settings']['rules']
    rules.update(min_copper_edge_clearance=0.3, min_hole_to_hole=0.25, min_track_width=0.2,
                 min_clearance=0.15, min_via_diameter=0.5, min_through_hole_diameter=0.3)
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


def edges(board):
    ps = pcbnew.SHAPE_POLY_SET()

    def rect(x1, y1, x2, y2):
        ps.NewOutline()
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            ps.Append(FromMM(OX + x), FromMM(OY + y))

    rect(PX, 0, PX + PW, H)
    rect(MX, 0, MX + MW, H)
    for y in RY:
        rect(RX, y, RX + RW, y + RH)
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
    text(board, 'P  POWER', PX + 12, 3, 1.3)
    text(board, 'plasmatoy 20261206', PX + 2.2, 15, 1.0, rot=90)
    text(board, 'ON', PX + 8.5, 31.5, 1.0)
    text(board, '9V G 5V G 9V', PX + 15.2, 75, 0.9, rot=90)
    text(board, 'M  CONTROL', MX + 36, 3, 1.3)
    text(board, '9V G 5V G 9V', MX + 9.2, 75, 0.9, rot=90)
    text(board, 'UART T G R', MX + 9.2, 62, 0.9, rot=90)
    text(board, 'FREQ', MX + 5, 92.6, 0.9)
    for i, (n, cy) in enumerate(zip('ABC', (15, 47, 79))):
        text(board, 'CH%d' % (i + 1), MX + 42, cy - 8.2, 1.0)
        text(board, 'A G S G B', MX + 37.4, cy, 0.9, rot=90)
        y0 = RY[i]
        text(board, '%s  RESONANT' % n, RX + 24, y0 + 27.6, 1.3)
        text(board, 'A G S G B', RX + 9.2 - 0.3, y0 + 15, 0.9, rot=90)
        text(board, 'HV 1.5kV', RX + 41.5, y0 + 28, 1.1)
        text(board, 'DANGER', RX + 41.5, y0 + 16.6, 1.0)


def place():
    comps, nets = read_netlist()
    classes = update_project(nets)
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
            return PX + x, y, r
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
        if ref == 'U204':            # 0.5 mm pitch: pad gap is below the default clearance
            fp.SetLocalClearance(FromMM(0.12))
        if c['dnp']:
            fp.SetDNP(True)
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
    nets = {n.GetNetname(): n for n in board.GetNetInfo().NetsByName().values()} if False else None
    byname = board.GetNetsByName()
    count = 0
    for i, tag in ((1, 'B'), (2, 'C')):
        dy = FromMM(RY[i])
        for t in src:
            c = t.Duplicate()
            c.Move(VECTOR2I(0, dy))
            name = t.GetNetname()
            new = name.replace('/A_resonant/', '/%s_resonant/' % tag)
            for a, b in (('301', '%d01' % (i + 3)), ('302', '%d02' % (i + 3))):
                new = new.replace('T' + a, 'T%s' % b).replace('C' + a, 'C%s' % b).replace('J' + a, 'J%s' % b)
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
    rects = [(PX, 0, PX + PW, H), (MX, 0, MX + MW, H)] + [(RX, y, RX + RW, y + RH) for y in RY]
    skip = lambda name: '/B_resonant/' in name or '/C_resonant/' in name
    first, best = set(), None
    for attempt in range(8):
        r = Router(board, OX, OY, rects, classes, skip)
        failed = r.run(first)
        print('attempt %d: %d tracks, %d vias, failed: %s' % (attempt, len(r.tracks), len(r.vias), failed))
        if best is None or len(failed) < len(best[1]):
            best = (r, failed)
        if not failed:
            break
        first |= set(failed)
    best[0].write()
    copy_a_to_bc(board)
    both = (pcbnew.F_Cu, pcbnew.B_Cu)
    m = 0.4
    zone(board, 'GND_P', PX + m, m, PX + PW - m, H - m, both)
    zone(board, 'GND_M', MX + m, m, MX + MW - m, H - m, both)
    for i, tag in enumerate('ABC'):
        zone(board, '/%s_resonant/GND' % tag, RX + m, RY[i] + m, RX + R_GND_X, RY[i] + RH - m, both)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print('saved', PCB)


if __name__ == '__main__':
    for step in (['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]):
        {'place': place, 'finish': finish}[step]()
