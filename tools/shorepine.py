"""Paint four new tree-atlas cells (row 8): two wind-sculpted shore pines and two gorse mounds.
Cells are 256x512 px; each sprite is painted at its world aspect and squeezed into the cell."""
import math, random
from PIL import Image, ImageDraw, ImageFilter

def foliage(d, cx, cy, rx, ry, rnd, n, pal, flat=0.55):
    # many small needle clumps: dark underside, lighter sunlit tops
    for i in range(n):
        a = rnd.random() * 2 * math.pi; r = math.sqrt(rnd.random())
        x = cx + math.cos(a) * rx * r; y = cy + math.sin(a) * ry * r
        s = 5 + rnd.random() * 11
        t = (cy - y) / ry  # +1 top, -1 bottom
        k = max(0, min(len(pal) - 1, int((t * 0.5 + 0.5) * len(pal) + rnd.uniform(-0.9, 0.9))))
        c = pal[k]
        d.ellipse([x - s, y - s * flat, x + s, y + s * flat], fill=c + (255,))
        # needle tips
        for j in range(3):
            aa = rnd.uniform(-2.6, -0.5); L = s * rnd.uniform(0.8, 1.5)
            d.line([x, y, x + math.cos(aa) * L, y + math.sin(aa) * L * 0.7], fill=c + (255,), width=2)

PINE = [(22, 34, 22), (30, 46, 28), (40, 58, 34), (52, 72, 40), (70, 90, 50), (92, 110, 62)]

def shore_pine(seed, lean):
    W, H = 760, 512
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rnd = random.Random(seed)
    base = (W / 2 - lean * 50, H - 4)
    # trunk and a few splayed limbs, bent with the wind
    limbs = []
    for k in range(3 + seed % 2):
        tx = W / 2 + lean * 40 + rnd.uniform(-150, 150); ty = H * rnd.uniform(0.42, 0.52)
        limbs.append((tx, ty))
    for tx, ty in limbs:
        pts = []
        for i in range(13):
            t = i / 12; bend = math.sin(t * math.pi) * lean * 40
            pts.append((base[0] + (tx - base[0]) * t + bend, base[1] + (ty - base[1]) * (t ** 0.85)))
        for i in range(len(pts) - 1):
            wdt = int(20 * (1 - i / 13) + 5)
            d.line([pts[i], pts[i + 1]], fill=(70, 52, 40, 255), width=wdt)
            d.line([pts[i][0] + wdt * 0.25, pts[i][1], pts[i + 1][0] + wdt * 0.25, pts[i + 1][1]], fill=(96, 74, 56, 255), width=max(2, wdt // 3))
    # flat-topped, layered crown: a broad sheared table plus a lower tier, heavier downwind
    top = H * 0.08
    pads = [(W / 2 + lean * 40, top + 85, 250, 80), (W / 2 + lean * 40 - 150, top + 140, 140, 60), (W / 2 + lean * 40 + 150, top + 150, 140, 58), (W / 2 + lean * 20, top + 175, 180, 50)]
    for tx, ty in limbs: pads.append((tx, ty - 20, 110 + rnd.random() * 50, 40))
    for cx, cy, rx, ry in pads: foliage(d, cx, cy, rx, ry, rnd, int(rx * ry / 30), PINE)
    # shear the windward top flat
    im2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); im2.paste(im, (0, 0))
    m = Image.new('L', (W, H), 255); ImageDraw.Draw(m).rectangle([0, 0, W, top + 18], fill=0)
    im2.putalpha(Image.composite(im2.getchannel('A'), Image.new('L', (W, H), 0), m))
    return im2.resize((256, 512), Image.LANCZOS)

GORSE = [(26, 40, 22), (36, 54, 28), (48, 68, 34), (62, 84, 42), (80, 100, 50)]

def gorse(seed, bloom):
    W, H = 720, 512
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rnd = random.Random(seed)
    for k in range(7):
        cx = W / 2 + rnd.uniform(-220, 220); rx = rnd.uniform(130, 220); ry = rx * rnd.uniform(0.55, 0.8)
        cy = H - ry * 0.75
        foliage(d, cx, cy, rx, ry, rnd, int(rx * ry / 22), GORSE, flat=0.8)
    # yellow blossom specks on the sunlit tops
    a = im.getchannel('A')
    for i in range(int(2600 * bloom)):
        x = rnd.uniform(20, W - 20); y = rnd.uniform(H * 0.15, H * 0.85)
        if a.getpixel((int(x), int(y))) < 200: continue
        s = rnd.uniform(2.5, 5); c = (236, 200, 40) if rnd.random() < 0.7 else (250, 222, 90)
        d.ellipse([x - s, y - s * 0.8, x + s, y + s * 0.8], fill=c + (255,))
    return im.resize((256, 512), Image.LANCZOS)

atlas = Image.open('/home/claude/rc/assets/trees_atlas_v8rows.png').convert('RGBA')
if atlas.size[1] == 4096:
    big = Image.new('RGBA', (1024, 4608), (0, 0, 0, 0)); big.paste(atlas, (0, 0)); atlas = big
cells = [shore_pine(3, 1), shore_pine(8, -1), gorse(5, 0.05), gorse(11, 0.16)]
for i, c in enumerate(cells): atlas.paste(c, (i * 256, 4096))
atlas.save('/home/claude/rc/assets/trees_atlas9.png', optimize=True)
prev = Image.new('RGB', (1024, 512), (60, 90, 130)); prev.paste(atlas.crop((0, 4096, 1024, 4608)), (0, 0), atlas.crop((0, 4096, 1024, 4608)))
prev.save('/tmp/newcells.png')
