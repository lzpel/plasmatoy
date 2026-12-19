import functools
from types import ModuleType

import numpy as np
import pytest

import bench


def load_resistance() -> float:
	return 1000.0 ** 2 / 20.0  # 「負荷あり」= 1000 Vrms で 20 W になる抵抗


def no_load() -> float:
	return 1e12


def build_resonance_bench(
	builded: str,
	run_name: str,
	subckt: str,
	*,
	rload: float,
	ce: float,  # 電極と配線の容量
	tstop: float,
	vcc: float,
	tramp: float = 0.3e-3,
	tstep: float = 50e-9,
	rmeter: float = 10e6,  # mon につなぐテスターの入力抵抗
) -> str:
	return f"""* tb resonance {run_name}
{builded}
VIN vin 0 PWL(0 0 {tramp} {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
X1 vp 0 hv mon {subckt}
CE hv 0 {ce}
RL hv 0 {rload}
RM mon 0 {rmeter}
.options method=gear reltol=2e-3
{bench.control(run_name, tstep, tstop, ['v(hv)', 'v(mon)', 'i(VIN)'])}
.end
"""


@functools.cache
def measure(ckt: ModuleType, rload: float, ce: float = 3e-12, tstop: float = 4e-3) -> dict[str, float]:
	subckt = bench.name(ckt)
	run_name = f'{subckt}_r{rload:.0f}_c{ce * 1e12:g}p'.replace('.', 'p')
	vcc = bench.supply_voltage()
	text = build_resonance_bench(ckt.build(), run_name, subckt, rload=rload, ce=ce, tstop=tstop, vcc=vcc)
	d = bench.run(text, run_name, ['hv', 'mon', 'iin'])
	rows = []
	for w in bench.windows(d, tstop):
		hv = d['hv'][w]
		rows.append(dict(
			v=bench.ac_rms(hv),
			peak=float(np.max(hv)),
			mon=float(np.mean(d['mon'][w])),
			pout=float(np.mean(hv ** 2)) / rload,
			pin=-vcc * float(np.mean(d['iin'][w])),
			f=bench.frequency(d['time'][w], hv),
		))
	return min(rows, key=by_voltage)  # 終わりの 1/4 を前後に分け、低いほうを採る (保てているかを見る)


def by_voltage(row: dict[str, float]) -> float:
	return row['v']


def note(m: dict[str, float]) -> str:
	return f"{m['f'] / 1e3:.1f} kHz、入力 {m['pin']:.1f} W"


def test_ports(ckt: ModuleType) -> None:
	want = f'.subckt {bench.name(ckt)} vp com hv mon'  # 電源 +、電源 -、高圧、電圧測定。gnd は ngspice がどこでも接地にするので使わない
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('ce_pf', [1, 3])  # board02 の電極の見積もりは 1-3 pF
def test_startup_2000v(ckt: ModuleType, ce_pf: int) -> None:
	need = 2000.0
	m = measure(ckt, no_load(), ce_pf * 1e-12)
	assert m['v'] >= need, f"{bench.name(ckt)}: 無負荷 (電極 {ce_pf} pF) の HV は {m['v']:.0f} Vrms、要件は {need:.0f} Vrms 以上 ({note(m)})"


def test_light_20w(ckt: ModuleType) -> None:
	need_v, need_w = 1000.0, 20.0
	m = measure(ckt, load_resistance())
	assert m['v'] >= need_v and m['pout'] > need_w, (
		f"{bench.name(ckt)}: 負荷 {load_resistance() / 1e3:.0f} kOhm で HV は {m['v']:.0f} Vrms、負荷の電力は {m['pout']:.1f} W、"
		f"要件は {need_v:.0f} Vrms 以上かつ {need_w:.0f} W 超 ({note(m)})"
	)


@pytest.mark.parametrize('loaded', [False, True], ids=['noload', 'load'])
def test_monitor_dc_1_1000(ckt: ModuleType, loaded: bool) -> None:
	tol = 0.05
	m = measure(ckt, load_resistance() if loaded else no_load())
	want = m['peak'] / 1000  # 半波整流とコンデンサで作れるのはピークに比例する直流なので、基準は実効値ではなく正のピーク
	assert abs(m['mon'] - want) <= tol * want, (  # 変動は見ない。電圧計の側でならされる
		f"{bench.name(ckt)}: mon は平均 {m['mon']:.3f} V。HV の正のピークは {m['peak']:.0f} V なので、要件は平均 {want:.3f} V ± {tol * 100:.0f}%"
	)
