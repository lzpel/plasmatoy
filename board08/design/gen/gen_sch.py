import os
import sys
import uuid
from typing import Any


def main() -> None:
	out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # board08/design
	repo = os.path.dirname(os.path.dirname(out))
	b1 = os.path.join(repo, 'board01', 'gen')
	if b1 not in sys.path:
		sys.path.insert(0, b1)
	import schlib  # board01 の共有回路図ライターを使う
	schlib.EXTRA_LIBS['board'] = os.path.join(out, 'board.kicad_sym')
	schlib.NS = uuid.UUID('8b3c4d74-9f20-4e77-bf7e-20261231bb08')
	schlib.DATE, schlib.REV = '2026-12-31', '8.2'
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
	print('generated board08 v8.2 schematics and libraries in', out)


def lcsc_map() -> dict[str, str]:  # 2026-12-31 LCSC 実在庫確認済み (Basic -> Preferred -> Extended, 全 98 点)
	return {
		'1k': 'C21190',
		'4.7k': 'C23162',
		'47k': 'C25819',
		'68k': 'C23231',
		'120k': 'C25808',
		'4x4.7k': 'C1980',
		'4x10k': 'C29718',
		'1n C0G': 'C1636',
		'10n': 'C57112',
		'4x100n': 'C541605',
		'1u 50V': 'C28323',
		'22u 35V': 'C342620',
		'AO3401A': 'C15127',
		'AO4606': 'C44843',
		'BAV99': 'C2500',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'H5VLD3B': 'C20615805',
		'22u 2.5A': 'C177244',
		'47u 3A': 'C6364681',
		'HUSB238': 'C7471904',
		'XL6008E1': 'C73012',
		'TPS54331DR': 'C9865',
		'XRSUTFER22-H1': 'C49451314',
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


def bzx84_sym(S: Any, Sym: Any) -> Any:  # R+O BZX84C7V5 SOT-23 (Pin 1=Anode, Pin 2=NC, Pin 3=Cathode)
	name = 'BZX84C7V5'
	st = S('stroke', S('width', 0.254), S('type', Sym('default')))
	g = S(
		'symbol', name + '_0_1',
		S('polyline', S('pts', S('xy', -1.27, -1.27), S('xy', 1.27, 0), S('xy', -1.27, 1.27), S('xy', -1.27, -1.27)), st, S('fill', S('type', Sym('none')))),
		S('polyline', S('pts', S('xy', 0.762, 1.27), S('xy', 1.27, 1.27), S('xy', 1.27, -1.27), S('xy', 1.778, -1.27)), st, S('fill', S('type', Sym('none')))),
	)
	p = S(
		'symbol', name + '_1_1',
		S('pin', Sym('passive'), Sym('line'), S('at', -3.81, 0, 0), S('length', 2.54), S('name', 'A', font(S, Sym)), S('number', '1', font(S, Sym))),
		S('pin', Sym('passive'), Sym('line'), S('at', 3.81, 0, 180), S('length', 2.54), S('name', 'K', font(S, Sym)), S('number', '3', font(S, Sym))),
		S('pin', Sym('no_connect'), Sym('line'), S('at', 0, -2.54, 90), S('length', 1.27), S('name', 'NC', font(S, Sym)), S('number', '2', font(S, Sym))),
	)
	return S('symbol', name, S('pin_names', S('offset', 0.508), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'D', 0, 2.54), prop(S, Sym, 'Value', name, 0, -3.81), prop(S, Sym, 'Footprint', 'Package_TO_SOT_SMD:SOT-23', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C22379470', 0, 0, True), prop(S, Sym, 'Description', '7.5V 300mW SOT-23 Zener diode, Pin1=A, Pin2=NC, Pin3=K (R+O BZX84C7V5, LCSC C22379470)', 0, 0, True), g, p)


def er22_sym(S: Any, Sym: Any) -> Any:
	name = 'XRSUTFER22-H1'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (5.08, 2.54, 0, -2.54):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 5.08), S('xy', x, -5.08)), st, S('fill', S('type', Sym('none')))))
	g.append(S('circle', S('center', -3.3, 3.81), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))  # Pin 1 (PRI_DOT)
	g.append(S('circle', S('center', -3.3, -2.54), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))  # Pin 2 (AUX_DOT)
	g.append(S('circle', S('center', 3.3, -3.81), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))  # Pin 5 (SEC_LO DOT)

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S(
		'symbol', name + '_1_1',
		pin('1', 'PRI_DOT', -7.62, 5.08, 0),
		pin('4', 'PRI_END', -7.62, 0.0, 0),
		pin('2', 'AUX_DOT', -7.62, -2.54, 0),
		pin('3', 'AUX_END', -7.62, -5.08, 0),
		pin('6', 'SEC_HV', 7.62, 5.08, 180),
		pin('5', 'SEC_LO', 7.62, -5.08, 180),
	)
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 7.62), prop(S, Sym, 'Value', name, 0, -7.62), prop(S, Sym, 'Footprint', 'board:XR_XRSUTFER22-H1', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C49451314', 0, 0, True), prop(S, Sym, 'Description', 'ER22 step-up transformer 14T:2000T + 7T aux, 55-75uH / 0.8-1.6H, 7-slot epoxy HV (XR, LCSC C49451314)', 0, 0, True), g, p)


def cm0403cg_sym(S: Any, Sym: Any) -> Any:
	name = 'CM0403CG'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (2.54, 0.847, -0.847):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.5, y - 0.847), S('end', -2.54, y - 1.693), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 1.693), S('mid', 1.5, y - 0.847), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 2.54), S('xy', x, -2.54)), st, S('fill', S('type', Sym('none')))))
	for x in (-3.3, 3.3):  # Pin1(dot)-Pin4 が巻線1、Pin2(dot)-Pin3 が巻線2
		g.append(S('circle', S('center', x, 1.9), S('radius', 0.28), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S('symbol', name + '_1_1', pin('1', 'W1_DOT', -7.62, 2.54, 0), pin('4', 'W1_END', -7.62, -2.54, 0), pin('2', 'W2_DOT', 7.62, 2.54, 180), pin('3', 'W2_END', 7.62, -2.54, 180))
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 5.08), prop(S, Sym, 'Value', name, 0, -5.08), prop(S, Sym, 'Footprint', 'board:FILTER-SMD_CM0403CG', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C134920', 0, 0, True), prop(S, Sym, 'Description', '4.7mH 1:1 800V 0.7Ohm SOP-4 common mode choke as secondary CT (Mentech CM0403CG, LCSC C134920)', 0, 0, True), g, p)


def er22_fp(S: Any, Sym: Any) -> Any:  # 承認書 C49451314.pdf p2 + LCSC 実物写真確認済み (25.5 x 25.0 x 19.0 mm, PRI-SEC 16.0 mm, Pin5 +4.5 mm 中央)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 1, 1), S('thickness', 0.15))))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def pad(num: str, x: float, y: float, dia: float, shape: str = 'circle') -> Any:
		return S('pad', num, Sym('thru_hole'), Sym(shape), S('at', round(x, 3), round(y, 3)), S('size', dia, dia), S('drill', 1.0), S('layers', '*.Cu', '*.Mask'))

	f = S(
		'footprint', 'XR_XRSUTFER22-H1', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'XR XRSUTFER22-H1 ER22 7-slot epoxy HV step-up transformer 25.5x25.0x19.0mm (LCSC C49451314)'),
		fp_text('Reference', 'REF**', 0, 7.5, 'F.SilkS'),
		fp_text('Value', 'XRSUTFER22-H1', 0, 10.0, 'F.Fab'),
		S('attr', Sym('through_hole')),
		rect(-12.75, -12.50, 12.75, 12.50, 'F.Fab', 0.1),
		rect(-12.75, -12.50, 12.75, 12.50, 'F.SilkS', 0.12),
		rect(-12.75, -12.50, 12.75, 12.50, 'F.CrtYd', 0.05),
	)
	f.append(S('fp_circle', S('center', -11.0, 3.2), S('end', -10.7, 3.2), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))  # Pin 1 DOT
	f.append(S('fp_circle', S('center', 10.0, -4.8), S('end', 10.3, -4.8), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))  # Pin 6 HV 側目印
	f.append(pad('3', -8.75, -8.8, 1.9))  # 左列 4 ピン (4.0 mm ピッチ, 12.0 mm スパン, 上面視 Y 反転)
	f.append(pad('2', -8.75, -4.8, 1.9))
	f.append(pad('4', -8.75, -0.8, 2.0))
	f.append(pad('1', -8.75, 3.2, 2.0, 'rect'))
	f.append(pad('5', -4.25, -2.8, 2.0))  # SEC_LO (左列から +4.5 mm, 一次 4 ピン中央)
	f.append(pad('6', 7.25, -4.8, 2.2))  # SEC_HV (左列から +16.0 mm, Pin 2 と同 Y, 一次から 16 mm 隔離)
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
		S('descr', 'Mentech CM0403CG 4.7mH 800V SOP-4 common mode choke (LCSC C134920)'),
		fp_text('Reference', 'REF**', 0, 0, 'F.SilkS'),
		fp_text('Value', 'CM0403CG', 0, 3.6, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-3.0, -2.5, 3.0, 2.5, 'F.Fab', 0.1),
		line(-3.0, -2.5, 3.0, -2.5, 'F.SilkS', 0.12),
		line(-3.0, 2.5, 3.0, 2.5, 'F.SilkS', 0.12),
		S('fp_circle', S('center', -2.4, -2.0), S('end', -2.2, -2.0), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')),
		rect(-4.6, -2.75, 4.6, 2.75, 'F.CrtYd', 0.05),
		smd('1', -3.05, -1.27),
		smd('2', -3.05, 1.27),
		smd('3', 3.05, 1.27),
		smd('4', 3.05, -1.27),
	)


def cya1040_fp(S: Any, Sym: Any) -> Any:  # SHOU HAN CYA1040-47UH 公式承認書 p1 (A=11.6 max, B=10.1, D=2.5, E=3.0)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, 0.0), S('size', 3.60, 3.80), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	return S(
		'footprint', 'L_ShouHan_CYA1040', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'Shou Han CYA1040-47UH 47uH 3A 129mOhm 11.6x10.1x4.0mm molded power inductor (LCSC C6364681)'),
		fp_text('Reference', 'REF**', 0, -4.2, 'F.SilkS'),
		fp_text('Value', '47u 3A', 0, 4.2, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-5.80, -5.05, 5.80, 5.05, 'F.Fab', 0.1),
		rect(-5.80, -5.05, 5.80, 5.05, 'F.SilkS', 0.12),
		rect(-6.50, -5.20, 6.50, 5.20, 'F.CrtYd', 0.05),
		smd('1', -4.60),
		smd('2', 4.60),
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


def fxl0630_fp(S: Any, Sym: Any) -> Any:  # Cjiang FXL0630-220-M 公式仕様書 p5 (A=7.0, B=6.6, a=3.7, b=8.4, c=3.5)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, 0.0), S('size', 2.35, 3.50), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	return S(
		'footprint', 'L_Cjiang_FXL0630', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'Cjiang FXL0630-220-M 22uH 2.5A 200mOhm 7.0x6.6x3.0mm molded power inductor (LCSC C177244)'),
		fp_text('Reference', 'REF**', 0, -3.9, 'F.SilkS'),
		fp_text('Value', '22u 2.5A', 0, 3.9, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-3.50, -3.30, 3.50, 3.30, 'F.Fab', 0.1),
		rect(-3.50, -3.30, 3.50, 3.30, 'F.SilkS', 0.12),
		rect(-4.40, -3.50, 4.40, 3.50, 'F.CrtYd', 0.05),
		smd('1', -3.025),
		smd('2', 3.025),
	)


def m3_pad_fp(S: Any, Sym: Any) -> Any:
	return S('footprint', 'ScrewTerminal_M3_Pad6.0', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'), S('descr', 'M3 screw terminal for HV electrode: plated hole 3.2 mm, 6 mm pad'), S('property', 'Reference', 'REF**', S('at', 0, -4, 0), S('layer', 'F.SilkS'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('property', 'Value', 'ScrewTerminal_M3_Pad6.0', S('at', 0, 4, 0), S('layer', 'F.Fab'), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12)))), S('attr', Sym('exclude_from_pos_files'), Sym('exclude_from_bom')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'F.CrtYd')), S('fp_circle', S('center', 0, 0), S('end', 3.25, 0), S('stroke', S('width', 0.05), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', 'B.CrtYd')), S('pad', '1', Sym('thru_hole'), Sym('circle'), S('at', 0, 0), S('size', 6, 6), S('drill', 3.2), S('layers', '*.Cu', '*.Mask'), S('zone_connect', 2)))


def library(out: str) -> None:
	from sexp import S, Sym, dump
	lib = S(
		'kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'), S('generator_version', '9.0'),
		er22_sym(S, Sym),
		cm0403cg_sym(S, Sym),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'XL6008E1', 'U', 'board:TO-252-5_XL6008E1', '3.6-32V 400kHz 3A integrated-switch boost converter, Pin6 tab = SW (LCSC C73012)', [('4', 'VIN', 'power_in', 0), ('2', 'EN', 'input', 2), ('1', 'GND', 'power_in', 4)], [('3', 'SW', 'output', 0), ('6', 'TAB_SW', 'passive', 2), ('5', 'FB', 'input', 4)], w=5, ds='https://jlcpcb.com/partdetail/C73012'),
		ic_sym(S, Sym, 'TPS54331DR', 'U', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', '3.5-28V 3A 570kHz current-mode buck converter with Eco-mode, Vref=0.80V (TI, LCSC C9865)', [('2', 'VIN', 'power_in', 0), ('3', 'EN', 'input', 2), ('4', 'SS', 'passive', 4), ('5', 'VSENSE', 'input', 6), ('6', 'COMP', 'passive', 8)], [('1', 'BOOT', 'passive', 0), ('8', 'PH', 'output', 4), ('7', 'GND', 'power_in', 8)], w=5, ds='https://jlcpcb.com/partdetail/C9865'),
		ic_sym(S, Sym, 'AO4606', 'Q', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', '30V 6A/-6.5A complementary N+P MOSFET SOIC-8: N(S2=1,G2=2,D2=7,8), P(S1=3,G1=4,D1=5,6) (AOS, LCSC C44843)', [('2', 'G2_N', 'input', 0), ('1', 'S2_N', 'passive', 2), ('3', 'S1_P', 'passive', 4), ('4', 'G1_P', 'input', 6)], [('8', 'D2_N', 'passive', 0), ('7', 'D2_N', 'passive', 2), ('6', 'D1_P', 'passive', 4), ('5', 'D1_P', 'passive', 6)], w=4, ds='https://jlcpcb.com/partdetail/C44843'),
		ic_sym(S, Sym, 'C_Pack04', 'CN', 'Resistor_SMD:R_Array_Convex_4x0603', '4x100nF 50V X7R isolated capacitor array 0612/4x0603: 1-8, 2-7, 3-6, 4-5 (YAGEO CA0612KRX7R9BB104, LCSC C541605)', [('8', 'C1A', 'passive', 0), ('7', 'C2A', 'passive', 1), ('6', 'C3A', 'passive', 2), ('5', 'C4A', 'passive', 3)], [('1', 'C1B', 'passive', 0), ('2', 'C2B', 'passive', 1), ('3', 'C3B', 'passive', 2), ('4', 'C4B', 'passive', 3)], w=3, ds='https://jlcpcb.com/partdetail/C541605'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	for fn, data in (
		('XR_XRSUTFER22-H1.kicad_mod', er22_fp(S, Sym)),
		('FILTER-SMD_CM0403CG.kicad_mod', cm0403cg_fp(S, Sym)),
		('L_ShouHan_CYA1040.kicad_mod', cya1040_fp(S, Sym)),
		('L_Cjiang_FXL0630.kicad_mod', fxl0630_fp(S, Sym)),
		('TO-252-5_XL6008E1.kicad_mod', xl6008_fp(S, Sym)),
		('ScrewTerminal_M3_Pad6.0.kicad_mod', m3_pad_fp(S, Sym)),
	):
		with open(os.path.join(pretty, fn), 'w', encoding='utf-8', newline='\n') as fh:
			fh.write(dump(data) + '\n')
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
	f_l = 'board:L_ShouHan_CYA1040'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	s = schlib.Sheet('P_power', 'power.kicad_sch', 'A3', 'plasmatoy board08 P: HUSB238 PD + XL6008E1 昇圧 (18点)', (
		'HUSB238 20V 交渉 + SW101 & AO3401A x2 並列 (Basic 共用) 主電源入切',
		'XL6008E1 (400kHz・3A NMOS) 5-15V->19.34V 昇圧 / 20V 時は自動素通し',
		'L101 (CYA1040-47UH 129mOhm) は共振基板 L301/401/501 と共用'))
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

	l1 = horiz(s, 'Device:L', 'L1', '47u 3A', (86, bus), f_l)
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
	s.text('XL6008E1 昇圧 (400kHz・3A NMOS・補償内蔵)\n68k/4.7k -> 19.34V (20V入力時は自動素通し)\nL101 (47u 3A CYA1040) は共振基板と共用', (88, 42), 1.3)
	s.shift(2, 6)
	return s


def control(schlib: Any) -> Any:
	f_s5 = 'Connector_PinSocket_2.54mm:PinSocket_1x05_P2.54mm_Vertical'
	f_s6 = 'Connector_PinSocket_2.54mm:PinSocket_2x03_P2.54mm_Vertical'
	f_h2 = 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
	s = schlib.Sheet('C_control', 'control.kicad_sch', 'A4', 'plasmatoy board08 C: 分配・同期パッチ基板 (V+ジャンパ + J202)', (
		'P から受けた V+/GND を 3 枚の 48 kHz 高効率自励共振基板へ分配 (各系統 V+ ジャンパ J210/J220/J230)',
		'board02 互換の J202 (OUT1-3 / IN1-3) パッチソケットで独立 / 120 度 3 相リング同期を切替可能',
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
		s.text('48kHz 共振基板 %d へ' % n, (67, y), 1.4)

	j2 = s.sym('Connector_Generic:Conn_02x03_Odd_Even', 'J2', 'OUT / IN (F)', pin=('1', (86, 28)), fp=f_s6, rp=(1.5, -2.0), vp=(1.5, 2.2))
	for n in (1, 2, 3):
		p_out, p_in = j2[str(2 * n - 1)], j2[str(2 * n)]
		w(p_out, (p_out[0] - 4, p_out[1]))
		s.label('OUT%d' % n, (p_out[0] - 4, p_out[1]))
		w(p_in, (p_in[0] + 4, p_in[1]))
		s.label('IN%d' % n, (p_in[0] + 4, p_in[1]))

	s.text('J202 (オス-オス ジャンパ線):\n・無結線 = 3 枚独立自励\n・OUT1->IN2, OUT2->IN3, OUT3->IN1 = 120度3相リング同期', (8, 36), 1.25)
	s.shift(4, 4)
	return s


def resonant(schlib: Any) -> Any:
	f_r = 'Resistor_SMD:R_0603_1608Metric'
	f_rn = 'Resistor_SMD:R_Array_Convex_4x0603'
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c08 = 'Capacitor_SMD:C_0805_2012Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_l = 'board:L_ShouHan_CYA1040'
	f_lb = 'board:L_Cjiang_FXL0630'
	f_sma = 'Diode_SMD:D_SMA'
	f_sod323 = 'Diode_SMD:D_SOD-323'
	f_sot23 = 'Package_TO_SOT_SMD:SOT-23'
	f_so8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	f_hv = 'board:ScrewTerminal_M3_Pad6.0'
	s = schlib.Sheet('resonant', 'resonant.kicad_sch', 'A3', 'plasmatoy board08 R1-3: TPS54331 + ER22 自励 (24点/枚)', (
		'XRSUTFER22-H1 (14T+7T:2000T) + 47uH/1uF 直列共振 + AO4606 + CM0403CG CT',
		'7T チャージポンプ OVP -> TPS54331DR: ce=1-8pF / CT公差(+50/-30%) 崖ゼロ',
		'無点灯: 3.1-3.4kV / 6.5-9.3W (<10W) / 点灯 750/1200/1700V 全公差 PASS'))
	w = s.wire
	vy = 12
	gy = 86

	j1 = s.sym('Connector_Generic:Conn_01x05', 'J1', 'V+,IN,GND,OUT,V+', at=(12, 28), mirror='y', fp=f_h5, rp=(-1, -3.8), vp=(1, 3.8))
	for pin in ('1', '5'):
		w(j1[pin], (20, j1[pin][1]))
	w((20, j1['5'][1]), (20, vy), (34, vy))
	s.label('V+', (21, vy))
	s.pwr('PWR_FLAG', (28, vy))
	w(j1['3'], (17, 28), (17, gy), (140, gy))
	s.label('GND', (21, gy))
	s.pwr('PWR_FLAG', (19, gy))
	w(j1['2'], (19, j1['2'][1]), (19, 44), (21, 44))
	s.label('IN', (21, 44))
	w(j1['4'], (18, j1['4'][1]), (18, 50), (22, 50))
	s.label('OUT', (20, 50))
	r5 = horiz(s, 'Device:R', 'R5', '1k', (22, 50), f_r)
	w(r5['2'], (29, 50))
	s.label('SW', (29, 50))

	c1 = vert(s, 'Device:C', 'C1', '22u 35V', (25, 14), f_c12)  # V+ 入力デカップリング
	w((25, vy), c1['1'])
	w(c1['2'], (25, 22))
	s.label('GND', (25, 22))

	# 7T 補助巻線チャージポンプ OVP -> TPS54331DR プリレギュレータ (V+ -> VHB)
	u1 = s.sym('board:TPS54331DR', 'U1', 'TPS54331DR', at=(42, 22), fp=f_so8, rp=(0, -6.5), vp=(0, 6.8))
	w(u1['2'], (34, u1['2'][1]), (34, vy))
	s.nc(u1['3'])  # EN 開放 = 常時有効
	w(u1['4'], (28, u1['4'][1]))
	c18 = vert(s, 'Device:C', 'C18', '1n C0G', (28, u1['4'][1] + 1), f_c)  # 0.4 ms ソフトスタート
	w((28, u1['4'][1]), c18['1'])
	w(c18['2'], (28, u1['4'][1] + 7))
	s.label('GND', (28, u1['4'][1] + 7))
	w(u1['5'], (33, u1['5'][1]))
	s.label('FB', (33, u1['5'][1]))
	w(u1['6'], (33, u1['6'][1]))
	s.label('COMP', (33, u1['6'][1]))
	w(u1['1'], (51, u1['1'][1]))
	s.label('BOOT', (51, u1['1'][1]))
	w(u1['7'], (51, u1['7'][1]))
	s.label('GND', (51, u1['7'][1]))
	w(u1['8'], (55, u1['8'][1]))
	s.label('BSW', (51, u1['8'][1]))
	d13 = dio(schlib, s, 'Device:D_Schottky', 'D13', 'SS54', (55, u1['8'][1] + 2), f_sma, up=True)
	w((55, u1['8'][1]), d13['1'])
	w(d13['2'], (55, u1['8'][1] + 8))
	s.label('GND', (55, u1['8'][1] + 8))
	l2 = horiz(s, 'Device:L', 'L2', '22u 2.5A', (57, u1['8'][1]), f_lb)
	w((55, u1['8'][1]), l2['1'])
	w(l2['2'], (68, u1['8'][1]))
	s.label('VHB', (66, u1['8'][1]))
	c15 = vert(s, 'Device:C', 'C15', '22u 35V', (68, u1['8'][1] + 2), f_c12)  # VHB 出力平滑
	w((68, u1['8'][1]), c15['1'])
	w(c15['2'], (68, u1['8'][1] + 9))
	s.label('GND', (68, u1['8'][1] + 9))

	# バイアスダイオード BAV99 (1点: Pin1=GN -> Pin3=VG -> Pin2=GP) + 双方向 TVS D9 + 相補 MOSFET AO4606 (1点)
	bx = 42
	gn_y, vg_y, gp_y = 40, 44, 48
	d2 = s.sym('Diode:BAV99', 'D2', 'BAV99', rot=270, at=(bx, vg_y), fp=f_sot23, rp=(-2.8, -3.2), vp=(-2.8, 3.2))
	w(d2['1'], (bx, gn_y))
	w(d2['2'], (bx, gp_y))
	w(d2['3'], (47, vg_y))
	s.label('GN', (bx, gn_y))
	s.label('VG', (44, vg_y))
	s.label('GP', (bx, gp_y))
	d9 = s.sym('Device:D_TVS', 'D9', 'H5VLD3B', pin=('1', (47, vg_y)), fp=f_sod323, rp=(0, -1.6), vp=(0, 1.6))
	w(d9['2'], (53, vg_y))
	s.label('SW', (53, vg_y))

	q1 = s.sym('board:AO4606', 'Q1', 'AO4606', at=(64, 44), fp=f_so8, rp=(0, -5.8), vp=(0, 6.2))
	w(q1['2'], (57, q1['2'][1]))
	s.label('GN', (57, q1['2'][1]))
	w(q1['4'], (57, q1['4'][1]))
	s.label('GP', (57, q1['4'][1]))
	w(q1['1'], (56, q1['1'][1]), (56, q1['3'][1]), q1['3'])
	s.label('SW', (56, q1['1'][1]))
	w(q1['8'], (71, q1['8'][1]), (71, q1['7'][1]), q1['7'])
	s.label('VHB', (71, q1['8'][1]))
	w(q1['6'], (71, q1['6'][1]), (71, q1['5'][1]), q1['5'])
	s.label('GND', (71, q1['5'][1]))

	# 直列共振タンク (CR=1u 50V + LR=47u 3A + ER22 XRSUTFER22-H1: 承認書 Pin 1/2/5 ドット厳密整合)
	sw_y = 26
	c6 = horiz(s, 'Device:C', 'C6', '1u 50V', (76, sw_y), f_c08)
	w((73, sw_y), c6['1'])
	s.label('SW', (73, sw_y))
	l1 = horiz(s, 'Device:L', 'L1', '47u 3A', (83, sw_y), f_l)
	w(c6['2'], l1['1'])
	t1 = s.sym('board:XRSUTFER22-H1', 'T1', 'XRSUTFER22-H1', at=(100, sw_y + 2), fp='board:XR_XRSUTFER22-H1', rp=(0, -3.8), vp=(0, 4.2))
	w(l1['2'], t1['1'])  # PRI_DOT (Pin 1) -> PBUS
	s.label('PBUS', (91, sw_y))
	w(t1['4'], (92, t1['4'][1]))  # PRI_END (Pin 4) -> GND
	s.label('GND', (92, t1['4'][1]))
	w(t1['2'], (92, t1['2'][1]))  # AUX_DOT (Pin 2) -> AUX2 (7T GND 基準 OVP 検出)
	s.label('AUX2', (92, t1['2'][1]))
	w(t1['3'], (92, t1['3'][1]))  # AUX_END (Pin 3) -> GND
	s.label('GND', (92, t1['3'][1]))

	# 二次 CT 帰還 (CM0403CG: Pin1(dot)=P5, Pin4=GND, Pin2(dot)=CT2, Pin3=SW — XRSUTFER22-H1 Pin1/2/5 ドットと正帰還整合)
	t2 = s.sym('board:CM0403CG', 'T2', 'CM0403CG', at=(114, 46), fp='board:FILTER-SMD_CM0403CG', rp=(0, -3.4), vp=(0, 3.6))
	w(t1['5'], (108, t1['5'][1]), (108, t2['1'][1]), t2['1'])
	s.label('P5', (108, 39))
	w(t2['4'], (108, t2['4'][1]), (108, t2['4'][1] + 2))
	s.label('GND', (108, t2['4'][1] + 2))
	w(t2['2'], (126, t2['2'][1]))
	s.label('CT2', (121, t2['2'][1]))
	w(t2['3'], (126, t2['3'][1]))
	s.label('SW', (121, t2['3'][1]))
	c8 = vert(s, 'Device:C', 'C8', '1n C0G', (126, t2['2'][1] + 0.5), f_c)
	w((126, t2['2'][1]), c8['1'])
	w(c8['2'], (126, t2['3'][1]))

	# 7T チャージポンプ周波数重み付き OVP (CLEAD=1n C0G -> BAV99 D11 -> COVP=10n -> R7=120k -> FB)
	oy = 62
	c11 = horiz(s, 'Device:C', 'C11', '1n C0G', (94, oy), f_c)
	w((91, oy), c11['1'])
	s.label('AUX2', (91, oy))
	d11 = s.sym('Diode:BAV99', 'D11', 'BAV99', rot=270, at=(103, oy), fp=f_sot23, rp=(0, -3.8), vp=(0, 4.0))
	w(c11['2'], d11['3'])
	w(d11['1'], (d11['1'][0], oy - 4))
	s.label('GND', (d11['1'][0], oy - 4))
	w(d11['2'], (d11['2'][0], oy + 4), (114, oy + 4))
	s.label('OVP', (106, oy + 4))
	c12 = vert(s, 'Device:C', 'C12', '10n', (108, oy + 5), f_c)
	w((108, oy + 4), c12['1'])
	w(c12['2'], (108, oy + 11))
	s.label('GND', (108, oy + 11))
	r7 = horiz(s, 'Device:R', 'R7', '120k', (114, oy + 4), f_r)
	w(r7['2'], (122, oy + 4))
	s.label('FB', (122, oy + 4))

	# アレイ部品群 (点数 98 点維持): RN1(4x10k), RN2(4x4.7k), CN1(4x100n), CN2(4x100n)
	rn1 = s.sym('Device:R_Pack04', 'RN1', '4x10k', rot=90, at=(28, 70), fp=f_rn, rp=(0, -3.4), vp=(0, 3.8))
	for pin, lbl, dx in (
		('8', 'V+', -3), ('1', 'GN', 3),
		('7', 'GP', -3), ('2', 'GND', 3),
		('6', 'OVP', -3), ('3', 'GND', 3),
		('5', 'FB', -3), ('4', 'GND', 3),
	):
		p = rn1[pin]
		w(p, (p[0] + dx, p[1]))
		s.label(lbl, (p[0] + dx, p[1]))

	rn2 = s.sym('Device:R_Pack04', 'RN2', '4x4.7k', rot=90, at=(46, 70), fp=f_rn, rp=(0, -3.4), vp=(0, 3.8))
	for pin, lbl, dx in (
		('8', 'CT2', -3), ('1', 'SW', 3),
		('7', 'CZ', -3), ('2', 'COMP', 3),
	):
		p = rn2[pin]
		w(p, (p[0] + dx, p[1]))
		s.label(lbl, (p[0] + dx, p[1]))
	w(rn2['6'], (rn2['6'][0] - 3, rn2['6'][1]), (rn2['5'][0] - 3, rn2['5'][1]), rn2['5'])
	s.label('P5', (rn2['6'][0] - 3, rn2['6'][1]))
	w(rn2['3'], (rn2['3'][0] + 3, rn2['3'][1]), (rn2['4'][0] + 3, rn2['4'][1]), rn2['4'])
	s.label('SYNC_R', (rn2['3'][0] + 3, rn2['3'][1]))

	cn1 = s.sym('board:C_Pack04', 'CN1', '4x100n', at=(64, 70), fp=f_rn, rp=(0, -4.4), vp=(0, 4.8))
	for pin, lbl, dx in (
		('8', 'GND', -3), ('1', 'CZ', 3),
		('7', 'CT2', -3), ('2', 'VG', 3),
		('6', 'GP', -3), ('3', 'VG', 3),
		('5', 'GN', -3), ('4', 'VG', 3),
	):
		p = cn1[pin]
		w(p, (p[0] + dx, p[1]))
		s.label(lbl, (p[0] + dx, p[1]))

	cn2 = s.sym('board:C_Pack04', 'CN2', '4x100n', at=(82, 70), fp=f_rn, rp=(0, -4.4), vp=(0, 4.8))
	for pin, lbl, dx in (
		('8', 'BSW', -3), ('1', 'BOOT', 3),
		('7', 'SYNC_R', -3), ('2', 'IN', 3),
		('6', 'GND', -3), ('3', 'V+', 3),
		('5', 'VHB', -3), ('4', 'GND', 3),
	):
		p = cn2[pin]
		w(p, (p[0] + dx, p[1]))
		s.label(lbl, (p[0] + dx, p[1]))

	j2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(128, t1['6'][1]), fp=f_hv, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
	w(t1['6'], j2['1'])
	s.label('HV', (114, t1['6'][1]))
	j3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(128, 32), fp=f_hv, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
	w(j3['1'], (140, 32), (140, gy))

	s.text('TPS54331DR 降圧プリレギュレータ (V+ -> VHB)\n7T チャージポンプ OVP 帰還で ce=1-6pF・CT公差全域を定電圧化', (30, 6), 1.2)
	s.text('CMOS 自励ハーフブリッジ (AO4606 + BAV99 + H5VLD3B)\n47uH + 1uF 直列共振で全 vpl・全 rng ばらつき PASS', (30, 34), 1.2)
	s.text('7T 補助巻線 BAV99 チャージポンプ OVP (GND 基準)', (92, 54), 1.2)
	s.text('高圧出力 (M3・Pin 6 直結)\nXRSUTFER22-H1 / CM0403CG 承認書ドット完全整合', (108, 17), 1.2)
	s.shift(-2, 1)
	return s


def root(schlib: Any, sheets: list[tuple[str, str, str]]) -> Any:
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board08 全体図 (TPS54331 + ER22 自励・98点)', (
		'100x100 mm フォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P(18点) / C(8点) / R1-3(24点x3) = 合計 98 点 (<=100点)',
		'power80.py, resonance80.py: rng 独立公差テスト全 41/41 PASS'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('最小給電回路 P (18点)\nUSB-C (右端)\nHUSB238 最大20V交渉\nSW101 + AO3401A x2\nXL6008E1 19.34V昇圧\nL101=47uH (共振共用)', (13, 30.0), 1.25)
	s.text('分配基板 C\n(8 点構成)\n\nV+ / GND 3 系統分配\nV+ ジャンパ x3\nJ202 (OUT/IN パッチ)', (45, 28), 1.3)
	for i, y in enumerate((14, 30.5, 47)):
		s.text('TPS54331 + ER22 自励 %d (24点)\n7T チャージポンプ OVP 定電圧化\nce=1-6pF 無点灯 <9.5W (崖なし)\n点灯 750/1200/1700V 効率 64-82%%' % (i + 1), (79, y + 3.5), 1.15)
		s.line((64, y + 5), (78, y + 5))
		s.text('J2%d1 - J%d01\nV+, IN, GND, OUT, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.15)
		s.line((100, y + 5), (104, y + 5))
		s.text('HV %d' % (i + 1), (101, y + 7), 1.2)
	s.line((32, 34), (44, 34))
	s.text('J102 - J201\nV+, -, GND, -, V+', (32.5, 36.5), 1.2)
	s.line((6, 34), (12, 34))
	s.text('USB-C', (6, 33), 1.4)
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状・電子部品 98 点):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P', (12, 66), 1.4)
	return s


if __name__ == '__main__':
	main()
