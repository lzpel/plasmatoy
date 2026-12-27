def build(
	*,
	fsw: float = 33.0e3,  # IR2153 の発振周波数 (RT=22k, CT=1nF 相当)
	td: float = 1.2e-6,  # IR2153 のデッドタイム
	lr: float = 33e-6,  # バラスト兼共振チョーク (C408470: 33 uH 3 A、power30 と共用)
	rlr: float = 0.19,  # C408470 の直流抵抗上限
	cr: float = 1e-6,  # 直流阻止コンデンサ (1 uF 50 V X7R 並列)
	lp: float = 125e-6,  # XRSUTFURS18.5-H1 一次 12 回 (100-150 uH の中央値)
	rp: float = 0.25,  # 一次 12 回 (0.19 mm) の見積もり抵抗
	n: float = 2400 / 12,
	rs: float = 822.0,  # 二次 2400 回 (0.07 mm) の直流抵抗上限
	k: float = 0.96,  # 漏れインダクタンス 10 uH 以下 (125 uH に対し k >= 0.96)
	cw: float = 8e-12,  # 巻線容量。仮定
	cd1: float = 10e-12 / 3,  # 10 pF 3 kV (C47345148) の 3 直列
	cd2: float = 470e-12,  # 1N4148W (100 V) に余裕を持たせる分圧比
	ch: float = 470e-12,
	ra: float = 2e6,
	rm: float = 169e3,  # テスターの 10 MOhm と並列で mon がピークの 1/1000 になる値 (E96)
) -> str:  # 量産トランス XRSUTFURS18.5-H1 (C49451324) 1 個を IR2153 ハーフブリッジ (AO3400A x 2) で 20 V 駆動する案。コア損失と飽和は含まない
	t = 1 / fsw
	ton = 0.5 * t - td
	ls = lp * n ** 2
	return f""".subckt resonance32 vp com hv mon
.model NMOS VDMOS(VTO=1.05 KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model DBST D(IS=1u N=1.05 RS=0.3 CJO=50p BV=60)
.model DZ10 D(IS=1n RS=5 BV=10.0 IBV=5m CJO=30p)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
CIN vp xi 10u
RCIN xi com 0.01
RVD vp vdd 1000
DZVD com vdd DZ10
CVD vdd com 2.2u
RQI vdd com 3000
DB vdd vb DBST
CBST vb sw 100n
VHO ho_ref com PULSE(0 1 0.2m 20n 20n {ton} {t})
VLO lo_ref com PULSE(0 1 {0.2e-3 + 0.5 * t} 20n 20n {ton} {t})
BUV uv com V = 0.5 * (1 + tanh((v(vdd,com) - 8.5) / 0.1))
BGHH vb ghs I = v(vb,ghs) * (0.045 * v(ho_ref,com) * v(uv,com))
BGHL ghs sw I = v(ghs,sw) * (0.045 * (1 - v(ho_ref,com)))
BGLH vdd gls I = v(vdd,gls) * (0.045 * v(lo_ref,com) * v(uv,com))
BGLL gls com I = v(gls,com) * (0.045 * (1 - v(lo_ref,com)))
M1 vp ghs sw sw NMOS
M2 sw gls com com NMOS
CR sw xcr {cr}
LR xcr xlr {lr}
RLR xlr pbus {rlr}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 com sb1 {ls}
KT1 LP1 LS1 {k}
RS1 sb1 hv {rs}
CW1 hv com {cw}
CD1 hv d {cd1}
CD2 d com {cd2}
D1 com d DS
D2 d p DS
CH p com {ch}
RA p mon {ra}
RM mon com {rm}
.ends
"""


def units() -> int:  # 基板に並べる共振回路の個数 (1 枚あたりトランス 1 個、計 3 個)
	return 3
