def build(
	*,
	fsw: float = 400e3,
	l: float = 33e-6,  # 共振バラストと共用する 33 uH 3 A インダクタ
	dcr: float = 0.05,
	rs: float = 0.047,  # ピーク電流制限 0.1 V / 47 mOhm = 2.13 A (USB 3 A 以下を保証)
	slope: float = 0.16e6,  # D > 0.5 (5 V 入力) でのサブハーモニック発振防止スロープ補償 [A/s]
	ron: float = 0.03,
	rf: float = 0.05,
	cin: float = 22e-6 * 0.7,
	cout: float = 3 * 22e-6 * 0.45,
	esr: float = 0.005,
	rtop: float = 182e3,  # 目標 19.2 V < 20 V 素通し (約 19.4 V) で 20 V 入力時は昇圧停止
	rbot: float = 10e3,
	gm: float = 200e-6,
	rc: float = 24e3,  # 5 V 入力時の RHPZ から離す Type II 位相補償
	cc: float = 33e-9,
	tss: float = 2e-3,
	dmax: float = 0.9,
	ton_min: float = 150e-9,
) -> str:
	t = 1 / fsw
	return f""".subckt power50 vbus com vout
.model DSK D(IS=1e-5 N=1.1 RS=0.03 CJO=300p)
RF vbus vin {rf}
CIN vin xi {cin}
RCIN xi com {esr}
L1 vin la {l}
RL1 la sw {dcr}
BSW sw cs I = v(sw,cs) * ({1 / ron} * 0.5 * (1 + tanh(20 * (v(q,com) - 0.5))) + 1u)
CSW sw com 200p
RS cs com {rs}
D1 sw vout DSK
COUT vout xo {cout}
RCOUT xo com {esr}
RT vout fb {rtop}
RB fb com {rbot}
VSS ss com PWL(0 0 {tss} 1)
BEA com comp I = max(min({gm}*(v(ss,com)-v(fb,com)), 100u), -100u)
RC comp cz {rc}
CC cz com {cc}
CP comp com 100p
BCL comp com I = (v(comp,com) > 1) ? ((v(comp,com)-1)*10m) : ((v(comp,com) < 0) ? (v(comp,com)*10m) : 0)
VCK set com PULSE(0 1 0 5n 5n {ton_min} {t})
VDM dmax com PULSE(0 1 {dmax * t} 5n 5n {(1 - dmax) * t - 20e-9} {t})
VRMP ramp com PULSE(0 {slope * rs * t} 0 {t - 20e-9} 10n 1n {t})
BRST rst com V = max(v(dmax,com), 0.5 * (1 + tanh((v(cs,com) + v(ramp,com) - 0.1 * v(comp,com)) / 0.5m)))
BSET sg com V = v(set,com) * 0.5 * (1 + tanh((v(comp,com) - 0.03) / 5m))
BQ com q I = 1m * (v(sg,com) * (1 - v(q,com)) - (1 - v(sg,com)) * v(rst,com) * v(q,com)) + 0.2m * (0.5 * (1 + tanh(20 * (v(q,com) - 0.5))) - v(q,com))
CQ q com 10p
RQ q com 1G
.ends
"""
