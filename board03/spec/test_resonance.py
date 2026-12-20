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


def test_light_20w(ckt: ModuleType) -> None:  # 点灯中 (負荷あり) に 1000 Vrms 以上を保ち、管へ 20 W 超を渡せること
	need_v, need_w = 1000.0, bench.light_power()
	m = bench.measure_resonance(ckt, bench.load_resistance(True))
	assert m['v'] >= need_v and m['pout'] > need_w, (
		f"{bench.name(ckt)}: 負荷 {bench.load_resistance(True) / 1e3:.0f} kOhm で HV は {m['v']:.0f} Vrms、負荷の電力は {m['pout']:.1f} W、"
		f"要件は {need_v:.0f} Vrms 以上かつ {need_w:.0f} W 超 ({bench.note_resonance(m)})"
	)


@pytest.mark.parametrize('loaded', [False, True], ids=['noload', 'load'])
def test_monitor_dc_1_1000(ckt: ModuleType, loaded: bool) -> None:  # 点灯前でも点灯中でも、mon をテスターで測れば高圧のピークの 1/1000 が読めること
	tol = 0.05
	m = bench.measure_resonance(ckt, bench.load_resistance(loaded))
	want = m['peak'] / 1000  # 半波整流とコンデンサで作れるのはピークに比例する直流なので、基準は実効値ではなく正のピーク
	assert abs(m['mon'] - want) <= tol * want, (  # 変動は見ない。電圧計の側でならされる
		f"{bench.name(ckt)}: mon は平均 {m['mon']:.3f} V。HV の正のピークは {m['peak']:.0f} V なので、要件は平均 {want:.3f} V ± {tol * 100:.0f}%"
	)
