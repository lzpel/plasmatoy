def build(
	*,
	fsw: float = 74.5e3,  # IR2153 の発振周波数 (RT=10k, CT=1nF 相当)
	td: float = 1.2e-6,  # IR2153 のデッドタイム
	lr: float = 33e-6,  # バラスト兼共振チョーク (C408470: 33 uH 3 A、power30 と共用)
	rlr: float = 0.19,  # C408470 の直流抵抗上限
	cr: float = 1e-6,  # 直流阻止コンデンサ (1 uF 50 V X7R 並列)
	lp: float = 36e-6,  # XRSUTFEE16-H1 一次片側 12 回 (28-45 uH の中央値)
	rp: float = 0.2,  # 一次片側の直流抵抗
	n: float = 1350 / 12,
	rs: float = 505.0,  # 二次 1350 回の直流抵抗
	k: float = 0.95,  # 仮定。仕様書に無い
	cw: float = 8e-12,  # 巻線容量。仮定
	cd1: float = 10e-12 / 3,  # 10 pF 3 kV (C47345148) の 3 直列
	cd2: float = 470e-12,  # 1N4148W (100 V) に余裕を持たせる分圧比
	ch: float = 470e-12,
	ra: float = 2e6,
	rm: float = 160e3,  # テスターの 10 MOhm と並列で mon がピークの 1/1000 になる値
) -> str:  # XRSUTFEE16-H1 を 2 個並列にし、IR2153 + EG2104 のフルブリッジ (AO3400A x 4) で 20 V 駆動する案。コア損失と飽和は含まない
	t = 1 / fsw
	ton = 0.5 * t - td
	ls = lp * n ** 2
	return f""".subckt resonance31 vp com hv mon
.model NMOS VDMOS(VTO=1.05 KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model DBST D(IS=1u N=1.05 RS=0.3 CJO=50p BV=60)
.model DZ10 D(IS=1n RS=5 BV=10.0 IBV=5m CJO=30p)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
CIN vp xi 10u
RCIN xi com 0.01
RVD vp vdd 680
DZVD com vdd DZ10
CVD vdd com 2.2u
RQI vdd com 2000
DB1 vdd vb1 DBST
CBST1 vb1 sw1 100n
DB2 vdd vb2 DBST
CBST2 vb2 sw2 100n
VA a_ref com PULSE(0 1 0.2m 20n 20n {ton} {t})
VB b_ref com PULSE(0 1 {0.2e-3 + 0.5 * t} 20n 20n {ton} {t})
BUV uv com V = 0.5 * (1 + tanh((v(vdd,com) - 8.5) / 0.1))
BGH1H vb1 ghs1 I = v(vb1,ghs1) * (0.045 * v(a_ref,com) * v(uv,com))
BGH1L ghs1 sw1 I = v(ghs1,sw1) * (0.045 * (1 - v(a_ref,com)))
BGL1H vdd gls1 I = v(vdd,gls1) * (0.045 * v(b_ref,com) * v(uv,com))
BGL1L gls1 com I = v(gls1,com) * (0.045 * (1 - v(b_ref,com)))
BGH2H vb2 ghs2 I = v(vb2,ghs2) * (0.045 * v(b_ref,com) * v(uv,com))
BGH2L ghs2 sw2 I = v(ghs2,sw2) * (0.045 * (1 - v(b_ref,com)))
BGL2H vdd gls2 I = v(vdd,gls2) * (0.045 * v(a_ref,com) * v(uv,com))
BGL2L gls2 com I = v(gls2,com) * (0.045 * (1 - v(a_ref,com)))
M1 vp ghs1 sw1 sw1 NMOS
M2 sw1 gls1 com com NMOS
M3 vp ghs2 sw2 sw2 NMOS
M4 sw2 gls2 com com NMOS
CR sw1 xcr {cr}
LR xcr xlr {lr}
RLR xlr pbus {rlr}
RP1 pbus pa1 {rp}
LP1 pa1 sw2 {lp}
LS1 com sb1 {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
RP2 pbus pa2 {rp}
LP2 pa2 sw2 {lp}
LS2 com sb2 {ls}
KT2 LP2 LS2 {k}
RS2 sb2 hv {rs}
CW2 hv com {cw}
CD1 hv d {cd1}
CD2 d com {cd2}
D1 com d DS
D2 d p DS
CH p com {ch}
RA p mon {ra}
RM mon com {rm}
.ends
"""


def units() -> int:  # 基板に並べる共振回路の個数 (1 枚あたりトランス 2 個並列、計 6 個)
	return 3
