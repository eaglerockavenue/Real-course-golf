# PGA West Mountain (Pete Dye, La Quinta): OSM has only the lakes and two tee rows, so the routing is traced by hand
# from the satellite photo, the Terminator Golf drone stills and the resort's hole diagrams (water sides);
# greens and bunkers are found in the photo. See tools/pwm_notes.md.
import math, sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
YD = 1.09361
EX = [-500, 600, -900, 950]; M = 0.6
a = np.asarray(Image.open('/home/claude/rc/aerial/pfz_raw.png').convert('RGB')).astype(float)
R, G, B = a[..., 0], a[..., 1], a[..., 2]; H_, W_ = R.shape
px = lambda x: (x - EX[0]) / M; py = lambda y: (EX[3] - y) / M
wx = lambda i: EX[0] + (i + 0.5) * M; wy = lambda j: EX[3] - (j + 0.5) * M
CARD = json.load(open('/home/claude/rc/tools/cards_wa.json'))['pfz']
PAR, SI, BLUE = CARD['par'], CARD['si'], CARD['yards'][1]
# tee -> (bends) -> green centre
HOLES = [
 [(470, -240), (110, -385)],
 [(20, -330), (-10, -40), (-30, 150)],
 [(-95, 160), (-115, 585)],
 [(-110, 625), (-160, 745)],
 [(-150, 765), (60, 775), (210, 765)],
 [(215, 690), (175, 480), (240, 310)],
 [(265, 265), (430, 200), (440, 10)],
 [(430, -20), (350, -185)],
 [(360, -150), (420, 250), (590, 660)],
 [(560, 700), (420, 350)],
 [(400, 330), (265, 245)],
 [(240, 200), (190, -100), (150, -240)],
 [(100, -220), (70, -20), (-75, 45)],
 [(-90, 20), (-110, -175)],
 [(-105, -240), (-112, -683)],
 [(-71, -591), (11, -761)],
 [(58, -747), (-20, -485)],
 [(60, -525), (260, -510), (380, -430), (470, -300)],
]
# stretch or shrink the first leg so each hole plays its Blue yardage
for n, h in enumerate(HOLES):
    want = BLUE[n] / YD; rest = sum(math.dist(h[i], h[i + 1]) for i in range(1, len(h) - 1))
    first = want - rest; (x1, y1), (x0, y0) = h[1], h[0]; d = math.dist(h[0], h[1])
    h[0] = (x1 + (x0 - x1) * first / d, y1 + (y0 - y1) * first / d)
lum = (R + G + B) / 3; sm = ndi.uniform_filter(lum, 5); sd = np.sqrt(np.maximum(ndi.uniform_filter(lum * lum, 5) - sm * sm, 0))
gi = G - R; gb = G - B
def contour_poly(mask, ox, oy, simp=0.8):
    cs = measure.find_contours(ndi.gaussian_filter(mask.astype(float), 0.8), 0.5)
    if not cs: return None
    c = max(cs, key=len); p = Polygon([(wx(ox + q[1]), wy(oy + q[0])) for q in c]).buffer(0)
    return p.simplify(simp) if p.geom_type == 'Polygon' else None
def green_at(gx, gy, approach):
    w = int(32 / M); cx, cy = int(px(gx)), int(py(gy)); sl = (slice(cy - w, cy + w), slice(cx - w, cx + w))
    best = None
    for thr in (3.0, 4.0, 5.0, 6.5):
        m = (sd[sl] < thr) & (gi[sl] > 4) & (sm[sl] > 70); m = ndi.binary_opening(m, iterations=2); lab, k = ndi.label(m)
        for i in range(1, k + 1):
            mm = lab == i; A = mm.sum() * M * M
            if not (280 <= A <= 1300): continue
            ys, xs = np.where(mm); d = math.hypot(wx(cx - w + xs.mean()) - gx, wy(cy - w + ys.mean()) - gy)
            if d > 18: continue
            p = contour_poly(mm, cx - w, cy - w)
            if p is None or 4 * math.pi * p.area / p.length ** 2 < 0.55: continue
            if best is None or d < best[0]: best = (d, p)
        if best: break
    if best: return best[1], 'photo'
    ang = math.atan2(approach[1], approach[0]); ca, sa = math.cos(ang), math.sin(ang)
    pts = [(gx + 15 * math.cos(t) * ca - 12 * math.sin(t) * sa, gy + 15 * math.cos(t) * sa + 12 * math.sin(t) * ca) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    return Polygon(pts), 'oval'
def enc(code, q):
    q = [(int(round(x)), int(round(y))) for x, y in q]; q = [q[0]] + [p for i, p in enumerate(q[1:]) if p != q[i]]
    return code + ' ' + ' '.join([f'{q[0][0]},{q[0][1]}'] + [f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1, len(q))])
OF = json.load(open('/home/claude/rc/pfz_feat.json'))
for f in OF: f['p'] = [(x / 2, y / 2) for x, y in f['p']]
F = [['A'] + [f'{int(x)},{int(y)}' for x, y in f['p']] for f in OF if f['k'] in ('water_hazard', 'lateral_water_hazard', 'water')]
F += [['U'] + [f'{int(x)},{int(y)}' for x, y in f['p']] for f in OF if f['k'] == 'building' and len(f['p']) > 3]
_hl = [LineString(h) for h in HOLES]
CP = unary_union([l.buffer(60) for l in _hl]).buffer(40).buffer(-40)
if CP.geom_type == 'MultiPolygon': CP = max(CP.geoms, key=lambda q: q.area)
out = [enc('C', list(CP.simplify(3).exterior.coords)[:-1])]; lines = []; greens = []
WAT = [Polygon([tuple(map(int, q.split(','))) for q in f[1:]]).buffer(0).buffer(5) for f in F if f[0] == 'A' and len(f) > 4]
wet = lambda p: any(w.contains(p) for w in WAT)
for n, h in enumerate(HOLES):
    g, how = green_at(h[-1][0], h[-1][1], (h[-1][0] - h[-2][0], h[-1][1] - h[-2][1]))
    gc = g.centroid; line = list(h[:-1]) + [(gc.x, gc.y)]
    L = sum(math.dist(line[i], line[i + 1]) for i in range(len(line) - 1)) * YD
    print(n + 1, PAR[n], 'blue', BLUE[n], 'line', round(L), how, round(g.area))
    out.append(enc(f'H{n+1}/{PAR[n]}/{SI[n]}', line)); lines.append(LineString(line)); greens.append(g)
    LS = LineString(line)
    for yds in sorted(set(y[n] for y in CARD['yards'])):
        dd = max(0, (L - yds) / YD); p = LS.interpolate(dd)
        while wet(p) and dd < LS.length - 60: dd += 3; p = LS.interpolate(dd)
        out.append(enc('T', [(p.x, p.y)]))
    out.append(enc('G', list(g.exterior.coords)[:-1]))
for f in F:
    if f[0] == 'A':
        p = [tuple(map(int, q.split(','))) for q in f[1:]]
        if len(p) > 3:
            P = Polygon(p).buffer(0)
            if P.is_valid and P.area > 60 and min(l.distance(P) for l in lines) < 120: out.append(enc('A', p[:-1] if p[0] == p[-1] else p))
# bunkers: bright, low-saturation sand near the holes, ringed by turf
bgL = ndi.uniform_filter(lum, 81); sat = a.max(-1) - a.min(-1)
sand = (lum > 140) & (lum - bgL > 18) & (sat < 80) & (R >= G - 12) & (R - B >= -4)
sand = ndi.binary_closing(ndi.binary_opening(sand, iterations=1), iterations=2)
lab, k = ndi.label(sand); objs = ndi.find_objects(lab); bunk = []
ALL = unary_union([l.buffer(55) for l in lines])
BLD = unary_union([Polygon([tuple(map(int, q.split(','))) for q in f[1:]]).buffer(8) for f in F if f[0] == 'U' and len(f) > 4])
for i, sl in enumerate(objs, 1):
    mm = lab[sl] == i; A = mm.sum() * M * M
    if not (14 <= A <= 4500): continue
    p = contour_poly(np.pad(mm, 2), sl[1].start - 2, sl[0].start - 2)
    if p is None or not ALL.contains(p.centroid) or 4 * math.pi * p.area / p.length ** 2 < 0.1: continue
    if any(g.buffer(-1).intersects(p) for g in greens) or BLD.intersects(p): continue
    ring = p.buffer(7).difference(p.buffer(2)); x0, y0, x1, y1 = ring.bounds; n_ = k_ = 0
    for yy in np.arange(y0, y1, 2):
        for xx in np.arange(x0, x1, 2):
            if ring.contains(Point(xx, yy)):
                j, ii = int(py(yy)), int(px(xx))
                if 0 <= j < H_ and 0 <= ii < W_: n_ += 1; k_ += (gi[j, ii] > 2) and (sd[j, ii] < 12)
    if n_ and k_ / n_ > 0.5: bunk.append(p)
print('bunkers', len(bunk))
turf = (gi > 10) & (gb > 6) & (sm > 55)
turf = ndi.binary_opening(ndi.binary_closing(turf, iterations=2), iterations=3)
lab2, k2 = ndi.label(turf); NEAR = unary_union([l.buffer(30) for l in lines]); fw = []
for i, sl in enumerate(ndi.find_objects(lab2), 1):
    mm = lab2[sl] == i
    if mm.sum() * M * M < 600: continue
    p = contour_poly(np.pad(mm, 2), sl[1].start - 2, sl[0].start - 2, 1.5)
    if p is None or not p.intersects(NEAR): continue
    p = p.intersection(NEAR)
    for q in (p.geoms if hasattr(p, 'geoms') else [p]):
        if q.geom_type == 'Polygon' and q.area > 400: fw.append(q.simplify(1.5))
print('fairways', len(fw))
out += [enc('F', list(p.exterior.coords)[:-1]) for p in fw]
out += [enc('B', list(p.exterior.coords)[:-1]) for p in bunk]
open('/home/claude/rc/geo_pfz.txt', 'w').write('\n'.join(out) + '\n')
