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
	cw, rw, rh, ph = 20.0, 78.0, 27.4, 13.0  # 合計 100.0 x 100.0 mm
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
	base.FINE_PITCH = ('J101', 'U101', 'U102')  # 0.5 mm ピッチ USB-C / DFN-10 / WSON-12
	base.POWER_PINS = [
		'J101.A4', 'F101.2', 'Q101.5', 'L101.2', 'D103.1', 'Q104.1', 'Q104.5', 'J201.1',
	] + [p % i for i in (3, 4, 5) for p in ('J%d01.1', 'Q%d01.2', 'L%d01.1', 'L%d01.2')]
	base.HV_PINS = [p % i for i in (3, 4, 5) for p in ('T%d01.5', 'C%d08.2', 'C%d09.2', 'C%d13.2', 'C%d14.2')]  # MON・帰還両方の高圧直列ノードへ 2.5 mm 規則を適用
	cfg = dict(
		pcbnew=pcbnew, out=out, cw=cw, rw=rw, rh=rh, ph=ph, rx=rx, ry=ry, py=py, h=h,
		light_pins=['U101.1', 'C101.1', 'R101.1', 'D102.1', 'C102.1', 'C104.1', 'R110.1', 'R106.1', 'R112.1', 'C112.1', 'U102.1', 'R301.1'],
		usb_first=[
			('Net-(U101-DP)', 'J101.A6', 'J101.B6'),
			('Net-(U101-DM)', 'J101.A7', 'J101.B7'),
			('Net-(U101-DP)', 'U101.2', 'J101.A6'),
			('Net-(U101-DM)', 'U101.3', 'J101.A7'),
			('Net-(J101-CC1)', 'U101.4', 'J101.A5'),
			('Net-(J101-CC2)', 'U101.5', 'J101.B5'),
			('/P_power/PGOOD', 'U102.11', 'R109.2'),
			('/P_power/FB', 'U102.8', 'R106.2'),
			('Net-(C313-Pad2)', 'C313.2', 'C314.1'),
			('Net-(C308-Pad2)', 'C308.2', 'C309.1'),
			('/R1/HV', 'T301.5', 'C313.1'),
			('/R1/HV', 'C313.1', 'C308.1'),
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
			('/P_power/PGOOD', 0, [(34.5, py + 9.0), (36.5, py + 9.0), (36.5, py + 8.75), (37.25, py + 8.75)]),
			('/P_power/FB', 0, [(34.5, py + 10.5), (36.0, py + 10.5), (36.0, py + 11.25), (37.0, py + 11.25)]),
		],
		usb_via=[
			('Net-(J101-CC1)', 64.75, py + 5.0),
			('Net-(J101-CC1)', 67.5, py + 8.25),
			('/P_power/PGOOD', 37.25, py + 8.75),
			('/P_power/FB', 37.0, py + 11.25),
		],
		r_gnd_x=51.5,
		r_gnd_y_top=14.5,
	)
	return base, cfg


def placements(cfg: dict[str, Any]) -> tuple[dict[str, tuple[float, float, float]], dict[str, tuple[float, float, float]], dict[str, tuple[float, float, float]]]:
	cw, ry, py = cfg['cw'], cfg['ry'], cfg['py']
	p_parts: dict[str, tuple[float, float, float]] = {
		'J101': (73.7, 6.5, 90),  # USB-C を右端に露出
		'U101': (61.0, 6.25, 180),  # 0.25 mm グリッドに一致
		'C101': (63.5, 2.0, 0),
		'F101': (59.2, 10.5, 0),
		'SW101': (55.2, 2.2, 180),
		'D104': (55.8, 6.5, 0),  # V+ OK LED (U101.10-SW101.1 配線帯と十分離間)
		'R110': (52.4, 6.5, 0),
		'D101': (52.4, 10.2, 0),
		'R102': (49.7, 5.2, 90),
		'D102': (47.4, 1.5, 0),
		'Q103': (46.8, 4.7, 180),  # PGOOD バッファ (GND パッドを上側開放ベタへ向けてアイランド防止)
		'Q101': (44.8, 9.6, 180),
		'R101': (43.2, 2.0, 0),
		'C102': (43.2, 4.2, 0),
		'C103': (39.2, 2.5, 0),
		'C104': (39.2, 5.1, 0),
		'R109': (39.3, 7.2, 0),  # PGOOD プルアップ (U102 ファンアウトビアと非干渉)
		'R108': (39.3, 9.8, 0),
		'C108': (39.3, 11.6, 0),
		'L101': (32.0, 3.6, 180),
		'U102': (33.5, 9.75, 0),  # 0.25 mm グリッドに全 12 ピンを一致
		'R105': (28.1, 11.4, 0),
		'C106': (24.5, 11.4, 180),  # GND パッドを左側開放ベタへ向けてアイランド防止
		'C107': (28.1, 9.4, 180),  # GND パッドを左側開放ベタへ向けてアイランド防止
		'C105': (24.5, 9.0, 0),
		'Q102': (25.1, 5.6, 0),
		'R104': (21.3, 9.6, 90),
		'D103': (23.8, 1.8, 0),
		'R107': (22.2, 5.5, 90),
		'R106': (20.5, 5.5, 90),
		'C109': (17.6, 11.4, 0),  # 高周波リプル吸収 MLCC (V_BOOST)
		'C113': (14.7, 4.0, 0),  # 220uF 25V SMD 電解 (6.3x7.7mm 横置き, PGOOD 貯め込み容量)
		'R112': (2.2, 7.2, 0),  # Q104 ゲートプルアップ・ソフトスタート
		'C112': (5.4, 7.2, 0),
		'R113': (8.6, 7.2, 0),
		'Q104': (4.4, 3.2, 0),  # PGOOD 連動出力ロードスイッチ (AO4407A)
		'J102': (3.0, 10.6, 90),
	}
	cx = cw - 3.0
	c_parts: dict[str, tuple[float, float, float]] = {
		'J201': (cx, py + 0.6, 0),
	}
	for n, y in zip((1, 2, 3), ry):
		c_parts['J2%d1' % n] = (cx, y + 8.6, 0)
	r_parts: dict[str, tuple[float, float, float]] = {
		'J301': (3.0, 8.6, 0),
		'C301': (8.6, 3.2, 0),  # 10uF 50V Basic (チャージシェア低減)
		'R307': (8.6, 7.6, 0),  # 2 次 RC (22k/100p x2)
		'C316': (8.6, 10.4, 0),
		'R308': (8.6, 13.2, 0),
		'C317': (8.6, 16.0, 0),
		'R301': (13.6, 4.0, 0),  # AB 級自己起動バイアス (1N4148W x4 + 100n x2)
		'C302': (17.6, 4.0, 0),
		'D301': (13.6, 7.4, 0),
		'D302': (13.6, 10.0, 0),
		'D303': (13.6, 12.6, 0),
		'D304': (13.6, 15.2, 0),
		'C303': (13.6, 18.2, 0),
		'R302': (13.6, 21.0, 0),
		'D309': (17.35, 10.6, 90),  # VG-SW ±10V ツェナー保護
		'D310': (19.95, 10.6, 270),
		'Q301': (18.6, 16.2, 0),  # 上側 N-MOS (AO3400A)
		'Q302': (24.4, 20.6, 0),  # 下側 P-MOS (AO3401A)
		'C306': (25.4, 2.6, 0),
		'C307': (25.4, 5.6, 0),
		'L301': (25.8, 12.2, 0),
		'T301': (44.4, 13.7, 0),  # IC 廃止で左へ 4.4 mm 寄せ、右側に 2 列の高圧コンデンサ領域を確保
		'C313': (60.6, 22.8, 90),  # 高圧帰還 33pF 3kV x3 直列 (11pF 9kV 耐圧)
		'C314': (60.6, 16.0, 90),
		'C315': (60.6, 9.2, 90),
		'C308': (65.8, 22.8, 90),  # MON 10pF 3kV x3 直列 (C313 列と 2.9 mm 銅間離間)
		'C309': (65.8, 16.0, 90),
		'C310': (65.8, 9.2, 90),
		'C311': (65.8, 2.8, 0),
		'D307': (70.8, 9.2, 270),
		'D308': (70.8, 14.8, 90),
		'C312': (73.8, 17.2, 0),
		'R305': (73.2, 14.2, 90),
		'R306': (73.2, 10.2, 90),
		'J304': (76.0, 10.6, 0),
		'J303': (74.2, 3.8, 0),  # HV GND M3
		'J302': (74.2, 23.6, 0),  # HV M3 (J303 と 13.8 mm 銅間離間)
	}
	return p_parts, c_parts, r_parts


def silk(base: Any, cfg: dict[str, Any], board: Any, c_parts: dict[str, tuple[float, float, float]]) -> None:
	cw, rx, ry, py = cfg['cw'], cfg['rx'], cfg['ry'], cfg['py']
	cx = cw - 3.0
	text = base.text
	for dy, label, z in ((18.0, 'C DIST', 1.1), (20.5, 'plasmatoy b05', 0.85)):
		text(board, label, 6.5, py - 24.0 + dy, z)
	for i, n in enumerate('123'):
		y = ry[i]
		text(board, n, cx, y + 23.5, 1.4)
		text(board, 'V+ V+ G V+ V+', cx - 2.8, y + 13.7, 0.75, rot=90)
		text(board, n, rx + 3.0, y + 23.5, 1.4)
		text(board, 'V+ V+ G V+ V+', rx + 5.9, y + 13.7, 0.75, rot=90)
		text(board, 'GND', rx + 73.8, y + 7.6, 0.9)
		text(board, 'HV 7kV', rx + 73.8, y + 19.2, 0.9)
		text(board, 'MON', rx + 75.8, y + 15.8, 0.75)
	text(board, 'P 20V', rx + 66.8, py + 11.4, 0.9)
	text(board, 'V+ OK', rx + 55.8, py + 5.2, 0.65)
	text(board, 'ON OFF', rx + 55.2, py + 0.9, 0.75)
	text(board, 'V+ V+ G V+ V+', rx + 8.0, py + 8.2, 0.7)


def place() -> None:
	base, cfg = load_base()
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM, VECTOR2I
	p_parts, c_parts, r_parts = placements(cfg)
	comps, nets = base.read_netlist()
	base.update_project(nets)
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
		if ref in ('J302', 'J303', 'J304', 'J402', 'J403', 'J404', 'J502', 'J503', 'J504', 'D104', 'SW101'):
			fp.Reference().SetVisible(False)
		for pad in fp.Pads():
			name = pin2net.get((ref, pad.GetNumber()))
			if name:
				pad.SetNet(netinfo[name])
		board.Add(fp)
	missing = [r for r in list(p_parts) + list(c_parts) + list(r_parts) if r not in comps]
	assert not missing, missing
	base.edges(board)
	silk(base, cfg, board, c_parts)
	pcbnew.SaveBoard(base.PCB, board)
	print('placed %d footprints, %d nets -> %s' % (len(comps), len(nets), base.PCB))


def copy_1_to_23(base: Any, cfg: dict[str, Any], board: Any) -> None:
	pcbnew = cfg['pcbnew']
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


def finish() -> None:
	base, cfg = load_base()
	pcbnew = cfg['pcbnew']
	from router import Router
	board = pcbnew.LoadBoard(base.PCB)
	assert not list(board.GetTracks()) and not list(board.Zones()), 'run place first'
	classes = {p['pattern']: p['netclass'] for p in json.load(open(base.PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
	skip = lambda name: '/R2/' in name or '/R3/' in name or re.search(r'-\([A-Z]+[45]\d\d-', name) is not None
	is_gnd = lambda name: name.startswith('GND') or name.endswith('/GND')
	first, best = set(cfg['usb_first']), None
	for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '6'))):
		r = Router(board, base.OX, base.OY, base.board_rects(), classes, skip, cfg['light_pins'])
		from router import G
		for name, layer, pts in cfg['usb_keep']:
			pts2 = [(x + cfg['rx'], y) for x, y in pts]
			for (x1, y1), (x2, y2) in zip(pts2, pts2[1:]):
				for k in range(int(round((abs(x2 - x1) + abs(y2 - y1)) / G)) + 1):
					i, j = r.ij(x1 + G * k * ((x2 > x1) - (x2 < x1)), y1 + G * k * ((y2 > y1) - (y2 < y1)))
					r.stamp(r.netid[name], r.idx(layer, i, j), 0.125, 0.2)
		for name, vx, vy in cfg['usb_via']:
			for layer in (0, 1):
				r.stamp(r.netid[name], r.idx(layer, *r.ij(vx + cfg['rx'], vy)), 0.3, 0.2)
		r.stamp(r.netid['Net-(C313-Pad2)'], r.idx(0, *r.ij(cfg['rx'] + 60.5, 20.75)), 1.0, 2.7)  # HV 配線が C313.2 へ 2.5mm 以内に近づかないよう下回り誘導
		failed = r.run(first, last=is_gnd, seed=attempt)
		hard = [f for f in failed if not is_gnd(f[0])]
		print('attempt %d: %d tracks, %d vias, failed: %d signal %s, %d GND' % (attempt, len(r.tracks), len(r.vias), len(hard), hard, len(failed) - len(hard)), flush=True)
		if best is None or (len(hard), len(failed)) < (len(best[1]), len(best[2])):
			best = (r, hard, failed)
		if not failed:
			break
		first |= set(hard)
	assert best is not None
	r = best[0]
	for netname in sorted({f[0] for f in best[2] if is_gnd(f[0])}):
		keys = {k for f in best[2] if f[0] == netname for k in f[1:]}
		print('fanout %s: %d of %d pads' % (netname, r.fanout(netname, keys), len(keys)))
	n = r.stitch('GND_C', (0, 0, cfg['cw'], cfg['h']))
	n += r.stitch('GND_P', (cfg['rx'], cfg['py'], cfg['rx'] + cfg['rw'], cfg['h']), pitch=1.0)
	n += r.stitch('/R1/GND', (cfg['rx'], 0, cfg['rx'] + 30.0, cfg['rh']), pitch=3.0)
	print('stitching vias:', n)
	r.write()
	copy_1_to_23(base, cfg, board)
	both = (pcbnew.F_Cu, pcbnew.B_Cu)
	m = 0.4
	base.zone(board, 'GND_C', m, m, cfg['cw'] - m, cfg['h'] - m, both)
	base.zone(board, 'GND_P', cfg['rx'] + m, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, both)
	for i, y in enumerate(cfg['ry'], 1):  # トランス二次高圧 (Pin5 y=22.2) の周辺は L 字 GND ベタで沿面距離を確保
		z = pcbnew.ZONE(board)
		ls = pcbnew.LSET()
		for layer in both:
			ls.AddLayer(layer)
		z.SetLayerSet(ls)
		z.SetNet(board.GetNetsByName()['/R%d/GND' % i])
		ol = z.Outline()
		ol.NewOutline()
		pts = [
			(cfg['rx'] + m, y + m),
			(cfg['rx'] + cfg['r_gnd_x'], y + m),
			(cfg['rx'] + cfg['r_gnd_x'], y + cfg['r_gnd_y_top']),
			(cfg['rx'] + 30.5, y + cfg['r_gnd_y_top']),
			(cfg['rx'] + 30.5, y + cfg['rh'] - m),
			(cfg['rx'] + m, y + cfg['rh'] - m),
		]
		for zx, zy in pts:
			ol.Append(pcbnew.FromMM(base.OX + zx), pcbnew.FromMM(base.OY + zy))
		z.SetMinThickness(pcbnew.FromMM(0.25))
		z.SetLocalClearance(pcbnew.FromMM(0.3))
		z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
		z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
		z.SetAssignedPriority(0)
		board.Add(z)
	pcbnew.ZONE_FILLER(board).Fill(board.Zones())
	pcbnew.SaveBoard(base.PCB, board)
	print('saved', base.PCB)


if __name__ == '__main__':
	main()
