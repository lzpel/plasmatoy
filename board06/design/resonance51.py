def build(
	*,
	lr: float = 33e-6,  # power50 と共用の 33 uH 3 A バラスト
	rlr: float = 0.19,
	cr: float = 1e-6,  # 1 uF 50 V X7R 2 並列相当
	lp: float = 125e-6,  # XRSUTFURS18.5-H1 一次 12 回
	rp: float = 0.25,
	n: float = 2400 / 12,
	rs: float = 822.0,
	k: float = 0.96,
	cw: float = 8e-12,
	cfb: float = 33e-12 / 3,  # 33 pF 3 kV x 3 直列 = 11 pF (9 kV 耐圧・高圧ブートストラップ帰還)
	rlag: float = 22e3,  # Basic 22 kOhm / 100 pF x 2 で位相整合 (発振 IC・ドライバ IC 不使用)
	clag: float = 100e-12,
	variance: int = 0,  # MOSFET しきい値個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:
	ls = lp * n ** 2
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A データシート VGS(th): 0.65 / 1.05 / 1.45 V
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A データシート VGS(th): -0.50 / -0.90 / -1.30 V
	return f""".subckt resonance51 vp com hv
.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZ10 D(IS=1n RS=5 BV=10.0 IBV=5m CJO=30p)
CIN vp xi 5u
RCIN xi com 0.01
RB1 vp gn 47k
D1 gn gm1 DS
D2 gm1 vg DS
D3 vg gm2 DS
D4 gm2 gp DS
RB2 gp com 47k
CBP1 gn vg 100n
CBP2 vg gp 100n
DZ1 vg z1 DZ10
DZ2 sw z1 DZ10
M1 vp gn sw sw NMOS
M2 com gp sw sw PMOS
CR sw xcr {cr}
LR xcr xlr {lr}
RLR xlr pbus {rlr}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 sb1 com {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
CF hv f1 {cfb}
RF1 f1 f2 {rlag}
CF1 f2 com {clag}
RF2 f2 vg {rlag}
CF2 vg com {clag}
.ends
"""


def units() -> int:
	return 3
