import math

from design import loss


def build(
	*,
	fsw: float = 400e3,  # XL6008E1 (C73012) 内蔵 400 kHz 発振
	l: float = 33e-6,  # 33 uH 3 A インダクタ (C3002653)
	dcr: float = 0.05,
	ql: float = 25.0,  # 推定。400 kHz のリップル電流に対するインダクタの Q (巻線の交流抵抗と鉄損)。交流損失のデータなし
	tand: float = 0.025,  # X7R の規格上限 2.5%
	ilim: float = 2.9,  # XL6008E1 内蔵 3 A スイッチ電流制限 (USB 3 A 以下を保証)
	slope: float = 0.20e6,  # D > 0.5 (5 V 入力) での内蔵スロープ補償 [A/s]
	ron: float = 0.11,  # XL6008E1 内蔵 NMOS Rds(on) = 110 mOhm typ
	rf: float = 0.085,  # F101 ポリヒューズ + AO3401A x2 並列入力直列抵抗
	cin: float = 22e-6 * 0.7,  # C103 (22 uF 35 V MLCC)
	cout: float = 22e-6 * 0.45,  # C109 (22 uF 35 V MLCC) 20 V バイアス実効容量
	rtop: float = 68e3,  # Basic 68 kOhm (C23231): Vref=1.25 V で 19.34 V 設定
	rbot: float = 4.7e3,  # Basic 4.7 kOhm (C23162): 20 V 入力時は自動素通し (約 19.4 V)
	vref: float = 1.25,  # XL6008E1 基準電圧
	gm: float = 200e-6,
	rc: float = 24e3,  # XL6008E1 内蔵位相補償の等価モデル
	cc: float = 33e-9,
	tss: float = 2e-3,  # 内蔵ソフトスタート
	dmax: float = 0.9,
	ton_min: float = 150e-9,
) -> str:
	t = 1 / fsw
	resr = max(loss.esr(cin, tand, fsw), loss.esr(cout, tand, fsw), 0.005)  # 誘電正接ぶんの直列抵抗。電極と端子の抵抗 5 mOhm を下限にする
	rs = 0.1 / ilim  # 内蔵電流検出しきい値 0.1 V 換算
	return f""".subckt power80 vbus com vout
.model DSK D(IS=1e-5 N=1.1 RS=0.03 CJO=300p)
RF vbus vin {rf}
CIN vin xi {cin}
RCIN xi com {resr}
L1 vin la {l}
RL1P vin la {2 * math.pi * fsw * l * ql}
RL1 la sw {dcr}
BSW sw cs I = v(sw,cs) * ({1 / ron} * 0.5 * (1 + tanh(20 * (v(q,com) - 0.5))) + 1u)
CSW sw com 200p
RS cs com {rs}
D1 sw vout DSK
COUT vout xo {cout}
RCOUT xo com {resr}
RT vout fb {rtop}
RB fb com {rbot}
VSS ss com PWL(0 0 {tss} {vref})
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
