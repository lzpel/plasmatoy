import importlib
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

import numpy as np


def main() -> None:
	root = Path(__file__).parent.parent
	sys.path[:0] = [str(root), str(root / 'test')]  # pytest と同じ読み込み方にする
	res, bench = importlib.import_module('design.resonance80'), importlib.import_module('bench')
	conds = [('点灯', 3e-12, 1e-3, 0)] + [(f'消灯 {ce} pF {v:+d}', ce * 1e-12, 1.0, v) for ce in (1, 3) for v in (1, 0, -1)]  # test_resonance.py と同じ 7 条件
	with ThreadPoolExecutor(len(conds)) as ex:
		rows = list(ex.map(lambda c: solve(res, bench.const_supply_voltage(), *c), [(i, *c) for i, c in enumerate(conds)]))
	bad = structure(res.build()) + [f"{r['case']}: {m}" for r in rows for m in judge(r, res.units())]
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	(out / 'check.json').write_text(json.dumps(dict(rows=rows, bad=bad), ensure_ascii=False, indent=1), encoding='utf-8')
	for r in rows:
		print(f"{r['case']}: {r['v']:.0f} Vrms {r['f'] / 1e3:.0f} kHz 出力 {r['pout']:.2f} W 入力 {r['pin']:.2f} W / B {r['b']:.3f} T / 高圧インダクタ {r['i_ind']:.3f} A / L301 {r['i_ls']:.1f} A / FET {r['i_fet']:.2f} Arms {r['loss'].get('FET', 0):.2f} W / 高圧 {r['hv_peak']:.0f} V")
	lit = rows[0]
	print(f"点灯 {res.units()} 枚: 出力 {lit['pout'] * res.units():.2f} W、入力 {lit['pin'] * res.units():.2f} W、効率 {lit['pout'] / lit['pin'] * 100:.2f}%、損失の積算と入出力差のずれ {lit['closure']:+.3f} W")
	print('点灯中の損失 [W]: ' + '、'.join(f'{k} {v:.3f}' for k, v in sorted(lit['loss'].items(), key=lambda kv: -kv[1])))
	print('点灯中の電圧 (尖頭 / 公称耐圧): ' + '、'.join(f'{k} {v:.0f} / {n:.0f} V' for k, (v, n) in lit['stress'].items()))
	for m in bad:
		print('FAIL ' + m)
	print('合格' if not bad else f'{len(bad)} 件不合格')
	sys.exit(1 if bad else 0)


def solve(res: ModuleType, vcc: float, i: int, case: str, ce: float, thick: float, variance: int) -> dict:  # test/bench.py の measure_resonance と同じ回路を、素子ごとの損失と内部の電圧電流が読める形で解く
	p = dict((k, v.default) for k, v in inspect.signature(res.build).parameters.items())
	flat, sense = instrument(res.build(variance=variance))
	rs = [(t[0], t[1], t[2], float(t[3])) for t in (l.split() for l in flat.splitlines()) if t[0][0] in 'rR']
	nodes = sorted({'vp', 'hv', 'pl', 'S1b', 'h0', 'h1', 't0', 'x', 'xs', 'hx', 'hs', 'dvx', 'xi', 'sw'} | {n for _, a, b, _ in rs for n in (a, b)} | {n for _, a, b in sense for n in (a, b)} - {'0'})
	vecs = [f'v({n})' for n in nodes] + ['i(VIN)', 'i(VPL)'] + [f'i(VS_{n})' for n, _, _ in sense]
	tag = f'check{i}'
	text = f"""* check
{flat}
Vcom com 0 0
VIN vin 0 PWL(0 0 0.3e-3 {vcc})
RCAB vin n1 0.05
LCAB n1 vp 200n
CE hv 0 {ce}
CG hv pg {8.854e-12 * 5 * 10e-4 / (2 * thick)}
LPL pg pi 1e-6
VPL pi pl 0
BPL pl 0 V = 300 * tanh(i(VPL) / 1e-4)
.options method=gear reltol=2e-3
.control
set wr_singlescale
set wr_vecnames
tran 50e-9 4e-3 0 50e-9
linearize {' '.join(vecs)}
wrdata {tag}.dat {' '.join(vecs)}
.endc
.end
"""
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	(out / f'{tag}.dat').unlink(missing_ok=True)
	(out / f'{tag}.cir').write_text(text, encoding='utf-8', newline='\n')
	r = subprocess.run([os.environ.get('NGSPICE') or shutil.which('ngspice-con') or shutil.which('ngspice') or 'ngspice', '-b', f'{tag}.cir'], cwd=out, capture_output=True, text=True, errors='replace')
	if not (out / f'{tag}.dat').exists() or 'aborted' in r.stdout + r.stderr:
		raise RuntimeError(f'{case}: ngspice が最後まで解析できなかった\n{r.stdout[-800:]}{r.stderr[-800:]}')
	d = dict(zip(['time'] + [f'v:{n}' for n in nodes] + ['iin', 'ipl'] + [f'i:{n}' for n, _, _ in sense], np.loadtxt(out / f'{tag}.dat', skiprows=1).T))
	(out / f'{tag}.dat').unlink()
	n = len(d['time'])
	dt = d['time'][1] - d['time'][0]
	v = lambda a, b: (d['v:' + a] if a not in ('0', 'com') else 0) - (d['v:' + b] if b not in ('0', 'com') else 0)
	w = slice(int(n * 0.75), n)  # 終わりの 1/4
	halves = [slice(int(n * 0.75), int(n * 0.875)), slice(int(n * 0.875), n)]
	h = min(halves, key=lambda s: float(np.std(d['v:hv'][s])))  # bench と同じく低いほうの半分
	loss = {}
	for name, a, b, val in rs:
		loss[group(name)] = loss.get(group(name), 0) + float(np.mean(v(a, b)[w] ** 2)) / val
	for name, a, b in sense:
		loss[group(name)] = loss.get(group(name), 0) + float(np.mean(v(a, b)[w] * d['i:' + name][w]))
	pout, pin = float(np.mean(d['v:pl'][h] * d['ipl'][h])), -vcc * float(np.mean(d['iin'][h]))
	pw = -vcc * float(np.mean(d['iin'][w])) - float(np.mean(d['v:pl'][w] * d['ipl'][w]))
	hv = d['v:hv'][h]
	up = np.where((hv[:-1] < 0) & (hv[1:] >= 0))[0]
	i_fet = max(float(np.sqrt(np.mean(d['i:' + m][w] ** 2))) for m in ('M1', 'M2'))
	stress = {'C305-C306': (peak(v('x', 'xs')[w]), 50), 'C301-C302': (peak(v('vp', 'xi')[w]), 50), 'C314-C316 各': (peak(v('hv', 'hx')[w]) / 3, 2000), 'C317': (peak(v('hs', 'dvx')[w]), 50), 'Q301': (peak(v('vp', 'sw')[w]), 30), 'Q302': (peak(d['v:sw'][w]), 30), 'T1 二次': (peak(v('h0', 't0')[w]), 1000), 'L303 1 個': (peak(v('h0', 'h1')[w]), 0)}
	return dict(
		case=case, lit=thick < 1, v=float(np.std(hv)), f=float((len(up) - 1) / (d['time'][h][up[-1]] - d['time'][h][up[0]])) if len(up) > 1 else 0.0, pout=pout, pin=pin,
		loss={k: round(x, 4) for k, x in loss.items()}, closure=round(pw - sum(loss.values()), 4),
		b=peak(np.cumsum(v('S1b', 'h0')) * dt / (119 * p['ae'])),  # 励磁枝の電圧の積分 = 磁束。起動からの全区間の最大
		i_ind=peak(v('h0', 'H1a') / p['rind']), i_ls=peak(v('sw', 'LSa') / p['rls']), i_ls_rms=float(np.sqrt(np.mean((v('sw', 'LSa')[w] / p['rls']) ** 2))), i_fet=i_fet,
		hv_peak=peak(d['v:hv']), stress={k: (round(a, 1), b) for k, (a, b) in stress.items()},
	)


def peak(x: np.ndarray) -> float:
	return float(np.max(np.abs(x)))


def instrument(body: str) -> tuple[str, list[tuple[str, str, str]]]:  # サブサーキットの中身を取り出し、D・M・電流源 B に 0 V の電流計を直列に入れる。損失を素子ごとに v x i で数えるため
	lines, sense = [], []
	for l in body.splitlines():
		t = l.split()
		if not t or t[0].lower() in ('.subckt', '.ends'):
			continue
		n = t[0]
		if n[0] in 'dD' or (n[0] in 'bB' and re.search(r'\bI\s*=', l)):
			lines += [f'{n} {t[1]} {n}_s {" ".join(t[3:])}', f'VS_{n} {n}_s {t[2]} 0']
			sense.append((n, t[1], t[2]))
		elif n[0] in 'mM':
			lines += [f'{n} {n}_s {" ".join(t[2:])}', f'VS_{n} {t[1]} {n}_s 0']
			sense.append((n, t[1], t[3]))
		else:
			lines.append(l)
	return '\n'.join(lines), sense


def group(name: str) -> str:  # 素子名から損失の分類
	n = name.upper()
	if re.fullmatch(r'RH\d+X?', n): return '高圧インダクタ'
	if n in ('RS1', 'RS1X', 'RP1', 'RP1X'): return 'T1 巻線 (交流抵抗込み)'
	if n == 'BCL1': return 'T1 鉄損'
	if n in ('RCW1', 'RCPS1') or re.fullmatch(r'RCN\d+', n): return '巻線容量・浮遊容量の誘電損'
	if n in ('RLS', 'RLSX'): return 'L301'
	if n in ('M1', 'M2'): return 'FET'
	if n in ('BBI', 'BBO'): return '5 V 降圧電源'
	if n.startswith('RC') and not n.startswith('R_'): return 'コンデンサの誘電損'
	return '検出・比較器・ゲート駆動'


def judge(r: dict, units: int) -> list[str]:  # 合否。点灯中は resonance70 超えと耐圧 2 倍以内、全条件で飽和しないこと
	bad = []
	if r['lit']:
		eta = r['pout'] / r['pin']
		bad += [f"点灯電圧 {r['v']:.0f} Vrms < 1000"] * (r['v'] < 1000) + [f"出力 {r['pout'] * units:.2f} W <= 38.81"] * (r['pout'] * units <= 38.81) + [f'効率 {eta * 100:.2f}% <= 83.45'] * (eta <= 0.8345) + [f"入力 {r['pin'] * units:.1f} W > 60"] * (r['pin'] * units > 60)
		bad += [f'{k} {a:.0f} V が公称 {b:.0f} V の 2 倍超' for k, (a, b) in r['stress'].items() if b and a > 2 * b]
		bad += [f"損失の積算が入出力差と {r['closure']:+.2f} W ずれる"] * (abs(r['closure']) > 0.03 * r['pin'])
	else:
		bad += [f"消灯電圧 {r['v']:.0f} Vrms < 2000"] * (r['v'] < 2000)
	bad += [f"T1 磁束密度 {r['b']:.3f} T >= 0.3"] * (r['b'] >= 0.3) + [f"高圧インダクタ電流 {r['i_ind']:.3f} A > 定格 0.34"] * (r['i_ind'] > 0.34) + [f"L301 電流 {r['i_ls']:.1f} A > 飽和 18"] * (r['i_ls'] > 18)
	return bad


def structure(net: str) -> list[str]:  # 損失の入れ漏れ。R_ / C_ は IC 内部のモデル、CH は Q の実測値に損失が入っている自己容量
	t = [l.split() for l in net.splitlines() if l and l[0] not in '.*']
	names = {x[0].upper() for x in t}
	bad = [f'{x[0]}: 誘電正接の抵抗がない' for x in t if x[0][0] in 'cC' and not x[0].upper().startswith('C_') and not re.fullmatch(r'CH\d+', x[0].upper()) and 'R' + x[0].upper() not in names]
	bad += [f'{x[0]}: 交流抵抗のはしごがない' for x in t if x[0][0] in 'lL' and not x[0].upper().endswith('X') and not {x[0].upper() + 'X', 'R' + x[0].upper()[1:] + 'X'} <= names]
	return bad + ['T1 の鉄損枝がない'] * ('BCL1' not in names)


if __name__ == '__main__':
	main()
