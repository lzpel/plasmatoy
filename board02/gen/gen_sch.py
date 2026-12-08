"""Generate the board02 schematics and the project-local library (one project, hierarchical, real wires).

  board.kicad_sch     root: block diagram
  power.kicad_sch     P  USB-C PD input, direct / buck output           (refs 1xx)
  control.kicad_sch   C  distribution, ring jumpers, oscillation lamps  (refs 2xx)
  resonant.kicad_sch  1/2/3 self-oscillating board, one file used three times (refs 3xx/4xx/5xx)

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
from sexp import S, Sym, dump  # noqa: E402

schlib.EXTRA_LIBS['board'] = os.path.join(OUT, 'board.kicad_sym')
schlib.NS = uuid.UUID('6f1f2a52-7d0e-4c55-9d5c-20261208bb03')
schlib.DATE, schlib.REV = '2026-12-08', '2.0'
gen_lib.OUT = OUT

R, C, L = 'Device:R', 'Device:C', 'Device:L'
F_R, F_C = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
F_C08, F_C12 = 'Capacitor_SMD:C_0805_2012Metric', 'Capacitor_SMD:C_1206_3216Metric'
F_L = 'Inductor_SMD:L_Sunlord_MWSA0605S'
F_C18 = 'Capacitor_SMD:C_1808_4520Metric'
F_LED, F_SOD = 'LED_SMD:LED_0805_2012Metric', 'Diode_SMD:D_SOD-123'
CONN5, F_H5 = 'Connector_Generic:Conn_01x05', 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
SOCK5, F_S5 = 'Connector:Conn_01x05_Socket', 'Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical'      # control board side
F_S6 = 'Connector_PinSocket_2.54mm:PinSocket_2x03_P2.54mm_Vertical'
CONN2, F_H2 = 'Connector_Generic:Conn_01x02', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
F_HV = 'board:ScrewTerminal_M3_Pad6.0'

# JLCPCB/LCSC part numbers, keyed by value (0603 R/C unless noted).  Basic first, then Preferred, then Extended.
LCSC = {
    # Basic
    '1k': 'C21190', '2.2k': 'C4190', '4.7k': 'C23162', '5.1k': 'C23186', '6.8k': 'C23212', '10k': 'C25804',
    '22k': 'C31850', '27k': 'C22967', '47k': 'C25819', '100k': 'C25803',
    '47p': 'C1671', '1n': 'C1588', '10n': 'C57112', '100n': 'C14663', '1u 50V': 'C15849',
    '1u 50V X7R': 'C28323', '10u 50V': 'C13585', '22u 25V': 'C12891',                  # 0805, 1206, 1206
    'AO3401A': 'C15127', '2N7002': 'C8545', 'SS34': 'C8678', '1N5819WS': 'C191023', '1N4148W': 'C81598', 'GREEN': 'C2297',
    # Preferred (no extra fee either)
    'D882H': 'C41375123', 'SMBJ33A': 'C19077586', 'SMBJ12A': 'C19077565', 'BZT52C5V1': 'C19077401', 'BZT52C10': 'C19077408',
    'TPS54331DR': 'C9865',
    # Extended (no Basic or Preferred part does the job)
    '10p 3kV': 'C47345148',                                                            # 1808 C0G; second source C915821
    'CH224A': 'C42459160', 'USB-C': 'C165948', 'POWER': 'C431540', '9V/5V': 'C431540', '2A hold 30V': 'C960026',
    '33u 3A': 'C408470', 'V+,IN,GND,OUT,V+': 'C492404', 'V+,-,GND,-,V+': 'C492404',
    'V+,IN,GND,OUT,V+ (F)': 'C50950', 'V+,-,GND,-,V+ (F)': 'C50950', 'V+': 'C492401', 'OUT / IN (F)': 'C2897404',
    'XRSUTFEE16-H1': 'C49451311',
}
NO_LCSC = ('HV', 'HV GND')     # M3 screw terminals (bare pads)


# --------------------------------------------------------------------------- project library
def ic(name, ref, fp, desc, left, right, w=5, ds=''):
    """Rectangle symbol. left/right: (number, name, type, row); rows are 2 u (5.08 mm) apart from the top."""
    rows = max(p[3] for p in left + right)
    h = rows * 2.54 / 2
    x = w * 2.54
    g = S('symbol', name + '_0_1', S('rectangle', S('start', -x, h + 2.54), S('end', x, -h - 2.54),
                                     S('stroke', S('width', 0.254), S('type', Sym('default'))), S('fill', S('type', Sym('background')))))
    u = S('symbol', name + '_1_1')
    for side, pins in ((-1, left), (1, right)):
        for num, pn, typ, row in pins:
            u.append(S('pin', Sym(typ), Sym('line'), S('at', side * (x + 2.54), round(h - row * 2.54, 3), 0 if side < 0 else 180), S('length', 2.54),
                       S('name', pn, gen_lib.font()), S('number', num, gen_lib.font())))
    p = gen_lib.prop
    return S('symbol', name, S('pin_names', S('offset', 1.016)), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')),
             p('Reference', ref, 0, h + 5.08), p('Value', name, 0, -h - 5.08), p('Footprint', fp, 0, 0, True), p('Datasheet', ds, 0, 0, True),
             p('Description', desc, 0, 0, True), g, u)


def library():
    gen_lib.main()                        # footprint and library tables
    lib = S('kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'), S('generator_version', '9.0'), gen_lib.symbol())
    lib.append(ic('CH224A', 'U', 'Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm', 'USB PD sink controller, CFG1 resistor sets the voltage (6.8k = 9 V)',
                  [('1', 'VHV', 'power_in', 0), ('7', 'CC1', 'bidirectional', 2), ('6', 'CC2', 'bidirectional', 4),
                   ('5', 'DM', 'bidirectional', 6), ('4', 'DP', 'bidirectional', 8)],
                  [('8', 'VBUS', 'input', 0), ('9', 'CFG1', 'input', 2), ('2', 'CFG2', 'input', 4), ('3', 'CFG3', 'bidirectional', 6),
                   ('10', 'PG', 'open_collector', 7), ('11', 'GND', 'power_in', 8)]))
    lib.append(ic('TPS54331', 'U', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', '3 A, 570 kHz buck converter, 3.5-28 V in',
                  [('2', 'VIN', 'power_in', 0), ('3', 'EN', 'input', 2), ('4', 'SS', 'passive', 4), ('6', 'COMP', 'passive', 6)],
                  [('1', 'BOOT', 'passive', 0), ('8', 'PH', 'power_out', 2), ('5', 'VSENSE', 'input', 4), ('7', 'GND', 'power_in', 6)],
                  ds='https://www.ti.com/lit/ds/symlink/tps54331.pdf'))
    write(os.path.join(OUT, 'board.kicad_sym'), lib)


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


def dio(s, lib, ref, val, top, fp, up=True):
    """Diode drawn vertically; up: cathode (pin 1) on top, else anode (pin 2) on top."""
    return s.sym(lib, ref, val, rot=270 if up else 90, pin=('1' if up else '2', top), fp=fp,
                 rp=(2.0, -0.55), vp=(1.3 + schlib._tw(val) / 2, 0.55))


# --------------------------------------------------------------------------- power
def power():
    s = Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy board02 P: 給電回路 (power board)', (
        'USB PD で 9V を要求し、断られたら 5V のまま使う。出力 V+ は直結 (9V か 5V) または 5V に降圧',
        'SW101 = 全体の入切、SW102 = 直結 / 5V 降圧。切 / 入 / 入 + 5V 降圧 の 3 通り',
        'J102 は共振基板と同じ 5 ピン。この基板を共振基板 1 枚に直結して単体試験できる'))
    s.gnd_name = 'GND_P'
    w = s.wire
    bus = 14                                            # VBUS rail

    J1 = s.sym('Connector:USB_C_Receptacle_USB2.0_16P', 'J1', 'USB-C', at=(12, 30),
               fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', rp=(-2, -8.6), vp=(1.5, -8.6))
    w(J1['SH'], (9, 40), (12, 40))
    w(J1['A1'], (12, 40), (17, 40))
    s.gnd((12, 40))
    s.pwr('PWR_FLAG', (17, 40))
    s.nc(J1['A8'], J1['B8'])

    # VBUS: fuse, TVS (the only bulk cap is C4 at the buck: a USB sink may show about 10 uF before the PD contract)
    w(J1['A4'], (20, 24), (20, bus), (22, bus))
    F1 = H(s, 'Device:Polyfuse', 'F1', '2A hold 30V', (22, bus), 'Fuse:Fuse_1812_4532Metric')
    w(F1['2'], (76, bus))
    s.label('VBUS', (26, bus))
    s.pwr('PWR_FLAG', (30, bus))
    D1 = dio(s, 'Device:D_Zener', 'D1', 'SMBJ12A', (33, 16), 'Diode_SMD:D_SMB')
    w((33, bus), (33, 16))
    s.gnd(D1['2'])

    # PD sink controller
    U1 = s.sym('board:CH224A', 'U1', 'CH224A', at=(36, 30), fp='Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm', rp=(0, 6.2), vp=(0, 7.2))
    w(J1['A5'], (24, J1['A5'][1]), (24, U1['7'][1]), U1['7'])
    w(J1['B5'], (23, J1['B5'][1]), (23, U1['6'][1]), U1['6'])
    for a, b, pin, x in (('A7', 'B7', '5', 22), ('A6', 'B6', '4', 21)):       # D-, D+: both rows joined
        ya, yb = J1[a][1], J1[b][1]
        w(J1[a], (19, ya), (19, yb))
        w(J1[b], (x, yb), (x, U1[pin][1]), U1[pin])
    vx = U1['1'][0] - 1
    w(U1['1'], (vx, U1['1'][1]), (vx, 22), (43, 22))
    w((43, 22), (43, U1['8'][1]), U1['8'])
    w((43, bus), (43, 22))
    C2 = V(s, C, 'C2', '1u 50V', (50, 24), F_C)
    w((43, 22), (50, 22), (50, 24))
    s.gnd(C2['2'])
    R1 = V(s, R, 'R1', '6.8k', (46, 29), F_R)
    w(U1['9'], (46, U1['9'][1]), (46, 29))
    s.gnd(R1['2'])
    s.nc(U1['2'], U1['3'], U1['10'])
    w(U1['11'], (44, U1['11'][1]), (44, 36))
    s.gnd((44, 36))

    # lamp: VBUS above about 7.5 V
    R2 = V(s, R, 'R2', '1k', (54, 16), F_R)
    w((54, bus), (54, 16))
    D2 = dio(s, 'Device:LED', 'D2', 'GREEN', (54, 20), F_LED, up=False)
    w(R2['2'], D2['2'])
    D3 = dio(s, 'Device:D_Zener', 'D3', 'BZT52C5V1', (54, 25), F_SOD)
    w(D2['1'], D3['1'])
    s.gnd(D3['2'])

    # switches: SW1 power, SW2 direct / buck.  They only carry signals.
    w((62, bus), (62, 26), (64, 26))
    SW1 = s.sym('Switch:SW_SPDT', 'SW1', 'POWER', pin=('2', (64, 26)), fp='Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02', rp=(0, -2.6), vp=(0, 2.6))
    s.nc(SW1['3'])
    w(SW1['1'], (71, SW1['1'][1]), (71, 26), (73, 26))
    s.label('ON', (71, 25.5), 0)
    SW2 = s.sym('Switch:SW_SPDT', 'SW2', '9V/5V', pin=('2', (73, 26)), fp='Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02', rp=(0, -2.6), vp=(0, 2.6))
    dy, by = SW2['1'][1], SW2['3'][1]
    # direct path
    w(SW2['1'], (83, dy))
    s.label('DIRECT', (79, dy))
    Q1 = s.sym('Transistor_FET:2N7002', 'Q1', '2N7002', pin=('1', (83, dy)), fp='Package_TO_SOT_SMD:SOT-23', rp=(3, -0.6), vp=(3.4, 0.6))
    R3 = V(s, R, 'R3', '100k', (80.5, 27), F_R)
    w((80.5, dy), (80.5, 27))
    s.gnd(R3['2'])
    s.gnd(Q1['2'])
    qx = Q1['3'][0]
    R5 = V(s, R, 'R5', '47k', (qx, 18), F_R)
    w(R5['2'], Q1['3'])
    Q2 = s.sym('Transistor_FET:AO3401A', 'Q2', 'AO3401A', at=(qx + 2, 13), rot=270, fp='Package_TO_SOT_SMD:SOT-23', rp=(0, -2.2), vp=(0, -1.2))
    gx = Q2['1'][0]
    w((76, bus), Q2['2'])
    # gate network sits above the rail
    R4 = s.sym(R, 'R4', '100k', rot=180, pin=('1', (74, 12)), fp=F_R)
    C3 = s.sym(C, 'C3', '100n', rot=180, pin=('1', (79, 12)), fp=F_C)
    w((74, bus), (74, 12))
    w((79, bus), (79, 12))
    top = R4['2'][1] - 1
    w(R4['2'], (74, top), (79, top), (gx, top), (gx + 5, top))
    w(C3['2'], (79, top))
    w(Q2['1'], (gx, top))
    w((gx + 5, top), (gx + 5, 17), (qx, 17), (qx, 18))
    # output rail
    ox = 130
    w(Q2['3'], (ox, bus))
    s.label('V+', (gx + 8, bus))

    # buck
    byr = 46                                            # buck rail (VBUS)
    w((60, bus), (60, byr), (84, byr))
    for ref, val, x, fp in (('C4', '10u 50V', 64, F_C12), ('C5', '100n', 70, F_C)):
        c = V(s, C, ref, val, (x, byr + 2), fp)
        w((x, byr), (x, byr + 2))
        s.gnd(c['2'])
    U2 = s.sym('board:TPS54331', 'U2', 'TPS54331DR', pin=('2', (84, byr)), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(-3.5, -4.7), vp=(2, -4.7))
    en = U2['3']
    w(SW2['3'], (78, by), (78, 34))
    s.label('BUCK', (78, 33), 90)
    R6 = V(s, R, 'R6', '47k', (78, 34), F_R)
    w(R6['2'], (78, en[1]), en)
    R7 = V(s, R, 'R7', '22k', (78, en[1] + 1), F_R)
    w((78, en[1]), R7['1'])
    s.gnd(R7['2'])
    s.label('EN', (80, en[1]))
    C7 = V(s, C, 'C7', '10n', (82, U2['4'][1] + 5), F_C)
    w(U2['4'], (82, U2['4'][1]), C7['1'])
    s.gnd(C7['2'])
    cy = U2['6'][1]
    w(U2['6'], (83, cy), (83, cy + 2.5), (86, cy + 2.5), (86, cy + 4))
    R8 = V(s, R, 'R8', '22k', (86, cy + 4), F_R)
    C8 = V(s, C, 'C8', '10n', (86, R8['2'][1] + 1), F_C)
    w(R8['2'], C8['1'])
    s.gnd(C8['2'])
    C9 = V(s, C, 'C9', '47p', (91, cy + 4), F_C)
    w((86, cy + 2.5), (91, cy + 2.5), (91, cy + 4))
    s.gnd(C9['2'])
    gx2 = U2['7'][0] + 1
    w(U2['7'], (gx2, U2['7'][1]), (gx2, U2['7'][1] + 1))
    s.gnd((gx2, U2['7'][1] + 1))
    bx = U2['1'][0] + 3
    phy = U2['8'][1]
    C6 = H(s, C, 'C6', '100n', (bx, U2['1'][1]), F_C)
    w(U2['1'], C6['1'])
    px = C6['2'][0] + 1
    w(C6['2'], (px, U2['1'][1]), (px, phy))
    w(U2['8'], (px, phy), (px + 3, phy))
    s.label('PH', (bx, phy))
    D4 = dio(s, 'Device:D_Schottky', 'D4', 'SS34', (px, phy + 2), 'Diode_SMD:D_SMA')
    w((px, phy), D4['1'])
    s.gnd(D4['2'])
    L1 = H(s, L, 'L1', '33u 3A', (px + 6, phy), F_L)
    w((px + 3, phy), L1['1'])
    vo = px + 12
    w(L1['2'], (vo, phy), (ox, phy))
    w((ox, bus), (ox, phy))
    # feedback
    fy = U2['5'][1]
    R9 = V(s, R, 'R9', '27k', (vo, phy + 1), F_R)
    w((vo, phy), R9['1'])
    fb = R9['2'][1] + 1
    R10 = V(s, R, 'R10', '5.1k', (vo, fb + 1), F_R)
    w(R9['2'], R10['1'])
    s.gnd(R10['2'])
    fx = U2['5'][0] + 3
    w(U2['5'], (fx, fy), (fx, fb + 3.5), (vo - 2, fb + 3.5), (vo - 2, fb), (vo, fb))
    s.label('FB', (fx + 1, fb + 3.5))
    for ref, x in (('C10', vo + 5), ('C11', vo + 10)):
        c = V(s, C, ref, '22u 25V', (x, phy + 2), F_C12)
        w((x, phy), c['1'])
        s.gnd(c['2'])
    # output: lamp and connector
    R11 = V(s, R, 'R11', '2.2k', (ox - 8, 16), F_R)
    w((ox - 8, bus), R11['1'])
    D5 = dio(s, 'Device:LED', 'D5', 'GREEN', (ox - 8, 20), F_LED, up=False)
    w(R11['2'], D5['2'])
    s.gnd(D5['1'])
    J2 = s.sym(CONN5, 'J2', 'V+,-,GND,-,V+', at=(ox + 8, 24), fp=F_H5, rp=(0.5, -3.8), vp=(0, 3.8))
    w((ox, 22), J2['1'])
    w((ox, 26), J2['5'])
    w(J2['3'], (ox + 3, 24))
    s.gnd((ox + 3, 24), rot=270)
    s.nc(J2['2'], J2['4'])
    s.text('制御基板 C へ\n(または共振基板へ直結)', (ox + 1, 18), 1.5)

    s.text('USB-C 入力', (8, 20), 1.8)
    s.text('PD 交渉: R101 = 6.8k で 9V を要求\n9V を出せない電源なら 5V のまま', (28, 41), 1.5)
    s.text('D102 は VBUS が約 7V を超えると点く\n= 9V の交渉に成功した', (48, 5.5), 1.5)
    s.text('SW101: 全体の入切   SW102: 直結 / 5V 降圧', (61, 20), 1.5)
    s.text('直結: Q102 が VBUS をそのまま V+ へ出す', (gx - 8, 3.5), 1.5)
    s.text('5V 降圧: VSENSE = 0.8V, V+ = 0.8 x (1 + 27k/5.1k) = 5.04V\n入力が 5V のときは降圧できず約 4.5V になる', (92, 41.5), 1.5)
    s.text('このシートの GND は GND_P。基板を割ると他基板の GND とはピンヘッダ経由でのみつながる', (8, 68), 1.5)
    s.shift(8, 8)
    return s


# --------------------------------------------------------------------------- control
def control():
    s = Sheet('C_control', 'control.kicad_sch', 'A4', 'plasmatoy board02 C: 制御回路 (control board, マイコンなし)', (
        'V+ を 3 枚へ配り、OUT と IN の結線を J202 のジャンパ線で選ぶ。5 ピンはメス (F)',
        'OUT1-IN2, OUT2-IN3, OUT3-IN1 を結ぶと輪 (120 度ずつ)。何も挿さなければ各自で発振する',
        'バースト制御を足すときは V+ ジャンパの位置に P-FET を入れる'))
    s.gnd_name = 'GND_C'
    w = s.wire
    J1 = s.sym(SOCK5, 'J1', 'V+,-,GND,-,V+ (F)', at=(8, 12), mirror='y', fp=F_S5, rp=(-1, -3.8), vp=(-2, 7))
    w(J1['1'], (14, 10))
    w(J1['5'], (12, 14), (12, 10))
    w(J1['3'], (11, 12), (11, 17))
    s.gnd((11, 17))
    s.pwr('PWR_FLAG', (11, 16), rot=90)
    s.nc(J1['2'], J1['4'])
    s.pwr('PWR_FLAG', (14, 10))
    w((14, 10), (31, 10))
    s.label('V+', (15, 10))
    w((31, 10), (31, 44))
    ys = (12, 29, 46)
    for n, y in enumerate(ys, 1):
        jp = s.sym(CONN2, 'J%d0' % n, 'V+', at=(37, y - 2), mirror=None, fp=F_H2, rp=(1.6, -0.2), vp=(1.6, 1.0))
        a, b = jp['1'], jp['2']
        w((31, a[1]), a)
        j = s.sym(SOCK5, 'J%d1' % n, 'V+,IN,GND,OUT,V+ (F)', at=(70, y), fp=F_S5, rp=(0.5, -3.8), vp=(0, 3.8))
        w(b, (34, b[1]), (34, y + 1), (40, y + 1), (40, j['1'][1]), j['1'])
        w((64, j['1'][1]), (64, j['5'][1]), j['5'])
        s.label('V%d' % n, (42, j['1'][1]))
        w(j['3'], (66, y))
        s.gnd((66, y), rot=270)
        s.text('共振基板 %d へ' % n, (72, y), 1.5)
        # oscillation lamp on OUT
        oy = j['4'][1]
        w(j['4'], (61, oy), (61, y + 4))
        w((61, y + 4), (59, y + 4))
        s.label('OUT%d' % n, (62, oy))
        d = s.sym('Diode:1N4148W', 'D%d0' % n, '1N4148W', pin=('2', (59, y + 4)), fp=F_SOD, rp=(0, -1.2), vp=(0, 1.2))
        k = d['1'][0] - 1
        c = V(s, C, 'C%d0' % n, '100n', (k, y + 6), F_C)
        w(d['1'], (k, y + 4), c['1'])
        s.gnd(c['2'])
        r = H(s, R, 'R%d0' % n, '4.7k', (k - 5, y + 4), F_R)
        w((k, y + 4), r['2'])
        z = dio(s, 'Device:D_Zener', 'D%d1' % n, 'BZT52C10', (k - 7, y + 5), F_SOD)
        w(r['1'], (k - 7, y + 4), z['1'])
        e = dio(s, 'Device:LED', 'D%d2' % n, 'GREEN', (k - 7, y + 9), F_LED, up=False)
        w(z['2'], e['2'])
        s.gnd(e['1'])
        # OUT and IN go to the patch socket on the right
        w((61, y + 4), (61, y + 6), (89 + n, y + 6), (89 + n, 27 + n), (94, 27 + n))
        w(j['2'], (58, y - 1), (58, y - 5), (102 + n, y - 5), (102 + n, 27 + n), (99, 27 + n))
        s.label('IN%d' % n, (62, y - 1))
    J2 = s.sym('Connector_Generic:Conn_02x03_Odd_Even', 'J2', 'OUT / IN (F)', pin=('1', (94, 28)), fp=F_S6, rp=(1.5, -2.0), vp=(1.5, 2.2))
    assert [J2[k] for k in '123456'] == [(94, 28), (99, 28), (94, 29), (99, 29), (94, 30), (99, 30)], [J2[k] for k in '123456']
    for n in (1, 2, 3):
        s.label('OUT%d' % n, (92.5, 27 + n))
        s.label('IN%d' % n, (99.5, 27 + n))
    s.text('発振表示: OUT の山が約 13V を超えると点く\n(発振していないと OUT は V+ のまま動かず、点かない)', (8, 22), 1.3)
    s.text('V+ ジャンパ:\n外すとその枚だけ止まる。\n電流計やバースト用の\nスイッチもここに入れる', (8, 28), 1.3)
    s.text('J202 (オス-オスのジャンパ線を挿す):\n何も挿さない = 3 枚が独立に自励\n輪 = OUT1-IN2, OUT2-IN3, OUT3-IN1\n2 枚 = OUT1-IN2, OUT2-IN1', (8, 38), 1.3)
    s.text('電源のコンデンサは給電基板の C110, C111 と共振基板の 1uF だけで足りる (計算)', (8, 6), 1.3)
    s.shift(5, 3)
    return s


# --------------------------------------------------------------------------- resonant
def resonant():
    s = Sheet('resonant', 'resonant.kicad_sch', 'A4', 'plasmatoy board02 1/2/3: 自励共振回路 (resonant board)', (
        '同じ回路を 3 枚。NPN トランジスタ 1 個で 5V → 約 1.5kVrms (9V はトランスが飽和するおそれ)',
        'J1: V+, IN, GND, OUT, V+。逆挿しでは IN と OUT が入れ替わるだけ (壊れない)',
        'HV 側は基板端。沿面距離を確保すること'))
    w = s.wire
    J1 = s.sym(CONN5, 'J1', 'V+,IN,GND,OUT,V+', at=(14, 30), mirror='y', fp=F_H5, rp=(-1, -3.8), vp=(1, 3.8))
    gy = 46                                             # ground rail
    w(J1['5'], (19, 32), (19, 22), (40, 22))
    w(J1['1'], (19, 28))
    s.label('V+', (20, 22))
    C1 = V(s, C, 'C1', '1u 50V X7R', (24, 24), F_C08)
    w((24, 22), C1['1'])
    w(C1['2'], (24, gy))
    L1 = H(s, L, 'L1', '33u 3A', (40, 22), F_L)
    T1 = s.sym('board:XRSUTFEE16-H1', 'T1', 'XRSUTFEE16-H1', at=(52, 20), fp='board:XR_XRSUTFEE16-H1', rp=(0, -3.2), vp=(0, 3.4))
    w(L1['2'], T1['1'])
    s.nc(T1['6'])
    Q1 = s.sym('Transistor_BJT:Q_NPN_BCE', 'Q1', 'D882H', at=(45, 36), fp='Package_TO_SOT_SMD:SOT-89-3', rp=(3.2, -0.6), vp=(3.2, 0.8))
    cx = Q1['2'][0]
    w(T1['4'], (cx, T1['4'][1]), Q1['2'])
    s.label('COL', (cx, 31), 90)
    w(Q1['3'], (cx, gy))
    D2 = dio(s, 'Device:D_Zener', 'D2', 'SMBJ33A', (53, 31), 'Diode_SMD:D_SMB')
    w((cx, 29), (53, 29), D2['1'])
    w(D2['2'], (53, gy))
    # OUT: collector through R2 (already inverted against the base)
    R2 = H(s, R, 'R2', '1k', (40, 26), F_R)
    w(R2['2'], (cx, 26))
    w(R2['1'], (31, 26), (31, 31), J1['4'])
    s.label('OUT', (22, 31))
    # base node: bias, reverse clamp, weak input, secondary low end
    by = Q1['1'][1]
    R3 = H(s, R, 'R3', '10k', (28, by), F_R)
    C2 = H(s, C, 'C2', '1n', (32, by), F_C)
    w(J1['2'], (27, 29), (27, by), R3['1'])
    s.label('IN', (22, 29))
    w(R3['2'], C2['1'])
    w(C2['2'], Q1['1'])
    R1 = V(s, R, 'R1', '2.2k', (38, 30), F_R)
    w((38, 22), R1['1'])
    w(R1['2'], (38, by))
    D1 = dio(s, 'Diode:1N5819WS', 'D1', '1N5819WS', (40, 38), 'Diode_SMD:D_SOD-323')
    w((40, by), D1['1'])
    w(D1['2'], (40, gy))
    w(T1['8'], (62, T1['8'][1]), (62, 43), (36, 43), (36, by))
    s.label('BASE', (47, 43))
    w(J1['3'], (21, 30), (21, gy), (72, gy))
    s.label('GND', (26, gy))
    # high voltage output, two M3 screw terminals
    J2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(76, 18), fp=F_HV, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
    w(T1['11'], J2['1'])
    s.label('HV', (60, 18))
    # 6.7 pF across the output (3 in series x 2): keeps the base current up while the tube is still dark
    for x, refs in ((64.5, ('C3', 'C5', 'C7')), (69, ('C4', 'C6', 'C8'))):
        y = 18
        for r in refs:
            c = V(s, C, r, '10p 3kV', (x, y + 1.5), F_C18)
            w((x, y), c['1'])
            y = c['2'][1] + 0.5
            w(c['2'], (x, y))
        w((x, y), (x, gy))
    w((64.5, 23), (69, 23))
    w((64.5, 28), (69, 28))
    J3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(76, 24), fp=F_HV, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
    w(J3['1'], (72, 24), (72, gy))

    s.text('高圧出力 (2 本)\n約 1.5kVrms (点灯前はピーク 4kV)', (72, 13), 1.5)
    s.text('二次の低圧端の電流がそのままベース電流になる\n(電極へ流れる電流の向きで Q01 が入切する = 自励)', (62.5, 49), 1.3)
    s.text('部品番号は下 2 桁で示す (R01 = R301, R401, R501)\n'
           'R01: ベースに少しだけ流して起動させる。大きくすると電圧も発熱も下がる (4.7k で約 1480Vrms)\n'
           'D01: 二次電流が負の半周期の逃げ道    D02: コレクタの跳ね上がりを約 38V で止める (Q01 は 70V 品)\n'
           'R02: コレクタの波形を取り出す (OUT)。コレクタはベースと逆に動くので、OUT は 180 度反転済み\n'
           'R03, C02: IN を弱く混ぜる。開放なら何も起きず、単独で自励する\n'
           'C03-C08: 点灯前の電極は 1-3pF しかなく、そのままでは発振しない。6.7pF を足してベース電流を確保する (10pF 3kV の 3 直列 x 2)\n'
           'C01: 1uF に抑える。大きくすると V+ を切ってもすぐ止まらず、バーストできない\n'
           'T01: 1-4 が一次 (12T, 28-45uH。残り半分の 4-6 は未使用), 8-11 が二次 (1350T)。11 を高圧端にする\n'
           '巻き始めは 1 と 8。1 を V+ 側、8 をベースにすると帰還が正になる (逆だと発振せず Q01 が発熱する)', (12, 54), 1.3)
    return s


# --------------------------------------------------------------------------- root
def root(sheets):
    s = Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board02 全体図', (
        '1 枚の基板に 5 つの回路を面付けし、ミシン目で割って使う',
        'P: 給電 (1xx) / C: 制御 (2xx) / 1,2,3: 自励共振 (3xx,4xx,5xx)',
        '方針: notes/20261208-回路設計方針2.md'))
    boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)),
             'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
    for page, (name, file, suid) in enumerate(sheets, 2):
        at, size = boxes[name]
        s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
    s.text('給電回路 P\n\nUSB-C, PD で 9V を要求\n切 / 入 / 入 + 5V 降圧', (13, 31), 1.5)
    s.text('制御回路 C\n(マイコンなし)\n\nV+ を 3 枚へ配る\nV+ ジャンパ (枚ごとの入切)\nIN/OUT ソケット (輪の結線)\n発振表示 LED', (45, 30), 1.5)
    for i, y in enumerate((14, 30.5, 47)):
        s.text('自励共振回路 %d\nNPN 1 個 + 昇圧トランス\n5V → 約 1.5kVrms' % (i + 1), (79, y + 4), 1.5)
        s.line((64, y + 5), (78, y + 5))
        s.text('J2%d1 - J%d01\nV+, IN, GND, OUT, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.2)
        s.line((100, y + 5), (104, y + 5))
        s.text('HV %d\n(2 本)' % (i + 1), (101, y + 7), 1.3)
    s.line((32, 34), (44, 34))
    s.text('J102 - J201\nV+, -, GND, -, V+', (32.5, 36.5), 1.2)
    s.line((6, 34), (12, 34))
    s.text('USB-C', (6, 33), 1.4)
    s.text('破線は基板間のピンヘッダ接続 (回路図上は別ネット。基板を割ってからケーブルで結ぶ)\n'
           '5 ピンは全部同じ並びなので、P を共振基板へ直結しても動く (単体試験用)\n\n'
           '面付け (board.kicad_pcb):\n  C C 1 1\n  C C 2 2\n  C C 3 3\n  C C P P', (12, 66), 1.5)
    return s


def main():
    library()
    P, CT, RS = power(), control(), resonant()
    for sh in (P, CT, RS):
        assign_lcsc(sh)
    insts = [('P_power', P), ('C_control', CT), ('R1', RS), ('R2', RS), ('R3', RS)]
    sheets = [(name, sh.file, uid('sheetinst', name)) for name, sh in insts]
    RT = root(sheets)
    ru = RT.uuid
    write(os.path.join(OUT, 'board.kicad_sch'), RT.build([], ru, page='1'))
    write(os.path.join(OUT, 'power.kicad_sch'), P.build([('/%s/%s' % (ru, sheets[0][2]), 1)], ru))
    write(os.path.join(OUT, 'control.kicad_sch'), CT.build([('/%s/%s' % (ru, sheets[1][2]), 2)], ru))
    write(os.path.join(OUT, 'resonant.kicad_sch'), RS.build([('/%s/%s' % (ru, sheets[i][2]), i + 1) for i in (2, 3, 4)], ru))


if __name__ == '__main__':
    main()
