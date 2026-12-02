# houses extra from OSM building footprints near the course: python3 houses.py key maxdist
import sys, json, math; sys.path.insert(0, '/home/claude/rc/tools'); from geoinfo import pts
from shapely.geometry import Polygon
K = sys.argv[1]; md = float(sys.argv[2]) if len(sys.argv) > 2 else 220
C = Polygon(pts(next(l for l in open(f'/home/claude/rc/geo_{K}.txt') if l[0] == 'C'))).buffer(0)
out = []
for f in json.load(open(f'/home/claude/rc/{K}_feat.json')):
    if f['k'] != 'building' or len(f['p']) < 3: continue
    P = Polygon([(x / 2, y / 2) for x, y in f['p']]).buffer(0)
    if P.area < 40 or P.area > 900 or C.intersects(P.buffer(6)) or C.distance(P) > md: continue
    r = list(P.minimum_rotated_rectangle.exterior.coords); a = math.dist(r[0], r[1]); b = math.dist(r[1], r[2])
    ang = math.degrees(math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0])) if a >= b else math.degrees(math.atan2(r[2][1] - r[1][1], r[2][0] - r[1][0]))
    c = P.centroid; out.append([round(c.x), round(c.y), round(max(a, b), 1), round(min(a, b), 1), round(ang), 5 if P.area < 250 else 7])
print(len(out)); json.dump(out, open(f'/tmp/{K}_houses.json', 'w'), separators=(',', ':'))
