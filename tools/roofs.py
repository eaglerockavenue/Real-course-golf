# houses extra from roofs seen in the aerial (terracotta tile and white flat roofs) near the holes:
# python3 roofs.py K x0 x1 y0 y1 [maxdist]   -> /tmp/K_houses.json  ([x, y, len, wid, angle, height] per house)
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/rc/tools')
from geoinfo import pts
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString, Point, MultiPoint
from shapely.ops import unary_union
K = sys.argv[1]; ex = list(map(float, sys.argv[2:6])); md = float(sys.argv[6]) if len(sys.argv) > 6 else 140
a = np.asarray(Image.open(f'/home/claude/rc/aerial/{K}_raw.png').convert('RGB')).astype(float); H, W = a.shape[:2]; M = (ex[1] - ex[0]) / W
R, G, B = a[..., 0], a[..., 1], a[..., 2]; lum = (R + G + B) / 3; sat = a.max(-1) - a.min(-1)
tile = (R > 140) & (R > G + 28) & (R > B + 45)
white = (lum > 200) & (sat < 40)
L = [l for l in open(f'/home/claude/rc/geo_{K}.txt').read().split('\n') if l]
lines = [LineString(pts(l)) for l in L if l[0] == 'H']
near = unary_union([l.buffer(md) for l in lines])
turfish = unary_union([Polygon(pts(l)).buffer(4) for l in L if l[0] in 'GBFA' and len(pts(l)) > 2] + [l.buffer(22) for l in lines] + [Point(pts(l)[0]).buffer(35) for l in L if l[0] == 'T'])
out = []
for mask, kind in ((tile, 7), (white, 5)):
    m = ndi.binary_closing(ndi.binary_opening(mask, iterations=1), iterations=2)
    lab, n = ndi.label(m)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        mm = lab[sl] == i; A = mm.sum() * M * M
        if not (45 <= A <= 700): continue
        ys, xs = np.nonzero(mm)
        P = MultiPoint([(ex[0] + (sl[1].start + x + 0.5) * M, ex[3] - (sl[0].start + y + 0.5) * M) for x, y in zip(xs[::3], ys[::3])]).convex_hull
        if P.geom_type != 'Polygon' or P.area < 40: continue
        c = P.centroid
        if not near.contains(c) or turfish.contains(c): continue
        r = list(P.minimum_rotated_rectangle.exterior.coords); s1 = math.dist(r[0], r[1]); s2 = math.dist(r[1], r[2])
        if max(s1, s2) / max(1, min(s1, s2)) > 4.5 or max(s1, s2) > 30: continue
        ang = math.degrees(math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0])) if s1 >= s2 else math.degrees(math.atan2(r[2][1] - r[1][1], r[2][0] - r[1][0]))
        out.append([round(c.x), round(c.y), round(max(s1, s2), 1), round(min(s1, s2), 1), round(ang), kind])
# drop near-duplicates (a white wall next to a tiled roof)
keep = []
for h in sorted(out, key=lambda q: -q[2] * q[3]):
    if all(math.dist(h[:2], k[:2]) > 6 for k in keep): keep.append(h)
print(K, 'houses', len(keep)); json.dump(keep, open(f'/tmp/{K}_houses.json', 'w'), separators=(',', ':'))
