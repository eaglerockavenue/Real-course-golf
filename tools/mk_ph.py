# Palm Hills (Hua Hin): no golf features in OSM, so holes are traced by hand from the satellite photo and
# the club's yardage book (palmhills-golf.com c1..c18.webp); greens and bunkers are found in the photo.
import math, sys, json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
YD = 1.09361
EX = [-1575, 1575, -900, 900]; M = 0.75
a = np.asarray(Image.open('/home/claude/rc/aerial/ph_g.png').convert('RGB')).astype(float)
R, G, B = a[..., 0], a[..., 1], a[..., 2]; H_, W_ = R.shape
px = lambda x: (x - EX[0]) / M; py = lambda y: (EX[3] - y) / M
wx = lambda i: EX[0] + (i + 0.5) * M; wy = lambda j: EX[3] - (j + 0.5) * M
CARD = json.load(open('/home/claude/rc/tools/cards_wa.json'))['ph']
PAR, SI, BLUE = CARD['par'], CARD['si'], CARD['yards'][0]
# tee -> (bends) -> green centre
HOLES = [
 [(-320, 160), (-470, 40), (-545, -125)],
 [(-790, -135), (-1010, -112), (-1245, -118)],
 [(-1060, -330), (-1225, -440)],
 [(-1300, -615), (-1180, -600), (-1005, -568)],
 [(-990, -520), (-970, -700), (-1075, -655)],
 [(-1290, -610), (-1330, -420), (-1345, -268)],
 [(-1330, -180), (-1060, -190), (-860, -205)],
 [(-760, -210), (-700, -80)],
 [(-470, -150), (-380, 0), (-285, 150)],
 [(-205, 420), (0, 402), (222, 396)],
 [(230, 470), (322, 342)],
 [(420, 285), (560, 130), (725, -95)],
 [(765, -80), (1128, -65)],
 [(1225, 55), (1305, 125), (1130, 300)],
 [(980, 330), (935, 468)],
 [(1050, 430), (800, 560), (660, 705)],
 [(610, 735), (470, 765), (240, 615)],
 [(205, 580), (0, 480), (-148, 380)],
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
F = [l.split(' ') for l in open('/home/claude/ph_feat.txt').read().split('\n') if l]
course = [[tuple(map(int, q.split(','))) for q in f[1:]] for f in F if f[0] == 'C'][0]
CP = Polygon(course).buffer(0)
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
bgL = ndi.uniform_filter(lum, 31); sat = a.max(-1) - a.min(-1)
sand = (lum > 150) & (lum - bgL > 22) & (sat < 90) & (R >= G - 10) & (R - B >= 10)
sand = ndi.binary_closing(ndi.binary_opening(sand, iterations=1), iterations=2)
lab, k = ndi.label(sand); objs = ndi.find_objects(lab); bunk = []
ALL = unary_union([l.buffer(55) for l in lines])
BLD = unary_union([Polygon([tuple(map(int, q.split(','))) for q in f[1:]]).buffer(8) for f in F if f[0] == 'U' and len(f) > 4])
for i, sl in enumerate(objs, 1):
    mm = lab[sl] == i; A = mm.sum() * M * M
    if not (14 <= A <= 2500): continue
    p = contour_poly(np.pad(mm, 2), sl[1].start - 2, sl[0].start - 2)
    if p is None or not ALL.contains(p.centroid) or 4 * math.pi * p.area / p.length ** 2 < 0.25: continue
    if any(g.buffer(-1).intersects(p) for g in greens) or BLD.intersects(p): continue
    ring = p.buffer(7).difference(p.buffer(2)); x0, y0, x1, y1 = ring.bounds; n_ = k_ = 0
    for yy in np.arange(y0, y1, 2):
        for xx in np.arange(x0, x1, 2):
            if ring.contains(Point(xx, yy)):
                j, ii = int(py(yy)), int(px(xx))
                if 0 <= j < H_ and 0 <= ii < W_: n_ += 1; k_ += gi[j, ii] > 0
    if n_ and k_ / n_ > 0.45: bunk.append(p)
print('bunkers', len(bunk))
out += [enc('B', list(p.exterior.coords)[:-1]) for p in bunk]
open('/home/claude/rc/geo_ph.txt', 'w').write('\n'.join(out) + '\n')
# preview
im = Image.open('/home/claude/rc/aerial/ph_g.png').convert('RGB'); d = ImageDraw.Draw(im)
for p in bunk: d.line([(px(x), py(y)) for x, y in p.exterior.coords], fill=(255, 0, 255), width=2)
for g in greens: d.line([(px(x), py(y)) for x, y in g.exterior.coords], fill=(255, 255, 0), width=3)
for i, l in enumerate(lines):
    d.line([(px(x), py(y)) for x, y in l.coords], fill=(255, 0, 0), width=3); d.text((px(l.coords[0][0]) + 5, py(l.coords[0][1])), str(i + 1), fill=(255, 255, 255))
im.save('/tmp/ph_tr.png')
