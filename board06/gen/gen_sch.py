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
	schlib.NS = uuid.UUID('6f1f2a52-7d0e-4c55-9d5c-20261228bb06')
	schlib.DATE, schlib.REV = '2026-12-28', '6.1'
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
	print('generated board06 v6.1 schematics and libraries in', out)


def lcsc_map() -> dict[str, str]:  # 2026-12-28 LCSC 実在庫確認済み (Basic -> Preferred -> Extended)
	return {
		'10': 'C22859',
		'1k': 'C21190',
		'2.2k': 'C4190',
		'4.7k': 'C23162',
		'10k': 'C25804',
		'22k': 'C31850',
		'47k': 'C25819',
		'56k': 'C23206',
		'100k': 'C25803',
		'182k': 'C22894',
		'47m 1206': 'C56322227',
		'100p': 'C14858',
		'6.8n': 'C1631',
		'10n': 'C57112',
		'33n': 'C1614',
		'100n': 'C14663',
		'1u 50V': 'C28323',
		'2.2u 16V': 'C23630',
		'10u 50V': 'C440198',
		'22u 35V': 'C342620',
		'220u 25V': 'C2992606',
		'AO3400A': 'C20917',
		'AO3401A': 'C15127',
		'2N7002': 'C8545',
		'Si2318CDS': 'C14498',
		'AO4407A': 'C16072',
		'1N4148W': 'C81598',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'BZT52C5V1': 'C19077401',
		'BZT52C10': 'C19077408',
		'GREEN': 'C2297',
		'33u 3A': 'C3002653',
		'HUSB238': 'C7471904',
		'LM5155': 'C545416',
		'XRSUTFURS18.5-H1': 'C49451324',
		'CM0403CG': 'C134920',
		'USB-C': 'C165948',
		'POWER': 'C431540',
		'2A hold 30V': 'C960026',
		'V+,-,GND,-,V+': 'C492404',
		'V+,-,GND,-,V+ (F)': 'C50950',
		'V+,IN,GND,OUT,V+': 'C492404',
		'V+,IN,GND,OUT,V+ (F)': 'C50950',
		'OUT / IN (F)': 'C2897404',
		'V+': 'C492401',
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


def cm0403cg_sym(S: Any, Sym: Any) -> Any:
	name = 'CM0403CG'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (2.54, 0.847, -0.847):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.5, y - 0.847), S('end', -2.54, y - 1.693), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 1.693), S('mid', 1.5, y - 0.847), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 2.54), S('xy', x, -2.54)), st, S('fill', S('type', Sym('none')))))
	for x in (-3.3, 3.3):  # 公式結線: Pin1(dot)-Pin4 が巻線1、Pin2(dot)-Pin3 が巻線2
		g.append(S('circle', S('center', x, 1.9), S('radius', 0.28), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S('symbol', name + '_1_1', pin('1', 'W1_DOT', -7.62, 2.54, 0), pin('4', 'W1_END', -7.62, -2.54, 0), pin('2', 'W2_DOT', 7.62, 2.54, 180), pin('3', 'W2_END', 7.62, -2.54, 180))
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 5.08), prop(S, Sym, 'Value', name, 0, -5.08), prop(S, Sym, 'Footprint', 'board:FILTER-SMD_CM0403CG', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C134920', 0, 0, True), prop(S, Sym, 'Description', '4.7mH 1:1 800V 0.7Ohm SOP-4 common mode choke as secondary CT (Mentech CM0403CG, LCSC C134920)', 0, 0, True), g, p)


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


def cm0403cg_fp(S: Any, Sym: Any) -> Any:  # EasyEDA/LCSC C134920 公式 FILTER-SMD_CM0403CG 寸法 (パッド中心 ±3.50 x ±1.27, 2.70x1.10 mm)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def line(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_line', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('layer', layer))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float, y: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', 2.70, 1.10), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	f = S(
		'footprint', 'FILTER-SMD_CM0403CG', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'Mentech CM0403CG SOP-4 common mode choke 4.7mH 800V (LCSC C134920, body 7.0x5.9mm, pad span 9.7mm)'),
		fp_text('Reference', 'REF**', 0, 0, 'F.SilkS'),
		fp_text('Value', 'CM0403CG', 0, 3.7, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-3.50, -2.95, 3.50, 2.95, 'F.Fab', 0.1),
		line(-3.50, -2.95, 3.50, -2.95, 'F.SilkS', 0.12),
		line(-3.50, 2.95, 3.50, 2.95, 'F.SilkS', 0.12),
		S('fp_circle', S('center', -2.8, -2.4), S('end', -2.6, -2.4), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')),
		rect(-5.10, -3.20, 5.10, 3.20, 'F.CrtYd', 0.05),
		smd('1', -3.50, -1.27),
		smd('2', -3.50, 1.27),
		smd('3', 3.50, 1.27),
		smd('4', 3.50, -1.27),
	)
	return f


def m3_pad_fp(S: Any, Sym: Any) -> Any:
	return S('footprint', 'ScrewTerminal_M3_Pad6.0', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'), S('descr', 'M3 screw terminal for HV electrode: plated hole 3.2 mm, 6 mm pad'), S('property', 'Reference', 'REF**', S('at', 0, -4, 0), S('layer', 'F.SilkS'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('property', 'Value', 'ScrewTerminal_M3_Pad6.0', S('at', 0, 4, 0), S('layer', 'F.Fab'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('attr', Sym('exclude_from_pos_files'), Sym('exclude_from_bom')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'F.CrtYd')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'B.CrtYd')), S('pad', '1', Sym('thru_hole'), Sym('circle'), S('at', 0, 0), S('size', 6, 6), S('drill', 3.2), S('layers', '*.Cu', '*.Mask'), S('zone_connect', 2)))


def library(out: str) -> None:
	from sexp import S, Sym, dump
	lib = S(
		'kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'), S('generator_version', '9.0'),
		urs18_sym(S, Sym),
		cm0403cg_sym(S, Sym),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'LM5155', 'U', 'Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65', 'Wide-VIN 2.2MHz nonsynchronous boost controller with PGOOD (LCSC C545416)', [('1', 'BIAS', 'power_in', 0), ('12', 'UVLO', 'input', 2), ('9', 'SS', 'passive', 4), ('10', 'RT', 'passive', 6), ('6', 'COMP', 'passive', 8), ('7', 'AGND', 'power_in', 10)], [('2', 'VCC', 'power_out', 0), ('3', 'GATE', 'output', 2), ('5', 'CS', 'input', 4), ('8', 'FB', 'input', 6), ('11', 'PGOOD', 'open_collector', 8), ('4', 'PGND', 'power_in', 10), ('13', 'EP', 'power_in', 11)], w=6, ds='https://www.ti.com/lit/ds/symlink/lm5155.pdf'),
		ic_sym(S, Sym, 'AO4407A', 'Q', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', '-30V -14A 14mOhm P-ch MOSFET SOIC-8 (LCSC C16072)', [('1', 'S1', 'passive', 0), ('2', 'S2', 'passive', 1), ('3', 'S3', 'passive', 2), ('4', 'G', 'input', 4)], [('5', 'D1', 'passive', 0), ('6', 'D2', 'passive', 1), ('7', 'D3', 'passive', 2), ('8', 'D4', 'passive', 3)], w=4, ds='https://jlcpcb.com/partdetail/C16072'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	with open(os.path.join(pretty, 'XR_XRSUTFURS18.5-H1.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(urs18_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'FILTER-SMD_CM0403CG.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(cm0403cg_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'ScrewTerminal_M3_Pad6.0.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(m3_pad_fp(S, Sym)) + '\n')
	with open(os.path.join(out, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.kicad_sym")(options "")(descr "plasmatoy board06 symbols"))\n)\n')
	with open(os.path.join(out, 'fp-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.pretty")(options "")(descr "plasmatoy board06 footprints"))\n)\n')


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
	f_cel = 'Capacitor_SMD:CP_Elec_6.3x7.7'
	f_l = 'Inductor_SMD:L_Sunlord_MWSA0605S'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_led = 'LED_SMD:LED_0805_2012Metric'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	s = schlib.Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy board06 P: 給電回路 (HUSB238 PD + LM5155 昇圧 + PGOOD 出力遮断)', (
		'HUSB238 で最大 20V を交渉し、LM5155 で 19.2V へ昇圧・2.13A ピーク制限 (20V 入力時は SS54 経由で自動素通し)',
		'PGOOD 連動出力ロードスイッチ Q104 (AO4407A) + C113 (220uF) により、弱い充電器でも 17.3V 遮断/18.2V 再投入で 3 枚同時点灯',
		'J102 は V+, -, GND, -, V+ の対称 5 ピン (board02 互換: 逆挿し安全・C なし 1 枚直結試験も安全)'))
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
	w(f1['2'], (60, bus))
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

	sw1 = s.sym('Switch:SW_SPDT', 'SW1', 'POWER', pin=('1', (51, u1['10'][1])), fp='Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02', rp=(0, -2.6), vp=(0, 2.6))
	w(u1['10'], sw1['1'])
	s.nc(sw1['3'])
	q1 = s.sym('board:AO4407A', 'Q1', 'AO4407A', at=(66, 16), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(0, -4.5), vp=(0, 4.5))
	w((60, bus), (60, q1['1'][1]), q1['1'])
	w((60, q1['1'][1]), (60, q1['2'][1]), q1['2'])
	w((60, q1['2'][1]), (60, q1['3'][1]), q1['3'])
	r1 = vert(s, 'Device:R', 'R1', '100k', (56, 16), f_r)
	d2 = dio(schlib, s, 'Device:D_Zener', 'D2', 'BZT52C10', (52, 16), f_sod)  # Vgs を -10V にクランプして Q1 を保護
	c2 = vert(s, 'Device:C', 'C2', '100n', (48, 16), f_c)
	for x in (48, 52, 56):
		w((x, bus), (x, 16))
	gy_q1 = q1['4'][1]
	w(c2['2'], (48, gy_q1), (52, gy_q1), (56, gy_q1), q1['4'])
	w(d2['2'], (52, gy_q1))
	w(r1['2'], (56, gy_q1))
	r2 = vert(s, 'Device:R', 'R2', '47k', (56, gy_q1 + 1), f_r)
	w((56, gy_q1), r2['1'])
	w(r2['2'], (56, sw1['2'][1]), sw1['2'])

	vsw_x = 73
	w(q1['5'], (vsw_x, q1['5'][1]), (vsw_x, bus), (101, bus))
	for pnum in ('6', '7', '8'):
		w(q1[pnum], (vsw_x, q1[pnum][1]), (vsw_x, q1['5'][1]))
	s.label('VIN_SW', (75, bus))
	s.pwr('PWR_FLAG', (78, bus))
	c3 = vert(s, 'Device:C', 'C3', '22u 35V', (76, 16), f_c12)
	c4 = vert(s, 'Device:C', 'C4', '100n', (80, 16), f_c)
	for cpart, x in ((c3, 76), (c4, 80)):
		w((x, bus), cpart['1'])
		s.gnd(cpart['2'])

	u2 = s.sym('board:LM5155', 'U2', 'LM5155', at=(91, 36), fp='Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65', rp=(0, -8.2), vp=(0, 8.2))
	w((83, bus), (83, u2['1'][1]), u2['1'])  # UVLO は耐圧 45V のため R111 なしで VIN_SW へ直結
	w((83, u2['1'][1]), (83, u2['12'][1]), u2['12'])
	c8 = vert(s, 'Device:C', 'C8', '10n', (68, u2['9'][1] + 1), f_c)
	w(u2['9'], (68, u2['9'][1]), c8['1'])
	s.gnd(c8['2'])
	r8 = vert(s, 'Device:R', 'R8', '56k', (73, u2['10'][1] + 1), f_r)  # 発振周波数 ~388 kHz
	w(u2['10'], (73, u2['10'][1]), r8['1'])
	s.gnd(r8['2'])
	cy = u2['6'][1]
	w(u2['6'], (78, cy), (78, cy + 2))
	r5 = vert(s, 'Device:R', 'R5', '22k', (78, cy + 2), f_r)
	c6 = vert(s, 'Device:C', 'C6', '33n', (78, r5['2'][1] + 1), f_c)
	w(r5['2'], c6['1'])
	s.gnd(c6['2'])
	c7 = vert(s, 'Device:C', 'C7', '100p', (82, cy + 2), f_c)
	w((78, cy), (82, cy), c7['1'])
	s.gnd(c7['2'])
	w(u2['7'], (84, u2['7'][1]), (84, 49))
	s.gnd((84, 49))
	w(u2['4'], (99, u2['4'][1]), (99, 50))
	w(u2['13'], (99, u2['13'][1]), (99, 50))
	s.gnd((99, 50))
	vcc_y = 20
	w(u2['2'], (101, u2['2'][1]), (101, vcc_y), (108, vcc_y))
	c5 = vert(s, 'Device:C', 'C5', '2.2u 16V', (104, vcc_y + 1), f_c)
	w((104, vcc_y), c5['1'])
	s.gnd(c5['2'])
	s.label('VCC_7V', (102, vcc_y))

	l1 = horiz(s, 'Device:L', 'L1', '33u 3A', (101, bus), f_l)
	d3 = s.sym('Device:D_Schottky', 'D3', 'SS54', rot=180, pin=('2', (114, bus)), fp='Diode_SMD:D_SMA', rp=(0, -1.6), vp=(0, 1.6))
	sw_x = 113
	w(l1['2'], (sw_x, bus), d3['2'])
	s.label('SW', (109, bus))
	q2 = s.sym('Transistor_FET:2N7002', 'Q2', 'Si2318CDS', pin=('1', (110, u2['3'][1])), fp='Package_TO_SOT_SMD:SOT-23', rp=(3.0, -0.6), vp=(3.5, 0.8))
	w(u2['3'], q2['1'])
	w(q2['3'], (q2['3'][0], bus), (sw_x, bus))
	cs_y = u2['5'][1]
	w(q2['2'], (q2['2'][0], cs_y), u2['5'])
	r4 = vert(s, 'Device:R', 'R4', '47m 1206', (q2['2'][0], cs_y + 1), f_r12)  # ピーク 2.13 A 電流制限
	w((q2['2'][0], cs_y), r4['1'])
	s.gnd(r4['2'])

	w(d3['1'], (139, bus))
	s.label('V_BOOST', (120, bus))
	c9 = vert(s, 'Device:C', 'C9', '22u 35V', (120, 16), f_c12)  # 高周波リプル吸収用 MLCC
	w((120, bus), c9['1'])
	s.gnd(c9['2'])
	c13 = vert(s, 'Device:C_Polarized', 'C13', '220u 25V', (125, 16), f_cel)  # PGOOD 遮断時のエネルギー貯め込み容量
	w((125, bus), c13['1'])
	s.gnd(c13['2'])
	r6 = vert(s, 'Device:R', 'R6', '182k', (129, 24), f_r)  # 182k / 10k で 19.2 V 設定 (Q104 より前段で帰還)
	w((129, bus), r6['1'])
	fb_y = r6['2'][1] + 1
	r7 = vert(s, 'Device:R', 'R7', '10k', (129, fb_y + 1), f_r)
	w(r6['2'], r7['1'])
	s.gnd(r7['2'])
	w((129, fb_y), (118, fb_y), (118, u2['8'][1]), u2['8'])
	s.label('FB', (121, fb_y))

	pg_y = u2['11'][1]
	pg_bus = pg_y + 3
	w(u2['11'], (104, pg_y), (104, pg_bus), (133, pg_bus), (133, pg_y))
	r9 = vert(s, 'Device:R', 'R9', '10k', (108, vcc_y + 1), f_r)
	w((108, vcc_y), r9['1'])
	s.label('PGOOD', r9['2'])
	s.label('PGOOD', (120, pg_bus))
	q3 = s.sym('Transistor_FET:2N7002', 'Q3', '2N7002', pin=('1', (133, pg_y)), fp='Package_TO_SOT_SMD:SOT-23', rp=(2.8, -0.6), vp=(3.2, 0.8))
	s.gnd(q3['2'])
	q3d = q3['3']
	r10 = vert(s, 'Device:R', 'R10', '4.7k', (q3d[0], 16), f_r)
	w((q3d[0], bus), r10['1'])
	d4 = dio(schlib, s, 'Device:LED', 'D4', 'GREEN', (q3d[0], 21), f_led, up=False)
	w(r10['2'], d4['2'])
	w(d4['1'], q3d)

	q4 = s.sym('board:AO4407A', 'Q4', 'AO4407A', at=(145, 16), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(0, -4.5), vp=(0, 4.5))  # PGOOD 連動出力ロードスイッチ
	w((139, bus), (139, q4['1'][1]), q4['1'])
	w((139, q4['1'][1]), (139, q4['2'][1]), q4['2'])
	w((139, q4['2'][1]), (139, q4['3'][1]), q4['3'])
	c12 = vert(s, 'Device:C', 'C12', '10n', (135, 16), f_c)  # Q4 投入ソフトスタート (約 50 us)
	r12 = vert(s, 'Device:R', 'R12', '10k', (138, 16), f_r)
	w((135, bus), c12['1'])
	w((138, bus), r12['1'])
	gy_q4 = q4['4'][1]
	w(c12['2'], (135, gy_q4), (138, gy_q4), q4['4'])
	w(r12['2'], (138, gy_q4))
	r13 = vert(s, 'Device:R', 'R13', '10k', (138, gy_q4 + 1), f_r)  # 10k/10k で Vgs = -9.6 V (Q3 OFF 時は 0 V 完全遮断)
	w((138, gy_q4), r13['1'])
	w(r13['2'], (138, q3d[1]), q3d)

	ox = 152
	w(q4['5'], (ox, q4['5'][1]), (ox, bus), (ox + 2, bus))
	for pnum in ('6', '7', '8'):
		w(q4[pnum], (ox, q4[pnum][1]), (ox, q4['5'][1]))
	s.label('V+', (ox + 1, bus))
	j2 = s.sym('Connector_Generic:Conn_01x05', 'J2', 'V+,-,GND,-,V+', at=(ox + 8, 24), fp=f_h5, rp=(0.5, -3.8), vp=(0, 3.8))
	w((ox + 2, bus), (ox + 2, 26))
	for pin in ('1', '5'):
		w((ox + 2, j2[pin][1]), j2[pin])
	s.nc(j2['2'], j2['4'])
	w(j2['3'], (ox + 4, 24), (ox + 4, 29))
	s.gnd((ox + 4, 29))

	s.text('USB-C 右端配置\n(裏返し干渉回避)', (8, 20), 1.4)
	s.text('HUSB238: VSET 開放=最大20V\nISET=GND (1.25A以上許容)', (27, 42), 1.3)
	s.text('LM5155 昇圧 (400kHz, 19.2V)\nR104=47mOhm -> ピーク2.13A制限\n20V入力時は自動素通し', (82, 52), 1.3)
	s.text('PGOOD 出力遮断 (Q104 + C113 220uF)\n17.3V で遮断 / 18.2V で 3 枚同時再投入\nD104 (V+ OK) 同時点灯', (120, 8), 1.3)
	s.shift(2, 6)
	return s


def control(schlib: Any) -> Any:
	f_s5 = 'Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical'
	f_s6 = 'Connector_PinSocket_2.54mm:PinSocket_2x03_P2.54mm_Vertical'
	f_h2 = 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
	s = schlib.Sheet('C_control', 'control.kicad_sch', 'A4', 'plasmatoy board06 C: 分配・120度位相リング結線基板 (V+ジャンパ + J202)', (
		'P から受けた V+/GND を 3 枚の共振基板へ分配 (各系統に V+ ジャンパ J210/J220/J230)',
		'board02 互換の J202 (OUT1-3 / IN1-3) パッチソケットで 120 度 3 相リング同期 / 180 度 / 独立自励を切替',
		'5 ピンは V+, IN, GND, OUT, V+ の対称電源配置 (逆挿し安全・P-R 直結試験にも対応)'))
	s.gnd_name = 'GND_C'
	w = s.wire
	j1 = s.sym('Connector:Conn_01x05_Socket', 'J1', 'V+,-,GND,-,V+ (F)', at=(12, 16), mirror='y', fp=f_s5, rp=(-1, -3.8), vp=(-2, 7))
	for pin in ('1', '5'):
		w(j1[pin], (22, j1[pin][1]))
	s.nc(j1['2'], j1['4'])
	w((22, j1['1'][1]), (22, j1['5'][1]))
	w(j1['3'], (16, j1['3'][1]), (16, 26))
	s.gnd((16, 26))
	s.pwr('PWR_FLAG', (16, 25), rot=90)
	s.pwr('PWR_FLAG', (22, j1['1'][1]))
	w((22, j1['1'][1]), (32, j1['1'][1]), (32, 48))
	s.label('V+', (24, j1['1'][1]))

	for n, y in enumerate((16, 33, 50), 1):
		jp = s.sym('Connector_Generic:Conn_01x02', 'J%d0' % n, 'V+', at=(38, y - 2), fp=f_h2, rp=(1.6, -0.2), vp=(1.6, 1.0))
		w((32, jp['1'][1]), jp['1'])
		j = s.sym('Connector:Conn_01x05_Socket', 'J%d1' % n, 'V+,IN,GND,OUT,V+ (F)', at=(64, y), fp=f_s5, rp=(0.5, -3.8), vp=(0, 3.8))
		w(jp['2'], (35, jp['2'][1]), (35, y + 1), (44, y + 1), (44, j['1'][1]), (54, j['1'][1]), (54, j['5'][1]))
		for pin in ('1', '5'):
			w((54, j[pin][1]), j[pin])
		s.label('V%d' % n, (46, j['1'][1]))
		w(j['3'], (59, y))
		s.gnd((59, y), rot=270)
		w(j['2'], (58, j['2'][1]))
		s.label('IN%d' % n, (58, j['2'][1]))
		w(j['4'], (58, j['4'][1]))
		s.label('OUT%d' % n, (58, j['4'][1]))
		s.text('二次 CT 自励共振基板 %d へ' % n, (67, y), 1.4)

	j2 = s.sym('Connector_Generic:Conn_02x03_Odd_Even', 'J2', 'OUT / IN (F)', pin=('1', (86, 28)), fp=f_s6, rp=(1.5, -2.0), vp=(1.5, 2.2))
	for n in (1, 2, 3):
		p_out, p_in = j2[str(2 * n - 1)], j2[str(2 * n)]
		w(p_out, (p_out[0] - 4, p_out[1]))
		s.label('OUT%d' % n, (p_out[0] - 4, p_out[1]))
		w(p_in, (p_in[0] + 4, p_in[1]))
		s.label('IN%d' % n, (p_in[0] + 4, p_in[1]))

	s.text('J202 (オス-オス ジャンパ線):\n・無結線 = 3 枚独立自励\n・輪 (120度 3相) = OUT1-IN2, OUT2-IN3, OUT3-IN1\n・2枚 (180度) = OUT1-IN2, OUT2-IN1', (8, 36), 1.25)
	s.shift(4, 4)
	return s


def resonant(schlib: Any) -> Any:
	f_r = 'Resistor_SMD:R_0603_1608Metric'
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c08 = 'Capacitor_SMD:C_0805_2012Metric'
	f_l = 'Inductor_SMD:L_Sunlord_MWSA0605S'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	f_hv = 'board:ScrewTerminal_M3_Pad6.0'
	s = schlib.Sheet('resonant', 'resonant.kicad_sch', 'A3', 'plasmatoy board06 1/2/3: 二次 Pin 4 直列 CT 自励共振 + 120度リング同期 (25点/枚)', (
		'board05 の高圧コンデンサ 3 個 + 2 次 RC を廃止し、二次 GND 側 (Pin 4) 直列 CM0403CG (4.7mH 1:1) で高速帰還',
		'BZT52C5V1 x2 でコア V*us 余裕と |Vgs|<8V を両立。高容量負荷 Ce=40pF 効率 66.5% -> 75.9% (+9.4pt)',
		'SW -> R5(1k) -> OUT、IN -> R6(2.2k) + C9(100n) -> P4 (180度反転) の 3 点追加で 120度 3 相リング同期を復活'))
	w = s.wire
	vy = 14
	gy = 68

	j1 = s.sym('Connector_Generic:Conn_01x05', 'J1', 'V+,IN,GND,OUT,V+', at=(14, 30), mirror='y', fp=f_h5, rp=(-1, -3.8), vp=(1, 3.8))
	for pin in ('1', '5'):
		w(j1[pin], (22, j1[pin][1]))
	w((22, j1['5'][1]), (22, vy))
	s.label('V+', (24, vy))
	s.pwr('PWR_FLAG', (25, vy))
	w(j1['3'], (19, 30), (19, gy), (128, gy))
	s.label('GND', (23, gy))
	s.pwr('PWR_FLAG', (21, gy))
	w(j1['2'], (21, j1['2'][1]), (21, 48), (24, 48))
	s.label('IN', (22, 48))
	r6 = horiz(s, 'Device:R', 'R6', '2.2k', (24, 48), f_r)  # 120 度リング入力 (IN -> R6 -> C9 -> P4 180度反転注入)
	c9 = horiz(s, 'Device:C', 'C9', '100n', (30, 48), f_c)
	w(r6['2'], c9['1'])
	w(c9['2'], (36, 48))
	s.label('P4', (36, 48))
	w(j1['4'], (20, j1['4'][1]), (20, 56), (24, 56))
	s.label('OUT', (22, 56))
	r5 = horiz(s, 'Device:R', 'R5', '1k', (24, 56), f_r)  # 120 度リング出力 (SW -> R5 -> OUT 保護抵抗)
	w(r5['2'], (32, 56))
	s.label('SW', (32, 56))

	c1 = vert(s, 'Device:C', 'C1', '10u 50V', (28, 16), f_c08)  # 給電 P (C113=220uF) 再投入時のチャージシェアを抑える 10uF 50V Basic
	w((28, vy), c1['1'])
	w(c1['2'], (28, gy))

	bx = 44  # AB 級自己起動バイアス (47k + 1N4148W x4 + 100n AC バイパス x2)
	r1 = vert(s, 'Device:R', 'R1', '47k', (bx, 16), f_r)
	w((bx, vy), r1['1'])
	gn_y = 22
	w(r1['2'], (bx, gn_y))
	d1 = dio(schlib, s, 'Diode:1N4148W', 'D1', '1N4148W', (bx, gn_y + 1), f_sod, up=False)
	w((bx, gn_y), d1['2'])
	d2 = dio(schlib, s, 'Diode:1N4148W', 'D2', '1N4148W', (bx, d1['1'][1] + 1), f_sod, up=False)
	w(d1['1'], d2['2'])
	vg_y = d2['1'][1] + 1
	d3 = dio(schlib, s, 'Diode:1N4148W', 'D3', '1N4148W', (bx, vg_y + 1), f_sod, up=False)
	w(d2['1'], (bx, vg_y), d3['2'])
	d4 = dio(schlib, s, 'Diode:1N4148W', 'D4', '1N4148W', (bx, d3['1'][1] + 1), f_sod, up=False)
	w(d3['1'], d4['2'])
	gp_y = d4['1'][1] + 1
	r2 = vert(s, 'Device:R', 'R2', '47k', (bx, gp_y + 2), f_r)
	w(d4['1'], (bx, gp_y), r2['1'])
	w(r2['2'], (bx, gy))
	c2 = vert(s, 'Device:C', 'C2', '100n', (bx - 4, gn_y + 2), f_c)  # GN-VG を交流短絡
	w((bx, gn_y), (bx - 4, gn_y), c2['1'])
	w(c2['2'], (bx - 4, vg_y), (bx, vg_y))
	c3 = vert(s, 'Device:C', 'C3', '100n', (bx - 4, vg_y + 2), f_c)  # VG-GP を交流短絡
	w((bx - 4, vg_y), c3['1'])
	w(c3['2'], (bx - 4, gp_y), (bx, gp_y))
	s.label('GN', (bx, gn_y))
	s.label('VG', (bx - 4, vg_y))

	q1 = s.sym('Transistor_FET:2N7002', 'Q1', 'AO3400A', pin=('1', (58, gn_y)), fp='Package_TO_SOT_SMD:SOT-23', rp=(3.0, -0.6), vp=(3.5, 0.8))  # 上側 N-MOS (ソース共通・貫通ゼロ)
	q2 = s.sym('Transistor_FET:AO3401A', 'Q2', 'AO3401A', mirror='x', pin=('1', (58, gp_y)), fp='Package_TO_SOT_SMD:SOT-23', rp=(3.0, -0.6), vp=(3.5, 0.8))  # 下側 P-MOS (mirror='x' で S=上・D=下)
	w((bx, gn_y), q1['1'])
	w((bx, gp_y), q2['1'])
	qx = q1['3'][0]
	w((22, vy), (qx, vy))
	w(q1['3'], (qx, vy))
	sw_y = vg_y
	w(q1['2'], (qx, sw_y), q2['2'])
	w(q2['3'], (qx, gy))
	s.label('SW', (qx + 1, sw_y))

	d9 = s.sym('Device:D_Zener', 'D9', 'BZT52C5V1', rot=180, pin=('2', (46, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))  # VG-SW ±5.8V クランプ (コア飽和防止 + |Vgs|<8V)
	d10 = s.sym('Device:D_Zener', 'D10', 'BZT52C5V1', rot=0, pin=('1', (50, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))
	w((bx, vg_y), d9['2'])
	w(d9['1'], d10['1'])
	w(d10['2'], (qx, vg_y))

	c6 = horiz(s, 'Device:C', 'C6', '1u 50V', (68, sw_y - 2), f_c08)  # 直流阻止 CR
	c7 = horiz(s, 'Device:C', 'C7', '1u 50V', (68, sw_y + 2), f_c08)
	w((qx, sw_y), (67, sw_y), (67, sw_y - 2), c6['1'])
	w((67, sw_y), (67, sw_y + 2), c7['1'])
	w(c6['2'], (73, sw_y - 2), (73, sw_y), (75, sw_y))
	w(c7['2'], (73, sw_y + 2), (73, sw_y))
	l1 = horiz(s, 'Device:L', 'L1', '33u 3A', (75, sw_y), f_l)
	t1 = s.sym('board:XRSUTFURS18.5-H1', 'T1', 'XRSUTFURS18.5-H1', at=(94, 30), fp='board:XR_XRSUTFURS18.5-H1', rp=(0, -3.5), vp=(0, 3.8))
	w(l1['2'], (84, sw_y), (84, t1['3'][1]), t1['3'])  # 一次 Pin3 駆動・Pin1=GND (二次 Pin5=HV・Pin4=P4 と同相極性)
	s.nc(t1['2'])
	w(t1['1'], (87, t1['1'][1]), (87, 22), (89, 22), (89, gy))

	t2 = s.sym('board:CM0403CG', 'T2', 'CM0403CG', at=(106, 52), fp='board:FILTER-SMD_CM0403CG', rp=(0, -3.4), vp=(0, 3.4))  # 二次 Pin 4 (GND 側) 直列 1:1 磁気帰還 CT
	w(t1['4'], (101, t1['4'][1]), (101, t2['1'][1]), t2['1'])
	s.label('P4', (101, 43))
	w(t2['4'], (101, t2['4'][1]), (101, gy))
	w(t2['2'], (119, t2['2'][1]))
	s.label('SW', (113, t2['2'][1]))
	w(t2['3'], (120, t2['3'][1]))
	s.label('CT2', (114, t2['3'][1]))
	c8 = vert(s, 'Device:C', 'C8', '6.8n', (115, t2['2'][1] + 0.5), f_c)  # 位相容量 CCT (SW-CT2)
	w((115, t2['2'][1]), c8['1'])
	w(c8['2'], (115, t2['3'][1]))
	r3 = vert(s, 'Device:R', 'R3', '4.7k', (119, t2['2'][1] + 0.5), f_r)  # 負担抵抗 RBUR (SW-CT2)
	w((119, t2['2'][1]), r3['1'])
	w(r3['2'], (119, t2['3'][1]))
	r4 = horiz(s, 'Device:R', 'R4', '10', (120, t2['3'][1]), f_r)  # ゲート制振抵抗 RG (CT2-VG)
	w(r4['2'], (126, t2['3'][1]))
	s.label('VG', (126, t2['3'][1]))

	j2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(122, 28), fp=f_hv, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
	w(t1['5'], j2['1'])
	s.label('HV', (106, 28))
	j3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(122, 34), fp=f_hv, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
	w(j3['1'], (128, 34), (128, gy))

	s.text('AB 級バイアス + ソース共通 N/P-MOS\n(IC 0 個・貫通ゼロ・BZT52C5V1 ±5.8V 保護)', (36, 11), 1.3)
	s.text('二次 GND 側直列 CT 磁気帰還 (CM0403CG 4.7mH 1:1)\n高圧コンデンサ 0 個・Pin4 電位 ±6.5V 固定\nCCT=6.8nF / RBUR=4.7k / RG=10R', (96, 61), 1.25)
	s.text('高圧出力 (M3・裏面 B.Cu 直結)\n点灯 1.62kV / Ce=40pF 75.9%', (106, 22), 1.3)
	s.shift(-2, 2)
	return s


def root(schlib: Any, sheets: list[tuple[str, str, str]]) -> Any:
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board06 全体図 (二次直列 CT 自励共振 + 120度リング同期・120点)', (
		'100x100 mm 以内のフォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P: 給電+Q104 (37点) / C: 分配+J202 120度パッチ (8点) / R1-3: IC 0個・高圧C 0個 (25点x3)',
		'方針: board06/方針.md、検証: board06/design/power50.py, resonance54.py'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('給電回路 P\n\nUSB-C (右端)\nHUSB238 最大20V交渉\nLM5155 19.2V昇圧\nPGOOD 出力遮断 Q104\n+ 220uF 貯め込み', (13, 28.5), 1.3)
	s.text('分配基板 C\n(8 点構成)\n\nV+ / GND 3 系統分配\nV+ ジャンパ x3\nJ202 (OUT/IN パッチ)\n120度 3相リング同期', (45, 28), 1.3)
	for i, y in enumerate((14, 30.5, 47)):
		s.text('二次 CT 自励共振 %d (25点)\nAO3400A+AO3401A + CM0403CG\n高圧C 0個 + 120度リング端子\n20V -> 1.62kV / 17.5W (86.3%%)' % (i + 1), (79, y + 3.5), 1.2)
		s.line((64, y + 5), (78, y + 5))
		s.text('J2%d1 - J%d01\nV+, IN, GND, OUT, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.15)
		s.line((100, y + 5), (104, y + 5))
		s.text('HV %d' % (i + 1), (101, y + 7), 1.2)
	s.line((32, 34), (44, 34))
	s.text('J102 - J201\nV+, -, GND, -, V+', (32.5, 36.5), 1.2)
	s.line((6, 34), (12, 34))
	s.text('USB-C', (6, 33), 1.4)
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P\n※ 5 ピンは完全対称 (V+, V+, GND, V+, V+) のため逆挿しでも動作', (12, 66), 1.4)
	return s


if __name__ == '__main__':
	main()
