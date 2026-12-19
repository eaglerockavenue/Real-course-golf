import json, math, sys
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union, linemerge
sys.path.insert(0, '/home/claude/rc/tools')
from curve import enc

K = sys.argv[1]; MATCH = sys.argv[2]; CK = sys.argv[3] if len(sys.argv) > 3 else K
CARD = json.load(open('/home/claude/rc/tools/cards_wa.json'))[CK]
F = json.load(open(f'/home/claude/rc/{K}_feat.json'))
for f in F:
    if 'p' in f: f['p'] = [(x / 2, y / 2) for x, y in f['p']]
holes = [f for f in F if f['k'] == 'hole']
import re
mine = lambda f: bool(re.search(MATCH, f['n'] + ' ' + f.get('cn', '')))
bd = {}
for f in holes:
    if mine(f) and f['ref'].isdigit() and len(f['p']) > 1: bd.setdefault(int(f['ref']), f)
PAR = CARD['par']
SI = CARD['si']
assert sorted(bd) == list(range(1, len(PAR) + 1)), sorted(bd)
lines = [(mine(f), LineString(f['p'])) for f in holes if len(f['p']) > 1]
bdlines = [LineString(bd[n]['p']) for n in range(1, len(PAR) + 1)]

def nearest(geom):
    best = None
    for isbd, L in lines:
        d = L.distance(geom)
        if best is None or d < best[0]: best = (d, isbd)
    return best

def ring(f):
    p = f['p']
    if len(p) < 3: return None
    return p

# stitch relation member ways (outer and inner) into closed rings
rel = {}
for f in F:
    if f['k'] == 'fairway' and f.get('role'):
        rel.setdefault((f['id'], f['role']), []).append(LineString(f['p']))
polys = {'fairway': [], 'rough': []}
for (rid, role), ls in rel.items():
    m = linemerge(ls)
    parts = [m] if m.geom_type == 'LineString' else list(m.geoms)
    for g in parts:
        c = list(g.coords)
        if len(c) < 4: continue
        if c[0] != c[-1]: c.append(c[0])
        polys['fairway' if role == 'outer' else 'rough'].append(c[:-1])
for f in F:
    if f['k'] == 'fairway' and not f.get('role'): polys['fairway'].append(f['p'][:-1] if f['p'][0] == f['p'][-1] else f['p'])

out = []
def keep(pts, lim):
    g = Polygon(pts) if len(pts) > 2 else Point(pts[0])
    if not g.is_valid: g = g.buffer(0)
    d, isbd = nearest(g.centroid if g.geom_type != 'Point' else g)
    return isbd and d < lim, g

def poly_line(code, pts):
    pts = [(round(x), round(y)) for x, y in pts]
    ded = [pts[0]] + [p for i, p in enumerate(pts[1:]) if p != pts[i]]
    if len(ded) > 1 and ded[-1] == ded[0]: ded = ded[:-1]
    return enc(code, ded)

kept = {'G': [], 'B': [], 'F': [], 'R': [], 'T': [], 'P': [], 'K': [], 'W': [], 'A': []}
for n in range(1, len(PAR) + 1):
    out.append(poly_line(f'H{n}/{PAR[n-1]}/{SI[n-1]}', bd[n]['p']))
for f in F:
    k = f['k']
    if k == 'green':
        ok, g = keep(f['p'], 45)
        if ok: kept['G'].append(f['p'])
    elif k == 'bunker' and f.get('role') == 'inner':
        ok, g = keep(f['p'], 70)
        if ok: kept.setdefault('BI', []).append(f['p'])
    elif k == 'bunker':
        ok, g = keep(f['p'], 70)
        if ok: kept['B'].append(f['p'])
    elif k == 'tee':
        ok, g = keep(f['p'], 35)
        if ok: kept['T'].append(Polygon(f['p']).centroid.coords[0] if len(f['p']) > 2 else f['p'][0])
    elif k == 'pin':
        ok, g = keep(f['p'], 30)
        if ok: kept['P'].append(f['p'][0])
    elif k in ('lateral_water_hazard', 'water_hazard', 'water') and f.get('role') != 'inner' and len(f['p']) > 3:
        kept['A'].append(f['p'])
    elif k in ('cartpath', 'path') and len(f['p']) > 1:
        L = LineString(f['p'])
        if min(b.distance(L) for b in bdlines) < 60 and nearest(L.interpolate(0.5, normalized=True))[1]:
            kept['K'].append(f['p'])
for p in polys['fairway']:
    ok, g = keep(p, 60)
    if ok: kept['F'].append(p)
def keyhole(ext, holes_):
    ring_ = list(ext)
    for h in holes_:
        h = list(h)
        best = None
        for i, a in enumerate(ring_):
            for j, b in enumerate(h):
                d = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
                if best is None or d < best[0]: best = (d, i, j)
        _, i, j = best
        ring_ = ring_[:i + 1] + h[j:] + h[:j + 1] + ring_[i:]
    return ring_
inner = [Polygon(p).buffer(0) for p in polys['rough'] if len(p) > 2]
newF = []
for q in kept['F']:
    Q = Polygon(q).buffer(0)
    hs = [g for g in inner if g.area > 30 and Q.contains(g.representative_point())]
    if hs:
        D_ = Q.difference(unary_union(hs))
        if D_.geom_type == 'MultiPolygon': D_ = max(D_.geoms, key=lambda g: g.area)
        D_ = D_.simplify(0.4)
        newF.append(keyhole(list(D_.exterior.coords)[:-1], [list(r.coords)[:-1] for r in D_.interiors]))
        kept['R'].extend(list(q.exterior.coords)[:-1] for g in hs for q in (g.geoms if hasattr(g, 'geoms') else [g]))
    else: newF.append(q)
kept['F'] = newF
for f in F:
    if f['k'] == 'rough':
        pass

# boundary: everything Bandon Dunes owns, buffered, minus what sits nearer another course
allg = [b.buffer(45) for b in bdlines] + [Polygon(p).buffer(25) for c in 'GBF' for p in kept[c]]
U = unary_union(allg).buffer(10).buffer(-10)
if U.geom_type == 'MultiPolygon': U = max(U.geoms, key=lambda g: g.area)
U = U.simplify(3)
C = list(U.exterior.coords)[:-1]
out.insert(0, poly_line('C', C))
for c in 'GBFRWA':
    for p in kept[c]: out.append(poly_line(c, p))
for t in kept['T']: out.append('T ' + f'{round(t[0])},{round(t[1])}')
for t in kept['P']: out.append('P ' + f'{round(t[0])},{round(t[1])}')
for p in kept['K']: out.append(poly_line('K', p))

open('/home/claude/rc/geo_' + K + '.txt', 'w').write('\n'.join(out) + '\n')
print({c: len(v) for c, v in kept.items()}, 'C pts', len(C), 'bbox', U.bounds)

import json as _j
_j.dump([[[round(x,1),round(y,1)] for x,y in p] for p in kept.get('BI',[])], open(f'/tmp/{K}_islands.json','w'))
