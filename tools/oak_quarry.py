# Oak Quarry 16/17: limestone rubble, sage and pampas around the quarry, from 2 m lidar + aerial colour
import sys, json, pickle, math, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
q = pickle.load(open('/tmp/oak_q2.pkl', 'rb')); Z = q['z']; S = q['S']; X0, Y0 = q['X0'], q['Y0']
gy, gx = np.gradient(Z, S); slope = np.hypot(gx, gy)
L = open('geo_oak.txt').read().strip().split('\n')
poly = lambda l: Polygon(pts(l)).buffer(0)
play = prep(unary_union([poly(l).buffer(3) for l in L if l[0] in 'FGTBAW' and len(pts(l)) > 2]))
paths = unary_union([LineString(pts(l)) for l in L if l[0] == 'K' and len(pts(l)) > 1])
pathP = prep(paths.buffer(2.5))
H = {int(l.split()[0][1:].split('/')[0]): LineString(pts(l)) for l in L if l[0] == 'H'}
focus = unary_union([H[15], H[16], H[17]]).buffer(190)
from PIL import Image
im = np.asarray(Image.open('aerial/oak_raw.png').convert('RGB')).astype(float); m = 0.62167
def rgb(x, y):
    j = int((x + 752) / m); i = int((936 - y) / m)
    return im[i - 1:i + 2, j - 1:j + 2].reshape(-1, 3).mean(0) if 1 <= i < im.shape[0] - 1 and 1 <= j < im.shape[1] - 1 else None
rng = np.random.default_rng(4)
rub, sage = [], []
for j in range(0, Z.shape[0], 2):
    for i in range(0, Z.shape[1], 2):
        x, y = X0 + i * S + rng.uniform(-1.5, 1.5), Y0 + j * S + rng.uniform(-1.5, 1.5); p = Point(x, y)
        if not focus.contains(p) or play.contains(p) or pathP.contains(p): continue
        sl = slope[j, i]; c = rgb(x, y)
        if c is None: continue
        lum = c.mean(); sat = c.max() - c.min()
        if 0.35 < sl < 1.0 and lum > 128 and sat < 45 and c[1] <= c[0] + 2 and rng.random() < 0.9: rub.append([round(x, 1), round(y, 1), round(float(rng.uniform(0.3, 0.9)), 2)])
        elif 0.15 < sl < 1.1 and 60 < lum < 135 and rng.random() < 0.42: sage.append([round(x, 1), round(y, 1), 1.6])
# pampas and big shrubs along the cart paths around 16 and 17
pamp = []
near = unary_union([H[16], H[17].buffer(1)]).buffer(110)
for g in (paths.geoms if hasattr(paths, 'geoms') else [paths]):
    g = g.intersection(near)
    for gg in (getattr(g, 'geoms', [g])):
        if gg.is_empty or gg.length < 10: continue
        d = 0
        while d < gg.length:
            a = gg.interpolate(d); b = gg.interpolate(min(d + 1, gg.length)); dx, dy = b.x - a.x, b.y - a.y; n = math.hypot(dx, dy) or 1
            for sd in (-1, 1):
                if rng.random() < 0.5: continue
                px, py = a.x - dy / n * sd * 3.2, a.y + dx / n * sd * 3.2
                if not play.contains(Point(px, py)): pamp.append([round(px, 1), round(py, 1), 1.3])
            d += rng.uniform(5, 9)
json.dump({'rubble': rub, 'sage': sage, 'pampas': pamp}, open('/tmp/oak_q.json', 'w'))
print('rubble', len(rub), 'sage', len(sage), 'pampas', len(pamp))
