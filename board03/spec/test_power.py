import functools
from types import ModuleType

import numpy as np

import bench


def build_power_bench(
	builded: str,
	run_name: str,
	subckt: str,
	*,
	iload: float,
	iripple: float,  # 負荷の電流の揺れ (片側)
	tstop: float,
	vusb: float,
	fload: float = 65e3,  # 共振基板が電流を引く周波数 (board02 の計算値)
	ton: float = 20e-3,  # 出力が立ち上がってから負荷をかける
	tstep: float = 0.2e-6,
) -> str:  # PD の交渉は SPICE で扱えないので、9 V の交渉が済んだ電源から始める
	half = 0.5 / fload
	return f"""* tb power {run_name}
{builded}
VUSB src 0 PWL(0 0 100u {vusb})
RUSB src n1 0.1
LUSB n1 vbus 500n
X1 vbus 0 vout {subckt}
IDC vout 0 PWL(0 0 {ton} 0 {ton + 1e-3} {iload})
IAC vout 0 PULSE({-iripple} {iripple} {ton + 2e-3} 1u 1u {half - 1e-6} {2 * half})
RMIN vout 0 100k
.options method=gear reltol=2e-3
{bench.control(run_name, tstep, tstop, ['v(vbus)', 'v(vout)', 'i(VUSB)'])}
.end
"""


@functools.cache
def measure(ckt: ModuleType, iload: float, iripple: float, tstop: float = 30e-3) -> dict[str, float]:
	subckt = bench.name(ckt)
	run_name = f'{subckt}_i{iload:g}_r{iripple:g}'.replace('.', 'p')
	text = build_power_bench(ckt.build(), run_name, subckt, iload=iload, iripple=iripple, tstop=tstop, vusb=bench.supply_voltage())
	d = bench.run(text, run_name, ['vbus', 'vout', 'iusb'])
	w = bench.windows(d, tstop, parts=1)[0]
	vout = d['vout'][w]
	return dict(vout=float(np.mean(vout)), drop=float(np.mean(d['vbus'][w] - vout)), ripple=float(np.ptp(vout)))


def test_ports(ckt: ModuleType) -> None:
	want = f'.subckt {bench.name(ckt)} vbus com vout'  # USB の VBUS、GND、出力 V+
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


def test_drop_at_3a(ckt: ModuleType) -> None:
	need = 0.5  # 仮の要件。共振側が 9 V 3 A まで使う前提から置いた
	amps = bench.supply_current()
	m = measure(ckt, amps, 0.0)
	assert m['drop'] <= need, (
		f"{bench.name(ckt)}: {amps:.0f} A で VBUS から V+ までの降下は {m['drop']:.2f} V (V+ = {m['vout']:.2f} V)、要件は {need} V 以下"
	)


def test_ripple(ckt: ModuleType) -> None:
	need, swing = 0.3, 1.0  # 仮の要件
	amps = bench.supply_current()
	m = measure(ckt, amps, swing)
	assert m['ripple'] <= need, (
		f"{bench.name(ckt)}: {amps:.0f} ± {swing:.0f} A の負荷で V+ のリップルは {m['ripple']:.2f} Vpp、要件は {need} Vpp 以下"
	)
