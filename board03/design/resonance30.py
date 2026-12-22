def build(
	*,
	np_half: int = 6,  # 一次は中点タップつきで 6 + 6 回
	ns: int = 730,
	nfb: int = 1,  # ベース駆動の巻線
	al: float = 330e-9,  # ギャップ入りコアの AL [H/回^2]。ETD29 級 (断面積 76 mm2) を想定
	kpp: float = 0.995,
	kps: float = 0.96,  # 仮定
	rp: float = 0.012,  # 一次の片側
	rs: float = 100.0,  # 二次。線径 0.1 mm で約 40 m
	cw: float = 8e-12,  # 巻線容量。仮定
	cres: float = 100e-9,  # 一次の共振コンデンサ
	lf: float = 100e-6,  # 給電チョーク
	rlf: float = 0.1,
	rb: float = 330.0,  # ベース電流を決める。約 58 mA
	cb: float = 30e-12,  # 直列のバラスト。91 pF 3 kV の 3 直列。無負荷の高圧を保ったまま負荷時の電力を決める
	cd1: float = 3.3e-12,  # 測定用の分圧の高圧側
	cd2: float = 330e-12,
	ch: float = 470e-12,
	ra: float = 2e6,
	rm: float = 115e3,  # テスターの 10 MOhm と並列で、mon がピークの 1/1000 になる値
) -> str:  # 電流給電プッシュプルの自励共振 (Royer)。コアの損失と飽和は含まない
	lh = al * np_half ** 2
	return f""".subckt resonance30 vp com hv mon
.model QP NPN(IS=5e-13 BF=150 IKF=8 VAF=100 BR=10 RB=0.5 RC=0.03 RE=0.01 CJE=600p CJC=150p TF=2n TR=100n)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
C1 vp x1 10u
RC1 x1 com 0.01
LF vp f1 {lf}
RLF f1 ct {rlf}
LP1 c1 t1 {lh}
RP1 t1 ct {rp}
LP2 ct t2 {lh}
RP2 t2 c2 {rp}
LS sa com {al * ns ** 2}
LFB b2 fb1 {al * nfb ** 2}
RFB fb1 b1 0.05
KPP LP1 LP2 {kpp}
KS1 LP1 LS {kps}
KS2 LP2 LS {kps}
KF1 LFB LP1 0.98
KF2 LFB LP2 0.98
KFS LFB LS 0.94
CR c1 c2 {cres}
Q1 c1 b1 com QP
Q2 c2 b2 com QP
RB vp b1 {rb}
RS sa sh {rs}
CW sh com {cw}
CB sh hv {cb}
CD1 hv d {cd1}
CD2 d com {cd2}
D1 com d DS
D2 d p DS
CH p com {ch}
RA p mon {ra}
RM mon com {rm}
.ends
"""


def units() -> int:  # 基板に並べる個数。テストは 1 個ぶんを解析し、この個数を掛けた合計で 20 W を求める
	return 1
