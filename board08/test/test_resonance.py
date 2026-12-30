import random
from types import ModuleType

import pytest

import bench


def test_ports(ckt: ModuleType) -> None:  # 端子の名前と並びが約束どおりで、候補をそのまま差し替えられること
	want = f'.subckt {bench.name(ckt)} vp com hv'  # 電源 +、電源 -、高圧。gnd は ngspice がどこでも接地にするので使わない (1/1000 MON 廃止)
	got = bench.subckt_line(ckt.build())
	assert got == want, f'{bench.name(ckt)}: 先頭は "{got}"、約束は "{want}"'


@pytest.mark.parametrize('ce_pf', [1, 3])  # board02 の電極の見積もりは 1-3 pF
@pytest.mark.parametrize('trial', range(3))  # 0=公称 / 1,2=rng による部品ばらつき試行
def test_nolight(ckt: ModuleType, ce_pf: int, trial: int, rng: random.Random) -> None:  # 点灯前 (負荷なし) に、部品ばらつきを含めて管を点火できる 3000 Vrms 以上が出ること、かつトランス焼損を防ぐため合計入力電力が 10 W 未満に収まること
	need_v, limit_w = 3000.0, 10.0
	label = '公称' if trial == 0 else f'試行#{trial}'
	n = ckt.units()
	m = bench.measure_resonance(ckt, ce_pf * 1e-12, rng=None if trial == 0 else rng, thick=1)
	assert m['v'] >= need_v, f"{bench.name(ckt)}: 無負荷 (電極 {ce_pf} pF、{label}) の HV は {m['v']:.0f} Vrms、要件は {need_v:.0f} Vrms 以上 ({m['f'] / 1e3:.1f} kHz)"
	assert m['pin'] * n < limit_w, (
		f"{bench.name(ckt)}: 無負荷 (電極 {ce_pf} pF、{label}) の入力は 1 個 {m['pin']:.1f} W、{n} 個合計 {m['pin'] * n:.1f} W、"
		f"要件は合計 {limit_w:.0f} W 未満 (HV {m['v']:.0f} Vrms、{m['f'] / 1e3:.1f} kHz)"
	)


@pytest.mark.parametrize('vpl', [750, 1200, 1700])  # plasma00/判断.md より: 750V=2電極100-150Torr / 1200V=2電極200-300Torr(案B) / 1700V=1電極球(案A)
@pytest.mark.parametrize('trial', range(3))  # 0=公称 / 1,2=rng による部品ばらつき試行
def test_light(ckt: ModuleType, vpl: int, trial: int, rng: random.Random) -> None:  # 点灯中 (ガラス越しの管をつないだ状態) に、部品ばらつきを含めて 2200 Vrms 以上・40-60 kHz を保ち、並べた全部の合計でプラズマへ 20 W 超を渡せ、そのとき電源から合計 60 W を超えて引かないこと。1 個で 20 W でも、3 個で 6.7 W ずつでもよい。解析は 1 個ぶんで、個数を掛ける。並べたときの引っぱり合いは見ていない
	need_v, need_w, max_units = 2200.0, bench.const_light_power(), 3  # 面付けに載る共振は 3 個まで
	f_min, f_max = 40e3, 60e3  # 1 電極・2 電極の両方で光る筋が出やすく 20 W を収めやすい周波数帯
	limit_w = 3.0 * bench.const_supply_voltage()  # 給電が出せるのは 20 V で 3 A まで (test_power.test_input_3a と同じ上限)
	label = '公称' if trial == 0 else f'試行#{trial}'
	n = ckt.units()
	assert 1 <= n <= max_units, f'{bench.name(ckt)}: {n} 個並べる設計だが、面付けに載るのは 1-{max_units} 個'
	m = bench.measure_resonance(ckt, vpl=vpl, rng=None if trial == 0 else rng)
	assert m['v'] >= need_v, f"{bench.name(ckt)}: 点灯中 (vpl={vpl} V、{label}) の HV は {m['v']:.0f} Vrms、要件は {need_v:.0f} Vrms 以上 ({m['f'] / 1e3:.1f} kHz)"
	assert f_min <= m['f'] <= f_max, f"{bench.name(ckt)}: 点灯中 (vpl={vpl} V、{label}) の周波数は {m['f'] / 1e3:.1f} kHz、要件は {f_min / 1e3:.0f}-{f_max / 1e3:.0f} kHz (HV {m['v']:.0f} Vrms)"
	assert m['pout'] * n > need_w and m['pin'] * n <= limit_w, (
		f"{bench.name(ckt)}: 点灯中 (vpl={vpl} V、{label})、{n} 個並べる設計。プラズマの電力は 1 個 {m['pout']:.1f} W、合計 {m['pout'] * n:.1f} W、入力は合計 {m['pin'] * n:.1f} W、"
		f"要件は合計 {need_w:.0f} W 超、入力は合計 {limit_w:.0f} W 以下 (1 個あたり入力 {m['pin']:.1f} W)"
	)
