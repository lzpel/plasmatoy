import collections
import csv
import glob
import math
import os
import re
import subprocess
import sys
import zipfile
from typing import Any


def main() -> None:
	import pcbnew
	root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # board08/design
	pcb = os.path.join(root, 'board.kicad_pcb')
	out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(root, 'jlcpcb')
	cli = os.path.join(os.path.dirname(sys.executable), 'kicad-cli.exe')
	env = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(os.path.dirname(os.path.dirname(sys.executable)), 'config'))
	gerber = os.path.join(out, 'gerber', '')
	os.makedirs(gerber, exist_ok=True)
	for old in glob.glob(gerber + '*'):
		os.remove(old)
	subprocess.run(
		[cli, 'pcb', 'export', 'gerbers', '--layers', 'F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts', '--subtract-soldermask', '--no-x2', '-o', gerber, pcb],
		check=True,
		env=env,
		stdout=subprocess.DEVNULL,
	)
	subprocess.run(
		[cli, 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '-o', gerber, pcb],
		check=True,
		env=env,
		stdout=subprocess.DEVNULL,
	)
	with zipfile.ZipFile(os.path.join(out, 'board08_gerber.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
		for path in sorted(glob.glob(gerber + '*')):
			if not path.endswith('.gbrjob'):
				z.write(path, os.path.basename(path))
	parts = {f.GetReference(): f for f in pcbnew.LoadBoard(pcb).GetFootprints() if f.HasField('LCSC') and f.GetFieldText('LCSC')}
	kinds: dict[str, list[str]] = collections.defaultdict(list)
	for ref in sorted(parts):
		kinds[parts[ref].GetFieldText('LCSC')].append(ref)
	order = sorted(kinds.items(), key=lambda k: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', k[1][0])])
	write_csv(
		os.path.join(out, 'bom.csv'),
		['Comment', 'Designator', 'Footprint', 'JLCPCB Part #'],
		[[parts[refs[0]].GetValue(), ','.join(refs), parts[refs[0]].GetFPID().GetUniStringLibItemName(), lcsc] for lcsc, refs in order],
	)
	write_csv(
		os.path.join(out, 'board08_cpl.csv'),
		['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'],
		[[ref, '%.4fmm' % x, '%.4fmm' % y, 'Top', '%g' % ang] for ref in sorted(parts) for x, y, ang in [placement(pcbnew, parts[ref])]],
	)
	print('%d parts, %d types -> %s' % (len(parts), len(kinds), out))


def placement(pcbnew: Any, fp: Any) -> tuple[float, float, float]:
	mm = pcbnew.ToMM
	fix = [
		('DFN-10', 270.0, 0.0),
		('WSON-12', 270.0, 0.0),
		('SOIC-8', 270.0, 0.0),
		('SOT-23', 180.0, 0.0),
		('USB_C_Receptacle_HRO', 0.0, 1.45),
		('SW_SPDT_Shouhan_MSK12C02', 0.0, 0.60),
	]
	name, pos, rot = fp.GetFPID().GetUniStringLibItemName(), fp.GetPosition(), float(fp.GetOrientationDegrees())
	x, y = mm(pos.x), -mm(pos.y)
	if name.startswith(('PinHeader', 'PinSocket')):  # KiCad 原点は 1 番ピン、JLCPCB は全パッド中心を要求
		ps = [p.GetPosition() for p in fp.Pads()]
		x = mm(min(p.x for p in ps) + max(p.x for p in ps)) / 2
		y = -mm(min(p.y for p in ps) + max(p.y for p in ps)) / 2
		return x, y, (rot + 90.0) % 360.0
	for prefix, turn, up in fix:
		if name.startswith(prefix):
			rad = math.radians(rot)  # 基板配置角に合わせて中心シフト量を回転
			return x - up * math.sin(rad), y + up * math.cos(rad), (rot + turn) % 360.0
	return x, y, rot % 360.0


def write_csv(path: str, head: list[str], rows: list[list[str]]) -> None:
	with open(path, 'w', newline='', encoding='utf-8-sig') as f:
		csv.writer(f).writerows([head] + rows)


if __name__ == '__main__':
	main()
