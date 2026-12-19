"""board01 の 1 チャンネル分 (フルブリッジ → FL2810-1L → 電極) を ngspice で確かめる。

使い方:
    python board01/sim/sim.py ac        # 開ループの周波数特性 (共振周波数と昇圧比)
    python board01/sim/sim.py start     # 自励の立ち上がり (Pico なし)
    python board01/sim/sim.py delay     # フィードバックの遅れ・進みを振る
    python board01/sim/sim.py burst     # バースト (EN の入切)
    python board01/sim/sim.py limit     # 振幅リミッタ (無負荷時の過電圧対策)
    python board01/sim/sim.py load      # 負荷を重くしたときに出せる電圧 (LX の有無で比較)

ngspice_con.exe の場所は環境変数 NGSPICE で変えられる。
結果のネットリストと波形は board01/sim/out/ に出る (git には入れない)。

回路の値のうち、データシート (Coilcraft Document 293) にあるもの:
    一次 35 uH (両端間), 巻数比 1:100, 一次 0.22 ohm, 二次 500 ohm,
    二次 連続 1500 Vrms / 瞬時 1650 V, 二次電流 7 mA, 100 kHz まで
データシートに無く、仮定で置いたもの (実測で差し替えること):
    結合係数 k, 二次巻線の自己容量 CW, 電極の容量 CE, プラズマの負荷 RL
"""
import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
NGSPICE = os.environ.get('NGSPICE') or shutil.which('ngspice-con') or 'ngspice-con'       # PATH 上のものを使う

BASE = dict(
    VCC=5.0,        # 電源 [V]
    RON=0.3,        # ブリッジ片側のオン抵抗 [ohm]
    CB=10e-6,       # 一次の直流カット
    LX=1e-9,        # 一次に直列に足すインダクタ (無しなら 1n)
    LP=35e-6, RP=0.22,
    N=100.0, RS=500.0,
    K=0.95,         # 結合係数 (仮定)
    CW=8e-12,       # 二次巻線の自己容量 (仮定)
    CE=5e-12,       # 電極の容量 (仮定)
    RL=1e12,        # プラズマを抵抗で置いた負荷 (1e12 = 無負荷)
    R1=330.0,       # 二次の低圧端の電流検出抵抗
    TPD=150e-9,     # 比較器 + ドライバの伝搬遅延
    TD=0.0,         # Pico が足す遅延 [s]
    INV=1,          # -1 でフィードバックを反転 (半周期遅延と組んで「進み」を作る)
    POL=1,          # -1 でヘッダを逆挿ししたのと同じ
    GAIN=20.0,      # 初段インバータの傾き (アンバッファ相当)
    TRAMP=0.5e-3,   # 電源の立ち上がり時間
    TSTOP=4e-3,
    TSTEP=20e-9,
    EN='',          # EN の波形 (空なら常時 ON)
    RPK=10e3,       # ピーク検波の放電抵抗 (CPK 1n と組む。10k で約 2 周期)
    LIMIT=0.0,      # >0 なら SENSE のピークがこの電圧を超えたら駆動を止める
    DBD=0,          # 1 なら電極を誘電体バリア放電の簡易モデルにする
    CD=10e-12, CG=5e-12, VBR=400.0,
)


def tank(p):
    """ブリッジ出力 outa/outb から電極 hv までの受動部。"""
    ls = p['LP'] * p['N'] ** 2
    s = f"""
CB outa pa {p['CB']}
LX pa pb {p['LX']}
RP pb pc {p['RP']}
LP pc outb {p['LP']}
LS hvi slo {ls}
KT LP LS {p['K']}
RS hvi hvj {p['RS']}
VSEC hvj hv 0
CW hv slo {p['CW']}
R1 slo 0 {p['R1']}
DZ1 slo zm DTVS
DZ2 0 zm DTVS
.model DTVS D(BV=6.4 IBV=1m RS=1 CJO=100p)
RL hv 0 {p['RL']}
"""
    if p['DBD']:
        # ガラス CD と気体の隙間 CG の直列。隙間の電圧が VBR を超えると放電して頭打ちになる
        s += f"""
CD hv gap {p['CD']}
CG gap 0 {p['CG']}
BGAP gap 0 I = 1e-3 * (tanh((v(gap)-{p['VBR']})/5) + tanh((v(gap)+{p['VBR']})/5))
RGAP gap 0 1e10
"""
    else:
        s += f"CE hv 0 {p['CE']}\n"
    return s


def net_ac(p, name):
    return f"""* {name}: open-loop response
VA outa 0 AC 1
VB outb 0 0
{tank(p)}
.control
set wr_singlescale
set wr_vecnames
ac dec 400 10k 1meg
wrdata {name}.dat vdb(hv) vp(hv) vdb(slo) vp(slo) mag(i(VSEC))
.endc
.end
"""


def net_tran(p, name):
    td = max(p['TPD'] + p['TD'], 1e-9)
    en = p['EN'] or 'DC 1'
    lim = ''
    gate = 'v(en)'
    if p['LIMIT'] > 0:
        # ピーク検波 (D2/C3/R2 相当) → ヒステリシス付き比較 → 駆動を止める
        lim = f"""
DPK slo pk DSCH
.model DSCH D(IS=1u N=1.05 RS=5)
CPK pk 0 1n
RPK pk 0 {p['RPK']}
BOK ok 0 V = 0.5 - 0.5*tanh(40*(v(pk) - {p['LIMIT']} + 0.05*v(okd)))
ROK ok okd 1k
COK okd 0 100p
"""
        gate = 'v(en)*v(ok)'
    return f"""* {name}: self-oscillating loop
VCC vcc 0 PWL(0 0 {p['TRAMP']} {p['VCC']})
B33 v33 0 V = min(3.3, v(vcc))
VEN en 0 {en}
* full bridge (behavioural). en=0: both outputs low
BA outai 0 V = v(vcc)*{gate}*(0.5 + 0.5*{p['POL']}*tanh(30*(v(drv) - v(v33)/2)))
BB outbi 0 V = v(vcc)*{gate}*(0.5 - 0.5*{p['POL']}*tanh(30*(v(drv) - v(v33)/2)))
RA outai outa {p['RON']}
RB outbi outb {p['RON']}
{tank(p)}
* feedback: SENSE -> AC coupling -> self-biased inverter -> delay -> driver input
RSE slo fa 10k
CC fa fb 1n
RFB fb inv 1meg
CFB fb 0 5p
D1 fb v33 DSIG
D2 0 fb DSIG
.model DSIG D(IS=1n N=1.0 RS=20)
BINV inv 0 V = v(v33)*(0.5 - 0.5*tanh({p['GAIN']}*(v(fb) - v(v33)/2)))
RT1 inv ta 50
T1 ta 0 tb 0 Z0=50 TD={td}
RT2 tb 0 50
BDRV drv 0 V = v(v33)*(0.5 + 0.5*{p['INV']}*tanh(60*(2*v(tb) - v(v33)/2)))
{lim}
.options method=gear
.control
set wr_singlescale
set wr_vecnames
tran {p['TSTEP']} {p['TSTOP']} 0 {p['TSTEP']}
linearize v(hv) v(slo) v(drv) v(outa) v(outb) i(VSEC) i(LP) v(vcc)
wrdata {name}.dat v(hv) v(slo) v(drv) v(outa) v(outb) i(VSEC) i(LP) v(vcc)
.endc
.end
"""


def run(text, name):
    os.makedirs(OUT, exist_ok=True)
    cir = os.path.join(OUT, name + '.cir')
    with open(cir, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    r = subprocess.run([NGSPICE, '-b', name + '.cir'], cwd=OUT, capture_output=True, text=True, errors='replace')
    dat = os.path.join(OUT, name + '.dat')
    if not os.path.exists(dat):
        sys.exit('ngspice failed:\n' + r.stdout[-3000:] + r.stderr[-3000:])
    with open(dat) as fh:
        head = fh.readline().lower().split()
        cols = [[] for _ in head]
        for line in fh:
            for c, v in zip(cols, line.split()):
                c.append(float(v))
    return dict(zip(head, cols))


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x))


def crossings(t, x):
    """立ち上がりゼロ交差の時刻。"""
    out = []
    for i in range(1, len(x)):
        if x[i - 1] < 0 <= x[i]:
            out.append(t[i - 1] + (t[i] - t[i - 1]) * (-x[i - 1]) / (x[i] - x[i - 1]))
    return out


def phasor(t, x, f):
    w = 2 * math.pi * f
    re = sum(v * math.cos(w * tt) for tt, v in zip(t, x))
    im = sum(v * math.sin(w * tt) for tt, v in zip(t, x))
    return complex(re, -im) * 2 / len(x)


def measure(d, t0, t1, ron=BASE['RON']):
    """t0..t1 の区間で 周波数, HV 実効値, 二次電流, 入力電力, 位相 を測る。"""
    t = d['time']
    i0 = next(i for i, v in enumerate(t) if v >= t0)
    i1 = next((i for i, v in enumerate(t) if v >= t1), len(t))
    tt = t[i0:i1]
    hv = d['v(hv)'][i0:i1]
    zc = crossings(tt, hv)
    if len(zc) < 4:
        return dict(f=0.0, vhv=rms(hv), vpk=max(abs(v) for v in hv), isec=0.0, ipri=0.0, pin=0.0, ph=0.0)
    f = (len(zc) - 1) / (zc[-1] - zc[0])
    # 整数周期ぶんだけ切り出す
    j0 = next(i for i, v in enumerate(tt) if v >= zc[0])
    j1 = next(i for i, v in enumerate(tt) if v >= zc[-1])
    sl = slice(j0, j1)
    hv, ts = hv[sl], tt[sl]
    br = [a - b for a, b in zip(d['v(outa)'][i0:i1][sl], d['v(outb)'][i0:i1][sl])]
    isec = d['i(vsec)'][i0:i1][sl]
    ipri = d['i(lp)'][i0:i1][sl]
    # ブリッジ出力端での電力 + オン抵抗 2 個ぶんの損失 = 電源から見た電力
    pin = sum(v * i for v, i in zip(br, ipri)) / len(ts) + 2 * ron * rms(ipri) ** 2
    ph = math.degrees(math.atan2(*reversed([(phasor(ts, hv, f) / phasor(ts, br, f)).real,
                                            (phasor(ts, hv, f) / phasor(ts, br, f)).imag])))
    return dict(f=f, vhv=rms(hv), vpk=max(abs(v) for v in hv), isec=rms(isec), ipri=rms(ipri), pin=pin, ph=ph,
                vbr=abs(phasor(ts, br, f)) / math.sqrt(2))


def envelope_time(d, frac=0.9):
    """HV の包絡線が最終値の frac に達する時刻。"""
    t, hv = d['time'], d['v(hv)']
    final = max(abs(v) for v in hv[int(len(hv) * 0.9):])
    for tt, v in zip(t, hv):
        if abs(v) >= frac * final:
            return tt
    return float('nan')


def fmt(m):
    return (f"f={m['f']/1e3:7.1f} kHz  HV={m['vhv']:7.0f} Vrms (peak {m['vpk']:6.0f})  "
            f"Isec={m['isec']*1e3:5.1f} mA  Ipri={m['ipri']:5.2f} A  Pin={m['pin']:5.2f} W  phase={m['ph']:7.1f} deg")


# --------------------------------------------------------------------------- experiments
def do_ac():
    print('開ループ: ブリッジ電圧 1V あたりの HV (dB) と共振周波数')
    print('  k     CW+CE   LX     f0 [kHz]  gain@f0   gain@50k  Isec@1500Vrms,f0')
    for k in (0.90, 0.95, 0.98):
        for ce in (5e-12, 15e-12):
            for lx in (1e-9, 22e-6):
                p = dict(BASE, K=k, CE=ce, LX=lx)
                d = run(net_ac(p, 'ac'), 'ac')
                g = d['vdb(hv)']
                i = max(range(len(g)), key=g.__getitem__)
                f0 = d['frequency'][i]
                g50 = min(zip(d['frequency'], g), key=lambda fg: abs(fg[0] - 50e3))[1]
                isec = 1500 * 2 * math.pi * f0 * (p["CW"] + ce)
                print(f"  {k:.2f}  {(p['CW']+ce)*1e12:4.0f}p  {lx*1e6:4.0f}u  {f0/1e3:8.1f}  "
                      f"{10**(g[i]/20):8.0f}  {10**(g50/20):8.0f}  {isec*1e3:6.1f} mA")


def do_start():
    print('自励の立ち上がり (Pico なし, 電源は 0.5 ms かけて 5V へ)')
    cases = (
        ('無負荷', dict()),
        ('負荷 1W 相当 (2.2Mohm)', dict(RL=2.2e6)),
        ('負荷 3W 相当 (750kohm)', dict(RL=750e3)),
        ('放電モデル (CD 10p, CG 5p, 400V)', dict(DBD=1)),
        ('逆挿し (POL=-1), 負荷 1W', dict(RL=2.2e6, POL=-1)),
        ('結合 k=0.90, 負荷 1W', dict(RL=2.2e6, K=0.90)),
        ('結合 k=0.98, 負荷 1W', dict(RL=2.2e6, K=0.98)),
        ('LX 22uH 追加, 負荷 1W', dict(RL=2.2e6, LX=22e-6)),
    )
    for label, kw in cases:
        p = dict(BASE, **kw)
        d = run(net_tran(p, 'start'), 'start')
        m = measure(d, 0.8 * p['TSTOP'], p['TSTOP'])
        print(f"  {label:34s} {fmt(m)}  90% まで {envelope_time(d)*1e3:5.2f} ms")


def do_delay():
    print('フィードバックの遅れ・進み (負荷 1W 相当)。進みは「反転 + 半周期弱の遅延」で作る')
    p0 = dict(BASE, RL=2.2e6)
    d = run(net_tran(p0, 'delay'), 'delay')
    m0 = measure(d, 0.8 * p0['TSTOP'], p0['TSTOP'])
    T = 1 / m0['f']
    print(f"  基準: {fmt(m0)}")
    for deg in (-60, -45, -30, -15, 0, 15, 30, 45, 60):
        if deg >= 0:
            p = dict(p0, TD=deg / 360 * T)
        else:
            p = dict(p0, TD=T / 2 + deg / 360 * T - 2 * p0['TPD'] * 0, INV=-1)
        d = run(net_tran(p, 'delay'), 'delay')
        m = measure(d, 0.8 * p['TSTOP'], p['TSTOP'])
        print(f"  遅れ {deg:+4d} deg ({p['TD']*1e9:6.0f} ns)  {fmt(m)}  df={100*(m['f']/m0['f']-1):+5.1f} %")


def do_burst():
    print('バースト: EN を 1 ms 周期・50% で入切 (負荷 1W 相当)')
    p = dict(BASE, RL=2.2e6, EN='PULSE(0 1 1m 1u 1u 0.5m 1m)', TSTOP=3e-3)
    d = run(net_tran(p, 'burst'), 'burst')
    t, hv = d['time'], d['v(hv)']
    on = measure(d, 1.3e-3, 1.5e-3)
    print(f"  ON 区間の後半: {fmt(on)}")
    target = on['vpk']

    def first(t0, cond):
        return next((tt - t0 for tt, v in zip(t, hv) if tt >= t0 and cond(tt, v)), float('nan'))
    rise = first(1e-3, lambda tt, v: abs(v) >= 0.9 * target)
    # 立ち下がり: EN を切ってから、以後ずっと 10% 未満になる時刻
    last = max((tt for tt, v in zip(t, hv) if 1.5e-3 <= tt < 2e-3 and abs(v) >= 0.1 * target), default=1.5e-3)
    print(f"  立ち上がり (90%): {rise*1e6:6.0f} us   立ち下がり (10%): {(last-1.5e-3)*1e6:6.0f} us")


def do_limit():
    print('振幅リミッタ: SENSE のピークがしきい値を超えたら駆動を止める')
    print('  (HV の実効値は区間全体の平均。peak との比が 1.41 から離れるほど波形が途切れている)')
    for label, kw in (('LX なし, 無負荷, リミッタなし', dict()),
                      ('LX なし, 無負荷, 2.0V', dict(LIMIT=2.0)),
                      ('LX なし, 負荷 1W, 2.0V', dict(LIMIT=2.0, RL=2.2e6)),
                      ('LX 22u, 無負荷, リミッタなし', dict(LX=22e-6)),
                      ('LX 22u, 無負荷, 1.5V', dict(LX=22e-6, LIMIT=1.5)),
                      ('LX 22u, 負荷 1W, 1.5V', dict(LX=22e-6, LIMIT=1.5, RL=2.2e6)),
                      ('LX 22u, 負荷 1W, 2.0V', dict(LX=22e-6, LIMIT=2.0, RL=2.2e6)),
                      ('LX 22u, 負荷 3W, 2.0V', dict(LX=22e-6, LIMIT=2.0, RL=750e3))):
        p = dict(BASE, **kw)
        d = run(net_tran(p, 'limit'), 'limit')
        m = measure(d, 0.8 * p['TSTOP'], p['TSTOP'])
        print(f"  {label:30s} {fmt(m)}")


def do_load():
    print('負荷を重くしたときに出せる電圧 (リミッタなし)。負荷は 1500 Vrms で表記の電力を食う抵抗')
    print('  1500 Vrms 以上なら、リミッタで 1500 Vrms に抑えても暗くならない')
    for lx in (1e-9, 10e-6, 22e-6, 47e-6):
        print(f"  LX = {lx*1e6:4.0f} uH")
        for w in (0, 1, 2, 3, 4.5, 7):
            rl = 1500 ** 2 / w if w else 1e12
            p = dict(BASE, LX=lx, RL=rl)
            d = run(net_tran(p, 'load'), 'load')
            m = measure(d, 0.8 * p['TSTOP'], p['TSTOP'])
            pl = m['vhv'] ** 2 / rl
            print(f"    負荷 {w:3.1f} W 相当: f={m['f']/1e3:6.1f} kHz  HV={m['vhv']:6.0f} Vrms  負荷電力={pl:5.2f} W  "
                  f"入力={m['pin']:5.2f} W  Ipri={m['ipri']:4.2f} A  Isec={m['isec']*1e3:5.1f} mA")


if __name__ == '__main__':
    for a in sys.argv[1:] or ['ac', 'start', 'delay', 'burst', 'limit', 'load']:
        globals()['do_' + a]()
        print()
