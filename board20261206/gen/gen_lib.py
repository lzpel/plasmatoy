"""Project-local library: Coilcraft FL2810-1L CCFL transformer (symbol + footprint).

Land pattern from Coilcraft document 293 "Package 4".
"""
import os
from sexp import S, Sym, dump

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)


def font(hide=False):
    e = S('effects', S('font', S('size', 1.27, 1.27)))
    if hide:
        e.append(S('hide', Sym('yes')))
    return e


def prop(name, value, x, y, hide=False):
    return S('property', name, value, S('at', x, y, 0), font(hide))


def stroke():
    return S('stroke', S('width', 0), S('type', Sym('default')))


def pin(num, name, x, y, ang):
    return S('pin', Sym('passive'), Sym('line'), S('at', x, y, ang), S('length', 5.08),
             S('name', name, font()), S('number', num, font()))


def symbol():
    g = S('symbol', 'FL2810-1L_0_1')
    for y in (5.08, 2.54, 0, -2.54):
        g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54),
                   stroke(), S('fill', S('type', Sym('none')))))
        g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y),
                   stroke(), S('fill', S('type', Sym('none')))))
    for x in (-0.508, 0.508):
        g.append(S('polyline', S('pts', S('xy', x, 5.08), S('xy', x, -5.08)), stroke(),
                   S('fill', S('type', Sym('none')))))
    p = S('symbol', 'FL2810-1L_1_1',
          pin('2', 'PRI_A', -7.62, 5.08, 0),
          pin('3', 'PRI_CT', -7.62, 0, 0),
          pin('4', 'PRI_B', -7.62, -5.08, 0),
          pin('7', 'SEC_HV', 7.62, 5.08, 180),
          pin('6', 'SEC_LO', 7.62, -5.08, 180))
    return S('symbol', 'FL2810-1L',
             S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))),
             S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')),
             prop('Reference', 'T', 0, 7.62),
             prop('Value', 'FL2810-1L', 0, -7.62),
             prop('Footprint', 'board:Coilcraft_FL2810', 0, 0, True),
             prop('Datasheet', '', 0, 0, True),
             prop('Description', 'CCFL transformer 1:100, full-bridge, 35 uH primary, 1500 Vrms secondary (Coilcraft document 293)', 0, 0, True),
             g, p)


def pad(num, x, y):
    return S('pad', num, Sym('smd'), Sym('rect'), S('at', x, y), S('size', 1.9, 0.76),
             S('layers', 'F.Cu', 'F.Paste', 'F.Mask'))


def fp_text(kind, text, x, y, layer):
    return S('property', kind, text, S('at', x, y, 0), S('layer', layer),
             S('effects', S('font', S('size', 1, 1), S('thickness', 0.15))))


def rect(x1, y1, x2, y2, layer, w):
    return S('fp_rect', S('start', x1, y1), S('end', x2, y2),
             S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))


def footprint():
    X = 15.6075          # pad column centre: (32.89 + 29.54) / 4
    f = S('footprint', 'Coilcraft_FL2810', S('version', 20241229), S('generator', 'pcbnew'),
          S('generator_version', '9.0'), S('layer', 'F.Cu'),
          S('descr', 'Coilcraft FL2810 CCFL transformer, package 4 (document 293)'),
          fp_text('Reference', 'REF**', 0, -6.6, 'F.SilkS'),
          fp_text('Value', 'FL2810-1L', 0, 6.6, 'F.Fab'),
          S('attr', Sym('smd')),
          rect(-13.975, -5.105, 13.975, 5.105, 'F.Fab', 0.1),
          rect(-14.1, -5.25, 14.1, 5.25, 'F.SilkS', 0.12),
          rect(-17.0, -5.6, 17.0, 5.6, 'F.CrtYd', 0.05))
    # pin 1 marker
    f.append(S('fp_circle', S('center', 17.4, 4.0), S('end', 17.6, 4.0),
               S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))
    for i in range(6):                       # pins 1..6, pin 1 at the bottom (+y in KiCad)
        f.append(pad(str(i + 1), X, 4.0 - 1.6 * i))
    f.append(pad('7', -X, -3.05))
    f.append(pad('8', -X, 1.60))
    f.append(pad('9', -X, 3.05))
    return f


def main():
    lib = S('kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'),
            S('generator_version', '9.0'), symbol())
    with open(os.path.join(OUT, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(dump(lib) + '\n')
    os.makedirs(os.path.join(OUT, 'board.pretty'), exist_ok=True)
    with open(os.path.join(OUT, 'board.pretty', 'Coilcraft_FL2810.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(dump(footprint()) + '\n')
    with open(os.path.join(OUT, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.kicad_sym")(options "")(descr "plasmatoy project symbols"))\n)\n')
    with open(os.path.join(OUT, 'fp-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.pretty")(options "")(descr "plasmatoy project footprints"))\n)\n')


if __name__ == '__main__':
    main()
