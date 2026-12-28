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
	schlib.DATE, schlib.REV = '2026-12-28', '6.2'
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
	print('generated board06 v6.2 schematics and libraries in', out)


def lcsc_map() -> dict[str, str]:  # 2026-12-28 LCSC 実在庫確認済み (Basic -> Preferred -> Extended, 全 28 種)
	return {
		'10': 'C22859',
		'1k': 'C21190',
		'2.2k': 'C4190',
		'4.7k': 'C23162',
		'47k': 'C25819',
		'68k': 'C23231',
		'6.8n': 'C1631',
		'100n': 'C14663',
		'1u 50V': 'C28323',
		'22u 35V': 'C342620',
		'AO3400A': 'C20917',
		'AO3401A': 'C15127',
		'1N4148W': 'C81598',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'BZT52C5V1': 'C19077401',
		'33u 3A': 'C3002653',
		'HUSB238': 'C7471904',
		'XL6008E1': 'C73012',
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


def cm0403cg_fp(S: Any, Sym: Any) -> Any:  # EasyEDA/LCSC C134920 公式 FILTER-SMD_CM0403CG 寸法
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def line(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_line', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('layer', layer))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float, y: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', 2.70, 1.10), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	return S(
		'footprint', 'FILTER-SMD_CM0403CG', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'Mentech CM0403CG SOP-4 common mode choke 4.7mH 800V (LCSC C134920)'),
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


def xl6008_fp(S: Any, Sym: Any) -> Any:  # EasyEDA/LCSC C73012 公式 TO-252-5_L6.6-W5.8-P1.27-TL 寸法 (0度でJLCPCB一致)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float, y: float, sx: float, sy: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', sx, sy), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	return S(
		'footprint', 'TO-252-5_XL6008E1', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'XLSEMI XL6008E1 TO-252-5 400kHz 3A boost converter (LCSC C73012, Pin6 tab = SW)'),
		fp_text('Reference', 'REF**', 0, -4.1, 'F.SilkS'),
		fp_text('Value', 'XL6008E1', 0, 4.1, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-1.8, -3.1, 4.5, 3.1, 'F.Fab', 0.1),
		S('fp_line', S('start', -1.8, -3.2), S('end', 0.2, -3.2), S('stroke', S('width', 0.12), S('type', Sym('solid'))), S('layer', 'F.SilkS')),
		S('fp_line', S('start', -1.8, 3.2), S('end', 0.2, 3.2), S('stroke', S('width', 0.12), S('type', Sym('solid'))), S('layer', 'F.SilkS')),
		S('fp_circle', S('center', -2.0, -3.3), S('end', -1.8, -3.3), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')),
		rect(-4.90, -3.35, 6.90, 3.35, 'F.CrtYd', 0.05),
		smd('1', -3.543, -2.540, 2.200, 0.826),
		smd('2', -3.543, -1.270, 2.200, 0.826),
		smd('3', -3.543, 0.000, 2.200, 0.826),
		smd('4', -3.543, 1.270, 2.200, 0.826),
		smd('5', -3.543, 2.540, 2.200, 0.826),
		smd('6', 3.543, 0.000, 6.210, 6.210),
	)


def m3_pad_fp(S: Any, Sym: Any) -> Any:
	return S('footprint', 'ScrewTerminal_M3_Pad6.0', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'), S('descr', 'M3 screw terminal for HV electrode: plated hole 3.2 mm, 6 mm pad'), S('property', 'Reference', 'REF**', S('at', 0, -4, 0), S('layer', 'F.SilkS'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('property', 'Value', 'ScrewTerminal_M3_Pad6.0', S('at', 0, 4, 0), S('layer', 'F.Fab'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('attr', Sym('exclude_from_pos_files'), Sym('exclude_from_bom')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'F.CrtYd')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'B.CrtYd')), S('pad', '1', Sym('thru_hole'), Sym('circle'), S('at', 0, 0), S('size', 6, 6), S('drill', 3.2), S('layers', '*.Cu', '*.Mask'), S('zone_connect', 2)))


def library(out: str) -> None:
	from sexp import S, Sym, dump
	lib = S(
		'kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'), S('generator_version', '9.0'),
		urs18_sym(S, Sym),
		cm0403cg_sym(S, Sym),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'XL6008E1', 'U', 'board:TO-252-5_XL6008E1', '3.6-32V 400kHz 3A integrated-switch boost converter, Pin6 tab = SW (LCSC C73012)', [('4', 'VIN', 'power_in', 0), ('2', 'EN', 'input', 2), ('1', 'GND', 'power_in', 4)], [('3', 'SW', 'output', 0), ('6', 'TAB_SW', 'passive', 2), ('5', 'FB', 'input', 4)], w=5, ds='https://jlcpcb.com/partdetail/C73012'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	with open(os.path.join(pretty, 'XR_XRSUTFURS18.5-H1.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(urs18_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'FILTER-SMD_CM0403CG.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(cm0403cg_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'TO-252-5_XL6008E1.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(xl6008_fp(S, Sym)) + '\n')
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
	f_c08 = 'Capacitor_SMD:C_0805_2012Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_l = 'Inductor_SMD:L_Sunlord_MWSA0605S'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	s = schlib.Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy board06 P: HUSB238 PD + XL6008E1 昇圧 (18点)', (
		'HUSB238 20V 交渉 + SW101 & AO3401A x2 並列 (Basic 共用) 主電源入切',
		'XL6008E1 (400kHz・3A NMOS) 5-15V->19.34V 昇圧 / 20V 時は自動素通し',
		'J102: V+, -, GND, -, V+ 対称 5 ピン (逆挿し安全・P-R 直結可)'))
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
	w(f1['2'], (64, bus))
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

	r1 = vert(s, 'Device:R', 'R1', '47k', (56, 16), f_r)  # Basic AO3401A x2 並列主電源スイッチ (47k/47k 分圧で 20V 時 Vgs=-10V < ±12V、ツェナー不要)
	w((56, bus), r1['1'])
	gy = r1['2'][1] + 1
	r2 = vert(s, 'Device:R', 'R2', '47k', (56, gy + 1), f_r)
	w(r1['2'], (56, gy), r2['1'])
	w(r2['2'], (56, sw1['2'][1]), sw1['2'])
	q1 = s.sym('Transistor_FET:AO3401A', 'Q1', 'AO3401A', rot=270, pin=('2', (64, bus)), fp='Package_TO_SOT_SMD:SOT-23', rp=(0, -3.5), vp=(0, -4.5))
	q2 = s.sym('Transistor_FET:AO3401A', 'Q2', 'AO3401A', rot=270, pin=('2', (64, bus + 6)), fp='Package_TO_SOT_SMD:SOT-23', rp=(0, 2.5), vp=(0, 3.5))
	w((64, bus), q2['2'])
	w((56, gy), (60, gy), (60, q2['1'][1]), q2['1'])
	w((60, q2['1'][1]), (60, q1['1'][1]), q1['1'])
	vsw_x = q1['3'][0] + 2
	w(q1['3'], (vsw_x, bus), (86, bus))
	w(q2['3'], (vsw_x, q2['3'][1]), (vsw_x, bus))
	s.label('VIN_SW', (vsw_x + 2, bus))
	s.pwr('PWR_FLAG', (vsw_x + 10, bus))
	c3 = vert(s, 'Device:C', 'C3', '22u 35V', (76, 16), f_c12)
	w((76, bus), c3['1'])
	s.gnd(c3['2'])

	u2 = s.sym('board:XL6008E1', 'U2', 'XL6008E1', at=(96, 30), fp='board:TO-252-5_XL6008E1', rp=(0, -5.2), vp=(0, 5.2))
	w((82, bus), (82, u2['4'][1]), u2['4'])
	w((82, u2['4'][1]), (82, u2['2'][1]), u2['2'])  # EN = VIN_SW で常時有効
	w(u2['1'], (86, u2['1'][1]), (86, 38))
	s.gnd((86, 38))

	l1 = horiz(s, 'Device:L', 'L1', '33u 3A', (86, bus), f_l)
	d3 = s.sym('Device:D_Schottky', 'D3', 'SS54', rot=180, pin=('2', (104, bus)), fp='Diode_SMD:D_SMA', rp=(0, -1.6), vp=(0, 1.6))
	sw_x = 104
	w(l1['2'], (sw_x, bus), d3['2'])
	w(u2['3'], (sw_x, u2['3'][1]), (sw_x, bus))
	w(u2['6'], (sw_x, u2['6'][1]), (sw_x, u2['3'][1]))  # Pin 6 タブも SW へ接続
	s.label('SW', (98, bus))

	w(d3['1'], (126, bus))
	s.label('V+', (112, bus))
	c9 = vert(s, 'Device:C', 'C9', '22u 35V', (114, 16), f_c12)
	w((114, bus), c9['1'])
	s.gnd(c9['2'])
	r6 = vert(s, 'Device:R', 'R6', '68k', (120, 22), f_r)  # 68k / 4.7k -> 1.25 * (1 + 68/4.7) = 19.34 V
	w((120, bus), r6['1'])
	fb_y = r6['2'][1] + 1
	r7 = vert(s, 'Device:R', 'R7', '4.7k', (120, fb_y + 1), f_r)
	w(r6['2'], r7['1'])
	s.gnd(r7['2'])
	w((120, fb_y), (108, fb_y), (108, u2['5'][1]), u2['5'])
	s.label('FB', (110, fb_y))

	j2 = s.sym('Connector_Generic:Conn_01x05', 'J2', 'V+,-,GND,-,V+', at=(132, 24), fp=f_h5, rp=(0.5, -3.8), vp=(0, 3.8))
	w((126, bus), (126, 26))
	for pin in ('1', '5'):
		w((126, j2[pin][1]), j2[pin])
	s.nc(j2['2'], j2['4'])
	w(j2['3'], (128, 24), (128, 29))
	s.gnd((128, 29))

	s.text('USB-C 右端配置\n(裏返し干渉回避)', (8, 20), 1.4)
	s.text('HUSB238: VSET 開放=最大20V\nISET=GND (1.25A以上許容)', (27, 42), 1.3)
	s.text('AO3401A x2 並列 (Basic 共用)\n47k/47k 分圧 (20V->-10V, 5V->-2.5V)', (50, 7), 1.25)
	s.text('XL6008E1 昇圧 (400kHz・3A NMOS・補償内蔵)\n68k/4.7k -> 19.34V (20V入力時は自動素通し)\nP 基板計 18 点 (従来 37 点から -51%)', (88, 42), 1.3)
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
		'C1 を 1u 50V (C6/C7 と共用) へ統一。SW->R5->OUT, IN->R6+C9->P4 で 120度 3 相リング同期を復活'))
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

	c1 = vert(s, 'Device:C', 'C1', '1u 50V', (28, 16), f_c08)  # 1uF 50V 0805 Basic (C6/C7/C101 と共用・突入電流低減)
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

	d9 = s.sym('Device:D_Zener', 'D9', 'BZT52C5V1', rot=180, pin=('2', (46, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))  # VG-SW ±5.8V クランプ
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
	w(l1['2'], (84, sw_y), (84, t1['3'][1]), t1['3'])
	s.nc(t1['2'])
	w(t1['1'], (87, t1['1'][1]), (87, 22), (89, 22), (89, gy))

	t2 = s.sym('board:CM0403CG', 'T2', 'CM0403CG', at=(106, 52), fp='board:FILTER-SMD_CM0403CG', rp=(0, -3.4), vp=(0, 3.4))
	w(t1['4'], (101, t1['4'][1]), (101, t2['1'][1]), t2['1'])
	s.label('P4', (101, 43))
	w(t2['4'], (101, t2['4'][1]), (101, gy))
	w(t2['2'], (119, t2['2'][1]))
	s.label('SW', (113, t2['2'][1]))
	w(t2['3'], (120, t2['3'][1]))
	s.label('CT2', (114, t2['3'][1]))
	c8 = vert(s, 'Device:C', 'C8', '6.8n', (115, t2['2'][1] + 0.5), f_c)
	w((115, t2['2'][1]), c8['1'])
	w(c8['2'], (115, t2['3'][1]))
	r3 = vert(s, 'Device:R', 'R3', '4.7k', (119, t2['2'][1] + 0.5), f_r)
	w((119, t2['2'][1]), r3['1'])
	w(r3['2'], (119, t2['3'][1]))
	r4 = horiz(s, 'Device:R', 'R4', '10', (120, t2['3'][1]), f_r)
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
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board06 全体図 (XL6008E1 最小給電 + 二次 CT + 120度リング・101点)', (
		'100x100 mm 以内のフォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P: XL6008E1+HUSB238+SW (18点) / C: 分配+J202 (8点) / R1-3: IC 0個・高圧C 0個 (25点x3)',
		'方針: board06/方針.md、検証: board06/design/power60.py, resonance54.py'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('最小給電回路 P (18点)\n\nUSB-C (右端)\nHUSB238 最大20V交渉\nSW101 + AO3401A x2\nXL6008E1 19.34V昇圧\n20V時 SS54 自動素通し', (13, 28.5), 1.25)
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
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P\n※ 電源対称 5 ピン + J202 で 120度 3 相 / 独立自励を切替', (12, 66), 1.4)
	return s


if __name__ == '__main__':
	main()
