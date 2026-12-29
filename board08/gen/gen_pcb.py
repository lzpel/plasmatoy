import importlib.util
import json
import os
import re
import sys
from typing import Any


def main() -> None:
	steps = ['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]
	for step in steps:
		{'place': place, 'finish': finish}[step]()


def load_base() -> tuple[Any, dict[str, Any]]:
	import pcbnew
	out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
	b1_gen = os.path.join(os.path.dirname(out), 'board01', 'gen')
	spec = importlib.util.spec_from_file_location('board01_pcb', os.path.join(b1_gen, 'gen_pcb.py'))
	assert spec is not None and spec.loader is not None
	base = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(base)
	gap_v, gap_h = 2.0, 1.6
	cw, rw, rh, ph = 14.0, 84.0, 27.4, 13.0  # 合計 100.0 x 100.0 mm。board07 より C を 6 mm 狭め、共振基板を 6 mm 広げた (高圧側にインダクタ 4 個を並べるため)
	dx = 6.0  # 給電基板は J102 以外を board07 の位置から右へずらす (USB-C を右端に保つ)
	rx = cw + gap_v
	ry = [0.0, rh + gap_h, 2 * (rh + gap_h)]
	py = 3 * (rh + gap_h)
	h = py + ph
	base.OUT = out
	base.WORK = os.environ.get('PCB_WORK', out)
	base.PCB = os.path.join(out, 'board.kicad_pcb')
	base.PRO = os.path.join(out, 'board.kicad_pro')
	base.GAP = gap_v
	base.board_rects = lambda: [(0.0, 0.0, cw, h)] + [(rx, y, rx + rw, y + rh) for y in ry] + [(rx, py, rx + rw, h)]
	base.TABS_V = [(cw + gap_v / 2, y) for y in (4.5, 22.9, 33.5, 51.9, 62.5, 80.9, py + 6.5)]  # ミシン目は C 境界のみ (フォーク形状)
	base.TABS_H = []  # 水平スリットは全切断
	base.FINE_PITCH = ('J101', 'U101')
	base.POWER_PINS = [
		'J101.A4', 'F101.2', 'Q101.3', 'L101.2', 'D103.1', 'J201.1',
		'J210.2', 'J220.2', 'J230.2',
	] + [p % i for i in (3, 4, 5) for p in ('J%d01.1', 'Q%d01.2', 'L%d01.2', 'C%d04.1')]  # V+、SW、SL、X (一次電流 2 Arms の経路)
	base.HV_PINS = [p % i for i in (3, 4, 5) for p in ('T%d01.9', 'T%d01.10', 'L%d02.2', 'L%d03.2', 'L%d04.2', 'L%d05.2')]  # MID、H0、H1、H2、H3、HV
	cfg = dict(
		pcbnew=pcbnew, out=out, cw=cw, rw=rw, rh=rh, ph=ph, rx=rx, ry=ry, py=py, h=h, dx=dx,
		ret_pins=[p % i for i in (3, 4, 5) for p in ('C%d05.2',)],  # HY: C5 の帰り。高圧の隣 (C5 のパッド間 1.8 mm) に来るので別クラス
		light_pins=['U101.1', 'C101.1', 'R101.1', 'R106.1', 'U102.4', 'U102.2', 'R301.1', 'D302.2', 'T302.4'],
		usb_first=[
			('Net-(U101-DP)', 'J101.A6', 'J101.B6'),
			('Net-(U101-DM)', 'J101.A7', 'J101.B7'),
			('Net-(U101-DP)', 'U101.2', 'J101.A6'),
			('Net-(U101-DM)', 'U101.3', 'J101.A7'),
			('Net-(J101-CC1)', 'U101.4', 'J101.A5'),
			('Net-(J101-CC2)', 'U101.5', 'J101.B5'),
		],
		usb_keep=[
			('Net-(J101-CC2)', 0, [(62.75, py + 5.25), (63.5, py + 5.25), (63.5, py + 3.75), (67.75, py + 3.75), (67.75, py + 4.75), (69.25, py + 4.75)]),
			('Net-(J101-CC1)', 0, [(62.75, py + 5.75), (64.75, py + 5.75), (64.75, py + 5.0)]),
			('Net-(J101-CC1)', 1, [(64.75, py + 5.0), (64.75, py + 8.25), (67.5, py + 8.25)]),
			('Net-(J101-CC1)', 0, [(67.5, py + 8.25), (67.5, py + 7.75), (69.25, py + 7.75)]),
			('Net-(U101-DP)', 0, [(70.0, py + 6.75), (70.75, py + 6.75), (70.75, py + 5.75), (66.5, py + 5.75)]),
			('Net-(U101-DM)', 0, [(62.75, py + 6.25), (69.25, py + 6.25)]),
			('Net-(U101-DM)', 0, [(68.5, py + 6.25), (68.5, py + 7.25), (69.25, py + 7.25)]),
			('/P_power/VBUS', 0, [(62.75, py + 7.25), (63.25, py + 7.25), (63.25, py + 8.25)]),
		],
		usb_via=[
			('Net-(J101-CC1)', 64.75, py + 5.0),
			('Net-(J101-CC1)', 67.5, py + 8.25),
		],
	)
	return base, cfg


def placements(cfg: dict[str, Any]) -> tuple[dict[str, tuple[float, float, float]], dict[str, tuple[float, float, float]], dict[str, tuple[float, float, float]]]:
	cw, ry, py, dx = cfg['cw'], cfg['ry'], cfg['py'], cfg['dx']
	p_parts: dict[str, tuple[float, float, float]] = {
		'J101': (73.7 + dx, 6.5, 90),  # USB-C 右端露出
		'U101': (61.0 + dx, 6.25, 180),  # HUSB238
		'C101': (63.5 + dx, 2.0, 0),
		'F101': (59.2 + dx, 10.5, 0),
		'SW101': (55.2 + dx, 2.2, 180),  # 主電源スライドスイッチ
		'D101': (52.4 + dx, 10.2, 0),  # SMBJ24CA
		'R101': (48.4 + dx, 4.6, 0),
		'R102': (48.4 + dx, 6.8, 0),
		'Q101': (44.0 + dx, 3.8, 0),  # AO3401A x2 並列
		'Q102': (44.0 + dx, 9.2, 0),
		'C103': (39.4 + dx, 6.5, 90),  # 22u 35V
		'L101': (33.2 + dx, 6.5, 180),  # 33u 3A
		'U102': (21.2 + dx, 6.5, 0),  # XL6008E1
		'D103': (12.4 + dx, 3.2, 180),  # SS54
		'C109': (12.4 + dx, 9.6, 0),  # 22u 35V
		'R106': (7.4 + dx, 4.2, 90),  # 68k
		'R107': (7.4 + dx, 8.8, 90),  # 4.7k
		'J102': (3.0, 1.42, 0),
	}
	cx = cw - 3.0
	c_parts: dict[str, tuple[float, float, float]] = {
		'J201': (cx, py + 1.42, 0),
	}
	for n, y in zip((1, 2, 3), ry):
		c_parts['J2%d1' % n] = (cx, y + 8.6, 0)
		c_parts['J2%d0' % n] = (3.6, y + 12.0, 90)
	r_parts: dict[str, tuple[float, float, float]] = {
		'J301': (3.0, 8.6, 0),
		'R301': (7.0, 2.0, 0),  # バイアス 10k (V+ - GN)
		'C302': (7.0, 4.6, 0),  # GN - VG 100n
		'C303': (7.0, 7.2, 0),  # VG - GP 100n
		'R302': (7.0, 9.8, 0),  # バイアス 10k (GP - GND)
		'Q303': (11.4, 3.0, 0),  # ダイオード接続の N (しきい値追従)
		'Q304': (11.4, 7.6, 0),  # ダイオード接続の P
		'D301': (16.6, 2.7, 0),  # BZT52C3V3 x2 (VG - Z - SW)
		'D302': (16.6, 5.9, 0),
		'C304': (22.0, 6.4, 180),  # 直流阻止 100n C0G (1206)。X 側を T301 の 2,3 番へ向ける
		'T302': (19.0, 12.4, 180),  # 帰還 CT。HY と SW のパッドを T301 側 (右) にする
		'C301': (7.6, 21.4, 90),  # 入力 4.7u 50V (1206)
		'Q301': (12.6, 18.4, 180),  # 上側 N-MOS (AO3400A)
		'Q302': (12.6, 23.8, 180),  # 下側 P-MOS (AO3401A)
		'L301': (20.3, 21.4, 0),  # 一次側の直列 2.2u (SL を T301 の 4,5 番へ)
		'T301': (42.0, 13.7, 270),  # XREFD25-S251005: 一次が左 (x=27.35)、二次が右 (x=56.65)。10 番 (H0) が右上、6 番 (GND) が右下
		'L302': (63.6, 4.4, 0),  # 高圧直列 1.5m x4。電位は左下が低く右へ行くほど高い
		'L303': (69.6, 13.2, 0),
		'L304': (75.6, 4.4, 0),
		'L305': (79.6, 13.2, 0),
		'C305': (71.6, 22.6, 180),  # 12p 2kV (1206)。HV 側を J302 へ向ける
		'J302': (79.0, 22.6, 0),  # HV M3
		'J303': (63.6, 22.6, 0),  # HV GND M3 (J302 とパッド間 9.4 mm)
	}
	return p_parts, c_parts, r_parts


def manual_tracks() -> list[tuple[str, int, list[Any], float]]:  # 共振基板 1 の手配線 (ネット名、層 0=表 1=裏、経由点、幅)。点は基板内座標か (部品, パッド)
	return [
		('MID', 0, [(57.9, 8.7), (57.9, 18.7)], 0.5),  # T301 の 9 番 - 7 番 (8 番は空き)
		('H0', 0, [('T301', '10'), ('L302', '1')], 0.5),
		('H1', 0, [('L302', '2'), ('L303', '1')], 0.5),
		('H2', 0, [('L303', '2'), ('L304', '1')], 0.5),
		('H3', 0, [('L304', '2'), ('L305', '1')], 0.5),
		('HV', 0, [('L305', '2'), ('J302', '1'), ('C305', '1')], 0.5),
		('HY', 0, [('C305', '2'), (70.125, 26.4)], 0.25),  # C5 の帰りは裏面で T301 の下を通して T302 へ戻す
		('HY', 1, [(70.125, 26.4), (25.0, 26.4), (25.0, 16.2)], 0.25),
		('HY', 0, [(25.0, 16.2), (23.6, 14.0), ('T302', '1')], 0.25),
	]


def manual_vias() -> list[tuple[str, float, float]]:
	return [('HY', 70.125, 26.4), ('HY', 25.0, 16.2)]


def silk(base: Any, cfg: dict[str, Any], board: Any) -> None:
	cw, rx, ry, py = cfg['cw'], cfg['rx'], cfg['ry'], cfg['py']
	cx = cw - 3.0
	text = base.text
	for dy, label, z in ((2.0, 'C DIST', 0.9), (3.8, 'plasmatoy', 0.75), (5.4, 'board08', 0.75)):
		text(board, label, 4.2, py + dy, z)
	for i in range(3):
		y = ry[i]
		text(board, 'V+ - G - V+', cx - 2.8, y + 13.7, 0.68, rot=90)
		text(board, 'V+', 4.9, y + 9.8, 0.9)
		text(board, 'V+ - G - V+', rx + 5.2, y + 13.7, 0.55, rot=90)
		text(board, 'GND', rx + 63.6, y + 18.4, 0.9)
		text(board, 'HV', rx + 76.2, y + 18.8, 0.9)
		text(board, 'HIGH VOLTAGE', rx + 70.6, y + 20.0, 0.7)
	text(board, 'P 20V XL6008', rx + 33.2 + cfg['dx'], py + 1.1, 0.8)
	text(board, 'ON OFF', rx + 55.2 + cfg['dx'], py + 0.9, 0.75)
	text(board, 'V+ - G - V+', cx - 2.8, py + 6.5, 0.75, rot=90)
	text(board, 'V+ - G - V+', rx + 4.7, py + 6.5, 0.55, rot=90)


def project(base: Any, cfg: dict[str, Any], nets: dict[str, list[tuple[str, str]]]) -> None:
	base.update_project(nets)
	with open(base.PRO, encoding='utf-8') as fh:
		d = json.load(fh)
	classes = d['net_settings']['classes']
	for c in classes:
		if c['name'] == 'HV':
			c['clearance'] = 1.2  # 高圧どうし (インダクタの両端 1.5 mm、T301 の隣のピン 3.2 mm)。低圧との 2.5 mm は board.kicad_dru で課す
			c['track_width'] = 0.5
	classes.append(dict(classes[0], name='HVRET', priority=2))
	pin2net = {'%s.%s' % (r, p): name for name, pins in nets.items() for r, p in pins}
	d['net_settings']['netclass_patterns'] += [{'netclass': 'HVRET', 'pattern': pin2net[p]} for p in cfg['ret_pins']]
	with open(base.PRO, 'w', encoding='utf-8') as fh:
		json.dump(d, fh, indent=2, ensure_ascii=False)
	rule = '(version 1)\n(rule "HV to low voltage"\n\t(condition "A.NetClass == \'HV\' && B.NetClass != \'HV\' && B.NetClass != \'HVRET\'")\n\t(constraint clearance (min 2.5mm)))\n'
	with open(os.path.join(cfg['out'], 'board.kicad_dru'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(rule)


def place() -> None:
	base, cfg = load_base()
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM, VECTOR2I
	p_parts, c_parts, r_parts = placements(cfg)
	comps, nets = base.read_netlist()
	project(base, cfg, nets)
	base.write_mousebite()
	if os.path.exists(base.PCB):
		os.remove(base.PCB)
	board = pcbnew.NewBoard(base.PCB)
	board.SetCopperLayerCount(2)
	netinfo = {}
	for name in nets:
		netinfo[name] = pcbnew.NETINFO_ITEM(board, name)
		board.Add(netinfo[name])
	pin2net = {(r, p): name for name, pins in nets.items() for r, p in pins}

	def where(ref: str) -> tuple[float, float, float]:
		if ref in p_parts:
			x, y, r = p_parts[ref]
			return cfg['rx'] + x, cfg['py'] + y, r
		if ref in c_parts:
			return c_parts[ref]
		m = re.match(r'([A-Z]+)(\d+)$', ref)
		assert m is not None, ref
		kind, num = m.groups()
		x, y, r = r_parts['%s3%s' % (kind, num[1:])]
		return cfg['rx'] + x, cfg['ry'][int(num[0]) - 3] + y, r

	for ref, c in sorted(comps.items()):
		fp = base.load_fp(c['fp'])
		x, y, rot = where(ref)
		fp.SetReference(ref)
		fp.SetValue(c['value'])
		fp.SetPosition(base.P(x, y))
		fp.SetOrientationDegrees(rot)
		fp.SetPath(pcbnew.KIID_PATH(c['path']))
		fp.SetSheetname(c['sheet'])
		if ref in base.FINE_PITCH:
			fp.SetLocalClearance(FromMM(0.12))
		if c['lcsc']:
			fp.SetField('LCSC', c['lcsc'])
			fp.GetField('LCSC').SetVisible(False)
		fp.Reference().SetTextSize(VECTOR2I(FromMM(0.75), FromMM(0.75)))
		fp.Reference().SetTextThickness(FromMM(0.12))
		if ref in ('J302', 'J303', 'J402', 'J403', 'J502', 'J503', 'SW101'):
			fp.Reference().SetVisible(False)
		for pad in fp.Pads():
			name = pin2net.get((ref, pad.GetNumber()))
			if name:
				pad.SetNet(netinfo[name])
		board.Add(fp)
	missing = [r for r in list(p_parts) + list(c_parts) + list(r_parts) if r not in comps]
	assert not missing, missing
	base.edges(board)
	silk(base, cfg, board)
	pcbnew.SaveBoard(base.PCB, board)
	print('placed %d footprints (%d with LCSC), %d nets -> %s' % (len(comps), sum(1 for c in comps.values() if c['lcsc']), len(nets), base.PCB))


def manual_points(base: Any, cfg: dict[str, Any], board: Any) -> list[tuple[str, int, list[tuple[float, float]], float]]:  # (部品, パッド) を基板内座標 (面付け座標) に直す
	from pcbnew import ToMM
	pads = {(fp.GetReference(), p.GetNumber()): (ToMM(p.GetPosition().x) - base.OX, ToMM(p.GetPosition().y) - base.OY) for fp in board.GetFootprints() for p in fp.Pads()}
	out = []
	for name, layer, pts, width in manual_tracks():
		xy = [pads[p] if isinstance(p[0], str) else (cfg['rx'] + p[0], cfg['ry'][0] + p[1]) for p in pts]
		out.append(('/R1/' + name, layer, xy, width))
	return out


def stamp_manual(base: Any, cfg: dict[str, Any], board: Any, r: Any, classes: dict[str, str]) -> None:  # 手配線の場所を自動配線に塞いで見せる。高圧からは 2.5 mm、それ以外は 0.2 mm 離す
	from router import G
	for name, layer, xy, width in manual_points(base, cfg, board):
		cl = 2.5 if classes.get(name) == 'HV' else 0.2
		layers = (0, 1) if classes.get(name) == 'HV' else (layer,)  # 高圧は裏面にも他の配線を通さない
		for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
			n = int(max(abs(x2 - x1), abs(y2 - y1)) / (G / 2)) + 1
			for k in range(n + 1):
				i, j = r.ij(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n)
				for l in layers:
					r.stamp(r.netid[name], r.idx(l, i, j), width / 2, cl)
	for name, x, y in manual_vias():
		for l in (0, 1):
			r.stamp(r.netid['/R1/' + name], r.idx(l, *r.ij(cfg['rx'] + x, cfg['ry'][0] + y)), 0.3, 0.2)


def route_manual(base: Any, cfg: dict[str, Any], board: Any) -> None:
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM
	byname = board.GetNetsByName()
	for name, layer, xy, width in manual_points(base, cfg, board):
		for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
			seg = pcbnew.PCB_TRACK(board)
			seg.SetLayer(pcbnew.B_Cu if layer else pcbnew.F_Cu)
			seg.SetStart(base.P(x1, y1))
			seg.SetEnd(base.P(x2, y2))
			seg.SetWidth(FromMM(width))
			seg.SetNet(byname[name])
			board.Add(seg)
	for name, x, y in manual_vias():
		via = pcbnew.PCB_VIA(board)
		via.SetPosition(base.P(cfg['rx'] + x, cfg['ry'][0] + y))
		via.SetWidth(pcbnew.F_Cu, FromMM(0.6))
		via.SetDrill(FromMM(0.3))
		via.SetNet(byname['/R1/' + name])
		board.Add(via)


def copy_1_to_23(base: Any, cfg: dict[str, Any], board: Any) -> None:
	from pcbnew import FromMM, ToMM, VECTOR2I
	byname = board.GetNetsByName()
	src = [t for t in board.GetTracks() if ToMM(t.GetStart().x) - base.OX > cfg['rx'] - 0.1 and ToMM(t.GetStart().y) - base.OY < cfg['rh'] + 0.1]
	for i in (1, 2):
		for t in src:
			c = t.Duplicate()
			c.Move(VECTOR2I(0, FromMM(cfg['ry'][i])))
			new = t.GetNetname().replace('/R1/', '/R%d/' % (i + 1))
			new = re.sub(r'([A-Z]+)3(\d\d)\b', lambda m: '%s%d%s' % (m.group(1), i + 3, m.group(2)), new)
			assert byname.has_key(new), new
			c.SetNet(byname[new])
			board.Add(c)
	print('copied %d track items from R1 to R2 and R3' % len(src))


def zone_poly(base: Any, cfg: dict[str, Any], board: Any, net: str, pts: list[tuple[float, float]], layer: int) -> None:
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM
	z = pcbnew.ZONE(board)
	ls = pcbnew.LSET()
	ls.AddLayer(layer)
	z.SetLayerSet(ls)
	z.SetNet(board.GetNetsByName()[net])
	ol = z.Outline()
	ol.NewOutline()
	for x, y in pts:
		ol.Append(FromMM(base.OX + x), FromMM(base.OY + y))
	z.SetMinThickness(FromMM(0.25))
	z.SetLocalClearance(FromMM(0.3))
	z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
	z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
	z.SetAssignedPriority(0)
	board.Add(z)


def finish() -> None:
	base, cfg = load_base()
	pcbnew = cfg['pcbnew']
	from router import Router
	board = pcbnew.LoadBoard(base.PCB)
	assert not list(board.GetTracks()) and not list(board.Zones()), 'run place first'
	with open(base.PRO, encoding='utf-8') as fh:
		classes = {p['pattern']: p['netclass'] for p in json.load(fh)['net_settings']['netclass_patterns']}
	manual = {'/R1/' + t[0] for t in manual_tracks()}
	skip = lambda name: '/R2/' in name or '/R3/' in name or re.search(r'-\([A-Z]+[45]\d\d-', name) is not None or name in manual
	is_gnd = lambda name: name.startswith('GND') or name.endswith('/GND')
	first, best = set(cfg['usb_first']), None
	rx, dx = cfg['rx'], cfg['dx']
	for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '14'))):
		r = Router(board, base.OX, base.OY, base.board_rects(), classes, skip, cfg['light_pins'])
		from router import G
		for name, layer, pts in cfg['usb_keep']:
			pts2 = [(x + rx + dx, y) for x, y in pts]
			for (x1, y1), (x2, y2) in zip(pts2, pts2[1:]):
				for k in range(int(round((abs(x2 - x1) + abs(y2 - y1)) / G)) + 1):
					i, j = r.ij(x1 + G * k * ((x2 > x1) - (x2 < x1)), y1 + G * k * ((y2 > y1) - (y2 < y1)))
					r.stamp(r.netid[name], r.idx(layer, i, j), 0.125, 0.2)
		for name, vx, vy in cfg['usb_via']:
			for layer in (0, 1):
				r.stamp(r.netid[name], r.idx(layer, *r.ij(vx + rx + dx, vy)), 0.3, 0.2)
		stamp_manual(base, cfg, board, r, classes)
		failed = r.run(first, last=is_gnd, seed=attempt)
		hard = [f for f in failed if not is_gnd(f[0])]
		print('attempt %d: %d tracks, %d vias, failed: %d signal %s, %d GND' % (attempt, len(r.tracks), len(r.vias), len(hard), hard, len(failed) - len(hard)), flush=True)
		if best is None or (len(hard), len(failed)) < (len(best[1]), len(best[2])):
			best = (r, hard, failed)
		if not failed:
			break
		first = (first | set(hard)) if attempt % 2 == 0 else set(cfg['usb_first'])
	assert best is not None
	r = best[0]
	for netname in sorted({f[0] for f in best[2] if is_gnd(f[0])}):
		keys = {k for f in best[2] if f[0] == netname for k in f[1:]}
		print('fanout %s: %d of %d pads' % (netname, r.fanout(netname, keys), len(keys)))
	n = r.stitch('GND_C', (0, 0, cfg['cw'], cfg['h']))
	n += r.stitch('GND_P', (rx + 4.5, cfg['py'], rx + cfg['rw'], cfg['h']), pitch=1.5)
	n += r.stitch('/R1/GND', (rx, 0, rx + 24.5, cfg['rh']), pitch=3.0)
	print('stitching vias:', n)
	r.write()
	route_manual(base, cfg, board)
	copy_1_to_23(base, cfg, board)
	both = (pcbnew.F_Cu, pcbnew.B_Cu)
	m = 0.4
	base.zone(board, 'GND_C', m, m, cfg['cw'] - m, cfg['h'] - m, both)
	base.zone(board, 'GND_P', rx + 4.5, cfg['py'] + m, rx + cfg['rw'] - m, cfg['h'] - m, (pcbnew.F_Cu,))
	base.zone(board, 'GND_P', rx + 2.0, cfg['py'] + m, rx + cfg['rw'] - m, cfg['h'] - m, (pcbnew.B_Cu,))
	for i, y in enumerate(cfg['ry'], 1):  # 表は低圧部 (x<=25) だけ。裏は T*01 の下 (x<=54) と HV GND 端子の周りまで。高圧のパッドからは 5 mm 以上離れる
		base.zone(board, '/R%d/GND' % i, rx + m, y + m, rx + 25.0, y + cfg['rh'] - m, (pcbnew.F_Cu,))
		zone_poly(base, cfg, board, '/R%d/GND' % i, [(rx + m, y + m), (rx + 54.0, y + m), (rx + 54.0, y + 20.6), (rx + 67.4, y + 20.6), (rx + 67.4, y + cfg['rh'] - m), (rx + m, y + cfg['rh'] - m)], pcbnew.B_Cu)
	pcbnew.ZONE_FILLER(board).Fill(board.Zones())
	pcbnew.SaveBoard(base.PCB, board)
	print('saved', base.PCB)


if __name__ == '__main__':
	main()
