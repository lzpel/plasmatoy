import sys
from symlib import load, pins
for lid in sys.argv[1:]:
    s = load(lid)
    print('==', lid)
    for n, (x, y, a, l, name, t, u) in sorted(pins(s).items(), key=lambda kv: (kv[1][0], -kv[1][1])):
        print(f'  {n:>4} {name:<14} ({x:7.2f},{y:7.2f}) a={a:.0f} {t} u{u}')
