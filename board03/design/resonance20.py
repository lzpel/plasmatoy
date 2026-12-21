import math


def build(
	*,
	lx: float = 33e-6,  # L01
	rlx: float = 0.19,
	lp: float = 36e-6,  # T01 一次 12 回
	rp: float = 0.2,
	n: float = 1350 / 12,
	rs: float = 505.0,
	k: float = 0.95,  # 仮定。仕様書に無い
	chv: float = 10e-12 * 2 / 3,  # C03-C08: 10 pF の 3 直列 x 2 並列
	cw: float = 8e-12,  # 巻線容量。仮定
	hfe: float = 240,  # D882H、1 A での値
	tr: float = 150e-9,  # 蓄積時間。仮定
	rb: float = 2200.0,  # R01
	vz: float = 38.6,  # D02 (SMBJ33A) が導通し始める電圧
	cz: float = 1.0e-9,
	c1: float = 1e-6,  # C01
) -> str:  # board02 に電圧測定の端子は無いので mon はつながない。IN / OUT ピンは 1 枚の評価に効かないので省いた。磁気飽和は含まない
	bf = hfe * (1 + math.sqrt(1 + 4 * 1.0 / 3.0)) / 2  # 1 A での hFE を SPICE の BF へ直す (IKF=3)
	return f""".subckt resonance20 vp com hv mon
.model QN NPN(IS=2e-13 BF={bf:.1f} IKF=3 VAF=80 BR=20 RB=1 RC=0.08 RE=0.02 CJE=200p CJC=110p TF=3n TR={tr})
.model DSCH D(IS=2u N=1.05 RS=0.5 CJO=100p)
.model DTVS D(IS=1n RS=0.3 BV={vz} IBV=1m CJO={cz} M=0.4)
C1 vp xc {c1}
RC1 xc com 0.01
LX vp xa {lx}
RLX xa xb {rlx + rp}
LP xb c {lp}
LS s hi {lp * n ** 2}
KT LP LS {k}
RS hi hv {rs}
CW hv s {cw}
CHV hv com {chv}
Q1 c s com QN
RB vp s {rb}
D1 com s DSCH
D2 com c DTVS
.ends
"""


def units() -> int:  # 基板に並べる個数。テストは 1 個ぶんを解析し、この個数を掛けた合計で 20 W を求める
	return 1
