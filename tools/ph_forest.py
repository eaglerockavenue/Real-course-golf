# fill the forested hill (and other woods) between the Palm Hills holes with big canopy trees on a jittered grid
import json, sys, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString, Point
from shapely.prepared import prep
ex = [-1480, 1440, -830, 830]
a = np.asarray(Image.open('aerial/ph_raw.png').convert('RGB')).astype(float); R, G, B = a[..., 0], a[..., 1], a[..., 2]
lum = 0.3 * R + 0.59 * G + 0.11 * B; lm = ndi.uniform_filter(lum, 9); gm = ndi.uniform_filter(G - R, 9)
L = open('geo_ph.txt').read().strip().split('\n')
lines = [LineString(pts(l)) for l in L if l[0] == 'H']
C = prep(Polygon(pts([l for l in L if l[0] == 'C'][0])).buffer(-12))
water = [prep(Polygon(pts(l)).buffer(6)) for l in L if l[0] == 'A' and len(pts(l)) > 2]
old = json.load(open('assets/ph_trees.json')); rng = np.random.default_rng(7); out = []
for y in np.arange(ex[2] + 10, ex[3] - 10, 12.5):
    for x in np.arange(ex[0] + 10, ex[1] - 10, 12.5):
        jx, jy = x + rng.uniform(-4, 4), y + rng.uniform(-4, 4); i, j = int(jx - ex[0]), int(ex[3] - jy)
        if not (lm[j, i] < 86 and gm[j, i] > 6): continue
        p = Point(jx, jy)
        if C.contains(p) or min(l.distance(p) for l in lines) < 35 or any(w.contains(p) for w in water): continue
        out += [int(round(jx)), int(round(jy)), int(rng.uniform(62, 86))]
print('forest', len(out) // 3, 'photo trees', len(old) // 3)
json.dump(old + out, open('assets/ph_trees.json', 'w'), separators=(',', ':'))
