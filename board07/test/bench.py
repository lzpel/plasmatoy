import functools
import os
import shutil
import subprocess
from operator import itemgetter
from pathlib import Path
from types import ModuleType

import numpy as np


def name(ckt: ModuleType) -> str:  # 候補のモジュールから .subckt の名前を得る。.subckt は SPICE の命令で、端子に名前を付けた回路のかたまりを定義する。候補の build() が返すのはこれ 1 個。呼び出し元: conftest.pytest_generate_tests、test_*.py の全テスト、build_power_bench、build_resonance_bench、measure_power、measure_resonance
	return ckt.__name__.rpartition('.')[2]  # .subckt の名前はファイル名と同じにする約束


def subckt_line(builded: str) -> str:  # 候補が返した回路から .subckt の行を取り出す。呼び出し元: test_power.test_ports、test_resonance.test_ports
	return next((l.strip() for l in builded.splitlines() if l.lower().startswith('.subckt')), '')


def supply_voltage() -> float:  # 給電の出力電圧の目標 [V]。共振の電源電圧でもある。呼び出し元: test_power.test_output_20v、build_power_bench、measure_resonance
	return 20.0  # 給電基板が 20 V にそろえる前提


def light_power() -> float:  # 点灯中の管に渡す電力の要件 [W]。並べた共振の合計。給電のテストの負荷にも同じ値を使う。呼び出し元: test_power.test_output_20v、test_power.test_input_3a、test_resonance.test_light_20w、load_resistance
	return 20.0


def transient(run_name: str, tstep: float, tstop: float, vectors: list[str]) -> str:  # ngspice に過渡解析をさせ、vectors を等間隔にそろえて <run_name>.dat へ書かせる命令をつくる。呼び出し元: build_power_bench、build_resonance_bench
	v = ' '.join(vectors)
	return f""".control
set wr_singlescale
set wr_vecnames
tran {tstep} {tstop} 0 {tstep}
linearize {v}
wrdata {run_name}.dat {v}
.endc"""


def run(text: str, run_name: str, keys: list[str]) -> dict[str, np.ndarray]:  # 回路を test/out/ に書いて ngspice で解析し、波形を time と keys の名前で返す。呼び出し元: measure_power、measure_resonance
	ngspice = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or shutil.which('ngspice') or 'ngspice'
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	cir, dat = out / (run_name + '.cir'), out / (run_name + '.dat')
	dat.unlink(missing_ok=True)  # 前回の結果を読まないため
	cir.write_text(text, encoding='utf-8', newline='\n')
	r = subprocess.run([ngspice, '-b', cir.name], cwd=out, capture_output=True, text=True, errors='replace')
	if not dat.exists() or 'aborted' in r.stdout + r.stderr:  # 途中で止まっても linearize が 0 で埋めた結果を書くので、ログでも確かめる
		raise RuntimeError(f'{run_name}: ngspice が最後まで解析できなかった ({cir})\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
	return dict(zip(['time'] + keys, np.loadtxt(dat, skiprows=1).T))


def windows(d: dict[str, np.ndarray], tstop: float, start: float = 0.75, parts: int = 2) -> list[slice]:  # 起動が落ち着いたあとだけを測るため、波形の終わり (既定は最後の 1/4) を parts 個に分けた範囲を返す。呼び出し元: measure_power、measure_resonance
	time = d['time']
	if time[-1] < 0.98 * tstop:
		raise RuntimeError(f'解析が途中で止まった ({time[-1] * 1e3:.2f} / {tstop * 1e3:.2f} ms)')
	edges = np.linspace(int(len(time) * start), len(time), parts + 1).astype(int)
	return [slice(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:])]


def frequency(time: np.ndarray, x: np.ndarray) -> float:  # 上向きのゼロ交差の間隔から周波数を求める。呼び出し元: measure_resonance
	x = x - np.mean(x)
	i = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]
	if len(i) < 3:
		return 0.0  # 発振していない
	zc = time[i] - x[i] * (time[i + 1] - time[i]) / (x[i + 1] - x[i])
	return float((len(zc) - 1) / (zc[-1] - zc[0]))


def build_power_bench(
	ckt: ModuleType,
	run_name: str,
	*,
	vin: float,  # 交渉で決まった電圧
	watts: float,  # 20 V でこの電力になる抵抗を負荷にする
	tstop: float,
	tstep: float = 0.1e-6,
	slew: float = 20e3,  # 交渉後に電圧が上がる速さ [V/s]。USB PD の上限は 30 mV/us
) -> str:  # 給電の候補に USB の電源と抵抗の負荷をつないだ回路をつくる。PD の交渉は SPICE で扱えないので、5 V で挿さり 1 ms 後に交渉後の電圧へ上がる電源にする。呼び出し元: measure_power
	rise = f' 1m 5 {1e-3 + (vin - 5) / slew} {vin}' if vin > 5 else ''
	return f"""* tb power {run_name}
{ckt.build()}
VUSB src 0 PWL(0 0 100u 5{rise})
RUSB src n1 0.1
LUSB n1 vbus 500n
X1 vbus 0 vout {name(ckt)}
RL vout 0 {supply_voltage() ** 2 / watts}
.options method=gear reltol=2e-3
{transient(run_name, tstep, tstop, ['v(vbus)', 'v(vout)', 'i(VUSB)'])}
.end
"""


@functools.cache  # 同じ条件を複数のテストが使っても解析は 1 回にする
def measure_power(ckt: ModuleType, vin: float, watts: float, tstop: float = 9e-3) -> dict[str, float]:  # 給電の候補を解析し、落ち着いたあとの出力電圧 vout と入力電流 iin の平均を返す。呼び出し元: test_power.test_output_20v、test_power.test_input_3a
	run_name = f'{name(ckt)}_v{vin:g}_w{watts:g}'.replace('.', 'p')
	text = build_power_bench(ckt, run_name, vin=vin, watts=watts, tstop=tstop)
	d = run(text, run_name, ['vbus', 'vout', 'iusb'])
	w = windows(d, tstop, parts=1)[0]
	return dict(vout=float(np.mean(d['vout'][w])), iin=-float(np.mean(d['iusb'][w])))


def load_resistance(has_load: bool, units: int = 1) -> float:  # 管の代わりに 1 個の共振へつなぐ抵抗 [Ohm]。has_load は点灯中なら True、点灯前 (電流が流れない) なら False。units は並べる個数で、電力を等分する。呼び出し元: test_resonance.test_startup_2000v、test_resonance.test_light_20w、test_resonance.test_monitor_dc_1_1000
	return 1000.0 ** 2 / (light_power() / units) if has_load else 1e12  # 点灯中は 1000 Vrms で 20 W / 個数 になる抵抗。点灯前は同じ回路のまま、抵抗の値だけで無負荷にする


def build_resonance_bench(
	ckt: ModuleType,
	run_name: str,
	*,
	rload: float,
	ce: float,  # 電極と配線の容量
	tstop: float,
	vcc: float,
	tramp: float = 0.3e-3,
	tstep: float = 50e-9,
	variance: int = 0,  # しきい値個体差 (+1: 最大 / 0: 公称 / -1: 最小)
) -> str:  # 共振の候補に電源、電極の容量、負荷の抵抗をつないだ回路をつくる。呼び出し元: measure_resonance
	return f"""* tb resonance {run_name}
{ckt.build(variance=variance)}
VIN vin 0 PWL(0 0 {tramp} {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
X1 vp 0 hv {name(ckt)}
CE hv 0 {ce}
RL hv 0 {rload}
.options method=gear reltol=2e-3
{transient(run_name, tstep, tstop, ['v(hv)', 'i(VIN)'])}
.end
"""


@functools.cache  # 同じ条件を複数のテストが使っても解析は 1 回にする
def measure_resonance(ckt: ModuleType, rload: float, ce: float = 3e-12, tstop: float = 4e-3, variance: int = 0) -> dict[str, float]:  # 共振の候補を解析し、高圧の実効値 v と正のピーク peak、負荷の電力 pout、入力の電力 pin、周波数 f を返す。呼び出し元: test_resonance.test_startup_2000v、test_resonance.test_light_20w
	vtag = '' if variance == 0 else f'_v{variance:+d}'.replace('+', 'p').replace('-', 'm')
	run_name = f'{name(ckt)}_r{rload:.0f}_c{ce * 1e12:g}p{vtag}'.replace('.', 'p')
	vcc = supply_voltage()
	text = build_resonance_bench(ckt, run_name, rload=rload, ce=ce, tstop=tstop, vcc=vcc, variance=variance)
	d = run(text, run_name, ['hv', 'iin'])
	rows = []
	for w in windows(d, tstop):
		hv = d['hv'][w]
		rows.append(dict(
			v=float(np.std(hv)),  # 直流ぶんを除いた実効値
			peak=float(np.max(hv)),
			pout=float(np.mean(hv ** 2)) / rload,
			pin=-vcc * float(np.mean(d['iin'][w])),
			f=frequency(d['time'][w], hv),
		))
	return min(rows, key=itemgetter('v'))  # 終わりの 1/4 を前後に分け、低いほうを採る (保てているかを見る)


def note_resonance(m: dict[str, float]) -> str:  # 不合格の文に添える、周波数と入力電力の注記をつくる。呼び出し元: test_resonance.test_startup_2000v、test_resonance.test_light_20w
	return f"{m['f'] / 1e3:.1f} kHz、入力 {m['pin']:.1f} W"
