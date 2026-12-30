import random

from conftest import sample


def build(
	*,
	lr: float = 47e-6,  # power80 と共用の 47 uH 3 A パワーインダクタ (CYA1040-47UH, C6364681, DCR 129 mOhm)
	rlr: float = 0.165,  # CYA1040-47UH DCR 129 mOhm + 50 kHz 交流銅損見込み
	rlcore: float = 5000.0,  # CYA1040-47UH 金属圧粉コア鉄損等価並列抵抗
	lbuck: float = 22e-6,  # TPS54331DR プリレギュレータ用 22 uH 2.5 A (FXL0630-220-M, C177244, DCR 200 mOhm)
	rlbuck: float = 0.20,
	cr: float = 0.85e-6,  # C101 と共用の Basic 1 uF 50 V X7R 0805 (C28323, 10V 実効 0.85 uF): 点灯帯 (48kHz) の実効 L を 36 uH へ下げつつ無点灯 (64kHz) の鉄損・誘電損を低減
	esr_cr: float = 0.04,  # 1 uF 0805 X7R MLCC 50 kHz 誘電正接・電極抵抗相当 ESR
	chb: float = 14e-6,  # C103/C109/C301/C315 共用の 22 uF 35 V X5R 1206 (C342620)、10 V バイアス実効容量
	esr_chb: float = 0.025,
	lp_nom: float = 65e-6,  # XRSUTFER22-H1 (C49451314) 一次 (1-4) 14T: 承認書 55-75 uH の中央値
	rp: float = 0.40,  # 一次 14T Φ0.23 mm 直流抵抗 0.26 Ohm + 50 kHz 交流抵抗
	raux: float = 0.20,  # 補助巻線 (2-3) 7T Φ0.23 mm 直流+交流抵抗 (GND 基準 OVP 検出用)
	n: float = 2000 / 14,  # 一次 14T : 二次 2000T (7分割ボビン・エポキシ注型, -14.5 kV 参考耐圧)
	rs: float = 1100.0,  # 二次 2000T Φ0.05 mm 直流抵抗約 910 Ohm + 50 kHz 交流抵抗
	k: float = 0.96,  # 7分割ボビン一次-二次結合係数見積もり
	k_aux: float = 0.99,  # 同一一次スロット内 14T-7T 結合係数見積もり
	cw: float = 7e-12,  # 7分割エポキシ巻線の二次分布容量見積もり
	esr_cw: float = 9000.0,  # エポキシ注型材 50 kHz 誘電正接 tan_d=0.02 相当直列損失
	rcore: float = 1800.0,  # ER22 PC40 コア (Ae=40 mm2) 50 kHz 鉄損一次換算抵抗
	lct_nom: float = 5.17e-3,  # Mentech CM0403CG (C134920) 4.7 mH +50%/-30% (3.29-7.05 mH) の中央値
	kct: float = 0.99,  # バイファイラ巻コモンモードチョーク結合係数
	rct1: float = 0.7,  # CM0403CG DCR 700 mOhm max
	rct2: float = 0.7,
	rctcore: float = 50e3,  # CM0403CG 50 kHz コア鉄損等価並列抵抗
	cww: float = 25e-12,  # バイファイラ巻線間寄生容量見積もり
	cct: float = 1e-9,  # 0603 1 nF 50 V C0G ±5% (C1636): CT 位相整合
	rbur: float = 4700.0,  # Basic 0603x4 4.7 kOhm アレイ (C1980): CT 負担抵抗
	cgac: float = 100e-9,  # 0603x4 100 nF X7R アレイ (C541605): CT ゲート AC 結合
	bv_clamp: float = 5.8,  # Preferred SOD-323 双方向 TVS H5VLD3B (C20615805): ±5.8 V ゲート保護
	clead: float = 1e-9,  # 0603 1 nF 50 V C0G ±5% (C1636): BAV99 チャージポンプ周波数重み付き OVP
	covp: float = 10e-9,  # Basic 0603 10 nF (C57112): 高速 100 us 包絡線保持
	rovp: float = 10e3,  # Basic 0603x4 10 kOhm アレイ (C29718): OVP 負荷抵抗
	rofb: float = 120e3,  # Basic 0603 120 kOhm ±1% (C25808): TPS54331DR VSENSE 分圧上側
	rbot: float = 10e3,  # Basic 0603x4 10 kOhm アレイ (C29718): TPS54331DR VSENSE 分圧下側
	f_buck: float = 570e3,  # Preferred TPS54331DR (C9865) 570 kHz 3 A 28 V 80 mOhm ピーク電流モード降圧
	vref_buck: float = 0.80,  # TPS54331DR 基準電圧 0.800 V ±1.5%
	rc_comp: float = 4.7e3,  # Basic 0603x4 4.7 kOhm アレイ (C1980): COMP ドミナントポール補償
	cc_comp: float = 100e-9,  # 0603x4 100 nF X7R アレイ (C541605): COMP 積分容量
	rng: random.Random | None = None,  # None なら公称値、あれば全素子のデータシート公差内で独立サンプリング
) -> str:
	lp = sample(rng, lp_nom, 15.4)  # XRSUTFER22-H1 承認書 55-75 uH 全幅
	la = lp * 0.25  # 補助巻線 7T (一次と同一コア、承認書 10-22 uH)
	lr_v = sample(rng, lr, 20.0)  # CYA1040-47UH ±20%
	lb_v = sample(rng, lbuck, 20.0)  # FXL0630-220-M ±20%
	cr_v = sample(rng, cr, 10.0)  # 1 uF 50 V X7R ±10%
	chb_v = sample(rng, chb, 10.0)  # 22 uF 35 V X5R ±10%
	lct_v = sample(rng, lct_nom, 36.0)  # CM0403CG 公式公差 +50% / -30% 全幅
	cct_v = sample(rng, cct, 5.0)  # C0G ±5%
	clead_v = sample(rng, clead, 5.0)  # C0G ±5%
	rofb_v = sample(rng, rofb, 1.0)  # ±1%
	rbot_v = sample(rng, rbot, 1.0)
	vref_v = sample(rng, vref_buck, 1.5)  # TPS54331DR ±1.5%
	fb_v = sample(rng, f_buck, 15.0)  # TPS54331DR 発振周波数 ±15%
	vto_n = sample(rng, 1.80, 33.0)  # AO4606 (C44843) N-ch VGS(th) 1.2-2.4 V
	vto_p = sample(rng, -1.80, 33.0)  # AO4606 (C44843) P-ch VGS(th) -2.4..-1.2 V
	ls = lp * n ** 2
	per = 1.0 / fb_v
	return f""".subckt resonance80 vp com hv
.model NMOS VDMOS(VTO={vto_n} KP=22 RD=0.018 RS=0.012 CJO=60p CGDMAX=60p CGDMIN=12p CGS=220p IS=1e-10 RB=3.2 BV=30)
.model PMOS VDMOS(pchan VTO={vto_p} KP=18 RD=0.018 RS=0.012 CJO=80p CGDMAX=80p CGDMIN=15p CGS=300p IS=1e-10 RB=3.2 BV=30)
.model DS D(IS=5n N=1.8 RS=1 CJO=2p BV=100)
.model DSK D(IS=1e-5 N=1.1 RS=0.03 CJO=300p)
.model DZCL D(IS=1n RS=5 BV={bv_clamp - 0.65} IBV=5m CJO=15p)
CIN vp xci {chb_v}
RCIN xci com {esr_chb}
RAUX com aux2i {raux}
LAUX aux2 aux2i {la}
CLEAD aux2 auxr {clead_v}
DOVP_RET com auxr DS
DOVP_TOP auxr ovp DS
COVP ovp com {covp}
ROVP ovp com {rovp}
ROVP_FB ovp fb {rofb_v}
RBOT fb com {rbot_v}
RIQ vp com 40k
VSS ss com PWL(0 0 0.4m {vref_v})
BEA com comp I = max(min(92u * (v(ss,com) - v(fb,com)), 60u), -60u)
RC comp cz {rc_comp}
CC cz com {cc_comp}
BCL comp com I = (v(comp,com) > 1.0) ? ((v(comp,com)-1.0)*10m) : ((v(comp,com) < 0.0) ? (v(comp,com)*10m) : 0)
VSNS vp sw_in 0
BSW sw_in bsw I = v(sw_in,bsw) * ({1 / 0.08} * 0.5 * (1 + tanh(20 * (v(q,com) - 0.5))) + 1u)
CSW bsw com 120p
DBUCK com bsw DSK
LBUCK bsw lb1 {lb_v}
RLBUCK lb1 vhb {rlbuck}
RLBCORE bsw vhb {rlcore}
CHB vhb xhb {chb_v}
RCHB xhb com {esr_chb}
VCK set com PULSE(0 1 0 5n 5n 120n {per})
VDM dmax com PULSE(0 1 {0.96 * per} 5n 5n 40n {per})
VRMP rmp com PULSE(0 0.15 0 {per - 20e-9} 10n 10n {per})
BRST rst com V = max(v(dmax,com), 0.5 * (1 + tanh((0.25 * i(VSNS) + v(rmp,com) - v(comp,com)) / 0.005)))
BSET sg com V = v(set,com) * 0.5 * (1 + tanh((v(comp,com) - 0.02) / 0.005))
BQ com q I = 1m * (v(sg,com) * (1 - v(q,com)) - (1 - v(sg,com)) * v(rst,com) * v(q,com)) + 0.2m * (0.5 * (1 + tanh(20 * (v(q,com) - 0.5))) - v(q,com))
CQ q com 10p
RQ q com 1G
RB1 vp gn 10k
D2 gn vg DS
D3 vg gp DS
RB2 gp com 10k
CBP1 gn vg 100n
CBP2 vg gp 100n
DZ1 vg z1 DZCL
DZ2 sw z1 DZCL
M1A vhb gn sw sw NMOS
M2A com gp sw sw PMOS
CR sw xcr {cr_v}
RCR xcr xcr2 {esr_cr}
LR xcr2 xlr {lr_v}
RLR xlr pbus {rlr}
RLCORE xcr2 pbus {rlcore}
RCORE pbus com {rcore}
RP1 pbus pa1 {rp}
LP1 pa1 com {lp}
LS1 p5 sb1 {ls}
KPA LP1 LAUX {k_aux}
KPS LP1 LS1 {k}
KAS LAUX LS1 {k}
RS1 sb1 hv {rs}
CW1 hv cwr {cw}
RCW1 cwr com {esr_cw}
LCT1 p5 ct1r {lct_v}
RCT1 ct1r com {rct1}
LCT2 ct2 sw {lct_v}
KCT LCT1 LCT2 {kct}
RCT2 ct2 ct2r {rct2}
RCTCORE ct2r sw {rctcore}
CWW p5 sw {cww}
CCT ct2r sw {cct_v}
RBUR ct2r sw {rbur}
CGAC ct2r vg {cgac}
.ends
"""


def build_ring(
	*,
	name: str = 'resonance80_ring',
	ro: float = 1e3,  # Basic 0603 1 kOhm (C21190): SW -> OUT (0 deg)
	rk: float = 2.35e3,  # Basic 0603x4 4.7 kOhm アレイ 2 素子並列 (C1980): IN -> CK -> P5 (180 deg inverted)
	ck: float = 100e-9,  # 0603x4 100 nF アレイ (C541605): AC 結合で 120 度 3 相リング同期
	rng: random.Random | None = None,
) -> str:
	sub = build(rng=rng).replace('.subckt resonance80 vp com hv', f'.subckt {name} vp com hv inp outp')
	return sub.replace('.ends', f'RO sw outp {ro}\nRK inp rk1 {rk}\nCK rk1 p5 {ck}\n.ends')


def units() -> int:
	return 3
