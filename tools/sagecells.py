"""Add atlas row 9 (cells 36-39): white sage, coastal sage scrub, California buckwheat, prickly pear.
Each cell is 256x512; sprites are painted wide and squeezed in, like the shore pines."""
import math, random
from PIL import Image, ImageDraw, ImageFilter

def leaf(d, x, y, L, W, ang, col):
    # one soft lance-shaped leaf as a rotated polygon
    ca, sa = math.cos(ang), math.sin(ang); pts = []
    for t in range(9):
        u = t / 8; w = W * math.sin(u * math.pi) ** 0.8
        pts.append((u * L, w))
    pts += [(u, -w) for u, w in reversed(pts)]
    d.polygon([(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts], fill=col + (255,))

def mound(W, H, rnd, n, pal, leafL, leafW, flat=0.62, spikes=0, spikeCol=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, rx, ry = W / 2, W * 0.46, H * flat
    # dark woody interior so the clump reads as a plant, not a rock
    for i in range(int(n * 0.25)):
        a = rnd.uniform(math.pi, 2 * math.pi); r = math.sqrt(rnd.random())
        x = cx + math.cos(a) * rx * r * 0.8; y = H - 4 + math.sin(a) * ry * r * 0.75
        d.line([cx + (x - cx) * 0.2, H - 2, x, y], fill=(78, 70, 58, 255), width=3)
    for i in range(n):
        a = rnd.uniform(math.pi * 1.02, math.pi * 1.98); r = math.sqrt(rnd.random())
        x = cx + math.cos(a) * rx * r; y = H - 6 + math.sin(a) * ry * r
        t = (H - y) / (ry + 1)  # 0 bottom .. 1 top
        k = min(len(pal) - 1, max(0, int(t * len(pal) + rnd.uniform(-1.2, 0.8))))
        ang = math.atan2(y - (H + 40), x - cx) + rnd.uniform(-0.7, 0.7)
        leaf(d, x, y, leafL * rnd.uniform(0.7, 1.25), leafW * rnd.uniform(0.7, 1.2), ang, pal[k])
    for i in range(spikes):
        x0 = cx + rnd.uniform(-rx * 0.6, rx * 0.6); y0 = H - ry * rnd.uniform(0.6, 0.9); L = H * rnd.uniform(0.25, 0.42); lean = rnd.uniform(-0.25, 0.25)
        d.line([x0, y0, x0 + lean * L, y0 - L], fill=(150, 150, 140, 255), width=3)
        for j in range(7):
            f = 0.35 + j * 0.1; d.ellipse([x0 + lean * L * f - 7, y0 - L * f - 5, x0 + lean * L * f + 7, y0 - L * f + 5], fill=spikeCol + (255,))
    return im

def buckwheat(W, H, rnd):
    im = mound(W, H, rnd, 1400, [(78, 90, 66), (96, 108, 80), (116, 126, 96), (136, 144, 114)], 16, 4, flat=0.55)
    d = ImageDraw.Draw(im)
    for i in range(30):  # flat-topped rust flower heads on wiry stems
        x = W / 2 + rnd.uniform(-W * 0.4, W * 0.4); y = H - H * rnd.uniform(0.45, 0.72); r = rnd.uniform(12, 22)
        d.line([x, y, x + rnd.uniform(-10, 10), y + 40], fill=(110, 96, 80, 255), width=2)
        c = rnd.choice([(138, 92, 70), (150, 108, 80), (120, 84, 66), (170, 140, 112)])
        for k in range(14):
            a = rnd.uniform(0, 6.28); q = rnd.uniform(0, r)
            d.ellipse([x + math.cos(a) * q - 5, y + math.sin(a) * q * 0.5 - 4, x + math.cos(a) * q + 5, y + math.sin(a) * q * 0.5 + 4], fill=c + (255,))
    return im

def pricklypear(W, H, rnd):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pads = []
    def pad(x, y, a, s, depth):
        pads.append((x, y, a, s))
        if depth == 0: return
        for k in range(rnd.randint(1, 3)):
            na = a + rnd.uniform(-0.9, 0.9); ns = s * rnd.uniform(0.7, 0.92)
            pad(x + math.sin(na) * s * 1.6, y - math.cos(na) * s * 1.6, na, ns, depth - 1)
    for k in range(11):
        xs = W / 2 + (k / 10 - 0.5) * W * 0.84 + rnd.uniform(-20, 20)
        pad(xs, H - 36 - rnd.uniform(0, 30), (xs - W / 2) / W * 1.6 + rnd.uniform(-0.4, 0.4), rnd.uniform(40, 56), 1 + (k % 3 == 1))
    pads.sort(key=lambda p: -p[1])
    for x, y, a, s in pads:
        ca, sa = math.cos(a), math.sin(a); col = rnd.choice([(118, 136, 72), (132, 148, 82), (104, 124, 66), (146, 156, 92)])
        poly = [(x + (math.cos(t) * s * 0.62) * ca - (math.sin(t) * s) * sa, y + (math.cos(t) * s * 0.62) * sa + (math.sin(t) * s) * ca) for t in [i * 0.2 for i in range(32)]]
        d.polygon(poly, fill=col + (255,), outline=(84, 98, 56, 255))
        for j in range(9):  # areoles
            u, v = rnd.uniform(-0.45, 0.45) * s, rnd.uniform(-0.8, 0.8) * s
            d.ellipse([x + u * ca - v * sa - 2, y + u * sa + v * ca - 2, x + u * ca - v * sa + 2, y + u * sa + v * ca + 2], fill=(210, 206, 170, 255))
        if rnd.random() < 0.3:  # fruit along the rim
            for j in range(rnd.randint(2, 4)):
                t = rnd.uniform(-0.6, 0.6); px, py = x + math.sin(a + t) * s * 0.95, y - math.cos(a + t) * s * 0.95
                d.ellipse([px - 7, py - 9, px + 7, py + 5], fill=rnd.choice([(200, 70, 64), (214, 170, 60)]) + (255,))
    return im

rnd = random.Random(7)
white = mound(720, 512, rnd, 1900, [(132, 142, 134), (160, 170, 162), (188, 196, 190), (214, 220, 214), (232, 236, 230)], 26, 6, flat=0.6, spikes=5, spikeCol=(214, 214, 200))
scrub = mound(720, 512, rnd, 2600, [(58, 68, 52), (74, 86, 64), (92, 104, 78), (110, 120, 92), (126, 134, 106)], 13, 3, flat=0.66)
buck = buckwheat(720, 512, rnd)
cact = pricklypear(720, 512, rnd)
cells = [c.filter(ImageFilter.GaussianBlur(0.6)).resize((256, 512), Image.LANCZOS) for c in (white, scrub, buck, cact)]
atlas = Image.open('/home/claude/rc/assets/trees_atlas9.png').convert('RGBA')
big = Image.new('RGBA', (1024, 5120), (0, 0, 0, 0)); big.paste(atlas, (0, 0))
for i, c in enumerate(cells): big.paste(c, (i * 256, 4608))
big.save('/home/claude/rc/assets/trees_atlas10.png', optimize=True)
prev = Image.new('RGB', (1600, 330), (80, 110, 150))
for i, c in enumerate((white, scrub, buck, cact)):
    t = c.resize((380, 270)); prev.paste(t, (i * 400, 50), t)
prev.save('/tmp/sagecells.png')
