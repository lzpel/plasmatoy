def build(
	*,
	rf: float = 0.07,  # F101 (2 A hold) の抵抗。仮定
	cin: float = 10e-6 * 0.6,  # C104。直流バイアスで 6 割に減ると仮定
	cout: float = 2 * 22e-6 * 0.6,  # C110 + C111。同上
	esr: float = 0.005,
	rgs: float = 100e3,  # R104
	cgs: float = 100e-9,  # C103
	rg: float = 47e3,  # R105
	vto: float = -0.9,
	kp: float = 5.5,  # Q102 (AO3401A) が |Vgs| = 4.5 V で約 50 mOhm になる値
) -> str:  # SW101 = 入、SW102 = 直結 の経路だけ。PD 交渉と 5V 降圧は含まない。ヒューズは抵抗で、2 A を超えても切れない
	return f""".subckt power20 vbus com vout
.model PQ PMOS(LEVEL=1 VTO={vto} KP={kp})
RF vbus vf {rf}
C4 vf x4 {cin}
RC4 x4 com {esr}
M1 vout g vf vf PQ
R4 vf g {rgs}
C3 vf g {cgs}
R5 g com {rg}
C10 vout x10 {cout}
RC10 x10 com {esr / 2}
.ends
"""
