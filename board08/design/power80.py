import random

from conftest import sample


def build(
	*,
	fsw: float = 400e3,  # XL6008E1 (C73012) 内蔵 400 kHz 発振
	l: float = 47e-6,  # 共振バラスト L301/401/501 と共用の 47 uH 3 A インダクタ (CYA1040-47UH, C6364681, DCR 129 mOhm typ)
	dcr: float = 0.165,  # CYA1040-47UH DCR 129 mOhm + 400 kHz 交流銅損見込み
	rl_core: float = 5000.0,  # 33 uH 金属圧粉コア鉄損等価並列抵抗
	ilim: float = 2.9,  # XL6008E1 内蔵 3 A スイッチ電流制限 (USB 3 A 以下を保証)
	slope: float = 0.20e6,  # D > 0.5 (5 V 入力) での内蔵スロープ補償 [A/s]
	ron: float = 0.11,  # XL6008E1 内蔵 NMOS Rds(on) = 110 mOhm typ
	rf: float = 0.085,  # F101 ポリヒューズ + AO3401A x2 並列入力直列抵抗
	cin: float = 22e-6 * 0.7,  # C103 (22 uF 35 V MLCC, C342620)
	esr_in: float = 0.015,  # MLCC 400 kHz 誘電正接 tan_d + 電極抵抗相当 ESR
	cout: float = 22e-6 * 0.45,  # C109 (22 uF 35 V MLCC) 20 V バイアス実効容量
	esr_out: float = 0.015,  # MLCC 400 kHz 誘電正接 tan_d + 電極抵抗相当 ESR
	rtop: float = 68e3,  # Basic 68 kOhm (C23231): Vref=1.25 V で 19.34 V 設定
	rbot: float = 4.7e3,  # Basic 4.7 kOhm (C23162): 20 V 入力時は自動素通し (約 19.4 V)
	vref: float = 1.25,  # XL6008E1 基準電圧
	gm: float = 200e-6,
	rc: float = 24e3,  # XL6008E1 内蔵位相補償の等価モデル
	cc: float = 33e-9,
	tss: float = 2e-3,  # 内蔵ソフトスタート
	dmax: float = 0.9,
	ton_min: float = 150e-9,
	rng: random.Random | None = None,  # None なら公称値、あれば各素子の公差内で独立サンプリング
) -> str:
	fsw_v = sample(rng, fsw, 20.0)  # XL6008E1 発振周波数 ±20%
	l_v = sample(rng, l, 20.0)  # CYA1040-47UH ±20%
	ilim_v = sample(rng, ilim, 10.0)  # スイッチ電流制限個体差
	cin_v = sample(rng, cin, 10.0)  # MLCC X5R ±10%
	cout_v = sample(rng, cout, 10.0)
	rtop_v = sample(rng, rtop, 1.0)  # Basic 0603 ±1%
	rbot_v = sample(rng, rbot, 1.0)
	vref_v = sample(rng, vref, 2.0)  # XL6008E1 Vref ±2%
	t = 1 / fsw_v
	rs = 0.1 / ilim_v  # 内蔵電流検出しきい値 0.1 V 換算
	return f""".subckt power80 vbus com vout
.model DSK D(IS=1e-5 N=1.1 RS=0.03 CJO=300p)
RF vbus vin {rf}
CIN vin xi {cin_v}
RCIN xi com {esr_in}
L1 vin la {l_v}
RL1 la sw {dcr}
RLCORE vin sw {rl_core}
BSW sw cs I = v(sw,cs) * ({1 / ron} * 0.5 * (1 + tanh(20 * (v(q,com) - 0.5))) + 1u)
CSW sw com 200p
RS cs com {rs}
D1 sw vout DSK
COUT vout xo {cout_v}
RCOUT xo com {esr_out}
RT vout fb {rtop_v}
RB fb com {rbot_v}
VSS ss com PWL(0 0 {tss} {vref_v})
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
