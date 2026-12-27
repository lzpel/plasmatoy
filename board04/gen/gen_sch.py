import os
import sys
import uuid
from typing import Any


def main() -> None:
	out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
	b1 = os.path.join(os.path.dirname(out), 'board01', 'gen')
	if b1 not in sys.path:
		sys.path.insert(0, b1)
	import schlib  # board01 の共有回路図ライターを使う
	schlib.EXTRA_LIBS['board'] = os.path.join(out, 'board.kicad_sym')
	schlib.NS = uuid.UUID('6f1f2a52-7d0e-4c55-9d5c-20261228bb04')
	schlib.DATE, schlib.REV = '2026-12-28', '4.0'
	library(out)
	p, ct, rs = power(schlib), control(schlib), resonant(schlib)
	for sh in (p, ct, rs):
		assign_lcsc(sh)
	insts = [('P_power', p), ('C_control', ct), ('R1', rs), ('R2', rs), ('R3', rs)]
	sheets = [(name, sh.file, schlib.uid('sheetinst', name)) for name, sh in insts]
	rt = root(schlib, sheets)
	ru = rt.uuid
	schlib.write(os.path.join(out, 'board.kicad_sch'), rt.build([], ru, page='1'))
	schlib.write(os.path.join(out, 'power.kicad_sch'), p.build([('/%s/%s' % (ru, sheets[0][2]), 1)], ru))
	schlib.write(os.path.join(out, 'control.kicad_sch'), ct.build([('/%s/%s' % (ru, sheets[1][2]), 2)], ru))
	schlib.write(os.path.join(out, 'resonant.kicad_sch'), rs.build([('/%s/%s' % (ru, sheets[i][2]), i + 1) for i in (2, 3, 4)], ru))
	print('generated board04 schematics and libraries in', out)


def lcsc_map() -> dict[str, str]:  # 2026-12-28 LCSC 実在庫確認済み (Basic -> Preferred -> Extended)
	return {
		'1k': 'C21190',
		'2.2k': 'C4190',
		'4.7k': 'C23162',
		'10k': 'C25804',
		'22k': 'C31850',
		'47k': 'C25819',
		'56k': 'C23206',
		'100k': 'C25803',
		'180k': 'C22827',
		'182k': 'C22894',
		'220k': 'C22961',
		'1M': 'C22935',
		'2M': 'C22976',
		'47m 1206': 'C56322227',
		'22p': 'C1653',
		'100p': 'C14858',
		'470p': 'C1620',
		'10n': 'C57112',
		'33n': 'C1614',
		'100n': 'C14663',
		'1u 50V': 'C28323',
		'2.2u 16V': 'C23630',
		'22u 35V': 'C342620',
		'10p 3kV': 'C47345148',
		'AO3400A': 'C20917',
		'2N7002': 'C8545',
		'Si2318CDS': 'C14498',
		'AO4407A': 'C16072',
		'1N4148W': 'C81598',
		'1N5819WS': 'C191023',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'BZT52C10': 'C19077408',
		'GREEN': 'C2297',
		'33u 3A': 'C3002653',
		'HUSB238': 'C7471904',
		'LM5155': 'C545416',
		'IR2104STRPBF': 'C2960',
		'LM393DR2G': 'C7955',
		'XRSUTFURS18.5-H1': 'C49451324',
		'USB-C': 'C165948',
		'POWER': 'C431540',
		'2A hold 30V': 'C960026',
		'V+,EN,GND,EN,V+': 'C492404',
		'V+,EN,GND,EN,V+ (F)': 'C50950',
		'V+': 'C492401',
		'MON': 'C492401',
		'PG / EN (F)': 'C2897404',
	}


def font(S: Any, Sym: Any, hide: bool = False) -> Any:
	e = S('effects', S('font', S('size', 1.27, 1.27)))
	if hide:
		e.append(S('hide', Sym('yes')))
	return e


def prop(S: Any, Sym: Any, name: str, value: str, x: float, y: float, hide: bool = False) -> Any:
	return S('property', name, value, S('at', x, y, 0), font(S, Sym, hide))


def ic_sym(S: Any, Sym: Any, name: str, ref: str, fp: str, desc: str, left: list[tuple[str, str, str, int]], right: list[tuple[str, str, str, int]], w: int = 5, ds: str = '') -> Any:
	rows = max(p[3] for p in left + right)
	h = rows * 2.54 / 2
	x = w * 2.54
	g = S('symbol', name + '_0_1', S('rectangle', S('start', -x, h + 2.54), S('end', x, -h - 2.54), S('stroke', S('width', 0.254), S('type', Sym('default'))), S('fill', S('type', Sym('background')))))
	u = S('symbol', name + '_1_1')
	for side, pins in ((-1, left), (1, right)):
		for num, pn, typ, row in pins:
			u.append(S('pin', Sym(typ), Sym('line'), S('at', side * (x + 2.54), round(h - row * 2.54, 3), 0 if side < 0 else 180), S('length', 2.54), S('name', pn, font(S, Sym)), S('number', num, font(S, Sym))))
	return S('symbol', name, S('pin_names', S('offset', 1.016)), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', ref, 0, h + 5.08), prop(S, Sym, 'Value', name, 0, -h - 5.08), prop(S, Sym, 'Footprint', fp, 0, 0, True), prop(S, Sym, 'Datasheet', ds, 0, 0, True), prop(S, Sym, 'Description', desc, 0, 0, True), g, u)


def urs18_sym(S: Any, Sym: Any) -> Any:
	name = 'XRSUTFURS18.5-H1'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (5.08, 2.54, 0, -2.54):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 5.08), S('xy', x, -5.08)), st, S('fill', S('type', Sym('none')))))
	for x in (-3.3, 3.3):  # 巻き始めドット: Pin1 (一次) と Pin4 (二次低圧側)
		g.append(S('circle', S('center', x, 3.81), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S('symbol', name + '_1_1', pin('1', 'PRI_1', -7.62, 5.08, 0), pin('2', 'NC', -7.62, 0, 0), pin('3', 'PRI_2', -7.62, -5.08, 0), pin('4', 'SEC_LO', 7.62, -5.08, 180), pin('5', 'SEC_HV', 7.62, 5.08, 180))
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 7.62), prop(S, Sym, 'Value', name, 0, -7.62), prop(S, Sym, 'Footprint', 'board:XR_XRSUTFURS18.5-H1', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C49451324', 0, 0, True), prop(S, Sym, 'Description', 'URS18 step-up transformer 12T:2400T, 100-150 uH, 822 Ohm max (XR, LCSC C49451324)', 0, 0, True), g, p)


def urs18_fp(S: Any, Sym: Any) -> Any:  # 承認書 C49451324.pdf の底面図を上面視へ反転した 28.0 x 27.2 mm フットプリント
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 1, 1), S('thickness', 0.15))))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def pad(num: str, x: float, y: float, dia: float, shape: str = 'circle') -> Any:
		return S('pad', num, Sym('thru_hole'), Sym(shape), S('at', round(x, 3), round(y, 3)), S('size', dia, dia), S('drill', 1.2), S('layers', '*.Cu', '*.Mask'))

	f = S('footprint', 'XR_XRSUTFURS18.5-H1', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'), S('descr', 'XR XRSUTFURS18.5-H1 step-up transformer, URS18.5, 28 x 27.2 x 23.5 mm max (LCSC C49451324)'), fp_text('Reference', 'REF**', 0, 0, 'F.SilkS'), fp_text('Value', 'XRSUTFURS18.5-H1', 0, 2, 'F.Fab'), S('attr', Sym('through_hole')), rect(-14.0, -13.6, 14.0, 13.6, 'F.Fab', 0.1), rect(-14.0, -13.6, 14.0, 13.6, 'F.SilkS', 0.12), rect(-14.0, -13.6, 14.0, 13.6, 'F.CrtYd', 0.05))
	f.append(S('fp_circle', S('center', 10.5, -11.0), S('end', 10.7, -11.0), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))
	f.append(pad('1', 10.5, -8.5, 2.0, 'rect'))
	f.append(pad('2', 6.5, -8.5, 1.9))
	f.append(pad('3', 2.5, -8.5, 2.0))
	f.append(pad('4', 5.8, -3.5, 2.0))
	f.append(pad('5', 7.9, 8.5, 2.2))  # 高圧端: Pin4 から 12 mm、Pin1-3 から 17 mm の沿面距離
	return f


def m3_pad_fp(S: Any, Sym: Any) -> Any:
	return S('footprint', 'ScrewTerminal_M3_Pad6.0', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'), S('descr', 'M3 screw terminal for HV electrode: plated hole 3.2 mm, 6 mm pad'), S('property', 'Reference', 'REF**', S('at', 0, -4, 0), S('layer', 'F.SilkS'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('property', 'Value', 'ScrewTerminal_M3_Pad6.0', S('at', 0, 4, 0), S('layer', 'F.Fab'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('attr', Sym('exclude_from_pos_files'), Sym('exclude_from_bom')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'F.CrtYd')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'B.CrtYd')), S('pad', '1', Sym('thru_hole'), Sym('circle'), S('at', 0, 0), S('size', 6, 6), S('drill', 3.2), S('layers', '*.Cu', '*.Mask'), S('zone_connect', 2)))


def library(out: str) -> None:
	from sexp import S, Sym, dump
	lib = S(
		'kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'), S('generator_version', '9.0'),
		urs18_sym(S, Sym),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'LM5155', 'U', 'Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65', 'Wide-VIN 2.2MHz nonsynchronous boost controller with PGOOD (LCSC C545416)', [('1', 'BIAS', 'power_in', 0), ('12', 'UVLO', 'input', 2), ('9', 'SS', 'passive', 4), ('10', 'RT', 'passive', 6), ('6', 'COMP', 'passive', 8), ('7', 'AGND', 'power_in', 10)], [('2', 'VCC', 'power_out', 0), ('3', 'GATE', 'output', 2), ('5', 'CS', 'input', 4), ('8', 'FB', 'input', 6), ('11', 'PGOOD', 'open_collector', 8), ('4', 'PGND', 'power_in', 10), ('13', 'EP', 'power_in', 11)], w=6, ds='https://www.ti.com/lit/ds/symlink/lm5155.pdf'),
		ic_sym(S, Sym, 'IR2104STRPBF', 'U', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Half-bridge MOSFET driver with 520 ns deadtime, no oscillator (LCSC C2960)', [('1', 'VCC', 'power_in', 0), ('2', 'IN', 'input', 2), ('3', '~{SD}', 'input', 4), ('4', 'COM', 'power_in', 6)], [('8', 'VB', 'power_in', 0), ('7', 'HO', 'output', 2), ('6', 'VS', 'passive', 4), ('5', 'LO', 'output', 6)], w=6, ds='https://www.infineon.com/dgdl/Infineon-IR2104-DataSheet-v01_00-EN.pdf'),
		ic_sym(S, Sym, 'LM393DR2G', 'U', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'Dual open-collector comparator for A2 self-oscillation and startup kick (LCSC C7955)', [('8', 'VCC', 'power_in', 0), ('3', 'IN1+', 'input', 2), ('2', 'IN1-', 'input', 4), ('4', 'GND', 'power_in', 6)], [('1', 'OUT1', 'open_collector', 0), ('5', 'IN2+', 'input', 2), ('6', 'IN2-', 'input', 4), ('7', 'OUT2', 'open_collector', 6)], w=6, ds='https://www.onsemi.com/pdf/datasheet/lm393-d.pdf'),
		ic_sym(S, Sym, 'AO4407A', 'Q', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', '-30V -14A 14mOhm P-ch MOSFET SOIC-8 (LCSC C16072)', [('1', 'S1', 'passive', 0), ('2', 'S2', 'passive', 1), ('3', 'S3', 'passive', 2), ('4', 'G', 'input', 4)], [('5', 'D1', 'passive', 0), ('6', 'D2', 'passive', 1), ('7', 'D3', 'passive', 2), ('8', 'D4', 'passive', 3)], w=4, ds='https://jlcpcb.com/partdetail/C16072'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	with open(os.path.join(pretty, 'XR_XRSUTFURS18.5-H1.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(urs18_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'ScrewTerminal_M3_Pad6.0.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(m3_pad_fp(S, Sym)) + '\n')
	with open(os.path.join(out, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.kicad_sym")(options "")(descr "plasmatoy board04 symbols"))\n)\n')
	with open(os.path.join(out, 'fp-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.pretty")(options "")(descr "plasmatoy board04 footprints"))\n)\n')


def assign_lcsc(sheet: Any) -> None:
	table = lcsc_map()
	no_lcsc = ('HV', 'HV GND')
	for p in sheet.parts:
		assert (p.value in table) != (p.value in no_lcsc), p.value
		p.lcsc = table.get(p.value, '')


def vert(s: Any, lib: str, ref: str, val: str, top: tuple[float, float], fp: str, **kw: Any) -> Any:
	return s.sym(lib, ref, val, pin=('1', top), fp=fp, **kw)


def horiz(s: Any, lib: str, ref: str, val: str, left: tuple[float, float], fp: str, **kw: Any) -> Any:
	return s.sym(lib, ref, val, rot=90, pin=('1', left), fp=fp, **kw)


def dio(schlib: Any, s: Any, lib: str, ref: str, val: str, top: tuple[float, float], fp: str, up: bool = True) -> Any:
	return s.sym(lib, ref, val, rot=270 if up else 90, pin=('1' if up else '2', top), fp=fp, rp=(2.0, -0.55), vp=(1.3 + schlib._tw(val) / 2, 0.55))


def power(schlib: Any) -> Any:
	f_r = 'Resistor_SMD:R_0603_1608Metric'
	f_r12 = 'Resistor_SMD:R_1206_3216Metric'
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c08 = 'Capacitor_SMD:C_0805_2012Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_l = 'Inductor_SMD:L_Sunlord_MWSA0605S'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_led = 'LED_SMD:LED_0805_2012Metric'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	s = schlib.Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy board04 P: 給電回路 (HUSB238 PD + LM5155 20V 昇圧)', (
		'HUSB238 で可能な限り高い PD 電圧 (最大 20V) を交渉し、LM5155 で 19.2V に昇圧・電流制限 (約 2.13A ピーク)',
		'20V 入力時は昇圧が止まり SS54 経由で素通し (約 19.4V)。SW101 で全体を入切',
		'J102 は V+, EN(PGOOD), GND, EN(PGOOD), V+ の対称 5 ピン。逆挿ししても壊れない'))
	s.gnd_name = 'GND_P'
	w = s.wire
	bus = 14

	j1 = s.sym('Connector:USB_C_Receptacle_USB2.0_16P', 'J1', 'USB-C', at=(12, 30), fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', rp=(-2, -8.6), vp=(1.5, -8.6))
	w(j1['SH'], (9, 40), (12, 40))
	w(j1['A1'], (12, 40), (17, 40))
	s.gnd((12, 40))
	s.pwr('PWR_FLAG', (17, 40))
	s.nc(j1['A8'], j1['B8'])

	w(j1['A4'], (20, 24), (20, bus), (22, bus))
	f1 = horiz(s, 'Device:Polyfuse', 'F1', '2A hold 30V', (22, bus), 'Fuse:Fuse_1812_4532Metric')
	w(f1['2'], (62, bus))
	s.label('VBUS', (26, bus))
	s.pwr('PWR_FLAG', (29, bus))
	d1 = dio(schlib, s, 'Device:D_TVS', 'D1', 'SMBJ24CA', (32, 16), 'Diode_SMD:D_SMB')
	w((32, bus), (32, 16))
	s.gnd(d1['2'])

	u1 = s.sym('board:HUSB238', 'U1', 'HUSB238', at=(38, 30), fp='Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', rp=(0, 7.2), vp=(0, 8.2))
	w(u1['1'], (30, u1['1'][1]), (30, bus))
	c1 = vert(s, 'Device:C', 'C1', '1u 50V', (28, 17), f_c08)
	w((28, bus), c1['1'])
	s.gnd(c1['2'])
	for a, b, pin, x in (('A6', 'B6', '2', 21), ('A7', 'B7', '3', 22)):
		w(j1[a], (19, j1[a][1]), (19, j1[b][1]))
		w(j1[b], (x, j1[b][1]), (x, u1[pin][1]), u1[pin])
	w(j1['A5'], (24, j1['A5'][1]), (24, u1['4'][1]), u1['4'])
	w(j1['B5'], (23, j1['B5'][1]), (23, u1['5'][1]), u1['5'])
	s.nc(u1['6'], u1['7'], u1['8'])  # VSET 開放で最大 20V 要求
	w(u1['9'], (47, u1['9'][1]), (47, 36))  # ISET = GND で 1.25A 以上を受諾
	w(u1['11'], (47, u1['11'][1]), (47, 36))
	s.gnd((47, 36))

	sw1 = s.sym('Switch:SW_SPDT', 'SW1', 'POWER', pin=('1', (52, u1['10'][1])), fp='Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02', rp=(0, -2.6), vp=(0, 2.6))
	w(u1['10'], sw1['1'])
	s.nc(sw1['3'])
	q1 = s.sym('board:AO4407A', 'Q1', 'AO4407A', at=(68, 16), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(0, -4.5), vp=(0, 4.5))
	w((62, bus), (62, q1['1'][1]), q1['1'])
	w((62, q1['1'][1]), (62, q1['2'][1]), q1['2'])
	w((62, q1['2'][1]), (62, q1['3'][1]), q1['3'])
	r1 = vert(s, 'Device:R', 'R1', '100k', (58, 16), f_r)
	d2 = dio(schlib, s, 'Device:D_Zener', 'D2', 'BZT52C10', (54, 16), f_sod)  # Vgs を -10V にクランプして Q1 を保護
	c2 = vert(s, 'Device:C', 'C2', '100n', (50, 16), f_c)
	for x in (50, 54, 58):
		w((x, bus), (x, 16))
	gy_q1 = q1['4'][1]
	w(c2['2'], (50, gy_q1), (54, gy_q1), (58, gy_q1), q1['4'])
	w(d2['2'], (54, gy_q1))
	w(r1['2'], (58, gy_q1))
	r2 = vert(s, 'Device:R', 'R2', '47k', (58, gy_q1 + 1), f_r)
	w((58, gy_q1), r2['1'])
	w(r2['2'], (58, sw1['2'][1]), sw1['2'])

	vsw_x = 75
	w(q1['5'], (vsw_x, q1['5'][1]), (vsw_x, bus), (105, bus))
	for pnum in ('6', '7', '8'):
		w(q1[pnum], (vsw_x, q1[pnum][1]), (vsw_x, q1['5'][1]))
	s.label('VIN_SW', (77, bus))
	s.pwr('PWR_FLAG', (80, bus))
	c3 = vert(s, 'Device:C', 'C3', '22u 35V', (78, 16), f_c12)
	c4 = vert(s, 'Device:C', 'C4', '100n', (82, 16), f_c)
	for cpart, x in ((c3, 78), (c4, 82)):
		w((x, bus), cpart['1'])
		s.gnd(cpart['2'])

	u2 = s.sym('board:LM5155', 'U2', 'LM5155', at=(95, 36), fp='Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65', rp=(0, -8.2), vp=(0, 8.2))
	w((86, bus), (86, u2['1'][1]), u2['1'])
	r11 = vert(s, 'Device:R', 'R11', '100k', (84, 24), f_r)
	w((84, bus), (84, 24))
	w(r11['2'], (84, u2['12'][1]), u2['12'])
	c8 = vert(s, 'Device:C', 'C8', '10n', (70, u2['9'][1] + 1), f_c)  # 左側ピンは上ほど左へ逃がし交差を防ぐ
	w(u2['9'], (70, u2['9'][1]), c8['1'])
	s.gnd(c8['2'])
	r8 = vert(s, 'Device:R', 'R8', '56k', (75, u2['10'][1] + 1), f_r)  # 発振周波数 ~388 kHz
	w(u2['10'], (75, u2['10'][1]), r8['1'])
	s.gnd(r8['2'])
	cy = u2['6'][1]
	w(u2['6'], (80, cy), (80, cy + 2))
	r5 = vert(s, 'Device:R', 'R5', '22k', (80, cy + 2), f_r)
	c6 = vert(s, 'Device:C', 'C6', '33n', (80, r5['2'][1] + 1), f_c)
	w(r5['2'], c6['1'])
	s.gnd(c6['2'])
	c7 = vert(s, 'Device:C', 'C7', '100p', (84, cy + 2), f_c)
	w((80, cy), (84, cy), c7['1'])
	s.gnd(c7['2'])
	w(u2['7'], (88, u2['7'][1]), (88, 49))
	s.gnd((88, 49))
	w(u2['4'], (103, u2['4'][1]), (103, 50))
	w(u2['13'], (103, u2['13'][1]), (103, 50))
	s.gnd((103, 50))
	vcc_y = 20  # 上側へ逃がして GATE/CS と交差させない
	w(u2['2'], (105, u2['2'][1]), (105, vcc_y), (112, vcc_y))
	c5 = vert(s, 'Device:C', 'C5', '2.2u 16V', (108, vcc_y + 1), f_c)
	w((108, vcc_y), c5['1'])
	s.gnd(c5['2'])
	s.label('VCC_7V', (106, vcc_y))

	l1 = horiz(s, 'Device:L', 'L1', '33u 3A', (105, bus), f_l)
	d3 = s.sym('Device:D_Schottky', 'D3', 'SS54', rot=180, pin=('2', (118, bus)), fp='Diode_SMD:D_SMA', rp=(0, -1.6), vp=(0, 1.6))
	sw_x = 117
	w(l1['2'], (sw_x, bus), d3['2'])
	s.label('SW', (113, bus))
	q2 = s.sym('Transistor_FET:2N7002', 'Q2', 'Si2318CDS', pin=('1', (114, u2['3'][1])), fp='Package_TO_SOT_SMD:SOT-23', rp=(3.0, -0.6), vp=(3.5, 0.8))
	w(u2['3'], q2['1'])
	w(q2['3'], (q2['3'][0], bus), (sw_x, bus))
	cs_y = u2['5'][1]
	w(q2['2'], (q2['2'][0], cs_y), u2['5'])
	r4 = vert(s, 'Device:R', 'R4', '47m 1206', (q2['2'][0], cs_y + 1), f_r12)  # ピーク 2.13 A 電流制限
	w((q2['2'][0], cs_y), r4['1'])
	s.gnd(r4['2'])

	ox = 148
	w(d3['1'], (ox, bus))
	s.label('V+', (124, bus))
	for ref, x in (('C9', 124), ('C10', 128), ('C11', 132)):
		cp = vert(s, 'Device:C', ref, '22u 35V', (x, 16), f_c12)
		w((x, bus), cp['1'])
		s.gnd(cp['2'])
	r6 = vert(s, 'Device:R', 'R6', '182k', (137, 24), f_r)  # 182k / 10k で 19.2 V 設定
	w((137, bus), r6['1'])
	fb_y = r6['2'][1] + 1
	r7 = vert(s, 'Device:R', 'R7', '10k', (137, fb_y + 1), f_r)
	w(r6['2'], r7['1'])
	s.gnd(r7['2'])
	w((137, fb_y), (122, fb_y), (122, u2['8'][1]), u2['8'])
	s.label('FB', (126, fb_y))

	pg_y = u2['11'][1]
	pg_bus = pg_y + 3
	w(u2['11'], (108, pg_y), (108, pg_bus), (142, pg_bus), (142, pg_y))
	r9 = vert(s, 'Device:R', 'R9', '10k', (112, vcc_y + 1), f_r)
	w((112, vcc_y), r9['1'])
	s.label('PGOOD', r9['2'])
	s.label('PGOOD', (126, pg_bus))
	q3 = s.sym('Transistor_FET:2N7002', 'Q3', '2N7002', pin=('1', (142, pg_y)), fp='Package_TO_SOT_SMD:SOT-23', rp=(2.8, -0.6), vp=(3.2, 0.8))
	s.gnd(q3['2'])
	r10 = vert(s, 'Device:R', 'R10', '4.7k', (q3['3'][0], 16), f_r)
	w((q3['3'][0], bus), r10['1'])
	d4 = dio(schlib, s, 'Device:LED', 'D4', 'GREEN', (q3['3'][0], 21), f_led, up=False)
	w(r10['2'], d4['2'])
	w(d4['1'], q3['3'])

	j2 = s.sym('Connector_Generic:Conn_01x05', 'J2', 'V+,EN,GND,EN,V+', at=(ox + 8, 24), fp=f_h5, rp=(0.5, -3.8), vp=(0, 3.8))
	w((ox, bus), (ox, 26))
	w((ox, 22), j2['1'])
	w((ox, 26), j2['5'])
	w(j2['2'], (ox + 2, 23), (ox + 2, 25), j2['4'])
	w((ox + 2, 25), (ox + 2, pg_y), (142, pg_y))
	w(j2['3'], (ox + 4, 24), (ox + 4, 29))
	s.gnd((ox + 4, 29))

	s.text('USB-C 右端配置\n(裏返し干渉回避)', (8, 20), 1.5)
	s.text('HUSB238: VSET 開放=最大20V\nISET=GND (1.25A以上許容)', (27, 42), 1.4)
	s.text('LM5155 昇圧 (400kHz, 19.2V)\nR104=47mOhm -> ピーク2.13A制限\n20V入力時は自動素通し', (88, 52), 1.4)
	s.text('D104 (V+ OK): PGOOD で鋭く点灯', (132, 11), 1.4)
	s.shift(6, 6)
	return s


def control(schlib: Any) -> Any:
	f_s5 = 'Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical'
	f_s6 = 'Connector_PinSocket_2.54mm:PinSocket_2x03_P2.54mm_Vertical'
	f_h2 = 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
	s = schlib.Sheet('C_control', 'control.kicad_sch', 'A4', 'plasmatoy board04 C: 制御回路 (分配・PGOOD連動・将来バースト用)', (
		'V+ を 3 枚の自励共振基板へ配る。各チャンネルに V+ ジャンパ (J210/J220/J230) あり',
		'J202 (2x3): 上段 PGOOD、下段 EN1/EN2/EN3。ジャンパを挿すと PGOOD 連動、外すとマイコンからバースト制御可能',
		'5 ピンは V+, EN, GND, EN, V+ の完全対称配置。発振 LED は各共振基板へ搭載'))
	s.gnd_name = 'GND_C'
	w = s.wire
	j1 = s.sym('Connector:Conn_01x05_Socket', 'J1', 'V+,EN,GND,EN,V+ (F)', at=(8, 12), mirror='y', fp=f_s5, rp=(-1, -3.8), vp=(-2, 7))
	w(j1['1'], (16, 10))
	w(j1['5'], (14, 14), (14, 10))
	w(j1['2'], (18, 11), (18, 13), j1['4'])
	w((18, 13), (18, 22), (82, 22))
	s.label('PGOOD', (22, 22))
	w(j1['3'], (12, 12), (12, 18))
	s.gnd((12, 18))
	s.pwr('PWR_FLAG', (12, 17), rot=90)
	s.pwr('PWR_FLAG', (16, 10))
	w((16, 10), (31, 10), (31, 44))
	s.label('V+', (20, 10))

	ys = (12, 29, 46)
	for n, y in enumerate(ys, 1):
		jp = s.sym('Connector_Generic:Conn_01x02', 'J%d0' % n, 'V+', at=(37, y - 2), fp=f_h2, rp=(1.6, -0.2), vp=(1.6, 1.0))
		w((31, jp['1'][1]), jp['1'])
		j = s.sym('Connector:Conn_01x05_Socket', 'J%d1' % n, 'V+,EN,GND,EN,V+ (F)', at=(66, y), fp=f_s5, rp=(0.5, -3.8), vp=(0, 3.8))
		w(jp['2'], (34, jp['2'][1]), (34, y + 1), (42, y + 1), (42, j['1'][1]), j['1'])
		w((60, j['1'][1]), (60, j['5'][1]), j['5'])
		s.label('V%d' % n, (44, j['1'][1]))
		w(j['3'], (62, y))
		s.gnd((62, y), rot=270)
		w(j['2'], (56, j['2'][1]), (56, j['4'][1]), j['4'])
		s.label('EN%d' % n, (58, j['4'][1]))
		s.text('自励共振基板 %d へ' % n, (68, y), 1.4)

	j2 = s.sym('Connector_Generic:Conn_02x03_Odd_Even', 'J2', 'PG / EN (F)', pin=('1', (84, 28)), fp=f_s6, rp=(1.5, -2.0), vp=(1.5, 2.2))
	w((82, 22), (82, 30))
	for n, (pin_pg, pin_en) in ((1, ('1', '2')), (2, ('3', '4')), (3, ('5', '6'))):
		w((82, j2[pin_pg][1]), j2[pin_pg])
		w(j2[pin_en], (92, j2[pin_en][1]))
		s.label('EN%d' % n, (92, j2[pin_en][1]))
	s.text('J202 (PG / EN):\n・ジャンパ挿す = PGOOD 連動\n  (弱い充電器でも 3 枚同時点灯)\n・外す = ノーマリーホワイト\n・EN1-3 を GND へ引くとバースト停止', (8, 30), 1.3)
	s.shift(5, 3)
	return s


def resonant(schlib: Any) -> Any:
	f_r = 'Resistor_SMD:R_0603_1608Metric'
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c08 = 'Capacitor_SMD:C_0805_2012Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_c18 = 'Capacitor_SMD:C_1808_4520Metric'
	f_l = 'Inductor_SMD:L_Sunlord_MWSA0605S'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_sod323 = 'Diode_SMD:D_SOD-323'
	f_led = 'LED_SMD:LED_0805_2012Metric'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	f_h2 = 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
	f_hv = 'board:ScrewTerminal_M3_Pad6.0'
	s = schlib.Sheet('resonant', 'resonant.kicad_sch', 'A3', 'plasmatoy board04 1/2/3: 案A2 自励共振 (発振IC不使用)', (
		'IR2104 (520ns デッドタイム) + LM393 (Ch.1 反転ヒステリシス / Ch.2 15us 起動キック) + AO3400A x2 + 33uH + XRSUTFURS18.5-H1',
		'C08-C10 (10pF 3kV x3) を MON と自励帰還で共用。2次 RC 位相遅れ (47k/100p x2) で無負荷 30kHz 安全ロック・点灯 24-25kHz 追従',
		'EN を GND へ引くと D02 経由で SD# が下がり停止。復帰時は C16/R15/LM393 Ch.2 が単発起動キックを再送出'))
	w = s.wire
	vy = 14
	vdd_y = 22
	gy = 68

	j1 = s.sym('Connector_Generic:Conn_01x05', 'J1', 'V+,EN,GND,EN,V+', at=(10, 30), mirror='y', fp=f_h5, rp=(-1, -3.8), vp=(1, 3.8))
	w(j1['1'], (16, 28), (16, vy), (101, vy))
	w(j1['5'], (16, 32), (16, 28))
	s.label('V+', (18, vy))
	s.pwr('PWR_FLAG', (19, vy))
	w(j1['3'], (14, 30), (14, gy), (160, gy))
	s.label('GND', (18, gy))
	s.pwr('PWR_FLAG', (16, gy))
	w(j1['2'], (18, 29), (18, 31), j1['4'])
	s.label('EN', (18, 31))

	c1 = vert(s, 'Device:C', 'C1', '22u 35V', (20, 16), f_c12)
	w((20, vy), c1['1'])
	w(c1['2'], (20, 21), (14, 21), (14, 30))

	r1 = vert(s, 'Device:R', 'R1', '1k', (26, 16), f_r)  # 10V 電源を生成し AO3400A Vgs<=12V を保護
	w((26, vy), r1['1'])
	w(r1['2'], (26, vdd_y))
	w((22, vdd_y), (81, vdd_y))
	s.label('VDD_10V', (29, vdd_y))
	s.pwr('PWR_FLAG', (31, vdd_y))
	d1 = dio(schlib, s, 'Device:D_Zener', 'D1', 'BZT52C10', (22, 24), f_sod)
	c2 = vert(s, 'Device:C', 'C2', '2.2u 16V', (27, 24), f_c)
	w((22, vdd_y), d1['1'])
	w(d1['2'], (22, gy))
	w((27, vdd_y), c2['1'])
	w(c2['2'], (27, gy))

	r7 = vert(s, 'Device:R', 'R7', '10k', (32, 24), f_r)  # VDD_10V / 2 = 5V 中点基準 VREF
	w((32, vdd_y), r7['1'])
	vref_y = r7['2'][1] + 2
	w(r7['2'], (32, vref_y), (36, vref_y))
	r8 = vert(s, 'Device:R', 'R8', '10k', (32, vref_y + 1), f_r)
	w((32, vref_y), r8['1'])
	w(r8['2'], (32, gy))
	c3 = vert(s, 'Device:C', 'C3', '100n', (36, vref_y + 1), f_c)
	w((36, vref_y), c3['1'])
	w(c3['2'], (36, gy))
	s.label('VREF', (34, vref_y))

	fb_y = 52  # 2 次 RC 位相遅れ (47k / 100p x2) + 逆並列 1N4148W クランプ
	s.label('FB_A', (39, fb_y))
	w((39, fb_y), (43, fb_y))
	r9 = vert(s, 'Device:R', 'R9', '1M', (41, fb_y + 2), f_r)  # 直流動作点を VREF に固定
	w((41, fb_y), r9['1'])
	s.label('VREF', r9['2'])
	r10 = horiz(s, 'Device:R', 'R10', '47k', (43, fb_y), f_r)
	w(r10['2'], (49, fb_y))
	c14 = vert(s, 'Device:C', 'C14', '100p', (48, fb_y + 2), f_c)
	w((48, fb_y), c14['1'])
	s.label('VREF', c14['2'])
	r11 = horiz(s, 'Device:R', 'R11', '47k', (49, fb_y), f_r)
	w(r11['2'], (65, fb_y))
	c15 = vert(s, 'Device:C', 'C15', '100p', (54, fb_y + 2), f_c)
	w((54, fb_y), c15['1'])
	s.label('VREF', c15['2'])
	d9 = dio(schlib, s, 'Diode:1N4148W', 'D9', '1N4148W', (58, fb_y + 2), f_sod, up=True)  # +0.6V クランプ
	w((58, fb_y), d9['1'])
	s.label('VREF', d9['2'])
	d10 = dio(schlib, s, 'Diode:1N4148W', 'D10', '1N4148W', (62, fb_y + 2), f_sod, up=False)  # -0.6V クランプ
	w((62, fb_y), d10['2'])
	s.label('VREF', d10['1'])
	s.label('FB_IN', (65, fb_y))

	u2 = s.sym('board:LM393DR2G', 'U2', 'LM393DR2G', at=(52, 34), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(0, -6.2), vp=(0, 6.2))
	w(u2['8'], (43, u2['8'][1]), (43, vdd_y))
	c17 = vert(s, 'Device:C', 'C17', '100n', (40, 24), f_c)  # LM393 直近デカップリング
	w((40, vdd_y), c17['1'])
	s.label('GND', c17['2'])
	w(u2['4'], (43, u2['4'][1]), (43, 42))
	s.label('GND', (43, 42))
	r12 = horiz(s, 'Device:R', 'R12', '2.2k', (39, u2['3'][1]), f_r)  # R12/R13 で ±50mV 正帰還ヒステリシス
	s.label('VREF', r12['1'])
	w(r12['2'], u2['3'])
	r13 = horiz(s, 'Device:R', 'R13', '220k', (50, 25), f_r)
	w(r13['1'], (44, 25), (44, u2['3'][1]))
	w(u2['2'], (41, u2['2'][1]))
	s.label('FB_IN', (41, u2['2'][1]))
	w(u2['1'], (66, u2['1'][1]))
	w((63, u2['1'][1]), (63, 25), r13['2'])
	r14 = vert(s, 'Device:R', 'R14', '2.2k', (66, 24), f_r)  # オープンコレクタ出力を VDD_10V へプルアップ
	w((66, vdd_y), r14['1'])
	w(r14['2'], (66, u2['1'][1]))
	s.label('CMP_OUT', (66, u2['1'][1]))

	w(u2['5'], (63, u2['5'][1]))  # Ch.2: SD# 立ち上がりで 15us 単発起動キックを発生
	s.label('VREF', (63, u2['5'][1]))
	st_y = u2['6'][1]
	c16 = horiz(s, 'Device:C', 'C16', '10n', (68, st_y), f_c)
	w(u2['6'], c16['1'])
	s.label('SD_N', c16['2'])
	r15 = vert(s, 'Device:R', 'R15', '2.2k', (62, st_y + 2), f_r)
	w((62, st_y), r15['1'])
	s.label('GND', r15['2'])
	d11 = dio(schlib, s, 'Diode:1N4148W', 'D11', '1N4148W', (66, st_y + 2), f_sod, up=True)  # EN 立ち下がり時の負電圧をクランプし高速リセット
	w((66, st_y), d11['1'])
	s.label('GND', d11['2'])
	r16 = horiz(s, 'Device:R', 'R16', '10k', (61, 44), f_r)  # 起動時 15us 間だけ FB_IN を VREF 未満へ引き落とす
	w(u2['7'], (60, u2['7'][1]), (60, 44), r16['1'])
	s.label('FB_IN', r16['2'])

	u1 = s.sym('board:IR2104STRPBF', 'U1', 'IR2104STRPBF', at=(90, 34), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(0, -6.2), vp=(0, 6.2))
	w((81, vdd_y), (81, u1['1'][1]), u1['1'])
	w(u1['2'], (79, u1['2'][1]))
	s.label('CMP_OUT', (79, u1['2'][1]))
	r2 = vert(s, 'Device:R', 'R2', '10k', (80, 24), f_r)  # SD# をプルアップし未接続時ノーマリーホワイト動作
	w((80, vdd_y), r2['1'])
	w(r2['2'], (80, u1['3'][1]), u1['3'])
	s.label('SD_N', (80, u1['3'][1]))
	d2 = s.sym('Diode:1N4148W', 'D2', '1N4148W', pin=('2', (78, u1['3'][1])), fp=f_sod, rp=(0, -1.3), vp=(0, 1.3))
	w((80, u1['3'][1]), d2['2'])
	s.label('EN', d2['1'])
	w(u1['4'], (81, u1['4'][1]), (81, gy))

	d3 = s.sym('Diode:1N5819WS', 'D3', '1N5819WS', rot=180, pin=('2', (91, vdd_y)), fp=f_sod323, rp=(0, -1.3), vp=(0, 1.3))
	w((81, vdd_y), d3['2'])
	w(d3['1'], (98, vdd_y), (98, u1['8'][1]), u1['8'])
	s.pwr('PWR_FLAG', (98, vdd_y))
	c4 = vert(s, 'Device:C', 'C4', '100n', (99, u1['8'][1] + 1), f_c)
	w((98, u1['8'][1]), (99, u1['8'][1]), c4['1'])

	q1 = s.sym('Transistor_FET:2N7002', 'Q1', 'AO3400A', pin=('1', (102, u1['7'][1])), fp='Package_TO_SOT_SMD:SOT-23', rp=(3.0, -0.6), vp=(3.5, 0.8))
	q2 = s.sym('Transistor_FET:2N7002', 'Q2', 'AO3400A', pin=('1', (102, u1['5'][1])), fp='Package_TO_SOT_SMD:SOT-23', rp=(3.0, -0.6), vp=(3.5, 0.8))
	w(u1['7'], q1['1'])
	w(u1['5'], q2['1'])
	qx = q1['3'][0]
	w(q1['3'], (qx, vy), (101, vy))
	sw_y = u1['6'][1]
	w(q1['2'], (qx, sw_y), q2['3'])
	w(u1['6'], (99, sw_y), (qx, sw_y))
	w(c4['2'], (99, sw_y))
	w(q2['2'], (qx, gy))
	s.label('SW', (qx + 1, sw_y))

	c5 = horiz(s, 'Device:C', 'C5', '10n', (107, 48), f_c)  # 直流遮断により発振中のみ LED 点灯
	w((qx, sw_y), (107, sw_y), (107, 48))
	d5 = dio(schlib, s, 'Diode:1N4148W', 'D5', '1N4148W', (112, 50), f_sod)
	w(c5['2'], (112, 48), d5['1'])
	w(d5['2'], (112, gy))
	d4 = s.sym('Diode:1N4148W', 'D4', '1N4148W', rot=180, pin=('2', (112, 48)), fp=f_sod, rp=(0, -1.3), vp=(0, 1.3))
	r3 = horiz(s, 'Device:R', 'R3', '4.7k', (117, 48), f_r)
	w(d4['1'], r3['1'])
	d6 = dio(schlib, s, 'Device:LED', 'D6', 'GREEN', (122, 50), f_led, up=False)
	w(r3['2'], (122, 48), d6['2'])
	w(d6['1'], (122, gy))

	c6 = horiz(s, 'Device:C', 'C6', '1u 50V', (109, sw_y - 2), f_c08)  # 直流阻止 CR (2uF 公称 / バイアス後 ~1uF)
	c7 = horiz(s, 'Device:C', 'C7', '1u 50V', (109, sw_y + 2), f_c08)
	w((qx, sw_y), (108, sw_y), (108, sw_y - 2), c6['1'])
	w((108, sw_y), (108, sw_y + 2), c7['1'])
	w(c6['2'], (114, sw_y - 2), (114, sw_y), (116, sw_y))
	w(c7['2'], (114, sw_y + 2), (114, sw_y))
	l1 = horiz(s, 'Device:L', 'L1', '33u 3A', (116, sw_y), f_l)
	t1 = s.sym('board:XRSUTFURS18.5-H1', 'T1', 'XRSUTFURS18.5-H1', at=(128, 30), fp='board:XR_XRSUTFURS18.5-H1', rp=(0, -3.5), vp=(0, 3.8))
	w(l1['2'], (123, sw_y), (123, t1['1'][1]), t1['1'])
	s.nc(t1['2'])
	w(t1['3'], (124, t1['3'][1]), (124, gy))
	w(t1['4'], (133, t1['4'][1]), (133, gy))

	j2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(149, 28), fp=f_hv, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
	w(t1['5'], j2['1'])
	s.label('HV', (137, 28))
	j3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(149, 34), fp=f_hv, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
	w(j3['1'], (163, 34), (163, gy), (160, gy))  # モニタ回路の右側を迂回して交差を防ぐ

	mx = 138  # C8-C10 (10pF 3kV x3) を 1/1000 ピークモニタと A2 自励帰還で共用
	y = 28
	for ref in ('C8', 'C9', 'C10'):
		cs = vert(s, 'Device:C', ref, '10p 3kV', (mx, y + 1.5), f_c18)
		w((mx, y), cs['1'])
		y = cs['2'][1] + 0.5
		w(cs['2'], (mx, y))
	md_y = y + 1
	w((mx, y), (mx, md_y), (144, md_y))
	c13 = horiz(s, 'Device:C', 'C13', '22p', (129, md_y), f_c)  # 自励帰還タップ (DIV_D -> FB_A)
	w((mx, md_y), c13['2'])
	s.label('FB_A', c13['1'])
	c11 = vert(s, 'Device:C', 'C11', '470p', (136, md_y + 1), f_c)
	w((mx, md_y), (136, md_y), c11['1'])
	w(c11['2'], (136, gy))
	d7 = dio(schlib, s, 'Diode:1N4148W', 'D7', '1N4148W', (140, md_y + 1), f_sod)
	w((140, md_y), d7['1'])
	w(d7['2'], (140, gy))
	d8 = s.sym('Diode:1N4148W', 'D8', '1N4148W', rot=180, pin=('2', (144, md_y)), fp=f_sod, rp=(0, -1.3), vp=(0, 1.3))
	c12 = vert(s, 'Device:C', 'C12', '470p', (150, md_y + 1), f_c)
	w(d8['1'], (150, md_y), c12['1'])
	w(c12['2'], (150, gy))
	r5 = horiz(s, 'Device:R', 'R5', '2M', (151, md_y), f_r)
	w((150, md_y), r5['1'])
	r6 = vert(s, 'Device:R', 'R6', '180k', (157, md_y + 1), f_r)  # C13=22pF 分岐を補正し MON = Vpk/1000 を維持
	w(r5['2'], (157, md_y), r6['1'])
	w(r6['2'], (157, gy))
	j4 = s.sym('Connector_Generic:Conn_01x02', 'J4', 'MON', pin=('1', (161, md_y)), fp=f_h2, rp=(1.6, -0.5), vp=(1.6, 1.2))
	w((157, md_y), j4['1'])
	w(j4['2'], (160, j4['2'][1]), (160, gy))
	s.label('MON', (158, md_y))

	s.text('2次RC位相遅れ帰還 (47k/100p x2)\n無負荷 30kHz 安全ロック / 点灯時 24-25kHz 自動追従', (38, 47), 1.3)
	s.text('LM393 Ch.1: 反転ヒステリシス比較\nCh.2: SD# 立ち上がり 15us 起動キック', (44, 19), 1.3)
	s.text('発振表示 LED (D06)', (108, 45), 1.3)
	s.text('1/1000 ピークモニタ (共用分圧)\nJ04 をテスター (10MΩ) で測定', (145, 40), 1.3)
	s.text('高圧出力 (M3)\n無負荷 2.2-2.3 kVrms / 点灯時 1.6 kVrms', (136, 22), 1.3)
	s.shift(-5, 2)
	return s


def root(schlib: Any, sheets: list[tuple[str, str, str]]) -> Any:
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board04 全体図 (案A2: 発振ICなし自励共振)', (
		'100x100 mm 以内のフォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P: 給電 (HUSB238 + LM5155 20V昇圧, 1xx) / C: 制御 (2xx) / 1,2,3: 案A2 自励共振 (3xx,4xx,5xx)',
		'方針: board04/方針.md、シミュレーション検証: board04/design/power40.py, resonance42.py'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('給電回路 P\n\nUSB-C (右端)\nHUSB238 最大20V交渉\nLM5155 19.2V昇圧\nPGOOD 出力', (13, 30), 1.4)
	s.text('制御回路 C\n(マイコン未搭載)\n\nV+ 3系統分配\nV+ ジャンパ x3\nPG / EN ヘッダ\n(PGOOD連動/バースト)', (45, 29), 1.4)
	for i, y in enumerate((14, 30.5, 47)):
		s.text('自励共振 %d (案A2)\nLM393 + IR2104 + AO3400A x2\nXRSUTFURS18.5-H1\n20V -> 1.6kV / 18W (自動追従)' % (i + 1), (79, y + 3.5), 1.25)
		s.line((64, y + 5), (78, y + 5))
		s.text('J2%d1 - J%d01\nV+, EN, GND, EN, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.2)
		s.line((100, y + 5), (104, y + 5))
		s.text('HV %d\n+ MON' % (i + 1), (101, y + 7), 1.2)
	s.line((32, 34), (44, 34))
	s.text('J102 - J201\nV+, EN, GND, EN, V+', (32.5, 36.5), 1.2)
	s.line((6, 34), (12, 34))
	s.text('USB-C', (6, 33), 1.4)
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P\n※ 5 ピンは完全対称 (V+, EN, GND, EN, V+) のため逆挿しでも動作', (12, 66), 1.4)
	return s


if __name__ == '__main__':
	main()
