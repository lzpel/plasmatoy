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
	lct1: float = 0.4e-6,  # 1:50 SMD カレントトランス一次 (1 回相当、直列挿入)
	lct2: float = 1.0e-3,  # 同二次 (50 回、フローティング出力で VG-SW を直接駆動)
	kct: float = 0.98,
	rct2: float = 5.0,
	cct: float = 47e-9,  # 50 kHz 無負荷異常発振を抑え 23-25 kHz へロックする位相容量
	rbur: float = 680.0,  # CT 負担抵抗 (1:50 の低電流で発熱を抑えつつ 50-100 ns で急峻駆動)
	rg: float = 15.0,
) -> str:
	ls = lp * n ** 2
	return f""".subckt resonance52 vp com hv
.model NMOS VDMOS(VTO=1.05 KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO=-1.05 KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZ9 D(IS=1n RS=5 BV=9.1 IBV=5m CJO=30p)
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
DZ1 vg z1 DZ9
DZ2 sw z1 DZ9
M1 vp gn sw sw NMOS
M2 com gp sw sw PMOS
CR sw xcr {cr}
LR xcr xlr {lr}
RLR xlr ct1a {rlr}
LCT1 ct1a ct1b {lct1}
RCTA ct1b pbus 0.05
LCT2 ct2 sw {lct2}
KCT LCT1 LCT2 {kct}
RCT2 ct2 ct2r {rct2}
CCT ct2r sw {cct}
RBUR ct2r sw {rbur}
RG ct2r vg {rg}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 sb1 com {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
.ends
"""


def units() -> int:
	return 3
