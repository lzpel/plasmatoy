import pytest

from load import Ball, Plate, gap_capacitance, glass_capacitance, onset, steady, thresholds
from main import cases, commercial, label


@pytest.mark.parametrize(('key', 'vac'), [('strike', 70), ('reach', 80), ('sustain', 60)])
def test_commercial_thresholds(key: str, vac: float) -> None:  # 市販球の実測 (PPPL-4485 の 5 節): AC 120 V で HV 5 kV、70 V で点火、80 V で筋がガラスに届く、60 V まで保つ。5 kV はピークと解釈した。mix と ech はこれに合わせたので、合うのは較正が保たれている確認
	want = 5000 * vac / 120
	got = thresholds(commercial(), 26e3)[key]
	assert got == pytest.approx(want, rel=0.1), f'{key}: {got:.0f} V、実測は {want:.0f} V'


def test_commercial_current() -> None:  # 較正に使っていない実測: 筋 1 本の電流は約 1 mA。cend が仮定なので桁だけを見る
	got = steady(commercial(), 26e3, 5000.0)['irms']
	assert 0.5e-3 < got < 2e-3, f'{got * 1e3:.2f} mA'


def test_commercial_shrinks_at_high_frequency() -> None:  # 較正に使っていない実測: 半周期が伸びる時間 (約 5 us) より短くなると筋は短くなる
	low, high = (steady(commercial(), f, 5000.0)['length'] for f in (26e3, 200e3))
	assert low > 5.7 and high < 0.8 * low, f'26 kHz で {low:.1f} cm、200 kHz で {high:.1f} cm'


@pytest.mark.parametrize('load', [c for c in cases() if isinstance(c, Plate)], ids=label)
def test_plate_strike(load: Plate) -> None:  # 平板の点火は、パッシェンの電圧にガラスの分圧を掛けた値になる
	want = onset(load) * (1 + gap_capacitance(load) / glass_capacitance(load))
	assert thresholds(load, 26e3)['strike'] == pytest.approx(want, rel=0.03)


@pytest.mark.parametrize('load', cases(), ids=label)
def test_sustain_below_strike(load: Ball | Plate) -> None:  # 点灯後は点火より低い電圧で保てる
	t = thresholds(load, 26e3)
	assert 0 < t['sustain'] < t['strike'], t
