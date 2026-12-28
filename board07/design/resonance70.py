def build(
	*,
	lr: float = 33e-6,  # power70 と共用の 33 uH 3 A バラスト (C3002653)
	rlr: float = 0.19,
	cr: float = 1e-6,  # Basic 1 uF 50 V X7R 2 並列相当 (C28323)
	cp: float = 68e-9,  # 一次並列 LCC 共振容量 68 nF 250 V 1206 X7R (C513585): 高圧 C ゼロで 210-235 kHz 化
	ls: float = 3.5e-3,  # XR XREPC25-S251012 (C52766624) 二次 180T (2UEW 0.30 mm, 3.50 mH +-10%)
	n: float = 180 / 8,  # 一次 8T (2UEW 0.50 mm x 3P) : 二次 180T = 1 : 22.5
	rp: float = 0.02,  # 一次 8T 0.50 mm x 3P 直流抵抗見積もり
	rs: float = 2.7,  # XREPC25-S251012 二次 DCR 2.7 Ohm max
	k: float = 0.985,  # EPC25 2 層毎テープ巻き結合係数
	cw: float = 25e-12,  # EPC25 180T 二次寄生容量見積もり
	lct1: float = 51e-6,  # TDK B82793S0513N201 (C97047) 51 uH 1:1 800 mA 250 V セクタ巻 CMC
	lct2: float = 51e-6,
	kct: float = 0.977,  # データシート Lstray = 2.3 uH / 51 uH より sqrt(1 - 2.3/51)
	rct1: float = 0.14,  # B82793S0513N201 DCR 140 mOhm typ
	rct2: float = 0.14,
	cww: float = 5e-12,  # セクタ巻のため低巻線間容量
	cct: float = 6.8e-9,  # Basic 0603 6.8 nF (C1631): 210-235 kHz 位相整合 (150 kOhm / Ce=40pF / DBD 全域安定)
	rbur: float = 4700.0,  # Basic 0603 4.7 kOhm (C23162): 負担抵抗
	cgac: float = 100e-9,  # Basic 0603 100 nF (C14663): CT ゲート AC 結合 (Vth 個体差全幅起動 + 停止貫通ゼロ)
	bv_z: float = 5.1,  # Preferred SOD-123 BZT52C5V1 (C19077401): ±5.8 V ゲート保護
	variance: int = 0,  # MOSFET しきい値個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:
	lp = ls / n ** 2  # 3.5 mH / 22.5^2 = 6.9136 uH
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A データシート VGS(th): 0.65 / 1.05 / 1.45 V
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A データシート VGS(th): -0.50 / -0.90 / -1.30 V
	return f""".subckt resonance70 vp com hv
.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZ D(IS=1n RS=5 BV={bv_z} IBV=5m CJO=30p)
CIN vp xi 1.0u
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
CP pbus com {cp}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 sb1 p8 {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
LCT1 p8 ct1r {lct1}
RCT1 ct1r com {rct1}
LCT2 sw ct2 {lct2}
KCT LCT1 LCT2 {kct}
RCT2 ct2 ct2r {rct2}
CWW p8 sw {cww}
CCT ct2r sw {cct}
RBUR ct2r sw {rbur}
CGAC ct2r vg {cgac}
.ends
"""


def build_ring(
	*,
	name: str = 'resonance70_ring',
	ro: float = 1e3,  # Basic 0603 1 kOhm (C21190): SW -> OUT (0 deg)
	rk: float = 2.2e3,  # Basic 0603 2.2 kOhm (C4190): IN -> CK -> P8 (180 deg inverted)
	ck: float = 100e-9,  # Basic 0603 100 nF (C14663): AC 結合で 120 度 3 相リング同期
	ls: float = 3.5e-3,
	lct: float = 51e-6,
	variance: int = 0,
) -> str:
	sub = build(ls=ls, lct1=lct, lct2=lct, variance=variance).replace('.subckt resonance70 vp com hv', f'.subckt {name} vp com hv inp outp')
	return sub.replace('.ends', f'RO sw outp {ro}\nRK inp rk1 {rk}\nCK rk1 p8 {ck}\n.ends')


def units() -> int:
	return 3
