#!/bin/sh
# usage: gen/drc.sh  (run from board20261206/) - DRC summary by type
K=~/bin/out/kicad-10.0.8-portable
export KICAD_CONFIG_HOME="$(cygpath -w $K/config)"
T="${TMPDIR:-/tmp}/board_drc.json"
$K/bin/kicad-cli.exe pcb drc --severity-all --schematic-parity --format json -o "$(cygpath -w $T)" board.kicad_pcb | head -3
python - "$(cygpath -w $T)" "$@" <<'PY'
import json, sys, collections
d = json.load(open(sys.argv[1], encoding='utf-8'))
show = sys.argv[2:]
for key in ('violations', 'unconnected_items', 'schematic_parity'):
    c = collections.Counter((v['severity'], v['type']) for v in d.get(key, []))
    print(key, dict(c))
    for v in d.get(key, []):
        if v['type'] in show or 'all' in show:
            print('  ', v['type'], '|', v['description'][:50], '|', ' ; '.join(i['description'][:60] + ' @%.1f,%.1f' % (i['pos']['x'] - 30, i['pos']['y'] - 30) for i in v['items']))
PY
