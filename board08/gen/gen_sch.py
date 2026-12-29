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
	schlib.NS = uuid.UUID('8b3c4d74-9f20-4e77-bf7e-20261229bb08')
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


def lcsc_map() -> dict[str, str]:  # 2026-12-29 に JLCPCB の在庫を確認 (Basic -> Preferred -> Extended の順で選定)
	return {
		'4.7k': 'C23162',
		'10k': 'C25804',
		'47k': 'C25819',
		'68k': 'C23231',
		'12p 2kV': 'C5448956',
		'100n': 'C14663',
		'100n C0G': 'C170182',
		'1u 50V': 'C28323',
		'4.7u 50V': 'C29823',
		'22u 35V': 'C342620',
		'AO3400A': 'C20917',
		'AO3401A': 'C15127',
		'SS54': 'C22452',
		'SMBJ24CA': 'C19077579',
		'BZT52C3V3': 'C173413',
		'2.2u 5A': 'C5875541',
		'1.5m 0.15A': 'C72614',
		'33u 3A': 'C3002653',
		'HUSB238': 'C7471904',
		'XL6008E1': 'C73012',
		'XREFD25-S251005': 'C52766616',
		'B82793C0105N265': 'C2662459',
		'USB-C': 'C165948',
		'POWER': 'C431540',
		'2A hold 30V': 'C960026',
		'V+,-,GND,-,V+': 'C492404',
		'V+,-,GND,-,V+ (F)': 'C50950',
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


def xrefd25_sym(S: Any, Sym: Any) -> Any:  # 承認図 C52766616 p4: N2 (5,4)->(2,3) 6T、N1 6->7 81T、N3 9->10 38T。1 番と 8 番は空き
	name = 'XREFD25-S251005'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (5.08, 2.54, 0, -2.54):  # 一次 N2
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54), st, S('fill', S('type', Sym('none')))))
	for y in (7.62, 5.08, -2.54, -5.08):  # 二次は上が N3、下が N1。基板上で 7 番と 9 番をつないで直列にする
		g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 7.62), S('xy', x, -7.62)), st, S('fill', S('type', Sym('none')))))
	for x, y in ((-3.3, 3.81), (3.3, 3.5), (3.3, -6.66)):  # 巻き始め: 一次 5,4 番、N3 の 9 番、N1 の 6 番
		g.append(S('circle', S('center', x, y), S('radius', 0.3), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S(
		'symbol', name + '_1_1',
		pin('5', 'PRI_S_A', -7.62, 5.08, 0),
		pin('4', 'PRI_S_B', -7.62, 2.54, 0),
		pin('3', 'PRI_F_B', -7.62, -2.54, 0),
		pin('2', 'PRI_F_A', -7.62, -5.08, 0),
		pin('10', 'N3_F', 7.62, 7.62, 180),
		pin('9', 'N3_S', 7.62, 2.54, 180),
		pin('7', 'N1_F', 7.62, -2.54, 180),
		pin('6', 'N1_S', 7.62, -7.62, 180),
	)
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 10.16), prop(S, Sym, 'Value', name, 0, -10.16), prop(S, Sym, 'Footprint', 'board:XR_XREFD25-S251005', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C52766616', 0, 0, True), prop(S, Sym, 'Description', 'EFD25 SMD step-up transformer, N2 6T (0.6mm x4) : N1 81T + N3 38T in series (1:19.8), Lp 6.0uH gapped, pri-sec AC 1000V (XR, LCSC C52766616)', 0, 0, True), g, p)


def cmc_sym(S: Any, Sym: Any) -> Any:
	name = 'B82793C0105N265'
	st = S('stroke', S('width', 0), S('type', Sym('default')))
	g = S('symbol', name + '_0_1')
	for y in (2.54, 0.847, -0.847):
		g.append(S('arc', S('start', -2.54, y), S('mid', -1.5, y - 0.847), S('end', -2.54, y - 1.693), st, S('fill', S('type', Sym('none')))))
		g.append(S('arc', S('start', 2.54, y - 1.693), S('mid', 1.5, y - 0.847), S('end', 2.54, y), st, S('fill', S('type', Sym('none')))))
	for x in (-0.508, 0.508):
		g.append(S('polyline', S('pts', S('xy', x, 2.54), S('xy', x, -2.54)), st, S('fill', S('type', Sym('none')))))
	for x in (-3.3, 3.3):  # データシート p3: 1-2 が巻線 1、4-3 が巻線 2 (バイファイラ巻きなので 1 と 4 が同じ向き)
		g.append(S('circle', S('center', x, 1.9), S('radius', 0.28), st, S('fill', S('type', Sym('outline')))))

	def pin(num: str, pname: str, x: float, y: float, ang: int) -> Any:
		return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08), S('name', pname, font(S, Sym)), S('number', num, font(S, Sym)))

	p = S('symbol', name + '_1_1', pin('1', 'W1_DOT', -7.62, 2.54, 0), pin('2', 'W1_END', -7.62, -2.54, 0), pin('4', 'W2_DOT', 7.62, 2.54, 180), pin('3', 'W2_END', 7.62, -2.54, 180))
	return S('symbol', name, S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))), S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')), prop(S, Sym, 'Reference', 'T', 0, 5.08), prop(S, Sym, 'Value', name, 0, -5.08), prop(S, Sym, 'Footprint', 'board:FILTER-SMD_B82793C', 0, 0, True), prop(S, Sym, 'Datasheet', 'https://jlcpcb.com/partdetail/C2662459', 0, 0, True), prop(S, Sym, 'Description', '1mH 1:1 700mA 140mOhm bifilar SMD CMC used as feedback current transformer (TDK B82793C0105N265, LCSC C2662459)', 0, 0, True), g, p)


def xrefd25_fp(S: Any, Sym: Any) -> Any:  # 承認図 C52766616 p3: A 32.5 max (リード先端間)、B 26.0 max、D 27.0 max、E 5.0 (ピッチ)、F 1.0 (リード幅)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 1, 1), S('thickness', 0.15))))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float, y: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', 1.80, 3.80), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	f = S(
		'footprint', 'XR_XREFD25-S251005', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'XR XREFD25-S251005 EFD25 5+5 SMD transformer 26.0x32.5x13.5mm max, pins 1 and 8 absent (LCSC C52766616)'),
		fp_text('Reference', 'REF**', 0, -2.0, 'F.SilkS'),
		fp_text('Value', 'XREFD25-S251005', 0, 2.0, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-13.00, -13.50, 13.00, 13.50, 'F.Fab', 0.1),
		rect(-13.00, -12.40, 13.00, 12.40, 'F.SilkS', 0.12),
		rect(-13.25, -16.80, 13.25, 16.80, 'F.CrtYd', 0.05),
	)
	f.append(S('fp_circle', S('center', 10.0, 11.4), S('end', 10.3, 11.4), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))  # 5 番 (一次の巻き始め)
	f.append(S('fp_circle', S('center', 10.0, -11.4), S('end', 10.3, -11.4), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))  # 6 番 (二次 N1 の巻き始め)
	for num, x in (('2', -5.0), ('3', 0.0), ('4', 5.0), ('5', 10.0)):  # 上から見て南側が一次。1 番 (x=-10) は空き
		f.append(smd(num, x, 14.65))
	for num, x in (('10', -10.0), ('9', -5.0), ('7', 5.0), ('6', 10.0)):  # 北側が二次。5 番の向かいが 6 番、8 番 (x=0) は空き
		f.append(smd(num, x, -14.65))
	return f


def cmc_fp(S: Any, Sym: Any) -> Any:  # TDK B82793C0/S0 共通の推奨パターン IND0163-B (データシート p3)
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def line(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_line', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('layer', layer))

	def rect(x1: float, y1: float, x2: float, y2: float, layer: str, w: float) -> Any:
		return S('fp_rect', S('start', x1, y1), S('end', x2, y2), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def smd(num: str, x: float, y: float) -> Any:
		return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', 2.85, 1.20), S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))

	return S(
		'footprint', 'FILTER-SMD_B82793C', S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', 'TDK B82793C0105N265 1mH 700mA bifilar SMD CMC 7.1x6.0x4.8mm (LCSC C2662459, IND0163-B)'),
		fp_text('Reference', 'REF**', 0, 0, 'F.SilkS'),
		fp_text('Value', 'B82793C0105N265', 0, 3.8, 'F.Fab'),
		S('attr', Sym('smd')),
		rect(-3.55, -3.00, 3.55, 3.00, 'F.Fab', 0.1),
		line(-3.55, -3.00, 3.55, -3.00, 'F.SilkS', 0.12),
		line(-3.55, 3.00, 3.55, 3.00, 'F.SilkS', 0.12),
		S('fp_circle', S('center', -2.8, -2.4), S('end', -2.6, -2.4), S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')),
		rect(-5.30, -3.25, 5.30, 3.25, 'F.CrtYd', 0.05),
		smd('1', -3.675, -1.25),
		smd('2', 3.675, -1.25),
		smd('3', 3.675, 1.25),
		smd('4', -3.675, 1.25),
	)



def drum_fp(S: Any, Sym: Any, name: str, dia: float, pad: float, descr: str) -> Any:  # ラジアルリードのドラムコア。仕様書の寸法: リード径 0.6±0.1、ピッチ 3.0±0.5
	def fp_text(kind: str, text: str, x: float, y: float, layer: str) -> Any:
		return S('property', kind, text, S('at', x, y, 0), S('layer', layer), S('effects', S('font', S('size', 0.8, 0.8), S('thickness', 0.12))))

	def circle(r: float, layer: str, w: float) -> Any:
		return S('fp_circle', S('center', 0, 0), S('end', r, 0), S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))

	def tht(num: str, x: float) -> Any:
		return S('pad', num, Sym('thru_hole'), Sym('circle'), S('at', x, 0), S('size', pad, pad), S('drill', 0.9), S('layers', '*.Cu', '*.Mask'))

	return S(
		'footprint', name, S('version', 20241229), S('generator', 'pcbnew'), S('generator_version', '9.0'), S('layer', 'F.Cu'),
		S('descr', descr),
		fp_text('Reference', 'REF**', 0, -2.2, 'F.SilkS'),
		fp_text('Value', name, 0, 2.2, 'F.Fab'),
		S('attr', Sym('through_hole')),
		circle(dia / 2, 'F.Fab', 0.1),
		circle(dia / 2, 'F.SilkS', 0.12),
		circle(dia / 2 + 0.25, 'F.CrtYd', 0.05),
		tht('1', -1.5),
		tht('2', 1.5),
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
		xrefd25_sym(S, Sym),
		cmc_sym(S, Sym),
		ic_sym(S, Sym, 'HUSB238', 'U', 'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.58x2.35mm', 'USB PD sink controller, VSET open=20V max, ISET GND=1.25A min (LCSC C7471904)', [('1', 'VIN', 'power_in', 0), ('2', 'DP', 'bidirectional', 2), ('3', 'DM', 'bidirectional', 4), ('4', 'CC1', 'bidirectional', 6), ('5', 'CC2', 'bidirectional', 8)], [('10', 'GATE', 'open_collector', 0), ('8', 'VSET', 'input', 2), ('9', 'ISET', 'input', 4), ('6', 'SDA', 'bidirectional', 6), ('7', 'SCL', 'input', 7), ('11', 'GND', 'power_in', 9)], ds='https://jlcpcb.com/partdetail/C7471904'),
		ic_sym(S, Sym, 'XL6008E1', 'U', 'board:TO-252-5_XL6008E1', '3.6-32V 400kHz 3A integrated-switch boost converter, Pin6 tab = SW (LCSC C73012)', [('4', 'VIN', 'power_in', 0), ('2', 'EN', 'input', 2), ('1', 'GND', 'power_in', 4)], [('3', 'SW', 'output', 0), ('6', 'TAB_SW', 'passive', 2), ('5', 'FB', 'input', 4)], w=5, ds='https://jlcpcb.com/partdetail/C73012'),
	)
	with open(os.path.join(out, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(lib) + '\n')
	pretty = os.path.join(out, 'board.pretty')
	os.makedirs(pretty, exist_ok=True)
	with open(os.path.join(pretty, 'XR_XREFD25-S251005.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(xrefd25_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'FILTER-SMD_B82793C.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(cmc_fp(S, Sym)) + '\n')
	drums = (('L_Drum_D7.0_P3.0', 7.0, 1.8, 'XR6*8-2R2M-L radial drum inductor D7.0 max H11 max, lead 0.6mm, pitch 3.0mm (LCSC C5875541)'), ('L_Drum_D8.0_P3.0', 8.0, 1.5, 'Fenghua VLU0608-152K radial drum inductor D8.0 max H11 max, lead 0.6mm, pitch 3.0mm, small pads for HV spacing (LCSC C72614)'))
	for name, dia, pad, descr in drums:
		with open(os.path.join(pretty, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
			fh.write(dump(drum_fp(S, Sym, name, dia, pad, descr)) + '\n')
	with open(os.path.join(pretty, 'TO-252-5_XL6008E1.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(xl6008_fp(S, Sym)) + '\n')
	with open(os.path.join(pretty, 'ScrewTerminal_M3_Pad6.0.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
		fh.write(dump(m3_pad_fp(S, Sym)) + '\n')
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
	f_h2 = 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
	s = schlib.Sheet('C_control', 'control.kicad_sch', 'A4', 'plasmatoy board08 C: 分配基板 (V+ ジャンパ x3、7点)', (
		'P から受けた V+/GND を 3 枚の共振基板へ分配 (各系統 V+ ジャンパ J210/J220/J230)',
		'board08 の共振基板は同期の入出力を持たないので、board07 の J202 (OUT/IN パッチ) は載せない',
		'5 ピンは V+, -, GND, -, V+ の対称配置 (逆挿し安全・P-R 直結試験にも対応)'))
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
		j = s.sym('Connector:Conn_01x05_Socket', 'J%d1' % n, 'V+,-,GND,-,V+ (F)', at=(64, y), fp=f_s5, rp=(0.5, -3.8), vp=(0, 3.8))
		w(jp['2'], (35, jp['2'][1]), (35, y + 1), (44, y + 1), (44, j['1'][1]), (54, j['1'][1]), (54, j['5'][1]))
		for pin in ('1', '5'):
			w((54, j[pin][1]), j[pin])
		s.label('V%d' % n, (46, j['1'][1]))
		w(j['3'], (59, y))
		s.gnd((59, y), rot=270)
		s.nc(j['2'], j['4'])
		s.text('共振基板 %d へ' % n, (67, y), 1.4)

	s.text('V+ ジャンパを抜くと、その系統の共振基板だけ止まる', (8, 36), 1.25)
	s.shift(4, 4)
	return s


def resonant(schlib: Any) -> Any:
	f_r = 'Resistor_SMD:R_0603_1608Metric'
	f_c = 'Capacitor_SMD:C_0603_1608Metric'
	f_c12 = 'Capacitor_SMD:C_1206_3216Metric'
	f_sod = 'Diode_SMD:D_SOD-123'
	f_sot = 'Package_TO_SOT_SMD:SOT-23'
	f_l1 = 'board:L_Drum_D7.0_P3.0'
	f_lh = 'board:L_Drum_D8.0_P3.0'
	f_h5 = 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'
	f_hv = 'board:ScrewTerminal_M3_Pad6.0'
	s = schlib.Sheet('resonant', 'resonant.kicad_sch', 'A3', 'plasmatoy board08 1/2/3: 自励共振 (21点/枚)', (
		'損失込みの resonance80.py で 1157 Vrms / 12.0 W / 84.1% / 317 kHz',
		'T1 二次は 183 Vrms。L2-L5 と 管 + C5 の直列共振で約 1.2 kV',
		'帰還は C5 の帰りの 1:1 CT (T2)。IC 0 個。消灯時の電圧制限なし'))
	w = s.wire
	vy, gy = 14, 68
	bx, qg = 44, 58
	gn_y, vg_y, gp_y = 22, 32, 42

	j1 = s.sym('Connector_Generic:Conn_01x05', 'J1', 'V+,-,GND,-,V+', at=(14, 30), mirror='y', fp=f_h5, rp=(-1, -3.8), vp=(1, 3.8))
	for pin in ('1', '5'):
		w(j1[pin], (22, j1[pin][1]))
	w((22, j1['5'][1]), (22, vy))
	s.nc(j1['2'], j1['4'])
	s.label('V+', (24, vy))
	s.pwr('PWR_FLAG', (25, vy))
	w(j1['3'], (19, 30), (19, gy), (130, gy))
	s.label('GND', (23, gy))
	s.pwr('PWR_FLAG', (21, gy))

	c1 = vert(s, 'Device:C', 'C1', '4.7u 50V', (28, 16), f_c12)
	w((28, vy), c1['1'])
	w(c1['2'], (28, gy))

	r1 = vert(s, 'Device:R', 'R1', '10k', (bx, 16), f_r)  # しきい値追従バイアス: R1 - Q3 (N ダイオード接続) - Q4 (P ダイオード接続) - R2
	w((bx, vy), r1['1'])
	q3 = s.sym('Transistor_FET:2N7002', 'Q3', 'AO3400A', pin=('3', (bx, gn_y + 3)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	w(r1['2'], (bx, gn_y), q3['3'])
	w(q3['1'], (q3['1'][0], gn_y))
	w(q3['2'], (bx, vg_y))
	q4 = s.sym('Transistor_FET:AO3401A', 'Q4', 'AO3401A', mirror='x', pin=('2', (bx, vg_y + 3)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	w((bx, vg_y), q4['2'])
	w(q4['3'], (bx, gp_y))
	w(q4['1'], (q4['1'][0], gp_y))
	r2 = vert(s, 'Device:R', 'R2', '10k', (bx, gp_y + 2), f_r)
	w((bx, gp_y), r2['1'])
	w(r2['2'], (bx, gy))
	c2 = vert(s, 'Device:C', 'C2', '100n', (bx - 7, gn_y + 3.5), f_c)
	w((bx - 7, gn_y), c2['1'])
	w(c2['2'], (bx - 7, vg_y))
	c3 = vert(s, 'Device:C', 'C3', '100n', (bx - 7, vg_y + 3.5), f_c)
	w((bx - 7, vg_y), c3['1'])
	w(c3['2'], (bx - 7, gp_y))
	w((bx - 7, vg_y), (bx, vg_y))
	s.label('VG', (bx - 5, vg_y))

	q1 = s.sym('Transistor_FET:2N7002', 'Q1', 'AO3400A', pin=('1', (qg, gn_y)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	q2 = s.sym('Transistor_FET:AO3401A', 'Q2', 'AO3401A', mirror='x', pin=('1', (qg, gp_y)), fp=f_sot, rp=(3.0, -0.6), vp=(3.5, 0.8))
	w((bx - 7, gn_y), q1['1'])
	w((bx - 7, gp_y), q2['1'])
	s.label('GN', (50, gn_y))
	s.label('GP', (50, gp_y))
	qx = q1['3'][0]
	w((22, vy), (qx, vy))
	w(q1['3'], (qx, vy))
	w(q1['2'], (qx, vg_y), q2['2'])
	w(q2['3'], (qx, gy))

	d1 = s.sym('Device:D_Zener', 'D1', 'BZT52C3V3', rot=180, pin=('2', (46, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))  # ゲート振幅を ±(3.3 V + 順方向) に抑える背中合わせのツェナー
	d2 = s.sym('Device:D_Zener', 'D2', 'BZT52C3V3', rot=0, pin=('1', (52, vg_y)), fp=f_sod, rp=(0, -1.5), vp=(0, 1.5))
	w((bx, vg_y), d1['2'])
	w(d1['1'], d2['1'])
	w(d2['2'], (qx, vg_y))
	s.label('Z', (50, vg_y))

	t2 = s.sym('board:B82793C0105N265', 'T2', 'B82793C0105N265', at=(73, 47), mirror='y', fp='board:FILTER-SMD_B82793C', rp=(0, -3.4), vp=(-1.6, 3.6))  # 帰還 CT: 一次 1-2 が C5 の帰り、二次 4-3 が SW-VG 間
	w((bx, vg_y + 2.5), (68, vg_y + 2.5), (68, t2['3'][1]), t2['3'])  # VG は SW の縦線を 1 回またぐ (接続なし)
	w((t2['4'][0], vg_y), t2['4'])
	w(t2['2'], (t2['2'][0], gy))

	l1 = horiz(s, 'Device:L', 'L1', '2.2u 5A', (74, vg_y), f_l1)
	w((qx, vg_y), l1['1'])
	s.label('SW', (62, vg_y))
	t1 = s.sym('board:XREFD25-S251005', 'T1', 'XREFD25-S251005', at=(92, vg_y + 1), fp='board:XR_XREFD25-S251005', rp=(-1.5, -5.4), vp=(-1.5, -4.3))
	w(l1['2'], t1['4'])
	w((87, vg_y), (87, t1['5'][1]), t1['5'])  # 一次の巻き始め 5,4 番を並列
	s.label('SL', (81, vg_y))
	w(t1['3'], (87, t1['3'][1]), (87, t1['2'][1]), t1['2'])  # 一次の巻き終わり 3,2 番を並列
	c4 = vert(s, 'Device:C', 'C4', '100n C0G', (87, 38), f_c12)  # 直流阻止。C0G にして誘電損を抑える
	w((87, t1['2'][1]), c4['1'])
	s.label('X', (87, 37))
	w(t1['9'], (98, t1['9'][1]), (98, t1['7'][1]), t1['7'])  # N3 と N1 を直列に (7 番 - 9 番)
	s.label('MID', (98, vg_y + 1))
	w(t1['6'], (99, t1['6'][1]), (99, gy))
	w(c4['2'], (87, 46), (99, 46))

	hy_ = t1['10'][1]
	w(t1['10'], (102, hy_))
	s.label('H0', (98, hy_))
	prev = (102, hy_)
	for i in range(4):  # 高圧側の直列インダクタ 4 個。1 個あたり点灯時 約 420 Vpk
		l = horiz(s, 'Device:L', 'L%d' % (i + 2), '1.5m 0.15A', (102 + 6 * i, hy_), f_lh)
		w(prev, l['1'])
		prev = l['2']
		if i < 3:
			w(prev, (108 + 6 * i, hy_))
			s.label('H%d' % (i + 1), (106 + 6 * i, hy_))
			prev = (108 + 6 * i, hy_)
	j2 = s.sym('Connector_Generic:Conn_01x01', 'J2', 'HV', at=(136, hy_), fp=f_hv, rp=(0.5, -1.5), vp=(2.0, 0), bom=False)
	w(prev, j2['1'])
	s.label('HV', (130, hy_))
	c5 = vert(s, 'Device:C', 'C5', '12p 2kV', (127, hy_ + 3), f_c12)  # 管と並列の共振容量。帰りの電流を T2 で拾う
	w((127, hy_), c5['1'])
	w(c5['2'], (127, 60), (79, 60), (79, t2['1'][1]), t2['1'])
	s.label('HY', (110, 60))
	j3 = s.sym('Connector_Generic:Conn_01x01', 'J3', 'HV GND', at=(136, 64), fp=f_hv, rp=(0.5, -1.5), vp=(3.2, 0), bom=False)
	w(j3['1'], (130, 64), (130, gy))

	s.text('しきい値追従バイアス (R1-Q3-Q4-R2) + 相補ハーフブリッジ\nIC 0 個。ゲートは T2 の二次が VG を基準に SW を振る', (36, 9.5), 1.3)
	s.text('T1: 一次 6T (4 本並列)、二次 81T+38T=119T を直列\n点灯時の二次 183 Vrms (一次-二次耐圧 AC 1000 V)', (82, 21), 1.25)
	s.text('L2-L5: 1.5 mH x4 の直列 (点灯時 約 420 Vpk/個)\nC5 12 pF 2 kV + 管の容量と 317 kHz で共振', (104, 24.5), 1.25)
	s.text('消灯時は制限なし: 計算上 6 kVrms まで上がる\n(点灯すれば 1157 Vrms / 12.0 W / 84.1%)', (106, 40), 1.25)
	s.text('T2: 1 mH 1:1 CT (C5 の帰り 45 mA を拾う)', (80.5, 53), 1.2)
	s.shift(-2, 2)
	return s


def root(schlib: Any, sheets: list[tuple[str, str, str]]) -> Any:
	s = schlib.Sheet('root', 'board.kicad_sch', 'A4', 'plasmatoy board08 全体図 (損失込み・84%・88点)', (
		'100x100 mm 以内のフォーク形状面付け (ミシン目は C 境界のみ、他は全切断)',
		'P: XL6008E1+HUSB238+SW (18点) / C: 分配 (7点) / R1-3: T1 + L2-L5 + CT (21点x3)',
		'検証: design/power80.py, resonance80.py, sim/check.py (test/ は board07 と同一)'))
	boxes = {'P_power': ((12, 26), (20, 16)), 'C_control': ((44, 14), (20, 44)), 'R1': ((78, 14), (22, 11)), 'R2': ((78, 30.5), (22, 11)), 'R3': ((78, 47), (22, 11))}
	for page, (name, file, suid) in enumerate(sheets, 2):
		at, size = boxes[name]
		s.add_sheet(name, file, suid, at, size, str(page), s.uuid)
	s.text('最小給電回路 P (18点)\n\nUSB-C (右端)\nHUSB238 最大20V交渉\nSW101 + AO3401A x2\nXL6008E1 19.34V昇圧\n20V時 SS54 自動素通し', (13, 28.5), 1.25)
	s.text('分配基板 C\n(7 点構成)\n\nV+ / GND 3 系統分配\nV+ ジャンパ x3', (45, 28), 1.3)
	for i, y in enumerate((14, 30.5, 47)):
		s.text('317kHz 自励共振 %d (21点)\nT1 + 1.5mH x4 + C5 12pF\n点灯 1157 Vrms / 12.0 W\n効率 84.1%% (損失込み)' % (i + 1), (79, y + 3.5), 1.2)
		s.line((64, y + 5), (78, y + 5))
		s.text('J2%d1 - J%d01\nV+, -, GND, -, V+' % (i + 1, i + 3), (64.5, y + 7.5), 1.15)
		s.line((100, y + 5), (104, y + 5))
		s.text('HV %d' % (i + 1), (101, y + 7), 1.2)
	s.line((32, 34), (44, 34))
	s.text('J102 - J201\nV+, -, GND, -, V+', (32.5, 36.5), 1.2)
	s.line((6, 34), (12, 34))
	s.text('USB-C', (6, 33), 1.4)
	s.text('面付け (board.kicad_pcb, 100.0 x 100.0 mm フォーク形状):\n  C 1 1 1\n  C 2 2 2\n  C 3 3 3\n  C P P P\n※ C は 14 mm 幅、共振基板は 84 x 27.4 mm x3、給電基板は 84 x 13 mm', (12, 66), 1.4)
	return s


if __name__ == '__main__':
	main()
