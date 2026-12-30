import random
from types import ModuleType

import pytest

import bench


def test_ports(ckt: ModuleType) -> None:  # 端子の名前と並びが約束どおりで、候補をそのまま差し替えられること
	want = f'.subckt {bench.name(ckt)} vbus com vout'  # USB の VBUS、GND、出力 V+
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('vin', [5, 9, 15, 20])
@pytest.mark.parametrize('trial', range(3))  # 0=公称 / 1,2=rng による部品ばらつき試行
def test_output_20v(ckt: ModuleType, vin: int, trial: int, rng: random.Random) -> None:  # 充電器がどの電圧を出しても、部品ばらつきを含めて入力電圧に比例した負荷 (20 V 入力で 20 W) をつないだまま出力を 19-21 V に保てること。入力電流は見ていない
	low, high = 19.0, 21.0
	label = '公称' if trial == 0 else f'試行#{trial}'
	watts = bench.const_light_power() * vin / bench.const_supply_voltage()  # 20 V 入力で 20 W (20 Ohm)。電圧の低い充電器ほど出せる電力が小さいので入力電圧に比例させる。入力電流では約 1 A ぶん
	m = bench.measure_power(ckt, vin, watts, rng=None if trial == 0 else rng)
	assert low <= m['vout'] <= high, (
		f"{bench.name(ckt)}: 入力 {vin} V、負荷 {watts:.1f} W ({label}) で V+ は {m['vout']:.2f} V、要件は {low:.0f}-{high:.0f} V (入力 {m['iin']:.2f} A)"
	)


@pytest.mark.parametrize('vin', [5, 9, 15, 20])
@pytest.mark.parametrize('trial', range(3))  # 0=公称 / 1,2=rng による部品ばらつき試行
def test_input_3a(ckt: ModuleType, vin: int, trial: int, rng: random.Random) -> None:  # 共振が全力 (20 V で 20 W) を求めても、部品ばらつきを含めて充電器から 3 A を超えて引かないこと。出力電圧が下がるのは構わない。挿した瞬間のピークと短絡は見ていない
	limit = 3.0
	label = '公称' if trial == 0 else f'試行#{trial}'
	m = bench.measure_power(ckt, vin, bench.const_light_power(), rng=None if trial == 0 else rng)
	assert m['iin'] <= limit, (
		f"{bench.name(ckt)}: 入力 {vin} V、負荷 {bench.const_light_power():.0f} W ({label}) で入力は {m['iin']:.2f} A、要件は {limit:.0f} A 以下 (V+ は {m['vout']:.2f} V)"
	)
