"""Compare the generated netlist with the reference netlists of the first (label-wired) design."""
import re, sys, subprocess, os
import xml.etree.ElementTree as ET

def nets(path):
    r = ET.parse(path).getroot()
    comps = {c.get('ref'): (c.findtext('value'), c.findtext('footprint')) for c in r.find('components')}
    ns = {}
    for n in r.find('nets'):
        ns[n.get('name')] = frozenset(x.get('ref') + '.' + x.get('pin') for x in n)
    return comps, ns

def ren(ref, idx):
    m = re.match(r'([A-Z]+)(\d+)$', ref)
    return m.group(1) + str(idx * 100 + int(m.group(2)))

gold_dir, new = sys.argv[1], sys.argv[2]
comps, got = nets(new)
got_sets = {s for s in got.values() if len(s) > 1}
exp = set()
PICO = {'4': '21', '5': '22', '6': '24', '7': '25', '9': '26', '10': '27', '11': '29', '1': '16', '2': '17'}
TR = {'1': '2', '2': '4', '3': '7', '4': '6'}
for name, idxs in (('power', [1]), ('control', [2]), ('resonant', [3, 4, 5])):
    _, g = nets(os.path.join(gold_dir, name + '.xml'))
    for idx in idxs:
        d = {}
        for nn, pins in g.items():
            for p in pins:
                ref, pin = p.split('.')
                if name == 'control' and ref == 'U1' and pin in PICO:
                    pin = PICO[pin]
                if name == 'resonant' and ref == 'T1':
                    pin = TR[pin]
                tgt = nn
                if name == 'control' and ref in ('C16', 'C17', 'C18') and pin == '2':
                    tgt = 'GND'
                d.setdefault(tgt, set()).add(ren(ref, idx) + '.' + pin)
        for nn, pins in d.items():
            if len(pins) > 1:
                exp.add(frozenset(pins))
ok = True
for s in sorted(exp - got_sets, key=sorted):
    ok = False
    print('MISSING ', ' '.join(sorted(s)))
for s in sorted(got_sets - exp, key=sorted):
    ok = False
    name = [k for k, v in got.items() if v == s][0]
    print('EXTRA   ', name, ':', ' '.join(sorted(s)))
print('components:', len(comps), 'nets(>1 pin):', len(got_sets), 'expected:', len(exp), 'OK' if ok else 'MISMATCH')
nofp = [r for r, (v, f) in comps.items() if not f]
print('no footprint:', nofp)
