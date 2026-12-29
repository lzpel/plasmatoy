import math
from typing import Any

from design import loss


def build(
	*,
	name: str = 'resonance80',
	cin: float = 4.7e-6 * 0.6,  # C1: 1206 X7R 4.7 uF 50 V (C29823)。20 V の直流で容量が 6 割に減るとした (推定)
	rb: float = 10e3,  # R1 R2: 0603 10 kOhm (C25804)。Q3 Q4 に流すバイアス電流を決める。47 kOhm では起動しない
	cbp: float = 100e-9,  # C2 C3: 0603 X7R 100 nF 50 V (C14663)。ゲートへ交流を通す
	bv_z: float = 3.3,  # D1 D2: BZT52C3V3 (C173413)
	cs: float = 100e-9,  # C4: 1206 C0G 100 nF 50 V (C170182)。直流を切る直列コンデンサ
	ls: float = 2.2e-6,  # L1: XR6*8-2R2M-L (C5875541)。承認図 2.2 uH +-20%
	rls: float = 0.025,  # L1 の直流抵抗。承認図の上限
	lpri: float = 6.0e-6,  # T1: XREFD25-S251005 (C52766616) の一次 N2 6T。承認図 6.0 uH +-10%。二次は N1 81T と N3 38T を直列にした 119T で、巻数比の 2 乗をかけて 2.36 mH
	al: float = 1.0,  # T1 のインダクタンスの個体差。コアのギャップで決まり、巻数比は変わらない
	k: float = 0.97,  # T1 の結合係数 (推定。承認図に漏れインダクタンスの記載なし)
	rsec: float = 1.3,  # T1 二次の直流抵抗。承認図の上限 N1 0.80 + N3 0.50
	rpri: float = 0.006,  # T1 一次 6T の直流抵抗 (0.60 mm x 4 本から計算)
	cw: float = 90e-12,  # T1 二次の巻線容量 (推定。2 層巻きの寸法から)
	cps: float = 42e-12,  # T1 一次と二次の間の容量 (推定)
	lind: float = 1.5e-3,  # L2-L5: VLU0608-152K (C72614)。承認図 1.5 mH +-10%
	alh: float = 1.0,  # L2-L5 のインダクタンスの個体差
	rind: float = 5.8,  # L2-L5 の直流抵抗。承認図の上限
	srf: float = 1.3e6,  # L2-L5 の自己共振周波数 (推定。同じ形の PK0810-152K のデータシート値 1.3 MHz)
	chv: float = 12e-12,  # C5: 1206 C0G 12 pF 2 kV (C5448956)。高圧に並列
	chvs: float = 1e-12,  # 高圧端子まわりの基板の浮遊容量 (推定)
	cnode: float = 0.3e-12,  # 高圧インダクタの間の節の浮遊容量 (推定)
	lct: float = 1.0e-3,  # T2: TDK B82793C0105N265 (C2662459)。データシート 1.0 mH (-30/+50%)、1:1
	lkct: float = 70e-9,  # T2 の漏れインダクタンス。データシートの代表値
	rct: float = 0.14,  # T2 の直流抵抗 (1 巻線)。データシートの代表値
	cctw: float = 30e-12,  # T2 の巻線間容量 (推定。バイファイラ巻き)
	rctcore: float = 5e3,  # T2 のコア損を表す並列抵抗 (推定。高透磁率 MnZn の 300 kHz の損失角から)
	tand_c0g: float = 1e-3,  # C0G の誘電正接。規格の上限
	tand_x7r: float = 0.025,  # X7R の誘電正接。規格の上限
	tand_w: float = 0.02,  # 巻線の絶縁と基板の誘電正接 (推定)
	kdrum: float = 3.0,  # ドラムコア (NiZn / MgZn) の鉄損の、PC40 23 C に対する倍率 (推定。保磁力の比から)
	f0: float = 318e3,  # 損失を合わせる周波数。点灯中の発振周波数
	temp: int = 23,  # コアと銅の温度。PC40 の鉄損が最大の側
	variance: int = 0,  # FET のしきい値の個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A のデータシートの範囲
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A のデータシートの範囲
	f1 = 2 * f0
	nt = 119 / 6
	sx, srx = loss.ladder(rsec, f0, rsec * loss.dowell(0.35e-3, 0.39e-3, 2, f0, temp), f1, rsec * loss.dowell(0.35e-3, 0.39e-3, 2, f1, temp))  # 二次 0.35 mm、テープを挟んで 2 層ごと
	px, prx = loss.ladder(rpri, f0, rpri * loss.dowell(0.60e-3, 0.66e-3, 1, f0, temp), f1, rpri * loss.dowell(0.60e-3, 0.66e-3, 1, f1, temp))  # 一次 0.60 mm、1 層
	cx, crx = loss.ladder(rct, f0, rct * loss.dowell(0.20e-3, 0.23e-3, 2, f0, temp), f1, rct * loss.dowell(0.20e-3, 0.23e-3, 2, f1, temp))  # T2 の線径と層数は推定
	net = [
		f'.subckt {name} vp com hv',
		f'.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)',  # AO3400A
		f'.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)',  # AO3401A
		f'.model DZ D(IS=1n RS=5 BV={bv_z} IBV=5m CJO=30p)',
		*loss.cap('C1', 'vp', 'com', cin, tand_x7r, f0),
		f'R1 vp gn {rb}',
		'M3 gn gn vg vg NMOS',  # Q3: ダイオード接続。Q1 と同じ品種なので、しきい値の個体差に追従するバイアスになる
		'M4 gp gp vg vg PMOS',  # Q4
		f'R2 gp com {rb}',
		*loss.cap('C2', 'gn', 'vg', cbp, tand_x7r, f0),
		*loss.cap('C3', 'vg', 'gp', cbp, tand_x7r, f0),
		'D1 vg z DZ',  # 背中合わせのツェナーでゲート振幅を約 +-4 V に抑える
		'D2 sw z DZ',
		'M1 vp gn sw sw NMOS',  # Q1
		'M2 com gp sw sw PMOS',  # Q2
		*loss.drum('LS', 'sw', 'sl', ls, rls, 8.5, 0.40e-3, 4.2e-3, 3.0e-3, f0, temp, kdrum, 60e6, tand_w),  # L1: 0.40 mm 8.5T 1 層、コア DR2W6*8 (柱 3 mm、巻き幅 4.2 mm)。自己共振 60 MHz は推定
		*loss.winding('P1', 'sl', 'x', lpri * al, rpri, px, prx),
		*loss.cap('C4', 'x', 'com', cs, tand_c0g, f0),
		*loss.winding('S1', 'com', 'h0', lpri * al * nt * nt, rsec, sx, srx),
		f'KT1 LP1 LS1 {k}',
		loss.core_branch('T1', 'S1b', 'h0', f0, 119 * 58e-6, 3.3e-6, temp),  # EFD25: Ae 58 mm2、Ve 3.3 cm3。承認図のコアは PC95 相当。23 C の鉄損が PC95 より大きい PC40 の係数を使う
		f'CW1 com h0 {cw}',
		f'RCW1 com h0 {loss.rpar(cw, tand_w, f0):.6g}',
		f'CPS1 com x {cps}',
		f'RCPS1 com x {loss.rpar(cps, tand_w, f0):.6g}',
		'CN0 h0 com 1p',  # T1 の高圧側ピンまわりの浮遊容量 (推定)
		f'RCN0 h0 com {loss.rpar(1e-12, tand_w, f0):.6g}',
	]
	for i in range(1, 5):
		a, b = f'h{i - 1}', 'hv' if i == 4 else f'h{i}'
		cn = chvs if i == 4 else cnode
		net += loss.drum(f'H{i}', a, b, lind * alh, rind, 229.5, 0.12e-3, 4.0e-3, 3.0e-3, f0, temp, kdrum, srf, tand_w)  # L2-L5: 0.12 mm 229.5T、コア DRW6*8 (柱 3.0 mm、巻き幅 4.0 mm)
		net += [f'CN{i} {b} com {cn}', f'RCN{i} {b} com {loss.rpar(cn, tand_w, f0):.6g}']
	net += [
		*loss.cap('C5', 'hv', 'hy', chv, tand_c0g, f0),
		*loss.winding('CT1', 'hy', 'com', lct, rct, cx, crx),  # T2 の一次は C5 の接地側。高圧はかからない
		*loss.winding('CT2', 'sw', 'vg', lct, rct, cx, crx),  # T2 の二次がそのままゲートを振る
		f'KCT LCT1 LCT2 {math.sqrt(1 - lkct / lct)}',
		f'RCT vg sw {rctcore}',
		f'CCTW hy sw {cctw}',
		f'RCCTW hy sw {loss.rpar(cctw, tand_w, f0):.6g}',
		'.ends',
	]
	return '\n'.join(net) + '\n'


def units() -> int:  # 並べる共振基板の枚数
	return 3


def parts() -> list[dict[str, Any]]:  # 共振基板 1 枚に載る部品。loss は損失を表す SPICE の要素 (cu: 直流抵抗、ac: 交流抵抗の増加ぶん、fe: 鉄損、di: 誘電損、sc: 半導体、r: 抵抗)、limits は点灯中に見る電圧 (名前、節 2 つ、公称耐圧 [V]、実効値で比べるか)、current は電流を読む抵抗と上限 [A]。sim/check.py と gen/gen_sch.py が読む
	hv = [dict(ref=f'L{i + 1}', value='1.5m 0.15A', lcsc='C72614', loss=dict(cu=[f'RH{i}'], ac=[f'RH{i}X'], fe=[f'BH{i}'], di=[f'RCH{i}']), limits=[('両端', f'h{i - 1}', 'hv' if i == 4 else f'h{i}', None, False)], current=(f'RH{i}', 0.15)) for i in range(1, 5)]  # VLU0608-152K。承認図に耐圧の記載なし。飽和電流 0.15 A (L が 10% 下がる電流)
	return [
		dict(ref='C1', value='4.7u 50V', lcsc='C29823', loss=dict(di=['RC1']), limits=[('両端', 'vp', 'com', 50.0, False)]),
		dict(ref='C2', value='100n', lcsc='C14663', loss=dict(di=['RC2']), limits=[('両端', 'gn', 'vg', 50.0, False)]),
		dict(ref='C3', value='100n', lcsc='C14663', loss=dict(di=['RC3']), limits=[('両端', 'vg', 'gp', 50.0, False)]),
		dict(ref='C4', value='100n C0G', lcsc='C170182', loss=dict(di=['RC4']), limits=[('両端', 'x', 'com', 50.0, False)]),
		dict(ref='C5', value='12p 2kV', lcsc='C5448956', loss=dict(di=['RC5']), limits=[('両端', 'hv', 'hy', 2000.0, False)]),
		dict(ref='R1', value='10k', lcsc='C25804', loss=dict(r=['R1']), limits=[('両端', 'vp', 'gn', 75.0, False)]),  # 0603 の最高使用電圧 75 V
		dict(ref='R2', value='10k', lcsc='C25804', loss=dict(r=['R2']), limits=[('両端', 'gp', 'com', 75.0, False)]),
		dict(ref='D1', value='BZT52C3V3', lcsc='C173413', loss=dict(sc=['D1']), limits=[]),  # ツェナーは降伏させて使うので耐圧の対象にしない
		dict(ref='D2', value='BZT52C3V3', lcsc='C173413', loss=dict(sc=['D2']), limits=[]),
		dict(ref='Q1', value='AO3400A', lcsc='C20917', loss=dict(sc=['M1']), limits=[('Vds', 'vp', 'sw', 30.0, False), ('Vgs', 'gn', 'sw', 12.0, False)]),
		dict(ref='Q2', value='AO3401A', lcsc='C15127', loss=dict(sc=['M2']), limits=[('Vds', 'sw', 'com', 30.0, False), ('Vgs', 'gp', 'sw', 12.0, False)]),
		dict(ref='Q3', value='AO3400A', lcsc='C20917', loss=dict(sc=['M3']), limits=[('Vds', 'gn', 'vg', 30.0, False)]),
		dict(ref='Q4', value='AO3401A', lcsc='C15127', loss=dict(sc=['M4']), limits=[('Vds', 'vg', 'gp', 30.0, False)]),
		dict(ref='L1', value='2.2u 5A', lcsc='C5875541', loss=dict(cu=['RLS'], ac=['RLSX'], fe=['BLS'], di=['RCLS']), limits=[('両端', 'sw', 'sl', None, False)], current=('RLS', 5.0)),  # XR6*8-2R2M-L。飽和電流 5 A (L が 10% 下がる電流)
		dict(ref='T1', value='XREFD25-S251005', lcsc='C52766616', loss=dict(cu=['RP1', 'RS1'], ac=['RP1X', 'RS1X'], fe=['BT1'], di=['RCW1', 'RCPS1']), limits=[('二次', 'h0', 'com', 1000.0, True)]),  # 承認図の耐圧試験 一次-二次 AC 1000 V
		*hv,
		dict(ref='T2', value='B82793C0105N265', lcsc='C2662459', loss=dict(cu=['RCT1', 'RCT2'], ac=['RCT1X', 'RCT2X'], fe=['RCT'], di=['RCCTW']), limits=[('巻線間', 'hy', 'sw', 80.0, False)], current=('RCT1', 0.7)),  # 定格 80 V DC、0.7 A
		dict(ref='J1', value='V+,-,GND,-,V+', lcsc='C492404', loss={}, limits=[]),
	]
