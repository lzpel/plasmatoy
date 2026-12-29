import math


def esr(c: float, tand: float, f: float) -> float:  # 直列等価抵抗。流れる電流で損失が決まるコンデンサ (共振・入力・結合) に使う
	return tand / (2 * math.pi * f * c)


def rpar(c: float, tand: float, f: float) -> float:  # 並列等価抵抗。かかる電圧で損失が決まる容量 (巻線容量・浮遊容量) に使う
	return 1 / (2 * math.pi * f * c * tand)


def cap(name: str, a: str, b: str, c: float, tand: float, f: float) -> list[str]:  # 容量 {name} と誘電正接ぶんの直列抵抗 R{name} を a から b へ並べる
	return [f'{name} {a} {name}x {c:.6g}', f'R{name} {name}x {b} {esr(c, tand, f):.6g}']


def skin_depth(f: float, temp: float) -> float:  # 銅の表皮深さ [m]
	rho = 1.724e-8 * (1 + 0.00393 * (temp - 20))
	return math.sqrt(rho / (math.pi * f * 4e-7 * math.pi))


def dowell(d: float, pitch: float, layers: float, f: float, temp: float) -> float:  # 丸線を layers 層に巻いた巻線の Rac/Rdc。d は銅の直径、pitch は隣の線との間隔
	delta = (math.pi / 4) ** 0.75 * d * math.sqrt(d / pitch) / skin_depth(f, temp)
	g1 = (math.sinh(2 * delta) + math.sin(2 * delta)) / (math.cosh(2 * delta) - math.cos(2 * delta))
	g2 = (math.sinh(delta) - math.sin(delta)) / (math.cosh(delta) + math.cos(delta))
	return delta * (g1 + 2 * (layers**2 - 1) / 3 * g2)


def ladder(rdc: float, f1: float, r1: float, f2: float, r2: float) -> tuple[float, float]:  # Rdc + (Lx // Rx) の交流抵抗が f1 で r1、f2 で r2 になる Lx と Rx
	a, b, r = r1 - rdc, r2 - rdc, (f2 / f1) ** 2
	rx = a * b * (r - 1) / (r * a - b)
	lx = math.sqrt(a * rx * rx / (rx - a)) / (2 * math.pi * f1)
	return lx, rx


def winding(name: str, a: str, b: str, l: float, rdc: float, lx: float, rx: float) -> list[str]:  # 直流抵抗、近接効果のはしご、巻線インダクタンス L{name} を a から b へ直列に並べる
	return [f'R{name} {a} {name}a {rdc:.6g}', f'L{name}X {name}a {name}b {lx:.6g}', f'R{name}X {name}a {name}b {rx:.6g}', f'L{name} {name}b {b} {l - lx:.6g}']


def steinmetz(temp: int) -> tuple[float, float, float]:  # TDK PC40 の鉄損 Pv = k f^x B^y [kW/m3] (f は kHz、B は mT)。データシートの表 200-700 kHz、50-150 mT への当てはめ
	return {23: (4.71e-7, 1.67, 2.49), 40: (1.46e-7, 1.80, 2.55), 60: (7.09e-8, 1.92, 2.52), 100: (2.11e-8, 2.18, 2.44)}[temp]


def core_loss(f: float, b: float, ve: float, temp: int) -> float:  # 正弦波の鉄損 [W]。f [Hz]、b は磁束密度の振幅 [T]、ve はコアの体積 [m3]
	k, x, y = steinmetz(temp)
	return 1e3 * k * (f / 1e3) ** x * (b * 1e3) ** y * ve


def core_branch(name: str, a: str, b: str, f0: float, n_ae: float, ve: float, temp: int, scale: float = 1.0) -> str:  # 巻線に並列の非線形コンダクタンス。f0 の正弦波で scale x core_loss に一致し、振幅には B^y で効く。n_ae は巻数 x 断面積 [m2]。scale は PC40 に対する材質の倍率
	y = steinmetz(temp)[2]
	v0 = 2 * math.pi * f0 * n_ae * 0.1  # 0.1 T になる電圧の振幅
	mean = math.gamma((y + 1) / 2) / (math.sqrt(math.pi) * math.gamma(y / 2 + 1))  # |sin|^y の 1 周期平均
	r0 = mean * v0 * v0 / (scale * core_loss(f0, 0.1, ve, temp))
	return f'B{name} {a} {b} I = v({a},{b}) / {r0:.6g} * ((abs(v({a},{b})) + 1e-3) / {v0:.6g}) ** {y - 2:.4g}'


def drum(name: str, a: str, b: str, l: float, rdc: float, turns: float, d: float, width: float, post: float, f0: float, temp: int, scale: float, srf: float, tand: float) -> list[str]:  # ドラムコアに丸線を重ね巻きしたインダクタ。直流抵抗、Dowell の近接効果、自己共振から出した巻線容量とその誘電損、芯の鉄損を入れる。d は銅の直径、width は巻き幅、post は芯の直径 [m]
	pitch = d * 1.13  # エナメルの厚みを含む線の間隔 (2UEW の仕上がり外径の目安)
	layers = max(1.0, turns * pitch / width)
	lx, rx = ladder(rdc, f0, rdc * dowell(d, pitch, layers, f0, temp), 2 * f0, rdc * dowell(d, pitch, layers, 2 * f0, temp))
	area = math.pi * post * post / 4
	c = 1 / ((2 * math.pi * srf) ** 2 * l)
	return [*winding(name, a, b, l, rdc, lx, rx), f'C{name} {a} {b} {c:.6g}', f'RC{name} {a} {b} {rpar(c, tand, f0):.6g}', core_branch(name, f'{name}b', b, f0, turns * area, area * width, temp, scale)]  # 磁束が最も濃い芯の柱 (断面積 x 巻き幅) を鉄損の体積にとる
