def build(
	*,
	lr: float = 33e-6,
	rlr: float = 0.19,
	cr: float = 1e-6,
	lp: float = 125e-6,
	rp: float = 0.25,
	n: float = 2400 / 12,
	rs: float = 822.0,
	k: float = 0.96,
	cw: float = 8e-12,
	cd1: float = 10e-12 / 3,
	cd2: float = 470e-12,
	ch: float = 470e-12,
	ra: float = 2e6,
	rm: float = 169e3,
	rsens: float = 10e3,  # 案 A1: 高圧 3.33 pF 容量微分電流を 10 kOhm で電圧検出
) -> str:
	ls = lp * n ** 2
	return f""".subckt resonance41 vp com hv mon
.model NMOS VDMOS(VTO=1.05 KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model DBST D(IS=1u N=1.05 RS=0.3 CJO=50p BV=60)
.model DZ10 D(IS=1n RS=5 BV=10.0 IBV=5m CJO=30p)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
CIN vp xi 10u
RCIN xi com 0.01
RVD vp vdd 1000
DZVD com vdd DZ10
CVD vdd com 2.2u
RV1 vdd vref 10k
RV2 vref com 10k
CVR vref com 100n
DB vdd vb DBST
CBST vb sw 100n
BUV uv com V = 0.5 * (1 + tanh((v(vdd,com) - 8.0) / 0.1))
CST vdd st_n 10n
RST st_n com 2.2k
BKICK kick com V = 0.4 * 0.5 * (1 + tanh((v(st_n,com) - 2.0) / 0.2)) * 0.5 * (1 + tanh((v(vdd,com) - 8.2) / 0.1))
CD1 hv div_d {cd1}
CD2 div_d com {cd2}
D1 com div_d DS
D2 div_d p_pk DS
CH p_pk com {ch}
RA p_pk mon {ra}
RM mon com {rm}
CSENS hv sens_a {cd1}
RSENS sens_a vref {rsens}
DFC1 vref sens_a DS
DFC2 sens_a vref DS
BHYS hys com V = 0.08 * (v(cmp_out,com) / 10.0 - 0.5)
BCMP cmp_raw com V = 10.0 * 0.5 * (1 + tanh(((v(sens_a,com) - v(vref,com)) + v(hys,com) + v(kick,com)) / 0.005))
RCMP cmp_raw cmp_out 1k
CCMP cmp_out com 200p
BHI hi_r com V = 0.5 * (1 + tanh((v(cmp_out,com) - 2.5) / 0.1))
BLO lo_r com V = 0.5 * (1 + tanh((2.5 - v(cmp_out,com)) / 0.1))
RDH hi_r dh 1k
CDH dh com 520p
BHO ho_cmd com V = min(v(hi_r,com), 0.5 * (1 + tanh((v(dh,com) - 0.63) / 0.02)))
RDL lo_r dl 1k
CDL dl com 520p
BLO2 lo_cmd com V = min(v(lo_r,com), 0.5 * (1 + tanh((v(dl,com) - 0.63) / 0.02)))
BGHH vb ghs I = v(vb,ghs) * (0.045 * v(ho_cmd,com) * v(uv,com))
BGHL ghs sw I = v(ghs,sw) * (0.045 * (1 - v(ho_cmd,com)))
BGLH vdd gls I = v(vdd,gls) * (0.045 * v(lo_cmd,com) * v(uv,com))
BGLL gls com I = v(gls,com) * (0.045 * (1 - v(lo_cmd,com)))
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
.ends
"""


def units() -> int:
	return 3
