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
	base.FINE_PITCH = ('J101', 'U101')
	base.POWER_PINS = [
		'J101.A4', 'F101.2', 'Q101.3', 'L101.2', 'D103.1', 'J201.1',
		'J210.2', 'J220.2', 'J230.2',
	] + [p % i for i in (3, 4, 5) for p in ('J%d01.1', 'Q%d01.2', 'T%d01.10')]  # 共振基板は VP, SW, X が約 3 A rms
	hv = ('T%d03.5', 'T%d04.5', 'T%d06.5', 'C%d06.2', 'C%d07.2')  # S3, S4, HV, HC1, HC2
	floating = tuple('T%%d0%d.%s' % (t, p) for t in (3, 4, 6) for p in ('6', '8', '10'))  # 高圧に浮く T3, T4, T6 の一次と固定用の足
	base.HV_PINS = [p % i for i in (3, 4, 5) for p in hv + floating]
	cfg = dict(
		pcbnew=pcbnew, out=out, cw=cw, rw=rw, rh=rh, ph=ph, rx=rx, ry=ry, py=py, h=h,
		mv_pins=['T%d01.5' % i for i in (3, 4, 5)],  # S2 (最大 520 V) は離隔 1.5 mm の中圧クラス
		lv_x=20.25,  # これより右で lv_y より下は高圧部: 両面とも低圧の銅を置かない
		lv_y=7.0,
		bottom=('T302', 'C309', 'C310', 'Q301', 'Q302', 'Q305', 'Q306', 'C303', 'C304', 'C311', 'D303', 'D304'),  # 裏面実装 (共振基板 1 の名前で書く)
		light_pins=['U101.1', 'C101.1', 'R101.1', 'R106.1', 'U102.4', 'U102.2', 'R301.1', 'R303.2', 'D302.2', 'T305.4'],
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
		'Q301': (5.4, 6.65, 180),  # 裏面: 上側 N-MOS (AO3400A) x2 並列。ドレインは左の V+ の幹、ソースは右の SW の幹
		'Q305': (5.4, 3.1, 180),
		'Q302': (10.1, 6.65, 0),  # 裏面: 下側 P-MOS (AO3401A) x2 並列。N 側と左右対称で、ソースは左の SW の幹、ドレインは右の GND の幹
		'Q306': (10.1, 3.1, 0),
		'C309': (14.6, 2.6, 270),  # 裏面: CIN 4.7u 50V x2 (上端沿いの V+ と GND の幹の間)
		'C310': (17.0, 2.6, 270),
		'C303': (21.9, 4.5, 90),  # 裏面: 共振コンデンサ 100n + 33n + 10n C0G (下の足が X、上の足が GND)
		'C304': (24.2, 4.5, 90),
		'C311': (26.5, 4.5, 90),
		'D303': (31.5, 2.3, 180),  # 裏面: SS34 クランプ x2 (左の足が X、D303 の右が V+、D304 の右が GND)
		'D304': (31.5, 5.9, 0),
		'T305': (16.2, 5.0, 0),  # 表面: PE-68386NLT 電流帰還 (上端との間にゲート線 2 本を通す)
		'R303': (21.6, 3.6, 90),  # 表面: 1.5k (上の足が SW、下の足が CTR)
		'C305': (23.95, 4.9, 0),
		'D302': (28.0, 2.9, 180),  # 表面: BZT52C3V3 x2 (右の足どうしが Z1)
		'D301': (28.0, 5.3, 180),
		'Q304': (32.7, 3.7, 90),  # 表面: P 側のバイアス基準 (ゲート・ドレイン短絡) と 100n, 4.7k。GP は上端沿いの内側の線で来る
		'C302': (35.4, 3.7, 90),
		'R302': (37.1, 3.7, 270),
		'Q303': (39.9, 3.7, 90),  # 表面: N 側のバイアス基準。GN は上端沿いの外側の線で来る
		'C301': (42.6, 3.7, 270),
		'R301': (44.3, 3.7, 90),
		'T301': (12.75, 18.0, 0),  # 表面: 昇圧 1 (一次の列が上、二次の列が下の基板端側)
		'T302': (12.75, 18.0, 180),  # 裏面: 昇圧 2 (T301 の真裏。左右が反転するので一次と二次の並列接続は hand_routes で交差させる)
		'T303': (28.5, 18.0, 0),  # 高圧インダクタ x3 (二次のみ使用、真裏は銅なし)
		'T304': (44.25, 18.0, 0),
		'T306': (60.0, 18.0, 0),
		'C306': (74.5, 16.7, 90),  # 22p 3kV x3 直列 (HV - HC1 - HC2 - GND)
		'C307': (74.5, 10.45, 90),
		'C308': (72.25, 3.6, 180),
		'J303': (60.0, 3.7, 0),  # HV GND M3 (上の基板の S4 と HV の足の中間に置く)
		'J302': (74.5, 23.6, 0),  # HV M3
	}
	return p_parts, c_parts, r_parts


def ref_texts() -> dict[str, tuple[float, float, float]]:  # 部品が詰まった所のリファレンス文字の位置 (x, y, 角度)、共振基板 1 のローカル座標。無指定はフットプリントの既定位置
	return {
		'R303': (21.2, 1.75, 0),
		'C305': (23.95, 6.5, 0),
		'D302': (28.0, 1.5, 0),
		'D301': (28.0, 7.1, 0),
		'Q304': (32.7, 6.5, 0),
		'C302': (35.4, 1.5, 0),
		'R302': (37.1, 6.5, 0),
		'Q303': (39.9, 1.5, 0),
		'C301': (42.6, 6.5, 0),
		'R301': (44.3, 1.5, 0),
		'Q305': (1.4, 3.1, 90),
		'Q301': (1.4, 6.3, 90),
		'Q306': (12.9, 2.2, 90),
		'Q302': (12.9, 7.4, 90),
		'C309': (14.3, 5.6, 0),
		'C310': (17.4, 5.6, 0),
		'C303': (21.3, 1.6, 0),
		'C304': (24.2, 7.4, 0),
		'C311': (26.5, 1.6, 0),
		'D303': (36.9, 2.3, 0),
		'D304': (36.9, 5.9, 0),
	}


def hand_routes() -> list[tuple[str, float, float, tuple[str, ...], list[tuple[int, list[tuple[float, float]]]], list[tuple[float, float, float, float]]]]:  # (ネット, 幅, 離隔, 配線済みとして扱う足, [(層 0=表 1=裏, 折れ線)], [(x, y, ビア径, 穴径)])、共振基板 1 のローカル座標
	vp = ('J301.1', 'C309.1', 'C310.1', 'Q301.3', 'Q305.3', 'D303.1', 'R301.1')
	gnd = ('J301.3', 'C309.2', 'C310.2', 'Q302.3', 'Q306.3', 'C303.2', 'C304.2', 'C311.2', 'T305.1', 'D304.2', 'R302.2')
	gn = ('Q301.1', 'Q305.1', 'Q303.1', 'Q303.3', 'C301.1', 'R301.2')
	gp = ('Q302.1', 'Q306.1', 'Q304.1', 'Q304.3', 'C302.2', 'R302.1')
	sw = ('T301.6', 'T302.6', 'Q301.2', 'Q305.2', 'Q302.2', 'Q306.2', 'T305.4')
	x = ('T301.10', 'T302.10', 'C303.1', 'C304.1', 'C311.1', 'D303.2', 'D304.1')
	return [
		('S2', 0.4, 1.5, (), [(0, [(10.5, 25.5), (23.5, 25.5)]), (1, [(10.5, 25.5), (7.75, 25.5)])], [(10.5, 25.5, 0.6, 0.3)]),  # T301.5 - T303.1 は足の列の上だけを通す (コアの下を通さない)
		('T0', 0.3, 0.2, ('T301.1', 'T302.1', 'T305.2'), [(0, [(7.75, 25.5), (5.0, 25.5)]), (1, [(5.0, 25.5), (5.0, 21.75), (17.75, 21.75), (17.75, 24.5)]), (1, [(15.25, 21.75), (15.25, 10.5)]), (0, [(15.25, 10.5), (15.25, 8.75), (12.75, 8.75), (12.75, 8.0)])], [(5.0, 25.5, 0.6, 0.3), (15.25, 10.5, 0.6, 0.3)]),  # 二次の GND 側: T302 の下を通って T305 の一次へ
		('X', 0.8, 0.2, x, [(0, [(7.75, 11.5), (7.75, 15.5), (17.75, 15.5)]), (1, [(16.75, 15.5), (17.75, 15.5)])], [(17.75, 15.5, 0.8, 0.4), (16.75, 15.5, 0.8, 0.4)]),  # 一次の並列接続: 表の X を T301 の下で右へ渡す
		('X', 1.0, 0.2, x, [(1, [(17.75, 15.5), (17.75, 6.0), (29.5, 6.0)])], []),  # 裏の X: T302 の足から上端の帯へ出て共振コンデンサ 3 個の下の足を通る
		('X', 0.8, 0.2, x, [(1, [(29.5, 6.0), (29.5, 2.25)])], []),  # クランプ D304 のカソードと D303 のアノード
		('SW', 0.8, 0.2, sw, [(1, [(7.75, 2.25), (7.75, 13.25), (14.0, 13.25)]), (0, [(13.0, 13.25), (17.75, 13.25), (17.75, 10.5)])], [(14.0, 13.25, 0.8, 0.4), (13.0, 13.25, 0.8, 0.4)]),  # SW の幹: 4 個のソースの間を縦に通り真下の T302 の足へ、T301 へは T302 の下で右へ渡す
		('SW', 0.6, 0.2, sw, [(1, [(6.25, 7.5), (7.75, 7.5)]), (1, [(6.25, 4.0), (7.75, 4.0)]), (1, [(9.25, 5.75), (7.75, 5.75)]), (1, [(9.25, 2.25), (7.75, 2.25)])], []),  # ソース 4 個の枝 (N 側と P 側で同じ長さ)
		('SW', 0.3, 0.2, sw + ('R303.2', 'D302.2'), [(0, [(17.75, 10.5), (17.75, 2.75), (26.25, 2.75)])], []),  # T305 の下を縦に通って二次 (Pin 4)、R303、D302 へ
		('VP', 1.5, 0.2, vp, [(1, [(3.0, 8.5), (3.0, 1.5)])], []),  # V+ の幹: J301 から N-MOS のドレインの左を上へ
		('VP', 1.0, 0.2, vp, [(1, [(3.0, 1.5), (3.0, 1.0), (17.0, 1.0)])], []),  # 上端沿いに CIN の上の足まで
		('VP', 0.6, 0.2, vp, [(1, [(3.0, 6.75), (4.5, 6.75)]), (1, [(3.0, 3.0), (4.5, 3.0)])], []),  # ドレイン 2 個の枝
		('VP', 0.5, 0.2, vp, [(1, [(17.0, 1.0), (18.5, 1.0), (18.5, 0.75), (44.25, 0.75), (44.25, 5.5)]), (1, [(34.0, 0.75), (34.0, 2.25)]), (0, [(44.25, 5.5), (44.25, 4.5)])], [(44.25, 5.5, 0.6, 0.3)]),  # クランプ D303 と R301 (4.7k) への細い枝
		('GND', 1.0, 0.2, gnd, [(1, [(12.25, 3.0), (12.25, 6.75)]), (1, [(12.25, 4.0), (19.25, 4.0), (19.25, 3.0)])], []),  # GND の幹: P-MOS のドレインの右から CIN の下の足へ
		('GND', 0.6, 0.2, gnd, [(1, [(11.0, 6.75), (12.25, 6.75)]), (1, [(11.0, 3.0), (12.25, 3.0)])], []),  # ドレイン 2 個の枝
		('GND', 0.8, 0.2, gnd, [(1, [(19.25, 3.0), (26.5, 3.0)]), (1, [(11.5, 5.0), (12.25, 5.0)]), (1, [(11.5, 4.0), (12.25, 4.0)]), (0, [(3.0, 13.75), (4.75, 13.75), (4.75, 8.5), (11.5, 8.5), (11.5, 2.5), (12.75, 2.5)])], [(11.5, 5.0, 0.8, 0.4), (11.5, 4.0, 0.8, 0.4)]),  # 共振コンデンサの上の足、および表で J301 の GND と T305 の一次へ (裏の GND は V+, SW, X に囲まれるのでビアで表へ出す)
		('GND', 0.5, 0.2, gnd, [(1, [(23.0, 3.0), (23.0, 1.75)]), (1, [(31.5, 1.75), (31.5, 4.25), (33.5, 4.25), (33.5, 5.5)]), (0, [(37.0, 4.5), (37.0, 5.5)])], [(23.0, 1.75, 0.6, 0.3), (31.5, 1.75, 0.6, 0.3), (37.0, 5.5, 0.6, 0.3)]),  # 裏の GND は X と V+ のクランプ配線で左右に分かれるので、表を 1 区間通って D303 の足の間へ降ろしてつなぐ
		('GND', 0.4, 0.2, gnd, [(0, [(23.0, 1.75), (31.5, 1.75)])], []),
		('GN', 0.3, 0.2, gn, [(1, [(6.25, 5.75), (5.0, 5.75)]), (1, [(6.25, 2.25), (5.0, 2.25)])], [(5.0, 5.75, 0.6, 0.3), (5.0, 2.25, 0.6, 0.3)]),  # ゲートは FET の腹の下のビアで表へ出し、2 個を表で直結
		('GN', 0.25, 0.2, gn, [(0, [(5.0, 5.75), (5.0, 0.5), (40.0, 0.5), (40.0, 2.75), (44.25, 2.75)]), (0, [(40.0, 2.75), (39.0, 2.75), (39.0, 4.25)])], []),  # 上端沿い (外側) を通ってバイアス回路 Q303, C301, R301 へ
		('GP', 0.3, 0.2, gp, [(1, [(9.25, 7.5), (10.5, 7.5)]), (1, [(9.25, 4.0), (10.5, 4.0)])], [(10.5, 7.5, 0.6, 0.3), (10.5, 4.0, 0.6, 0.3)]),
		('GP', 0.25, 0.2, gp, [(0, [(10.5, 7.5), (10.5, 1.0), (32.75, 1.0), (32.75, 2.75), (37.0, 2.75)]), (0, [(32.75, 2.75), (31.75, 2.75), (31.75, 4.25)])], []),  # 上端沿い (内側) を通って Q304, C302, R302 へ
		('CTR', 0.25, 0.2, ('T305.3', 'R303.1', 'C305.1'), [(0, [(19.5, 6.75), (19.5, 4.5), (23.0, 4.5)])], []),  # 帰還まわりの低圧配線は帯の中で手配線 (高圧部へ回り込ませない)
		('VG', 0.25, 0.2, ('C305.2', 'D301.2', 'Q304.2', 'C302.1', 'Q303.2', 'C301.2'), [(0, [(24.75, 5.25), (26.25, 5.25), (26.25, 6.25), (42.5, 6.25), (42.5, 4.75)]), (0, [(33.75, 6.25), (33.75, 5.25)]), (0, [(35.5, 6.25), (35.5, 4.75)]), (0, [(40.75, 6.25), (40.75, 5.25)])], []),
		('Z1', 0.25, 0.2, ('D301.1', 'D302.1'), [(0, [(29.75, 3.0), (29.75, 5.25)])], []),
		('S3', 0.4, 2.5, (), [(0, [(33.5, 25.5), (39.25, 25.5)])], []),
		('S4', 0.4, 2.5, (), [(0, [(49.25, 25.5), (55.0, 25.5)])], []),
		('HV', 0.4, 2.5, (), [(0, [(65.0, 25.5), (74.5, 25.5), (74.5, 18.75)])], []),
		('HC1', 0.4, 2.5, (), [(0, [(74.5, 14.5), (74.5, 12.5)])], []),
		('HC2', 0.4, 2.5, (), [(0, [(74.5, 8.25), (74.5, 3.5)])], []),
	]


def add_mv_class(base: Any, cfg: dict[str, Any], nets: dict[str, list[tuple[str, str]]]) -> None:
	with open(base.PRO, encoding='utf-8') as fh:
		d = json.load(fh)
	hv = [c for c in d['net_settings']['classes'] if c['name'] == 'HV'][0]
	d['net_settings']['classes'].append(dict(hv, name='MV', clearance=1.5, priority=2))  # board01 の update_project は Default, Power, HV しか書かないので追記する
	pin2net = {'%s.%s' % (r, p): name for name, pins in nets.items() for r, p in pins}
	d['net_settings']['netclass_patterns'] += [{'netclass': 'MV', 'pattern': pin2net[p]} for p in cfg['mv_pins']]
	with open(base.PRO, 'w', encoding='utf-8') as fh:
		json.dump(d, fh, indent=2, ensure_ascii=False)


def silk(base: Any, cfg: dict[str, Any], board: Any, c_parts: dict[str, tuple[float, float, float]]) -> None:
	cw, rx, ry, py = cfg['cw'], cfg['rx'], cfg['ry'], cfg['py']
	cx = cw - 3.0
	text = base.text
	for dy, label, z in ((14.5, 'C DIST', 1.1), (16.8, 'plasmatoy b08', 0.85), (19.0, '280kHz ER14.5', 0.72), (20.8, 'J202: unused', 0.68)):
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
		text(board, 'V+ - G - V+', rx + 5.4, y + 15.4, 0.55, rot=90)
		text(board, 'GND', rx + 54.4, y + 3.7, 0.9, rot=90)
		text(board, 'HV', rx + 69.6, y + 22.4, 0.9)
		text(board, 'HIGH VOLTAGE', rx + 51.5, y + 8.0, 0.8)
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
	add_mv_class(base, cfg, nets)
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
		return cfg['rx'] + x, cfg['ry'][int(num[0]) - 3] + y, r, key in cfg['bottom']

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
		fp.Reference().SetTextSize(VECTOR2I(FromMM(0.75), FromMM(0.75)))
		fp.Reference().SetTextThickness(FromMM(0.12))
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
	missing = [r for r in list(p_parts) + list(c_parts) + list(r_parts) if r not in comps]
	assert not missing, missing
	base.edges(board)
	silk(base, cfg, board, c_parts)
	pcbnew.SaveBoard(base.PCB, board)
	print('placed %d footprints, %d nets -> %s' % (len(comps), len(nets), base.PCB))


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

	def block(x1: float, y1: float, x2: float, y2: float) -> None:
		i1, j1 = r.ij(rx + x1, y1)
		i2, j2 = r.ij(rx + x2, y2)
		for layer in (0, 1):
			for j in range(j1, j2 + 1):
				for i in range(i1, i2 + 1):
					q = r.idx(layer, i, j)
					r.flat['n'][q] = -1
					r.flat['w'][q] = -1

	block(cfg['lv_x'], cfg['lv_y'], rw, rh)  # 高圧部は両面とも自動配線に使わせない
	block(71.25, 0.0, rw, rh)
	block(45.0, 0.0, rw, 2.25)  # 上の基板の S4, HV の足 (下端) から距離を取る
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
			new = re.sub(r'([A-Z]+)3(\d\d)\b', lambda m: '%s%d%s' % (m.group(1), i + 3, m.group(2)), new)
			assert byname.has_key(new), new
			c.SetNet(byname[new])
			board.Add(c)
	print('copied %d track items from R1 to R2 and R3' % len(src))


def zone_poly(base: Any, cfg: dict[str, Any], board: Any, net: str, pts: list[tuple[float, float]]) -> None:
	pcbnew = cfg['pcbnew']
	from pcbnew import FromMM
	z = pcbnew.ZONE(board)
	ls = pcbnew.LSET()
	for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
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
	hand = {'/R1/' + route[0] for route in hand_routes() if not route[3]}  # 高圧と S2 は手配線のみ (足を挙げたネットは残りを自動配線が続ける)
	skip = lambda name: '/R2/' in name or '/R3/' in name or name in hand or re.search(r'-\([A-Z]+[45]\d\d-', name) is not None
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
	n += r.stitch('/R1/GND', (cfg['rx'], 0, cfg['rx'] + cfg['lv_x'], cfg['rh']), pitch=3.0)
	n += r.stitch('/R1/GND', (cfg['rx'] + cfg['lv_x'], 0, cfg['rx'] + 57.0, cfg['lv_y']), pitch=3.0)
	print('stitching vias:', n)
	r.write()
	route_hand(base, cfg, board)  # 高圧、S2、T301/T302 の並列接続は決め打ちの手配線
	copy_1_to_23(base, cfg, board)
	both = (pcbnew.F_Cu, pcbnew.B_Cu)
	m = 0.4
	base.zone(board, 'GND_C', m, m, cfg['cw'] - m, cfg['h'] - m, both)
	base.zone(board, 'GND_P', cfg['rx'] + 4.5, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, (pcbnew.F_Cu,))
	base.zone(board, 'GND_P', cfg['rx'] + 2.0, cfg['py'] + m, cfg['rx'] + cfg['rw'] - m, cfg['h'] - m, (pcbnew.B_Cu,))
	lx, ly = cfg['lv_x'] - 0.05, cfg['lv_y'] - 0.2
	for i, y in enumerate(cfg['ry'], 1):  # GND ベタは低圧部 (左端と上の帯) だけ。高圧部は表も裏も銅なし
		pts = [(m, m), (lx, m), (lx, 0.9), (45.0, 0.9), (45.0, 2.5), (71.0, 2.5), (71.0, ly), (lx, ly), (lx, cfg['rh'] - m), (m, cfg['rh'] - m)]
		zone_poly(base, cfg, board, '/R%d/GND' % i, [(cfg['rx'] + px, y + py) for px, py in pts])
	pcbnew.ZONE_FILLER(board).Fill(board.Zones())
	pcbnew.SaveBoard(base.PCB, board)
	print('saved', base.PCB)


if __name__ == '__main__':
	main()
