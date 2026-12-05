# Oak Quarry 17 tee: the rocky rubble hillside right of the tee (player's photos)
import sys, json, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
L = open('geo_oak.txt').read().strip().split('\n')
h = next(LineString(pts(l)) for l in L if l.startswith('H17/'))
play = unary_union([Polygon(pts(l)).buffer(0).buffer(4) for l in L if l[0] in 'FGTBAW' and len(pts(l)) > 2])
paths = unary_union([LineString(pts(l)) for l in L if l[0] == 'K' and len(pts(l)) > 1]).buffer(3)
A64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
EL = open('elev_oak.txt').read().split('\n'); S, X0, X1, Y0, Y1, mn, sc = map(float, EL[0].split()[1].split(','))
nx = int(round((X1 - X0) / S)) + 1; ny = int(round((Y1 - Y0) / S)) + 1; s = EL[1]
Z = np.array([A64.index(s[2 * i]) * 64 + A64.index(s[2 * i + 1]) for i in range(nx * ny)]).reshape(ny, nx) / sc + mn
gy, gx = np.gradient(Z, S); slope = np.hypot(gx, gy)
seg = LineString(list(h.coords)[:2]); t0 = Point(h.coords[0])
rng = np.random.default_rng(17); out = []
for _ in range(20000):
    x, y = rng.uniform(140, 330), rng.uniform(-440, -330); p = Point(x, y)
    if y > float(np.interp(x, [140, 361], [-345, -314])) - 12 or seg.distance(p) > 75 or play.contains(p) or paths.contains(p): continue
    if slope[int(round((y - Y0) / S)), int(round((x - X0) / S))] < 0.12 or rng.random() > 0.35: continue
    out.append([round(x, 1), round(y, 1), round(float(rng.uniform(0.5, 1.7)), 2)])
json.dump(out[:420], open('/tmp/oak_h17.json', 'w')); print(len(out))
