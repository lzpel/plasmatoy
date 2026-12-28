def build(
	*,
	lr: float = 33e-6,  # power60 と共用の 33 uH 3 A バラスト
	rlr: float = 0.19,
	cr: float = 1e-6,  # 1 uF 50 V X7R 2 並列相当
	lp: float = 125e-6,  # XRSUTFURS18.5-H1 一次 12 回
	rp: float = 0.25,
	n: float = 2400 / 12,
	rs: float = 822.0,
	k: float = 0.96,
	cw: float = 8e-12,
	lct1: float = 4.7e-3,  # Mentech CM0403CG (C134920) 1:1 4.7 mH 800 V SOP-4 二次 Pin 4 直列
	lct2: float = 4.7e-3,  # 同二次巻線 (フローティングで VG-SW を直接駆動)
	kct: float = 0.99,  # バイファイラ巻コモンモードチョーク結合係数
	rct1: float = 0.7,  # CM0403CG DCR 700 mOhm max
	rct2: float = 0.7,
	cww: float = 25e-12,  # バイファイラ巻線間寄生容量の見積もり
	cct: float = 6.8e-9,  # Basic 0603 6.8 nF (C1631): 無負荷高圧着火 + 点灯後 ~24-26 kHz 復帰
	rbur: float = 4700.0,  # Basic 0603 4.7 kOhm (C23162): 負担抵抗
	cgac: float = 100e-9,  # Basic 0603 100 nF (C14663): CT ゲート AC 結合 (DC 短絡を絶ち Vth 最大個体でも 100% 起動)
	bv_z: float = 5.1,  # Preferred SOD-123 BZT52C5V1 (C19077401): コア V*us 余裕と |Vgs| < 8 V を両立
	variance: int = 0,  # MOSFET しきい値個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:
	ls = lp * n ** 2
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A データシート VGS(th): 0.65 / 1.05 / 1.45 V
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A データシート VGS(th): -0.50 / -0.90 / -1.30 V
	return f""".subckt resonance54 vp com hv
.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZ D(IS=1n RS=5 BV={bv_z} IBV=5m CJO=30p)
CIN vp xi 0.7u
RCIN xi com 0.01
RB1 vp gn 47k
D2 gn vg DS
D3 vg gp DS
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
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 sb1 p4 {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
LCT1 p4 ct1r {lct1}
RCT1 ct1r com {rct1}
LCT2 sw ct2 {lct2}
KCT LCT1 LCT2 {kct}
RCT2 ct2 ct2r {rct2}
CWW p4 sw {cww}
CCT ct2r sw {cct}
RBUR ct2r sw {rbur}
CGAC ct2r vg {cgac}
.ends
"""


def build_ring(
	*,
	name: str = 'resonance54_ring',
	ro: float = 1e3,  # Basic 0603 1 kOhm (C21190): SW -> OUT (0 deg)
	rk: float = 2.2e3,  # Basic 0603 2.2 kOhm (C4190): IN -> CK -> P4 (180 deg inverted)
	ck: float = 100e-9,  # Basic 0603 100 nF (C14663): AC 結合で 120 度 3 相リング同期
	lp: float = 125e-6,
	lct: float = 4.7e-3,
	variance: int = 0,
) -> str:
	sub = build(lp=lp, lct1=lct, lct2=lct, variance=variance).replace('.subckt resonance54 vp com hv', f'.subckt {name} vp com hv inp outp')
	return sub.replace('.ends', f'RO sw outp {ro}\nRK inp rk1 {rk}\nCK rk1 p4 {ck}\n.ends')


def units() -> int:
	return 3
