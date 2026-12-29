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
	schlib.NS = uuid.UUID('7a2b3c63-8e1f-4d66-ae6d-20261229bb08')
	schlib.DATE, schlib.REV = '2026-12-29', '8.0'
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
	print('generated board08 v8.0 schematics and libraries in', out)


def lcsc_map() -> dict[str, str]:  # 給電・分配は board07 と同じ品番、共振部は 2026-12-29 に在庫確認済みの指定品番
	return {
		'1.5k': 'C22843',
		'4.7k': 'C23162',
		'47k': 'C25819',
		'68k': 'C23231',
		'22p 3kV': 'C2915723',
		'10n C0G': 'C326648',
		'33n C0G': 'C2443230',
		'100n C0G': 'C170182',
		'100n': 'C14663',
		'1u 50V': 'C28323',
		'4.7u 50V': 'C513768',
		'22u 35V': 'C342620',
		'AO3400A': 'C20917',
		'AO3401A': 'C15127',
		'SS34': 'C8678',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'BZT52C3V3': 'C173413',
		'33u 3A': 'C3002653',
		'HUSB238': 'C7471904',
		'XL6008E1': 'C73012',
		'XRER14.5-S251017': 'C52766630',
		'PE-68386NLT': 'C581397',
		'USB-C': 'C165948',
		'POWER': 'C431540',
		'2A hold 30V': 'C960026',
		'V+,-,GND,-,V+': 'C492404',
		'V+,-,GND,-,V+ (F)': 'C50950',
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


def er145_sym(S: Any, Sym: Any) -> Any:
	name = 'XRER14.5-S251017'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (5.08, 2.54, 0, -2.54):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 5.08), S('xy', x, -5.08)), st, S('fill', S('type', Sym('none')))))
	for x, y in ((-3.3, 3.81), (3.3, -3.81)):  # 承認図 p4 の巻き始め: N2 は Pin 10、N1 は Pin 5
		g.append(S('circle', S('center', x, y), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, typ: str, x: float, y: float, ang: int, length: float) -> Any:
		return S('pin', Sym(typ), Sym('line'), S('at', x, y, ang), S('length', length), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S(
		'symbol', name + '_1_1',
		pin('10', 'N2_START', 'passive', -7.62, 5.08, 0, 5.08),
		pin('6', 'N2_END', 'passive', -7.62, -5.08, 0, 5.08),
		pin('1', 'N1_END', 'passive', 7.62, 5.08, 180, 5.08),
		pin('5', 'N1_START', 'passive', 7.62, -5.08, 180, 5.08),
		pin('8', 'NC', 'no_connect', 0, -10.16, 90, 2.54),  # 巻線につながらない固定用の足 (骨架は 2, 3, 4, 7, 9 番の足なし)
	)
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 7.62), prop(S, Sym, 'Value', name, 0, -12.7), prop(S, Sym, 'Footprint', 'board:XR_XRER14.5-S251017', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C52766630', 0, 0, True), prop(S, Sym, 'Description', 'ER14.5 5+5pin SMD transformer N2(10-6) 8.8uH 130mOhm : N1(5-1) 3.0mH 9Ohm, ratio 1:20, AC1000V (XR, LCSC C52766630)', 0, 0, True), g, p)


def pe68386_sym(S: Any, Sym: Any) -> Any:
	name = 'PE-68386NL'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (2.54, 0.847, -0.847):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.5, y - 0.847), S('end', -2.54, y - 1.693), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 1.693), S('mid', 1.5, y - 0.847), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 2.54), S('xy', x, -2.54)), st, S('fill', S('type', Sym('none')))))
	for x in (-3.3, 3.3):  # ドットは Pin 1 と Pin 4 側と仮定 (データシート p2 の図は端子番号が読み取れない)
		g.append(S('circle', S('center', x, 1.9), S('radius', 0.28), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S('symbol', name + '_1_1', pin('1', 'N1_DOT', -7.62, 2.54, 0), pin('2', 'N1_END', -7.62, -2.54, 0), pin('4', 'N2_DOT', 7.62, 2.54, 180), pin('3', 'N2_END', 7.62, -2.54, 180))
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 5.08), prop(S, Sym, 'Value', name, 0, -5.08), prop(S, Sym, 'Footprint', 'board:Pulse_PE-68386NL', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C581397', 0, 0, True), prop(S, Sym, 'Description', '1:1 SMT gate drive transformer 785uH min, 0.6Ohm, 1500Vdc functional insulation (Pulse PE-68386NLT, LCSC C581397)', 0, 0, True), g, p)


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


def er145_fp(S: Any, Sym: Any) -> Any:  # 承認図 C52766630.pdf p3: A=15.5 max, B=16.6 max (足先間), D=10.0 (Pin 1-5 間), E=0.8 (足幅)。推奨ランドの記載がないので外形から決めた
	f = S(
		'footprint', 'XR_XRER14.5-S251017', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'XR XRER14.5-S251017 ER14.5 5+5pin SMD transformer 15.5x16.6x7.5mm max, pins 1 5 6 8 10 only (LCSC C52766630)'),
		fp_text(S, Sym, 'Reference', 'REF**', 0, -2.0, 'F.SilkS'),
		fp_text(S, Sym, 'Value', 'XRER14.5-S251017', 0, 2.0, 'F.Fab'),
		S('attr', Sym('smd')),
		fp_rect(S, Sym, -7.75, -6.2, 7.75, 6.2, 'F.Fab', 0.1),
		fp_line(S, Sym, -7.75, -5.6, -7.75, 5.6, 'F.SilkS', 0.12),
		fp_line(S, Sym, 7.75, -5.6, 7.75, 5.6, 'F.SilkS', 0.12),
		fp_dot(S, Sym, -6.6, 7.4),
		fp_rect(S, Sym, -7.85, -8.95, 7.85, 8.95, 'F.CrtYd', 0.05),
	)
	for num, x, y in (('1', -5.0, 7.4), ('5', 5.0, 7.4), ('6', 5.0, -7.4), ('8', 0.0, -7.4), ('10', -5.0, -7.4)):  # 上面視 (承認図 p3 右下の図): 手前の列が Pin 1 (左)・Pin 5 (右)、奥の列が Pin 10 (左)・Pin 8 (中央、固定用)・Pin 6 (右)
		f.append(fp_smd(S, Sym, num, x, y, 1.5, 2.6))
	return f


def pe68386_fp(S: Any, Sym: Any) -> Any:  # Pulse SPM2007_61 p2 SUGGESTED PAD LAYOUT: 列間 0.265 in、ピッチ 0.200 in、ランド 0.045 x 0.080 in
	f = S(  # 二次の GND 側に入るので一次・二次間に高圧はかからない (銅箔禁止帯は設けない)
		'footprint', 'Pulse_PE-68386NL', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'Pulse PE-68386NL SMT gate drive transformer 8.64x6.73x2.5mm max, 1500Vdc functional insulation (LCSC C581397)'),
		fp_text(S, Sym, 'Reference', 'REF**', 0, -4.4, 'F.SilkS'),
		fp_text(S, Sym, 'Value', 'PE-68386NL', 0, 4.4, 'F.Fab'),
		S('attr', Sym('smd')),
		fp_rect(S, Sym, -4.32, -3.365, 4.32, 3.365, 'F.Fab', 0.1),
		fp_line(S, Sym, -2.6, -3.45, 2.6, -3.45, 'F.SilkS', 0.12),
		fp_line(S, Sym, -2.6, 3.45, 2.6, 3.45, 'F.SilkS', 0.12),
		fp_dot(S, Sym, -4.3, -3.9),
		fp_rect(S, Sym, -4.57, -3.81, 4.57, 3.81, 'F.CrtYd', 0.05),
		fp_smd(S, Sym, '1', -3.365, -2.54, 1.14, 2.03),
		fp_smd(S, Sym, '2', -3.365, 2.54, 1.14, 2.03),
		fp_smd(S, Sym, '3', 3.365, 2.54, 1.14, 2.03),
		fp_smd(S, Sym, '4', 3.365, -2.54, 1.14, 2.03),
	)
	return f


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
		er145_sym(S, Sym),
		pe68386_sym(S, Sym),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'XL6008E1', 'U', 'board:TO-252-5_XL6008E1', '3.6-32V 400kHz 3A integrated-switch boost converter, Pin6 tab = SW (LCSC C73012)', [('4', 'VIN', 'power_in', 0), ('2', 'EN', 'input', 2), ('1', 'GND', 'power_in', 4)], [('3', 'SW', 'output', 0), ('6', 'TAB_SW', 'passive', 2), ('5', 'FB', 'input', 4)], w=5, ds='https://jlcpcb.com/partdetail/C73012'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	for fp in (er145_fp(S, Sym), pe68386_fp(S, Sym), xl6008_fp(S, Sym), m3_pad_fp(S, Sym)):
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
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_c18 = 'Capacitor_SMD:C_1808_4520Metric'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_sot = 'Package_TO_SOT_SMD:SOT-23'
	f_t = 'board:XR_XRER14.5-S251017'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	f_hv = 'board:ScrewTerminal_M3_Pad6.0'
	v_t = 'XRER14.5-S251017'
	s = schlib.Sheet('resonant', 'resonant.kicad_sch', 'A3', 'plasmatoy board08 1/2/3: XRER14.5 x5 自励共振 (31点/枚)', (
		'T1, T2 で昇圧 (一次も二次も並列)、T3, T4, T6 の二次を直列にして高圧側の共振インダクタにする',
		'C3+C4+C11 143nF (C0G) が一次と直列、X は D3, D4 で電源レールへクランプ。主 FET は 2 個並列',
		'T5 は二次の GND 側の電流を拾ってゲートへ帰還 (設計の正は design/resonance80.py)'))
	w = s.wire
	vy = 14
	gy = 74

	j1 = s.sym('Connector_Generic:Conn_01x05', 'J1', 'V+,-,GND,-,V+', at=(14, 30), mirror='y', fp=f_h5, rp=(-1, -3.8), vp=(1, 3.8))
	for pin in ('1', '5'):
		w(j1[pin], (22, j1[pin][1]))
	s.nc(j1['2'], j1['4'])  # board07 の同期入出力 IN, OUT は使わない
	s.label('VP', (24, vy))
	s.pwr('PWR_FLAG', (26, vy))
	s.label('GND', (23, gy))
	s.pwr('PWR_FLAG', (21, gy))

	for ref, x in (('C9', 27), ('C10', 33)):  # CIN1, CIN2
		c = vert(s, 'Device:C', ref, '4.7u 50V', (x, 17), f_c12)
		w((x, vy), c['1'])
		w(c['2'], (x, gy))

	bx = 46
	gn_y = 22
	vg_y = 29
	gp_y = 36
	r1 = vert(s, 'Device:R', 'R1', '4.7k', (bx, 16), f_r)
	w((bx, vy), r1['1'])
	q3 = s.sym('Transistor_FET:2N7002', 'Q3', 'AO3400A', pin=('3', (bx, gn_y + 1)), fp=f_sot, rp=(3.6, -0.6), vp=(4.1, 0.8))  # ドレインとゲートを結んだバイアス基準
	w(r1['2'], (bx, gn_y), q3['3'])
	w(q3['1'], (bx - 3, q3['1'][1]), (bx - 3, gn_y), (bx, gn_y))
	q4 = s.sym('Transistor_FET:AO3401A', 'Q4', 'AO3401A', mirror='x', pin=('2', (bx, vg_y + 2)), fp=f_sot, rp=(3.6, -0.6), vp=(4.1, 0.8))
	w(q3['2'], (bx, vg_y), q4['2'])
	w(q4['3'], (bx, gp_y))
	w(q4['1'], (bx - 3, q4['1'][1]), (bx - 3, gp_y), (bx, gp_y))
	r2 = vert(s, 'Device:R', 'R2', '4.7k', (bx, gp_y + 2), f_r)
	w((bx, gp_y), r2['1'])
	w(r2['2'], (bx, gy))
	c1 = vert(s, 'Device:C', 'C1', '100n', (bx - 8, gn_y + 2), f_c)
	w((bx - 3, gn_y), (bx - 8, gn_y), c1['1'])
	w(c1['2'], (bx - 8, vg_y), (bx, vg_y))
	c2 = vert(s, 'Device:C', 'C2', '100n', (bx - 8, vg_y + 2), f_c)
	w((bx - 8, vg_y), c2['1'])
	w(c2['2'], (bx - 8, gp_y), (bx - 3, gp_y))
	s.label('GN', (bx + 1, gn_y))
	s.label('GP', (bx + 1, gp_y))
	s.label('VG', (bx - 7, vg_y))

	q1 = s.sym('Transistor_FET:2N7002', 'Q1', 'AO3400A', pin=('1', (60, gn_y)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	q2 = s.sym('Transistor_FET:AO3401A', 'Q2', 'AO3401A', mirror='x', pin=('1', (60, gp_y)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	w((bx, gn_y), q1['1'])
	w((bx, gp_y), q2['1'])
	qx = q1['3'][0]
	w(q1['3'], (qx, vy))
	w(q1['2'], (qx, vg_y), q2['2'])
	w(q2['3'], (qx, gy))
	q5 = s.sym('Transistor_FET:2N7002', 'Q5', 'AO3400A', pin=('1', (70, gn_y)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))  # 主 FET は上下とも 2 個並列 (ゲートは直結、ゲート抵抗なし)
	q6 = s.sym('Transistor_FET:AO3401A', 'Q6', 'AO3401A', mirror='x', pin=('1', (70, gp_y)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	w((58, gn_y), (58, gn_y - 3), (69, gn_y - 3), (69, gn_y), q5['1'])
	w((58, gp_y), (58, gp_y + 3), (69, gp_y + 3), (69, gp_y), q6['1'])
	w(q5['3'], (q5['3'][0], vy))
	w(q5['2'], (q5['2'][0], vg_y), q6['2'])
	w(q6['3'], (q6['3'][0], gp_y + 5), (qx, gp_y + 5))  # Q6 のドレインは Q2 のドレインの線へ合流

	d1 = s.sym('Device:D_Zener', 'D1', 'BZT52C3V3', rot=180, pin=('2', (bx + 3, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))
	d2 = s.sym('Device:D_Zener', 'D2', 'BZT52C3V3', rot=0, pin=('1', (bx + 8, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))
	w((bx, vg_y), d1['2'])
	w(d1['1'], d2['1'])
	w(d2['2'], (qx, vg_y))
	s.label('Z1', (bx + 7, vg_y))

	px = qx + 21
	xx = px + 2
	tx = xx + 5
	t2 = s.sym('board:' + v_t, 'T2', v_t, at=(tx, 28), mirror='x', fp=f_t, rp=(-1.5, -5.6), vp=(2.6, 3.4))
	t1 = s.sym('board:' + v_t, 'T1', v_t, at=(tx, 40), mirror='x', fp=f_t, rp=(-1.5, -5.6), vp=(2.6, 3.4))
	w((qx, vg_y), (px, vg_y))
	w(t2['6'], (px, t2['6'][1]), (px, t1['6'][1]), t1['6'])  # 一次 N2 は 2 個並列: Pin 6 が SW、Pin 10 が X
	s.label('SW', (qx + 12, vg_y))
	w((22, j1['5'][1]), (22, vy), (xx, vy))
	d3 = dio(schlib, s, 'Device:D_Schottky', 'D3', 'SS34', (xx, 16), 'Diode_SMD:D_SMA')
	w((xx, vy), d3['1'])
	w(d3['2'], (xx, t2['10'][1]), t2['10'])
	w((xx, t2['10'][1]), (xx, t1['10'][1]), t1['10'])
	x_y = 46
	w((xx, t1['10'][1]), (xx, x_y), (xx - 21, x_y))
	s.label('X', (xx - 5, x_y))
	for ref, val, x in (('C3', '100n C0G', xx - 7), ('C4', '33n C0G', xx - 12), ('C11', '10n C0G', xx - 17)):
		c = vert(s, 'Device:C', ref, val, (x, x_y + 2), f_c12)
		w((x, x_y), c['1'])
		w(c['2'], (x, gy))
	d4 = dio(schlib, s, 'Device:D_Schottky', 'D4', 'SS34', (xx - 21, x_y + 2), 'Diode_SMD:D_SMA')
	w((xx - 21, x_y), d4['1'])
	w(d4['2'], (xx - 21, gy))

	s2x = tx + 5
	t0x = tx + 7
	w(t2['5'], (s2x, t2['5'][1]), (s2x, t1['5'][1]), t1['5'])  # 二次 N1 も 2 個並列: Pin 5 (内層) が S2、Pin 1 (外層) が T0
	w(t2['1'], (t0x, t2['1'][1]), (t0x, t1['1'][1]), t1['1'])
	t5 = s.sym('board:PE-68386NL', 'T5', 'PE-68386NLT', at=(tx + 13, 46), mirror='x', fp='board:Pulse_PE-68386NL', rp=(0, -3.4), vp=(0, 3.6))  # ドット (Pin 1, Pin 4) は仮定。帰還の極性が逆なら一次の Pin 1 と Pin 2 を入れ替える
	w((t0x, t1['1'][1]), (t0x, t5['2'][1]), t5['2'])
	s.label('T0', (t0x, 44))
	w(t5['1'], (t5['1'][0], gy))  # T5 の一次は二次の GND 側に入るので高圧がかからない
	fx = t5['4'][0] + 2
	sw_bot = gy + 3
	vg_bot = gy + 5
	w(t5['4'], (fx, t5['4'][1]), (fx, sw_bot), (px, sw_bot), (px, t1['6'][1]))
	r3 = vert(s, 'Device:R', 'R3', '1.5k', (fx + 2, t5['3'][1] + 1), f_r)
	w(t5['3'], (fx + 2, t5['3'][1]), r3['1'])
	w(r3['2'], (fx + 2, 51), (fx, 51))
	s.label('CTR', (fx - 1, t5['3'][1]))
	c5 = horiz(s, 'Device:C', 'C5', '100n', (fx + 4, t5['3'][1]), f_c)
	w((fx + 2, t5['3'][1]), c5['1'])
	w(c5['2'], (fx + 9, t5['3'][1]), (fx + 9, vg_bot), (bx - 10, vg_bot), (bx - 10, vg_y), (bx - 8, vg_y))

	hx = fx + 14
	t3 = s.sym('board:' + v_t, 'T3', v_t, at=(hx + 5, 24), mirror='y', fp=f_t, rp=(0, -3.6), vp=(6.5, 4.6))
	t4 = s.sym('board:' + v_t, 'T4', v_t, at=(hx + 5, 36), mirror='y', fp=f_t, rp=(0, -3.6), vp=(6.5, 4.6))
	t6 = s.sym('board:' + v_t, 'T6', v_t, at=(hx + 5, 48), mirror='y', fp=f_t, rp=(0, -3.6), vp=(6.5, 4.6))
	w((s2x, t2['5'][1]), (s2x, t3['1'][1]), t3['1'])
	s.label('S2', (s2x + 4, t3['1'][1]))
	w(t3['5'], (hx, t3['5'][1]), (hx, t4['1'][1]), t4['1'])
	s.label('S3', (hx, 30))
	w(t4['5'], (hx, t4['5'][1]), (hx, t6['1'][1]), t6['1'])
	s.label('S4', (hx, 42))
	s.nc(t3['10'], t3['6'], t4['10'], t4['6'], t6['10'], t6['6'])  # 一次は開放のまま高圧電位に浮く
	hv_y = 56
	w(t6['5'], (hx, t6['5'][1]), (hx, hv_y))
	j2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(hx + 24, hv_y), fp=f_hv, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
	w((hx, hv_y), j2['1'])
	s.label('HV', (hx + 3, hv_y))
	cx = hx + 13
	c6 = vert(s, 'Device:C', 'C6', '22p 3kV', (cx, hv_y + 2), f_c18)
	c7 = vert(s, 'Device:C', 'C7', '22p 3kV', (cx, hv_y + 7), f_c18)
	c8 = vert(s, 'Device:C', 'C8', '22p 3kV', (cx, hv_y + 12), f_c18)
	w((cx, hv_y), c6['1'])
	w(c6['2'], c7['1'])
	w(c7['2'], c8['1'])
	w(c8['2'], (cx, gy))
	s.label('HC1', (cx, hv_y + 6))
	s.label('HC2', (cx, hv_y + 11))
	j3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(hx + 24, hv_y + 6), fp=f_hv, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
	w(j3['1'], (hx + 19, hv_y + 6), (hx + 19, gy))
	w(j1['3'], (19, 30), (19, gy), (hx + 19, gy))

	s.text('しきい値に追従するバイアス: Q3, Q4 はゲートとドレインを結んだ同じ FET\nR1, R2 = 4.7k (各 約 45 mW)、D1, D2 がゲート振幅を約 ±4 V に制限', (34, 8), 1.3)
	s.text('C3, C4, C11 = 100n + 33n + 10n = 143nF (C0G) が一次と直列\nX が電源レールを超えると D3, D4 がクランプ', (58, vg_bot + 3), 1.3)
	s.text('T1, T2: 一次も二次も並列\nS2 は最大 510 V (尖頭値)\nT0 は GND から数 V', (tx + 9, 32), 1.3)
	s.text('T5 (1:1) の二次を R3 1.5k で受け、C5 を通して VG へ帰還\nSW と VG への戻りは GND 線の下を回る実配線', (fx - 6, vg_bot + 3), 1.3)
	s.text('T3, T4, T6: 二次 3.0 mH を 3 個直列にした共振インダクタ\n一次 (Pin 6, 10) は未接続。高圧に浮くので基板では HV と同じ離隔\n尖頭値 (公称): S3 約 2.1 kV、S4 約 3.9 kV\nHV は点灯前 最大 約 5.8 kV (点灯中 約 2 kV)。HC1, HC2 はその 2/3, 1/3', (hx - 6, 12), 1.3)
	s.text('C6, C7, C8: 22 pF 3 kV C0G を 3 個直列 (7.3 pF)', (cx - 10, vg_bot + 3), 1.3)
	s.shift(6, 10)
	return s


def root(schlib: Any, sheets: list[tuple[str, str, str]]) -> Any:
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board08 全体図 (XRER14.5 x5 自励共振・119点)', (
		'100x100 mm 以内のフォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P: XL6008E1+HUSB238+SW (18点) / C: 分配+J202 (8点) / R1-3: 共振 (31点x3)',
		'検証: board08/design/power80.py, resonance80.py'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('最小給電回路 P (18点)\n\nUSB-C (右端)\nHUSB238 最大20V交渉\nSW101 + AO3401A x2\nXL6008E1 19.34V昇圧\n20V時 SS54 自動素通し', (13, 28.5), 1.25)
	s.text('分配基板 C\n(8 点構成)\n\nV+ / GND 3 系統分配\nV+ ジャンパ x3\nJ202 (board08 では未使用)', (45, 28), 1.3)
	for i, y in enumerate((14, 30.5, 47)):
		s.text('自励共振 %d (31点)\nXRER14.5-S251017 x5\nC0G 143nF 直列\nPE-68386 電流帰還' % (i + 1), (79, y + 3.5), 1.2)
		s.line((64, y + 5), (78, y + 5))
		s.text('J2%d1 - J%d01\nV+, -, GND, -, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.15)
		s.line((100, y + 5), (104, y + 5))
		s.text('HV %d' % (i + 1), (101, y + 7), 1.2)
	s.line((32, 34), (44, 34))
	s.text('J102 - J201\nV+, -, GND, -, V+', (32.5, 36.5), 1.2)
	s.line((6, 34), (12, 34))
	s.text('USB-C', (6, 33), 1.4)
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P\n※ 共振基板は両面実装 (裏面: T2、主 FET 4 個、CIN、共振コンデンサ、D3, D4)', (12, 66), 1.4)
	return s

if __name__ == '__main__':
	main()
