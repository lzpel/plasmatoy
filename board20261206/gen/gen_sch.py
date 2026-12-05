"""Generate the plasmatoy schematics (one project, hierarchical, real wires).

  board.kicad_sch     root: block diagram
  power.kicad_sch     P  power board      (refs 1xx)
  control.kicad_sch   M  control board    (refs 2xx)
  resonant.kicad_sch  A/B/C resonant board, one file used three times (refs 3xx/4xx/5xx)

All coordinates are in grid units (1 u = 2.54 mm).
"""
import os
import schlib
from schlib import Sheet, uid, write

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
schlib.EXTRA_LIBS['board'] = os.path.join(OUT, 'board.kicad_sym')

R, C, CP, L = 'Device:R', 'Device:C', 'Device:C_Polarized', 'Device:L'
F_R, F_C = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
F_C12 = 'Capacitor_SMD:C_1206_3216Metric'
F_H5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical_SMD_Pin1Left'
F_H3 = 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical_SMD_Pin1Left'
CONN5 = 'Connector_Generic:Conn_01x05'


def V(s, lib, ref, val, top, fp, **kw):
    """2-pin part drawn vertically, pin 1 on top."""
    return s.sym(lib, ref, val, pin=('1', top), fp=fp, **kw)


def Vr(s, lib, ref, val, top, fp, **kw):
    """2-pin part drawn vertically, pin 2 on top."""
    return s.sym(lib, ref, val, rot=180, pin=('2', top), fp=fp, **kw)


def H(s, lib, ref, val, left, fp, **kw):
    """2-pin R/C/L drawn horizontally, pin 1 on the left."""
    return s.sym(lib, ref, val, rot=90, pin=('1', left), fp=fp, **kw)


def Hr(s, lib, ref, val, left, fp, **kw):
    """2-pin R/C/L drawn horizontally, pin 2 on the left."""
    return s.sym(lib, ref, val, rot=270, pin=('2', left), fp=fp, **kw)


# --------------------------------------------------------------------------- power
def power():
    s = Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy P: 給電回路 (power board)', (
        'USB-C PD で 9V を要求。5V しか来ないときは昇圧して 9V を作る',
        '出力 J102: 9V, GND, 5V, GND, 9V (逆挿ししても同じ並び)',
        'SW101 は 9V だけを切る。5V は常時出力'))
    s.gnd_name = 'GND_P'
    w = s.wire

    J1 = s.sym('Connector:USB_C_Receptacle_USB2.0_16P', 'J1', 'USB-C', at=(12, 30),
               fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', rp=(-2, -8.6), vp=(1.5, -8.6))
    w(J1['SH'], (9, 40), (12, 40))
    w(J1['A1'], (12, 40), (17, 40))
    s.gnd((12, 40))
    s.pwr('PWR_FLAG', (17, 40))
    s.nc(J1['A8'], J1['B8'])

    # VBUS input, fuse, TVS, bulk cap
    w(J1['A4'], (20, 24), (20, 14), (22, 14))
    H(s, 'Device:Polyfuse', 'F1', '3A hold 16V', (22, 14), 'Fuse:Fuse_1812_4532Metric')
    w((25, 14), (66, 14))
    s.label('VBUS', (61, 14))
    s.pwr('PWR_FLAG', (31, 14))
    D1 = s.sym('Device:D_TVS', 'D1', 'SMAJ12CA', rot=270, pin=('1', (28, 16)), fp='Diode_SMD:D_SMA',
               rp=(2.2, -0.55), vp=(3.0, 0.55))
    w((28, 14), (28, 16))
    s.gnd(D1['2'])
    C1 = V(s, C, 'C1', '22u 25V', (34, 16), F_C12)
    w((34, 14), (34, 16))
    s.gnd(C1['2'])

    # CH224K PD sink
    U1 = s.sym('Interface_USB:CH224K', 'U1', 'CH224K', at=(40, 30),
               fp='Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm', rp=(-2.6, -3.6), vp=(2.4, 3.6))
    R8 = V(s, R, 'R8', '10k', (40, 15), F_R)
    w((40, 14), (40, 15))
    w(R8['2'], U1['8'])
    R1 = V(s, R, 'R1', '1k', (46, 15), F_R)
    w((46, 14), (46, 15))
    w(R1['2'], (46, 22), (41, 22), U1['1'])
    w((46, 22), (49, 22), (52, 22))
    s.pwr('PWR_FLAG', (49, 22))
    C2 = V(s, C, 'C2', '1u', (52, 22), F_C)
    s.gnd(C2['2'])
    w(J1['A5'], (32, 26), (32, 28), U1['7'])
    w(J1['B5'], (31, 27), (31, 29), U1['6'])
    w(J1['A7'], (19, 29), (19, 30))
    w(J1['B7'], (19, 30), (30, 30), (30, 31), U1['5'])
    w(J1['A6'], (19, 31), (19, 32))
    w(J1['B6'], (19, 32), U1['4'])
    w(U1['11'], (40, 35))
    s.gnd((40, 35))
    w(U1['9'], (48, 30))
    R2 = V(s, R, 'R2', '6.8k (9V)', (48, 30), F_R)
    s.gnd(R2['2'])
    s.nc(U1['2'], U1['3'])
    D3 = s.sym('Device:LED', 'D3', 'GREEN (PD OK)', pin=('1', (48, 28)), fp='LED_SMD:LED_0603_1608Metric',
               rp=(0, -1.4), vp=(1.5, 1.5))
    w(U1['10'], D3['1'])
    R3 = Hr(s, R, 'R3', '1k', (54, 28), F_R)
    w(D3['2'], R3['2'])
    w(R3['1'], (59, 28), (59, 26))
    s.pwr('+5V', (59, 26), '+5V_P')

    # boost converter (only works when VBUS < 9 V; when PD gives 9 V it just passes through L/D)
    U2 = s.sym('Regulator_Switching:MT3608', 'U2', 'MT3608', at=(72, 24),
               fp='Package_TO_SOT_SMD:SOT-23-6', rp=(-1.6, -2.6), vp=(2.6, 2.6))
    w((66, 14), (66, 23), U2['5'])
    w((66, 23), (66, 25), U2['4'])
    w((66, 14), (68, 14))
    L1 = H(s, L, 'L1', '6.8u 4A', (68, 14), 'Inductor_SMD:L_Bourns_SRP5030T')
    w(L1['2'], (78, 14), (80, 14))
    s.label('SW', (73, 14))
    w(U2['1'], (78, 23), (78, 14))
    D2 = s.sym('Device:D_Schottky', 'D2', 'SS34', rot=180, pin=('2', (80, 14)), fp='Diode_SMD:D_SMA')
    w(D2['1'], (110, 14))
    s.label('V9_RAW', (87, 14))
    R4 = V(s, R, 'R4', '51k', (86, 16), F_R)
    w((86, 14), (86, 16))
    R5 = V(s, R, 'R5', '3.6k', (86, 21), F_R)
    w(R4['2'], (86, 20), R5['1'])
    w(U2['3'], (80, 25), (80, 20), (86, 20))
    s.gnd(R5['2'])
    w(U2['2'], (72, 28))
    s.gnd((72, 28))
    for ref, x in (('C3', 92), ('C4', 97)):
        c = V(s, C, ref, '22u 25V', (x, 16), F_C12)
        w((x, 14), (x, 16))
        s.gnd(c['2'])

    # 9 V load switch: P-FET, gate pulled to source; SW101 pulls the gate low (ON)
    Q1 = s.sym('Transistor_FET:AO3401A', 'Q1', 'AO3401A', at=(112, 13), rot=270,
               fp='Package_TO_SOT_SMD:SOT-23', rp=(0, 2.4), vp=(0, 3.4))
    R6 = Vr(s, R, 'R6', '100k', (102, 7), F_R)
    C5 = Vr(s, C, 'C5', '100n', (107, 7), F_C)
    w(R6['1'], (102, 14))
    w(C5['1'], (107, 14))
    w((102, 7), (107, 7), (112, 7), (116, 7))
    w(Q1['1'], (112, 7))
    R7 = H(s, R, 'R7', '200k', (116, 7), F_R)
    SW1 = s.sym('Switch:SW_SPDT', 'SW1', '9V ON/OFF', at=(123, 7), fp='Button_Switch_SMD:SW_SPDT_PCM12',
                rp=(0, -2.6), vp=(0, 2.6))
    w(R7['2'], SW1['2'])
    w(SW1['1'], (127, 6), (127, 8))
    s.gnd((127, 8))
    s.nc(SW1['3'])

    # output header
    J2 = s.sym(CONN5, 'J2', '9V,GND,5V,GND,9V', at=(126, 24), fp=F_H5, rp=(0.5, -3.8), vp=(3, 3.8))
    w(Q1['3'], (118, 14), (118, 22), J2['1'])
    s.label('+9V', (114.5, 14))
    w((118, 22), (118, 26), J2['5'])
    for p in ('2', '4'):
        x, y = J2[p]
        w((x, y), (122, y))
        s.gnd((122, y), rot=270)

    # 5 V LDO straight from VBUS (5 V in -> ~4.4 V out; 9 V in -> 5.0 V out)
    U3 = s.sym('Regulator_Linear:MCP1703Ax-500xxMB', 'U3', 'MCP1703A-5002E/MB', at=(78, 38),
               fp='Package_TO_SOT_SMD:SOT-89-3', rp=(0, -3.2), vp=(0, -2.2))
    w((66, 25), (66, 38), U3['2'])
    C6 = V(s, C, 'C6', '1u 25V', (70, 38), F_C)
    s.gnd(C6['2'])
    s.gnd(U3['1'])
    w(U3['3'], (86, 38), (92, 38), (120, 38), (120, 24), J2['3'])
    C7 = V(s, C, 'C7', '1u', (86, 38), F_C)
    s.gnd(C7['2'])
    w((92, 38), (92, 37))
    s.pwr('+5V', (92, 37), '+5V_P')

    s.text('USB-C 入力', (8, 20), 1.8)
    s.text('PD 交渉: CFG1=6.8k で 9V を要求\nPG は 9V 成立で Low (D103 点灯)', (36, 38.5), 1.5)
    s.text('昇圧 5V→9V\nVout = 0.6V x (1 + 51k/3.6k) = 9.1V\n入力が 9V のときは L101/D102 を素通し', (66, 30.5), 1.5)
    s.text('9V 出力スイッチ\nSW101 ON でゲートを GND へ → Q101 導通', (100, 3.2), 1.5)
    s.text('5V: VBUS から直接 (二度変換しない)', (70, 44.5), 1.5)
    s.text('このシートの GND は GND_P。基板を割ると他基板の GND とはピンヘッダ経由でのみつながる', (8, 48), 1.5)
    s.shift(12, 24)
    return s


# --------------------------------------------------------------------------- control
def control():
    s = Sheet('M_control', 'control.kicad_sch', 'A3', 'plasmatoy M: 制御回路 (control board)', (
        'Pico 未搭載・未起動でも U203/U204 の既定発振で 3ch とも全開 (ノーマリーホワイト)',
        'Pico が GP16-21 を出力にすると 4.7k 越しの既定信号を上書きする',
        'J202-J204: OUT_A, GND, SENSE, GND, OUT_B (逆挿しは位相が 180 度反転するだけ)'))
    s.gnd_name = 'GND_M'
    w = s.wire

    # ---- Pico
    U1 = s.sym('MCU_Module:RaspberryPi_Pico', 'U1', 'Raspberry Pi Pico', at=(30, 87),
               fp='Module:RaspberryPi_Pico_SMD', rp=(-7, -14.8), vp=(5.5, 14.8))
    s.nc(*[U1[str(n)] for n in (1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 19, 20, 30, 37, 35, 36, 40)])
    s.gnd(U1['3'])
    w(U1['33'], (41, 96), (41, 97))
    R21 = V(s, R, 'R21', '0R', (41, 97), F_R)
    s.gnd(R21['2'])

    # ---- UART header
    J5 = s.sym('Connector_Generic:Conn_01x03', 'J5', 'UART TX,GND,RX', at=(8, 94), mirror='y', fp=F_H3,
               rp=(-1, -2.8), vp=(-1, 2.8))
    w(J5['1'], U1['16'])
    w(J5['3'], (15, 95), (15, 94), U1['17'])
    w(J5['2'], (12, 94))
    s.gnd((12, 94), rot=90)

    # ---- power input
    J1 = s.sym(CONN5, 'J1', '9V,GND,5V,GND,9V', at=(6, 40), mirror='y', fp=F_H5, rp=(-1, -3.8), vp=(-1, 3.8))
    for p in ('2', '4'):
        x, y = J1[p]
        w((x, y), (10, y))
        s.gnd((10, y), rot=90)
    w(J1['1'], (12, 38), (12, 30), (37, 30))
    w(J1['5'], (12, 42), (12, 38))
    C1 = V(s, CP, 'C1', '100u 25V', (17, 30), 'Capacitor_SMD:CP_Elec_6.3x7.7')
    s.gnd(C1['2'])
    C2 = V(s, C, 'C2', '10u 25V', (22, 30), F_C12)
    s.gnd(C2['2'])
    R20 = V(s, R, 'R20', '2.2k', (27, 30), F_R)
    D10 = s.sym('Device:LED', 'D10', 'RED (9V)', rot=90, pin=('2', R20['2']), fp='LED_SMD:LED_0603_1608Metric',
                rp=(2.4, -0.55), vp=(3.0, 0.55))
    s.gnd(D10['1'])
    s.pwr('+9V', (32, 30), '+9V_M')
    s.pwr('PWR_FLAG', (37, 30))
    D1 = s.sym('Device:D_Schottky', 'D1', 'B5819W', rot=180, pin=('2', (22, 40)), fp='Diode_SMD:D_SOD-123')
    w(J1['3'], (14, 40), (16, 40), D1['2'])
    s.pwr('PWR_FLAG', (16, 40))
    s.label('+5V', (17.5, 40))
    w(D1['1'], (28, 40), (28, 44), U1['39'])
    w((28, 44), (33, 44), (36, 44))
    s.label('VSYS', (28.5, 44))
    s.pwr('PWR_FLAG', (33, 44))
    C3 = V(s, C, 'C3', '10u 25V', (36, 44), F_C12)
    s.gnd(C3['2'])
    U2 = s.sym('Regulator_Linear:MCP1700x-330xxTT', 'U2', 'MCP1700-3302E/TT', at=(19, 48),
               fp='Package_TO_SOT_SMD:SOT-23', rp=(0, -3.2), vp=(0, -2.2))
    w((14, 40), (14, 48), U2['3'])
    w((14, 48), (14, 50))
    C4 = V(s, C, 'C4', '1u', (14, 50), F_C)
    s.gnd(C4['2'])
    s.gnd(U2['1'])
    w(U2['2'], (24, 48), (24, 50))
    C5 = V(s, C, 'C5', '1u', (24, 50), F_C)
    s.gnd(C5['2'])
    w((24, 48), (24, 46))
    s.pwr('+3V3', (24, 46), '+3V3_M')

    # ---- default oscillator: Schmitt RC (2f) -> /2 -> DEF_P / DEF_N
    U3 = s.sym('74xGxx:SN74LVC1G14DBV', 'U3', 'SN74LVC1G14', at=(20, 14),
               fp='Package_TO_SOT_SMD:SOT-23-5', rp=(1.5, -2.4), vp=(2.5, 2.4))
    s.pwr('+3V3', U3['5'], '+3V3_M')
    s.gnd(U3['3'])
    R4 = Hr(s, R, 'R4', '6.8k', (19, 6), F_R)
    RV1 = s.sym('Device:R_Potentiometer_Trim', 'RV1', '20k', rot=270, pin=('1', (16, 6)),
                fp='Potentiometer_SMD:Potentiometer_Bourns_3314J_Vertical', rp=(0, -1.5), vp=(2.2, 1.6))
    w(R4['2'], RV1['1'])
    w(RV1['3'], (11, 6), (11, 9), (11, 14), U3['2'])
    w(RV1['2'], (14.5, 9), (11, 9))
    w((11, 14), (11, 16))
    C6 = V(s, C, 'C6', '1n C0G', (11, 16), F_C)
    s.gnd(C6['2'])
    U4 = s.sym('74xGxx:74LVC2G74', 'U4', 'SN74LVC2G74', at=(38, 13),
               fp='Package_SO:VSSOP-8_2.3x2mm_P0.5mm', rp=(-3, -4.6), vp=(3.4, 4.6))
    w(U3['4'], (27, 14), U4['1'])
    w((27, 14), (27, 6), R4['1'])
    s.pwr('+3V3', U4['8'], '+3V3_M')
    s.gnd(U4['4'])
    w(U4['7'], (31, 11))
    w(U4['6'], (31, 15), (31, 11), (31, 9))
    s.pwr('+3V3', (31, 9), '+3V3_M')
    w(U4['3'], (45, 15), (51, 15), (51, 90))                 # DEF_N bus
    w((45, 15), (45, 20), (29, 20), (29, 12), U4['2'])       # D = ~Q
    w(U4['5'], (54, 11), (54, 88))                           # DEF_P bus
    s.label('DEF_P', (46, 11))
    s.label('DEF_N', (46.5, 15))
    w(U1['29'], (54, 88))                                    # GP22 watches DEF_P
    for ref, x, y in (('C7', 2, 12), ('C8', 6.5, 12)):
        s.pwr('+3V3', (x, y), '+3V3_M')
        c = V(s, C, ref, '100n', (x, y), F_C)
        s.gnd(c['2'])

    # ---- three identical channels
    PX, NX = 54, 51
    rows = (
        # yr, A source, B source, Pico A pin, B pin, ADC pin, trunks, refs
        (24, PX, NX, ('21', 41), ('22', 42), ('31', 46), dict(ra='R5', rb='R6', u='U5', ca='C10', cb='C11',
                                                          ri='R11', j='J2', rs='R14', d='D3', cs='C16')),
        (56, NX, PX, ('24', 43), ('25', 44), ('32', 47), dict(ra='R7', rb='R8', u='U6', ca='C12', cb='C13',
                                                          ri='R12', j='J3', rs='R15', d='D4', cs='C17')),
        (88, PX, NX, ('26', None), ('27', None), ('34', 45), dict(ra='R9', rb='R10', u='U7', ca='C14', cb='C15',
                                                              ri='R13', j='J4', rs='R16', d='D5', cs='C18')),
    )
    for n, (yr, asrc, bsrc, pa, pb, padc, r) in enumerate(rows, 1):
        ya, yb, ys, yl = yr - 2, yr - 1, yr + 12, yr + 18
        U = s.sym('Driver_Motor:DRV8871DDA', r['u'], 'DRV8871', at=(72, yr),
                  fp='Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias',
                  rp=(-2.6, -3.6), vp=(2.8, 3.6))
        for (pin, tx), y, upin in ((pa, ya, '3'), (pb, yb, '2')):
            p = U1[pin]
            if tx is None:
                w(p, U[upin])
            else:
                w(p, (tx, p[1]), (tx, y), U[upin])
        s.label('CH%d_A' % n, (64, ya))
        s.label('CH%d_B' % n, (64, yb + 1.5 - 1.5))
        # default drive through 4.7k
        RA = H(s, R, r['ra'], '4.7k', (57, ya - 3), F_R)
        w((asrc, ya - 3), RA['1'])
        w(RA['2'], (62, ya - 3), (62, ya))
        RB = H(s, R, r['rb'], '4.7k', (57, yb + 3), F_R)
        w((bsrc, yb + 3), RB['1'])
        w(RB['2'], (63, yb + 3), (63, yb))
        # supply + decoupling
        w(U['5'], (72, yr - 9), (72, yr - 10))
        s.pwr('+9V', (72, yr - 10), '+9V_M')
        w((66, yr - 9), (72, yr - 9), (77, yr - 9))
        ca = V(s, C, r['ca'], '100n 50V', (66, yr - 9), F_C)
        s.gnd(ca['2'])
        cb = V(s, C, r['cb'], '10u 25V', (77, yr - 9), F_C12)
        s.gnd(cb['2'])
        w(U['1'], (72, yr + 5))
        s.gnd((72, yr + 5))
        w(U['4'], (79, yr + 2))
        ri = V(s, R, r['ri'], '22k (2.9A)', (79, yr + 2), F_R)
        s.gnd(ri['2'])
        # output header
        J = s.sym(CONN5, r['j'], 'A,GND,SENSE,GND,B', at=(92, yr), fp=F_H5, rp=(0.5, -3.8), vp=(3, 3.8))
        w(U['6'], J['1'])
        s.label('OUT%d_A' % n, (79.5, ya))
        s.label('OUT%d_B' % n, (79.5, yb))
        w(U['8'], (84, yb), (84, yr + 2), J['5'])
        for p in ('2', '4'):
            x, y = J[p]
            w((x, y), (88, y))
            s.gnd((88, y), rot=270)
        # current sense: series R, clamp to 3V3/GND, filter, ADC
        RS = Hr(s, R, r['rs'], '10k', (80, ys), F_R)
        w(J['3'], (86, yr), (86, ys), RS['1'])
        s.label('SENSE%d' % n, (83.5, ys))
        D = s.sym('Diode:BAT54S', r['d'], 'BAT54S', rot=90, pin=('3', (74, ys)),
                  fp='Package_TO_SOT_SMD:SOT-23', rp=(-3.2, -0.55), vp=(-3.6, 0.55))
        w(RS['2'], (76, ys), D['3'])
        s.pwr('+3V3', D['2'], '+3V3_M')
        s.gnd(D['1'])
        tx = padc[1]
        p = U1[padc[0]]
        w((76, ys), (76, yl), (tx, yl), (tx, p[1]), p)
        s.label('ADC%d' % (n - 1), (62, yl))
        cs = V(s, C, r['cs'], '100n', (60, yl), F_C)
        s.gnd(cs['2'])

    s.text('既定発振器 (Pico 無しでも動く)\nU203: 2f の RC 発振, RV201 で f を調整\nU204: 1/2 分周で duty 50% の相補出力', (4, 22.5), 1.5)
    s.text('電源入力 (給電基板 J102 から)', (4, 27), 1.8)
    s.text('ロジック用 3.3V', (13, 56), 1.5)
    T = ('ピン割り当て (Pico)\n'
         '  GP16/17 = CH1 A/B (PWM slice 0)\n'
         '  GP18/19 = CH2 A/B (PWM slice 1)\n'
         '  GP20/21 = CH3 A/B (PWM slice 2)\n'
         '  GP22    = DEF_P 監視 (既定クロックの位相・周波数を読む)\n'
         '  GP26-28 = ADC0-2 = 各チャンネルの二次電流ピーク\n'
         '  GP12/13 = UART0 TX/RX (J205)\n'
         '\n'
         '既定の位相\n'
         '  CH1: A=DEF_P B=DEF_N\n'
         '  CH2: A=DEF_N B=DEF_P (逆相)\n'
         '  CH3: A=DEF_P B=DEF_N\n'
         '\n'
         '動作\n'
         '  周波数 = 全体の電圧つまみ (共振からの離調)\n'
         '  バースト = チャンネルごとの明るさ\n'
         '  位相 = 放電の場所\n'
         '  DRV8871 は IN1=IN2=Low が 1ms 続くとスリープ (復帰 50us)\n'
         '\n'
         'このシートの GND は GND_M')
    s.text(T, (104, 30), 1.6)
    s.shift(5, 2)
    return s


# --------------------------------------------------------------------------- resonant
def resonant():
    s = Sheet('resonant', 'resonant.kicad_sch', 'A4', 'plasmatoy A/B/C: 共振回路 (resonant board)', (
        '同じ回路を 3 枚 (A, B, C)。9V 矩形波 → 約 1.5kV 交流',
        'J1: AC_A, GND, SENSE, GND, AC_B',
        'HV 側は基板端。沿面距離を確保すること'))
    w = s.wire
    J1 = s.sym(CONN5, 'J1', 'A,GND,SENSE,GND,B', at=(20, 30), mirror='y', fp=F_H5, rp=(-1, -3.8), vp=(-1, 3.8))
    C1 = H(s, C, 'C1', '10u 25V X7R', (32, 28), F_C12)
    w(J1['1'], C1['1'])
    s.label('AC_A', (27, 28))
    T1 = s.sym('board:FL2810-1L', 'T1', 'FL2810-1L 1:100', at=(42, 30), fp='board:Coilcraft_FL2810',
               rp=(0, -3.2), vp=(0, 3.4))
    w(C1['2'], T1['2'])
    s.label('PRI_A', (35.5, 28))
    w(J1['5'], T1['4'])
    s.label('AC_B', (28, 32))
    s.nc(T1['3'])
    # ground
    w(J1['2'], (24, 29), (24, 31), (24, 44))
    w(J1['4'], (24, 31))
    w((24, 44), (54, 44), (60, 44), (73, 44), (79, 44))
    s.label('GND', (30, 44))
    # high voltage output
    J2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV 出力', at=(58, 28),
               fp='Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm', rp=(0.5, -1.5), vp=(4.6, 0), bom=False)
    w(T1['7'], (50, 28), J2['1'])
    s.label('HV', (46, 28))
    w((50, 28), (50, 29))
    C2 = V(s, C, 'C2', '22p 3kV C0G', (50, 29), 'Capacitor_SMD:C_1808_4520Metric', dnp=True)
    # secondary low end: current sense
    D2 = s.sym('Diode:BAT54J', 'D2', 'BAT54J', rot=180, pin=('2', (66, 32)), fp='Diode_SMD:D_SOD-323F')
    w(T1['6'], C2['2'], (54, 32), (60, 32), D2['2'])
    s.label('SEC_LO', (46, 32))
    w((54, 32), (54, 34))
    R1 = V(s, R, 'R1', '330', (54, 34), 'Resistor_SMD:R_0805_2012Metric')
    w(R1['2'], (54, 44))
    D1 = s.sym('Diode:SMAJ5.0CA', 'D1', 'SMAJ5.0CA', rot=270, pin=('1', (60, 34)), fp='Diode_SMD:D_SMA',
               rp=(2.2, -0.55), vp=(3.2, 0.55))
    w((60, 32), (60, 34))
    w(D1['2'], (60, 44))
    R3 = H(s, R, 'R3', '1k', (84, 32), F_R)
    w(D2['1'], (73, 32), (79, 32), R3['1'])
    s.label('PEAK', (70, 32))
    for ref, val, x in (('C3', '100n', 73), ('R2', '100k', 79)):
        c = V(s, C if ref[0] == 'C' else R, ref, val, (x, 34), F_C if ref[0] == 'C' else F_R)
        w((x, 32), (x, 34))
        w(c['2'], (x, 44))
    w(J1['3'], (26, 30), (26, 22), (89, 22), (89, 32), R3['2'])
    s.label('SENSE', (40, 22))

    s.text('一次: 9V フルブリッジ矩形波。C1 で直流分を除く', (26, 37), 1.5)
    s.text('高電圧 約 1.5kV 交流\n電極 (ガラス外面) へ', (56, 24.5), 1.5)
    s.text('二次の低圧端で電流を測る\nR1: 電流→電圧, D1: 過電圧保護\nD2/C3/R2: ピーク検波, R3: 出力保護', (62, 47), 1.5)
    s.text('C2 は未実装 (共振周波数を下げたいときに実装)\n共振は二次インダクタンスと電極・トランスの容量で決まる', (26, 51), 1.5)
    s.text('T1: 2-4 が一次 (35uH, 3 は中点で未使用), 6-7 が二次。7 が高圧端', (26, 55), 1.5)
    return s


# --------------------------------------------------------------------------- root
def root(sheets):
    s = Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy 基板 20261206 全体図', (
        '1 枚の基板に 5 つの回路を面付けし、ミシン目で割って使う',
        'P: 給電 (1xx) / M: 制御 (2xx) / A,B,C: 共振 (3xx,4xx,5xx)',
        '基板間は 2.54mm 5 ピンヘッダ。どれも逆挿ししても壊れない並び'))
    boxes = {
        'P_power': ((10, 16), (22, 44)),
        'M_control': ((44, 16), (24, 44)),
        'A_resonant': ((80, 16), (24, 12)),
        'B_resonant': ((80, 32), (24, 12)),
        'C_resonant': ((80, 48), (24, 12)),
    }
    for page, (name, file, suid) in enumerate(sheets, 2):
        at, size = boxes[name]
        s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
    s.text('給電回路 P\n\nUSB-C PD 9V 要求\n5V なら 9V へ昇圧\n5V は VBUS から直接\nスイッチは 9V のみ', (11, 24), 1.6)
    s.text('制御回路 M\n\nRaspberry Pi Pico\n既定発振器 (Pico 無しで全開)\nH ブリッジ DRV8871 x3\n位相・バースト・周波数を制御\n電流検出を ADC で読む', (45, 24), 1.6)
    for n, y in (('A', 16), ('B', 32), ('C', 48)):
        s.text('共振回路 %s\n9V 矩形波 → 約 1.5kV\n電極 %s へ' % (n, n), (81, y + 4), 1.6)
        s.line((68, y + 6), (80, y + 6))
        s.line((104, y + 6), (110, y + 6))
        s.text('HV', (106, y + 5), 1.5)
    s.line((2, 38), (10, 38))
    s.text('USB-C', (3, 37), 1.5)
    s.line((32, 38), (44, 38))
    s.text('J102 - J201\n9V, GND, 5V, GND, 9V', (32.5, 41), 1.3)
    s.text('J202 - J301\nJ203 - J401\nJ204 - J501\nOUT_A, GND, SENSE, GND, OUT_B', (44, 61.5), 1.3)
    s.text('破線は基板間のピンヘッダ接続 (回路図上は別ネット。基板を割ってからケーブルかヘッダで結ぶ)\n'
           '面付け:  P | M | A / B / C   (基板 board.kicad_pcb)', (10, 66), 1.5)
    return s


def main():
    P, M, RS = power(), control(), resonant()
    insts = [('P_power', P, 1), ('M_control', M, 2),
             ('A_resonant', RS, 3), ('B_resonant', RS, 4), ('C_resonant', RS, 5)]
    sheets = [(name, sh.file, uid('sheetinst', name)) for name, sh, _ in insts]
    RT = root(sheets)
    ru = RT.uuid
    write(os.path.join(OUT, 'board.kicad_sch'), RT.build([], ru, page='1'))
    write(os.path.join(OUT, 'power.kicad_sch'), P.build([('/%s/%s' % (ru, sheets[0][2]), 1)], ru))
    write(os.path.join(OUT, 'control.kicad_sch'), M.build([('/%s/%s' % (ru, sheets[1][2]), 2)], ru))
    write(os.path.join(OUT, 'resonant.kicad_sch'),
          RS.build([('/%s/%s' % (ru, sheets[i][2]), i + 1) for i in (2, 3, 4)], ru))


if __name__ == '__main__':
    main()
