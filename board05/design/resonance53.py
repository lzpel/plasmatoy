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
	cfb: float = 33e-12 / 3,  # 33 pF 3 kV x 3 直列 = 11 pF (高圧帰還)
	rlag: float = 22e3,  # 2 次 RC 位相整合 (22 kOhm / 390 pF x 2 で無負荷 2.6 kV 安全ロック)
	clag: float = 390e-12,
	cdrv: float = 4.7e-9,  # ゲート結合容量 (ツェナー充放電損を抑えつつ 10 V 振幅を伝達)
	ron: float = 100.0,  # 非対称ゲート抵抗 (1N4148W で高速 OFF、100 Ohm でデッドタイム付き ON)
) -> str:
	ls = lp * n ** 2
	return f""".subckt resonance53 vp com hv
.model NMOS VDMOS(VTO=1.05 KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO=-1.05 KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model QN NPN(IS=1e-14 BF=200 VAF=100 IKF=0.2 CJE=8p CJC=4p TF=0.3n TR=50n RB=10 RC=1)
.model QP PNP(IS=1e-14 BF=200 VAF=100 IKF=0.2 CJE=10p CJC=5p TF=0.4n TR=60n RB=10 RC=1)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZ9 D(IS=1n RS=5 BV=9.1 IBV=5m CJO=30p)
CIN vp xi 5u
RCIN xi com 0.01
RBIAS1 vp b1 100k
RBIAS2 b1 com 3.9k
DREV com b1 DS
RBIN vgin b1 4.7k
Q1 vc1 b1 com QN
RC1 vp vc1 4.7k
RQ2B vc1 b2 10k
C2S vc1 b2 47p
Q2 vc2 b2 vp QP
RC2 vc2 com 4.7k
QBN vp vc2 vsq QN
QBP com vc2 vsq QP
CGP vsq gp1 {cdrv}
RGP_ON gp1 gp {ron}
DGP_OFF gp1 gp DS
DZP gp vp DZ9
RGP_PD vp gp 47k
CGN vsq gn1 {cdrv}
RGN_ON gn1 gn {ron}
DGN_OFF gn gn1 DS
DZN com gn DZ9
RGN_PD gn com 47k
M1 sw gp vp vp PMOS
M2 sw gn com com NMOS
CR sw xcr {cr}
LR xcr xlr {lr}
RLR xlr pbus {rlr}
RP1 pbus pa1 {rp}
LP1 com pa1 {lp}
LS1 sb1 com {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
CF hv f1 {cfb}
RF1 f1 f2 {rlag}
CF1 f2 com {clag}
RF2 f2 vgin {rlag}
CF2 vgin com {clag}
.ends
"""


def units() -> int:
	return 3
