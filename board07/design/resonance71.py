def build(
	*,
	lr: float = 10e-6,  # Sunlord MWSA0605S-100MT (C408467) 10 uH, Isat 4.24 A max, DCR 60 mOhm max: board07 の 33 uH と同じ外形
	rlr: float = 0.85,  # 推定: Sunlord のデータシートに交流特性が無いため、同クラスの Vishay IHLP-2525EZ-01 10 uH の損失係数 (文書 34251) で 200 kHz 1.3 A rms の鉄損 + 交流銅損を等価直列抵抗にした値
	cr: float = 1e-6,  # Basic 1 uF 50 V X7R 2 並列相当 (C28323)
	cp: float = 10e-9,  # TDK C3216C0G2J103JT000N (C342714) 10 nF 630 V C0G 1206: 共振容量のうち巻線容量に頼らないぶん
	ls: float = 330e-3,  # XR XREP13-S251007 (C52766618) 二次 Pin 7-9 450T (2UEW 0.10 mm, 330 mH 参考値, ギャップ無し)
	n: float = 450 / 10,  # 一次 5T + 5T (2UEW 0.60 mm, Pin 1-4 と Pin 2-5 を直列) : 二次 225T + 225T = 1 : 45
	rp: float = 0.04,  # 仮定: 一次 10T の 230 kHz 交流抵抗 (直流は約 15 mOhm)
	rs: float = 35.0,  # XREP13-S251007 二次 DCR 35 Ohm max
	k: float = 0.99,  # 仮定: 承認図に漏れインダクタンスの記載が無い
	cw: float = 15e-12,  # 仮定: 承認図に無く未実測。10-20 pF を想定し、出力はこの値にほぼ比例する
	rcore: float = 1650.0,  # 推定: 1 kVrms 230 kHz (0.11 T) の鉄損 0.3 W を一次換算した並列抵抗
	lct1: float = 4.7e-3,  # Mentech CM0403CG (C134920) 1:1 4.7 mH 800 V SOP-4 二次 Pin 9 直列
	lct2: float = 4.7e-3,
	kct: float = 0.99,  # バイファイラ巻コモンモードチョーク結合係数
	rct1: float = 0.7,  # CM0403CG DCR 700 mOhm max
	rct2: float = 0.7,
	cww: float = 25e-12,  # バイファイラ巻線間寄生容量の見積もり
	cct: float = 100e-12,  # Basic 0603 100 pF C0G (C14858): 同調させず、ゲートのリンギングだけ抑える
	rbur: float = 220.0,  # Basic 0603 220 Ohm (C22962): 非同調の負担抵抗。CT の公差 (-30/+50%) が周波数に効かない
	cgac: float = 100e-9,  # Basic 0603 100 nF (C14663): CT ゲート AC 結合
	bv_z: float = 5.1,  # Preferred SOD-123 BZT52C5V1 (C19077401): ゲート保護
	variance: int = 0,  # MOSFET しきい値個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:
	lp = ls / n ** 2  # 330 mH / 45^2 = 163 uH (承認図の一次 32-60 uH x 2 巻線直列 = 128-240 uH の範囲内)
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A データシート VGS(th): 0.65 / 1.05 / 1.45 V
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A データシート VGS(th): -0.50 / -0.90 / -1.30 V
	return f""".subckt resonance71 vp com hv
.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZ D(IS=1n RS=5 BV={bv_z} IBV=5m CJO=30p)
CIN vp xi 1.0u
RCIN xi com 0.01
RB1 vp gn 47k
D2 gn gma DS
D2B gma vg DS
D3 vg gmb DS
D3B gmb gp DS
RB2 gp com 47k
CBP1 gn vg 100n
CBP2 vg gp 100n
DZ1 vg z1 DZ
DZ2 sw z1 DZ
M1 vp gn sw sw NMOS
M2 com gp sw sw PMOS
CR sw xcr {cr}
LR xcr xlr {lr}
RLR xlr pbus {rlr}
CP pbus com {cp}
RCORE pbus com {rcore}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 sb1 p9 {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
LCT1 p9 ct1r {lct1}
RCT1 ct1r com {rct1}
LCT2 sw ct2 {lct2}
KCT LCT1 LCT2 {kct}
RCT2 ct2 ct2r {rct2}
CWW p9 sw {cww}
CCT ct2r sw {cct}
RBUR ct2r sw {rbur}
CGAC ct2r vg {cgac}
.ends
"""


def units() -> int:
	return 3
