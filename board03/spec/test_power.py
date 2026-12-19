import functools
from types import ModuleType

import numpy as np
import pytest

import bench


def contract_current() -> float:
	return 2.0  # 受電 IC に 2 A 以上の契約だけを選ばせる前提。調べた充電器は 5 V 3 A、9 V 2.22 A、15 V 2 A、20 V 3.25 A のどれかを出せる


def full_load() -> float:
	return 28.0  # 共振側が 20 V で求める電力 [W]。負荷 20 W を効率 約 70% で出す場合


def budget_load(vin: float) -> float:
	return min(full_load(), 0.7 * vin * contract_current())  # 契約電力の 70% は 20 V で渡せること


def build_power_bench(
	builded: str,
	run_name: str,
	subckt: str,
	*,
	vin: float,  # 交渉で決まった電圧
	watts: float,  # 20 V でこの電力になる抵抗を負荷にする
	tstop: float,
	tstep: float = 0.1e-6,
	slew: float = 20e3,  # 交渉後に電圧が上がる速さ [V/s]。USB PD の上限は 30 mV/us
) -> str:  # PD の交渉は SPICE で扱えないので、5 V で挿さり 1 ms 後に交渉後の電圧へ上がる電源にする
	rise = f' 1m 5 {1e-3 + (vin - 5) / slew} {vin}' if vin > 5 else ''
	return f"""* tb power {run_name}
{builded}
VUSB src 0 PWL(0 0 100u 5{rise})
RUSB src n1 0.1
LUSB n1 vbus 500n
X1 vbus 0 vout {subckt}
RL vout 0 {20.0 ** 2 / watts}
.options method=gear reltol=2e-3
{bench.control(run_name, tstep, tstop, ['v(vbus)', 'v(vout)', 'i(VUSB)'])}
.end
"""


@functools.cache
def measure(ckt: ModuleType, vin: float, watts: float, tstop: float = 9e-3) -> dict[str, float]:
	subckt = bench.name(ckt)
	run_name = f'{subckt}_v{vin:g}_w{watts:g}'.replace('.', 'p')
	text = build_power_bench(ckt.build(), run_name, subckt, vin=vin, watts=watts, tstop=tstop)
	d = bench.run(text, run_name, ['vbus', 'vout', 'iusb'])
	w = bench.windows(d, tstop, parts=1)[0]
	return dict(vout=float(np.mean(d['vout'][w])), iin=-float(np.mean(d['iusb'][w])))


def test_ports(ckt: ModuleType) -> None:
	want = f'.subckt {bench.name(ckt)} vbus com vout'  # USB の VBUS、GND、出力 V+
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('vin', [5, 9, 15, 20])
def test_rail_20v(ckt: ModuleType, vin: int) -> None:
	low, high = 19.0, 21.0
	watts = budget_load(vin)
	m = measure(ckt, vin, watts)
	assert low <= m['vout'] <= high, (
		f"{bench.name(ckt)}: 入力 {vin} V、負荷 {watts:.1f} W で V+ は {m['vout']:.2f} V、要件は {low:.0f}-{high:.0f} V (入力 {m['iin']:.2f} A)"
	)
