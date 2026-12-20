from types import ModuleType

import pytest

import bench


def test_ports(ckt: ModuleType) -> None:  # 端子の名前と並びが約束どおりで、候補をそのまま差し替えられること
	want = f'.subckt {bench.name(ckt)} vbus com vout'  # USB の VBUS、GND、出力 V+
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('vin', [5, 9, 15, 20])
def test_output_20v(ckt: ModuleType, vin: int) -> None:  # 充電器がどの電圧を出しても、契約電力の 70% を取り出しながら出力を 19-21 V に保てること。入力電流が契約以下かは見ていない
	low, high = 19.0, 21.0
	watts = bench.budget_load(vin)
	m = bench.measure_power(ckt, vin, watts)
	assert low <= m['vout'] <= high, (
		f"{bench.name(ckt)}: 入力 {vin} V、負荷 {watts:.1f} W で V+ は {m['vout']:.2f} V、要件は {low:.0f}-{high:.0f} V (入力 {m['iin']:.2f} A)"
	)
