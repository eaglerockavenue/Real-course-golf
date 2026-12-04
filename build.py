import json, math
t = open('template.html').read(); g = open('game.js').read()
data = []; meta = {}
import os
for k in ['sc', 'mp']:
    elev = open(f'elev_{k}.txt').read().strip(); data.append(f'<script type="text/plain" id="elev_{k}">\n{elev}\n</script>')
for k in ['rc', 'an', 'scv', 'scd', 'scm', 'mpr', 'mpc', 'mpk', 'lv', 'tr', 'av', 'bm', 'pv', 'ike', 'lcf', 'cc', 'mad', 'soule', 'sand', 'oak', 'deb', 'mar', 'eat', 'fuji', 'nw', 'bd', 'gc', 'ch', 'jp', 'kw', 'bt', 'pd', 'cb', 'gs', 'pg', 'mb', 'mbl']:
    geo = open(f'geo_{k}.txt').read().strip()
    data.append(f'<script type="text/plain" id="geo_{k}">\n{geo}\n</script>')
    if os.path.exists(f'elev_{k}.txt') and k != 'sc' and not k.startswith('sc') and k != 'mp':
        elev = open(f'elev_{k}.txt').read().strip(); data.append(f'<script type="text/plain" id="elev_{k}">\n{elev}\n</script>')
    holes = []
    for line in geo.split('\n'):
        if line[0] != 'H': continue
        n, par, _ = line.split(' ')[0][1:].split('/'); pts = []; x = y = 0
        for i, p in enumerate(line.split(' ')[1:]):
            a, b = map(int, p.split(','))
            if i == 0: x, y = a, b
            else: x += a; y += b
            pts.append((x, y))
        L = sum(math.hypot(pts[i][0]-pts[i-1][0], pts[i][1]-pts[i-1][1]) for i in range(1, len(pts)))
        holes.append((int(n), int(par), round(L * 1.09361)))
    holes.sort(); meta[k] = [[p, y] for _, p, y in holes]
g = g.replace("/* ---------------- courses ---------------- */", "/* ---------------- courses ---------------- */\nconst HOLE_META = " + json.dumps(meta, separators=(',', ':')) + ";")
for name, three in [('index.html', 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'), ('test.html', 'node_modules/three/build/three.min.js')]:
    out = t.replace('__THREE__', three).replace('__DATA__', '\n'.join(data)).replace('__GAME__', g)
    open(name, 'w').write(out)
print('built', len(out), {k: len(v) for k, v in meta.items()})
