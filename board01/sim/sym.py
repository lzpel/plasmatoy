"""双方向の結合 (自分 - ef*前 - er*次) の確認。位相を 1 ms ごとに追って同期を判定する。"""
import math
import sys

import sim
import ring


def track(label, chans, ef, er, ce=None, t_en=None, tstop=10e-3, load=1.0, rl=None):
    p = dict(ring.B, LX=10e-6, RL=1500 ** 2 / load, TSTOP=tstop, TRAMP=0.3e-3)
    n = len(chans)
    inj = {}
    for i, x in enumerate(chans):
        srcs = []
        if n > 1 and ef:
            srcs.append((chans[i - 1], ef))
        if n > 2 and er:
            srcs.append((chans[(i + 1) % n], er))
        elif n == 2 and er:
            srcs = [(chans[i - 1], ef + er)] if False else srcs
        inj[x] = srcs
    links = [(x, x, 1) for x in chans]
    ce0 = dict(A=1.000, B=1.002, C=0.998)
    ce0.update(ce or {})
    d = sim.run(ring.netlist(p, chans, links, 'sym', ce=ce0, inj=inj, t_en=t_en or dict(B=0.4e-3, C=0.8e-3), rl=rl), 'sym')
    t = d['time']
    rows = []
    for t0 in [tstop - 3e-3, tstop - 2e-3, tstop - 1e-3]:
        i0 = next(i for i, v in enumerate(t) if v >= t0)
        i1 = next((i for i, v in enumerate(t) if v >= t0 + 1e-3), len(t))
        zc = sim.crossings(t[i0:i1], d['v(hva)'][i0:i1])
        f = (len(zc) - 1) / (zc[-1] - zc[0])
        j0 = next(i for i in range(i0, i1) if t[i] >= zc[0])
        j1 = next(i for i in range(i0, i1) if t[i] >= zc[-1])
        ref = sim.phasor(t[j0:j1], d['v(hva)'][j0:j1], f)
        ph, amp = [], []
        for x in chans:
            hv = d[f'v(hv{x.lower()})'][j0:j1]
            z = sim.phasor(t[j0:j1], hv, f) / ref
            ph.append(math.degrees(math.atan2(z.imag, z.real)) % 360)
            amp.append(sim.rms(hv))
        rows.append((f, ph, amp))
    drift = max(abs((a - b + 180) % 360 - 180) for a, b in zip(rows[-1][1], rows[0][1]))
    f, ph, amp = rows[-1]
    state = '同期' if drift < 1.0 else f'外れ (2 ms で {drift:.0f} deg 動く)'
    print(f"  {label:44s} {state:22s} f={f/1e3:6.1f} kHz  位相 " + ' / '.join(f"{v:5.1f}" for v in ph)
          + '   HV ' + ' / '.join(f"{v:4.0f}" for v in amp))


if __name__ == '__main__':
    ABC = ['A', 'B', 'C']
    mis = (('ばらつき ±0.04%', {}), ('B -1% C +1%', dict(B=1.05, C=0.95)), ('B -2% C +2%', dict(B=1.10, C=0.90)),
           ('B -3.6% C +4.1%', dict(B=1.2, C=0.8)))
    for name, ef, er in (('片方向 0.5', 0.5, 0.0), ('双方向 0.5/0.5', 0.5, 0.5), ('双方向 0.5/0.3', 0.5, 0.3),
                         ('双方向 0.25/0.25', 0.25, 0.25), ('双方向 1.0/1.0', 1.0, 1.0)):
        print(name)
        for mname, ce in mis:
            track(mname, ABC, ef, er, ce=ce)
    print('二つだけ動かす (C は部品なし相当)')
    track('A,B 双方向 0.5', ['A', 'B'], 0.5, 0.0, ce={})
    track('A,B 双方向 0.5, B -2%', ['A', 'B'], 0.5, 0.0, ce=dict(B=1.10))
