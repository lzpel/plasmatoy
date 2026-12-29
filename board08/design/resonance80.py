import math

from design import loss


def build(
	*,
	nd: int = 2,  # 昇圧として並列にする XRER14.5-S251017 (C52766630) の個数
	mpar: int = 2,  # 主 FET を各側で並列にする個数。AO3400A x2 と AO3401A x2。導通損が減り、ゲート容量が増えるぶん切り替えが遅れる
	nf: int = 3,  # 高圧側の共振インダクタとして直列に入れる XRER14.5-S251017 の個数。一次は開放
	lsec: float = 3.0e-3,  # XRER14.5 の二次 N1 (pin 5-1)。承認図 3.0 mH +-10%
	lpri: float = 8.8e-6,  # XRER14.5 の一次 N2 (pin 10-6)。承認図 8.8 uH +-15%
	k: float = 0.95,  # 推定。承認図に漏れインダクタンスの記載なし
	rsec: float = 9.0,  # 承認図の直流抵抗の上限
	rpri: float = 0.13,  # 承認図の直流抵抗の上限
	cw: float = 5e-12,  # 推定。二次 (0.12 mm、約 190 回、約 12 層) の自己容量
	cps: float = 45e-12,  # 推定。二次の最外層と一次の間の容量 (層間テープなし)
	tand_w: float = 0.02,  # 仮定。エナメル・ワニス・FR-4 の誘電正接
	ald: float = 1.0,  # 昇圧に使う個体のインダクタンス係数 (コアのギャップの個体差)。一次と二次に同じだけ効く
	alh: float = 1.0,  # 高圧インダクタに使う個体のインダクタンス係数
	tmis: float = 0.0,  # 並列にする昇圧 2 個のインダクタンスの個体差。1 個目を (1 + tmis) 倍、2 個目を (1 - tmis) 倍にする
	cs: float = 143e-9,  # C0G 100 nF (C170182) + 33 nF (C2443230) + 10 nF (C326648) 並列。電源レールへクランプする直列コンデンサ
	tand_c0g: float = 1e-3,  # C0G の規格上限 0.1%
	chv: float = 22e-12 / 3,  # C0G 22 pF 3 kV (C2915723) を 3 個直列。二次電流を増やして、プラズマを保つのに要る電圧を下げる。消灯時の共振周波数も電極の容量によらず下がる
	chvs: float = 1e-12,  # 推定。高圧端のパターンの浮遊容量
	cnode: float = 0.5e-12,  # 推定。高圧鎖の途中の節点の浮遊容量
	lct: float = 785e-6,  # PE-68386NLT (C581397) 1:1。一次インダクタンスの下限
	lkct: float = 0.46e-6,  # 同、漏れインダクタンスの上限
	rct: float = 0.6,  # 同、直流抵抗の上限
	cctw: float = 15e-12,  # 推定。CT の巻線間容量
	rctcore: float = 10e3,  # 推定。CT の鉄損の並列等価抵抗
	rbur: float = 1500.0,
	cgac: float = 100e-9,
	cbp: float = 100e-9,
	tand_x7r: float = 0.025,  # X7R の規格上限 2.5%
	rb: float = 4.7e3,
	bv_z: float = 3.3,  # BZT52C3V3 (C173413)
	cin: float = 2 * 4.7e-6 * 0.6,  # X7R 4.7 uF 50 V (C513768) x2。20 V の直流バイアスで 6 割に減る
	f0: float = 300e3,  # 損失の等価抵抗を合わせる周波数 (点灯中の発振周波数)
	temp: int = 23,  # 鉄損と表皮深さの温度。23 度は冷えた状態で損失が最も大きい
	variance: int = 0,
) -> str:
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A (C20917) Vgs(th) の最大 / 公称 / 最小
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A (C15127)
	f1 = 2 * f0
	sx, srx = loss.ladder(rsec, f0, rsec * loss.dowell(0.12e-3, 0.145e-3, 12, f0, temp), f1, rsec * loss.dowell(0.12e-3, 0.145e-3, 12, f1, temp))  # 二次: 0.12 mm、1 層 約 16 回 x 約 12 層
	px, prx = loss.ladder(rpri, f0, rpri * loss.dowell(0.20e-3, 0.23e-3, 2, f0, temp), f1, rpri * loss.dowell(0.20e-3, 0.23e-3, 2, f1, temp))  # 一次: 0.20 mm 2 本持ち、2 層
	n_ae = 190 * 17.6e-6  # 推定。二次 約 190 回 x ER14.5 の断面積 17.6 mm2
	ve = 333e-9  # ER14.5 の体積
	net = [
		'.subckt resonance80 vp com hv',
		f'.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)',
		f'.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)',
		f'.model DZ D(IS=1n RS=5 BV={bv_z} IBV=5m CJO=30p)',
		'.model DSK D(IS=2u N=1.05 RS=0.05 CJO=450p BV=40)',  # SS34 (C8678): 3 A で 0.55 V
		f'CIN vp xi {cin}',
		f'RCIN xi com {max(loss.esr(cin, tand_x7r, f0), 0.005)}',
		f'RB1 vp gn {rb}',
		'MB1 gn gn vg vg NMOS',  # ゲートとドレインをつないだ同じ FET でしきい値に追従するバイアスを作る
		'MB2 gp gp vg vg PMOS',
		f'RB2 gp com {rb}',
		f'CBP1 gn b1 {cbp}',
		f'RCBP1 b1 vg {loss.esr(cbp, tand_x7r, f0)}',
		f'CBP2 vg b2 {cbp}',
		f'RCBP2 b2 gp {loss.esr(cbp, tand_x7r, f0)}',
		'DZ1 vg z1 DZ',
		'DZ2 sw z1 DZ',
		*[f'M1{c} vp gn sw sw NMOS' for c in ['', 'B', 'C', 'D'][:mpar]],
		*[f'M2{c} com gp sw sw PMOS' for c in ['', 'B', 'C', 'D'][:mpar]],
		f'CS x xs {cs}',  # 一次の電流で 0 V と電源電圧の間を往復し、両端でクランプされる。1 周期に運ぶ電荷が決まるので入力電力が cs V^2 f に抑えられる
		f'RCS xs com {loss.esr(cs, tand_c0g, f0)}',
		'DC1 x vp DSK',
		'DC2 com x DSK',
		f'LCT1 com ct1 {lct}',  # 帰還 CT は高圧鎖の接地側に入れる。一次と二次の電位差は 20 V ほど
		f'RCT1 ct1 t0 {rct}',
		f'LCT2 sw ct2 {lct}',
		f'KCT LCT1 LCT2 {math.sqrt(1 - lkct / lct)}',
		f'RCT2 ct2 ct2r {rct}',
		f'RCTC ct2r sw {rctcore}',
		f'CCTW t0 sw {cctw}',
		f'RCCTW t0 sw {loss.rpar(cctw, tand_w, f0)}',
		f'RBUR ct2r sw {rbur}',
		f'CGAC ct2r ga {cgac}',
		f'RCGAC ga vg {loss.esr(cgac, tand_x7r, f0)}',
	]
	for i in range(1, nd + nf + 1):
		a, b = ('t0', f's{nd}') if i <= nd else (f's{i - 1}', 'hv' if i == nd + nf else f's{i}')  # 1, 2 個目が昇圧で二次を並列にする。最外層 (一次に面する側) が接地側。3 個目から上は一次を開放した共振インダクタ
		m = ald * {1: 1 + tmis, 2: 1 - tmis}.get(i, 1.0) if i <= nd else alh
		net += loss.winding(f'S{i}', a, b, lsec * m, rsec, sx, srx)
		net.append(loss.core_branch(f'CL{i}', f'S{i}b', b, f0, n_ae, ve, temp))
		net += [f'CW{i} {a} {b} {cw}', f'RCW{i} {a} {b} {loss.rpar(cw, tand_w, f0)}']
		if i <= nd:
			net += loss.winding(f'P{i}', 'sw', 'x', lpri * m, rpri, px, prx)
			net.append(f'KT{i} LP{i} LS{i} {k}')
			net += [f'CPS{i} t0 x {cps}', f'RCPS{i} t0 x {loss.rpar(cps, tand_w, f0)}']
		if i >= nd:
			cn = chvs if i == nd + nf else cnode
			net += [f'CN{i} {b} com {cn}', f'RCN{i} {b} com {loss.rpar(cn, tand_w, f0)}']
	net += [f'CHV hv hx {chv}', f'RCHV hx com {loss.esr(chv, tand_c0g, f0)}', '.ends']
	return '\n'.join(net) + '\n'


def units() -> int:
	return 3
