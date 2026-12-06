"""Project-local library: XR XRSUTFEE16-H1 step-up transformer (symbol + footprint).

Dimensions and winding starts from the maker's specification sheet (LCSC C49451311).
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
    name = 'XRSUTFEE16-H1'
    g = S('symbol', name + '_0_1')
    for y in (5.08, 2.54, 0, -2.54):
        g.append(S('arc', S('start', -2.54, y), S('mid', -1.27, y - 1.27), S('end', -2.54, y - 2.54),
                   stroke(), S('fill', S('type', Sym('none')))))
        g.append(S('arc', S('start', 2.54, y - 2.54), S('mid', 1.27, y - 1.27), S('end', 2.54, y),
                   stroke(), S('fill', S('type', Sym('none')))))
    for x in (-0.508, 0.508):
        g.append(S('polyline', S('pts', S('xy', x, 5.08), S('xy', x, -5.08)), stroke(),
                   S('fill', S('type', Sym('none')))))
    for x in (-3.3, 3.3):                    # winding starts: pins 1 and 8
        g.append(S('circle', S('center', x, -3.81), S('radius', 0.3), stroke(), S('fill', S('type', Sym('outline')))))
    p = S('symbol', name + '_1_1',
          pin('4', 'PRI_CT', -7.62, 5.08, 0),
          pin('6', 'PRI_2', -7.62, 0, 0),
          pin('1', 'PRI_1', -7.62, -5.08, 0),
          pin('11', 'SEC_HV', 7.62, 5.08, 180),
          pin('8', 'SEC_LO', 7.62, -5.08, 180))
    return S('symbol', name,
             S('pin_names', S('offset', 1.016), S('hide', Sym('yes'))),
             S('exclude_from_sim', Sym('no')), S('in_bom', Sym('yes')), S('on_board', Sym('yes')),
             prop('Reference', 'T', 0, 7.62),
             prop('Value', name, 0, -7.62),
             prop('Footprint', 'board:XR_XRSUTFEE16-H1', 0, 0, True),
             prop('Datasheet', 'https://jlcpcb.com/partdetail/C49451311', 0, 0, True),
             prop('Description', 'EE16 step-up transformer 12T+12T : 1350T, 28-45 uH per half primary (XR, LCSC C49451311)', 0, 0, True),
             g, p)


def pad(num, x, y, dia, shape='circle'):
    return S('pad', num, Sym('thru_hole'), Sym(shape), S('at', x, y), S('size', dia, dia), S('drill', 1.2),
             S('layers', '*.Cu', '*.Mask'))


def fp_text(kind, text, x, y, layer):
    return S('property', kind, text, S('at', x, y, 0), S('layer', layer),
             S('effects', S('font', S('size', 1, 1), S('thickness', 0.15))))


def rect(x1, y1, x2, y2, layer, w):
    return S('fp_rect', S('start', x1, y1), S('end', x2, y2),
             S('stroke', S('width', w), S('type', Sym('solid'))), S('fill', Sym('no')), S('layer', layer))


def footprint():
    """Top view.  The datasheet draws the pin side, so the pin order is mirrored here:
    pins 1..6 run down the left column, 12..7 down the right one (pitch 2.5, columns 12.4 apart).
    The outer pins are symmetric; a second hole for pin 4 keeps the part fitting (with the two halves of the
    primary and the ends of the secondary both swapped, i.e. the same polarity) if that reading is wrong."""
    X = 6.2
    f = S('footprint', 'XR_XRSUTFEE16-H1', S('version', 20241229), S('generator', 'pcbnew'),
          S('generator_version', '9.0'), S('layer', 'F.Cu'),
          S('descr', 'XR XRSUTFEE16-H1 step-up transformer, EE16, 17 x 18.2 x 14.5 mm max'),
          fp_text('Reference', 'REF**', 0, 0, 'F.SilkS'),
          fp_text('Value', 'XRSUTFEE16-H1', 0, 2, 'F.Fab'),
          S('attr', Sym('through_hole')),
          rect(-8.5, -9.1, 8.5, 9.1, 'F.Fab', 0.1),
          rect(-8.6, -9.2, 8.6, 9.2, 'F.SilkS', 0.12),
          rect(-8.75, -9.35, 8.75, 9.35, 'F.CrtYd', 0.05))
    f.append(S('fp_circle', S('center', -4.4, -6.25), S('end', -4.2, -6.25),
               S('stroke', S('width', 0.2), S('type', Sym('solid'))), S('fill', Sym('yes')), S('layer', 'F.SilkS')))
    f.append(pad('1', -X, -6.25, 1.9, 'rect'))
    f.append(pad('4', -X, 1.25, 1.9))
    f.append(pad('4', -X, -1.25, 1.9))
    f.append(pad('6', -X, 6.25, 1.9))
    f.append(pad('11', X, -3.75, 2.0))
    f.append(pad('8', X, 3.75, 2.0))
    return f


def main():
    lib = S('kicad_symbol_lib', S('version', 20241209), S('generator', 'kicad_symbol_editor'),
            S('generator_version', '9.0'), symbol())
    with open(os.path.join(OUT, 'board.kicad_sym'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(dump(lib) + '\n')
    os.makedirs(os.path.join(OUT, 'board.pretty'), exist_ok=True)
    with open(os.path.join(OUT, 'board.pretty', 'XR_XRSUTFEE16-H1.kicad_mod'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(dump(footprint()) + '\n')
    with open(os.path.join(OUT, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.kicad_sym")(options "")(descr "plasmatoy project symbols"))\n)\n')
    with open(os.path.join(OUT, 'fp-lib-table'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/board.pretty")(options "")(descr "plasmatoy project footprints"))\n)\n')


if __name__ == '__main__':
    main()
