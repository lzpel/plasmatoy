"""Debug helper: flood-fill what a Power-class net can reach from one pad (freshly placed board).

    <kicad python> gen/dbgreach.py NET REF.PIN x1 y1 x2 y2
'*' reachable, '.' free but not reached, '#' not allowed for this net, 'T' target pad cells
"""
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_pcb as g
from router import Router, G, PAD, NECK

name, start = sys.argv[1], sys.argv[2]
x1, y1, x2, y2 = map(float, sys.argv[3:7])
board = pcbnew.LoadBoard(g.PCB)
classes = {p['pattern']: p['netclass'] for p in json.load(open(g.PRO, encoding='utf-8'))['net_settings']['netclass_patterns']}
r = Router(board, g.OX, g.OY, g.board_rects(), classes, lambda n: True)
net = r.netid[name]
pads = r.pads[net]
cls = classes.get(name, 'Default')
print('class', cls, 'pads', [(p['ref'], p['num'], round(p['cx'], 2), round(p['cy'], 2)) for p in pads])
neck = set()
rr = int(NECK / G)
for p in pads:
    i, j = r.ij(p['cx'], p['cy'])
    for l in (0, 1):
        for dj in range(-rr, rr + 1):
            for di in range(-rr, rr + 1):
                neck.add(r.idx(l, i + di, j + dj))
fn, fw = r.flat['n'], r.flat['w']
if cls == 'Power':
    ok = lambda q: (fw[q] == 0 or fw[q] == net) or ((fn[q] == 0 or fn[q] == net) and q in neck)
else:
    ok = lambda q: fn[q] == 0 or fn[q] == net
src = None
tgt = set()
for p in pads:
    acc = r.access(net, p, 'n')
    print(p['ref'], p['num'], 'access cells', len(acc))
    if '%s.%s' % (p['ref'], p['num']) == start:
        src = acc
    else:
        tgt |= set(acc)
seen = set(src)
stack = list(src)
while stack:
    q = stack.pop()
    for off in (1, -1, r.nx, -r.nx):
        nq = q + off
        if nq not in seen and ok(nq):
            seen.add(nq)
            stack.append(nq)
print('reached', len(seen), 'target hit', bool(seen & tgt))
y = y1
while y <= y2 + 1e-9:
    row = ''
    x = x1
    while x <= x2 + 1e-9:
        i, j = r.ij(x, y)
        q = r.idx(0, i, j)
        row += 'T' if q in tgt else ('*' if q in seen else ('.' if ok(q) else '#'))
        x += G
    print('%5.2f %s' % (y, row))
    y += G
