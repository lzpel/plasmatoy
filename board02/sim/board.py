"""board02 (NPN 1 石の自励共振 3 枚 + 制御 C + 給電 P) を ngspice で確かめる。

使い方:
    python board02/sim/board.py            回路図どおりの値で全ケース (数分)
    python board02/sim/board.py tube       ガラス越しの放電管をつないだ場合 (点灯前と点灯後)
    python board02/sim/board.py ring       3 枚の輪が正しい向き (1→2→3) に回るか、ばらつきを振って数える (数分)

1 チャンネルの回路 (部品番号は下 2 桁):
    V+ -- L01 -- T01 一次 (12 回) -- コレクタ Q01 (D882H) エミッタ -- GND
    T01 二次 (1350 回) の低圧端 -- ベース。R01 で常に少し流しておく。D01 はベースの負側の逃げ道
    D02 (TVS) はコレクタの跳ね上がりを止める
    C03-C08 (CHV) は高圧と GND の間。点灯前の電極の容量が小さくても発振させる
    コレクタ -- R02 -- OUT ピン。IN ピン -- R03 -- C02 -- ベース
制御基板 C: どの OUT をどの IN へつなぐか (links) と、OUT の山が約 13 V を超えると点く発振表示 LED (D, C, R, ツェナー)
給電: V+ は C から 5 ピンのケーブル (LCAB, RCAB) で来る。共振基板の電源コンデンサ C01 は 1 uF だけ (バーストのため)

放電管 (TUBE): 高圧 -- ガラスの容量 CGL -- 一定の電圧 VB で導通する双方向の素子 -- GND。LOAD は使わない。
磁束は EE16 の一般的な断面積 19.2 mm2 で計算する (仕様書に断面積は無い)。PC40 の飽和は 25 度で約 0.5 T、100 度で約 0.39 T。
シミュレーションは飽和を含まないので、約 0.4 T を超えた結果は信用できない。

仮定の値 (仕様書に無い): 結合係数、巻線容量、電極容量、放電の負荷 (抵抗)、ケーブル。前の 4 つは board01/sim と同じ。
Q01 は D882H の仕様書の値 (hFE 160-320 @ 1 A, fT 50 MHz) に合わせた近似。蓄積時間は仕様書に無いので TR で振る。
"""
import math
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
NGSPICE = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or 'ngspice-con'       # PATH 上のものを使う

P0 = dict(
    VCC=5.0, TRAMP=0.3e-3,
    LX=33e-6, RLX=0.19,                    # L01 (MWSA0605S-330) と直流抵抗
    LP=36e-6, RP=0.2, N=1350 / 12, RS=505.0, K=0.95,      # T1
    CHV=10e-12 * 2 / 3,                    # C03-C08: 10 pF の 3 直列 x 2 並列
    CW=8e-12, CE=5e-12, LOAD=1.0,          # LOAD: 1500 Vrms で消費する電力 [W]
    HFE=240, TR=150e-9,                    # HFE: 1 A, 2 V での値
    RB=2200.0, VZ=38.6, CZ=1.0e-9,         # VZ: TVS (SMBJ33A, 36.7-40.6 V) が導通し始める電圧
    RO=1000.0, RK=10e3, CK=1e-9,           # R02, R03, C02
    C1=1e-6, LCAB=200e-9, RCAB=0.05,       # C01 とケーブル
    VL=12.0, RD=4700.0, CD=100e-9,          # 制御基板の発振表示 (VL = ツェナー 10 V + LED 2 V)
    TSTOP=4e-3, TSTEP=50e-9, POL=1)


def bf(hfe, ic=1.0, ikf=3.0):
    """1 A での hFE から SPICE の BF を求める (大電流での低下ぶんを戻す)。"""
    return hfe * (1 + math.sqrt(1 + 4 * ic / ikf)) / 2


def channel(p, x):
    ls = p['LP'] * p['N'] ** 2
    rl = 1500.0 ** 2 / p['LOAD'] if p['LOAD'] else 1e12
    top, bot = ('s', 'hi') if p['POL'] > 0 else ('hi', 's')
    s = f"""
* ---- channel {x}
.model QN{x} NPN(IS=2e-13 BF={bf(p['HFE']):.1f} IKF=3 VAF=80 BR=20 RB=1 RC=0.08 RE=0.02 CJE=200p CJC=110p TF=3n TR={p['TR']})
LCAB{x} vcc xv{x} {p['LCAB']}
RCAB{x} xv{x} vp{x} {p['RCAB']}
C1{x} vp{x} xc{x} {p['C1']}
RC1{x} xc{x} 0 0.01
LX{x} vp{x} xa{x} {p['LX']}
RLX{x} xa{x} xb{x} {p['RLX'] + p['RP']}
LP{x} xb{x} c{x} {p['LP']}
LS{x} {top}{x} {bot}{x} {ls}
KT{x} LP{x} LS{x} {p['K']}
RS{x} hi{x} h{x} {p['RS']}
CW{x} h{x} s{x} {p['CW']}
CE{x} h{x} 0 {p['CE'] + p['CHV']}
RL{x} h{x} 0 {rl}
VQ{x} c{x} cq{x} 0
Q{x} cq{x} s{x} 0 QN{x}
RB{x} vp{x} s{x} {p['RB']}
D1{x} 0 s{x} DSCH
VZ{x} c{x} cz{x} 0
D2{x} 0 cz{x} DTVS
RO{x} c{x} out{x} {p['RO']}
RK{x} in{x} ck{x} {p['RK']}
CK{x} ck{x} s{x} {p['CK']}
DM{x} out{x} m{x} DSIG
CM{x} m{x} 0 {p['CD']}
RM{x} m{x} ml{x} {p['RD']}
DL{x} 0 ml{x} DLED
ROX{x} out{x} 0 1G
RIX{x} in{x} 0 1G
"""
    return s


RING = ('AB', 'BC', 'CA')          # OUT(前の字) -> IN(後の字)


def netlist(p, chans, name, per=None, links=None):
    """per: {チャンネル: 上書きする値}, links: ('AB', ...) = A の OUT を B の IN へ。None なら 3 枚は輪、1 枚は無接続"""
    per = per or {}
    if links is None:
        links = RING if len(chans) == 3 else ()
    body = ''.join(channel(dict(p, **per.get(x, {})), x) for x in chans)
    body += ''.join('RW%d out%s in%s 0.1\n' % (i, l[0], l[1]) for i, l in enumerate(links))
    vec = ' '.join(f'v(h{x}) v(c{x}) i(LP{x}) v(s{x}) i(VQ{x}) i(VZ{x}) v(m{x}) v(out{x})' for x in chans) + ' i(VCC)'
    return f"""* {name}
VCC vcc 0 PWL(0 0 {p['TRAMP']} {p['VCC']})
.model DSCH D(IS=2u N=1.05 RS=0.5 CJO=100p)
.model DSIG D(IS=2.5n N=1.75 RS=0.6 CJO=2p BV=100)
.model DLED D(IS=1n RS=20 BV={p['VL']} IBV=1m)
.model DTVS D(IS=1n RS=0.3 BV={p['VZ']} IBV=1m CJO={p['CZ']} M=0.4)
{body}
.options method=gear reltol=2e-3
.control
set wr_singlescale
set wr_vecnames
tran {p['TSTEP']} {p['TSTOP']} 0 {p['TSTEP']}
linearize {vec}
wrdata {name}.dat {vec}
.endc
.end
"""


def run(text, name):
    os.makedirs(OUT, exist_ok=True)
    dat = os.path.join(OUT, name + '.dat')
    if os.path.exists(dat):
        os.remove(dat)
    with open(os.path.join(OUT, name + '.cir'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    r = subprocess.run([NGSPICE, '-b', name + '.cir'], cwd=OUT, capture_output=True, text=True, errors='replace')
    if not os.path.exists(dat):
        raise RuntimeError(name + ': ngspice failed\n' + r.stdout[-1500:] + r.stderr[-1500:])
    with open(dat) as fh:
        head = fh.readline().lower().split()
        d = dict(zip(head, map(list, zip(*([float(v) for v in l.split()] for l in fh)))))
    return d


def mean(x):
    return sum(x) / len(x)


def rms(x):
    return math.sqrt(mean([v * v for v in x]))


def crossings(t, x):
    return [t[i - 1] + (t[i] - t[i - 1]) * -x[i - 1] / (x[i] - x[i - 1]) for i in range(1, len(x)) if x[i - 1] < 0 <= x[i]]


def phasor(t, x, f):
    w = 2 * math.pi * f
    return complex(sum(v * math.cos(w * a) for a, v in zip(t, x)), -sum(v * math.sin(w * a) for a, v in zip(t, x)))


def measure(d, chans, p, per=None):
    """最後の 1/4 を 2 つに分けて測る。位相が動いていれば同期していない。"""
    t, n, win = d['time'], len(d['time']), []
    if t[-1] < 0.98 * p['TSTOP']:
        raise RuntimeError('途中で止まった (%.2f ms)' % (t[-1] * 1e3))
    for a, b in ((0.75, 0.875), (0.875, 1.0)):
        i0, i1 = int(n * a), int(n * b) - 1
        ref = chans[0].lower()
        zc = crossings(t[i0:i1], d['v(h%s)' % ref][i0:i1])
        if len(zc) < 4 or rms(d['v(h%s)' % ref][i0:i1]) < 20:
            return None
        f = (len(zc) - 1) / (zc[-1] - zc[0])
        j0 = next(i for i in range(i0, n) if t[i] >= zc[0])
        j1 = next(i for i in range(j0, n) if t[i] >= zc[-1])
        g = lambda k: d[k][j0:j1]
        ts = t[j0:j1]
        href = phasor(ts, g('v(h%s)' % ref), f)
        rows = []
        for x in chans:
            k = x.lower()
            q = dict(p, **(per or {}).get(x, {}))
            hv, vc, ip, vs, iq, iz = (g(s % k) for s in ('v(h%s)', 'v(c%s)', 'i(lp%s)', 'v(s%s)', 'i(vq%s)', 'i(vz%s)'))
            z = phasor(ts, hv, f) / href
            v = rms(hv)
            w = 2 * math.pi * f
            rl = 1500.0 ** 2 / q['LOAD'] if q['LOAD'] else 1e12
            rows.append(dict(flux=max(map(abs, hv)) / (w * 1350 * 19.2e-6), v=v, pk=max(map(abs, hv)), vc=max(vc), ipk=max(map(abs, ip)), irms=rms(ip), iq=max(iq),
                             isec=math.hypot(w * (q['CW'] + q['CE'] + q['CHV'] + q.get('CGL', 0)) * v, v / rl), pout=v * v / rl,
                             pq=mean([a * b for a, b in zip(vc, iq)]), pz=mean([a * b for a, b in zip(vc, iz)]),
                             vm=mean(g('v(m%s)' % k)), il=(mean(g('v(m%s)' % k)) - q['VL']) / q['RD'], ph=math.degrees(math.atan2(z.imag, z.real)) % 360))
        win.append(dict(f=f, pin=-p['VCC'] * mean(g('i(vcc)')), ch=rows))
    drift = max(abs((a['ph'] - b['ph'] + 180) % 360 - 180) for a, b in zip(win[0]['ch'], win[1]['ch']))
    return dict(win[1], drift=drift)


def case(label, chans='A', per=None, links=None, name=None, **kw):
    p = dict(P0, **kw)
    name = name or 'b%08x' % (hash((label, chans, str(per), str(links), str(sorted(kw.items())))) & 0xffffffff)
    try:
        d = run(netlist(p, chans, name, per, links), name)
        m = measure(d, chans, p, per)
    except RuntimeError as e:
        return label, None, str(e)
    for ext in ('.dat', '.cir'):
        os.remove(os.path.join(OUT, name + ext))
    if m is None:
        k = chans[0].lower()
        return label, None, '発振せず (電源 %.2f A, Q1 の発熱 %.2f W)' % (
            -mean(d['i(vcc)'][-2000:]), mean([a * b for a, b in zip(d['v(c%s)' % k][-2000:], d['i(vq%s)' % k][-2000:])]))
    return label, m, ''


def fmt(label, m, err):
    if m is None:
        return '%-40s %s' % (label, err)
    s = '%-40s f=%6.1f kHz  入力 %.2f W  負荷 %.2f W  効率 %2.0f%%%s' % (
        label, m['f'] / 1e3, m['pin'], sum(r['pout'] for r in m['ch']), 100 * sum(r['pout'] for r in m['ch']) / m['pin'],
        '' if m['drift'] < 2 or len(m['ch']) == 1 else '  位相が流れる %.0f 度' % m['drift'])
    for r in m['ch']:
        s += '\n      HV %4.0f Vrms (peak %4.0f)  位相 %5.1f  Vc %4.1f V  一次 peak %.2f A  二次 %4.1f mA  Q1 %.2f W  TVS %.2f W  LED %.1f mA  磁束 %.2f T' % (
            r['v'], r['pk'], r['ph'], r['vc'], r['ipk'], r['isec'] * 1e3, r['pq'], r['pz'], max(0, r['il'] * 1e3), r['flux'])
    return s


def many(cases):
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '6'))) as ex:
        res = list(ex.map(lambda c: case(*c[:1], **c[1]), cases))
    for r in res:
        print(fmt(*r), flush=True)
    return res


TRIM = dict(B=dict(CE=5.01e-12), C=dict(CE=4.99e-12))       # 3 枚の容量のわずかな差


def cases():
    c = []
    for v in (5, 9):
        for n in ('A', 'ABC'):
            for w in (0, 1, 3):
                c.append(('%d V %dch 負荷 %d W' % (v, len(n), w), dict(VCC=v, chans=n, LOAD=w, per=TRIM if len(n) > 1 else None)))
    for h in (160, 320):
        for w in (0, 1, 3):
            c.append(('1ch 負荷 %d W, hFE %d' % (w, h), dict(LOAD=w, HFE=h)))
    c += [('1ch OUT -> 自分の IN', dict(links=('AA',))),
          ('2ch A<->B', dict(chans='AB', links=('AB', 'BA'), per=TRIM)),
          ('2ch A<->B 負荷 3 W', dict(chans='AB', links=('AB', 'BA'), per=TRIM, LOAD=3)),
          ('3ch つながない', dict(chans='ABC', links=(), per=dict(B=dict(CE=5.1e-12), C=dict(CE=4.9e-12)))),
          ('3ch 逆回り', dict(chans='ABC', links=('AC', 'CB', 'BA'), per=TRIM)),
          ('3ch 電極容量 B +2% C -2%', dict(chans='ABC', per=dict(B=dict(CE=5.1e-12), C=dict(CE=4.9e-12)))),
          ('3ch 電極容量 B +10% C -10%', dict(chans='ABC', per=dict(B=dict(CE=5.5e-12), C=dict(CE=4.5e-12)))),
          ('3ch hFE 160/240/320', dict(chans='ABC', per=dict(A=dict(HFE=160), C=dict(HFE=320))))]
    for lab, k in (('電極容量 2.5 pF', dict(CE=2.5e-12)), ('電極容量 10 pF', dict(CE=10e-12)), ('巻線容量 15 pF', dict(CW=15e-12)),
                   ('k 0.90', dict(K=0.90)), ('k 0.98', dict(K=0.98)), ('一次 28 uH', dict(LP=28e-6)), ('一次 45 uH', dict(LP=45e-6)),
                   ('電源 4.5 V (5 V 入力で降圧側)', dict(VCC=4.5)), ('蓄積時間 長め', dict(TR=500e-9)), ('蓄積時間 短め', dict(TR=30e-9)),
                   ('電源がゆっくり立ち上がる (3 ms)', dict(TRAMP=3e-3, TSTOP=7e-3)), ('C01 1 uF, ケーブル 1 uH', dict(LCAB=1e-6)),
                   ('R01 2.7k', dict(RB=2700)), ('R01 3.3k', dict(RB=3300)), ('R01 4.7k', dict(RB=4700)),
                   ('9 V R01 3.3k', dict(VCC=9, RB=3300)), ('9 V R01 3.3k 負荷 3 W', dict(VCC=9, RB=3300, LOAD=3)),
                   ('二次の極性が逆 hFE 160', dict(POL=-1, HFE=160)), ('二次の極性が逆 hFE 320', dict(POL=-1, HFE=320)),
                   ('9 V 二次の極性が逆 hFE 320', dict(VCC=9, POL=-1, HFE=320)),
                   ('負荷 10 W 相当', dict(LOAD=10)), ('負荷 30 W 相当 (ほぼ短絡)', dict(LOAD=30))):
        c.append(('1ch ' + lab, k))
    return c


def tube():
    """点灯前: 電極の容量だけ。点灯後: ガラスの容量 CGL と、一定の電圧 VB の放電。"""
    def one(j):
        v, ch, ce, cd, vb, hfe = j
        p = dict(P0, VCC=v, LOAD=0, CE=ce * 1e-12, CGL=cd * 1e-12, HFE=hfe)
        per = dict(B=dict(CE=ce * 1.002e-12), C=dict(CE=ce * 0.998e-12)) if len(ch) > 1 else None
        name = 'tube_' + '_'.join(map(str, j)).replace('.', 'p')
        s = netlist(p, ch, name, per)
        if cd:
            s = s.replace('.options', ''.join(f'CD{x} h{x} pz{x} {cd}p\nVT{x} pz{x} py{x} 0\nDT1{x} py{x} px{x} DTB\nDT2{x} 0 px{x} DTB\nCG{x} pz{x} 0 0.5p\n' for x in ch)
                          + f'.model DTB D(IS=1p RS=400 BV={vb - 0.7} IBV=10u)\n.options', 1)
            s = s.replace(' i(VCC)', ' i(VCC) ' + ' '.join(f'v(py{x}) i(VT{x})' for x in ch))
        try:
            d = run(s, name)
            m = measure(d, ch, p, per)
        except RuntimeError as e:
            return j, None, str(e)
        for ext in ('.dat', '.cir'):
            os.remove(os.path.join(OUT, name + ext))
        k = slice(int(len(d['time']) * 0.8), None)
        w = sum(mean([a * b for a, b in zip(d['v(py%s)' % x][k], d['i(vt%s)' % x][k])]) for x in ch.lower()) if cd else 0
        return j, m, (w, rms(d['i(vt%s)' % ch[0].lower()][k]) * 1e3 if cd else 0)
    jobs = [(v, 'A', ce, 0, 0, h) for v in (5, 9) for h in (160, 320) for ce in (0.5, 1, 3)]
    jobs += [(v, ch, 1, cd, vb, 240) for v in (5, 6, 9) for ch in ('A', 'ABC') for vb in (200, 400) for cd in (10, 20, 40)]
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '6'))) as ex:
        for (v, ch, ce, cd, vb, h), m, e in ex.map(one, jobs):
            s = '%d V %dch 電極 %.1f pF ガラス %2d pF 放電 %3d V hFE %d: ' % (v, len(ch), ce, cd, vb, h)
            if not m:
                print(s + ('発振せず' if not isinstance(e, str) else e), flush=True)
                continue
            r = m['ch']
            print(s + '%.1f kHz %4.0f Vrms (peak %4.0f)  管 %.2f W %4.1f mA  入力 %.2f W  Q1 %.2f W  一次 %.1f A  二次 %2.0f mA  磁束 %.2f T' % (
                m['f'] / 1e3, r[0]['v'], r[0]['pk'], e[0], e[1], m['pin'], max(a['pq'] for a in r), max(a['ipk'] for a in r),
                max(a['isec'] for a in r) * 1e3, max(a['flux'] for a in r)), flush=True)


def ring():
    """電極容量の組 x 負荷 x 電源 x (増幅率、結合係数、一次、電源の立ち上がり) で回る向きを数える。"""
    trims = [(5.01, 4.99), (4.99, 5.01), (5.1, 4.9), (4.9, 5.1), (5.1, 5.05), (4.95, 5.1), (4.9, 4.95), (5.0, 5.001)]
    sets = [('標準 5 V', {}, trims), ('標準 9 V', dict(VCC=9), trims)]
    sets += [(n, k, trims[:4]) for n, k in (('hFE 160', dict(HFE=160)), ('hFE 320', dict(HFE=320)), ('k 0.90', dict(K=0.9)), ('k 0.98', dict(K=0.98)),
                                          ('一次 28 uH', dict(LP=28e-6)), ('一次 45 uH', dict(LP=45e-6)), ('立ち上がり 50 us', dict(TRAMP=50e-6)),
                                          ('立ち上がり 3 ms', dict(TRAMP=3e-3, TSTOP=7e-3)), ('巻線容量 15 pF', dict(CW=15e-12)))]
    jobs = [(n, k, w, t) for n, k, ts in sets for w in (1, 2, 3, 5) for t in ts]

    def one(j):
        n, k, w, (cb, cc) = j
        return case('ring %s %s' % (n, j[2:]), chans='ABC', LOAD=w, per=dict(B=dict(CE=cb * 1e-12), C=dict(CE=cc * 1e-12)), **k)[1]
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '6'))) as ex:
        res = list(ex.map(one, jobs))
    for n, _, _ in sets:
        line = ''
        for w in (1, 2, 3, 5):
            r = [m for j, m in zip(jobs, res) if j[0] == n and j[2] == w]
            ok = [m for m in r if m and m['ch'][1]['ph'] % 360 < m['ch'][2]['ph'] % 360]
            v = sum(c['v'] for m in ok for c in m['ch']) / max(1, 3 * len(ok))
            line += '  %d W: %d/%d (%4.0f V)' % (w, len(ok), len(r), v)
        print('%-18s 正しい向き%s' % (n, line), flush=True)


if __name__ == '__main__':
    {'ring': ring, 'tube': tube}.get(''.join(sys.argv[1:]), lambda: many(cases()))()
