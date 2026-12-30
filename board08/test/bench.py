import os
import random
import shutil
import subprocess
from operator import itemgetter
from pathlib import Path
from types import ModuleType

import numpy as np


def name(ckt: ModuleType) -> str:  # 候補のモジュールから .subckt の名前を得る。.subckt は SPICE の命令で、端子に名前を付けた回路のかたまりを定義する。候補の build() が返すのはこれ 1 個。呼び出し元: conftest.pytest_generate_tests、test_*.py の全テスト、measure_power、measure_resonance
	return ckt.__name__.rpartition('.')[2]  # .subckt の名前はファイル名と同じにする約束


def subckt_line(builded: str) -> str:  # 候補が返した回路から .subckt の行を取り出す。2 語目が .subckt の名前。呼び出し元: test_power.test_ports、test_resonance.test_ports、measure_power、measure_resonance
	return next((l.strip() for l in builded.splitlines() if l.lower().startswith('.subckt')), '')


def const_supply_voltage() -> float:  # 給電の出力電圧の目標 [V]。共振の電源電圧でもある。呼び出し元: test_power.test_output_20v、measure_power、measure_resonance
	return 20.0  # 給電基板が 20 V にそろえる前提


def const_light_power() -> float:  # 点灯中の管に渡す電力の要件 [W]。並べた共振の合計。給電のテストの負荷にも同じ値を使う。呼び出し元: test_power.test_output_20v、test_power.test_input_3a、test_resonance.test_light
	return 20.0


def run(text: str, run_name: str, tstep: float, tstop: float, vectors: list[str], keys: list[str]) -> dict[str, np.ndarray]:  # 回路に過渡解析の命令を足して test/out/<run_name>.cir に書き、ngspice で解析し、波形を time と keys の名前で返す。vectors は ngspice での名前、keys は返すときの名前で、同じ並びにする。呼び出し元: measure_power、measure_resonance
	def transient() -> str:  # ngspice に過渡解析をさせ、vectors を等間隔にそろえて <run_name>.dat へ書かせる命令をつくる
		v = ' '.join(vectors)
		return f""".control
set wr_singlescale
set wr_vecnames
tran {tstep} {tstop} 0 {tstep}
linearize {v}
wrdata {run_name}.dat {v}
.endc"""

	ngspice = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or shutil.which('ngspice') or 'ngspice'
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	cir, dat = out / (run_name + '.cir'), out / (run_name + '.dat')
	dat.unlink(missing_ok=True)  # 前回の結果を読まないため
	cir.write_text(f'{text}{transient()}\n.end\n', encoding='utf-8', newline='\n')
	r = subprocess.run([ngspice, '-b', cir.name], cwd=out, capture_output=True, text=True, errors='replace')
	if not dat.exists() or 'aborted' in r.stdout + r.stderr:  # 途中で止まっても linearize が 0 で埋めた結果を書くので、ログでも確かめる
		raise RuntimeError(f'{run_name}: ngspice が最後まで解析できなかった ({cir})\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
	return dict(zip(['time'] + keys, np.loadtxt(dat, skiprows=1).T))


def windows(d: dict[str, np.ndarray], tstop: float, start: float = 0.75, parts: int = 2) -> list[slice]:  # 起動が落ち着いたあとだけを測るため、波形の終わり (既定は最後の 1/4) を parts 個に分けた範囲を返す。呼び出し元: measure_power、measure_resonance
	time = d['time']
	if time[-1] < 0.98 * tstop:
		raise RuntimeError(f'解析が途中で止まった ({time[-1] * 1e3:.2f} / {tstop * 1e3:.2f} ms)')
	edges = np.linspace(int(len(time) * start), len(time), parts + 1).astype(int)
	return [slice(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:])]


def frequency(time: np.ndarray, x: np.ndarray) -> float:  # 上向きのゼロ交差の間隔から周波数を求める。呼び出し元: measure_resonance
	x = x - np.mean(x)
	i = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]
	if len(i) < 3:
		return 0.0  # 発振していない
	zc = time[i] - x[i] * (time[i + 1] - time[i]) / (x[i + 1] - x[i])
	return float((len(zc) - 1) / (zc[-1] - zc[0]))


def measure_power(
	ckt: ModuleType,
	vin: float,
	watts: float,
	tstop: float = 9e-3,
	tstep: float = 0.1e-6,
	rng: random.Random | None = None,  # None なら公称値、あれば conftest.sample 用の乱数生成器
) -> dict[str, float]:  # 給電の候補に USB の電源 (交渉で決まった電圧 vin) と抵抗の負荷 (20 V で watts になる値) をつないで解析し、落ち着いたあとの出力電圧 vout と入力電流 iin の平均を返す。PD の交渉は SPICE で扱えないので、5 V で挿さり 1 ms 後に交渉後の電圧へ上がる電源にする。呼び出し元: test_power.test_output_20v、test_power.test_input_3a
	rtag = '' if rng is None else f'_r{rng.getrandbits(32):08x}'
	run_name = f'{name(ckt)}_v{vin:g}_w{watts:g}{rtag}'.replace('.', 'p')
	sub = ckt.build(rng=rng)
	slew = 20e3  # 交渉後に電圧が上がる速さ [V/s]。USB PD の上限は 30 mV/us
	rise = f' 1m 5 {1e-3 + (vin - 5) / slew} {vin}' if vin > 5 else ''
	text = f"""* tb power
{sub}
VUSB src 0 PWL(0 0 100u 5{rise})
RUSB src n1 0.1
LUSB n1 vbus 500n
X1 vbus 0 vout {subckt_line(sub).split()[1]}
RL vout 0 {const_supply_voltage() ** 2 / watts}
.options method=gear reltol=2e-3
"""
	d = run(text, run_name, tstep, tstop, ['v(vbus)', 'v(vout)', 'i(VUSB)'], ['vbus', 'vout', 'iusb'])
	w = windows(d, tstop, parts=1)[0]
	return dict(vout=float(np.mean(d['vout'][w])), iin=-float(np.mean(d['iusb'][w])))


def measure_resonance(
	ckt: ModuleType,
	ce: float = 3e-12,  # 電極と配線の浮遊容量 [F]
	tstop: float = 4e-3,
	rng: random.Random | None = None,  # None なら公称値、あれば conftest.sample 用の乱数生成器
	tstep: float = 50e-9,
	vpl: float = 1700,  # 点灯中のプラズマの電圧 [V] (矩形波クランプなので実効値 ≒ vpl、1700 Vrms 相当)
	delta: float = 1e-4,  # プラズマの電圧が vpl に達する電流の目安 [A]。これより十分大きい電流では vpl で一定になる。段差があると解析が収束しないので tanh でなめらかに切り替える
	eps: float = 8.854e-12 * 5,  # ガラスの誘電率 [F/m] (比誘電率 5 の仮定)
	area: float = 10e-4,  # 箔 1 枚の面積 [m2]
	thick: float = 2e-3,  # ガラスの厚さ [m] (2 mm。area=10 cm2 で cg≒11.1 pF となり 1 電極型の合成容量 10.7 pF とも一致)。1 にすると容量が 1/2000 になって管に電流がほとんど流れず、点灯前 (消灯) を同じ回路のまま表せる
) -> dict[str, float]:  # 共振の候補に電源、浮遊容量、管をつないで解析し、高圧の実効値 v と正のピーク peak、プラズマの電力 pout、入力の電力 pin、周波数 f を返す。管は HV 電極 → ガラス → プラズマ → ガラス → GND 電極 の直列で、ガラス 2 か所は半分の容量 1 個にまとめる。プラズマは電流の向きに応じて vpl を落とす素子にする (抵抗と違い、電圧を上げても電圧は増えず電流だけが増える)。呼び出し元: test_resonance.test_nolight、test_resonance.test_light
	cg = eps * area / (2 * thick)
	rtag = '' if rng is None else f'_r{rng.getrandbits(32):08x}'
	run_name = f'{name(ckt)}_c{ce * 1e12:g}p_g{cg * 1e12:g}p_p{vpl:g}_d{delta:g}{rtag}'.replace('.', 'p')
	vcc = const_supply_voltage()
	sub = ckt.build(rng=rng)
	tramp = 0.3e-3  # 電源が立ち上がる時間
	lpl = 1e-6  # プラズマに直列に入れるインダクタンス [H]。無いと 230 kHz の候補で ngspice が止まる。230 kHz で 1.4 Ohm なので結果は変えない
	text = f"""* tb resonance
{sub}
VIN vin 0 PWL(0 0 {tramp} {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
X1 vp 0 hv {subckt_line(sub).split()[1]}
CE hv 0 {ce}
CG hv pg {cg}
LPL pg pi {lpl}
VPL pi pl 0
BPL pl 0 V = {vpl} * tanh(i(VPL) / {delta})
.options method=gear reltol=2e-3
"""
	d = run(text, run_name, tstep, tstop, ['v(hv)', 'i(VIN)', 'v(pl)', 'i(VPL)'], ['hv', 'iin', 'pl', 'ipl'])
	rows = []
	for w in windows(d, tstop):
		hv = d['hv'][w]
		rows.append(dict(
			v=float(np.std(hv)),  # 直流ぶんを除いた実効値
			peak=float(np.max(hv)),
			pout=float(np.mean(d['pl'][w] * d['ipl'][w])),
			pin=-vcc * float(np.mean(d['iin'][w])),
			f=frequency(d['time'][w], hv),
		))
	return min(rows, key=itemgetter('v'))  # 終わりの 1/4 を前後に分け、低いほうを採る (保てているかを見る)
