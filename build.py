import json, math, re
t = open('template.html').read(); g = open('game.js').read()
data = []; meta = {}
import os
# each course ships ONE data file, data/<key>.json (key = src course for shared layouts): its map (geo, per course),
# elevation and the small asset json (far ring heights, trees, mid ring, green detail). Fewer files keeps the
# artifact under its 512-file cap. The source files stay in the repo (geo_K.txt, elev_K.txt, assets/K_*.json).
os.makedirs('data', exist_ok=True)
def ship(name):
    return open(name).read().strip()
for k in ['rc', 'an', 'scv', 'scd', 'scm', 'mpr', 'mpc', 'mpk', 'lv', 'tr', 'av', 'bm', 'pv', 'ph', 'ike', 'lcf', 'cc', 'mad', 'soule', 'sand', 'oak', 'deb', 'mar', 'eat', 'fuji', 'nw', 'bd', 'gc', 'ch', 'jp', 'kw', 'bt', 'pd', 'cb', 'gs', 'pg', 'mb', 'mbl', 'rh', 'sr', 'cx', 'ta', 'bs', 'tps', 'tpn', 'stc', 'spy', 'pb', 'yd', 'dc', 'pt', 'pgw', 'dwf', 'pwm', 'srk', 'nik', 'hmo', 'lpg', 'ann', 'prn', 'ehl', 'wss', 'lan', 'pfz', 'omd', 'ovi', 'lid', 'bhg', 'cas', 'psn', 'pwf', 'psu', 'spb', 'orc', 'cyp', 'iwc', 'lof', 'phs', 'wvg', 'wkp', 'bnh', 'ppy', 'prg', 'wkc', 'wcm', 'tnm', 'byn', 'bkh', 'vcm', 'srl', 'sbs', 'azn']:
    geo = ship(f'geo_{k}.txt')
    if os.path.exists(f'elev_{k}.txt') and k != 'sc' and not k.startswith('sc') and k != 'mp':
        ship(f'elev_{k}.txt')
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
# one pack per source key
SRC = dict(re.findall(r"\n  ([a-z0-9]+): \{[^\n]*?src: '([a-z0-9]+)'", g))
packs = {}
for k in meta:
    s = SRC.get(k, k); packs.setdefault(s, []).append(k)
want = set()
for s, ks in packs.items():
    P = {'geo': {k: ship(f'geo_{k}.txt') for k in ks}, 'elev': ship(f'elev_{s}.txt')}
    for part in ('far', 'trees', 'mid', 'greens'):
        f = f'assets/{s}_{part}.json'
        if os.path.exists(f): P[part] = json.load(open(f))
    assert 'far' in P and 'trees' in P, s
    out_s = json.dumps(P, separators=(',', ':')); fn = f'data/{s}.json'; want.add(f'{s}.json')
    if not os.path.exists(fn) or open(fn).read() != out_s: open(fn, 'w').write(out_s)
    import gzip, base64; zs = json.dumps({'z': base64.b64encode(gzip.compress(out_s.encode(), 9, mtime=0)).decode()}, separators=(',', ':')); fp = f'data/{s}.z.json'; want.add(f'{s}.z.json')
    if not os.path.exists(fp) or open(fp).read() != zs: open(fp, 'w').write(zs)
for f in os.listdir('data'):
    if f not in want: os.remove('data/' + f)
# files a phone needs to play every course offline: [path, bytes]
import re
used = set(re.findall(r"assets/([A-Za-z0-9_.]+\.(?:jpg|png|json))", g)) | set(re.findall(r"sky: '([A-Za-z0-9_]+\.jpg)'", g))
pref = set(meta) | {'mp', 'sc'}
off = []
for f in sorted(os.listdir('assets')):
    p, _, rest = f.partition('_')
    if f in used or (p in pref and rest in ('aerial.jpg', 'far.jpg', 'mid.jpg')):
        off.append(['assets/' + f, os.path.getsize('assets/' + f)])
for f in sorted(os.listdir('cards')):
    off.append(['cards/' + f, os.path.getsize('cards/' + f)])
for f in sorted(os.listdir('heroes')) if os.path.isdir('heroes') else []:
    off.append(['heroes/' + f, os.path.getsize('heroes/' + f)])
for f in sorted(os.listdir('data')):
    if f.endswith('.z.json'): off.append(['data/' + f, os.path.getsize('data/' + f)])
off.append(['vendor/three.min.js', os.path.getsize('vendor/three.min.js')])
g = g.replace("/* ---------------- courses ---------------- */", "/* ---------------- courses ---------------- */\nconst HOLE_META = " + json.dumps(meta, separators=(',', ':')) + ";\nconst OFFLINE_FILES = " + json.dumps(off, separators=(',', ':')) + ";")
for name, three in [('index.html', 'vendor/three.min.js'), ('test.html', 'node_modules/three/build/three.min.js')]:
    out = t.replace('__THREE__', three).replace('__DATA__', '\n'.join(data)).replace('__GAME__', g)
    open(name, 'w').write(out)
print('offline files', len(off), round(sum(b for _, b in off) / 1e6, 1), 'MB'); print('built', len(out), {k: len(v) for k, v in meta.items()})
