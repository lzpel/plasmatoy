import importlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np


def main() -> None:
	root = Path(__file__).parent.parent
	sys.path[:0] = [str(root), str(root / 'test')]  # pytest と同じ読み込み方
	bench, ckt = importlib.import_module('bench'), importlib.import_module('design.resonance80')
	cases = [('点灯', dict(variance=0))] + [(f'消灯 {ce} pF しきい値 {v:+d}', dict(ce=ce * 1e-12, variance=v, thick=1.0)) for ce in (1, 3) for v in (1, 0, -1)]
	with ThreadPoolExecutor(max_workers=8) as ex:
		ref = ex.submit(bench.measure_resonance, ckt)  # テストと同じ測り方。内訳を出すために回路を開いても結果が変わらないことを確かめる
		rows = list(ex.map(lambda c: analyze(bench, ckt, c[0], **c[1]), cases))
		same = ref.result()
	lit, parts = rows[0], ckt.parts()
	named = {e for p in parts for g in p['loss'].values() for e in g}
	stray = sorted(k for k in lit['loss'] if k.startswith('RCN'))  # 基板の浮遊容量
	extra = sorted(set(lit['loss']) - named - set(stray) - {'RCAB'})
	total = sum(lit['loss'].values())
	eta = lit['pout'] / lit['pin']
	n = ckt.units()
	count = 18 + 7 + n * len(parts)  # 給電 18 点は board07 と同じ。分配は同期パッチ J202 を外して 7 点
	checks = [
		('テストと同じ結果', abs(lit['v'] / same['v'] - 1) < 0.01 and abs(lit['pin'] / same['pin'] - 1) < 0.01, f"内訳用 {lit['v']:.0f} Vrms {lit['pin']:.2f} W / テスト {same['v']:.0f} Vrms {same['pin']:.2f} W"),
		('点灯 1000 Vrms 以上', lit['v'] >= 1000, f"{lit['v']:.0f} Vrms"),
		('点灯 出力 20 W 超', lit['pout'] * n > bench.const_light_power(), f"{lit['pout'] * n:.1f} W ({n} 枚)"),
		('点灯 入力 60 W 以下', lit['pin'] * n <= 60, f"{lit['pin'] * n:.1f} W ({n} 枚)"),
		('点灯 効率 80% 以上', eta >= 0.80, f'{eta * 100:.1f}%'),
		('消灯 2000 Vrms 以上', all(r['v'] >= 2000 for r in rows[1:]), f"{min(r['v'] for r in rows[1:]):.0f}-{max(r['v'] for r in rows[1:]):.0f} Vrms"),
		('損失の積算が入力 - 出力に一致 (2% 以内)', abs(lit['pin'] - lit['pout'] - total) <= 0.02 * lit['pin'], f"積算 {total:.3f} W / 入力 - 出力 {lit['pin'] - lit['pout']:.3f} W"),
		('部品に割り当てのない損失要素なし', not extra, ' '.join(extra) or 'なし'),
		('全コンデンサに誘電正接', all(sum(lit['loss'][e] for e in p['loss']['di']) > 0 for p in parts if p['ref'][0] == 'C'), ' '.join(f"{p['ref']} {sum(lit['loss'][e] for e in p['loss']['di']) * 1e3:.1f} mW" for p in parts if p['ref'][0] == 'C')),
		('全磁性部品に交流抵抗と鉄損', all(sum(lit['loss'][e] for e in p['loss'][g]) > 0 for p in parts if p['ref'][0] in 'LT' for g in ('cu', 'ac', 'fe')), ' '.join(f"{p['ref']} ac {sum(lit['loss'][e] for e in p['loss']['ac']) * 1e3:.1f} fe {sum(lit['loss'][e] for e in p['loss']['fe']) * 1e3:.1f} mW" for p in parts if p['ref'][0] in 'LT')),
		('点灯中の電圧が公称耐圧の 2 倍以内', all(v <= 2 * rated for _, _, v, rated in lit['limits'] if rated), f"最大 {max(v / rated for _, _, v, rated in lit['limits'] if rated) * 100:.0f}%"),
		('面付け 109 点以下', count <= 109, f'{count} 点 (共振 {len(parts)} 点 x {n} + 給電 18 + 分配 7)'),
	]
	print('## 合否')
	for name, ok, note in checks:
		print(f"{'合格  ' if ok else '不合格'} {name}: {note}")
	print('\n## 点灯中の損失 [W] (1 枚)')
	print(f"入力 {lit['pin']:.3f}  出力 {lit['pout']:.3f}  損失 {lit['pin'] - lit['pout']:.3f}  周波数 {lit['f'] / 1e3:.1f} kHz")
	for p in parts:
		if p['loss']:
			print(f"{p['ref']:3} {p['value']:16} " + '  '.join(f"{g} {sum(lit['loss'][e] for e in es):.3f}" for g, es in p['loss'].items()))
	print(f"基板の浮遊容量 {sum(lit['loss'][e] for e in stray):.3f}  電源ケーブル {lit['loss']['RCAB']:.3f}")
	print('\n## 点灯中の電圧と公称耐圧')
	for ref_, what, v, rated in lit['limits']:
		print(f'{ref_:3} {what}: {v:.1f} V' + (f' / {rated:g} V = {v / rated * 100:.0f}%' if rated else ' (耐圧の記載なし。記録のみ)'))
	print('\n## 参考値 (合否に使わない)')
	print(f"T1 の磁束密度の振幅: 点灯 {lit['bpk'] * 1e3:.0f} mT、消灯の最大 {max(r['bpk'] for r in rows[1:]) * 1e3:.0f} mT")
	for ref_, i, top in lit['currents']:
		worst = max(c[1] for r in rows[1:] for c in r['currents'] if c[0] == ref_)
		print(f'{ref_:3} の電流の振幅: 点灯 {i:.3f} A (上限 {top:g} A の {i / top * 100:.0f}%)、消灯の最大 {worst:.3f} A')
	for r in rows[1:]:
		print(f"{r['case']}: {r['v']:.0f} Vrms (ピーク {r['peak']:.0f} V)、入力 {r['pin']:.1f} W、{r['f'] / 1e3:.1f} kHz")
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	(out / 'check.json').write_text(json.dumps(dict(checks=[dict(name=a, ok=bool(b), note=c) for a, b, c in checks], rows=rows), ensure_ascii=False, indent=1), encoding='utf-8')
	sys.exit(0 if all(ok for _, ok, _ in checks) else 1)


def analyze(bench: ModuleType, ckt: ModuleType, case: str, ce: float = 3e-12, variance: int = 0, thick: float = 1e-3) -> dict[str, Any]:  # test/bench.py の measure_resonance と同じ電源・浮遊容量・管をつなぎ、.subckt を開いて全要素の電圧と電流を記録する
	flat, sense = instrument(ckt.build(variance=variance))
	res = [(t[0], t[1], t[2], float(t[3])) for t in (l.split() for l in flat.splitlines()) if t[0][0] == 'R'] + [('RCAB', 'vin', 'n1', 0.05)]
	parts = ckt.parts()
	nodes = sorted(({'hv', 'pl', 'S1b', 'h0'} | {x for _, a, b, _ in res for x in (a, b)} | {x for _, a, b in sense for x in (a, b)} | {x for p in parts for _, a, b, _, _ in p['limits'] for x in (a, b)}) - {'0'})
	vcc, cg = bench.const_supply_voltage(), 8.854e-12 * 5 * 10e-4 / (2 * thick)
	text = f"""* check {case}
{flat}
VCOM com 0 0
VIN vin 0 PWL(0 0 0.3e-3 {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
CE hv 0 {ce}
CG hv pg {cg}
LPL pg pi 1e-6
VPL pi pl 0
BPL pl 0 V = 300.0 * tanh(i(VPL) / 0.0001)
.options method=gear reltol=2e-3
"""
	run_name = f'check_c{ce * 1e12:g}p_t{thick:g}_v{variance}'.replace('.', 'p').replace('-', 'm')
	d = bench.run(text, run_name, 50e-9, 4e-3, [f'v({x})' for x in nodes] + ['i(VIN)', 'i(VPL)'] + [f'i(VS_{x})' for x, _, _ in sense], ['v:' + x for x in nodes] + ['iin', 'ipl'] + ['i:' + x for x, _, _ in sense])
	d['v:0'] = np.zeros_like(d['time'])
	rows = []
	for w in bench.windows(d, 4e-3):
		hv = d['v:hv'][w]
		loss = {x: float(np.mean((d['v:' + a][w] - d['v:' + b][w]) ** 2) / r) for x, a, b, r in res}
		loss |= {x: float(np.mean((d['v:' + a][w] - d['v:' + b][w]) * d['i:' + x][w])) for x, a, b in sense}
		rows.append(dict(case=case, v=float(np.std(hv)), peak=float(np.max(hv)), pout=float(np.mean(d['v:pl'][w] * d['ipl'][w])), pin=-vcc * float(np.mean(d['iin'][w])), f=bench.frequency(d['time'][w], hv), loss=loss, w=w))
	m = min(rows, key=lambda r: r['v'])  # テストと同じく、終わりの 1/4 を前後に分けた低いほう
	w = m.pop('w')
	m['limits'] = [(p['ref'], what, float(np.sqrt(np.mean((d['v:' + a][w] - d['v:' + b][w]) ** 2)) if rms else np.max(np.abs(d['v:' + a][w] - d['v:' + b][w]))), rated) for p in parts for what, a, b, rated, rms in p['limits']]
	m['currents'] = [(p['ref'], float(np.max(np.abs(d['v:' + a][w] - d['v:' + b][w])) / r), p['current'][1]) for p in parts if 'current' in p for x, a, b, r in res if x == p['current'][0]]
	vl = d['v:S1b'][w] - d['v:h0'][w]
	flux = np.cumsum(vl - np.mean(vl)) * (d['time'][1] - d['time'][0])
	m['bpk'] = float(np.max(np.abs(flux - np.mean(flux))) / (119 * 58e-6))  # T1 二次 119T、Ae 58 mm2
	return m


def instrument(sub: str) -> tuple[str, list[tuple[str, str, str]]]:  # .subckt の枠を外し、ダイオード・FET・鉄損の電流源に 0 V の電圧源を直列に入れて電流を読めるようにする。返す組は (要素名、電圧を見る節 2 つ)
	lines, sense = [], []
	for t in (l.split() for l in sub.splitlines() if l.strip() and not l.lower().startswith(('.subckt', '.ends'))):
		x = t[0]
		if x[0] == 'M':
			lines += [f"{x} {x}_s {' '.join(t[2:])}", f'VS_{x} {t[1]} {x}_s 0']
			sense.append((x, t[1], t[3]))
		elif x[0] == 'D' or (x[0] == 'B' and re.search(r'\bI\s*=', ' '.join(t))):
			lines += [f"{x} {t[1]} {x}_s {' '.join(t[3:])}", f'VS_{x} {x}_s {t[2]} 0']
			sense.append((x, t[1], t[2]))
		else:
			lines.append(' '.join(t))
	return '\n'.join(lines), sense


if __name__ == '__main__':
	main()
