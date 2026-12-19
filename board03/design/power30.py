def build(
	*,
	fsw: float = 400e3,
	l: float = 33e-6,  # board02 と同じ 33 uH 3 A の品を想定
	dcr: float = 0.05,
	rs: float = 0.047,  # 電流検出。コイル電流のピークの上限 = 0.1 V / rs = 2.13 A。入力の平均を 2 A 以下に抑える
	slope: float = 0.16e6,  # 補償の傾き [A/s]。オン比 50% 超 (入力 5 V) でも振動しない値
	ron: float = 0.03,  # スイッチの N-ch FET
	rf: float = 0.05,  # 入力のポリヒューズ。仮定
	cin: float = 22e-6 * 0.7,  # 直流バイアスで減ったあとの実容量。仮定
	cout: float = 3 * 22e-6 * 0.45,  # 22 uF 35 V x 3。20 V では半分以下に減ると仮定
	esr: float = 0.005,
	rtop: float = 182e3,  # 出力 = 1.0 V x (1 + rtop / rbot) = 19.2 V。20 V 入力の素通し (約 19.35 V) より下にして、そのとき昇圧を止める
	rbot: float = 10e3,
	gm: float = 200e-6,
	rc: float = 24e3,  # 帯域を 1-2 kHz に抑える。入力 5 V の右半面の零点 (約 20 kHz) から離す
	cc: float = 33e-9,
	tss: float = 2e-3,  # ソフトスタート。出力の行き過ぎを抑える
	dmax: float = 0.9,
	ton_min: float = 150e-9,  # オン直後の電流検出を無視する時間。出力が足りているあいだはパルスを出さない (BSET)
) -> str:  # HUSB238 の交渉は含まない (vbus に交渉後の電圧が来る前提)。制御 IC は特定の品ではなく、ピーク電流モードの一般的なモデル
	t = 1 / fsw
	return f""".subckt power30 vbus com vout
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
