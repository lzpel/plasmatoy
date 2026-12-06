"""Generate the board01 schematics (one project, hierarchical, real wires).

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
CONN5, CONN3 = 'Connector_Generic:Conn_01x05', 'Connector_Generic:Conn_01x03'
F_SO8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
F_DRV = 'Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm'


# JLCPCB/LCSC part numbers, keyed by value (0603 R/C unless noted).  Basic first, then Preferred, then Extended.
LCSC = {
    # Basic
    '0R': 'C21189', '1k': 'C21190', '2.2k': 'C4190', '4.7k': 'C23162', '5.1k': 'C23186', '22k': 'C31850',
    '47k': 'C25819', '100k': 'C25803', '200k': 'C25811', '330': 'C17630',            # 330: 0805
    '1n': 'C1588', '10n': 'C57112', '100n': 'C14663', '1u': 'C15849',
    '10u 50V': 'C13585', '22u 25V': 'C12891', '47u 10V': 'C96123',                   # 1206
    'AO3401A': 'C15127', 'B5819W': 'C8598', '1N5819WS': 'C191023', 'P6SMB6.8CA': 'C78395',
    'XC6206P332MR': 'C5446', 'LM393': 'C7955', 'GREEN': 'C2297',
    # Extended (no Basic or Preferred part does the job)
    'USB-C': 'C165948', 'ON/OFF': 'C221841', '3A hold 16V': 'C883162', 'DRV8838': 'C86667', '10u 3A': 'C189932',
    '10k': 'C36376', '5V,GND,5V': 'C2883760', 'A,GND,SENSE,GND,B': 'C2979991', 'XRSUTFEE16-H1': 'C49451311',
}
NO_LCSC = ('Raspberry Pi Pico', 'HV 出力', '22p 3kV C0G')     # soldered by hand / wire hole / not fitted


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
    s = Sheet('P_power', 'power.kicad_sch', 'A4', 'plasmatoy board01 P: 給電回路 (power board)', (
        'USB-C の 5V をそのまま出す。CC は 5.1k で 5V を要求するだけ (PD 交渉なし)',
        '出力 J102: 5V, GND, 5V (逆挿ししても同じ並び)',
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
    F1 = H(s, 'Device:Polyfuse', 'F1', '3A hold 16V', (22, 14), 'Fuse:Fuse_1812_4532Metric')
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

    # switched 5 V: bulk cap, LED, output header
    w(Q1['3'], (70, 14))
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
    J2 = s.sym(CONN3, 'J2', '5V,GND,5V', at=(76, 24), fp=F_H3, rp=(0.5, -2.8), vp=(1.8, 2.8))
    w((70, 14), (70, 23), J2['1'])
    w((70, 23), (70, 25), J2['3'])
    w(J2['2'], (72, 24))
    s.gnd((72, 24), rot=270)

    s.text('USB-C 入力', (8, 20), 1.8)
    s.text('CC1/CC2 を 5.1k で GND へ: 5V を受けるだけの機器として認識させる', (20, 32), 1.5)
    s.text('電源スイッチ\nSW101 ON でゲートを GND へ → Q101 導通 (5V 全体を入切)', (40, 3.2), 1.5)
    s.text('このシートの GND は GND_P。基板を割ると他基板の GND とはピンヘッダ経由でのみつながる', (8, 44), 1.5)
    s.shift(12, 24)
    return s


# --------------------------------------------------------------------------- control
BX = 66                       # left edge (port column) of the channel blocks
BY = {1: 6, 2: 41, 3: 76}     # top of each channel block
# port rows inside a block
ROW = dict(adc=10, vlim=11, run=12, sout=19, sprev=20, mute=23, rev=24, q=25)


def channel(s, n):
    """One channel block. Returns nothing; ports end at x = BX on the rows in ROW."""
    x0, y0 = BX, BY[n]
    w = s.wire
    P = lambda x, y: (x0 + x, y0 + y)
    k = n * 10                # channel refs: R10..R19, C10..C15, D10, U10, U11, J10
    Rn = lambda i: 'R%d' % (k + i)
    Cn = lambda i: 'C%d' % (k + i)

    # ---- output header and driver
    J = s.sym(CONN5, 'J%d' % k, 'A,GND,SENSE,GND,B', at=P(88, 17), fp=F_H5, rp=(0.5, -3.8), vp=(3, 3.8))
    U = s.sym('Driver_Motor:DRV8838', 'U%d' % k, 'DRV8838', at=P(67, 17), fp=F_DRV, rp=(2.6, -4.2), vp=(3.2, 4.2))
    w(U['2'], J['1'])
    w(U['3'], P(78, 16), P(78, 19), J['5'])
    for p in ('2', '4'):
        x, y = J[p]
        w((x, y), (x - 2, y))
        s.gnd((x - 2, y), rot=270)
    s.gnd(U['4'])
    # VM = 5 V
    w(U['1'], P(67, 7))
    s.pwr('+5V', P(67, 7), '+5V_M')
    w(P(67, 8), P(74, 8))
    c = V(s, C, Cn(0), '10u 50V', P(74, 8), F_C12)
    s.gnd(c['2'])
    # VCC = 3.3 V
    w(U['8'], P(66, 9), P(62, 9))
    c = V(s, C, Cn(1), '100n', P(62, 9), F_C)
    s.gnd(c['2'])
    w(P(64, 9), P(64, 8))
    s.pwr('+3V3', P(64, 8), '+3V3_M')
    # nSLEEP high
    w(U['7'], P(56, 18))
    s.pwr('+3V3', P(56, 18), '+3V3_M', rot=90)

    # ---- SENSE trunk along the top of the block
    w(J['3'], P(81, 17), P(81, 0), P(10, 0), P(10, 14))

    # ---- limiter: peak detector -> comparator B -> RUN
    D = s.sym('Diode:1N5819WS', 'D%d' % k, '1N5819WS', rot=180, pin=('2', P(16, 5)), fp='Diode_SMD:D_SOD-323')
    w(P(16, 0), D['2'])
    CB_ = s.sym('Comparator:LM393', 'U%d' % (k + 1), 'LM393', at=P(47, 6), mirror='x', unit=2, fp=F_SO8,
                rp=(1.5, -2.6), vp=(2.6, 2.6))
    w(D['1'], P(26, 5))
    c = V(s, C, Cn(5), '1n', P(22, 5), F_C)
    s.gnd(c['2'])
    r = H(s, R, Rn(6), '4.7k', P(26, 5), F_R)
    w(r['2'], CB_['6'])
    r = V(s, R, Rn(7), '4.7k', P(32, 5), F_R)
    s.gnd(r['2'])
    r = V(s, R, Rn(8), '100k', P(35, 2), F_R)
    s.pwr('+3V3', r['1'], '+3V3_M')
    w(P(38, 5), P(38, ROW['adc']), P(0, ROW['adc']))                      # ADC = peak / 2
    w(CB_['5'], P(40, 7), P(40, ROW['vlim']), P(0, ROW['vlim']))            # VLIM (shared)
    w(CB_['7'], P(55, 6), P(55, 16), U['5'])                                # RUN -> EN (open collector)
    r = s.sym(R, Rn(9), '2.2k', rot=180, pin=('1', P(55, 6)), fp=F_R)
    s.pwr('+3V3', r['2'], '+3V3_M')
    w(P(55, ROW['run']), P(0, ROW['run']))

    # ---- feedback: SENSE -> 1.65 V bias -> comparator A -> PH
    r = H(s, R, Rn(0), '2.2k', P(12, 14), F_R)
    w(P(10, 14), r['1'])
    c = H(s, C, Cn(3), '10n', P(17, 14), F_C)
    w(r['2'], c['1'])
    CA_ = s.sym('Comparator:LM393', 'U%d' % (k + 1), 'LM393', at=P(47, 15), unit=1, fp=F_SO8,
                rp=(1.5, -2.6), vp=(2.6, 2.6))
    w(c['2'], CA_['3'])
    r = V(s, R, Rn(1), '2.2k', P(23, 14), F_R)
    s.pwr('+3V3', r['2'], 'VMID_M', rot=180)
    w(CA_['1'], U['6'])
    r = s.sym(R, 'R4%d' % n, '2.2k', rot=180, pin=('1', P(58, 15)), fp=F_R)   # pull-up, LM393 is open collector
    s.pwr('+3V3', r['2'], '+3V3_M')
    w(P(52, 15), P(52, ROW['q']), P(0, ROW['q']))                           # Q -> Pico
    w(P(21, 14), P(21, ROW['sout']), P(0, ROW['sout']))                     # S -> next channel

    # ---- coupling into the inverting input
    w(CA_['2'], P(42, 16), P(42, 22))
    r = H(s, R, Rn(2), '47k', P(38, 18), F_R, rp=(-1.3, -1.0), vp=(1.3, -1.0))
    w(r['2'], P(42, 18))
    s.pwr('+3V3', r['1'], 'VMID_M', rot=90)
    r2 = H(s, R, Rn(4), '22k', P(38, 20), F_R, rp=(-1.3, 1.0), vp=(1.3, 1.0))
    w(r2['2'], P(42, 20))
    r1 = H(s, R, Rn(3), '22k', P(30, 20), F_R)
    w(r1['2'], r2['1'])
    w(P(0, ROW['sprev']), r1['1'])                                          # S of the previous channel
    c = V(s, C, Cn(4), '100n', P(35, 20), F_C)
    w(c['2'], P(0, ROW['mute']))                                            # Pico drives this -> link off
    r = H(s, R, Rn(5), '100k', P(43, 22), F_R)
    w(P(42, 22), r['1'])
    w(r['2'], P(48, 22), P(48, ROW['rev']), P(0, ROW['rev']))               # Pico re-sends the next channel's Q

    # ---- comparator supply
    CP_ = s.sym('Comparator:LM393', 'U%d' % (k + 1), 'LM393', at=P(8, 30), unit=3, fp=F_SO8,
                rp=(2.2, -1.2), vp=(3.2, 1.2))
    s.pwr('+5V', CP_['8'], '+5V_M')                                        # 5 V: input range reaches 3 V
    s.gnd(CP_['4'])
    w(CP_['8'], P(13, 27))
    c = V(s, C, Cn(2), '100n', P(13, 27), F_C)
    s.gnd(c['2'])

    s.text('CH%d  (共振回路 %s へ)' % (n, 'ABC'[n - 1]), P(60, 3), 1.8)
    s.text('リミッタ: ピーク/2 > VLIM で EN を落とす', P(39, 1.6), 1.3)
    s.text('自励: SENSE の向きで PH を切り替える', P(25, 15.8), 1.3)
    s.text('結合: 前のチャンネルを反転して\n約 0.5 倍で混ぜる', P(2, 21.2), 1.3)


def control():
    s = Sheet('M_control', 'control.kicad_sch', 'A3', 'plasmatoy board01 M: 制御回路 (control board)', (
        '自励 + リング結合 (前のチャンネルを反転して 0.5 倍で混ぜる)',
        'Pico 無しでも 3 チャンネル動く。リミッタは RV201',
        'J210/220/230 は逆に挿すと帰還の極性が反転する'))
    s.gnd_name = 'GND_M'
    w = s.wire

    # ---- power input, 3.3 V, VSYS
    J1 = s.sym(CONN3, 'J1', '5V,GND,5V', at=(6, 20), mirror='y', fp=F_H3, rp=(-1, -2.8), vp=(-1, 2.8))
    w(J1['1'], (12, 19), (12, 14), (22, 14), (24, 14))
    w(J1['3'], (12, 21), (12, 19))
    w(J1['2'], (10, 20))
    s.gnd((10, 20), rot=90)
    for ref, x in (('C1', 14), ('C7', 18.5)):
        c = V(s, C, ref, '47u 10V', (x, 14), F_C12)
        s.gnd(c['2'])
    s.pwr('+5V', (21, 14), '+5V_M')
    s.pwr('PWR_FLAG', (24, 14))
    w((22, 14), (22, 40), (25, 40))
    U2 = s.sym('Regulator_Linear:XC6206PxxxMR', 'U2', 'XC6206P332MR', at=(30, 28),
               fp='Package_TO_SOT_SMD:SOT-23', rp=(0, -3.2), vp=(0, -2.2))
    w((22, 28), U2['3'])
    c = V(s, C, 'C2', '1u', (25, 28), F_C)
    s.gnd(c['2'])
    s.gnd(U2['1'])
    w(U2['2'], (38, 28), (38, 27))
    c = V(s, C, 'C3', '1u', (35, 28), F_C)
    s.gnd(c['2'])
    s.pwr('+3V3', (38, 27), '+3V3_M')

    U1 = s.sym('MCU_Module:RaspberryPi_Pico', 'U1', 'Raspberry Pi Pico', at=(30, 62),
               fp='Module:RaspberryPi_Pico_SMD', rp=(-7, -14.8), vp=(5.5, 14.8))
    D1 = s.sym('Device:D_Schottky', 'D1', 'B5819W', rot=180, pin=('2', (25, 40)), fp='Diode_SMD:D_SOD-123')
    w(D1['1'], (28, 40), U1['39'])
    w((28, 40), (36, 40))
    s.label('VSYS', (28.5, 40))
    s.pwr('PWR_FLAG', (32, 40))
    c = V(s, C, 'C4', '10u 50V', (36, 40), F_C12)
    s.gnd(c['2'])
    s.gnd(U1['3'])
    r = V(s, R, 'R5', '0R', U1['33'], F_R)
    s.gnd(r['2'])
    s.nc(*[U1[str(p)] for p in (1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 30, 37, 35, 36, 40)])

    # ---- VMID = 1.65 V bias rail
    r = V(s, R, 'R1', '2.2k', (14, 26), F_R)
    s.pwr('+3V3', r['1'], '+3V3_M')
    r2 = V(s, R, 'R2', '2.2k', (14, 31), F_R)
    w(r['2'], r2['1'])
    s.gnd(r2['2'])
    w((14, 30), (20, 30))
    c = V(s, C, 'C5', '10u 50V', (18, 30), F_C12)
    s.gnd(c['2'])
    s.pwr('+3V3', (16, 30), 'VMID_M')
    s.pwr('PWR_FLAG', (20, 30))

    # ---- channels
    for n in (1, 2, 3):
        channel(s, n)
    port = lambda n, name: (BX, BY[n] + ROW[name])

    # ---- ring links: S of each channel to the next one's input
    for (a, b), x in zip(((1, 2), (2, 3), (3, 1)), (64, 63, 62)):
        pa, pb = port(a, 'sout'), port(b, 'sprev')
        w(pa, (x, pa[1]), (x, pb[1]), pb)

    # ---- Pico right side: RUN / Q of each channel, limiter PWM, ADC
    right = (('21', 46, port(1, 'run')), ('22', 47, port(1, 'q')), ('24', 48, port(2, 'run')),
             ('25', 52, port(2, 'q')), ('26', 51, port(3, 'run')), ('27', 50, port(3, 'q')),
             ('31', 43, port(1, 'adc')), ('32', 44, port(2, 'adc')), ('34', 45, port(3, 'adc')))
    for pin, x, dst in right:
        p = U1[pin]
        w(p, (x, p[1]), (x, dst[1]), dst)
    # ---- Pico left side: MUTE / REV of each channel, routed under the Pico
    left = (('14', port(3, 'rev')), ('15', port(3, 'mute')), ('16', port(2, 'rev')),
            ('17', port(2, 'mute')), ('19', port(1, 'rev')), ('20', port(1, 'mute')))
    for i, (pin, dst) in enumerate(left):
        p = U1[pin]
        xl, yb, xk = 14 + i, 85 - i, 58 - i
        w(p, (xl, p[1]), (xl, yb), (xk, yb), (xk, dst[1]), dst)

    # ---- VLIM: trimmer default, Pico PWM can pull it
    for n in (1, 2, 3):
        w(port(n, 'vlim'), (61, port(n, 'vlim')[1]))
    w((61, port(1, 'vlim')[1]), (61, 98))
    RV1 = s.sym('Device:R_Potentiometer_Trim', 'RV1', '10k', at=(26, 98),
                fp='Potentiometer_SMD:Potentiometer_Bourns_3314J_Vertical', rp=(-2.6, -0.6), vp=(-2.6, 0.6))
    s.pwr('+3V3', RV1['1'], '+3V3_M')
    s.gnd(RV1['3'])
    r = H(s, R, 'R3', '100k', (30, 98), F_R)
    w(RV1['2'], r['1'])
    w(r['2'], (61, 98))
    s.label('VLIM', (46, 98))
    c = V(s, C, 'C6', '100n', (36, 98), F_C)
    s.gnd(c['2'])
    p = U1['29']
    r = V(s, R, 'R4', '22k', (41, 94), F_R)
    w(p, (41, p[1]), r['1'])
    w(r['2'], (41, 98))

    s.text('電源入力 (給電基板 J102 から)', (4, 11), 1.8)
    s.text('ロジック用 3.3V', (26, 23.5), 1.5)
    s.text('VMID = 1.65V\n検出信号の基準', (4, 29), 1.3)
    s.text('VLIM: リミッタのしきい値 (3 チャンネル共通)\nRV201 で既定値。Pico は GP22 の PWM で上下できる\n0.70V で約 1.5kVrms (電極容量 5pF の仮定)', (8, 103), 1.4)
    T = ('ピン割り当て (Pico)\n'
         '  GP16 / GP18 / GP20 = RUN1-3  Low で駆動停止 (バースト)。High は出さず入力に戻す\n'
         '  GP17 / GP19 / GP21 = Q1-3    自励の矩形波 (周波数と位相を読む)\n'
         '  GP22               = VLIM の PWM\n'
         '  GP26-28            = ADC0-2 = 各チャンネルの電流ピーク/2\n'
         '  GP15 / GP13 / GP11 = MUTE1-3 出力にすると前のチャンネルからの結合を切る\n'
         '  GP14 / GP12 / GP10 = REV1-3  次のチャンネルの Q を PIO でそのまま出すと逆向きの結合\n'
         '\n'
         'Pico 無し: 結合は A→B→C→A。3 つとも動けば 120 度ずつ、2 つなら 180 度。GND は GND_M')
    s.text(T, (84, 104), 1.2)
    return s


# --------------------------------------------------------------------------- resonant
def resonant():
    s = Sheet('resonant', 'resonant.kicad_sch', 'A4', 'plasmatoy board01 A/B/C: 共振回路 (resonant board)', (
        '同じ回路を 3 枚 (A, B, C)。5V 矩形波 → 約 1.5kVrms',
        'J1: A, GND, SENSE, GND, B',
        'HV 側は基板端。沿面距離を確保すること'))
    w = s.wire
    J1 = s.sym(CONN5, 'J1', 'A,GND,SENSE,GND,B', at=(20, 30), mirror='y', fp=F_H5, rp=(-1, -3.8), vp=(-1, 3.8))
    C1 = H(s, C, 'C1', '10u 50V', (28, 28), F_C12)
    w(J1['1'], C1['1'])
    s.label('AC_A', (24.5, 28))
    L1 = H(s, L, 'L1', '10u 3A', (36, 28), 'Inductor_SMD:L_Bourns_SRP5030T')
    w(C1['2'], L1['1'])
    T1 = s.sym('board:XRSUTFEE16-H1', 'T1', 'XRSUTFEE16-H1', at=(50, 30), fp='board:XR_XRSUTFEE16-H1',
               rp=(0, -3.2), vp=(0, 3.4))
    w(L1['2'], T1['4'])
    s.label('PRI_A', (42, 28))
    w(J1['5'], T1['1'])
    s.label('AC_B', (30, 32))
    s.nc(T1['6'])
    # ground
    w(J1['2'], (24, 29), (24, 31), (24, 44))
    w(J1['4'], (24, 31))
    w((24, 44), (62, 44), (68, 44))
    s.label('GND', (30, 44))
    # high voltage output
    J2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV 出力', at=(66, 28),
               fp='Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm', rp=(0.5, -1.5), vp=(4.6, 0), bom=False)
    w(T1['11'], (58, 28), J2['1'])
    s.label('HV', (54, 28))
    C2 = V(s, C, 'C2', '22p 3kV C0G', (58, 29), 'Capacitor_SMD:C_1808_4520Metric', dnp=True)
    w((58, 28), C2['1'])
    # secondary low end: current sense
    w(T1['8'], C2['2'], (62, 32), (68, 32), (74, 32), (74, 22), (26, 22), (26, 30), J1['3'])
    s.label('SENSE', (40, 22))
    R1 = V(s, R, 'R1', '330', (62, 34), 'Resistor_SMD:R_0805_2012Metric')
    w((62, 32), R1['1'])
    w(R1['2'], (62, 44))
    D1 = s.sym('Device:D_TVS', 'D1', 'P6SMB6.8CA', rot=270, pin=('1', (68, 34)), fp='Diode_SMD:D_SMB',
               rp=(2.2, -0.55), vp=(3.2, 0.55))
    w((68, 32), D1['1'])
    w(D1['2'], (68, 44))

    s.text('一次: 5V フルブリッジ矩形波。C1 で直流分を除き、L1 で共振を約 115kHz に下げる', (26, 37), 1.5)
    s.text('高電圧 約 1.5kVrms\n電極 (ガラス外面) へ', (64, 24.5), 1.5)
    s.text('二次の低圧端で電流を測る\nR1: 電流→電圧 (SENSE), D1: 過電圧保護', (64, 46.5), 1.5)
    s.text('C2 は未実装 (共振点を下げて他の 2 枚と合わせるときに実装)\n共振は 漏れインダクタンス + L1 と、電極・巻線の容量で決まる', (26, 49), 1.5)
    s.text('T1: 4-1 が一次 (12T, 28-45uH。残り半分の 4-6 は未使用), 8-11 が二次 (1350T)。11 を高圧端にする\n巻き始めは 1 と 8。この向きで帰還が正になる (逆だと低い周波数で大電流が流れる)', (26, 54), 1.5)
    return s


# --------------------------------------------------------------------------- root
def root(sheets):
    s = Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board01 全体図', (
        '1 枚の基板に 5 つの回路を面付けし、ミシン目で割って使う',
        'P: 給電 (1xx) / M: 制御 (2xx) / A,B,C: 共振 (3xx,4xx,5xx)',
        'board00 からの変更: 5V のみ / 自励共振 + リング結合 / 振幅リミッタ'))
    boxes = {
        'M_control': ((14, 14), (26, 50)),
        'A_resonant': ((56, 14), (24, 10)),
        'B_resonant': ((56, 27), (24, 10)),
        'C_resonant': ((56, 40), (24, 10)),
        'P_power': ((56, 54), (24, 10)),
    }
    for page, (name, file, suid) in enumerate(sheets, 2):
        at, size = boxes[name]
        s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
    s.text('制御回路 M\n\nRaspberry Pi Pico (無くても動く)\nH ブリッジ DRV8838 x3\n比較器 LM393 x3\n\n自励: 二次電流の向きで駆動を切替\n結合: 前のチャンネルを 0.5 倍で混ぜる\nリミッタ: 電流ピークで駆動を止める', (15, 22), 1.5)
    for n, y in (('A', 14), ('B', 27), ('C', 40)):
        s.text('共振回路 %s\n5V 矩形波 → 約 1.5kVrms' % n, (57, y + 3.5), 1.5)
        s.line((40, y + 5), (56, y + 5))
        s.line((80, y + 5), (86, y + 5))
        s.text('HV → 電極 %s' % n, (81.5, y + 4), 1.4)
    s.text('給電回路 P\nUSB-C 5V / スイッチ', (57, 57.5), 1.5)
    s.line((86, 59), (80, 59))
    s.text('USB-C', (81.5, 58), 1.4)
    s.line((56, 61), (48, 61), (48, 68), (27, 68), (27, 64))
    s.text('J102 - J201\n5V, GND, 5V', (30, 71), 1.3)
    s.text('J210 - J301\nJ220 - J401\nJ230 - J501\nA, GND, SENSE, GND, B', (41, 53), 1.3)
    s.text('破線は基板間のピンヘッダ接続 (回路図上は別ネット。基板を割ってからケーブルかヘッダで結ぶ)\n'
           '面付け:  M | A / B / C / P   (基板 board.kicad_pcb)', (14, 76), 1.5)
    return s


def main():
    P, M, RS = power(), control(), resonant()
    for sh in (P, M, RS):
        assign_lcsc(sh)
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
