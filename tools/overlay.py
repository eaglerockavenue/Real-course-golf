# draw geo_K over the aerial: python3 overlay.py K x0 x1 y0 y1 out.jpg [crop x0 x1 y0 y1] [scale]
import sys; sys.path.insert(0, '/home/claude/rc/tools')
from geoinfo import pts
from PIL import Image, ImageDraw
K = sys.argv[1]; ex = list(map(float, sys.argv[2:6])); out = sys.argv[6]
im = Image.open(f'/home/claude/rc/assets/{K}_aerial.jpg').convert('RGB'); W, H = im.size; mpp = (ex[1] - ex[0]) / W
X = lambda x: (x - ex[0]) / mpp; Y = lambda y: (ex[3] - y) / mpp
d = ImageDraw.Draw(im)
col = {'G': (0, 255, 0), 'F': (255, 255, 0), 'B': (255, 0, 255), 'H': (255, 40, 40), 'T': (0, 255, 255), 'A': (0, 128, 255), 'W': (0, 128, 255), 'C': (255, 255, 255), 'K': (200, 200, 200), 'R': (255, 140, 0)}
for l in open(f'/home/claude/rc/geo_{K}.txt').read().strip().split('\n'):
    t = l[0]
    if t not in col: continue
    p = [(X(x), Y(y)) for x, y in pts(l)]
    if t == 'T': d.ellipse((p[0][0] - 4, p[0][1] - 4, p[0][0] + 4, p[0][1] + 4), outline=col[t], width=2); continue
    if t == 'P': continue
    if t in 'HK': d.line(p, fill=col[t], width=3 if t == 'H' else 1)
    else: d.line(p + [p[0]], fill=col[t], width=2)
    if t == 'H': d.text((p[0][0] + 5, p[0][1] - 12), l.split()[0][1:].split('/')[0], fill=(255, 255, 255))
if len(sys.argv) > 10:
    c = list(map(float, sys.argv[7:11])); im = im.crop((int(X(c[0])), int(Y(c[3])), int(X(c[1])), int(Y(c[2]))))
sc = float(sys.argv[11]) if len(sys.argv) > 11 else 1600 / max(im.size)
im.resize((int(im.size[0] * sc), int(im.size[1] * sc)), Image.LANCZOS).save(out, quality=85); print(out, im.size)
