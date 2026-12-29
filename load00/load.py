import functools
import importlib.util
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Gas:
	p: float = 500.0  # 圧力 [Torr]
	mix: float = 1.0  # 点火電圧の倍率。純ネオンの計算が 1。微量のキセノンなどで下がるぶんを市販球の実測から逆算した値が main.py の commercial()
	ech: float = 0.60  # 光っている筋の中の電界 / 圧力 [V/(cm Torr)]。市販球で筋がガラスに届く電圧に合わせた
	vfall: float = 150.0  # 電極ぎわの電圧降下 [V] (仮定)


@dataclass(frozen=True)
class Ball:
	gas: Gas = Gas()
	a: float = 1.3  # 中心電極の半径 [cm]
	r: float = 7.3  # ガラス球の内半径 [cm]
	n: int = 1  # 筋の本数
	cb: float = 20e-12  # 中心電極を覆うガラスの容量 [F] (仮定)。電極がガスに触れているなら大きくする
	cline: float = 0.05e-12  # 筋 1 cm あたりの浮遊容量 [F] (仮定)
	tau: float = 1e-6  # 電圧が足りなくなった筋が縮む時定数 [s] (仮定)。100 kHz 以上の結果を大きく左右する
	cend: float = 1e-12  # 筋の足がガラスに着いたときに増える容量 [F]。市販球の 1 mA (26 kHz、5 kV) と、球全体 1.1 pF/cm x 半径 を約 10 本で分ける値の両方に近い


@dataclass(frozen=True)
class Plate:
	gas: Gas = Gas()
	d: float = 10.0  # ガスの厚さ [cm]
	area: float = 10.0  # 電極の面積 [cm2]
	glass: float = 0.2  # ガラスの厚さの合計 [cm]。0 にはできない
	epsr: float = 5.0  # ガラスの比誘電率


def alpha(e: np.ndarray, gas: Gas) -> np.ndarray:  # ネオンの電離係数 [1/cm]。希ガス用の式 a/p = C exp(-D sqrt(p/E))。E/p が小さい領域でも使える形で、よくある A exp(-B p/E) は E/p > 100 用なのでここでは使えない
	return gas.p * 8.2 * np.exp(-17.0 * np.sqrt(gas.p / np.maximum(e, 1e-9)))


def onset_plate(gas: Gas, d: float) -> float:  # 均一な電界で絶縁破壊するガスの電圧 [V ピーク]。alpha d = ln(1 + 1/0.01) を解いた式
	return gas.mix * 17.0 ** 2 * gas.p * d / np.log(8.2 * gas.p * d / np.log(101)) ** 2


def onset_sphere(gas: Gas, a: float, r: float) -> float:  # 半径 a の球のまわりで放電が始まる電圧 [V ピーク]。電界 V a r / (r - a) / x^2 で alpha の積分が ln(101) になる電圧を二分法で探す
	x = np.geomspace(a, r, 4000)
	lo, hi = 1.0, 1e6
	for _ in range(60):
		v = (lo * hi) ** 0.5
		if np.trapezoid(alpha(v * a * r / (r - a) / x ** 2, gas), x) > np.log(101):
			hi = v
		else:
			lo = v
	return gas.mix * hi


def onset(load: Ball | Plate) -> float:  # ガスにかかる電圧がこの値を超えると点火する [V ピーク]
	return onset_sphere(load.gas, load.a, load.r) if isinstance(load, Ball) else onset_plate(load.gas, load.d)


def build(load: Ball | Plate) -> str:  # 負荷の .subckt。端子は hv と com。x は観測用で、球なら筋の長さ [cm]、平板なら導通の度合い 0-1
	return build_ball(load) if isinstance(load, Ball) else build_plate(load)


def build_ball(b: Ball) -> str:  # 筋の長さ x を状態変数に持つ。電極で点火し、先端の電圧が足りるあいだだけ有限の速さで伸び、半周期ごとに縮む
	length = b.r - b.a
	von = onset(b)
	vtip = onset_sphere(b.gas, 0.05, length)  # 筋の先端 (半径 0.5 mm、実測の直径 1 mm から) が次のガスを壊すのに要る電圧
	ech = b.gas.ech * b.gas.p
	return f""".subckt load hv com x
CB hv pe {b.cb}
RB hv pe 1g
CEL pe com {1.11e-12 * b.a * b.r / (b.r - b.a)}
BI pe tp I = v(pe,tp) / 1e10 + v(pe,tp) / (abs(v(pe,tp)) + 1) * {b.n * 20 / 20e3} * ln(1 + exp(min((abs(v(pe,tp)) - {ech} * v(x)) / 20, 80)))
CQ q 0 1p
BQ 0 q I = v(pe,tp) / 1e10 + v(pe,tp) / (abs(v(pe,tp)) + 1) * {b.n * 20 / 20e3} * ln(1 + exp(min((abs(v(pe,tp)) - {ech} * v(x)) / 20, 80)))
RQ q 0 1e15
BT tp com V = v(q) * 1e-12 / ({b.n} * (1e-13 + {b.cline} * v(x) + {b.cend} * 0.5 * (1 + tanh((v(x) - {0.95 * length}) / {0.02 * length}))))
BV av 0 V = sqrt(v(pe,com) * v(pe,com) + 100) - 10
BLIT lit 0 V = 0.5 * (1 + tanh((v(x) - 0.1) / 0.02))
BST st 0 V = 0.5 * (1 + tanh((v(av) - {von} * (1 - 0.14 * v(m))) / {0.004 * von}))
BGO go 0 V = 0.5 * (1 + tanh((v(av) - {vtip} - {ech} * v(x)) / {0.02 * vtip})) * (1 - (1 - v(st)) * (1 - v(lit)))
CX x 0 1u
BX 0 x I = 1e-6 * (1.3e6 * v(av) / 4600 * v(go) * 0.5 * (1 + tanh(({length} - v(x)) / {0.01 * length})) - v(x) / {b.tau} * 0.5 * (1 - tanh((v(av) - 0.9 * ({vtip} + {ech} * v(x))) / {0.05 * vtip})))
RX x 0 1g
CM m 0 1u
BM 0 m I = 1e-6 * (v(lit) * (1 - v(m)) / 30e-6 - v(m) / 1e-3)
RM m 0 1g
.ends
"""  # 0.14 は点火と維持の電圧の差 (実測 70 V 対 60 V)。q は筋にたまった電荷で、伸び縮みする容量をこう書かないと ngspice が止まる。1.3e6 cm/s は 4.6 kV での実測の速さで、電圧に比例する。1 ms (筋の通り道が残る時間) は仮定


def build_plate(q: Plate) -> str:  # ガスの電圧が onset を超えると導通し、放電中は vs でほぼ一定になる。導通の度合い x が半周期より長く残るので、維持は点火より低い電圧で済む
	von = onset(q)
	vs = min(q.gas.vfall + q.gas.ech * q.gas.p * q.d, 0.95 * von)  # 維持電圧が点火電圧を超えることはない
	return f""".subckt load hv com x
CG hv p {glass_capacitance(q)}
RG hv p 10g
CGAP p com {gap_capacitance(q)}
BV av 0 V = sqrt(v(p,com) * v(p,com) + 100) - 10
BP p com I = v(x) * 1e-4 * v(p,com) / (v(av) + 1) * {0.01 * vs} * ln(1 + exp(min((v(av) - {vs}) / {0.01 * vs}, 80)))
BON on 0 V = 1 - 0.25 * (1 - tanh((v(av) - {von}) / {0.004 * von})) * (1 - tanh((v(x) * (v(av) - {vs}) - {0.03 * vs}) / {0.003 * vs}))
CX x 0 1u
BX 0 x I = 1e-6 * (v(on) * (1 - v(x)) / 0.3e-6 - v(x) / 50e-6)
RX x 0 1g
.ends
"""  # 50 us (電離が残る時間) は仮定


def glass_capacitance(q: Plate) -> float:
	return 8.854e-14 * q.epsr * q.area / q.glass


def gap_capacitance(q: Plate) -> float:
	return 8.854e-14 * q.area / q.d


def run(text: str, run_name: str, tstep: float, tstop: float, vectors: list[str], keys: list[str]) -> dict[str, np.ndarray]:  # ngspice で過渡解析し、波形を time と keys の名前で返す
	ngspice = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or shutil.which('ngspice') or 'ngspice'
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	cir, dat = out / (run_name + '.cir'), out / (run_name + '.dat')
	dat.unlink(missing_ok=True)  # 前回の結果を読まないため
	v = ' '.join(vectors)
	cir.write_text(f'{text}.control\nset wr_singlescale\nset wr_vecnames\ntran {tstep} {tstop} 0 {tstep}\nlinearize {v}\nwrdata {run_name}.dat {v}\n.endc\n.end\n', encoding='utf-8', newline='\n')
	r = subprocess.run([ngspice, '-b', cir.name], cwd=out, capture_output=True, text=True, errors='replace')
	if not dat.exists() or 'aborted' in r.stdout + r.stderr:
		raise RuntimeError(f'{run_name}: ngspice が最後まで解析できなかった ({cir})\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
	return dict(zip(['time'] + keys, np.loadtxt(dat, skiprows=1).T))


def tag(load: Ball | Plate, f: float) -> str:  # 並列に走らせてもファイルがぶつからない名前
	return f'{type(load).__name__.lower()}_{abs(hash((load, f))):x}_{os.getpid()}'


@functools.cache
def thresholds(load: Ball | Plate, f: float, sweep: float = 9e-3) -> dict[str, float]:  # 理想の正弦波電源の振幅をゆっくり上げて下げ、点火 strike、筋がガラスに届く reach、消える直前 sustain を HV 端子のピーク電圧 [V] で返す。平板は点火した時点で橋が架かるので reach = strike
	top = 1.6 * max(onset(load) * hv_ratio(load), need_reach(load))
	cycles = round(sweep * f)  # 電離が残る時間 (最大 1 ms) より十分ゆっくり振る
	tstop, tstep = cycles / f, 1 / f / 200
	d = run(f"""* thresholds
{build(load)}
BHV hv 0 V = {top} * (1 - abs(2 * time / {tstop} - 1)) * sin({2 * np.pi * f} * time)
X1 hv 0 x load
.options method=gear reltol=2e-3 abstol=1e-9 vntol=1e-4 itl4=100
""", 'th_' + tag(load, f), tstep, tstop, ['v(x)'], ['x'])
	env = top * (1 - np.abs(2 * d['time'] / tstop - 1))
	cyc = (d['time'] * f).astype(int)
	peak = np.array([d['x'][cyc == c].max() for c in range(cycles)])  # 周期ごとの最大
	amp = np.array([env[cyc == c].mean() for c in range(cycles)])
	full = (load.r - load.a) * 0.95 if isinstance(load, Ball) else 0.5
	lit = np.nonzero(peak > (0.3 if isinstance(load, Ball) else 0.5))[0]
	far = np.nonzero(peak > full)[0]
	nan = float('nan')
	return dict(strike=float(amp[lit[0]]) if len(lit) else nan, reach=float(amp[far[0]]) if len(far) else nan, sustain=float(amp[lit[-1]]) if len(lit) else nan, longest=float(peak.max()))


@functools.cache
def drive(path: Path, load: Ball | Plate, vcc: float = 20.0, tstop: float = 4e-3) -> dict[str, float]:  # board07/design/resonance*.py などの共振回路 (端子 vp com hv) に負荷をつなぐ。peak は全期間の最大、vrms 以下は最後の 1/4
	spec = importlib.util.spec_from_file_location(path.stem, path)
	ckt = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(ckt)
	d = run(f"""* drive
{ckt.build()}
{build(load)}
VIN vin 0 PWL(0 0 0.3m {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
X1 vp 0 hv {path.stem}
CE hv 0 3p
VS hv h1 0
X2 h1 0 x load
.options method=gear reltol=2e-3
""", f'{path.stem}_' + tag(load, vcc), 50e-9, tstop, ['v(hv)', 'i(VS)', 'v(x)', 'i(VIN)'], ['hv', 'i', 'x', 'iin'])
	w = d['time'] > tstop * 0.75
	hv = d['hv'][w] - d['hv'][w].mean()
	return dict(peak=float(np.abs(d['hv']).max()), vrms=float(hv.std()), f=float(np.count_nonzero((hv[:-1] < 0) & (hv[1:] >= 0)) / (tstop * 0.25)), power=float(np.mean(d['hv'][w] * d['i'][w])), pin=float(-vcc * d['iin'][w].mean()), length=float(d['x'][w].max()))


def hv_ratio(load: Ball | Plate) -> float:  # 点灯前に HV 端子の電圧がガスの電圧の何倍か。直列のガラスが取るぶん
	if isinstance(load, Ball):
		return 1 + 1.11e-12 * load.a * load.r / (load.r - load.a) / load.cb
	return 1 + gap_capacitance(load) / glass_capacitance(load)


def need_reach(load: Ball | Plate) -> float:  # 筋が端まで届くのに要る電圧の下限の目安。電圧を振る範囲を決めるためだけに使う
	return onset_sphere(load.gas, 0.05, load.r - load.a) + load.gas.ech * load.gas.p * (load.r - load.a) if isinstance(load, Ball) else 0.0


@functools.cache
def steady(load: Ball | Plate, f: float, vpeak: float, strike: bool = True, cycles: int = 60) -> dict[str, float]:  # 振幅一定の正弦波での動作点。strike なら最初だけ点火できる電圧まで上げる。irms は電源の電流、power は負荷の電力、length は筋の長さ (平板は導通の度合い)
	top = max(vpeak, 1.3 * onset(load) * hv_ratio(load)) if strike else vpeak
	tstop, tstep = cycles / f, 1 / f / 400
	d = run(f"""* steady
{build(load)}
BHV hv 0 V = ({vpeak} + ({top} - {vpeak}) * exp(-pow(time * {f} / 8, 4))) * min(time * {f} / 3, 1) * sin({2 * np.pi * f} * time)
VS hv h1 0
X1 h1 0 x load
.options method=gear reltol=2e-3 abstol=1e-9 vntol=1e-4 itl4=100
""", f'st{vpeak:.0f}_' + tag(load, f), tstep, tstop, ['v(hv)', 'i(VS)', 'v(x)'], ['hv', 'i', 'x'])
	w = d['time'] > tstop * 2 / 3
	return dict(irms=float(np.sqrt(np.mean(d['i'][w] ** 2))), power=float(np.mean(d['hv'][w] * d['i'][w])), length=float(d['x'][w].max()))
