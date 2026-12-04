# Soule Park scenery from the aerial + OSM: scrub clumps in the washes and dry native areas, bridges, power line, range net
import sys, json, math, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from PIL import Image, ImageDraw
L = open('geo_soule.txt').read().strip().split('\n')
poly = lambda l: Polygon(pts(l)).buffer(0)
play = prep(unary_union([poly(l).buffer(5) for l in L if l[0] in 'FGTBAW' and len(pts(l)) > 2]))
C = prep(unary_union([poly(l) for l in L if l[0] == 'C']).buffer(25))
holes = {int(l.split()[0][1:].split('/')[0]): LineString(pts(l)) for l in L if l[0] == 'H'}
allH = unary_union(list(holes.values()))
x0, x1, y0, y1 = -805.03, 802.8, -753.74, 748.0
im = np.asarray(Image.open('aerial/soule_raw.png').convert('RGB')).astype(float); H, W = im.shape[:2]; mx = (x1 - x0) / W; my = (y1 - y0) / H
def rgb(x, y):
    j = int((x - x0) / mx); i = int((y1 - y) / my)
    return im[max(0, i - 1):i + 2, max(0, j - 1):j + 2].reshape(-1, 3).mean(0) if 1 <= i < H - 1 and 1 <= j < W - 1 else None
T = json.load(open('assets/soule_trees.json')); tp = [(T[k], T[k + 1], T[k + 2] / 10) for k in range(0, len(T), 3)]
from scipy.spatial import cKDTree
tk = cKDTree([t[:2] for t in tp])
from scipy import ndimage as ndi
lumI = im.mean(2); tex = np.sqrt(np.maximum(ndi.uniform_filter(lumI ** 2, 9) - ndi.uniform_filter(lumI, 9) ** 2, 0))
keep0 = json.load(open('/tmp/soule_keep.json'))
streams = unary_union([LineString(k['p']) for k in keep0 if k['k'].startswith('ww_') and len(k['p']) > 1])
def texat(x, y):
    j = int((x - x0) / mx); i = int((y1 - y) / my); return tex[i, j] if 0 <= i < H and 0 <= j < W else 0
scrub = []
for x in range(-800, 800, 5):
    for y in range(-750, 745, 5):
        p = Point(x, y)
        if not C.contains(p) or play.contains(p): continue
        d = allH.distance(p)
        if d < 18 or d > 110: continue
        c = rgb(x, y)
        if c is None: continue
        R, G, B = c; lum = c.mean()
        ws = streams.distance(p) < 45
        if 45 < lum < (150 if ws else 115) and G < R * 1.1 and R > B + 8 and texat(x, y) > (9 if ws else 15) and not (abs(R - G) < 5 and abs(G - B) < 5):
            if tk.query_ball_point([x, y], 5): continue
            scrub.append([x, y, 2.2])
keep = json.load(open('/tmp/soule_keep.json'))
bridges = []
for k in keep:
    if k['k'] != 'bridge': continue
    (ax, ay), (bx, by) = k['p'][0], k['p'][-1]
    if not C.contains(Point((ax + bx) / 2, (ay + by) / 2)): continue
    Ln = math.hypot(bx - ax, by - ay); bridges.append({'type': 'bridge', 'at': [round((ax + bx) / 2), round((ay + by) / 2)], 'ang': round(math.degrees(math.atan2(bx - ax, by - ay))), 'len': round(Ln + 4), 'w': 2.6})
json.dump({'scrub': scrub, 'bridges': bridges}, open('/tmp/soule_scn.json', 'w'))
print('scrub', len(scrub), 'bridges', bridges)
v = Image.open('aerial/soule_raw.png').convert('RGB'); d = ImageDraw.Draw(v); P = lambda x, y: ((x - x0) / mx, (y1 - y) / my)
for x, y, _ in scrub: a, b = P(x, y); d.ellipse([a - 3, b - 3, a + 3, b + 3], fill=(255, 255, 0))
for b_ in bridges: a, b = P(*b_['at']); d.ellipse([a - 10, b - 10, a + 10, b + 10], outline=(255, 0, 255), width=4)
v.resize((1200, 1121)).save('/tmp/so_scn.jpg', quality=80)
