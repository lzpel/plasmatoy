from types import ModuleType

import pytest

import bench


def test_ports(ckt: ModuleType) -> None:  # 端子の名前と並びが約束どおりで、候補をそのまま差し替えられること
	want = f'.subckt {bench.name(ckt)} vp com hv mon'  # 電源 +、電源 -、高圧、電圧測定。gnd は ngspice がどこでも接地にするので使わない
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('ce_pf', [1, 3])  # board02 の電極の見積もりは 1-3 pF
def test_startup_2000v(ckt: ModuleType, ce_pf: int) -> None:  # 点灯前 (負荷なし) に、管を点火できる 2000 Vrms 以上が出ること
	need = 2000.0
	m = bench.measure_resonance(ckt, bench.load_resistance(False), ce_pf * 1e-12)
	assert m['v'] >= need, f"{bench.name(ckt)}: 無負荷 (電極 {ce_pf} pF) の HV は {m['v']:.0f} Vrms、要件は {need:.0f} Vrms 以上 ({bench.note_resonance(m)})"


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


@pytest.mark.parametrize('loaded', [False, True], ids=['noload', 'load'])
def test_monitor_dc_1_1000(ckt: ModuleType, loaded: bool) -> None:  # 点灯前でも点灯中でも、mon をテスターで測れば高圧のピークの 1/1000 が読めること
	tol = 0.05
	m = bench.measure_resonance(ckt, bench.load_resistance(loaded, ckt.units()))  # 負荷は test_light_20w と同じ 1 個ぶん
	want = m['peak'] / 1000  # 半波整流とコンデンサで作れるのはピークに比例する直流なので、基準は実効値ではなく正のピーク
	assert abs(m['mon'] - want) <= tol * want, (  # 変動は見ない。電圧計の側でならされる
		f"{bench.name(ckt)}: mon は平均 {m['mon']:.3f} V。HV の正のピークは {m['peak']:.0f} V なので、要件は平均 {want:.3f} V ± {tol * 100:.0f}%"
	)
