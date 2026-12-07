"""Generate the board02 schematics and the project-local library (one project, hierarchical, real wires).

  board.kicad_sch     root: block diagram
  power.kicad_sch     P  power board, ring wiring   (refs 1xx)
  resonant.kicad_sch  A/B/C self-oscillating board, one file used three times (refs 2xx/3xx/4xx)

The schematic writer (schlib) and the transformer library (gen_lib) are shared with board01/gen.
All coordinates are in grid units (1 u = 2.54 mm).
"""
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(OUT), 'board01', 'gen'))
import gen_lib  # noqa: E402
import schlib  # noqa: E402
from schlib import Sheet, uid, write  # noqa: E402

schlib.EXTRA_LIBS['board'] = os.path.join(OUT, 'board.kicad_sym')
schlib.NS = uuid.UUID('6f1f2a52-7d0e-4c55-9d5c-20261208bb02')
schlib.DATE, schlib.REV = '2026-12-08', '1.0'
gen_lib.OUT = OUT

R, C, L = 'Device:R', 'Device:C', 'Device:L'
F_R, F_C = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
F_C12 = 'Capacitor_SMD:C_1206_3216Metric'
CONN5 = 'Connector_Generic:Conn_01x05'
F_H5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical_SMD_Pin1Left'

# JLCPCB/LCSC part numbers, keyed by value (0603 R/C unless noted).  Basic first, then Preferred, then Extended.
LCSC = {
    # Basic
    '1k': 'C21190', '3.3k': 'C22978', '5.1k': 'C23186', '10k': 'C25804', '100k': 'C25803', '200k': 'C25811',
    '1n': 'C1588', '100n': 'C14663', '22u 25V': 'C12891', '47u 10V': 'C96123',        # 22u, 47u: 1206
    'AO3401A': 'C15127', '1N5819WS': 'C191023', 'P6SMB6.8CA': 'C78395', 'GREEN': 'C2297', 'D882': 'C9634',
    # Preferred (no extra fee either)
    'SMBJ20A': 'C19077575',
    # Extended (no Basic or Preferred part does the job)
    'USB-C': 'C165948', 'ON/OFF': 'C221841', '1.5A hold 33V': 'C18198333', '33u 1.6A': 'C354635',
    '5V,IN,GND,OUT,5V': 'C2979991', 'XRSUTFEE16-H1': 'C49451311',
}
NO_LCSC = ('HV 出力',)     # wire hole


def assign_lcsc(sheet):
    for p in sheet.parts:
        assert (p.value in LCSC) != (p.value in NO_LCSC), p.value
        p.lcsc = LCSC.get(p.value, '')


def V(s, lib, ref, val, top, fp, **kw):
    """2-pin part drawn vertically, pin 1 on top."""
    return s.sym(lib, ref, val, pin=('1', top), fp=fp, **kw)


def H(s, lib, ref, val, left, fp, **kw):
    """2-pin R/C/L drawn horizontally, pin 1 on the left."""
    return s.sym(lib, ref, val, rot=90, pin=('1', left), fp=fp, **kw)


# --------------------------------------------------------------------------- power
def power():
    s = Sheet('P_power', 'power.kicad_sch', 'A4', 'plasmatoy board02 P: 給電回路 (power board)', (
        'USB-C の 5V をそのまま 3 枚の共振基板へ配る。CC は 5.1k で 5V を要求するだけ (PD 交渉なし)',
        'J110/J120/J130: 5V, IN, GND, OUT, 5V。リング結合 A→B→C→A はこの基板の配線で作る',
        'SW101 は 5V 全体を切る'))
    s.gnd_name = 'GND_P'
    w = s.wire

    J1 = s.sym('Connector:USB_C_Receptacle_USB2.0_16P', 'J1', 'USB-C', at=(12, 30),
               fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', rp=(-2, -8.6), vp=(1.5, -8.6))
    w(J1['SH'], (9, 40), (12, 40))
    w(J1['A1'], (12, 40), (17, 40))
    s.gnd((12, 40))
    s.pwr('PWR_FLAG', (17, 40))
    s.nc(J1['A7'], J1['B7'], J1['A6'], J1['B6'], J1['A8'], J1['B8'])

    # CC pull-downs: ask the source for 5 V
    R1 = V(s, R, 'R1', '5.1k', (22, 26), F_R)
    w(J1['A5'], R1['1'])
    s.gnd(R1['2'])
    R2 = V(s, R, 'R2', '5.1k', (26, 27), F_R)
    w(J1['B5'], R2['1'])
    s.gnd(R2['2'])

    # VBUS: fuse, TVS, bulk cap
    w(J1['A4'], (20, 24), (20, 14), (22, 14))
    F1 = H(s, 'Device:Polyfuse', 'F1', '1.5A hold 33V', (22, 14), 'Fuse:Fuse_1812_4532Metric')
    w(F1['2'], (48, 14))
    s.label('VBUS', (29, 14))
    s.pwr('PWR_FLAG', (27, 14))
    D1 = s.sym('Device:D_TVS', 'D1', 'P6SMB6.8CA', rot=270, pin=('1', (32, 16)), fp='Diode_SMD:D_SMB',
               rp=(2.2, -0.55), vp=(3.0, 0.55))
    w((32, 14), (32, 16))
    s.gnd(D1['2'])
    C1 = V(s, C, 'C1', '22u 25V', (38.5, 16), F_C12)
    w((38.5, 14), (38.5, 16))
    s.gnd(C1['2'])

    # load switch: P-FET, gate pulled to source; SW101 pulls the gate low (ON)
    Q1 = s.sym('Transistor_FET:AO3401A', 'Q1', 'AO3401A', at=(50, 13), rot=270,
               fp='Package_TO_SOT_SMD:SOT-23', rp=(0, 2.4), vp=(0, 3.4))
    w((48, 14), Q1['2'])
    R3 = s.sym(R, 'R3', '100k', rot=180, pin=('2', (42, 7)), fp=F_R)
    C2 = s.sym(C, 'C2', '100n', rot=180, pin=('2', (46, 7)), fp=F_C)
    w(R3['1'], (42, 14))
    w(C2['1'], (46, 14))
    w((42, 7), (46, 7), (50, 7), (54, 7))
    w(Q1['1'], (50, 7))
    R4 = H(s, R, 'R4', '200k', (54, 7), F_R)
    SW1 = s.sym('Switch:SW_SPDT', 'SW1', 'ON/OFF', at=(61, 7), fp='Button_Switch_SMD:SW_SPDT_PCM12',
                rp=(0, -2.6), vp=(0, 2.6))
    w(R4['2'], SW1['2'])
    w(SW1['1'], (65, 6), (65, 8))
    s.gnd((65, 8))
    s.nc(SW1['3'])

    # switched 5 V: bulk cap, LED
    w(Q1['3'], (76, 14))
    s.label('+5V', (53.5, 14))
    for ref, x in (('C3', 55), ('C4', 60)):
        c = V(s, C, ref, '47u 10V', (x, 16), F_C12)
        w((x, 14), (x, 16))
        s.gnd(c['2'])
    R5 = V(s, R, 'R5', '1k', (65, 16), F_R)
    w((65, 14), (65, 16))
    D2 = s.sym('Device:LED', 'D2', 'GREEN', rot=90, pin=('2', R5['2']), fp='LED_SMD:LED_0805_2012Metric',
               rp=(2.4, -0.55), vp=(2.6, 0.55))
    s.gnd(D2['1'])

    # three outputs; OUT of each channel goes to IN of the next one
    J = []
    for n, y in enumerate((20, 31, 42), 1):
        j = s.sym(CONN5, 'J%d0' % n, '5V,IN,GND,OUT,5V', at=(92, y), fp=F_H5, rp=(0.5, -3.8), vp=(1.5, 3.8))
        w((76, y - 2), j['1'])
        w((76, y + 2), j['5'])
        w(j['3'], (88, y))
        s.gnd((88, y), rot=270)
        s.text('共振基板 %s へ' % 'ABC'[n - 1], (94, y), 1.5)
        J.append(j)
    w((76, 14), (76, 44))
    for a, b, x in ((0, 1, 80), (1, 2, 80), (2, 0, 83)):
        pa, pb = J[a]['4'], J[b]['2']
        w(pa, (x, pa[1]), (x, pb[1]), pb)

    s.text('USB-C 入力', (8, 20), 1.8)
    s.text('CC1/CC2 を 5.1k で GND へ: 5V を受けるだけの機器として認識させる', (20, 32), 1.5)
    s.text('電源スイッチ\nSW101 ON でゲートを GND へ → Q101 導通 (5V 全体を入切)', (40, 3.2), 1.5)
    s.text('リング結合: A の OUT → B の IN、B → C、C → A\n結合の抵抗とコンデンサは共振基板側にある', (44, 37), 1.5)
    s.text('このシートの GND は GND_P。基板を割ると他基板の GND とはピンヘッダ経由でのみつながる', (8, 46), 1.5)
    s.shift(8, 14)
    return s


# --------------------------------------------------------------------------- resonant
def resonant():
    s = Sheet('resonant', 'resonant.kicad_sch', 'A4', 'plasmatoy board02 A/B/C: 自励共振回路 (resonant board)', (
        '同じ回路を 3 枚 (A, B, C)。トランジスタ 1 個で 5V → 約 1.3kVrms',
        'J1: 5V, IN, GND, OUT, 5V。逆挿しでは IN と OUT が入れ替わるだけ (位相が崩れるが壊れない)',
        'HV 側は基板端。沿面距離を確保すること'))
    w = s.wire
    J1 = s.sym(CONN5, 'J1', '5V,IN,GND,OUT,5V', at=(16, 30), mirror='y', fp=F_H5, rp=(-1, -3.8), vp=(-1, 3.8))
    gy = 46                                             # ground rail
    # 5 V -> L1 -> primary start (pin 1)
    w(J1['5'], (20, 32), (20, 22), (40, 22))
    w(J1['1'], (20, 28))
    s.label('5V', (22, 22))
    C1 = V(s, C, 'C1', '47u 10V', (25, 24), F_C12)
    w((25, 22), C1['1'])
    w(C1['2'], (25, gy))
    L1 = H(s, L, 'L1', '33u 1.6A', (40, 22), 'Inductor_SMD:L_Cenker_CKCS6045')
    T1 = s.sym('board:XRSUTFEE16-H1', 'T1', 'XRSUTFEE16-H1', at=(52, 20), fp='board:XR_XRSUTFEE16-H1',
               rp=(0, -3.2), vp=(0, 3.4))
    w(L1['2'], T1['1'])
    s.nc(T1['6'])
    # primary end (pin 4) -> collector
    Q1 = s.sym('Transistor_BJT:Q_NPN_BCE', 'Q1', 'D882', at=(45, 36), fp='Package_TO_SOT_SMD:SOT-89-3',
               rp=(3.2, -0.6), vp=(3.2, 0.8))
    cx = Q1['2'][0]
    w(T1['4'], (cx, T1['4'][1]), Q1['2'])
    s.label('COL', (cx, 31), 90)
    w(Q1['3'], (cx, gy))
    # collector clamp
    D2 = s.sym('Device:D_Zener', 'D2', 'SMBJ20A', rot=270, pin=('1', (53, 31)), fp='Diode_SMD:D_SMB',
               rp=(2.2, -0.55), vp=(2.6, 0.55))
    w((cx, 29), (53, 29), (53, 31))
    w(D2['2'], (53, gy))
    # OUT: collector through R2
    R2 = H(s, R, 'R2', '10k', (40, 26), F_R)
    w(R2['2'], (cx, 26))
    w(R2['1'], (31, 26), (31, 31), J1['4'])
    s.label('OUT', (24, 31))
    # base node: bias, reverse clamp, coupling in, secondary low end
    by = Q1['1'][1]
    C2 = H(s, C, 'C2', '1n', (31, by), F_C)
    w(J1['2'], (28, 29), (28, by), C2['1'])
    s.label('IN', (24, 29))
    w(C2['2'], Q1['1'])
    R1 = V(s, R, 'R1', '3.3k', (38, 30), F_R)
    w((38, 22), R1['1'])
    w(R1['2'], (38, by))
    D1 = s.sym('Diode:1N5819WS', 'D1', '1N5819WS', rot=270, pin=('1', (40, 38)), fp='Diode_SMD:D_SOD-323',
               rp=(2.4, -0.55), vp=(2.8, 0.55))
    w((40, by), D1['1'])
    w(D1['2'], (40, gy))
    w(T1['8'], (59, T1['8'][1]), (59, 43), (36, 43), (36, by))
    s.label('BASE', (48, 43))
    # ground rail
    w(J1['3'], (22, 30), (22, gy), (53, gy))
    s.label('GND', (28, gy))
    # high voltage output
    J2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV 出力', at=(66, 18),
               fp='Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm', rp=(0.5, -1.5), vp=(4.6, 0), bom=False)
    w(T1['11'], J2['1'])
    s.label('HV', (58, 18))

    s.text('高電圧 約 1.3kVrms\n電極 (ガラス外面) へ', (63, 13.5), 1.5)
    s.text('二次の低圧端の電流がそのままベース電流になる\n(電極へ流れる電流の向きで Q01 が入切する = 自励)', (61, 36), 1.4)
    s.text('D02: コレクタの跳ね上がりを止める', (61, 31), 1.4)
    s.text('部品番号は下 2 桁で示す (R01 = R201, R301, R401)\n'
           'R01: ベースに少しだけ流して起動させる。小さくすると電圧が上がる (2.2k-10k で約 1550-1120Vrms)\n'
           'D01: 二次電流が負の半周期の逃げ道\n'
           'R02, C02: リング結合。前の基板のコレクタ → R02 → OUT → IN → C02 → ベース (反転した信号が入る)\n'
           'T01: 1-4 が一次 (12T, 28-45uH。残り半分の 4-6 は未使用), 8-11 が二次 (1350T)。11 を高圧端にする\n'
           '巻き始めは 1 と 8。1 を 5V 側、8 をベースにすると帰還が正になる (逆だと発振せず Q01 が約 2W で発熱する)', (14, 52), 1.4)
    return s


# --------------------------------------------------------------------------- root
def root(sheets):
    s = Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board02 全体図', (
        '1 枚の基板に 4 つの回路を面付けし、ミシン目で割って使う',
        'P: 給電 (1xx) / A,B,C: 自励共振 (2xx,3xx,4xx)',
        'board01 からの変更: 比較器・ドライバ・Pico をやめ、NPN 1 個の自励にした。制御基板 M は無い'))
    boxes = {'P_power': ((14, 16), (26, 40)), 'A_resonant': ((58, 14), (26, 11)),
             'B_resonant': ((58, 30), (26, 11)), 'C_resonant': ((58, 46), (26, 11))}
    for page, (name, file, suid) in enumerate(sheets, 2):
        at, size = boxes[name]
        s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
    s.text('給電回路 P\n\nUSB-C 5V / ヒューズ / スイッチ\n3 枚へ 5V を配る\nリング結合の配線 A→B→C→A', (15, 26), 1.5)
    for i, (n, y) in enumerate(zip('ABC', (14, 30, 46))):
        s.text('自励共振回路 %s\nNPN 1 個 + 昇圧トランス\n5V → 約 1.3kVrms' % n, (59, y + 3.5), 1.5)
        s.line((40, y + 5), (58, y + 5))
        s.text('J1%d0 - J%d01\n5V, IN, GND, OUT, 5V' % (i + 1, i + 2), (41, y + 7.5), 1.3)
        s.line((84, y + 5), (90, y + 5))
        s.text('HV → 電極 %s' % n, (85.5, y + 4), 1.4)
    s.line((8, 36), (14, 36))
    s.text('USB-C', (8, 35), 1.4)
    s.text('破線は基板間のピンヘッダ接続 (回路図上は別ネット。基板を割ってからケーブルで結ぶ)\n'
           '面付け:  P | A / B / C   (基板 board.kicad_pcb)', (14, 66), 1.5)
    return s


def main():
    gen_lib.main()
    P, RS = power(), resonant()
    for sh in (P, RS):
        assign_lcsc(sh)
    insts = [('P_power', P), ('A_resonant', RS), ('B_resonant', RS), ('C_resonant', RS)]
    sheets = [(name, sh.file, uid('sheetinst', name)) for name, sh in insts]
    RT = root(sheets)
    ru = RT.uuid
    write(os.path.join(OUT, 'board.kicad_sch'), RT.build([], ru, page='1'))
    write(os.path.join(OUT, 'power.kicad_sch'), P.build([('/%s/%s' % (ru, sheets[0][2]), 1)], ru))
    write(os.path.join(OUT, 'resonant.kicad_sch'),
          RS.build([('/%s/%s' % (ru, sheets[i][2]), i + 1) for i in (1, 2, 3)], ru))


if __name__ == '__main__':
    main()
