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
	schlib.NS = uuid.UUID('7a2b3c63-8e1f-4d66-ae6d-20261229bb81')
	schlib.DATE, schlib.REV = '2026-12-29', '8.1'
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
	schlib.write(os.path.join(out, 'resonant.kicad_sch'), hide_unit_values(rs.build([('/%s/%s' % (ru, sheets[i][2]), i + 1) for i in (2, 3, 4)], ru)))
	print('generated board08 v8.1 schematics and libraries in', out)


def lcsc_map() -> dict[str, str]:  # 給電・分配は board07 と同じ品番、共振部は 2026-12-29 に在庫を確かめた品番
	return {
		'3.3R': 'C16257',
		'4.7R': 'C23164',
		'1k': 'C21190',
		'4.7k': 'C23162',
		'10k': 'C25804',
		'22k': 'C31850',
		'33k': 'C4216',
		'47k': 'C25819',
		'56k': 'C23206',
		'68k': 'C23231',
		'100k': 'C25803',
		'390k': 'C23150',
		'1.5M': 'C4172',
		'22p 2kV': 'C577126',
		'150p C0G': 'C37298',
		'330p C0G': 'C1664',
		'10n': 'C1589',
		'22n C0G': 'C7500389',
		'100n C0G': 'C170182',
		'100n': 'C14663',
		'1u 50V': 'C28323',
		'4.7u 50V': 'C513768',
		'10u 25V': 'C15850',
		'22u 35V': 'C342620',
		'CSD17578Q3A': 'C205986',
		'AO3401A': 'C15127',
		'B5819W': 'C8598',
		'BAV99': 'C2500',
		'BAT54S': 'C47546',
		'BAT54A': 'C12743',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'1.5u 9.5A': 'C207837',
		'22u 0.9A': 'C83472',
		'33u 3A': 'C3002653',
		'470u': 'C5289239',
		'HUSB238': 'C7471904',
		'XL6008E1': 'C73012',
		'TPS28225': 'C52897',
		'TLV3201': 'C105188',
		'LMR16006X': 'C87080',
		'XREFD25-S251005': 'C52766616',
		'USB-C': 'C165948',
		'POWER': 'C431540',
		'2A hold 30V': 'C960026',
		'V+,-,GND,-,V+': 'C492404',
		'V+,-,GND,-,V+ (F)': 'C50950',
		'V+,IN,GND,OUT,V+ (F)': 'C50950',
		'OUT / IN (F)': 'C2897404',
		'V+': 'C492401',
	}


def hide_unit_values(doc: Any) -> Any:  # 比較器の電源ユニット (unit 2) は型番の文字を出さない (本体側に出ている)
	from sexp import S, Sym
	for node in doc:
		if isinstance(node, list) and node and str(node[0]) == 'symbol' and any(isinstance(c, list) and str(c[0]) == 'unit' and c[1] == 2 for c in node):
			for c in node:
				if isinstance(c, list) and str(c[0]) == 'property' and c[1] == 'Value':
					[e for e in c if isinstance(e, list) and str(e[0]) == 'effects'][0].append(S('hide', Sym('yes')))
	return doc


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


def efd25_sym(S: Any, Sym: Any) -> Any:
	name = 'XREFD25-S251005'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	nf = S('fill', S('type', Sym('none')))
	g = S('symbol', name + '_0_1')
	for y in (2.54, 0):  # 一次 N2 (6T)
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54), st, nf))
	for y in (10.16, 7.62, 5.08, -2.54, -5.08, -7.62):  # 二次 N1 (81T、上) と N3 (38T、下)
		g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y), st, nf))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 10.16), S('xy', x, -10.16)), st, nf))
	for y in (2.54, -2.54):  # 一次は 2 本ずつの足 (3, 2 と 4, 5) が部品の中でつながっている
		g.append(S('polyline', S('pts', S('xy', -2.54, 2 * y), S('xy', -2.54, y)), st, nf))
	for x, y in ((-3.3, -1.9), (3.3, 9.4), (3.3, -3.3)):  # 承認図 p4 の巻き始め: N2 は Pin 5, 4、N1 は Pin 6、N3 は Pin 9
		g.append(S('circle', S('center', x, y), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S(
		'symbol', name + '_1_1',
		pin('3', 'N2_END', -7.62, 5.08, 0),
		pin('2', 'N2_END', -7.62, 2.54, 0),
		pin('4', 'N2_START', -7.62, -2.54, 0),
		pin('5', 'N2_START', -7.62, -5.08, 0),
		pin('6', 'N1_START', 7.62, 10.16, 180),
		pin('7', 'N1_END', 7.62, 2.54, 180),
		pin('9', 'N3_START', 7.62, -2.54, 180),
		pin('10', 'N3_END', 7.62, -10.16, 180),
	)
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 12.7), prop(S, Sym, 'Value', name, 0, -12.7), prop(S, Sym, 'Footprint', 'board:XR_XREFD25-S251005', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C52766616', 0, 0, True), prop(S, Sym, 'Description', 'EFD25 5+5pin SMD transformer N2(5,4-2,3) 6T : N1(6-7) 81T 1.0mH + N3(9-10) 38T, PC95 gapped, AC1000V (XR, LCSC C52766616)', 0, 0, True), g, p)


def cmp_sym(S: Any, Sym: Any) -> Any:  # 電源の足を別ユニットにして、帰還の線が電源の線と交わらないようにする
	name = 'TLV3201'
	st = S('stroke', S('width', 0.254), S('type', Sym('default')))
	bg = S('fill', S('type', Sym('background')))

	def pin(num: str, pname: str, typ: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym(typ), Sym('line'), S('at', x, y, ang), S('length', 2.54), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	a = S('symbol', name + '_1_1', S('polyline', S('pts', S('xy', -5.08, 5.08), S('xy', 5.08, 0), S('xy', -5.08, -5.08), S('xy', -5.08, 5.08)), st, bg), pin('3', '+', 'input', -7.62, 2.54, 0), pin('4', '-', 'input', -7.62, -2.54, 0), pin('1', '~', 'output', 7.62, 0, 180))
	b = S('symbol', name + '_2_1', S('rectangle', S('start', -2.54, 5.08), S('end', 2.54, -5.08), st, bg), pin('5', 'V+', 'power_in', 0, 7.62, 270), pin('2', 'V-', 'power_in', 0, -7.62, 90))
	return S('symbol', name, S('pin_names', S('offset', 0.508)), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'U', 0, 7.62), prop(S, Sym, 'Value', name, 0, -7.62), prop(S, Sym, 'Footprint', 'Package_TO_SOT_SMD:SOT-23-5', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C105188', 0, 0, True), prop(S, Sym, 'Description', '40 ns push-pull comparator 2.7-5.5 V SOT-23-5: 1 OUT, 2 V-, 3 IN+, 4 IN-, 5 V+ (TI TLV3201AIDBVR, LCSC C105188)', 0, 0, True), a, b)


def fp_text(S: Any, Sym: Any, kind: str, text: str, x: float, y: float, layer: str, size: float = 0.8) -> Any:
	return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', size, size), S('thickness', 0.12))))


def fp_rect(S: Any, Sym: Any, x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
	return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))


def fp_line(S: Any, Sym: Any, x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
	return S('fp_line', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('layer', layer))


def fp_dot(S: Any, Sym: Any, x: float, y: float) -> Any:
	return S('fp_circle', S('center', x, y), S('end', x + 0.2, y), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS'))


def fp_smd(S: Any, Sym: Any, num: str, x: float, y: float, sx: float, sy: float) -> Any:
	return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', sx, sy), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))


def fp_tht(S: Any, Sym: Any, num: str, x: float, y: float, size: float, drill: float) -> Any:
	return S('pad', num, Sym('thru_hole'), Sym('circle'), S('at', x, y), S('size', size, size), S('drill', drill), S('layers', '*.Cu', '*.Mask'))


def efd25_fp(S: Any, Sym: Any) -> Any:  # 承認図 C52766616.pdf p2: A=32.5 max (足先間), B=26.0 max, D=27.0 max (骨架), E=5.0 (足の間隔), F=1.0 (足幅)。推奨ランドの記載がないので外形から決めた
	f = S(
		'footprint', 'XR_XREFD25-S251005', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'XR XREFD25-S251005 EFD25 5+5pin SMD transformer 32.5x26.0x13.5mm max, no pin 1 and 8 (LCSC C52766616)'),
		fp_text(S, Sym, 'Reference', 'REF**', 0, -2.0, 'F.SilkS'),
		fp_text(S, Sym, 'Value', 'XREFD25-S251005', 0, 2.0, 'F.Fab'),
		S('attr', Sym('smd')),
		fp_rect(S, Sym, -13.5, -13.0, 13.5, 13.0, 'F.Fab', 0.1),
		fp_line(S, Sym, -12.6, -13.0, 12.6, -13.0, 'F.SilkS', 0.12),
		fp_line(S, Sym, -12.6, 13.0, 12.6, 13.0, 'F.SilkS', 0.12),
		fp_dot(S, Sym, -17.0, 10.0),
		fp_rect(S, Sym, -16.75, -13.25, 16.75, 13.25, 'F.CrtYd', 0.05),
	)
	for num, x, y in (('5', -14.75, -10.0), ('4', -14.75, -5.0), ('3', -14.75, 0.0), ('2', -14.75, 5.0), ('6', 14.75, -10.0), ('7', 14.75, -5.0), ('9', 14.75, 5.0), ('10', 14.75, 10.0)):  # 上面視 (承認図 p2 左下の図を反時計回りに 90 度回した向き): 左の列が上から 5, 4, 3, 2, (1 なし)、右の列が上から 6, 7, (8 なし), 9, 10
		f.append(fp_smd(S, Sym, num, x, y, 3.5, 1.8))  # ランドは中心から 13.0-16.5 mm (足先 16.25 max)
	return f


def axial_fp(S: Any, Sym: Any) -> Any:  # XR0510 仕様書: 外径 5.0 max、体長 10.5 max、足 0.65。縦置き (片足を折り返す) で足の間隔 5.0
	return S(
		'footprint', 'L_Axial_XR0510_P5.00mm_Vertical', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'XR XRAL0510 axial inductor D5.0 L10.5 mounted upright on pad 1, lead folded down to pad 2, pitch 5.0 mm'),
		fp_text(S, Sym, 'Reference', 'REF**', 0, -3.3, 'F.SilkS'),
		fp_text(S, Sym, 'Value', 'XRAL0510', 0, 3.3, 'F.Fab'),
		S('attr', Sym('through_hole')),
		S('fp_circle', S('center', 0, 0), S('end', 2.5, 0), S('stroke', S('width', 0.1), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'F.Fab')),
		S('fp_circle', S('center', 0, 0), S('end', 2.6, 0), S('stroke', S('width', 0.12), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'F.SilkS')),
		fp_line(S, Sym, 2.6, 0, 4.0, 0, 'F.SilkS', 0.12),
		fp_rect(S, Sym, -2.75, -2.75, 6.0, 2.75, 'F.CrtYd', 0.05),
		fp_tht(S, Sym, '1', 0, 0, 1.8, 0.9),
		fp_tht(S, Sym, '2', 5.0, 0, 1.8, 0.9),
	)


def xl6008_fp(S: Any, Sym: Any) -> Any:  # EasyEDA/LCSC C73012 公式 TO-252-5_L6.6-W5.8-P1.27-TL 寸法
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
		efd25_sym(S, Sym),
		cmp_sym(S, Sym),
		ic_sym(S, Sym, 'TPS28225', 'U', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', '4.5-8.8 V synchronous half-bridge N-MOSFET driver, 14 ns adaptive dead time, internal bootstrap diode, EN/PG low = both gates off (LCSC C52897)', [('6', 'VDD', 'power_in', 0), ('3', 'PWM', 'input', 3), ('7', 'EN/PG', 'bidirectional', 6), ('4', 'GND', 'power_in', 9)], [('1', 'UGATE', 'output', 0), ('2', 'BOOT', 'passive', 3), ('8', 'PHASE', 'passive', 6), ('5', 'LGATE', 'output', 9)], w=4, ds='https://jlcpcb.com/partdetail/C52897'),
		ic_sym(S, Sym, 'LMR16006X', 'U', 'Package_TO_SOT_SMD:TSOT-23-6', '4-60 V 0.6 A 700 kHz buck converter, FB 0.765 V, SHDN open = on (LCSC C87080)', [('5', 'VIN', 'power_in', 0), ('4', 'SHDN', 'input', 2), ('2', 'GND', 'power_in', 4)], [('1', 'CB', 'passive', 0), ('6', 'SW', 'output', 2), ('3', 'FB', 'input', 4)], w=4, ds='https://jlcpcb.com/partdetail/C87080'),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'XL6008E1', 'U', 'board:TO-252-5_XL6008E1', '3.6-32V 400kHz 3A integrated-switch boost converter, Pin6 tab = SW (LCSC C73012)', [('4', 'VIN', 'power_in', 0), ('2', 'EN', 'input', 2), ('1', 'GND', 'power_in', 4)], [('3', 'SW', 'output', 0), ('6', 'TAB_SW', 'passive', 2), ('5', 'FB', 'input', 4)], w=5, ds='https://jlcpcb.com/partdetail/C73012'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	for fp in (efd25_fp(S, Sym), axial_fp(S, Sym), xl6008_fp(S, Sym), m3_pad_fp(S, Sym)):
		with open(os.path.join(pretty, fp[1] + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
			fh.write(dump(fp) + '\n')
	with open(os.path.join(out, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.kicad_sym")(options "")(descr "plasmatoy board08 symbols"))\n)\n')
	with open(os.path.join(out, 'fp-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.pretty")(options "")(descr "plasmatoy board08 footprints"))\n)\n')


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
	s = schlib.Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy board08 P: HUSB238 PD + XL6008E1 昇圧 (18点)', (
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
	s.nc(u1['6'], u1['7'], u1['8'])
	w(u1['9'], (47, u1['9'][1]), (47, 36))
	w(u1['11'], (47, u1['11'][1]), (47, 36))
	s.gnd((47, 36))

	sw1 = s.sym('Switch:SW_SPDT', 'SW1', 'POWER', pin=('1', (51, u1['10'][1])), fp='Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02', rp=(0, -2.6), vp=(0, 2.6))
	w(u1['10'], sw1['1'])
	s.nc(sw1['3'])

	r1 = vert(s, 'Device:R', 'R1', '47k', (56, 16), f_r)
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
	w((82, u2['4'][1]), (82, u2['2'][1]), u2['2'])
	w(u2['1'], (86, u2['1'][1]), (86, 38))
	s.gnd((86, 38))

	l1 = horiz(s, 'Device:L', 'L1', '33u 3A', (86, bus), f_l)
	d3 = s.sym('Device:D_Schottky', 'D3', 'SS54', rot=180, pin=('2', (104, bus)), fp='Diode_SMD:D_SMA', rp=(0, -1.6), vp=(0, 1.6))
	sw_x = 104
	w(l1['2'], (sw_x, bus), d3['2'])
	w(u2['3'], (sw_x, u2['3'][1]), (sw_x, bus))
	w(u2['6'], (sw_x, u2['6'][1]), (sw_x, u2['3'][1]))
	s.label('SW', (98, bus))

	w(d3['1'], (126, bus))
	s.label('V+', (112, bus))
	c9 = vert(s, 'Device:C', 'C9', '22u 35V', (114, 16), f_c12)
	w((114, bus), c9['1'])
	s.gnd(c9['2'])
	r6 = vert(s, 'Device:R', 'R6', '68k', (120, 22), f_r)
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
	s.text('XL6008E1 昇圧 (400kHz・3A NMOS・補償内蔵)\n68k/4.7k -> 19.34V (20V入力時は自動素通し)', (88, 42), 1.3)
	s.shift(2, 6)
	return s


def control(schlib: Any) -> Any:
	f_s5 = 'Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical'
	f_s6 = 'Connector_PinSocket_2.54mm:PinSocket_2x03_P2.54mm_Vertical'
	f_h2 = 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
	s = schlib.Sheet('C_control', 'control.kicad_sch', 'A4', 'plasmatoy board08 C: 分配基板 (V+ジャンパ + J202)', (
		'P から受けた V+/GND を 3 枚の共振基板へ分配 (V+ ジャンパ J210/J220/J230)',
		'J202 (OUT1-3 / IN1-3) は board07 と同じ配線。board08 の共振基板は IN, OUT 未使用',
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
		s.text('共振基板 %d へ' % n, (67, y), 1.4)

	j2 = s.sym('Connector_Generic:Conn_02x03_Odd_Even', 'J2', 'OUT / IN (F)', pin=('1', (86, 28)), fp=f_s6, rp=(1.5, -2.0), vp=(1.5, 2.2))
	for n in (1, 2, 3):
		p_out, p_in = j2[str(2 * n - 1)], j2[str(2 * n)]
		w(p_out, (p_out[0] - 4, p_out[1]))
		s.label('OUT%d' % n, (p_out[0] - 4, p_out[1]))
		w(p_in, (p_in[0] + 4, p_in[1]))
		s.label('IN%d' % n, (p_in[0] + 4, p_in[1]))

	s.text('J202 (board07 と同じ配線):\nboard08 の共振基板は IN, OUT を\n使わないので無結線のままにする', (8, 36), 1.25)
	s.shift(4, 4)
	return s


def resonant(schlib: Any) -> Any:
	f_r = 'Resistor_SMD:R_0603_1608Metric'
	f_r08 = 'Resistor_SMD:R_0805_2012Metric'
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c08 = 'Capacitor_SMD:C_0805_2012Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_sot = 'Package_TO_SOT_SMD:SOT-23'
	f_sot5 = 'Package_TO_SOT_SMD:SOT-23-5'
	f_q = 'Package_SON:VSON-8_3.3x3.3mm_P0.65mm_NexFET'
	f_t = 'board:XR_XREFD25-S251005'
	f_lh = 'board:L_Axial_XR0510_P5.00mm_Vertical'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	f_hv = 'board:ScrewTerminal_M3_Pad6.0'
	v_t = 'XREFD25-S251005'
	s = schlib.Sheet('resonant', 'resonant.kicad_sch', 'A3', 'plasmatoy board08 1/2/3: 昇圧トランス 1 個の自励共振 (69点/枚)', (
		'T1 (EFD25) 1 個で昇圧し、L3-L13 (470 uH x 11 直列) で管の容量と共振させる',
		'U3 が二次の電流 (R5) の向きで Q1, Q2 を切り替える。C5+C6 200nF が一次と直列',
		'U4 (過電圧) と U5 (過電流) が EN を下げて上下の FET を切る。設計の正は design/resonance80.py'))
	w = s.wire
	vy, ga, eny, pwy, v5, gb, gr = 14, 46, 50, 52, 56, 100, 90

	j1 = s.sym('Connector_Generic:Conn_01x05', 'J1', 'V+,-,GND,-,V+', at=(14, 30), mirror='y', fp=f_h5, rp=(-1, -3.8), vp=(1, 3.8))
	for pin in ('1', '5'):
		w(j1[pin], (22, j1[pin][1]))
	s.nc(j1['2'], j1['4'])  # board07 の同期入出力 IN, OUT は使わない
	w((67, vy), (22, vy), (22, 70), (22, 82), (23, 82))  # V+ は上の母線から Q1 へ、左の縦線で 5 V 降圧電源へ
	w(j1['3'], (19, 30), (19, 70), (19, gb), (110, gb), (110, gr), (150, gr))  # 右下は表題欄があるので GND の母線を上げる
	w((19, ga), (94, ga))
	s.label('VP', (24, vy))
	s.pwr('PWR_FLAG', (30, vy))
	s.label('GND', (26, gb))
	s.pwr('PWR_FLAG', (30, gb))
	for ref, x in (('C1', 27), ('C2', 33)):  # CIN
		c = vert(s, 'Device:C', ref, '4.7u 50V', (x, 17), f_c12)
		w((x, vy), c['1'])
		w(c['2'], (x, ga))

	u1 = s.sym('board:TPS28225', 'U1', 'TPS28225', at=(48, 30.5), fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', rp=(0, -6.1), vp=(0, 6.1))
	w(u1['6'], (39, 26), (39, v5), (147, v5))
	c4 = vert(s, 'Device:C', 'C4', '1u 50V', (37, 28), f_c08)
	w((39, 26), (37, 26), c4['1'])
	w(c4['2'], (37, ga))
	w(u1['4'], (43, ga))
	r1 = horiz(s, 'Device:R', 'R1', '4.7R', (55, 26), f_r, rp=(0, -2.3), vp=(0, -1.2))
	w(u1['1'], r1['1'])
	q1 = s.sym('Transistor_FET:CSD17577Q3A', 'Q1', 'CSD17578Q3A', pin=('4', (64, 26)), fp=f_q, rp=(4.6, -0.6), vp=(5.6, 0.8))
	w(r1['2'], q1['4'])
	c3 = horiz(s, 'Device:C', 'C3', '100n', (55, 29), f_c, rp=(0, 1.2), vp=(0, 2.3))
	w(u1['2'], c3['1'])
	w(c3['2'], (59, 29), (59, 32))
	r2 = horiz(s, 'Device:R', 'R2', '4.7R', (55, 35), f_r, rp=(0, 1.2), vp=(0, 2.3))
	w(u1['5'], r2['1'])
	q2 = s.sym('Transistor_FET:CSD17577Q3A', 'Q2', 'CSD17578Q3A', pin=('4', (64, 36)), fp=f_q, rp=(4.6, -0.6), vp=(5.6, 0.8))
	w(r2['2'], (62, 35), (62, 36), q2['4'])
	w(q1['5'], (67, vy))
	w(q1['1'], q2['5'])
	w(q2['1'], (67, ga))
	l1 = horiz(s, 'Device:L', 'L1', '1.5u 9.5A', (72, 32), 'Inductor_SMD:L_Changjiang_FXL0630')
	w(u1['8'], (67, 32), l1['1'])
	s.label('SW', (68, 32))
	s.label('GP', (59, 26))
	s.label('GN', (59, 35))

	t1 = s.sym('board:' + v_t, 'T1', v_t, at=(84, 34), fp=f_t, rp=(0, -6.0), vp=(0, 6.2))
	w(l1['2'], t1['3'])
	w((79, 32), (79, 33), t1['2'])
	s.label('SL', (76, 32))
	w(t1['4'], (79, 35), (79, 39), (71, 39))
	w(t1['5'], (79, 36))
	s.label('X', (74, 39))
	for ref, x in (('C5', 77), ('C6', 71)):  # 直列共振コンデンサ
		c = vert(s, 'Device:C', ref, '100n C0G', (x, 40), f_c12)
		w((x, 39), c['1'])
		w(c['2'], (x, ga))
	w(t1['7'], (88, 33), (88, 35), t1['9'])  # N1 の巻き終わりと N3 の巻き始めをつないで 119T の二次にする
	s.label('MID', (88, 34))

	w(t1['10'], (112, 38), (112, 65), (113, 65))
	s.label('T0', (100, 38))
	r5 = vert(s, 'Device:R', 'R5', '3.3R', (89, 40), f_r08)
	w((89, 38), r5['1'])
	w(r5['2'], (89, ga))
	d2 = s.sym('Diode:BAV99', 'D2', 'BAV99', rot=180, pin=('3', (94, 38)), fp=f_sot, rp=(0, 1.4), vp=(0, 2.6))
	w(d2['2'], (91, 44), (97, 44), d2['1'])
	w((94, 44), (94, ga))

	w(t1['6'], (89, 30), (89, 22), (92, 22))
	s.label('H0', (90, 22))
	x = 92
	for i in range(11):  # 高圧インダクタ 11 個直列。途中の節は N1-N10
		l = horiz(s, 'Device:L', 'L%d' % (i + 3), '470u', (x, 22), f_lh)
		if i:
			w((x - 1, 22), l['1'])
			s.label('N%d' % i, (x - 1, 22))
		x += 4
	j2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(150, 22), fp=f_hv, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
	w((x - 1, 22), j2['1'])
	s.label('HV', (x, 22))
	prev = (140.0, 22.0)
	for ref, y in (('C14', 24), ('C15', 28), ('C16', 32)):  # 22 pF 2 kV を 3 個直列 (7.3 pF)
		c = vert(s, 'Device:C', ref, '22p 2kV', (140, y), f_c12)
		w(prev, c['1'])
		prev = c['2']
	s.label('HC1', (140, 27.5))
	s.label('HC2', (140, 31.5))
	j3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(152, 30), fp=f_hv, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
	w(j3['1'], (150, gr))

	horiz(s, 'Device:C', 'C23', '4.7u 50V', (19, 70), f_c12, rp=(-3.4, -0.7), vp=(-4.6, 0.7))  # 降圧 IC の入力コンデンサ (VIN の足の脇に置く)。GND 側が 1 番
	u2 = s.sym('board:LMR16006X', 'U2', 'LMR16006X', at=(28, 84), fp='Package_TO_SOT_SMD:TSOT-23-6', rp=(0, -3.6), vp=(0, 3.6))
	s.nc(u2['4'])  # SHDN は内部で引き上げられているので開放で動作
	w(u2['2'], (23, gb))
	c7 = horiz(s, 'Device:C', 'C7', '100n', (35, 82), f_c)
	w(u2['1'], c7['1'])
	w(c7['2'], (39, 82), (39, 84))
	l2 = horiz(s, 'Device:L', 'L2', '22u 0.9A', (44, 84), 'Inductor_SMD:L_Sunlord_SWPA4030S')
	w(u2['6'], l2['1'])
	d1 = dio(schlib, s, 'Device:D_Schottky', 'D1', 'B5819W', (41, 86), f_sod)
	w((41, 84), d1['1'])
	w(d1['2'], (41, gb))
	w(l2['2'], (55, 84), (55, v5))
	s.label('V5', (84, v5))
	s.pwr('PWR_FLAG', (55, 70), rot=90)
	r3 = vert(s, 'Device:R', 'R3', '56k', (49, 86), f_r)
	w((49, 84), r3['1'])
	r4 = vert(s, 'Device:R', 'R4', '10k', (49, 91), f_r)
	w(r3['2'], r4['1'])
	w(r4['2'], (49, gb))
	w(u2['3'], (34, 86), (34, 90), (49, 90))
	c8 = vert(s, 'Device:C', 'C8', '10u 25V', (52, 86), f_c08)
	w((52, 84), c8['1'])
	w(c8['2'], (52, gb))
	for ref, cref, x in (('U3', 'C12', 59.5), ('U4', 'C19', 67), ('U5', 'C22', 74.5)):  # 比較器の電源の足と、その脇に置く 100 nF
		ub = s.sym('board:TLV3201', ref, 'TLV3201', at=(x, 62), unit=2, fp=f_sot5, rp=(-2.0, -2.6), vp=(-2.3, 6))
		w((x, v5), ub['5'])
		w(ub['2'], (x, gb))
		c = vert(s, 'Device:C', cref, '100n', (x + 4, 60.5), f_c, rp=(-1.5, -0.55), vp=(-1.5, 0.55))
		w((x + 4, v5), c['1'])
		w(c['2'], (x + 4, gb))

	u3 = s.sym('board:TLV3201', 'U3', 'TLV3201', at=(84, 70), mirror='y', fp=f_sot5, rp=(0, -2.6), vp=(0, 2.6))
	w(u1['3'], (41, 29), (41, pwy), (80, pwy), (80, 65), (80, 70), u3['1'])
	s.label('PWM', (62, pwy))
	r8 = vert(s, 'Device:R', 'R8', '1.5M', (90, 66), f_r)
	w((80, 65), (90, 65), r8['1'])
	r7 = horiz(s, 'Device:R', 'R7', '1k', (93, 69), f_r)
	w(u3['3'], r7['1'])
	c9 = vert(s, 'Device:C', 'C9', '330p C0G', (98, 65), f_c)
	w((98, 38), c9['1'])
	w(c9['2'], (98, 69))
	r6 = horiz(s, 'Device:R', 'R6', '4.7k', (100, 69), f_r)
	w(r7['2'], r6['1'])
	r10 = vert(s, 'Device:R', 'R10', '10k', (105, 57), f_r)
	w((105, v5), r10['1'])
	r11 = vert(s, 'Device:R', 'R11', '10k', (105, 71), f_r)
	w(r10['2'], r11['1'])
	w(r11['2'], (105, gb))
	c11 = vert(s, 'Device:C', 'C11', '10n', (109, 71), f_c)
	w(r6['2'], (105, 69), (109, 69), c11['1'])
	w(c11['2'], (109, gb))
	s.label('VM', (106, 69))
	r9 = vert(s, 'Device:R', 'R9', '100k', (90, 72), f_r)
	w(u3['4'], (90, 71), r9['1'])
	w((80, 70), (80, 75), (90, 75))
	c10 = vert(s, 'Device:C', 'C10', '330p C0G', (95, 73), f_c)
	w((90, 71), (95, 71), c10['1'])
	w(c10['2'], (95, gb))

	r16 = horiz(s, 'Device:R', 'R16', '4.7k', (113, 65), f_r)
	u5 = s.sym('board:TLV3201', 'U5', 'TLV3201', at=(124, 66), mirror='x', fp=f_sot5, rp=(0, -2.6), vp=(0, 2.6))
	w(r16['2'], u5['4'])
	c20 = vert(s, 'Device:C', 'C20', '150p C0G', (117, 68), f_c, rp=(-1.9, -0.55), vp=(-2.7, 0.55))
	w((117, 65), c20['1'])
	w(c20['2'], (117, gr))
	w(u5['3'], (119, 67), (119, 74), (125, 74))
	r18 = vert(s, 'Device:R', 'R18', '22k', (119, 75), f_r)
	w((119, 74), r18['1'])
	w(r18['2'], (119, gr))
	c21 = vert(s, 'Device:C', 'C21', '10n', (123, 75), f_c)
	w((123, 74), c21['1'])
	w(c21['2'], (123, gr))
	r17 = horiz(s, 'Device:R', 'R17', '390k', (125, 74), f_r)
	w((130, v5), (130, 74))
	r14 = horiz(s, 'Device:R', 'R14', '33k', (131, 74), f_r)
	w(r17['2'], r14['1'])

	d3 = s.sym('Diode:BAT54A', 'D3', 'BAT54A', rot=180, pin=('3', (130, eny)), fp=f_sot, rp=(0, 1.4), vp=(0, 2.6))
	w(u1['7'], (42, 32), (42, eny), (130, eny))
	s.label('EN', (62, eny))
	w(d3['2'], u5['1'])
	u4 = s.sym('board:TLV3201', 'U4', 'TLV3201', at=(136, 66), rot=180, fp=f_sot5, rp=(0, -2.6), vp=(0, 2.6))
	w(d3['1'], u4['1'])
	r12 = vert(s, 'Device:R', 'R12', '10k', (123, 53), f_r)
	w((123, eny), r12['1'])
	c13 = vert(s, 'Device:C', 'C13', '330p C0G', (45, 47), f_c)
	w((45, ga), c13['1'])

	w(prev, (140, 38), (146, 38))
	w((145, 38), (145, 61), (145, 65), u4['4'])
	s.label('HS', (141, 38))
	s.sym('Diode:BAT54S', 'D4', 'BAT54S', at=(147, 61), rot=270, mirror='x', fp=f_sot, rp=(2.4, -0.6), vp=(2.8, 0.6))  # 反転と回転を重ねると schlib の足の座標が KiCad と合わないので、足の位置を直接書く: 共通 (145, 61)、K (147, 58)、A (147, 64)
	w((147, 58), (147, v5))
	w((147, 64), (147, gr))
	c17 = vert(s, 'Device:C', 'C17', '22n C0G', (145, 67), f_c12)
	w((145, 65), c17['1'])
	w(c17['2'], (145, gr))
	r13 = horiz(s, 'Device:R', 'R13', '22k', (146, 38), f_r)
	w(r13['2'], (150, 38))
	r15 = vert(s, 'Device:R', 'R15', '22k', (140, 75), f_r)
	w(u4['3'], (140, 67), r15['1'])
	w(r15['2'], (140, gr))
	w(r14['2'], (140, 74))
	c18 = vert(s, 'Device:C', 'C18', '10n', (137, 75), f_c)
	w((137, 74), c18['1'])
	w(c18['2'], (137, gr))

	s.text('ハーフブリッジ: U1 が Q1, Q2 (30 V 7 mΩ) を 14 ns の休止時間つきで駆動\nEN が低い間は上下とも切る (ブートストラップのダイオードは U1 に内蔵)', (40, 8), 1.3)
	s.text('T1: 一次 6T (Pin 2, 3 - 4, 5)、二次 N1 81T + N3 38T = 119T\nPin 6 (最内層) を高圧側、Pin 10 を接地側にする\n二次は点灯中 約 190 Vrms、磁束密度 0.04 T', (70, 6), 1.3)
	s.text('L3-L13: XRAL0510-471K (470 uH、Q 45 以上) x 11 直列 = 5.17 mH。基板では縦置き\n1 個あたり点灯中 約 160 V (尖頭値)、消灯時 約 440 V。HV は点灯中 約 1.8 kV、消灯時 最大 約 4.8 kV (尖頭値)', (92, 12), 1.3)
	s.text('R5 3.3 Ω が共振電流を電圧にする。D2 は消灯時の検出電圧を ±0.7 V で止める', (114, 26), 1.25)
	s.text('C14-C16 と C17 22 nF の分圧 (1/3000) で高圧を検出。R13 は分圧点の放電\nJ3 は外側電極の戻り', (114, 41), 1.25)
	s.text('5 V 電源: LMR16006X (700 kHz)\n56k / 10k で 5.05 V、負荷 約 10 mA', (22, 76), 1.25)
	s.text('自励 (U3): R5 の電圧を C9, R6 で位相を進めて比較器へ\nR8 がヒステリシス (約 19 mV)、R9, C10 は起動時の自走', (114, 29), 1.25)
	s.text('過電流 (U5): 共振電流の尖頭 約 0.155 A で EN を引き下げる\nR17 / R18 = 0.267 V。R16, C20 は消灯時の高い周波数を鈍らせる', (114, 33), 1.25)
	s.text('過電圧 (U4): HV の尖頭 約 3.4 kV で EN を引き下げる\nR14 / R15 = 2.0 V。D4 は分圧点を 0-5 V に固定', (114, 37), 1.25)
	s.text('R12, C13: EN が戻るまで約 1.3 us (駆動を 1 回休む)', (60, 48.6), 1.2)
	s.shift(6, 6)
	return s


def root(schlib: Any, sheets: list[tuple[str, str, str]]) -> Any:
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board08 全体図 (昇圧トランス 1 個/枚・230点)', (
		'100x100 mm 以内のフォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P: XL6008E1+HUSB238+SW (18点) / C: 分配+J202 (8点) / R1-3: 共振 (69点x3)',
		'検証: board08/design/power80.py, resonance80.py'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('最小給電回路 P (18点)\n\nUSB-C (右端)\nHUSB238 最大20V交渉\nSW101 + AO3401A x2\nXL6008E1 19.34V昇圧\n20V時 SS54 自動素通し', (13, 28.5), 1.25)
	s.text('分配基板 C\n(8 点構成)\n\nV+ / GND 3 系統分配\nV+ ジャンパ x3\nJ202 (board08 では未使用)', (45, 28), 1.3)
	for i, y in enumerate((14, 30.5, 47)):
		s.text('自励共振 %d (69点)\nXREFD25 x1 + 470uH x11\nハーフブリッジ 370 kHz\n電流帰還 + 過電圧・過電流制限' % (i + 1), (79, y + 3.5), 1.2)
		s.line((64, y + 5), (78, y + 5))
		s.text('J2%d1 - J%d01\nV+, -, GND, -, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.15)
		s.line((100, y + 5), (104, y + 5))
		s.text('HV %d' % (i + 1), (101, y + 7), 1.2)
	s.line((32, 34), (44, 34))
	s.text('J102 - J201\nV+, -, GND, -, V+', (32.5, 36.5), 1.2)
	s.line((6, 34), (12, 34))
	s.text('USB-C', (6, 33), 1.4)
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P\n※ 共振基板は両面実装 (表面: T1、高圧インダクタ 11 個、高圧コンデンサ / 裏面: 駆動・制御)', (12, 66), 1.4)
	return s


if __name__ == '__main__':
	main()
