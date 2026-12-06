"""リング接続 (A の検出 → B の駆動 → C → A) の確認。sim.py と同じ部品値・同じ仮定。

使い方:
    python board01/sim/ring.py          # リング接続 (前段の検出信号だけで駆動)
    python board01/sim/ring.py weak     # 弱い結合 (自分に帰還 + 前段を少し混ぜる)

リンクの符号: +1 は自分に戻したとき正帰還になる向き、-1 はその反転。
"""
import math
import sys

import sim

B = sim.BASE


def channel(p, x, ce_scale=1.0, rl=None, inj=None, t_en=0.0):
    ls = p['LP'] * p['N'] ** 2
    rl = p['RL'] if rl is None else rl
    # inj = (相手, eps): 比較器の入力に、相手の検出信号を反転して eps 倍だけ混ぜる
    if inj and isinstance(inj[0], str):
        inj = [inj]
    sm = f"v(slo{x})" + ''.join(f" - {e}*v(slo{src})" for src, e in (inj or []))
    return f"""
VEN{x} en{x} 0 PWL(0 0 {t_en} 0 {t_en + 1e-6} 1)
BSM{x} sm{x} 0 V = {sm}
BA{x} oai{x} 0 V = v(vcc)*v(en{x})*(0.5 + 0.5*tanh(30*(v(drv{x}) - v(v33)/2)))
BB{x} obi{x} 0 V = v(vcc)*v(en{x})*(0.5 - 0.5*tanh(30*(v(drv{x}) - v(v33)/2)))
RA{x} oai{x} oa{x} {p['RON']}
RB{x} obi{x} ob{x} {p['RON']}
CB{x} oa{x} pa{x} {p['CB']}
LX{x} pa{x} pb{x} {p['LX']}
RP{x} pb{x} pc{x} {p['RP']}
LP{x} pc{x} ob{x} {p['LP']}
LS{x} hvi{x} slo{x} {ls}
KT{x} LP{x} LS{x} {p['K']}
RS{x} hvi{x} hv{x} {p['RS']}
CW{x} hv{x} slo{x} {p['CW']}
R1{x} slo{x} 0 {p['R1']}
DZ1{x} slo{x} zm{x} DTVS
DZ2{x} 0 zm{x} DTVS
RL{x} hv{x} 0 {rl}
CE{x} hv{x} 0 {p['CE'] * ce_scale}
RSE{x} sm{x} fa{x} 10k
CC{x} fa{x} fb{x} 1n
RFB{x} fb{x} q{x} 1meg
CFB{x} fb{x} 0 5p
D1{x} fb{x} v33 DSIG
D2{x} 0 fb{x} DSIG
BINV{x} q{x} 0 V = v(v33)*(0.5 - 0.5*tanh({p['GAIN']}*(v(fb{x}) - v(v33)/2)))
"""


def link(p, src, dst, sign, extra=0.0):
    td = p['TPD'] + extra
    return f"""
RT1{dst} q{src} ta{dst} 50
T{dst} ta{dst} 0 tb{dst} 0 Z0=50 TD={td}
RT2{dst} tb{dst} 0 50
BDRV{dst} drv{dst} 0 V = v(v33)*(0.5 + 0.5*{sign}*tanh(60*(2*v(tb{dst}) - v(v33)/2)))
"""


def netlist(p, chans, links, name, ce=None, cm=0.0, rl=None, inj=None, t_en=None):
    ce = ce or {}
    rl = rl or {}
    inj = inj or {}
    t_en = t_en or {}
    body = ''.join(channel(p, x, ce.get(x, 1.0), rl.get(x), inj.get(x), t_en.get(x, 0.0)) for x in chans)
    body += ''.join(link(p, *l) for l in links)
    if cm:
        for a, b in zip(chans, chans[1:] + chans[:1]):
            if a != b:
                body += f"CM{a}{b} hv{a} hv{b} {cm}\n"
    vec = ' '.join(f"v(hv{x}) v(oa{x}) v(ob{x}) i(LP{x})" for x in chans)
    return f"""* {name}
VCC vcc 0 PWL(0 0 {p['TRAMP']} {p['VCC']})
B33 v33 0 V = min(3.3, v(vcc))
.model DTVS D(BV=6.4 IBV=1m RS=1 CJO=100p)
.model DSIG D(IS=1n N=1.0 RS=20)
{body}
.options method=gear
.control
set wr_singlescale
set wr_vecnames
tran {p['TSTEP']} {p['TSTOP']} 0 {p['TSTEP']}
linearize {vec}
wrdata {name}.dat {vec}
.endc
.end
"""


def measure(d, chans, p):
    t = d['time']
    i0 = int(len(t) * 0.8)
    ref = chans[0].lower()
    zc = sim.crossings(t[i0:], d[f'v(hv{ref})'][i0:])
    if len(zc) < 4:
        return None
    f = (len(zc) - 1) / (zc[-1] - zc[0])
    j0 = next(i for i in range(i0, len(t)) if t[i] >= zc[0])
    j1 = next(i for i in range(i0, len(t)) if t[i] >= zc[-1])
    ts = t[j0:j1]
    out = dict(f=f, ch={})
    href = sim.phasor(ts, d[f'v(hv{ref})'][j0:j1], f)
    for x in chans:
        k = x.lower()
        hv = d[f'v(hv{k})'][j0:j1]
        ip = d[f'i(lp{k})'][j0:j1]
        br = [a - b for a, b in zip(d[f'v(oa{k})'][j0:j1], d[f'v(ob{k})'][j0:j1])]
        ph = sim.phasor(ts, hv, f) / href
        tank = sim.phasor(ts, hv, f) / sim.phasor(ts, br, f)
        zx = sim.crossings(ts, hv)
        out['ch'][x] = dict(
            fx=(len(zx) - 1) / (zx[-1] - zx[0]) if len(zx) > 3 else 0.0,
            v=sim.rms(hv), i=sim.rms(ip),
            ph=math.degrees(math.atan2(ph.imag, ph.real)) % 360,
            tank=math.degrees(math.atan2(tank.imag, tank.real)),
            pin=sum(v * i for v, i in zip(br, ip)) / len(ts) + 2 * p['RON'] * sim.rms(ip) ** 2)
    return out


def show(label, m):
    if m is None:
        print(f"  {label}: 発振せず")
        return
    print(f"  {label}: f = {m['f']/1e3:.1f} kHz, 入力合計 {sum(c['pin'] for c in m['ch'].values()):.1f} W")
    for x, c in m['ch'].items():
        print(f"      {x}: {c['fx']/1e3:6.1f} kHz  HV {c['v']:5.0f} Vrms  位相 {c['ph']:6.1f} deg  一次 {c['i']:4.2f} A  入力 {c['pin']:5.2f} W")


def case(label, chans, links, **kw):
    load = kw.pop('load', 1.0)
    p = dict(B, LX=10e-6, RL=1500 ** 2 / load, TSTOP=kw.pop('tstop', 3e-3), TRAMP=0.3e-3)
    # 対称な初期状態に留まらないよう、容量にわずかな差を付ける
    ce = dict(dict(A=1.000, B=1.002, C=0.998), **kw.pop('ce', {}))
    d = sim.run(netlist(p, chans, links, 'ring', ce=ce, **kw), 'ring')
    show(label, measure(d, chans, p))


def main():
    T6 = 1 / 135e3 / 6
    ring = lambda s, extra=0.0: [('A', 'B', s, extra), ('B', 'C', s, extra), ('C', 'A', s, extra)]
    print('負荷は各チャンネル 1 W 相当 (1500 Vrms で 1 W)、一次に 10 uH、リミッタなし')
    case('1 単独 (A->A)', ['A'], [('A', 'A', 1)])
    case('2 三つのリング、反転なし', ['A', 'B', 'C'], ring(1))
    case('3 三つのリング、各リンク反転', ['A', 'B', 'C'], ring(-1))
    case('4 同上 + 各リンクに 1/6 周期の遅延', ['A', 'B', 'C'], ring(-1, T6))
    case('5 二つ (A<->B)、各リンク反転', ['A', 'B'], [('A', 'B', -1), ('B', 'A', -1)])
    case('6 二つ (A<->B)、反転なし', ['A', 'B'], [('A', 'B', 1), ('B', 'A', 1)])
    print()
    print('ばらつき: 電極容量を B +20%, C -20% (共振点で約 -3.6% / +4.1%)')
    case('7 三つのリング、各リンク反転', ['A', 'B', 'C'], ring(-1), ce=dict(B=1.2, C=0.8))
    case('8 同上 + 1/6 周期の遅延', ['A', 'B', 'C'], ring(-1, T6), ce=dict(B=1.2, C=0.8))
    print()
    print('負荷を 3 W 相当に')
    case('9 三つのリング、各リンク反転', ['A', 'B', 'C'], ring(-1), load=3.0)
    case('10 同上 + 1/6 周期の遅延', ['A', 'B', 'C'], ring(-1, T6), load=3.0)
    print()
    print('電極どうしの容量結合 2 pF を追加')
    case('11 三つのリング、各リンク反転 + 1/6 周期', ['A', 'B', 'C'], ring(-1, T6), cm=2e-12)
    print()
    print('B だけ負荷が重い (A, C は 1 W、B は 3 W 相当)')
    case('12 三つのリング、各リンク反転 + 1/6 周期', ['A', 'B', 'C'], ring(-1, T6), rl=dict(B=1500 ** 2 / 3.0))


def weak():
    """各チャンネルは自分に帰還し、前のチャンネルの検出信号を反転して少しだけ混ぜる。"""
    self3 = [('A', 'A', 1), ('B', 'B', 1), ('C', 'C', 1)]
    order = dict(B=0.4e-3, C=0.8e-3)       # 立ち上げ順 A, B, C
    print('弱い結合: 自分への帰還 + 前のチャンネル (反転) を eps 倍。負荷 1 W 相当')
    for mis, ce in (('ばらつきなし', {}), ('共振点 -1% / +1% (容量 B +5%, C -5%)', dict(B=1.05, C=0.95)),
                    ('共振点 -3.6% / +4.1% (容量 B +20%, C -20%)', dict(B=1.2, C=0.8))):
        print(' ' + mis)
        for eps in (0.03, 0.06, 0.2, 0.5):
            inj = dict(A=('C', eps), B=('A', eps), C=('B', eps))
            case(f'eps = {eps}', ['A', 'B', 'C'], self3, ce=ce, inj=inj, t_en=order, tstop=8e-3)
    print(' 立ち上げ順を A, C, B に変える (ばらつきなし, eps = 0.2)')
    inj = dict(A=('C', 0.2), B=('A', 0.2), C=('B', 0.2))
    case('eps = 0.2', ['A', 'B', 'C'], self3, inj=inj, t_en=dict(C=0.4e-3, B=0.8e-3), tstop=8e-3)


if __name__ == '__main__':
    weak() if sys.argv[1:] == ['weak'] else main()
