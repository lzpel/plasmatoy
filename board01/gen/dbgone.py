"""Debug helper: route only the named nets on a freshly placed board and report failures.

    <kicad python> gen/gen_pcb.py place
    <kicad python> gen/dbgone.py "Net-(J210-Pin_5)" ...
"""
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_pcb as g
from router import Router

names = set(sys.argv[1:])
board = pcbnew.LoadBoard(g.PCB)
classes = {p['pattern']: p['netclass'] for p in json.load(open(g.PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
r = Router(board, g.OX, g.OY, g.board_rects(), classes, lambda n: n not in names)
failed = r.run()
print('failed:', failed)
for net, layer, x1, y1, x2, y2, w in r.tracks:
    print('  %-22s L%d (%.2f,%.2f)-(%.2f,%.2f) w=%.2f' % (r.netname[net], layer, x1, y1, x2, y2, w))
print('vias:', [(r.netname[n], x, y) for n, x, y in r.vias])
