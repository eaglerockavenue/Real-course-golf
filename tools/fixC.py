# rebuild a contiguous course boundary C: python3 fixC.py key [lineBuf] [close]
import sys, math
sys.path.insert(0, '/home/claude/rc/tools'); from geoinfo import pts; from curve import enc
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
K = sys.argv[1]; lb = float(sys.argv[2]) if len(sys.argv) > 2 else 55; cl = float(sys.argv[3]) if len(sys.argv) > 3 else 90
L = [l.rstrip('\n') for l in open(f'/home/claude/rc/geo_{K}.txt')]
g = []
for l in L:
    p = pts(l)
    if l[0] == 'H': g.append(LineString(p).buffer(lb))
    elif l[0] in 'GBF' and len(p) > 2: g.append(Polygon(p).buffer(0).buffer(20))
    elif l[0] == 'T': g.append(Point(p[0]).buffer(25))
U = unary_union(g).buffer(cl).buffer(-cl)
if U.geom_type == 'MultiPolygon':
    U = U.convex_hull.intersection(unary_union(g).buffer(cl * 1.8)).buffer(cl).buffer(-cl)
    if U.geom_type == 'MultiPolygon': U = max(U.geoms, key=lambda q: q.area)
U = Polygon(U.exterior).simplify(3)
L = [enc('C', [(round(x), round(y)) for x, y in list(U.exterior.coords)[:-1]]) if l[0] == 'C' else l for l in L]
open(f'/home/claude/rc/geo_{K}.txt', 'w').write('\n'.join(L) + '\n')
H = [l for l in L if l[0] == 'H']
print(K, 'C area', round(U.area), 'holes fully inside', sum(U.buffer(1).contains(LineString(pts(l))) for l in H), '/', len(H))
