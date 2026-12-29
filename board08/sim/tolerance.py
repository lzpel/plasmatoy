import importlib
import inspect
import itertools
import json
import os
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType
from typing import Any


def main() -> None:
	root = Path(__file__).parent.parent
	sys.path[:0] = [str(root), str(root / 'test')]  # pytest と同じ読み込み方にして、test/ のテスト関数をそのまま呼ぶ
	res = importlib.import_module('design.resonance80')
	single = one_at_a_time(res, 0.10, ['ald', 'alh', 'rsec', 'rpri', 'cw', 'cps', 'tand_w', 'cs', 'chv', 'chvs', 'cnode', 'lct', 'rct', 'cctw', 'rctcore', 'rbur', 'cgac', 'cbp', 'rb', 'bv_z', 'cin'])
	# ald, alh はトランス 1 個のインダクタンスの個体差。コアで決まり巻数比は変わらないので、一次と二次を同じ比率で動かす。昇圧に使う個体と高圧インダクタに使う個体を別々に振る
	single += [('k=0.90', dict(k=0.90)), ('k=0.98', dict(k=0.98)), ('tmis=+0.10', dict(tmis=0.10)), ('tmis=-0.10', dict(tmis=-0.10))]  # 結合係数は 1 を超えられないので範囲で振る。tmis は並列にする昇圧 2 個の個体差
	rows = run(res, [('公称', {})] + single, resonance_checks(), 0)
	worst = sorted({r['case'].split('*')[0] for r in rows if '*' in r['case']}, key=lambda p: -max(shift(rows, f'{p}*{s:.2f}') for s in (0.9, 1.1)))[:5]  # 点灯中の電力か消灯時の電圧を最も動かす 5 部品
	rows += run(res, corners(res, 0.10, worst), resonance_checks(), 1000)
	pw = importlib.import_module('design.power80')
	rows += run(pw, [('公称', {})] + one_at_a_time(pw, 0.10, ['l', 'dcr', 'ql', 'rf', 'cin', 'cout', 'tand']) + one_at_a_time(pw, 0.01, ['rtop', 'rbot']), power_checks(), 0)  # 帰還抵抗は 1% 品。+-10% では 19-21 V の窓 (+-5%) にどの回路でも収まらない
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	(out / 'tolerance.json').write_text(json.dumps(dict(worst=worst, rows=rows), ensure_ascii=False, indent=1), encoding='utf-8')
	for case in dict.fromkeys(r['case'] for r in rows if r['design'] == 'resonance80'):
		mine = [r for r in rows if r['design'] == 'resonance80' and r['case'] == case]
		lit, unlit = pick(rows, case, 'light'), [r['v'] for r in mine if r['check'].startswith('startup') and 'v' in r]
		print(f"{'ok  ' if all(r['ok'] for r in mine) else 'FAIL'} {case}: 点灯 {lit.get('v', 0):.0f} Vrms {lit.get('pout', 0) * res.units():.1f} W / {lit.get('pin', 0) * res.units():.1f} W、消灯 {min(unlit, default=0):.0f}-{max(unlit, default=0):.0f} Vrms")
	bad = [r for r in rows if not r['ok']]
	for r in bad:
		print(f"FAIL {r['design']} {r['case']} {r['check']}: {r['note']}")
	print(f'感度の高い 5 部品: {worst}')
	print(f'{len(rows) - len(bad)} / {len(rows)} 合格')
	sys.exit(1 if bad else 0)


def one_at_a_time(base: ModuleType, tol: float, names: list[str]) -> list[tuple[str, dict[str, float]]]:  # 1 部品だけを公称の (1 - tol) 倍と (1 + tol) 倍にしたケース
	d = inspect.signature(base.build).parameters
	return [(f'{n}*{s:.2f}', {n: d[n].default * s}) for n in names for s in (1 - tol, 1 + tol)]


def corners(base: ModuleType, tol: float, names: list[str]) -> list[tuple[str, dict[str, float]]]:  # names の全部を同時に上下へ振った角
	d = inspect.signature(base.build).parameters
	return [(' '.join(f"{n}{'+' if s > 1 else '-'}" for n, s in zip(names, signs)), {n: d[n].default * s for n, s in zip(names, signs)}) for signs in itertools.product((1 - tol, 1 + tol), repeat=len(names))]


def variant(base: ModuleType, tag: str, kw: dict[str, float]) -> ModuleType:  # 部品の値を変えた候補。テスト関数が候補のモジュールとして受け取れる形にする
	stem = base.__name__.rpartition('.')[2]
	m = ModuleType('design.' + tag)
	m.build = lambda **k: base.build(**{**kw, **k}).replace('.subckt ' + stem, '.subckt ' + tag, 1)
	if hasattr(base, 'units'):
		m.units = base.units
	return m


def resonance_checks() -> list[tuple[str, Callable[[ModuleType], None], Callable[[ModuleType], dict[str, float]] | None]]:  # (名前、テスト関数、テストが解析した結果を cache から読み直す関数)
	t, bench = importlib.import_module('test_resonance'), importlib.import_module('bench')
	startup = [(f'startup ce={ce}pF variance={v:+d}', lambda c, ce=ce, v=v: t.test_startup_2000v(c, ce, v), lambda c, ce=ce, v=v: bench.measure_resonance(c, ce * 1e-12, variance=v, thick=1)) for ce in (1, 3) for v in (1, 0, -1)]
	return [('ports', t.test_ports, None), ('light', t.test_light_20w_power_60w, lambda c: bench.measure_resonance(c))] + startup


def power_checks() -> list[tuple[str, Callable[[ModuleType], None], Callable[[ModuleType], dict[str, float]] | None]]:
	t, bench = importlib.import_module('test_power'), importlib.import_module('bench')
	output = [(f'output vin={v}', lambda c, v=v: t.test_output_20v(c, v), lambda c, v=v: bench.measure_power(c, v, bench.const_light_power() * v / bench.const_supply_voltage())) for v in (5, 9, 15, 20)]
	return [('ports', t.test_ports, None)] + output + [(f'input vin={v}', lambda c, v=v: t.test_input_3a(c, v), lambda c, v=v: bench.measure_power(c, v, bench.const_light_power())) for v in (5, 9, 15, 20)]


def run(base: ModuleType, cases: list[tuple[str, dict[str, float]]], checks: list[tuple[str, Callable[[ModuleType], None], Callable[[ModuleType], dict[str, float]] | None]], first: int) -> list[dict[str, Any]]:  # ケース x テストを並列に回す。合否はテスト関数の assert にまかせる
	stem = base.__name__.rpartition('.')[2]
	out = Path(__file__).parent.parent / 'test' / 'out'

	def one(job: tuple[int, tuple[str, dict[str, float]]]) -> list[dict[str, Any]]:  # 1 ケースのテストは順に回す。同じ解析を 2 つのテストが同時に始めると結果のファイルが壊れる
		tag = f'{stem}t{first + job[0]}'
		ckt = variant(base, tag, job[1][1])
		rows = []
		for name, fn, measure in checks:
			m = {}
			try:
				fn(ckt)
				ok, note = True, ''
			except (AssertionError, RuntimeError, ValueError) as e:
				ok, note = False, str(e).splitlines()[0][:300]
			try:
				m = {k: float(v) for k, v in measure(ckt).items()} if measure else {}
			except (RuntimeError, ValueError):
				pass
			rows.append(dict(design=stem, case=job[1][0], check=name, ok=ok, note=note, **m))
		for p in out.glob(tag + '_*'):
			p.unlink()  # 波形は 1 ケース 10 MB を超えるので残さない
		return rows

	with ThreadPoolExecutor(max_workers=os.cpu_count()) as ex:
		return [r for rows in ex.map(one, enumerate(cases)) for r in rows]


def pick(rows: list[dict[str, Any]], case: str, check: str) -> dict[str, Any]:  # ケース名とテスト名から 1 行を引く
	return next((r for r in rows if r['design'] == 'resonance80' and r['case'] == case and r['check'] == check), {})


def shift(rows: list[dict[str, Any]], case: str) -> float:  # 公称からのずれの大きさ。点灯中の入力・出力と、消灯時の電圧の最小のうち最大の比
	def key(c: str) -> list[float]:
		lit = pick(rows, c, 'light')
		return [lit.get('pin', 0.0), lit.get('pout', 0.0), min((r['v'] for r in rows if r['design'] == 'resonance80' and r['case'] == c and r['check'].startswith('startup') and 'v' in r), default=0.0)]

	return max(abs(a - b) / b for a, b in zip(key(case), key('公称')))


if __name__ == '__main__':
	main()
