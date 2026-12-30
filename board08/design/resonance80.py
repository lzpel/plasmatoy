def build(
	*,
	lr: float = 47e-6,  # power80 と共用の 47 uH 3 A パワーインダクタ (CYA1040-47UH, C6364681, DCR 129 mOhm typ)
	rlr: float = 0.165,  # CYA1040-47UH DCR 129 mOhm + 48 kHz 交流銅損見込み
	rlcore: float = 5000.0,  # CYA1040-47UH 金属圧粉コア鉄損等価並列抵抗
	cr: float = 14e-6,  # C103/C109/C301 と共用の 22 uF 35 V X5R 1206 (C342620) 1 個、10 V バイアス実効容量
	esr_cr: float = 0.025,  # 22 uF 1206 MLCC 48 kHz 誘電正接・電極抵抗相当 ESR
	lp_nom: float = 65e-6,  # XRSUTFER22-H1 (C49451314) 一次 (1-4) 14T: 承認書 55-75 uH の中央値
	rp: float = 0.40,  # 一次 14T Φ0.23 mm 直流抵抗 0.26 Ohm + 48 kHz 交流抵抗
	raux: float = 0.20,  # 補助巻線 (2-3) 7T Φ0.23 mm 直流+交流抵抗 (OVP 検出用)
	n: float = 2000 / 14,  # 一次 14T : 二次 2000T (7分割ボビン・エポキシ注型, -14.5 kV 参考耐圧)
	rs: float = 1100.0,  # 二次 2000T Φ0.05 mm 直流抵抗約 910 Ohm + 48 kHz 交流抵抗
	k: float = 0.96,  # 7分割ボビン一次-二次結合係数見積もり
	k_aux: float = 0.99,  # 同一一次スロット内 14T-7T 結合係数見積もり
	cw: float = 7e-12,  # 7分割エポキシ巻線の二次分布容量見積もり
	esr_cw: float = 9000.0,  # エポキシ注型材 48 kHz 誘電正接 tan_d=0.02 相当直列損失
	rcore: float = 1800.0,  # ER22 PC40 コア (Ae=40 mm2, Bpk=0.14-0.21 T) 48 kHz 鉄損一次換算抵抗
	lct1: float = 4.7e-3,  # Mentech CM0403CG (C134920) 1:1 4.7 mH 800 V SOP-4 二次 Pin 5 直列 CT
	lct2: float = 4.7e-3,
	kct: float = 0.99,  # バイファイラ巻コモンモードチョーク結合係数
	rct1: float = 0.7,  # CM0403CG DCR 700 mOhm max
	rct2: float = 0.7,
	rctcore: float = 50e3,  # CM0403CG 48 kHz コア鉄損等価並列抵抗
	cww: float = 25e-12,  # バイファイラ巻線間寄生容量見積もり
	cct: float = 1e-9,  # Basic 0603 1 nF 50 V X7R (C1588): 48 kHz ZVS 位相整合
	rbur: float = 4700.0,  # Basic 0603x4 4.7 kOhm アレイ (C1980): CT 負担抵抗
	cgac: float = 100e-9,  # Basic 0603 100 nF (C14663): CT ゲート AC 結合
	bv_clamp: float = 5.8,  # Preferred SOD-323 双方向 TVS H5VLD3B (C20615805): ±5.8 V ゲート保護 (1 点)
	rsense: float = 4700.0,  # Basic 0603x4 4.7 kOhm アレイ (C1980): 7T 補助巻線 OVP 検出抵抗
	clead: float = 4.7e-9,  # Basic 0603 4.7 nF (C53987): 65 kHz 無点灯を優先抑制する周波数補償リード容量
	covp: float = 100e-9,  # Basic 0603 100 nF (C14663): OVP ピーク保持容量
	rovp: float = 10e3,  # Basic 0603x4 10 kOhm アレイ (C29718): OVP 放電抵抗
	vz_ovp: float = 7.5,  # Preferred SOT-23 7.5 V ツェナー BZX84C7V5 (C22379470): 無点灯・低 vpl 過電圧しきい値
	rqb: float = 10e3,  # Basic 0603x4 10 kOhm アレイ (C29718): 2N7002 ゲートプルダウン
	cdet: float = 10e-9,  # Basic 0603 10 nF (C57112): OVP 作動時に CT 位相をずらす無損失位相シフト容量
	variance: int = 0,  # 部品ばらつき (+1: 最大 Vth・高 L/C/Vz / 0: 公称 / -1: 最小 Vth・低 L/C/Vz)
) -> str:
	lp = {1: 75e-6, 0: lp_nom, -1: 55e-6}[variance]  # XRSUTFER22-H1 承認書 55-75 uH 全幅
	la = lp * 0.25  # 補助巻線 7T (13.75 / 16.25 / 18.75 uH、承認書 10-22 uH)
	lr_v = lr * {1: 1.10, 0: 1.00, -1: 0.90}[variance]
	cr_v = cr * {1: 1.10, 0: 1.00, -1: 0.90}[variance]
	ls = lp * n ** 2
	vto_n = {1: 1.45, 0: 1.05, -1: 0.65}[variance]  # AO3400A (Basic C20917) VGS(th)
	vto_p = {1: -1.30, 0: -0.90, -1: -0.50}[variance]  # AO3401A (Basic C15127) VGS(th)
	vto_7 = {1: 2.30, 0: 1.80, -1: 1.30}[variance]  # 2N7002 (Preferred C7420321) VGS(th)
	vz_v = vz_ovp * {1: 1.05, 0: 1.00, -1: 0.95}[variance]  # BZX84C7V5 ±5% ばらつき
	return f""".subckt resonance80 vp com hv
.model NMOS VDMOS(VTO={vto_n} KP=18 RD=0.018 RS=0.010 CJO=120p CGDMAX=140p CGDMIN=15p CGS=500p IS=1e-10 RB=0.5 BV=30)
.model PMOS VDMOS(pchan VTO={vto_p} KP=14 RD=0.032 RS=0.015 CJO=150p CGDMAX=180p CGDMIN=20p CGS=550p IS=1e-10 RB=0.5 BV=30)
.model N7002 VDMOS(VTO={vto_7} KP=0.25 RD=2.0 RS=1.0 CJO=15p CGDMAX=20p CGDMIN=5p CGS=30p IS=1e-12 RB=1 BV=60)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DZCL D(IS=1n RS=5 BV={bv_clamp - 0.65} IBV=5m CJO=15p)
.model DZOVP D(IS=1n RS=10 BV={vz_v} IBV=5m CJO=20p)
CIN vp xi 10u
RCIN xi com 0.015
RB1 vp gn 10k
D2 gn vg DS
D3 vg gp DS
RB2 gp com 10k
CBP1 gn vg 100n
CBP2 vg gp 100n
DZ1 vg z1 DZCL
DZ2 sw z1 DZCL
M1A vp gn sw sw NMOS
M2A com gp sw sw PMOS
CR sw xcr {cr_v}
RCR xcr xcr2 {esr_cr}
LR xcr2 xlr {lr_v}
RLR xlr pbus {rlr}
RLCORE xcr2 pbus {rlcore}
RCORE pbus com {rcore}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
RAUX sw aux2i {raux}
LAUX aux2i aux2 {la}
RSENSE aux2 auxr {rsense}
CLEAD aux2 auxr {clead}
DOVP auxr ovp DS
COVP ovp sw {covp}
ROVP ovp sw {rovp}
DZOVP1 qb ovp DZOVP
RQB qb sw {rqb}
CDET ct2r qcol {cdet}
MOVP qcol qb sw sw N7002
LS1 sb1 p5 {ls}
KPA LP1 LAUX {k_aux}
KPS LP1 LS1 {k}
KAS LAUX LS1 {k}
RS1 sb1 hv {rs}
CW1 hv cwr {cw}
RCW1 cwr com {esr_cw}
LCT1 p5 ct1r {lct1}
RCT1 ct1r com {rct1}
LCT2 sw ct2 {lct2}
KCT LCT1 LCT2 {kct}
RCT2 ct2 ct2r {rct2}
RCTCORE ct2r sw {rctcore}
CWW p5 sw {cww}
CCT ct2r sw {cct}
RBUR ct2r sw {rbur}
CGAC ct2r vg {cgac}
.ends
"""


def build_ring(
	*,
	name: str = 'resonance80_ring',
	ro: float = 1e3,  # Basic 0603 1 kOhm (C21190): SW -> OUT (0 deg)
	rk: float = 2.35e3,  # Basic 0603x4 4.7 kOhm アレイ 2 素子並列 (C1980): IN -> CK -> P5 (180 deg inverted)
	ck: float = 100e-9,  # Basic 0603 100 nF (C14663): AC 結合で 120 度 3 相リング同期
	variance: int = 0,
) -> str:
	sub = build(variance=variance).replace('.subckt resonance80 vp com hv', f'.subckt {name} vp com hv inp outp')
	return sub.replace('.ends', f'RO sw outp {ro}\nRK inp rk1 {rk}\nCK rk1 p5 {ck}\n.ends')


def units() -> int:
	return 3
