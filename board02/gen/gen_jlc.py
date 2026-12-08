"""Write the JLCPCB order files (Gerber zip, BOM, CPL) from board.kicad_pcb.

Run with KiCad's own Python:  <kicad>/bin/python.exe gen/gen_jlc.py [output folder, default output/jlcpcb]
The files that were actually ordered are kept in board02/jlcpcb/.
"""
import collections
import csv
import glob
import os
import re
import subprocess
import sys
import zipfile

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(ROOT, 'board.kicad_pcb')
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, 'output', 'jlcpcb')
CLI = os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe')
# JLCPCB's part models differ from the KiCad footprints: (footprint prefix, extra rotation deg, shift up in mm).
# Checked against pin 1 and polarity marks in JLCPCB's placement preview.  The shifts assume the part is placed at 0 deg.
FIX = [('SSOP-10', 270, 0), ('SOIC-8', 270, 0), ('SOT-23', 180, 0), ('SOT-89', 180, 0),
       ('USB_C_Receptacle_HRO', 0, 1.45), ('SW_SPDT_Shouhan_MSK12C02', 0, 0.60)]
mm = pcbnew.ToMM


def placement(fp):
    name, pos, rot = fp.GetFPID().GetUniStringLibItemName(), fp.GetPosition(), fp.GetOrientationDegrees()
    x, y = mm(pos.x), -mm(pos.y)
    if name.startswith(('PinHeader', 'PinSocket')):         # KiCad origin is pin 1, JLCPCB wants the centre
        ps = [p.GetPosition() for p in fp.Pads()]
        x = mm(min(p.x for p in ps) + max(p.x for p in ps)) / 2
        y = -mm(min(p.y for p in ps) + max(p.y for p in ps)) / 2
        return x, y, (rot + 90) % 360
    for prefix, turn, up in FIX:
        if name.startswith(prefix):
            assert not up or rot == 0, fp.GetReference()
            return x, y + up, (rot + turn) % 360
    return x, y, rot % 360


def write(name, head, rows):
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8-sig') as f:
        csv.writer(f).writerows([head] + rows)


def main():
    gerber = os.path.join(OUT, 'gerber', '')
    os.makedirs(gerber, exist_ok=True)
    for old in glob.glob(gerber + '*'):
        os.remove(old)
    subprocess.run([CLI, 'pcb', 'export', 'gerbers', '--layers', 'F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts',
                    '--subtract-soldermask', '--no-x2', '-o', gerber, PCB], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([CLI, 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '-o', gerber, PCB],
                   check=True, stdout=subprocess.DEVNULL)
    with zipfile.ZipFile(os.path.join(OUT, 'board02_gerber.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(glob.glob(gerber + '*')):
            if not p.endswith('.gbrjob'):
                z.write(p, os.path.basename(p))
    parts = {f.GetReference(): f for f in pcbnew.LoadBoard(PCB).GetFootprints() if f.HasField('LCSC') and f.GetFieldText('LCSC')}
    kinds = collections.defaultdict(list)
    for ref in sorted(parts):
        kinds[parts[ref].GetFieldText('LCSC')].append(ref)
    order = sorted(kinds.items(), key=lambda k: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', k[1][0])])
    write('bom.csv', ['Comment', 'Designator', 'Footprint', 'JLCPCB Part #'],
          [[parts[r[0]].GetValue(), ','.join(r), parts[r[0]].GetFPID().GetUniStringLibItemName(), l] for l, r in order])
    write('board02_cpl.csv', ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'],
          [[r, '%.4fmm' % x, '%.4fmm' % y, 'Top', '%g' % a] for r in sorted(parts) for x, y, a in [placement(parts[r])]])
    print('%d parts, %d types -> %s' % (len(parts), len(kinds), OUT))


if __name__ == '__main__':
    main()
