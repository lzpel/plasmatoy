from types import ModuleType

import pytest

import bench


def test_ports(ckt: ModuleType) -> None:  # 端子の名前と並びが約束どおりで、候補をそのまま差し替えられること
	want = f'.subckt {bench.name(ckt)} vp com hv'  # 電源 +、電源 -、高圧。gnd は ngspice がどこでも接地にするので使わない (1/1000 MON 廃止)
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('ce_pf', [1, 3])  # board02 の電極の見積もりは 1-3 pF
@pytest.mark.parametrize('variance', [1, 0, -1])  # しきい値個体差: +1=最大 / 0=公称 / -1=最小
def test_startup_2000v(ckt: ModuleType, ce_pf: int, variance: int) -> None:  # 点灯前 (負荷なし) に、しきい値個体差 (+1/0/-1) を含めて管を点火できる 2000 Vrms 以上が出ること
	need = 2000.0
	label = {1: '最大', 0: '公称', -1: '最小'}[variance]
	m = bench.measure_resonance(ckt, bench.load_resistance(False), ce_pf * 1e-12, variance=variance)
	assert m['v'] >= need, f"{bench.name(ckt)}: 無負荷 (電極 {ce_pf} pF、しきい値 {label}[{variance:+d}]) の HV は {m['v']:.0f} Vrms、要件は {need:.0f} Vrms 以上 ({bench.note_resonance(m)})"


def test_light_20w(ckt: ModuleType) -> None:  # 点灯中 (負荷あり) に 1000 Vrms 以上を保ち、並べた全部の合計で管へ 20 W 超を渡せること。1 個で 20 W でも、3 個で 6.7 W ずつでもよい。解析は 1 個ぶんで、個数を掛ける。並べたときの引っぱり合いは見ていない
	need_v, need_w, max_units = 1000.0, bench.light_power(), 3  # 面付けに載る共振は 3 個まで
	n = ckt.units()
	assert 1 <= n <= max_units, f'{bench.name(ckt)}: {n} 個並べる設計だが、面付けに載るのは 1-{max_units} 個'
	rload = bench.load_resistance(True, n)
	m = bench.measure_resonance(ckt, rload)
	assert m['v'] >= need_v and m['pout'] * n > need_w, (
		f"{bench.name(ckt)}: {n} 個並べる設計。1 個の負荷 {rload / 1e3:.0f} kOhm で HV は {m['v']:.0f} Vrms、負荷の電力は 1 個 {m['pout']:.1f} W、合計 {m['pout'] * n:.1f} W、"
		f"要件は {need_v:.0f} Vrms 以上かつ合計 {need_w:.0f} W 超 (1 個あたり {bench.note_resonance(m)})"
	)
