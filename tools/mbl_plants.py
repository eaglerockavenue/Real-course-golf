# Monarch Beach plantings from elevation + aerial: iceplant on steep banks, coastal sage on 7 and 8, coral trees near the clubhouse and resort
import sys, json, pickle, math, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from PIL import Image, ImageDraw
r = pickle.load(open('/tmp/mbl_m1.pkl', 'rb')); Z = r['z']; S = r['S']; X0, Y0 = r['X0'], r['Y0']
gy, gx = np.gradient(Z, S); slope = np.hypot(gx, gy)
L = open('geo_mbl.txt').read().strip().split('\n')
poly = lambda l: Polygon(pts(l)).buffer(0)
play = unary_union([poly(l).buffer(4) for l in L if l[0] in 'FGTBAW' and len(pts(l)) > 2])
C = unary_union([poly(l) for l in L if l[0] == 'C'])
holes = {int(l.split()[0][1:].split('/')[0]): LineString(pts(l)) for l in L if l[0] == 'H'}
allH = unary_union(list(holes.values()))
F = json.load(open('mbl_feat.json'))
bld = unary_union([Polygon([(a / 2, c / 2) for a, c in x['p']]).buffer(3) for x in F if x['k'] == 'building' and len(x['p']) > 2])
bad = prep(unary_union([play, bld])); Cp = prep(C.buffer(20))
im = np.asarray(Image.open('aerial/mbl_raw.png').convert('RGB')).astype(float); mpp = 0.75
def rgb(x, y):
    i = int((780 - y) / mpp); j = int((x + 900) / mpp)
    if 0 <= i < im.shape[0] - 2 and 0 <= j < im.shape[1] - 2: return im[i:i + 3, j:j + 3].reshape(-1, 3).mean(0)
    return None
ice = []
for i in range(Z.shape[0]):
    for j in range(Z.shape[1]):
        if slope[i, j] < 0.33: continue
        x, y = X0 + j * S, Y0 + i * S
        if not Cp.contains(Point(x, y)) or bad.contains(Point(x, y)): continue
        d = allH.distance(Point(x, y))
        if d < 14 or d > 75: continue
        c = rgb(x, y)
        if c is None or c.mean() > 175 or c.mean() < 35: continue   # pavement / deep shade
        ice.append([x, y])
ice = ice[::2]
# coastal sage: brown/olive scrub ground beside 7 and 8
sage = []; z78 = unary_union([holes[7], holes[8]])
T = json.load(open('assets/mbl_trees.json')); tp = [(T[k], T[k + 1], T[k + 2] / 10) for k in range(0, len(T), 3)]
for x in range(-700, 300, 6):
    for y in range(-100, 800, 6):
        p = Point(x, y); d = z78.distance(p)
        if d < 16 or d > 90 or bad.contains(p) or allH.distance(p) < 16: continue
        c = rgb(x, y)
        if c is None: continue
        R, G, B = c; lum = c.mean()
        if 55 < lum < 165 and G < R * 1.12 and abs(R - B) > 8 and not (abs(R - G) < 6 and abs(G - B) < 6):
            if any(abs(tx - x) < tr and abs(ty - y) < tr for tx, ty, tr in tp): continue
            sage.append([x, y, 2.6])
# coral trees: swap some existing trees near the clubhouse, the resort and holes 1, 9, 10, 18 for red-flowering coral trees
anchors = [(-160, -210), (30, -330), (-200, -120), (150, -110)]
cand = sorted([t for t in tp if min(math.dist(t[:2], a) for a in anchors) < 90 and t[2] > 2.8], key=lambda t: min(math.dist(t[:2], a) for a in anchors))
coral = []
for t in cand:
    if all(math.dist(t[:2], c[:2]) > 22 for c in coral): coral.append([round(t[0]), round(t[1]), round(max(7, t[2] * 1.8))])
    if len(coral) >= 16: break
cs = {(c[0], c[1]) for c in coral}
T2 = [v for k in range(0, len(T), 3) if (T[k], T[k + 1]) not in cs for v in T[k:k + 3]]
json.dump(T2, open('assets/mbl_trees.json', 'w'), separators=(',', ':'))
json.dump({'ice': ice, 'sage': sage, 'coral': coral}, open('/tmp/mbl_plants.json', 'w'))
print('ice', len(ice), 'sage', len(sage), 'coral', len(coral), 'trees', len(T) // 3, '->', len(T2) // 3)
v = Image.open('aerial/mbl_raw.png').convert('RGB'); d = ImageDraw.Draw(v); P = lambda x, y: ((x + 900) / mpp, (780 - y) / mpp)
for x, y in ice: a, b = P(x, y); d.ellipse([a - 3, b - 3, a + 3, b + 3], fill=(255, 0, 160))
for x, y, _ in sage: a, b = P(x, y); d.ellipse([a - 3, b - 3, a + 3, b + 3], fill=(255, 255, 0))
for x, y, _ in coral: a, b = P(x, y); d.ellipse([a - 8, b - 8, a + 8, b + 8], outline=(255, 0, 0), width=4)
v.resize((1200, 1040)).save('/tmp/mbl_plants.jpg', quality=80)
