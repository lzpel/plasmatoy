"""board01 の回路図どおりの 3 チャンネルを ngspice で確かめる。

使い方:
    python board01/sim/board.py

sim.py / ring.py との違い (回路図に合わせた点):
    - トランスは XRSUTFEE16-H1 (一次 12 回, 二次 1350 回)。sim.py / ring.py は前の FL2810-1L のまま
    - 比較器は LM393 相当 (オフセット数 mV, ヒステリシスなし, オープンコレクタを 3.3 V へ 2.2k でプルアップ)
      遅延は入力の大きさで変わる: 5 mV で 1.3 us, 大振幅で 0.3 us になる簡易モデル
    - ドライバは DRV8838 相当 (PH = 比較器出力, EN = RUN, 遅延 160 ns, オン抵抗 上下合計 0.28 ohm)
      EN = 0 で両出力 Low (ブレーキ)
    - 検出信号は 2.2k + 10n + 2.2k で 1.65 V に持ち上げて比較器へ
    - 前のチャンネルの検出信号を 22k + 22k / 47k で比較器の反転入力へ (eps = 約 0.5)
    - リミッタは SENSE のピーク (1N5819WS + 1n + 4.7k/4.7k で半分) と共通の VLIM を比べ、超えたら EN を落とす
    - 起動は VLIM が立ち上がって EN が入る瞬間のエッジに頼る (Pico なし)。
      ピーク検波の出力を 100k で 0.3 V に持ち上げ、入力バイアスが落ち着くまで EN を入れない
部品値の仮定 (k, CW, CE, 負荷) は sim.py と同じ。SENSE の TVS は P6SMB6.8CA の 0 V での容量 (約 2.2 nF)。
"""
import math
import sys

import sim

P0 = dict(sim.BASE, LP=36e-6, RP=0.2, N=1350 / 12, RS=505.0,
          LX=10e-6, RON=0.14, R1=330.0, CTVS=2.2e-9, TPD=160e-9,
          VLIM=0.70, TAU_LIM=1e-3, TSTOP=8e-3, TRAMP=0.3e-3, EPS_R=22e3)


def lm393(name, pos, neg, vos, out):
    """内部ノード x が -1..1 を動く時間で遅延を表す。出力は 3.3 V 系の矩形波。"""
    return f"""B{name} 0 x{name} I = 1u*(3.3*tanh((v({pos}) - v({neg}) + {vos})/0.021) - 50*(max(v(x{name}) - 1, 0) + min(v(x{name}) + 1, 0)))
CX{name} x{name} 0 1p
BO{name} {out} 0 V = v(v33)*(0.5 + 0.5*tanh(20*v(x{name})))"""


def channel(p, x, prev=None, ce=1.0, rl=None, vos=0.0, vlim=None, nxt=None):
    ls = p['LP'] * p['N'] ** 2
    rl = p['RL'] if rl is None else rl
    vlim = p['VLIM'] if vlim is None else vlim
    s = f"""
* ---- channel {x}: driver
BTD{x} qb{x} 0 V = v(q{x})
RT1{x} qb{x} ta{x} 50
T{x} ta{x} 0 tb{x} 0 Z0=50 TD={p['TPD']}
RT2{x} tb{x} 0 50
BPH{x} ph{x} 0 V = 0.5 + 0.5*tanh(20*(2*v(tb{x}) - 1.65))
BEN{x} enl{x} 0 V = 0.5 + 0.5*tanh(20*(v(run{x}) - 1.65))
BA{x} oai{x} 0 V = v(vcc)*v(enl{x})*(0.5 - {p['POL']}*(v(ph{x}) - 0.5))
BB{x} obi{x} 0 V = v(vcc)*v(enl{x})*(0.5 + {p['POL']}*(v(ph{x}) - 0.5))
RA{x} oai{x} oa{x} {p['RON']}
RB{x} obi{x} ob{x} {p['RON']}
* ---- resonant board
CB{x} oa{x} pa{x} {p['CB']}
LX{x} pa{x} pb{x} {p['LX']}
RP{x} pb{x} pc{x} {p['RP']}
LP{x} pc{x} ob{x} {p['LP']}
LS{x} hvi{x} slo{x} {ls}
KT{x} LP{x} LS{x} {p['K']}
RS{x} hvi{x} hv{x} {p['RS']}
CW{x} hv{x} slo{x} {p['CW']}
R1{x} slo{x} 0 {p['R1']}
CT{x} slo{x} 0 {p['CTVS']}
DZ1{x} slo{x} zm{x} DTVS
DZ2{x} 0 zm{x} DTVS
RL{x} hv{x} 0 {rl}
CE{x} hv{x} 0 {p['CE'] * ce}
* ---- sense conditioning: s = 1.65 V + sense/2
RSA{x} slo{x} sa{x} 2.2k
CC{x} sa{x} s{x} 10n
RSB{x} s{x} vmid 2.2k
DA{x} s{x} v33 DSCH
DB{x} 0 s{x} DSCH
CIN{x} s{x} 0 15p
* ---- summing node for the neighbours
RN{x} n{x} vmid 47k
CN{x} n{x} 0 8p
* ---- feedback comparator (offset {vos*1e3:.0f} mV)
{lm393('Q' + x, 's' + x, 'n' + x, vos, 'qi' + x)}
RQ{x} qi{x} q{x} 100
CQ{x} q{x} 0 470p
* ---- limiter: peak detector, halved for the comparator and the ADC; VLIM is shared, no added hysteresis
DPK{x} slo{x} pk{x} DPKM
CPK{x} pk{x} 0 1n
RPK1{x} pk{x} pkh{x} 4.7k
RPK2{x} pkh{x} 0 4.7k
RPB{x} pkh{x} v33 100k
{lm393('K' + x, 'vlim', 'pkh' + x, vos, 'oki' + x)}
ROK{x} oki{x} ok{x} 100
COK{x} ok{x} 0 470p
RRUN{x} ok{x} run{x} 100
REN{x} run{x} 0 100k
CRUN{x} run{x} 0 10p
"""
    for i, src in enumerate([prev, nxt]):
        if src:
            s += f"RLA{x}{i} s{src} lx{x}{i} {p['EPS_R']}\nRLB{x}{i} lx{x}{i} n{x} {p['EPS_R']}\n"
    return s


def netlist(p, chans, name, fwd=True, rev=False, ce=None, rl=None, vos=None, vlim=None):
    ce, rl, vos, vlim = ce or {}, rl or {}, vos or {}, vlim or {}
    n = len(chans)
    body = ''
    for i, x in enumerate(chans):
        prev = chans[i - 1] if (fwd and n > 1) else None
        nxt = chans[(i + 1) % n] if (rev and n > 1) else None
        body += channel(p, x, prev, ce.get(x, 1.0), rl.get(x), vos.get(x, 0.0), vlim.get(x), nxt)
    vec = ' '.join(f"v(hv{x}) v(oa{x}) v(ob{x}) i(LP{x})" for x in chans)
    return f"""* {name}
VCC vcc 0 PWL(0 0 {p['TRAMP']} {p['VCC']})
B33 v33 0 V = min(3.3, v(vcc))
BMID vmid 0 V = v(v33)/2
VLS vls 0 PWL(0 0 {p['TRAMP']} {p['VLIM']})
RLF vls vlim 100k
CLF vlim 0 {p['TAU_LIM'] / 100e3}
.model DTVS D(BV=6.4 IBV=1m RS=1 CJO=1p)
.model DSCH D(IS=2u N=1.05 RS=5 CJO=10p)
.model DPKM D(IS=5u N=1.05 RS=0.2 CJO=110p)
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


def report(label, chans, p, d):
    t = d['time']
    n = len(t)
    win = []
    for a, b in ((0.625, 0.75), (0.75, 0.875), (0.875, 1.0)):
        i0, i1 = int(n * a), int(n * b) - 1
        ref = chans[0].lower()
        zc = sim.crossings(t[i0:i1], d[f'v(hv{ref})'][i0:i1])
        if len(zc) < 4:
            print(f"  {label}: 発振せず")
            return
        f = (len(zc) - 1) / (zc[-1] - zc[0])
        j0 = next(i for i in range(i0, i1) if t[i] >= zc[0])
        j1 = next(i for i in range(i0, i1) if t[i] >= zc[-1])
        ts = t[j0:j1]
        href = sim.phasor(ts, d[f'v(hv{ref})'][j0:j1], f)
        row = []
        for x in chans:
            k = x.lower()
            hv = d[f'v(hv{k})'][j0:j1]
            ip = d[f'i(lp{k})'][j0:j1]
            br = [u - v for u, v in zip(d[f'v(oa{k})'][j0:j1], d[f'v(ob{k})'][j0:j1])]
            z = sim.phasor(ts, hv, f) / href
            row.append(dict(v=sim.rms(hv), pk=max(abs(v) for v in hv), i=sim.rms(ip), ipk=max(abs(v) for v in ip),
                            ph=math.degrees(math.atan2(z.imag, z.real)) % 360,
                            pin=sum(u * v for u, v in zip(br, ip)) / len(ts) + 2 * p['RON'] * sim.rms(ip) ** 2))
        win.append((f, row))
    drift = max(abs((a['ph'] - b['ph'] + 180) % 360 - 180) for a, b in zip(win[-1][1], win[0][1]))
    f, row = win[-1]
    # 立ち上がり: HV が最終ピークの半分を初めて超える時刻
    final = max(r['pk'] for r in row)
    t_on = next((tt for tt, v in zip(t, d[f'v(hv{chans[0].lower()})']) if abs(v) > 0.5 * final), float('nan'))
    state = '同期' if drift < 2.0 else f'位相が流れる ({drift:.0f} deg / 2 区間)'
    print(f"  {label}: f = {f/1e3:.1f} kHz, {state}, 入力合計 {sum(r['pin'] for r in row):.2f} W, 起動 {t_on*1e3:.2f} ms")
    for x, r in zip(chans, row):
        print(f"      {x}: HV {r['v']:5.0f} Vrms (peak {r['pk']:5.0f})  位相 {r['ph']:6.1f} deg  一次 {r['i']:4.2f} A (peak {r['ipk']:4.2f})  入力 {r['pin']:5.2f} W")


def case(label, chans, load=1.0, **kw):
    p = dict(P0, RL=1500 ** 2 / load if load else 1e12)
    p.update({k: kw.pop(k) for k in list(kw) if k in p})
    kw.setdefault('vos', dict(A=0.005, B=-0.005, C=0.003))
    kw.setdefault('ce', dict(A=1.000, B=1.002, C=0.998))
    d = sim.run(netlist(p, chans, 'board', **kw), 'board')
    report(label, chans, p, d)


def main():
    ABC = ['A', 'B', 'C']
    print('回路図どおりの構成。負荷は各 1 W 相当、VLIM = 0.70 V')
    case('1 A 単独', ['A'])
    case('2 A 単独、無負荷', ['A'], load=0)
    case('3 A 単独、負荷 3 W', ['A'], load=3.0)
    case('4 A 単独、VLIM 1.65 V (リミッタ実質なし)', ['A'], VLIM=1.65)
    case('5 A,B,C 片方向リング', ABC)
    case('6 A,B,C 片方向、共振点 B -1% C +1%', ABC, ce=dict(A=1.0, B=1.05, C=0.95))
    case('7 A,B,C 片方向、負荷 3 W', ABC, load=3.0)
    case('8 A,B (C は停止)', ['A', 'B'])
    case('9 A,B,C リンクなし (各自独立)', ABC, fwd=False)
    case('10 A,B,C 片方向、VLIM 0.5 V', ABC, VLIM=0.5)
    case('11 A,B,C 片方向、オフセットを逆符号に', ABC, vos=dict(A=-0.005, B=0.005, C=-0.003))
    case('12 A 単独、VLIM 0.5 V', ['A'], VLIM=0.5)
    case('13 A 単独、巻線容量 15 pF', ['A'], CW=15e-12)
    case('14 A 単独、結合係数 0.90', ['A'], K=0.90)
    case('15 A 単独、結合係数 0.98', ['A'], K=0.98)


if __name__ == '__main__':
    main()
