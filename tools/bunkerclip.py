# cut greens (plus a small collar) out of bunker polygons: python3 bunkerclip.py key
import sys; sys.path.insert(0, '/home/claude/rc/tools')
from geoinfo import pts; from curve import enc
from shapely.geometry import Polygon
from shapely.ops import unary_union
K = sys.argv[1]; L = [l.rstrip('\n') for l in open(f'/home/claude/rc/geo_{K}.txt')]
G = unary_union([Polygon(pts(l)).buffer(0) for l in L if l[0] == 'G' and len(pts(l)) > 2]).buffer(2)
out = []; n = 0
for l in L:
    if l[0] == 'B' and len(pts(l)) > 2:
        P = Polygon(pts(l)).buffer(0)
        if P.intersects(G):
            D = P.difference(G); n += 1
            parts = [D] if D.geom_type == 'Polygon' else list(getattr(D, 'geoms', []))
            for q in parts:
                if q.geom_type == 'Polygon' and q.area > 4: out.append(enc('B', [(round(x), round(y)) for x, y in list(q.simplify(0.5).exterior.coords)[:-1]]))
            continue
    out.append(l)
open(f'/home/claude/rc/geo_{K}.txt', 'w').write('\n'.join(out) + '\n'); print(K, 'bunkers clipped', n)
