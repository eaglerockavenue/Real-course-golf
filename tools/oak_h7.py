# Oak Quarry 7 tee: the cut bank north of the cart path is broken tan and rust rock with white sage (player's photo)
import sys, json, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
L = open('geo_oak.txt').read().strip().split('\n')
path = next(LineString(pts(l)) for l in L if l[0] == 'K' and pts(l)[0][0] < -200 and abs(pts(l)[0][1] + 84) < 3)
play = unary_union([Polygon(pts(l)).buffer(0).buffer(3) for l in L if l[0] in 'FGTB' and len(pts(l)) > 2])
seg = LineString(list(path.coords)[:3])
band = seg.buffer(32).difference(seg.buffer(3.5)).difference(play).difference(path.buffer(3.5)).difference(play)  # right of the path's direction = north side
rng = np.random.default_rng(7); rock, sage = [], []
x0, y0, x1, y1 = band.bounds
for _ in range(9000):
    x, y = rng.uniform(x0, x1), rng.uniform(y0, y1); p = Point(x, y)
    if x < -310 or x > -192 or not band.contains(p) or y < float(np.interp(x, [-302, -233, -205], [-59, -83, -84])): continue
    d = seg.distance(p)
    if rng.random() < 0.55: rock.append([round(x, 1), round(y, 1), round(float(rng.uniform(0.8, 2.2) * (0.7 + d / 40)), 2)])
    elif rng.random() < 0.5: sage.append([round(x, 1), round(y, 1), 1.6])
json.dump({'rock': rock[:900], 'sage': sage[:500]}, open('/tmp/oak_h7.json', 'w')); print(len(rock), len(sage), band.area)
