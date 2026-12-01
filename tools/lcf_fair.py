"""Trace LCF fairways and a tight course boundary from the aerial photo.
Turf = green, fairly smooth pixels; each hole's fairway = turf in a corridor around its line, opened and eroded so a rough band stays on each side."""
import sys, math, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString, MultiPolygon
from shapely.ops import unary_union
sys.path.insert(0, '/home/claude/rc/tools')
from geoinfo import pts
from curve import enc

K = 'lcf'; X0, X1, Y0, Y1 = -679.39, 677.81, -727.03, 724.13
im = Image.open(f'/home/claude/rc/assets/{K}_aerial.jpg').convert('RGB'); W, H = im.size
mpp = (X1 - X0) / W
a = np.asarray(im).astype(float); R, G, B = a[..., 0], a[..., 1], a[..., 2]
lum = (R + G + B) / 3
tex = ndi.generic_filter(lum, np.std, size=5)
turf = (G > R * 1.04) & (G > B * 1.08) & (lum > 55) & (lum < 200) & (tex < 9)
turf = ndi.binary_opening(turf, iterations=2); turf = ndi.binary_closing(turf, iterations=3)
X = lambda x: (x - X0) / mpp; Y = lambda y: (Y1 - y) / mpp
L = [l.rstrip('\n') for l in open(f'/home/claude/rc/geo_{K}.txt')]
holes = {int(l.split()[0][1:].split('/')[0]): pts(l) for l in L if l[0] == 'H'}
have = [Polygon(pts(l)).buffer(0) for l in L if l[0] == 'F' and len(pts(l)) > 2]
cut = unary_union([Polygon(pts(l)).buffer(3) for l in L if l[0] in 'GB' and len(pts(l)) > 2])
out = []; corr_all = []
for n, p in sorted(holes.items()):
    line = LineString(p)
    corr = line.buffer(38, cap_style=2)
    corr_all.append(line.buffer(55))
    if any(f.intersects(line) and f.intersection(line).length > line.length * 0.3 for f in have): continue
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([(X(x), Y(y)) for x, y in corr.exterior.coords], fill=1)
    t = turf & (np.asarray(m) > 0)
    lab, nl = ndi.label(t)
    # keep components touching the hole line
    lm = Image.new('L', (W, H), 0); ImageDraw.Draw(lm).line([(X(x), Y(y)) for x, y in p], fill=1, width=5)
    ids = set(np.unique(lab[(np.asarray(lm) > 0) & (lab > 0)]))
    t = np.isin(lab, list(ids))
    t = ndi.binary_erosion(t, iterations=int(round(5 / mpp)))
    t = ndi.binary_dilation(t, iterations=int(round(1 / mpp)))
    lab, nl = ndi.label(t)
    polys = []
    for i in range(1, nl + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) * mpp * mpp < 400: continue
        mk = (lab == i).astype(np.uint8)
        # trace outline via a polygon from the convex-ish boundary: use marching contours
        from skimage import measure
        cs = measure.find_contours(np.pad(mk, 1), 0.5)
        c = max(cs, key=len)
        poly = Polygon([(X0 + (q[1] - 1) * mpp, Y1 - (q[0] - 1) * mpp) for q in c]).buffer(0).simplify(1.2)
        poly = poly.difference(cut)
        if poly.geom_type == 'MultiPolygon': poly = max(poly.geoms, key=lambda g: g.area)
        if poly.area > 400: polys.append(poly)
    for poly in polys:
        out.append(enc('F', [(round(x), round(y)) for x, y in list(poly.exterior.coords)[:-1]]))
    print(n, 'fairways', [round(q.area) for q in polys])
# tight boundary: turf near the holes plus a 12 m margin, closed
m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
for c in corr_all: d.polygon([(X(x), Y(y)) for x, y in c.exterior.coords], fill=1)
tt = turf & (np.asarray(m) > 0)
tt = ndi.binary_closing(tt, iterations=int(10 / mpp)); tt = ndi.binary_dilation(tt, iterations=int(10 / mpp)); tt = ndi.binary_fill_holes(tt)
lab, nl = ndi.label(tt); sizes = ndi.sum(tt, lab, range(1, nl + 1))
from skimage import measure
polysC = []
for i in np.argsort(sizes)[::-1][:3]:
    if sizes[i] * mpp * mpp < 20000: continue
    cs = measure.find_contours(np.pad((lab == i + 1).astype(np.uint8), 1), 0.5); c = max(cs, key=len)
    polysC.append(Polygon([(X0 + (q[1] - 1) * mpp, Y1 - (q[0] - 1) * mpp) for q in c]).buffer(0).simplify(2))
json.dump({'F': out, 'C': [[(round(x), round(y)) for x, y in list(P.exterior.coords)[:-1]] for P in polysC]}, open('/tmp/lcf_fair.json', 'w'))
print('C parts', len(polysC), [round(P.area) for P in polysC])
