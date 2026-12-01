import json, math, os, sys
import numpy as np
from PIL import Image, ImageEnhance, ImageDraw
from scipy import ndimage as ndi
plan = json.load(open('plan8.json')); 
data = {k: {'geo': open(f'geo_{k}.txt').read(), 'elev': open(f'elev_{k}.txt').read()} for k in plan}
TW, TH = 1562, 560
out = {}
for k, p in plan.items():
    v = data[k]
    r = p['r']; x0, x1, y0, y1 = p['bb']; w = round((x1 - x0) / r); h = round((y1 - y0) / r)
    cols = math.ceil(w / TW); rows = math.ceil(h / TH)
    canvas = Image.new('RGB', (cols * TW, rows * TH))
    for i in range(cols):
        for j in range(rows):
            im = Image.open(f'aerial/{k}_{i}_{j}.jpg').convert('RGB'); sx = im.size[0] / 3124; sy = im.size[1] / 1121
            pc = im.crop((0, 0, round(TW * 2 * sx), round(TH * 2 * sy))).resize((TW, TH), Image.LANCZOS)
            # older downloads squeezed extra ground into each strip north-south: stretch it back and keep the middle
            if p.get('vs'): hh = round(TH * p['vs']); pc = pc.resize((TW, hh), Image.LANCZOS).crop((0, (hh - TH) // 2, TW, (hh - TH) // 2 + TH))
            canvas.paste(pc, (i * TW, j * TH))
    canvas = canvas.crop((0, 0, min(cols * TW, w), min(rows * TH, h)))
    ex = [x0, x0 + canvas.size[0] * r, y1 - canvas.size[1] * r, y1]
    canvas = ImageEnhance.Contrast(ImageEnhance.Color(canvas).enhance(1.12)).enhance(1.05)
    # alignment: shift photo so mapped greens/fairways/bunkers sit on turf and sand
    a = np.asarray(canvas).astype(float); R_, G_, B_ = a[..., 0], a[..., 1], a[..., 2]; W, H = canvas.size; mpp = r
    turf = ((G_ > R_ * 1.05) & (G_ > B_ * 1.15) & (G_ > 90)).astype(float); sand = ((R_ > 170) & (G_ > 160) & (B_ > 120) & (abs(R_ - G_) < 35)).astype(float)
    mask = Image.new('L', (W, H), 0); smask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mask); ds = ImageDraw.Draw(smask)
    X = lambda x: (x - ex[0]) / mpp; Y = lambda y: (ex[3] - y) / mpp
    for line in v['geo'].strip().split('\n'):
        t = line[0]
        if t not in 'GFB': continue
        pts = []; x = y = 0
        for ii, pp in enumerate(line.split(' ')[1:]):
            q, ww = map(int, pp.split(','))
            if ii == 0: x, y = q, ww
            else: x += q; y += ww
            pts.append((X(x), Y(y)))
        if len(pts) > 2: (ds if t == 'B' else d).polygon(pts, fill=255)
    m = np.asarray(mask) / 255.0; sm = np.asarray(smask) / 255.0; best = None; RR = int(26 / mpp)
    for dy in range(-RR, RR + 1, 2):
        for dx in range(-RR, RR + 1, 2):
            mm = np.roll(np.roll(m, dy, 0), dx, 1); ss = np.roll(np.roll(sm, dy, 0), dx, 1)
            sc = (mm * turf).sum() / max(1, mm.sum()) + 1.5 * (ss * sand).sum() / max(1, ss.sum())
            if best is None or sc > best[0]: best = (sc, dx, dy)
    shx, shy = -best[1] * mpp, best[2] * mpp
    ex = [ex[0] + shx, ex[1] + shx, ex[2] + shy, ex[3] + shy]
    canvas.save(f'assets/{k}_aerial.jpg', quality=84)
    fa = Image.new('RGB', (1120, 1120))
    for j in range(2):
        im = Image.open(f'aerial/far_{k}_{j}.jpg').convert('RGB'); sx = im.size[0] / 3124; sy = im.size[1] / 1121
        pc = im.crop((0, 0, round(2240 * sx), round(1120 * sy))).resize((1120, 560), Image.LANCZOS)
        if p.get('vs'): hh = round(560 * p['vs']); pc = pc.resize((1120, hh), Image.LANCZOS).crop((0, (hh - 560) // 2, 1120, (hh - 560) // 2 + 560))
        fa.paste(pc, (0, j * 560))
    fa_a = np.asarray(fa).astype(float); dark = fa_a.max(-1) < 18
    if dark.any():
        fa_a[dark] = [38, 70, 78]; fa = Image.fromarray(fa_a.astype('uint8'))
    ImageEnhance.Color(fa).enhance(1.1).save(f'assets/{k}_far.jpg', quality=82)
    # trees
    s = mpp / 1.0; w2, h2 = int(W * s), int(H * s); b = np.asarray(canvas.resize((w2, h2), Image.BILINEAR)).astype(float) / 255
    rr, gg, bb_ = b[..., 0], b[..., 1], b[..., 2]; vv = b.max(-1); mn = b.min(-1); sat = (vv - mn) / (vv + 1e-6); lum = 0.3 * rr + 0.59 * gg + 0.11 * bb_
    bg = ndi.uniform_filter(lum, 25); green = (gg >= rr * 0.95) & (gg >= bb_ * 0.95)
    tm = ndi.binary_opening((lum < 0.36) & (lum < bg - 0.035) & green & (sat > 0.12), iterations=1)
    dist = ndi.distance_transform_edt(tm); mx = ndi.maximum_filter(dist, size=7); peaks = np.argwhere((dist == mx) & (dist >= 1.5))
    taken = np.zeros_like(tm); flat = []
    for (yy, xx) in sorted(peaks.tolist(), key=lambda q: -dist[q[0], q[1]]):
        if taken[yy, xx]: continue
        rad = float(dist[yy, xx]) + 0.8
        taken[max(0, int(yy - rad)):min(h2, int(yy + rad) + 1), max(0, int(xx - rad)):min(w2, int(xx + rad) + 1)] = True
        gx = ex[0] + (xx + 0.5) / w2 * (ex[1] - ex[0]); gy = ex[3] - (yy + 0.5) / h2 * (ex[3] - ex[2])
        if rad >= 1.6: flat += [int(round(gx)), int(round(gy)), int(round(min(rad, 9) * 10))]
    open(f'assets/{k}_trees.json', 'w').write(json.dumps(flat, separators=(',', ':')))
    out[k] = {'aerial': [round(e, 2) for e in ex], 'shift': [round(shx, 1), round(shy, 1)], 'trees': len(flat) // 3, 'size': canvas.size}
    print(k, out[k])
json.dump(out, open('assets/meta8.json', 'w'))
