# move the first tee along the hole line so tee->green-centre (along the line) matches the back-card yardage
import sys, math, json
sys.path.insert(0, '/home/claude/rc/tools'); from geoinfo import pts; from curve import enc
from shapely.geometry import Polygon, Point, LineString
K = sys.argv[1]; Card = json.load(open('/home/claude/rc/tools/cards_wa.json'))[K]['yards'][0]
L = [l.rstrip('\n') for l in open(f'/home/claude/rc/geo_{K}.txt')]
G = [Polygon(pts(l)).buffer(0) for l in L if l[0] == 'G' and len(pts(l)) > 2]
T = [pts(l)[0] for l in L if l[0] == 'T']; out = []; add = []
for l in L:
    if l[0] != 'H': out.append(l); continue
    name = l.split()[0]; n = int(name[1:].split('/')[0]); p = pts(l); LS = LineString(p)
    g = min(G, key=lambda q: q.distance(Point(p[-1]))); gc = g.centroid
    dg = LS.project(gc)  # along-line distance of green centre from current tee
    need = Card[n - 1] / 1.0936; delta = need - dg
    if abs(delta) < 6: out.append(l); continue
    if delta > 0:
        dx, dy = p[0][0] - p[1][0], p[0][1] - p[1][1]; s = math.hypot(dx, dy); q = (p[0][0] + dx / s * delta, p[0][1] + dy / s * delta); rest = p
    else:
        qq = LS.interpolate(-delta); q = (qq.x, qq.y); rest = [c for c in p if LS.project(Point(c)) > -delta + 1]
    near = min(T, key=lambda t: math.dist(t, q)); q = near if math.dist(near, q) < 8 else (round(q[0]), round(q[1]))
    if q not in T: add.append(q)
    print(n, 'tee moved', round(delta), 'm', q); out.append(enc(name, [q] + rest))
ci = [i for i, l in enumerate(out) if l[0] == 'C'][0]; P = Polygon(pts(out[ci]))
for q in add: P = P.union(Point(q).buffer(22))
P = P.buffer(0).simplify(2); P = max(P.geoms, key=lambda g: g.area) if P.geom_type == "MultiPolygon" else P; out[ci] = enc('C', [(round(x), round(y)) for x, y in list(P.exterior.coords)[:-1]])
out += [enc('T', [q]) for q in add]
open(f'/home/claude/rc/geo_{K}.txt', 'w').write('\n'.join(out) + '\n')
