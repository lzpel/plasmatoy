"""Debug helper: print the router's obstacle map around a region (panel mm).

    <kicad python> gen/gen_pcb.py place          (the map is built from an unrouted board)
    <kicad python> gen/dbgmap.py x1 y1 x2 y2 [n|w] [layer]
'.' free, '#' blocked, letters = cells owned by a net (same letter = same net)
"""
import json
import sys
import os

import pcbnew
from pcbnew import ToMM

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_pcb as g
from router import Router, G, PAD

x1, y1, x2, y2 = map(float, sys.argv[1:5])
k = sys.argv[5] if len(sys.argv) > 5 else 'n'
layer = int(sys.argv[6]) if len(sys.argv) > 6 else 0
board = pcbnew.LoadBoard(g.PCB)
classes = {p['pattern']: p['netclass'] for p in json.load(open(g.PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
r = Router(board, g.OX, g.OY, g.board_rects(), classes)
names = {}
for fp in board.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        cx, cy = ToMM(bb.GetCenter().x) - g.OX, ToMM(bb.GetCenter().y) - g.OY
        if x1 <= cx <= x2 and y1 <= cy <= y2:
            print('%-6s %-3s (%6.2f,%6.2f) %4.2fx%4.2f %s' % (fp.GetReference(), p.GetNumber(), cx, cy,
                                                           ToMM(bb.GetWidth()), ToMM(bb.GetHeight()), p.GetNetname()))
m = r.m[k][layer]
sym = {}
y = y1
print('     ' + ''.join('%d' % (int(x1 + i * G) % 10) if abs((x1 + i * G) % 1) < 1e-6 else ' ' for i in range(int((x2 - x1) / G) + 1)))
while y <= y2 + 1e-9:
    row = ''
    x = x1
    while x <= x2 + 1e-9:
        i, j = r.ij(x, y)
        v = m[j, i]
        if v == 0:
            row += '.'
        elif v < 0:
            row += '#'
        else:
            row += sym.setdefault(v, chr(ord('a') + len(sym) % 26))
        x += G
    print('%5.2f %s' % (y, row))
    y += G
for v, c in sym.items():
    print(c, r.netname[v])
