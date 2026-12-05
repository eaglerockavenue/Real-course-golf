# Oak Quarry granite boulders: bright blobs in the aerial on the native hillsides, plus the rock edging on the hole 1 pond
import sys, json, math, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from scipy import ndimage as ndi
from PIL import Image
L = open('geo_oak.txt').read().strip().split('\n')
C = Polygon(pts(next(l for l in L if l[0] == 'C'))).buffer(0)
inC = prep(C.buffer(40))
play = prep(unary_union([Polygon(pts(l)).buffer(0).buffer(5) for l in L if l[0] in 'FGTBAW' and len(pts(l)) > 2]))
paths = prep(unary_union([LineString(pts(l)) for l in L if l[0] == 'K' and len(pts(l)) > 1]).buffer(3))
H = {l.split()[0].split('/')[0]: LineString(pts(l)) for l in L if l[0] == 'H'}
lines = unary_union(list(H.values()))
quarry = prep(unary_union([H['H15'], H['H16'], H['H17'], H['H6'], H['H7']]).buffer(110))
a = np.asarray(Image.open('aerial/oak_raw.png').convert('RGB')).astype(float); m = 1492 / 2400
lum = a.mean(2); bg = ndi.gaussian_filter(lum, 10); gbl = ndi.uniform_filter(a[..., 1] - a[..., 2], 5) / np.maximum(ndi.uniform_filter(lum, 5), 20)
blob = (lum - bg > 22) & (bg < 150) & (gbl < 0.42)
lab, n = ndi.label(blob); sizes = ndi.sum(blob, lab, range(1, n + 1)); cms = ndi.center_of_mass(blob, lab, range(1, n + 1))
A64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
EL = open('elev_oak.txt').read().split('\n'); S_, X0_, X1_, Y0_, Y1_, mn_, sc_ = map(float, EL[0].split()[1].split(','))
nx_ = int(round((X1_ - X0_) / S_)) + 1; ny_ = int(round((Y1_ - Y0_) / S_)) + 1; s_ = EL[1]
Z = np.array([A64.index(s_[2 * i]) * 64 + A64.index(s_[2 * i + 1]) for i in range(nx_ * ny_)]).reshape(ny_, nx_) / sc_ + mn_
gy, gx = np.gradient(Z, S_); slope = ndi.uniform_filter(np.hypot(gx, gy), 3)
def sl(x, y): return slope[int(round((y - Y0_) / S_)), int(round((x - X0_) / S_))]
rng = np.random.default_rng(9); out = []
for k in range(n):
    ar = sizes[k]
    if ar < 3 or ar > 60: continue
    i, j = cms[k]; x = -752 + (j + 0.5) * m; y = 936 - (i + 0.5) * m; p = Point(x, y)
    if not inC.contains(p) or quarry.contains(p) or play.contains(p) or paths.contains(p) or lines.distance(p) < 24 or sl(x, y) < 0.15: continue  # hillsides only, not lots and roofs
    r = min(2.6, max(0.6, math.sqrt(ar / math.pi) * m * 1.1))
    out.append([round(x, 1), round(y, 1), round(r, 2)])
# rock edging along the hole 1 pond, nearest the tee
tee = Point(*pts(next(l for l in L if l.startswith('H1/')))[0])
pond = []
for l in L:
    if l[0] in 'AW' and len(pts(l)) > 2:
        P = Polygon(pts(l)).buffer(0)
        if P.distance(tee) > 60: continue
        ring = P.exterior; d = 0
        while d < ring.length:
            q = ring.interpolate(d)
            if 30 < q.distance(tee) < 110: pond.append([round(q.x, 1), round(q.y, 1), round(float(rng.uniform(0.45, 0.8)), 2)])
            d += rng.uniform(1.6, 2.6)
json.dump({'boulders': out, 'pond': pond}, open('/tmp/oak_boulders.json', 'w'))
print('boulders', len(out), 'pond rocks', len(pond))
