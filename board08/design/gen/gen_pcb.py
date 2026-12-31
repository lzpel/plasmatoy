import importlib.util
import json
import os
import re
import shutil
import sys
from typing import Any


def main() -> None:
	steps = ['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]
	for step in steps:
		{'place': place, 'finish': finish}[step]()


def load_base() -> tuple[Any, dict[str, Any]]:
	import pcbnew
	out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # board08/design
	repo = os.path.dirname(os.path.dirname(out))
	b1_gen = os.path.join(repo, 'board01', 'gen')
	spec = importlib.util.spec_from_file_location('board01_pcb', os.path.join(b1_gen, 'gen_pcb.py'))
	assert spec is not None and spec.loader is not None
	base = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(base)
	pro = os.path.join(out, 'board.kicad_pro')
	if not os.path.exists(pro):  # 初回は board07 のプロジェクト雛形をコピーしてネットクラスを書き換える
		shutil.copyfile(os.path.join(repo, 'board07', 'board.kicad_pro'), pro)
	gap_v, gap_h = 2.0, 1.6
	cw, rw, rh, ph = 20.0, 78.0, 27.4, 13.0  # 合計 100.0 x 100.0 mm
	rx = cw + gap_v
	ry = [0.0, rh + gap_h, 2 * (rh + gap_h)]
	py = 3 * (rh + gap_h)
	h = py + ph
	base.OUT = out
	base.WORK = os.environ.get('PCB_WORK', out)
	base.PCB = os.path.join(out, 'board.kicad_pcb')
	base.PRO = pro
	base.GAP = gap_v
	base.board_rects = lambda: [(0.0, 0.0, cw, h)] + [(rx, y, rx + rw, y + rh) for y in ry] + [(rx, py, rx + rw, h)]
	base.TABS_V = [(cw + gap_v / 2, y) for y in (4.5, 22.9, 33.5, 51.9, 62.5, 80.9, py + 6.5)]  # ミシン目は C 境界のみ (フォーク形状)
	base.TABS_H = []  # 水平スリットは全切断
	base.FINE_PITCH = ('J101', 'U101')
	base.POWER_PINS = [
		'J101.A4', 'F101.2', 'Q101.3', 'L101.2', 'D103.1', 'J201.1',
		'J210.2', 'J220.2', 'J230.2',
	] + [p % i for i in (3, 4, 5) for p in ('J%d01.1', 'U%d01.8', 'L%d02.2', 'Q%d01.1', 'C%d06.2', 'L%d01.2')]
	base.HV_PINS = [p % i for i in (3, 4, 5) for p in ('T%d01.6',)]  # 高圧ノードは T*01.6 -> J*02.1 のみ
	cfg = dict(
		pcbnew=pcbnew, out=out, cw=cw, rw=rw, rh=rh, ph=ph, rx=rx, ry=ry, py=py, h=h,
		light_pins=[
			'U101.1', 'C101.1', 'R101.1', 'R106.1', 'U102.4', 'U102.2',
			'RN301.8', 'RN302.1', 'R305.2', 'T302.3', 'D309.2', 'CN302.8', 'CN302.3', 'CN302.5',
		],
		usb_first=[
			('Net-(U101-DP)', 'J101.A6', 'J101.B6'),
			('Net-(U101-DM)', 'J101.A7', 'J101.B7'),
			('Net-(U101-DP)', 'U101.2', 'J101.A6'),
			('Net-(U101-DM)', 'U101.3', 'J101.A7'),
			('Net-(J101-CC1)', 'U101.4', 'J101.A5'),
			('Net-(J101-CC2)', 'U101.5', 'J101.B5'),
			('/R1/HV', 'T301.6', 'J302.1'),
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
	cw, ry, py = cfg['cw'], cfg['ry'], cfg['py']
	p_parts: dict[str, tuple[float, float, float]] = {
		'J101': (73.7, 6.5, 90),  # USB-C 右端露出
		'U101': (61.0, 6.25, 180),  # HUSB238
		'C101': (63.5, 2.0, 0),
		'F101': (59.4, 10.5, 0),
		'SW101': (55.2, 2.2, 180),  # 主電源スライドスイッチ
		'D101': (52.2, 10.2, 0),  # SMBJ24CA
		'R101': (48.8, 4.8, 0),
		'R102': (48.8, 7.2, 0),
		'Q101': (45.2, 3.6, 0),  # AO3401A x2 並列
		'Q102': (45.2, 9.4, 0),
		'C103': (41.9, 6.5, 90),  # 22u 35V
		'L101': (34.0, 6.5, 180),  # 47u 3A CYA1040 (共振基板共用)
		'U102': (20.4, 6.5, 0),  # XL6008E1
		'D103': (11.4, 3.2, 180),  # SS54
		'C109': (11.4, 9.6, 0),  # 22u 35V
		'R106': (6.6, 4.2, 90),  # 68k
		'R107': (6.6, 8.8, 90),  # 4.7k
		'J102': (3.0, 1.42, 0),
	}
	cx = cw - 3.0
	c_parts: dict[str, tuple[float, float, float]] = {
		'J201': (cx, py + 1.42, 0),
		'J202': (6.5, 53.0, 90),
	}
	for n, y in zip((1, 2, 3), ry):
		c_parts['J2%d1' % n] = (cx, y + 8.6, 0)
		c_parts['J2%d0' % n] = (6.5, y + 12.0, 90)
	r_parts: dict[str, tuple[float, float, float]] = {
		'J301': (3.0, 8.6, 0),
		'C301': (4.2, 3.0, 0),  # 22u 35V 入力デカップリング
		'R305': (3.8, 24.4, 0),  # 同期出力保護 1k
		'U301': (10.6, 4.4, 0),  # TPS54331DR (570kHz 3A プリレギュレータ)
		'C318': (10.6, 9.2, 0),  # C_SS 1nF C0G (0.4ms ソフトスタート)
		'CN302': (10.5, 13.0, 0),  # 4x100nF アレイ (BOOT, SYNC, V+_HF, VHB_HF)
		'Q301': (10.6, 21.8, 0),  # AO4606 相補 N+P MOSFET (SOIC-8)
		'D313': (19.0, 3.0, 0),  # SS54 降圧フリーホイールダイオード
		'L302': (20.6, 9.2, 0),  # FXL0630-220-M (22uH 2.5A 降圧インダクタ)
		'C315': (17.6, 15.2, 0),  # 22u 35V VHB 平滑容量
		'D302': (17.6, 19.2, 0),  # BAV99 バイアス二重ダイオード
		'D309': (17.6, 23.0, 0),  # H5VLD3B 双方向ゲート保護 TVS
		'CN301': (23.5, 17.5, 270),  # 4x100nF アレイ (CBP1, CBP2, CGAC, CC_COMP)
		'C306': (26.5, 24.4, 0),  # 1uF 50V 直列共振容量 CR (C101 共用)
		'T302': (31.6, 4.6, 0),  # Mentech CM0403CG (4.7mH 1:1 800V CT)
		'C308': (28.0, 9.6, 0),  # CCT 1nF C0G
		'RN302': (28.5, 13.0, 0),  # 4x4.7k アレイ (RBUR, RC_COMP, 同期入力 2.35k)
		'RN301': (34.5, 11.5, 0),  # 4x10k アレイ (RB1, RB2, ROVP, RBOT)
		'L301': (35.2, 20.6, 0),  # 47u 3A CYA1040 共振バラスト (L101 共用)
		'D311': (39.6, 4.2, 0),  # BAV99 7T チャージポンプ OVP 二重ダイオード
		'C311': (39.6, 7.8, 0),  # CLEAD 1nF C0G
		'C312': (39.6, 10.4, 0),  # COVP 10nF
		'R307': (39.6, 13.0, 0),  # ROVP_FB 120k (Basic)
		'T301': (55.5, 13.7, 0),  # XRSUTFER22-H1 (ER22 7分割エポキシ, HV Pin6=(62.75, 8.9))
		'J302': (74.2, 8.9, 0),  # HV M3 (T301.6 から F.Cu 直線 11.45 mm 直結)
		'J303': (74.2, 23.0, 0),  # HV GND M3 (J302 から 14.1 mm 隔離)
	}
	return p_parts, c_parts, r_parts


def silk(base: Any, cfg: dict[str, Any], board: Any, c_parts: dict[str, tuple[float, float, float]]) -> None:
	cw, rx, ry, py = cfg['cw'], cfg['rx'], cfg['ry'], cfg['py']
	cx = cw - 3.0
	text = base.text
	for dy, label, z in ((14.5, 'C DIST', 1.1), (16.8, 'plasmatoy b08', 0.85), (19.0, '48kHz ER22', 0.72), (20.8, 'OVP + SYNC', 0.68)):
		text(board, label, 6.5, py - 24.0 + dy, z)
	x0, y0, _ = c_parts['J202']
	for i in range(3):
		text(board, '123'[i], x0 + 2.54 * i, y0 - 2.4, 0.9)
	text(board, 'OUT', x0 - 3.0, y0, 0.8)
	text(board, 'IN', x0 - 2.8, y0 + 2.54, 0.8)
	for i in range(3):
		y = ry[i]
		text(board, 'V+ OUT G IN V+', cx - 2.8, y + 13.7, 0.68, rot=90)
		text(board, 'V+', 2.5, y + 12.0, 0.9)
		text(board, 'V+ OUT G IN V+', rx + 5.2, y + 13.7, 0.55, rot=90)
		text(board, 'HV', rx + 74.2, y + 4.4, 0.9)
		text(board, 'GND', rx + 74.2, y + 18.4, 0.9)
	text(board, 'P 20V XL6008', rx + 34.0, py + 1.0, 0.8)
	text(board, 'ON OFF', rx + 55.2, py + 0.9, 0.75)
	text(board, 'V+ - G - V+', cx - 2.8, py + 6.5, 0.75, rot=90)
	text(board, 'V+ - G - V+', rx + 4.7, py + 6.5, 0.55, rot=90)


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
		elif ref.startswith(('CN', 'RN')):  # 0.8 mm ピッチ 4連アレイ (JLCPCB 最小 0.127 mm 以上)
			fp.SetLocalClearance(FromMM(0.14))
		if c['lcsc']:
			fp.SetField('LCSC', c['lcsc'])
			fp.GetField('LCSC').SetVisible(False)
		fp.Reference().SetTextSize(VECTOR2I(FromMM(0.75), FromMM(0.75)))
		fp.Reference().SetTextThickness(FromMM(0.12))
		if ref in ('J202', 'J302', 'J303', 'J402', 'J403', 'J502', 'J503', 'SW101'):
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


def route_hv_direct(base: Any, cfg: dict[str, Any], board: Any) -> None:
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM
	net = board.GetNetsByName()['/R1/HV']
	pads = {
		(fp.GetReference(), p.GetNumber()): p.GetPosition()
		for fp in board.GetFootprints()
		if fp.GetReference() in ('T301', 'J302')
		for p in fp.Pads()
	}
	for t in list(board.GetTracks()):
		if t.GetNetname() == '/R1/HV':
			board.Remove(t)
	seg = pcbnew.PCB_TRACK(board)
	seg.SetLayer(pcbnew.F_Cu)  # T301.6 -> J302.1 を直線 1 本で直結 (周囲 11 mm 以上空間絶縁)
	seg.SetStart(pads[('T301', '6')])
	seg.SetEnd(pads[('J302', '1')])
	seg.SetWidth(FromMM(0.5))
	seg.SetNet(net)
	board.Add(seg)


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
	for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '14'))):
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
	n += r.stitch('GND_P', (cfg['rx'] + 4.5, cfg['py'], cfg['rx'] + cfg['rw'], cfg['h']), pitch=1.5)
	n += r.stitch('/R1/GND', (cfg['rx'], 0, cfg['rx'] + 49.0, cfg['rh']), pitch=3.0)
	print('stitching vias:', n)
	r.write()
	route_hv_direct(base, cfg, board)  # T301.6 -> J302.1 直線 1 本のみ
	copy_1_to_23(base, cfg, board)
	both = (pcbnew.F_Cu, pcbnew.B_Cu)
	m = 0.4
	base.zone(board, 'GND_C', m, m, cfg['cw'] - m, cfg['h'] - m, both)
	base.zone(board, 'GND_P', cfg['rx'] + 4.5, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, (pcbnew.F_Cu,))
	base.zone(board, 'GND_P', cfg['rx'] + 2.0, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, (pcbnew.B_Cu,))
	for i, y in enumerate(cfg['ry'], 1):  # 左側低圧部 (x<=49.0) のみ GND ベタとし、T*01 高圧 Pin6 (x=62.75) から >13 mm 隔離
		base.zone(board, '/R%d/GND' % i, cfg['rx'] + m, y + m, cfg['rx'] + 49.0, y + cfg['rh'] - m, both)
	pcbnew.ZONE_FILLER(board).Fill(board.Zones())
	pcbnew.SaveBoard(base.PCB, board)
	print('saved', base.PCB)


if __name__ == '__main__':
	main()
