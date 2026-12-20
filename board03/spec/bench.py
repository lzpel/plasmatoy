import functools
import os
import shutil
import subprocess
from operator import itemgetter
from pathlib import Path
from types import ModuleType

import numpy as np


class SimulationError(RuntimeError):  # 解析そのものの失敗を、要件を満たさない失敗 (AssertionError) と見分ける。送出元: run、windows
	pass


def name(ckt: ModuleType) -> str:  # 候補のモジュールから .subckt の名前を得る。呼び出し元: conftest.pytest_generate_tests、test_*.py の全テスト、build_power_bench、build_resonance_bench、measure_power、measure_resonance
	return ckt.__name__.rpartition('.')[2]  # .subckt の名前はファイル名と同じにする約束


def subckt_line(builded: str) -> str:  # 候補が返した回路から .subckt の行を取り出す。呼び出し元: test_power.test_ports、test_resonance.test_ports
	return next((l.strip() for l in builded.splitlines() if l.lower().startswith('.subckt')), '')


def supply_voltage() -> float:  # 給電の出力電圧の目標 [V]。共振の電源電圧でもある。呼び出し元: build_power_bench、measure_resonance
	return 20.0  # 給電基板が 20 V にそろえる前提


def control(run_name: str, tstep: float, tstop: float, vectors: list[str]) -> str:  # ngspice に過渡解析をさせ、vectors を等間隔にそろえて <run_name>.dat へ書かせる命令をつくる。呼び出し元: build_power_bench、build_resonance_bench
	v = ' '.join(vectors)
	return f""".control
set wr_singlescale
set wr_vecnames
tran {tstep} {tstop} 0 {tstep}
linearize {v}
wrdata {run_name}.dat {v}
.endc"""


def run(text: str, run_name: str, keys: list[str]) -> dict[str, np.ndarray]:  # 回路を spec/out/ に書いて ngspice で解析し、波形を time と keys の名前で返す。呼び出し元: measure_power、measure_resonance
	ngspice = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or shutil.which('ngspice') or 'ngspice'
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	cir, dat = out / (run_name + '.cir'), out / (run_name + '.dat')
	dat.unlink(missing_ok=True)  # 前回の結果を読まないため
	cir.write_text(text, encoding='utf-8', newline='\n')
	r = subprocess.run([ngspice, '-b', cir.name], cwd=out, capture_output=True, text=True, errors='replace')
	if not dat.exists() or 'aborted' in r.stdout + r.stderr:  # 途中で止まっても linearize が 0 で埋めた結果を書くので、ログでも確かめる
		raise SimulationError(f'{run_name}: ngspice が最後まで解析できなかった ({cir})\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
	return dict(zip(['time'] + keys, np.loadtxt(dat, skiprows=1).T))


def windows(d: dict[str, np.ndarray], tstop: float, start: float = 0.75, parts: int = 2) -> list[slice]:  # 起動が落ち着いたあとだけを測るため、波形の終わり (既定は最後の 1/4) を parts 個に分けた範囲を返す。呼び出し元: measure_power、measure_resonance
	t = d['time']
	if t[-1] < 0.98 * tstop:
		raise SimulationError(f'解析が途中で止まった ({t[-1] * 1e3:.2f} / {tstop * 1e3:.2f} ms)')
	edges = np.linspace(int(len(t) * start), len(t), parts + 1).astype(int)
	return [slice(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:])]


def ac_rms(x: np.ndarray) -> float:  # 波形の実効値を求める。呼び出し元: measure_resonance
	return float(np.std(x))  # 直流ぶんを除いた実効値


def frequency(t: np.ndarray, x: np.ndarray) -> float:  # 上向きのゼロ交差の間隔から周波数を求める。呼び出し元: measure_resonance
	x = x - np.mean(x)
	i = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]
	if len(i) < 3:
		return 0.0  # 発振していない
	zc = t[i] - x[i] * (t[i + 1] - t[i]) / (x[i + 1] - x[i])
	return float((len(zc) - 1) / (zc[-1] - zc[0]))


def contract_current() -> float:  # 充電器から取る電流の想定 [A]。呼び出し元: budget_load
	return 2.0  # 受電 IC に 2 A 以上の契約だけを選ばせる前提。調べた充電器は 5 V 3 A、9 V 2.22 A、15 V 2 A、20 V 3.25 A のどれかを出せる


def full_load() -> float:  # 共振が給電に求める最大の電力 [W]。呼び出し元: budget_load
	return 28.0  # 共振側が 20 V で求める電力 [W]。負荷 20 W を効率 約 70% で出す場合


def budget_load(vin: float) -> float:  # 入力 vin [V] の充電器につないだとき、給電が出せなければならない電力 [W]。呼び出し元: test_power.test_output_20v
	return min(full_load(), 0.7 * vin * contract_current())  # 契約電力の 70% は 20 V で渡せること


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
{control(run_name, tstep, tstop, ['v(vbus)', 'v(vout)', 'i(VUSB)'])}
.end
"""


@functools.cache  # 同じ条件を複数のテストが使っても解析は 1 回にする
def measure_power(ckt: ModuleType, vin: float, watts: float, tstop: float = 9e-3) -> dict[str, float]:  # 給電の候補を解析し、落ち着いたあとの出力電圧 vout と入力電流 iin の平均を返す。呼び出し元: test_power.test_output_20v
	run_name = f'{name(ckt)}_v{vin:g}_w{watts:g}'.replace('.', 'p')
	text = build_power_bench(ckt, run_name, vin=vin, watts=watts, tstop=tstop)
	d = run(text, run_name, ['vbus', 'vout', 'iusb'])
	w = windows(d, tstop, parts=1)[0]
	return dict(vout=float(np.mean(d['vout'][w])), iin=-float(np.mean(d['iusb'][w])))


def load_resistance() -> float:  # 点灯中の管の代わりにつなぐ抵抗 [Ohm]。呼び出し元: test_resonance.test_light_20w、test_resonance.test_monitor_dc_1_1000
	return 1000.0 ** 2 / 20.0  # 「負荷あり」= 1000 Vrms で 20 W になる抵抗


def no_load() -> float:  # 点灯前の管 (電流が流れない) の代わりにつなぐ抵抗 [Ohm]。呼び出し元: test_resonance.test_startup_2000v、test_resonance.test_monitor_dc_1_1000
	return 1e12  # 負荷ありと同じ回路のまま、抵抗の値だけで無負荷にする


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
	rmeter: float = 10e6,  # mon につなぐテスターの入力抵抗
) -> str:  # 共振の候補に電源、電極の容量、負荷の抵抗、テスターをつないだ回路をつくる。呼び出し元: measure_resonance
	return f"""* tb resonance {run_name}
{ckt.build()}
VIN vin 0 PWL(0 0 {tramp} {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
X1 vp 0 hv mon {name(ckt)}
CE hv 0 {ce}
RL hv 0 {rload}
RM mon 0 {rmeter}
.options method=gear reltol=2e-3
{control(run_name, tstep, tstop, ['v(hv)', 'v(mon)', 'i(VIN)'])}
.end
"""


@functools.cache  # 同じ条件を複数のテストが使っても解析は 1 回にする
def measure_resonance(ckt: ModuleType, rload: float, ce: float = 3e-12, tstop: float = 4e-3) -> dict[str, float]:  # 共振の候補を解析し、高圧の実効値 v と正のピーク peak、mon の平均、負荷の電力 pout、入力の電力 pin、周波数 f を返す。呼び出し元: test_resonance.test_startup_2000v、test_resonance.test_light_20w、test_resonance.test_monitor_dc_1_1000
	run_name = f'{name(ckt)}_r{rload:.0f}_c{ce * 1e12:g}p'.replace('.', 'p')
	vcc = supply_voltage()
	text = build_resonance_bench(ckt, run_name, rload=rload, ce=ce, tstop=tstop, vcc=vcc)
	d = run(text, run_name, ['hv', 'mon', 'iin'])
	rows = []
	for w in windows(d, tstop):
		hv = d['hv'][w]
		rows.append(dict(
			v=ac_rms(hv),
			peak=float(np.max(hv)),
			mon=float(np.mean(d['mon'][w])),
			pout=float(np.mean(hv ** 2)) / rload,
			pin=-vcc * float(np.mean(d['iin'][w])),
			f=frequency(d['time'][w], hv),
		))
	return min(rows, key=itemgetter('v'))  # 終わりの 1/4 を前後に分け、低いほうを採る (保てているかを見る)


def note_resonance(m: dict[str, float]) -> str:  # 不合格の文に添える、周波数と入力電力の注記をつくる。呼び出し元: test_resonance.test_startup_2000v、test_resonance.test_light_20w
	return f"{m['f'] / 1e3:.1f} kHz、入力 {m['pin']:.1f} W"
