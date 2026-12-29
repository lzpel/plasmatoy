import math

from design import loss


def build(
	*,
	lsec: float = 2.158e-3,  # T1 XREFD25-S251005 (C52766616) N1 81T + N3 38T を直列にした二次 119T。承認図 N1 1.0 mH から AL = 152 nH/T^2
	nt: float = 119 / 6,  # 一次 N2 6T (0.60 mm x 4 本) : 二次 119T
	k: float = 0.97,  # 推定。承認図に漏れインダクタンスの規定がない
	al: float = 1.0,  # コアの個体差。一次と二次を同じ比率で動かす
	rsec: float = 1.3,  # 承認図の直流抵抗上限 0.80 + 0.50 Ohm
	rpri: float = 0.006,  # 推定。0.60 mm x 4 本、6T、1 ターン約 45 mm
	dsec: float = 0.35e-3,  # 二次の銅径
	psec: float = 0.39e-3,  # 二次の線間隔 (被膜込み)
	lsec_layers: float = 2,  # N1 は 2 層
	dpri: float = 0.60e-3,
	ppri: float = 0.66e-3,
	lpri_layers: float = 1,
	cw: float = 90e-12,  # 推定。二次の巻線容量 (N1 の層間が主)
	cps: float = 42e-12,  # 推定。一次と二次の間の容量
	tand_w: float = 0.02,  # 推定。ポリウレタン被膜 + PET テープ + ワニスの誘電正接
	ae: float = 58e-6,  # EFD25 の実効断面積
	ve: float = 3.3e-6,  # EFD25 の実効体積
	nind: int = 11,  # L303-L313: XRAL0510-471K (C5289239) を直列
	lind: float = 470e-6,
	alh: float = 1.0,  # 高圧インダクタの個体差 (K 品 +-10%)
	rind: float = 1.22,  # 仕様書の直流抵抗上限
	qind: float = 45.0,  # 仕様書の Q 下限 (0.796 MHz)
	fq: float = 796e3,
	qexp: float = 0.28,  # 仮定。交流抵抗の交流ぶんが周波数半分で 0.28 倍 (ほぼ 2 乗)。同寸法の TDK B82144A の Q 曲線と同じ傾き
	srf: float = 1.9e6,  # 仕様書の自己共振周波数下限
	cnode: float = 0.3e-12,  # 推定。インダクタ 1 個ぶんのランドと対地の浮遊容量
	chvs: float = 1e-12,  # 推定。高圧端子まわりの浮遊容量
	chv: float = 22e-12 / 3,  # C314-C316: 22 pF 2 kV C0G 1206 (C577126) を 3 直列
	cdv: float = 22e-9,  # C317: 高圧検出の分圧下側 22 nF C0G
	rbs: float = 22e3,  # R313: 分圧点の放電
	rv1: float = 33e3,  # R314 (下側 R315): 過電圧しきい値 5 V x 22k / 55k = 2.0 V (高圧端子の尖頭 約 3.4 kV)
	rv2: float = 22e3,
	ls: float = 1.5e-6,  # L301: 1.5 uH 9.5 A 成形インダクタ (C207837)
	rls: float = 0.0105,  # 仕様書の直流抵抗
	qls: float = 60.0,  # 推定。動作周波数での Q。交流損失のデータなし
	cs: float = 200e-9,  # C305, C306: 100 nF 50 V C0G 1206 (C170182) を 2 並列
	cin: float = 2 * 4.7e-6 * 0.6,  # C301, C302: 4.7 uF 50 V X7R。20 V バイアスで 6 割。降圧 IC の脇の C323 (同じ 4.7 uF) は数えない
	tand_c0g: float = 1e-3,  # C0G の規格上限
	tand_x7r: float = 0.025,  # X7R の規格上限
	rsn: float = 3.3,  # R305: 二次の接地側で共振電流を電圧にする
	cc: float = 330e-12,  # C309: R306 と組んで位相を進める (C0G)
	rl: float = 4.7e3,  # R306: 大きくすると進みが減り、点灯中の電力が増える
	rser: float = 1e3,  # R307
	rh: float = 1.5e6,  # R308: 比較器の正帰還 (ヒステリシス 約 19 mV)
	rf: float = 100e3,  # R309: C310 と組んで信号がない時に比較器を自走させる (起動)
	cf: float = 330e-12,
	vhys: float = 3e-3,  # 比較器モデルの内部ヒステリシス。利得を有限 (500 倍) にした tanh が中間で止まらないための値で、外付けの 19 mV より小さい
	tpd_c: float = 40e-9,  # TLV3201 (C105188) の伝搬遅延
	iq_c: float = 40e-6,  # TLV3201 の消費電流
	tdt: float = 20e-9,  # TPS28225 (C52897): オフ遅延とデッドタイム各 14 ns をランプ 1 本で表す時定数
	ron_h: float = 1.0,  # TPS28225 出力のオン抵抗 (吐き出し)
	ron_l: float = 1.0,  # 上側の吸い込み
	ron_ll: float = 0.4,  # 下側の吸い込み
	iq_d: float = 0.5e-3,  # TPS28225 の消費電流
	rg: float = 4.7,  # R301, R302: ゲート抵抗
	ren: float = 10e3,  # R312: EN の引き上げ。C313 と組んで駆動を休む時間 (約 1.3 us) を決める
	cen: float = 330e-12,
	rs2: float = 4.7e3,  # R316: C320 と組んで消灯時の高い周波数で電流制限を鈍らせる
	cs2: float = 150e-12,
	rv3: float = 390e3,  # R317 (下側 R318): 電流制限しきい値 5 V x 22k / 412k = 0.267 V (点灯中の共振電流 尖頭 約 0.155 A)
	rv4: float = 22e3,
	eta_reg: float = 0.75,  # 推定。LMR16006X (C87080) の 20 V -> 5 V、10 mA での効率
	f0: float = 371e3,  # 損失の等価抵抗を合わせる周波数
	temp: int = 23,  # 鉄損と銅の抵抗率を数える温度
	variance: int = 0,  # MOSFET しきい値の個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:
	vto = 1.5 + 0.4 * variance  # CSD17578Q3A (C205986) データシート VGS(th): 1.1 / 1.5 / 1.9 V
	f1 = 2 * f0
	lpri = lsec / nt**2
	sx, srx = loss.ladder(rsec, f0, rsec * loss.dowell(dsec, psec, lsec_layers, f0, temp), f1, rsec * loss.dowell(dsec, psec, lsec_layers, f1, temp))
	px, prx = loss.ladder(rpri, f0, rpri * loss.dowell(dpri, ppri, lpri_layers, f0, temp), f1, rpri * loss.dowell(dpri, ppri, lpri_layers, f1, temp))
	rq = 2 * math.pi * fq * lind / qind  # 仕様書の Q 下限から出した 0.796 MHz の交流抵抗
	hx, hrx = loss.ladder(rind, fq / 2, rind + (rq - rind) * qexp, fq, rq)
	cself = 1 / ((2 * math.pi * srf) ** 2 * lind)
	rl0 = 2 * math.pi * f0 * ls / qls
	lx, lrx = loss.ladder(rls, f0, rl0, f1, rls + (rl0 - rls) * 2.83)  # 交流抵抗は周波数の 1.5 乗で増えるとする
	ireg = '0.1 * (1 + tanh(40 * (5.0 * tanh(v(vp,com) / 6) - v(v5,com))))'  # 5 V を保つ出力電流。入力が低い間は入力に比例させる
	net = [
		'.subckt resonance80 vp com hv',
		f'.model NMOS VDMOS(VTO={vto} KP=115 RD=0.004 RS=0.002 RG=1.8 CJO=370p CGDMAX=400p CGDMIN=40p CGS=1094p IS=1e-12 RB=0.005 TT=1n BV=30)',
		f'.model NDRV VDMOS(VTO=1.5 KP=2 RD={ron_l - 0.24} RS=0.1 CGS=50p CGDMAX=20p CGDMIN=5p CJO=30p IS=1e-11 RB=1 BV=40)',
		f'.model NDRL VDMOS(VTO=1.5 KP=2 RD={ron_ll - 0.24} RS=0.1 CGS=50p CGDMAX=20p CGDMIN=5p CJO=30p IS=1e-11 RB=1 BV=40)',
		f'.model PDRV VDMOS(pchan VTO=-1.5 KP=2 RD={ron_h - 0.24} RS=0.1 CGS=50p CGDMAX=20p CGDMIN=5p CJO=30p IS=1e-11 RB=1 BV=40)',
		'.model DSS D(IS=2e-7 N=1.05 RS=1.5 CJO=10p BV=30)',
		'.model DSW D(IS=2.5n N=1.75 RS=0.6 CJO=1.5p BV=100 TT=4n)',
		f'CIN vp xi {cin}',
		f'RCIN xi com {max(loss.esr(cin, tand_x7r, f0), 0.005)}',
		f'BBO com v5 I = {ireg}',
		f'BBI vp com I = v(v5,com) * ({ireg}) / ({eta_reg} * (v(vp,com) + 0.1))',  # 降圧コンバータ。出力電力 / 効率を入力から引く
		'C5 v5 c5x 1u',  # 実基板の 5 V は C308 10 uF + C304 1 uF + 100 nF x 3。モデルは小さい側の 1 uF だけ
		f'RC5 c5x com {max(loss.esr(1e-6, tand_x7r, f0), 0.01)}',
		'RM1 v5 vm 10e3',
		'RM2 vm com 10e3',
		*loss.cap('CM', 'vm', 'com', 10e-9, tand_x7r, f0),
		f'RIQ1 v5 com {5 / iq_c}',
		f'RIQ2 v5 com {5 / iq_c}',
		f'RIQ3 v5 com {5 / iq_c}',
		f'RIQD v5 com {5 / iq_d}',
		f'RSN t0 com {rsn}',
		'DSA t0 com DSW',  # D302 BAV99: 消灯時に検出電圧を +-0.7 V で止める
		'DSB com t0 DSW',
		*loss.cap('CC', 't0', 'ipa', cc, tand_c0g, f0),
		f'RL ipa vm {rl}',
		f'RSER ipa ip {rser}',
		f'RH co ip {rh}',
		'C_IP ip com 3p',
		f'RF co im {rf}',
		*loss.cap('CF', 'im', 'com', cf, tand_c0g, f0),
		f'BCL cl 0 V = 0.5 + 0.5 * tanh(500 * (v(ip,im) + {vhys} * (2 * v(cld) - 1)))',  # U303: 共振電流の向きでブリッジを切り替える
		'R_CD cl cld 1e3',
		f'C_CD cld 0 {tpd_c / 0.69 / 1e3}',
		'BCO coi com V = v(v5,com) * (0.5 + 0.5 * tanh(8 * (v(cld) - 0.5)))',
		'R_CO coi co 40',
		'C_CO co com 5p',
		'R_PW co pw 100',
		'C_PW pw com 5p',
		'BDL dl 0 V = 0.5 + 0.5 * tanh(10 * (v(pw,com) - 2.5 + 1.0 * (2 * v(dld) - 1)))',  # U301 (TPS28225) の PWM 入力。3.5 V で上側、1.5 V で下側
		'R_DD dl dld 1e3',
		f'C_DD dld 0 {tdt / 1e3}',
		'BEN ens 0 V = 0.5 + 0.5 * tanh(8 * (v(en,com) - 1.4))',  # EN が低い間は上下とも止める
		f'REN v5 en {ren}',
		*loss.cap('CEN', 'en', 'com', cen, tand_c0g, f0),
		'BGL dgl com V = v(v5,com) * (1 - v(ens) * (0.5 - 0.5 * tanh(15 * (v(dld) - 0.25))))',
		'R_GLA dgl dgl2 20',
		'MLH gl dgl2 v5 v5 PDRV',
		'MLL gl dgl2 com com NDRL',
		'DBS v5 bst DSS',  # TPS28225 内蔵のブートストラップ ダイオード (コンデンサは C303)
		'CBS bst bsx 100n',
		f'RCBS bsx sw {max(loss.esr(100e-9, tand_x7r, f0), 0.01)}',
		'BGH dgh sw V = v(bst,sw) * (1 - v(ens) * (0.5 + 0.5 * tanh(15 * (v(dld) - 0.75))))',
		'R_GHA dgh dgh2 20',
		'MHH gu dgh2 bst bst PDRV',
		'MHL gu dgh2 sw sw NDRV',
		'C_GL gl com 10p',
		'C_GU gu sw 10p',
		f'RGN gl gn {rg}',
		f'RGP gu gp {rg}',
		'M1 vp gp sw sw NMOS',
		'M2 sw gn com com NMOS',
		f'CS x xs {cs}',
		f'RCS xs com {loss.esr(cs, tand_c0g, f0)}',
		*loss.winding('LS', 'sw', 'sl', ls, rls, lx, lrx),
		*loss.winding('P1', 'sl', 'x', lpri * al, rpri, px, prx),
		*loss.winding('S1', 't0', 'h0', lsec * al, rsec, sx, srx),
		loss.core_branch('CL1', 'S1b', 'h0', f0, 119 * ae, ve, temp),  # 鉄損は PC40 の 23 ℃ のデータ。承認図の PC95 より大きい側
		f'KT1 LP1 LS1 {k}',
		f'CW1 t0 h0 {cw}',
		f'RCW1 t0 h0 {loss.rpar(cw, tand_w, f0)}',
		f'CPS1 t0 x {cps}',
		f'RCPS1 t0 x {loss.rpar(cps, tand_w, f0)}',
		'CN0 h0 com 1p',
		f'RCN0 h0 com {loss.rpar(1e-12, tand_w, f0)}',
	]
	for i in range(1, nind + 1):
		a, b = f'h{i - 1}', 'hv' if i == nind else f'h{i}'
		cn = chvs if i == nind else cnode
		net += [f'RH{i} {a} H{i}a {rind}', f'LH{i}X H{i}a H{i}b {hx:.6g}', f'RH{i}X H{i}a H{i}b {hrx:.6g}', f'LH{i} H{i}b {b} {lind * alh - hx:.6g}', f'CH{i} {a} {b} {cself:.6g}']
		net += [f'CN{i} {b} com {cn}', f'RCN{i} {b} com {loss.rpar(cn, tand_w, f0)}']
	net += [
		f'CHV hv hx {chv}',
		f'RCHV hx hs {loss.esr(chv, tand_c0g, f0)}',
		f'CDV hs dvx {cdv}',
		f'RCDV dvx com {loss.esr(cdv, tand_c0g, f0)}',
		f'RBS hs com {rbs}',
		'DS1 hs v5 DSS',  # D304 BAT54S: 分圧点を 0 V 側に固定し、尖頭から尖頭までの電圧を見る
		'DS2 com hs DSS',
		f'RV1 v5 vr2 {rv1}',
		f'RV2 vr2 com {rv2}',
		*loss.cap('CV2', 'vr2', 'com', 10e-9, tand_x7r, f0),
		'BC2 c2 0 V = 0.5 + 0.5 * tanh(100 * (v(hs,com) - v(vr2,com)))',  # U304: 消灯時の過電圧で駆動を休ませる
		'R_C2D c2 c2d 1e3',
		f'C_C2D c2d 0 {tpd_c / 0.69 / 1e3}',
		'BC2O c2i com V = v(v5,com) * (0.5 - 0.5 * tanh(8 * (v(c2d) - 0.5)))',
		'R_C2O c2i c2o 40',
		'C_C2O c2o com 5p',
		'DEN2 en c2o DSS',  # D303 BAT54A: 2 つのリミッタの出力を EN に OR でつなぐ
		f'RS2 t0 c3p {rs2}',
		*loss.cap('CS2', 'c3p', 'com', cs2, tand_c0g, f0),
		f'RV3 v5 vr3 {rv3}',
		f'RV4 vr3 com {rv4}',
		*loss.cap('CV3', 'vr3', 'com', 10e-9, tand_x7r, f0),
		'BC3 c3 0 V = 0.5 + 0.5 * tanh(100 * (v(c3p,com) - v(vr3,com)))',  # U305: 点灯中の共振電流が増えすぎたら駆動を休ませる
		'R_C3D c3 c3d 1e3',
		f'C_C3D c3d 0 {tpd_c / 0.69 / 1e3}',
		'BC3O c3i com V = v(v5,com) * (0.5 - 0.5 * tanh(8 * (v(c3d) - 0.5)))',
		'R_C3O c3i c3o 40',
		'C_C3O c3o com 5p',
		'DEN3 en c3o DSS',
		'.ends',
	]
	return '\n'.join(net) + '\n'


def units() -> int:
	return 3
