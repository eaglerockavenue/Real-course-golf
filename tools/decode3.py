import zlib, numpy as np
from PIL import Image
def adler(b):
    return zlib.adler32(b) & 0xffffffff
def levels(f, PB=4, PCW=1485, PCH=812):
    a = np.asarray(Image.open(f).convert('L')).astype(float); sh, sw = a.shape; sx, sy = sw / PCW, sh / PCH
    cols, rows = PCW // PB, PCH // PB
    xs = ((np.arange(cols) * PB + PB / 2) * sx).astype(int); ys = ((np.arange(rows) * PB + PB / 2) * sy).astype(int)
    v = (a[np.ix_(ys, xs)] + a[np.ix_(np.minimum(ys + 1, sh - 1), xs)] + a[np.ix_(ys, np.minimum(xs + 1, sw - 1))] + a[np.ix_(ys - 1, xs)] + a[np.ix_(ys, xs - 1)]) / 5 if PB >= 4 else a[np.ix_(ys, xs)]
    v = v.ravel(); cal = v[:8]; ref = np.array([(cal[i] + cal[i + 4]) / 2 for i in range(4)])
    lv = np.abs(v[8:, None] - ref[None, :]).argmin(1); marg = np.sort(np.abs(v[8:, None] - ref[None, :]), 1); return lv, (marg[:, 1] - marg[:, 0]).min(), ref
def decode(files, **kw):
    out = []; mm = 1e9
    for f in files:
        lv, m, ref = levels(f, **kw); mm = min(mm, m); n = len(lv) // 4 * 4; q = lv[:n].reshape(-1, 4); out.append((q[:, 0] << 6 | q[:, 1] << 4 | q[:, 2] << 2 | q[:, 3]).astype(np.uint8).tobytes())
    data = b''.join(out); n = int.from_bytes(data[:4], 'big'); ad = int.from_bytes(data[4:8], 'big'); body = data[8:8 + n]
    ok = adler(body) == ad
    return (zlib.decompress(body, -15) if ok else None), ok, mm
def decode1(files, PB=4, PCW=1485, PCH=812):
    out = []; mm = 1e9
    for f in files:
        a = np.asarray(Image.open(f).convert('L')).astype(float); sh, sw = a.shape; sx, sy = sw / PCW, sh / PCH; cols, rows = PCW // PB, PCH // PB
        xs = ((np.arange(cols) * PB + PB / 2) * sx).astype(int); ys = ((np.arange(rows) * PB + PB / 2) * sy).astype(int)
        v = a[np.ix_(ys, xs)].ravel() if PB < 4 else ((a[np.ix_(ys, xs)] + a[np.ix_(ys - 1, xs)] + a[np.ix_(ys, xs - 1)] + a[np.ix_(ys - 1, xs - 1)]) / 4).ravel()
        mm = min(mm, np.abs(v - 128).min()); bits = (v < 128).astype(np.uint8); out.append(np.packbits(bits[:len(bits) // 8 * 8]).tobytes())
    data = b''.join(out); n = int.from_bytes(data[:4], 'big'); ad = int.from_bytes(data[4:8], 'big'); body = data[8:8 + n]; ok = adler(body) == ad
    return (zlib.decompress(body, -15) if ok else None), ok, mm
