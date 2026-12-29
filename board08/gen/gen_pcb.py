import importlib.util
import json
import os
import re
import sys
from typing import Any


def main() -> None:
	steps = ['place', 'finish'] if sys.argv[1:] in ([], ['all']) else sys.argv[1:]
	for step in steps:
		{'place': place, 'pads': pads, 'finish': finish}[step]()


def load_base() -> tuple[Any, dict[str, Any]]:
	import pcbnew
	out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
	b1_gen = os.path.join(os.path.dirname(out), 'board01', 'gen')
	if b1_gen not in sys.path:
		sys.path.insert(0, b1_gen)
	spec = importlib.util.spec_from_file_location('board01_pcb', os.path.join(b1_gen, 'gen_pcb.py'))
	assert spec is not None and spec.loader is not None
	base = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(base)
	gap_v, gap_h = 2.0, 1.6
	cw, rw, rh, ph = 20.0, 78.0, 27.4, 13.0  # 合計 100.0 x 100.0 mm (board07 と同じ外形)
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
	base.FINE_PITCH = ('J101', 'U101') + tuple('Q%d0%d' % (i, n) for i in (3, 4, 5) for n in (1, 2))  # NexFET 3.3 mm はゲートとソースの足の間が 0.15 mm
	base.POWER_PINS = [
		'J101.A4', 'F101.2', 'Q101.3', 'L101.2', 'D103.1', 'J201.1',
		'J210.2', 'J220.2', 'J230.2',
	] + [p % i for i in (3, 4, 5) for p in ('J%d01.1', 'Q%d02.5', 'L%d01.2', 'C%d05.1')]  # 共振基板は VP, SW, SL, X が大電流 (点灯中 約 3 A rms、消灯時 約 6 A rms)
	hv = tuple('L%%d%02d.2' % n for n in range(3, 14)) + ('C%d14.2',)  # N1-N10, HV, HC1: 低圧から 2.5 mm 以上離す
	base.HV_PINS = [p % i for i in (3, 4, 5) for p in hv]
	cfg = dict(
		pcbnew=pcbnew, out=out, cw=cw, rw=rw, rh=rh, ph=ph, rx=rx, ry=ry, py=py, h=h,
		mv_pins=[p % i for i in (3, 4, 5) for p in ('T%d01.6', 'T%d01.7', 'C%d15.2')],  # H0, MID (最大 約 900 V) と HC2 は離隔 1.5 mm の中圧クラス
		lv_x=39.0,  # これより右は高圧部: 自動配線に使わせず、GND ベタも置かない
		lv_top=32.5,  # 表面の GND ベタの右端 (T1 の二次の足から 2.5 mm 以上)
		lv_bot=38.5,  # 裏面の GND ベタと部品の右端
		top=('J301', 'J302', 'J303', 'T301', 'C314', 'C315', 'C316', 'C317') + tuple('L3%02d' % n for n in range(3, 14)),  # 表面実装 (共振基板 1 の名前で書く)。残りは裏面
		light_pins=['U101.1', 'C101.1', 'R101.1', 'R106.1', 'U102.4', 'U102.2', 'U302.5', 'U301.8', 'C303.2'],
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
	cw, ry, py = cfg['cw'], cfg['ry'], cfg['py']
	p_parts: dict[str, tuple[float, float, float]] = {
		'J101': (73.7, 6.5, 90),  # USB-C 右端露出
		'U101': (61.0, 6.25, 180),  # HUSB238
		'C101': (63.5, 2.0, 0),
		'F101': (59.2, 10.5, 0),
		'SW101': (55.2, 2.2, 180),  # 主電源スライドスイッチ
		'D101': (52.4, 10.2, 0),  # SMBJ24CA
		'R101': (48.4, 4.6, 0),
		'R102': (48.4, 6.8, 0),
		'Q101': (44.0, 3.8, 0),  # AO3401A x2 並列
		'Q102': (44.0, 9.2, 0),
		'C103': (39.4, 6.5, 90),  # 22u 35V
		'L101': (33.2, 6.5, 180),  # 33u 3A
		'U102': (21.2, 6.5, 0),  # XL6008E1
		'D103': (12.4, 3.2, 180),  # SS54
		'C109': (12.4, 9.6, 0),  # 22u 35V
		'R106': (7.4, 4.2, 90),  # 68k
		'R107': (7.4, 8.8, 90),  # 4.7k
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
		'T301': (22.25, 13.75, 0),  # 表面: 昇圧トランス (一次の足が左、二次の足が右)
		'J303': (44.5, 23.5, 0),  # HV GND M3。消灯時に約 2 kV の N2 (L304 の下の足) と約 2.8 kV の N4 (L306 の下の足) の両方から離れる位置
		'J302': (74.5, 5.5, 0),  # HV M3
		'L313': (73.0, 17.0, 90),  # 最後の 1 個は下の足が N10、上の足が HV
		'C314': (76.5, 23.0, 270),  # 22p 2kV x3 直列 (HV - HC1 - HC2 - HS)
		'C315': (72.0, 25.5, 180),
		'C316': (66.0, 25.5, 180),
		'C317': (49.0, 23.6, 90),  # 表面: 分圧の下側 22n C0G (J303 の脇)
		'C305': (9.0, 3.75, 0),  # 裏面: 直列共振コンデンサ 100n C0G x2 (T1 の Pin 5, 4 の真裏)
		'C306': (9.0, 8.75, 0),
		'L301': (14.0, 16.25, 180),  # 裏面: 1.5 uH (T1 の Pin 3, 2 の真裏から右へ)
		'Q301': (21.0, 14.25, 0),  # 裏面: 上側 FET (ソースが左 = SW、ドレインが右 = VP)
		'Q302': (21.0, 18.5, 180),  # 裏面: 下側 FET (ドレインが左 = SW、ソースが右 = GND)
		'C301': (24.75, 16.25, 270),  # 裏面: CIN 4.7u 50V x2 (上が VP、下が GND、FET の真横)
		'C302': (27.25, 16.25, 270),
		'U301': (21.5, 7.25, 0),  # 裏面: TPS28225 (1 番と 8 番の辺が FET 側)
		'R301': (18.75, 11.15, 0),
		'R302': (25.0, 19.75, 180),
		'C303': (16.5, 8.5, 270),
		'C304': (26.5, 5.5, 90),
		'R312': (29.5, 3.6, 0),  # 裏面: EN の引き上げと、2 つのリミッタの OR (BAT54A)
		'C313': (29.5, 5.2, 180),
		'D303': (29.6, 7.9, 180),
		'U305': (36.0, 2.6, 180),  # 裏面: 過電流の比較器 U305 まわり
		'C322': (33.1, 2.3, 270),
		'R316': (33.4, 5.5, 0),
		'C320': (33.4, 7.1, 180),
		'R317': (36.7, 5.5, 180),
		'R318': (36.7, 7.1, 180),
		'C321': (36.7, 8.7, 180),
		'U303': (33.0, 13.0, 180),  # 裏面: 自励の比較器 U303 まわり
		'C312': (29.7, 11.5, 90),
		'C310': (29.7, 14.6, 270),
		'R309': (32.9, 10.45, 0),
		'R308': (36.5, 13.0, 270),
		'R307': (35.6, 15.6, 180),
		'C309': (35.6, 17.2, 180),
		'R306': (32.4, 17.2, 180),
		'R310': (32.4, 18.8, 180),
		'R311': (32.4, 20.4, 0),
		'C311': (29.2, 20.4, 180),
		'D302': (36.4, 20.3, 180),  # 裏面: 電流検出 3.3 Ω と BAV99 (T1 の Pin 10 の真裏)
		'R305': (36.25, 23.25, 0),
		'U304': (27.9, 24.9, 0),  # 裏面: 過電圧の比較器 U304 まわり
		'D304': (32.3, 24.9, 0),
		'R313': (36.5, 25.6, 0),
		'C319': (30.2, 22.3, 180),
		'R314': (25.5, 22.3, 0),
		'C318': (25.0, 24.9, 270),
		'R315': (23.45, 24.9, 270),
		'C323': (6.6, 22.8, 90),  # 裏面: 5 V 降圧電源 (J301 の Pin 5 の脇)
		'U302': (10.0, 23.0, 90),
		'C307': (12.55, 23.0, 90),
		'D301': (14.7, 23.2, 270),
		'L302': (18.25, 23.2, 0),
		'C308': (21.65, 23.2, 90),
		'R304': (8.85, 26.0, 180),
		'R303': (11.95, 26.0, 180),
	}
	for k, x in enumerate((43.0, 49.0, 55.0, 61.0, 67.0)):  # 高圧インダクタは縦置き 2 段。各列は上の段 (本体が上端の足) から下の段 (本体が内側の足) へ進み、裏面の配線で次の列の上へ戻る
		r_parts['L3%02d' % (2 * k + 3)] = (x, 3.0, 270)
		r_parts['L3%02d' % (2 * k + 4)] = (x, 12.0, 270)
	return p_parts, c_parts, r_parts


def ref_texts() -> dict[str, tuple[float, float, float]]:  # 手で決めるリファレンス文字の位置 (x, y, 角度)、共振基板 1 のローカル座標。無指定は auto_refs が空いた場所を探す
	refs = {'L313': (71.3, 12.0, 90.0)}
	for k, x in enumerate((43.0, 49.0, 55.0, 61.0, 67.0)):  # 縦置きインダクタは本体の下に文字が隠れるので、本体のない側の足の横へ
		refs['L3%02d' % (2 * k + 3)] = (x + 1.9, 7.3, 90.0)
		refs['L3%02d' % (2 * k + 4)] = (x - 1.9, 16.3, 90.0)
	return refs


def auto_refs(base: Any, cfg: dict[str, Any], board: Any, manual: dict[str, tuple[float, float, float]]) -> None:  # 共振基板のリファレンス文字を、足・他の部品・他の文字に重ならない場所へ移す。場所がなければ消す (裏面は部品が詰まっていて全部は書けない)
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM, ToMM, VECTOR2I
	hit = lambda a, b, m: a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m
	for i, y0 in enumerate(cfg['ry']):
		group = sorted((fp for fp in board.GetFootprints() if re.match(r'[A-Z]+%d\d\d\Z' % (i + 3), fp.GetReference())), key=lambda fp: fp.GetReference())
		rect = (base.OX + cfg['rx'] + 0.3, base.OY + y0 + 0.3, base.OX + cfg['rx'] + cfg['rw'] - 0.3, base.OY + y0 + cfg['rh'] - 0.3)
		yard, pads, texts = {}, [], []
		for fp in group:
			back = fp.GetLayer() == pcbnew.B_Cu
			bb = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
			yard[fp.GetReference()] = (back, (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
			for p in fp.Pads():
				bp = p.GetBoundingBox()
				sides = (False, True) if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else (back,)
				pads += [(s, (ToMM(bp.GetLeft()), ToMM(bp.GetTop()), ToMM(bp.GetRight()), ToMM(bp.GetBottom()))) for s in sides]
		for fp in group:
			ref, t = fp.GetReference(), fp.Reference()
			back, (l, top, r, b) = yard[ref]
			w, h = (0.62 if back else 0.78) * len(ref), 0.8 if back else 1.0  # 文字の大きさは裏 0.6 mm、表 0.75 mm
			box = lambda x, y, a: (x - w / 2, y - h / 2, x + w / 2, y + h / 2) if a == 0 else (x - h / 2, y - w / 2, x + h / 2, y + w / 2)
			key = '%s3%s' % (ref[:-3], ref[-2:])
			if key in manual:
				texts.append((back, box(ToMM(t.GetPosition().x), ToMM(t.GetPosition().y), manual[key][2])))
				continue
			if not t.IsVisible():
				continue
			cx, cy = (l + r) / 2, (top + b) / 2
			for x, y, a in ((cx, top - h / 2 - 0.1, 0), (cx, b + h / 2 + 0.1, 0), (l - h / 2 - 0.1, cy, 90), (r + h / 2 + 0.1, cy, 90), (l - w / 2 - 0.1, cy, 0), (r + w / 2 + 0.1, cy, 0)):
				bx = box(x, y, a)
				if bx[0] < rect[0] or bx[1] < rect[1] or bx[2] > rect[2] or bx[3] > rect[3]:
					continue
				if any(s == back and hit(bx, q, 0.1) for s, q in pads + texts) or any(s == back and n != ref and hit(bx, q, 0.0) for n, (s, q) in yard.items()):
					continue
				t.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
				t.SetTextAngleDegrees(a)
				texts.append((back, bx))
				break
			else:
				t.SetVisible(False)


def hand_routes() -> list[tuple[str, float, float, tuple[str, ...], list[tuple[int, list[tuple[float, float]]]], list[tuple[float, float, float, float]]]]:  # (ネット, 幅, 離隔, 配線済みとして扱う足, [(層 0=表 1=裏, 折れ線)], [(x, y, ビア径, 穴径)])、共振基板 1 のローカル座標。足の欄が空のネットは手配線だけで完結
	cols = (43.0, 49.0, 55.0, 61.0, 67.0)
	six = lambda y: [(x, y + d, 0.8, 0.4) for x in (6.25, 7.5, 8.75) for d in (-0.5, 0.5)]  # 一次電流 (点灯中 3 A rms) を表裏で受け渡すビア 6 個
	routes: list[tuple[str, float, float, tuple[str, ...], list[tuple[int, list[tuple[float, float]]]], list[tuple[float, float, float, float]]]] = [
		('X', 1.2, 0.2, (), [(0, [(7.5, 3.75), (7.5, 8.75)]), (1, [(7.525, 3.75), (7.525, 8.75)])], []),  # T1 の Pin 5, 4 (表) と C305, C306 (裏)
		('X', 2.0, 0.2, (), [(0, [(6.25, 6.25), (8.75, 6.25)]), (1, [(6.25, 6.25), (8.75, 6.25)])], six(6.25)),
		('SL', 1.5, 0.2, (), [(0, [(7.5, 13.75), (7.5, 18.75)])], []),  # T1 の Pin 3, 2 (表)
		('SL', 2.0, 0.2, (), [(0, [(6.25, 16.25), (8.75, 16.25)]), (1, [(6.25, 16.25), (10.975, 16.25)])], six(16.25)),  # 裏で L301 へ
		('SW', 1.2, 0.2, ('L301.1', 'Q301.1', 'Q301.2', 'Q301.3', 'Q302.5'), [(1, [(17.025, 14.58), (19.56, 14.58)])], []),  # L301 から上側 FET のソースへ
		('SW', 0.3, 0.2, ('Q301.1', 'Q301.2', 'Q301.3'), [(1, [(19.56, 13.92), (19.56, 15.22)])], []),
		('SW', 1.0, 0.2, ('L301.1', 'Q302.5'), [(1, [(17.025, 17.5), (20.4, 17.5)])], []),  # L301 から下側 FET のドレインへ
		('VP', 1.0, 0.2, ('Q301.5', 'C301.1', 'C302.1', 'J301.1'), [(1, [(21.6, 14.75), (27.25, 14.75)])], []),  # 上側 FET のドレインと CIN
		('VP', 0.8, 0.2, ('Q301.5', 'C301.1', 'C302.1', 'J301.1'), [(0, [(3.0, 8.6), (4.75, 8.6), (4.75, 11.25), (26.0, 11.25), (26.0, 12.9)]), (1, [(26.0, 11.9), (26.0, 14.75)])], [(26.0, 11.9, 0.8, 0.4), (26.0, 12.9, 0.8, 0.4)]),  # 入力は表面で T1 の一次の足の間 (Pin 4 と Pin 3 の間) を通す
		('GND', 1.0, 0.2, ('Q302.1', 'Q302.2', 'Q302.3', 'C301.2', 'C302.2'), [(1, [(22.44, 17.75), (27.25, 17.75)])], []),  # 下側 FET のソースと CIN
		('GND', 0.3, 0.2, ('Q302.1', 'Q302.2', 'Q302.3'), [(1, [(22.44, 17.53), (22.44, 18.83)])], []),
		('GND', 0.8, 0.2, ('J303.1', 'C317.2', 'R305.2'), [(1, [(44.5, 23.5), (37.2, 23.5)]), (0, [(49.0, 22.125), (46.5, 22.125)])], []),  # 外側電極の戻りは裏面で電流検出抵抗の GND 側へ
		('GND', 0.25, 0.2, ('U305.2', 'C322.2'), [(1, [(37.138, 2.6), (33.1, 2.6), (33.1, 3.125)])], []),  # U305 の GND は右端の足。IC の下を通して C322 の GND 側へ (右側は GND ベタが届かない)
		('HS', 0.25, 0.2, ('C316.2', 'C317.1'), [(0, [(64.525, 25.5), (49.0, 25.5), (49.0, 26.9), (38.75, 26.9), (38.75, 26.0), (38.0, 26.0)])], []),  # 分圧点 (5 V 以下) は C317 を経て、下端沿いに J303 の下を通って低圧部へ
		('H0', 0.4, 1.5, (), [(0, [(37.0, 3.75), (40.5, 3.75), (40.5, 3.0), (43.0, 3.0)])], []),
		('MID', 0.4, 1.5, (), [(0, [(37.0, 8.75), (37.0, 18.75)])], []),
		('N10', 0.4, 1.5, (), [(0, [(67.0, 17.0), (73.0, 17.0)])], []),
		('HV', 0.4, 1.5, (), [(0, [(73.0, 12.0), (73.0, 8.0)]), (0, [(73.0, 12.0), (76.5, 12.0), (76.5, 21.525)])], []),
		('HC1', 0.4, 1.5, (), [(0, [(76.5, 24.475), (76.5, 25.5), (73.475, 25.5)])], []),
		('HC2', 0.4, 1.5, (), [(0, [(70.525, 25.5), (67.475, 25.5)])], []),
	]
	for k, x in enumerate(cols):
		routes.append(('N%d' % (2 * k + 1), 0.4, 1.5, (), [(0, [(x, 8.0), (x, 12.0)])], []))  # 上の段の下の足と下の段の上の足
		if k < 4:
			routes.append(('N%d' % (2 * k + 2), 0.4, 1.5, (), [(1, [(x, 17.0), (x + 3.0, 17.0), (x + 3.0, 3.0), (x + 6.0, 3.0)])], []))  # 下の足から裏面で列の間を通って次の列の上の足へ (表は本体どうしの間が 1 mm しかない)
	return routes


def patch_classes(base: Any, cfg: dict[str, Any], nets: dict[str, list[tuple[str, str]]]) -> None:
	with open(base.PRO, encoding='utf-8') as fh:
		d = json.load(fh)
	hv = [c for c in d['net_settings']['classes'] if c['name'] == 'HV'][0]
	hv['clearance'] = 1.5  # 高圧どうし (隣の節、1206 の端子間 1.8 mm) は 1.5 mm。低圧との 2.5 mm は board.kicad_dru で課す
	d['net_settings']['classes'].append(dict(hv, name='MV', priority=2))  # board01 の update_project は Default, Power, HV しか書かないので追記する
	pin2net = {'%s.%s' % (r, p): name for name, pins in nets.items() for r, p in pins}
	d['net_settings']['netclass_patterns'] += [{'netclass': 'MV', 'pattern': pin2net[p]} for p in cfg['mv_pins']]
	with open(base.PRO, 'w', encoding='utf-8') as fh:
		json.dump(d, fh, indent=2, ensure_ascii=False)
	with open(os.path.join(cfg['out'], 'board.kicad_dru'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(version 1)\n(rule "HV to low voltage"\n\t(condition "A.NetClass == \'HV\' && B.NetClass != \'HV\' && B.NetClass != \'MV\'")\n\t(constraint clearance (min 2.5mm)))\n')


def silk(base: Any, cfg: dict[str, Any], board: Any, c_parts: dict[str, tuple[float, float, float]]) -> None:
	cw, rx, ry, py = cfg['cw'], cfg['rx'], cfg['ry'], cfg['py']
	cx = cw - 3.0
	text = base.text
	for dy, label, z in ((14.5, 'C DIST', 1.1), (16.8, 'plasmatoy b08', 0.85), (19.0, '370kHz EFD25', 0.72), (20.8, 'J202: unused', 0.68)):
		text(board, label, 6.5, py - 24.0 + dy, z)
	x0, y0, _ = c_parts['J202']
	for i in range(3):
		text(board, '123'[i], x0 + 2.54 * i, y0 - 2.4, 0.9)
	text(board, 'OUT', x0 - 3.0, y0, 0.8)
	text(board, 'IN', x0 - 2.8, y0 + 2.54, 0.8)
	for i, n in enumerate('123'):
		y = ry[i]
		text(board, 'V+ OUT G IN V+', cx - 2.8, y + 13.7, 0.68, rot=90)
		text(board, 'V+', 2.5, y + 12.0, 0.9)
		text(board, 'V+ - G - V+', rx + 1.2, y + 3.4, 0.55, rot=90)
		text(board, 'GND', rx + 53.5, y + 23.5, 0.9)
		text(board, 'HV', rx + 74.5, y + 1.35, 0.9)
		text(board, 'HIGH VOLTAGE 5kV', rx + 58.5, y + 21.3, 0.8)
	text(board, 'P 20V XL6008', rx + 33.2, py + 1.1, 0.8)
	text(board, 'ON OFF', rx + 55.2, py + 0.9, 0.75)
	text(board, 'V+ - G - V+', cx - 2.8, py + 6.5, 0.75, rot=90)
	text(board, 'V+ - G - V+', rx + 4.7, py + 6.5, 0.55, rot=90)


def place() -> None:
	base, cfg = load_base()
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM, VECTOR2I
	p_parts, c_parts, r_parts = placements(cfg)
	refs = ref_texts()
	comps, nets = base.read_netlist()
	base.update_project(nets)
	patch_classes(base, cfg, nets)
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

	def where(ref: str) -> tuple[float, float, float, bool]:
		if ref in p_parts:
			x, y, r = p_parts[ref]
			return cfg['rx'] + x, cfg['py'] + y, r, False
		if ref in c_parts:
			return c_parts[ref] + (False,)
		m = re.match(r'([A-Z]+)(\d+)$', ref)
		assert m is not None, ref
		kind, num = m.groups()
		key = '%s3%s' % (kind, num[1:])
		x, y, r = r_parts[key]
		return cfg['rx'] + x, cfg['ry'][int(num[0]) - 3] + y, r, key not in cfg['top']

	for ref, c in sorted(comps.items()):
		fp = base.load_fp(c['fp'])
		x, y, rot, back = where(ref)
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
		fp.Reference().SetTextSize(VECTOR2I(FromMM(0.6 if back else 0.75), FromMM(0.6 if back else 0.75)))
		fp.Reference().SetTextThickness(FromMM(0.1 if back else 0.12))
		if ref in ('J202', 'J302', 'J303', 'J402', 'J403', 'J502', 'J503', 'SW101'):
			fp.Reference().SetVisible(False)
		for pad in fp.Pads():
			name = pin2net.get((ref, pad.GetNumber()))
			if name:
				pad.SetNet(netinfo[name])
		board.Add(fp)
		if back:
			fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)  # 基板に載せてからでないと Flip が落ちる。裏面実装は左右反転
			fp.SetOrientationDegrees(rot)
		m = re.match(r'([A-Z]+)([345])(\d\d)$', ref)
		if m is not None and '%s3%s' % (m.group(1), m.group(3)) in refs:
			tx, ty, tr = refs['%s3%s' % (m.group(1), m.group(3))]
			fp.Reference().SetPosition(base.P(cfg['rx'] + tx, cfg['ry'][int(m.group(2)) - 3] + ty))
			fp.Reference().SetTextAngleDegrees(tr)
	auto_refs(base, cfg, board, refs)
	missing = [r for r in list(p_parts) + list(c_parts) + list(r_parts) if r not in comps]
	assert not missing, missing
	base.edges(board)
	silk(base, cfg, board, c_parts)
	pcbnew.SaveBoard(base.PCB, board)
	print('placed %d footprints, %d nets -> %s' % (len(comps), len(nets), base.PCB))


def pads() -> None:  # 手配線の座標を決めるための一覧: 共振基板 1 の足の位置 (ローカル座標) とネット、部品の外形の重なり
	base, cfg = load_base()
	pcbnew = cfg['pcbnew']
	from pcbnew import ToMM
	board = pcbnew.LoadBoard(base.PCB)
	boxes = []
	for fp in board.GetFootprints():
		ref = fp.GetReference()
		if not re.match(r'[A-Z]+3\d\d$', ref):
			continue
		back = fp.GetLayer() == pcbnew.B_Cu
		bb = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
		boxes.append((ref, back, ToMM(bb.GetLeft()) - base.OX - cfg['rx'], ToMM(bb.GetTop()) - base.OY, ToMM(bb.GetRight()) - base.OX - cfg['rx'], ToMM(bb.GetBottom()) - base.OY))
		for p in fp.Pads():
			if p.GetNetname():
				bp = p.GetBoundingBox()
				print('%s.%s %s %s %.3f %.3f %.2f %.2f' % (ref, p.GetNumber(), p.GetNetname().replace('/R1/', ''), 'B' if back else 'F', ToMM(bp.GetCenter().x) - base.OX - cfg['rx'], ToMM(bp.GetCenter().y) - base.OY, ToMM(bp.GetWidth()), ToMM(bp.GetHeight())))
	for i, a in enumerate(boxes):
		print('BOX %s %s %.2f %.2f %.2f %.2f' % a)
		for b in boxes[i + 1:]:
			if a[1] == b[1] and a[2] < b[4] - 0.11 and b[2] < a[4] - 0.11 and a[3] < b[5] - 0.11 and b[3] < a[5] - 0.11:
				print('OVERLAP', a[0], b[0])


def route_hand(base: Any, cfg: dict[str, Any], board: Any) -> None:
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM
	byname = board.GetNetsByName()
	for name, width, _, _, lines, vias in hand_routes():
		net = byname['/R1/' + name]
		for layer, pts in lines:
			for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
				seg = pcbnew.PCB_TRACK(board)
				seg.SetLayer(pcbnew.B_Cu if layer else pcbnew.F_Cu)
				seg.SetStart(base.P(cfg['rx'] + x1, y1))
				seg.SetEnd(base.P(cfg['rx'] + x2, y2))
				seg.SetWidth(FromMM(width))
				seg.SetNet(net)
				board.Add(seg)
		for x, y, dia, drill in vias:
			v = pcbnew.PCB_VIA(board)
			v.SetPosition(base.P(cfg['rx'] + x, y))
			v.SetViaType(pcbnew.VIATYPE_THROUGH)
			v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
			v.SetWidth(pcbnew.F_Cu, FromMM(dia))
			v.SetDrill(FromMM(drill))
			v.SetNet(net)
			board.Add(v)


def make_router(base: Any, cfg: dict[str, Any], board: Any, classes: dict[str, str], skip: Any) -> Any:
	from router import G, Router

	class PreRouter(Router):  # 手配線済みの銅を足の一部として扱い、同じネットの足どうしを配線済みと認識させる
		pre: dict[str, list[int]] = {}

		def access(self: Any, net: int, pad: dict[str, Any], k: str) -> list[int]:
			f = self.flat[k]
			return Router.access(self, net, pad, k) + [q for q in self.pre.get('%s.%s' % (pad['ref'], pad['num']), ()) if f[q] in (0, net)]

	r = PreRouter(board, base.OX, base.OY, base.board_rects(), {k: 'HV' if v == 'MV' else v for k, v in classes.items()}, skip, cfg['light_pins'])
	r.pre = {}
	rx, rw, rh = cfg['rx'], cfg['rw'], cfg['rh']

	def block(x1: float, y1: float, x2: float, y2: float, layers: tuple[int, ...]) -> None:
		i1, j1 = r.ij(rx + x1, y1)
		i2, j2 = r.ij(rx + x2, y2)
		for layer in layers:
			for j in range(j1, j2 + 1):
				for i in range(i1, i2 + 1):
					q = r.idx(layer, i, j)
					r.flat['n'][q] = -1
					r.flat['w'][q] = -1

	block(cfg['lv_x'], 0.0, rw, rh, (0, 1))  # 高圧部は両面とも自動配線に使わせない
	block(cfg['lv_top'] + 0.25, 0.0, rw, 21.0, (0,))  # 表面は T1 の二次の足 (Pin 6, 7, 9) の手前まで
	for name, width, cl, pads, lines, vias in hand_routes():
		net = r.netid['/R1/' + name]
		cells: list[int] = []
		for layer, pts in lines:
			for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
				for k in range(int(round((abs(x2 - x1) + abs(y2 - y1)) / G)) + 1):
					q = r.idx(layer, *r.ij(rx + x1 + G * k * ((x2 > x1) - (x2 < x1)), y1 + G * k * ((y2 > y1) - (y2 < y1))))
					r.stamp(net, q, width / 2, cl)
					cells.append(q)
		for x, y, dia, _ in vias:
			lo = r.idx(0, *r.ij(rx + x, y))
			for q in (lo, lo + r.plane):
				r.stamp(net, q, dia / 2, cl)
				cells.append(q)
			r._mark_via(lo)
			r.novia.add(lo)  # 同じ位置に自動配線のビアを重ねさせない
		for pad in pads:
			r.pre.setdefault(pad, []).extend(cells)
	return r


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
			new = re.sub(r'([A-Z]+)3(\d\d)(?!\d)', lambda m: '%s%d%s' % (m.group(1), i + 3, m.group(2)), new)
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
	from router import G
	board = pcbnew.LoadBoard(base.PCB)
	assert not list(board.GetTracks()) and not list(board.Zones()), 'run place first'
	with open(base.PRO, encoding='utf-8') as fh:
		classes = {p['pattern']: p['netclass'] for p in json.load(fh)['net_settings']['netclass_patterns']}
	hand = {'/R1/' + route[0] for route in hand_routes() if not route[3]}  # 高圧と T1 の一次・二次は手配線のみ (足を挙げたネットは残りを自動配線が続ける)
	skip = lambda name: '/R2/' in name or '/R3/' in name or name in hand or re.search(r'-\([A-Z]+[45]\d\d[A-Z]?-', name) is not None
	is_gnd = lambda name: name.startswith('GND') or name.endswith('/GND')
	first, best = set(cfg['usb_first']), None
	for attempt in range(int(os.environ.get('ROUTE_ATTEMPTS', '14'))):
		r = make_router(base, cfg, board, classes, skip)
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
	n += r.stitch('/R1/GND', (cfg['rx'], 0, cfg['rx'] + cfg['lv_top'], cfg['rh']), pitch=3.0)
	n += r.stitch('/R1/GND', (cfg['rx'] + cfg['lv_top'], 21.75, cfg['rx'] + cfg['lv_bot'], cfg['rh']), pitch=2.0)
	print('stitching vias:', n)
	r.write()
	route_hand(base, cfg, board)  # 高圧と T1 まわりの大電流は決め打ちの手配線
	copy_1_to_23(base, cfg, board)
	both = (pcbnew.F_Cu, pcbnew.B_Cu)
	m = 0.4
	base.zone(board, 'GND_C', m, m, cfg['cw'] - m, cfg['h'] - m, both)
	base.zone(board, 'GND_P', cfg['rx'] + 4.5, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, (pcbnew.F_Cu,))
	base.zone(board, 'GND_P', cfg['rx'] + 2.0, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, (pcbnew.B_Cu,))
	for i, y in enumerate(cfg['ry'], 1):  # GND ベタは低圧部 (T1 の下) だけ。高圧部は表も裏も銅なし
		for layer, right in ((pcbnew.F_Cu, cfg['lv_top']), (pcbnew.B_Cu, cfg['lv_bot'])):
			pts = [(m, m), (right, m), (right, cfg['rh'] - m), (m, cfg['rh'] - m)] if layer == pcbnew.B_Cu else [(m, m), (right, m), (right, 21.5), (cfg['lv_bot'], 21.5), (cfg['lv_bot'], cfg['rh'] - m), (m, cfg['rh'] - m)]  # 表面は T1 の二次の足 (Pin 6, 7, 9) の下を避け、Pin 10 (接地側) のまわりだけ右へ広げる
			zone_poly(base, cfg, board, '/R%d/GND' % i, [(cfg['rx'] + px, y + py) for px, py in pts], layer)
	pcbnew.ZONE_FILLER(board).Fill(board.Zones())
	pcbnew.SaveBoard(base.PCB, board)
	print('saved', base.PCB)


if __name__ == '__main__':
	main()
