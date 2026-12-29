from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from load import Ball, Gas, Plate, drive, steady, thresholds


def main() -> None:  # 消灯時と点灯時に HV 端子へ要る電圧の表と、board07 をつないだ結果を出す
	jobs = [(f, load) for f in (26e3, 230e3) for load in cases()]
	with ThreadPoolExecutor() as pool:
		found = list(pool.map(lambda j: thresholds(j[1], j[0]), jobs))
		boards = [(path, load) for path in sorted((Path(__file__).parent.parent / 'board07' / 'design').glob('resonance*.py')) for load in cases()]
		driven = list(pool.map(lambda j: attempt(*j), boards))
	print('| 負荷 | 周波数 | 点火 [Vrms] | 端まで届く [Vrms] | 維持 [Vrms] | 最大の長さ [cm] |\n|---|---|---|---|---|---|')
	for (f, load), t in zip(jobs, found):
		far = f"{t['reach'] / 2 ** 0.5:.0f}" if t['reach'] == t['reach'] else '届かない'
		size = f"{t['longest']:.1f}" if isinstance(load, Ball) else f'{load.d:g}'
		print(f"| {label(load)} | {f / 1e3:.0f} kHz | {t['strike'] / 2 ** 0.5:.0f} | {far} | {t['sustain'] / 2 ** 0.5:.0f} | {size} |")
	print('\n| 回路 | 負荷 | 最大 [V ピーク] | 定常 [Vrms] | 周波数 | 負荷の電力 [W] | 入力 [W] | x |\n|---|---|---|---|---|---|---|---|')
	for (path, load), m in zip(boards, driven):
		print(f'| {path.stem} | {label(load)} | ' + (m if isinstance(m, str) else f"{m['peak']:.0f} | {m['vrms']:.0f} | {m['f'] / 1e3:.0f} kHz | {m['power']:.1f} | {m['pin']:.1f} | {m['length']:.2f}") + ' |')


def cases() -> list[Ball | Plate]:
	return [
		commercial(),
		*(Ball(gas=Gas(p=p, mix=mix)) for mix in (1.0, 0.38) for p in (500.0, 100.0, 30.0)),
		*(Plate(gas=Gas(p=p, mix=mix)) for mix in (1.0, 0.38) for p in (500.0, 100.0, 30.0)),
	]


def commercial() -> Ball:  # PPPL-4485 が測った市販のプラズマボール
	return Ball(gas=Gas(p=740.0, mix=0.38))


def label(load: Ball | Plate) -> str:
	return f"{'球 6 cm' if isinstance(load, Ball) else f'平板 {load.d:g} cm'} {load.gas.p:.0f} Torr {'純ネオン' if load.gas.mix == 1 else '混合ガス'}"


def attempt(path: Path, load: Ball | Plate) -> dict[str, float] | str:  # 解析が止まった組み合わせだけを表で分かるようにする
	try:
		return drive(path, load)
	except RuntimeError:
		return '解析が収束しない'


if __name__ == '__main__':
	main()
