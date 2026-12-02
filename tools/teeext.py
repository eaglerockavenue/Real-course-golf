# extend first tees to the back-card yardage: python3 teeext.py key
import sys, math, json
sys.path.insert(0, '/home/claude/rc/tools'); from geoinfo import pts; from curve import enc
from shapely.geometry import Polygon, Point
K = sys.argv[1]; Card = json.load(open('/home/claude/rc/tools/cards_wa.json'))[K]['yards'][0]
L = [l.rstrip('\n') for l in open(f'/home/claude/rc/geo_{K}.txt')]; T = [pts(l)[0] for l in L if l[0] == 'T']
out = []; add = []
for l in L:
    if l[0] != 'H': out.append(l); continue
    name = l.split()[0]; n = int(name[1:].split('/')[0]); p = pts(l)
    ext = Card[n - 1] / 1.0936 - sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))
    if ext > 0.5:
        dx, dy = p[0][0] - p[1][0], p[0][1] - p[1][1]; s = math.hypot(dx, dy); q = (round(p[0][0] + dx / s * ext), round(p[0][1] + dy / s * ext))
        near = min(T, key=lambda t: math.dist(t, q))
        if math.dist(near, q) < 8: q = near
        else: add.append(q)
        print(n, 'ext', round(ext), '->', q); p = [q] + p; l = enc(name, p)
    elif ext < -12:
        from shapely.geometry import LineString
        LS = LineString(p); q = LS.interpolate(-ext); near = min(T, key=lambda t: math.dist(t, (q.x, q.y)))
        q = near if math.dist(near, (q.x, q.y)) < 10 else (round(q.x), round(q.y))
        d0 = LS.project(Point(q)); rest = [c for c in p if LS.project(Point(c)) > d0 + 1]
        if q not in T: add.append(q)
        print(n, 'trim', round(-ext), '->', q); p = [q] + rest; l = enc(name, p)
    out.append(l)
ci = [i for i, l in enumerate(out) if l[0] == 'C'][0]; P = Polygon(pts(out[ci]))
for q in add: P = P.union(Point(q).buffer(22))
P = P.buffer(0).simplify(2); out[ci] = enc('C', [(round(x), round(y)) for x, y in list(P.exterior.coords)[:-1]])
out += [enc('T', [q]) for q in add]
open(f'/home/claude/rc/geo_{K}.txt', 'w').write('\n'.join(out) + '\n')
