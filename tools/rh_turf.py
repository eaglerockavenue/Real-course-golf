# Rams Hill: turf outline from the aerial (green vs desert), written as R (rough) polygons near the holes
import sys, json, numpy as np
sys.path.insert(0, 'tools'); from geoinfo import pts; from curve import enc
from PIL import Image
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString, MultiPolygon
from shapely.ops import unary_union
X0, X1, Y0, Y1 = -988, 976, -1112, 988
a = np.asarray(Image.open('aerial/rh_raw.png').convert('RGB')).astype(float); H, W = a.shape[:2]; mx = (X1 - X0) / W; my = (Y1 - Y0) / H
R, G, B = a[..., 0], a[..., 1], a[..., 2]
turf = (G > R * 1.02) & (G > B * 1.02) & ((R + G + B) / 3 < 120)
turf = ndi.binary_opening(turf, iterations=2); turf = ndi.binary_closing(turf, iterations=4); turf = ndi.binary_fill_holes(turf)
L = [l.rstrip('\n') for l in open('geo_rh.txt')]
holes = [LineString(pts(l)) for l in L if l[0] == 'H']
near = unary_union([h.buffer(90) for h in holes])
lab, n = ndi.label(turf)
import cv2
polys = []
cs, _ = cv2.findContours(turf.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
for c in cs:
    if cv2.contourArea(c) < 400: continue
    p = [(X0 + (q[0][0] + 0.5) * mx, Y1 - (q[0][1] + 0.5) * my) for q in c]
    if len(p) < 4: continue
    P = Polygon(p).buffer(0).simplify(1.2)
    P = P.intersection(near)
    for g in ([P] if P.geom_type == 'Polygon' else list(getattr(P, 'geoms', []))):
        if g.geom_type == 'Polygon' and g.area > 300: polys.append(g)
out = [l for l in L if l[0] != 'R']
for g in polys:
    q = [(round(x), round(y)) for x, y in list(g.exterior.coords)[:-1]]
    out.append(enc('R', q))
open('geo_rh.txt', 'w').write('\n'.join(out) + '\n')
print('turf polys', len(polys), round(sum(g.area for g in polys)))
