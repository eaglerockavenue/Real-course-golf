# Oak Quarry 6 and 7: limestone boulders along the cliff bases and sage on the rocky slopes (3 m terrain + aerial colour)
import sys, json, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from scipy import ndimage as ndi
from PIL import Image
A64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
EL = open('elev_oak.txt').read().split('\n'); S, X0, X1, Y0, Y1, mn, sc = map(float, EL[0].split()[1].split(','))
nx = int(round((X1 - X0) / S)) + 1; ny = int(round((Y1 - Y0) / S)) + 1; s = EL[1]
Z = np.array([A64.index(s[2 * i]) * 64 + A64.index(s[2 * i + 1]) for i in range(nx * ny)]).reshape(ny, nx) / sc + mn
gy, gx = np.gradient(Z, S); slope = np.hypot(gx, gy); steepNear = ndi.maximum_filter(slope, 5)
L = open('geo_oak.txt').read().strip().split('\n')
play = prep(unary_union([Polygon(pts(l)).buffer(0).buffer(4) for l in L if l[0] in 'FGTBAW' and len(pts(l)) > 2]))
pathP = prep(unary_union([LineString(pts(l)) for l in L if l[0] == 'K' and len(pts(l)) > 1]).buffer(2.5))
H = {l.split()[0].split('/')[0]: LineString(pts(l)) for l in L if l[0] == 'H'}
focus = prep(unary_union([H['H6'], H['H7']]).buffer(110))
im = np.asarray(Image.open('aerial/oak_raw.png').convert('RGB')).astype(float); m = 1492 / 2400
def rgb(x, y):
    j = int((x + 752) / m); i = int((936 - y) / m)
    return im[i - 3:i + 4, j - 3:j + 4].reshape(-1, 3).mean(0)
rng = np.random.default_rng(6); rub, sage = [], []
for j in range(ny):
    for i in range(nx):
        x, y = X0 + i * S + rng.uniform(-1.4, 1.4), Y0 + j * S + rng.uniform(-1.4, 1.4); p = Point(x, y)
        if not focus.contains(p) or play.contains(p) or pathP.contains(p): continue
        sl, sn = slope[j, i], steepNear[j, i]; c = rgb(x, y); lum = c.mean()
        if (c[1] - c[2]) / max(lum, 20) > 0.4 or min(h.distance(p) for h in (H['H6'], H['H7'])) < 22: continue  # keep turf and the line of play clear
        if sn > 0.75 and sl < 0.75 and lum > 95 and rng.random() < 0.55: rub.append([round(x, 1), round(y, 1), round(float(rng.uniform(0.35, 1.1)), 2)])
        elif 0.12 < sl < 1.2 and 55 < lum < 140 and rng.random() < 0.18: sage.append([round(x, 1), round(y, 1), 1.6])
json.dump({'rubble': rub, 'sage': sage}, open('/tmp/oak_h6.json', 'w'))
print('rubble', len(rub), 'sage', len(sage))
