import os
import shutil
import subprocess
from pathlib import Path
from types import ModuleType

import numpy as np


class SimulationError(RuntimeError):
	pass


def supply_voltage() -> float:
	return 20.0  # 給電基板が 20 V にそろえる前提


def name(ckt: ModuleType) -> str:
	return ckt.__name__.rpartition('.')[2]  # .subckt の名前はファイル名と同じにする約束


def subckt_line(builded: str) -> str:
	return next((l.strip() for l in builded.splitlines() if l.lower().startswith('.subckt')), '')


def control(run_name: str, tstep: float, tstop: float, vectors: list[str]) -> str:
	v = ' '.join(vectors)
	return f""".control
set wr_singlescale
set wr_vecnames
tran {tstep} {tstop} 0 {tstep}
linearize {v}
wrdata {run_name}.dat {v}
.endc"""


def run(text: str, run_name: str, keys: list[str]) -> dict[str, np.ndarray]:
	ngspice = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or shutil.which('ngspice') or 'ngspice'
	out = Path(__file__).parent / 'out'
	out.mkdir(exist_ok=True)
	cir, dat = out / (run_name + '.cir'), out / (run_name + '.dat')
	dat.unlink(missing_ok=True)  # 前回の結果を読まないため
	cir.write_text(text, encoding='utf-8', newline='\n')
	r = subprocess.run([ngspice, '-b', cir.name], cwd=out, capture_output=True, text=True, errors='replace')
	if not dat.exists() or 'aborted' in r.stdout + r.stderr:  # 途中で止まっても linearize が 0 で埋めた結果を書くので、ログでも確かめる
		raise SimulationError(f'{run_name}: ngspice が最後まで解析できなかった ({cir})\n{r.stdout[-1500:]}{r.stderr[-1500:]}')
	return dict(zip(['time'] + keys, np.loadtxt(dat, skiprows=1).T))


def windows(d: dict[str, np.ndarray], tstop: float, start: float = 0.75, parts: int = 2) -> list[slice]:
	t = d['time']
	if t[-1] < 0.98 * tstop:
		raise SimulationError(f'解析が途中で止まった ({t[-1] * 1e3:.2f} / {tstop * 1e3:.2f} ms)')
	edges = np.linspace(int(len(t) * start), len(t), parts + 1).astype(int)
	return [slice(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:])]


def ac_rms(x: np.ndarray) -> float:
	return float(np.std(x))  # 直流ぶんを除いた実効値


def frequency(t: np.ndarray, x: np.ndarray) -> float:
	x = x - np.mean(x)
	i = np.nonzero((x[:-1] < 0) & (x[1:] >= 0))[0]
	if len(i) < 3:
		return 0.0  # 発振していない
	zc = t[i] - x[i] * (t[i + 1] - t[i]) / (x[i + 1] - x[i])
	return float((len(zc) - 1) / (zc[-1] - zc[0]))
