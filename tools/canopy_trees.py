"""Trees from a canopy mask, for heavily wooded courses whose aerial is too grey-blue for gen_trees_strict.
Canopy = darker, greenish, textured pixels off the mapped turf; trees are dropped on a jittered grid inside it.
Usage: python3 tools/canopy_trees.py K '[x0,x1,y0,y1]' [lum_max=100] [spacing_m=7] [reach_m=70]"""
import json, sys, numpy as np
sys.path.insert(0, 'tools')
from geoinfo import pts
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point

K = sys.argv[1]; ex = json.loads(sys.argv[2])
LUM = float(sys.argv[3]) if len(sys.argv) > 3 else 100
SP = float(sys.argv[4]) if len(sys.argv) > 4 else 7
REACH = float(sys.argv[5]) if len(sys.argv) > 5 else 70
im = Image.open(f'aerial/{K}_raw.png').convert('RGB'); W, H = im.size; mpp = (ex[1] - ex[0]) / W
a = np.asarray(im).astype(float); R, G, B = a[..., 0], a[..., 1], a[..., 2]
lum = 0.3 * R + 0.59 * G + 0.11 * B; ls = ndi.gaussian_filter(lum, 1.2)
X = lambda x: (x - ex[0]) / mpp; Y = lambda y: (ex[3] - y) / mpp
geo = open(f'geo_{K}.txt').read().strip().split('\n')
mk = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mk)
for l in geo:
    if l[0] in 'GFTBA':
        p = [(X(x), Y(y)) for x, y in pts(l)]
        if len(p) > 2: d.polygon(p, fill=255)
    if l[0] == 'K': d.line([(X(x), Y(y)) for x, y in pts(l)], fill=255, width=5)
turf = ndi.binary_dilation(np.asarray(mk) > 0, iterations=int(2 / mpp) + 1)
cm = Image.new('L', (W, H), 0); ImageDraw.Draw(cm).polygon([(X(x), Y(y)) for x, y in pts(next(l for l in geo if l[0] == 'C'))], fill=255)
near = ndi.binary_dilation(np.asarray(cm) > 0, iterations=int(REACH / mpp))
tex = np.sqrt(np.maximum(ndi.uniform_filter(lum ** 2, 5) - ndi.uniform_filter(lum, 5) ** 2, 0))
roof = (R > G + 12) | ((abs(R - G) < 6) & (abs(G - B) < 6) & (lum > 120))   # tan dirt, roofs, concrete
canopy = (ls < LUM) & (ls > 18) & (G >= R + 1) & ~roof & ~turf & near & (tex > 3.5)
canopy = ndi.binary_opening(canopy, iterations=1)
canopy = ndi.uniform_filter(canopy.astype(float), int(4 / mpp) | 1) > 0.45      # whole crowns, not speckle
rng = np.random.default_rng(7); out = []
step = SP / mpp
for gy in np.arange(step / 2, H, step):
    for gx in np.arange(step / 2, W, step):
        x = int(gx + rng.uniform(-0.35, 0.35) * step); y = int(gy + rng.uniform(-0.35, 0.35) * step)
        if 0 <= x < W and 0 <= y < H and canopy[y, x]:
            out += [round(ex[0] + (x + 0.5) * mpp), round(ex[3] - (y + 0.5) * mpp), int(rng.uniform(32, 58))]
print('trees', len(out) // 3)
lines = [LineString(pts(l)) for l in geo if l[0] == 'H']
keep = []
for i in range(0, len(out), 3):
    p = Point(out[i], out[i + 1]); r = out[i + 2] / 10
    if min(L.distance(p) for L in lines) < 9 + r * 0.6: continue
    keep += out[i:i + 3]
json.dump(keep, open(f'assets/{K}_trees.json', 'w'), separators=(',', ':')); print('after line clear', len(keep) // 3)
