# Download a course's data straight from the source sites (no Chrome needed).
# Needs these hosts allowed for the workspace: api.openstreetmap.org, server.arcgisonline.com,
# elevation.nationalmap.gov, s3.amazonaws.com.
#   python3 fetch_direct.py osm   K lat0 lon0 x0 x1 y0 y1          -> rc/K_feat.json (featOf format, half-metre ints)
#   python3 fetch_direct.py aerial K lat0 lon0 x0 x1 y0 y1 mpp [z]  -> rc/aerial/K_raw.png + rc/assets/K_aerial.jpg
#   python3 fetch_direct.py elev  K lat0 lon0 x0 x1 y0 y1 [S]      -> rc/elev_K.txt via hi_elev.write_elev (needs geo_K.txt for GFIT)
#   python3 fetch_direct.py rings K lat0 lon0                      -> rc/aerial/K_midraw.png, rc/K_mid_h.json, rc/assets/K_far.jpg/.json
# Local metres: x = (lon - lon0) * 111320 cos(lat0), y = (lat - lat0) * 110574 (same as the Chrome helpers).
import sys, os, io, json, math, time, concurrent.futures as cf
import numpy as np, requests, cv2
from PIL import Image
RC = '/home/claude/rc'; sys.path.insert(0, RC + '/tools')
SES = requests.Session(); SES.headers['User-Agent'] = 'WestCoastGolf/1.0 (personal course viewer)'
KY = 110574

def ctx(lat0, lon0):
    KX = 111320 * math.cos(math.radians(lat0))
    return KX, (lambda x, y: (lat0 + np.asarray(y) / KY, lon0 + np.asarray(x) / KX)), (lambda la, lo: ((lo - lon0) * KX, (la - lat0) * KY))

def get(url, tries=5, **kw):
    for t in range(tries):
        try:
            r = SES.get(url, timeout=90, **kw)
            if r.status_code == 200: return r
            if r.status_code in (404,): return None
        except Exception as e: pass
        time.sleep(1.5 * (t + 1))
    return None

# ---------- OSM ----------
def osm(K, lat0, lon0, x0, x1, y0, y1):
    KX, toLL, toXY = ctx(lat0, lon0)
    la0, lo0 = toLL(x0, y0); la1, lo1 = toLL(x1, y1)
    N, W_, R_ = {}, {}, {}
    st = 0.006; jobs = []
    la = la0
    while la < la1:
        lo = lo0
        while lo < lo1: jobs.append((lo, la, min(lo + st, lo1), min(la + st, la1))); lo += st
        la += st
    def one(b):
        r = get('https://api.openstreetmap.org/api/0.6/map.json?bbox=%.6f,%.6f,%.6f,%.6f' % b)
        return r.json()['elements'] if r else None
    with cf.ThreadPoolExecutor(3) as ex:
        for els in ex.map(one, jobs):
            assert els is not None, 'osm tile failed'
            for e in els: {'node': N, 'way': W_, 'relation': R_}[e['type']][e['id']] = e
    def kind(t):
        if 'golf' in t: return t['golf']
        if t.get('leisure') == 'golf_course': return 'golf_course'
        if t.get('natural') == 'water': return 'water'
        if t.get('natural') in ('cliff', 'beach', 'scrub', 'bare_rock'): return t['natural']
        if t.get('highway'): return 'path'
        if t.get('building'): return 'building'
        return None
    def P(ids):
        o = []
        for i in ids:
            n = N.get(i)
            if n: x, y = toXY(n['lat'], n['lon']); o.append([round(x * 2), round(y * 2)])
        return o
    out = []
    for e in list(N.values()) + list(W_.values()) + list(R_.values()):
        t = e.get('tags') or {}; k = kind(t)
        if not k: continue
        base = dict(k=k, id=e['id'], ref=t.get('ref', ''), par=t.get('par', ''), hcp=t.get('handicap', ''), n=t.get('name', ''))
        if e['type'] == 'node': out.append({**base, 'p': P([e['id']])})
        elif e['type'] == 'way': out.append({**base, 'p': P(e['nodes'])})
        else:
            for m in e['members']:
                if m['type'] == 'way' and m['ref'] in W_: out.append({**base, 'role': m['role'], 'p': P(W_[m['ref']]['nodes'])})
    json.dump(out, open(f'{RC}/{K}_feat.json', 'w'))
    raw = {'N': len(N), 'W': len(W_), 'R': len(R_)}
    json.dump({'nodes': N, 'ways': W_, 'rels': R_}, open(f'/tmp/{K}_osm_raw.json', 'w'))
    print('osm', raw, 'features', len(out))

# ---------- Esri imagery, reprojected ----------
TILE = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
def merc(la, lo, z):
    n = 2 ** z; lr = np.radians(la)
    return (lo + 180) / 360 * n * 256, (1 - np.log(np.tan(lr) + 1 / np.cos(lr)) / np.pi) / 2 * n * 256

def render(lat0, lon0, x0, x1, y0, y1, W, H, z, url=TILE, workers=12):
    KX, toLL, _ = ctx(lat0, lon0)
    xs = x0 + (np.arange(W) + 0.5) * (x1 - x0) / W; ys = y1 - (np.arange(H) + 0.5) * (y1 - y0) / H
    gx, gy = np.meshgrid(xs, ys); la, lo = toLL(gx, gy); px, py = merc(la, lo, z)
    tx0, tx1 = int(px.min() // 256), int(px.max() // 256); ty0, ty1 = int(py.min() // 256), int(py.max() // 256)
    mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
    jobs = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    fails = 0
    def one(j):
        tx, ty = j; r = get(url.format(z=z, x=tx, y=ty))
        return j, (np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')) if r else None)
    with cf.ThreadPoolExecutor(workers) as ex:
        for (tx, ty), a in ex.map(one, jobs):
            if a is None: fails += 1; continue
            mos[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = a
    mx = (px - tx0 * 256 - 0.5).astype(np.float32); my = (py - ty0 * 256 - 0.5).astype(np.float32)
    out = cv2.remap(mos, mx, my, cv2.INTER_CUBIC if (x1 - x0) / W < 1.5 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    print('tiles', len(jobs), 'fail', fails, 'z', z, 'out', W, H)
    return out

def zoom_for(lat0, mpp):
    # pick the tile zoom whose ground resolution is at or just finer than mpp
    for z in range(10, 20):
        if 156543.03 * math.cos(math.radians(lat0)) / 2 ** z <= mpp * 1.05: return z
    return 19

def aerial(K, lat0, lon0, x0, x1, y0, y1, mpp, z=None):
    W, H = round((x1 - x0) / mpp), round((y1 - y0) / mpp); z = z or min(19, zoom_for(lat0, mpp) + 1)
    a = render(lat0, lon0, x0, x1, y0, y1, W, H, z)
    os.makedirs(f'{RC}/aerial', exist_ok=True)
    Image.fromarray(a).save(f'{RC}/aerial/{K}_raw.png')
    Image.fromarray(a).save(f'{RC}/assets/{K}_aerial.jpg', quality=84)
    print('aerial', K, [x0, x1, y0, y1], (W, H))

# ---------- USGS 3DEP elevation ----------
def dem(lat0, lon0, X0, Y0, nx, ny, S, chunk=1500):
    """Heights on the local grid X0 + i*S, Y0 + j*S (j north). Fetches a lat/lon raster a bit larger and samples it bilinearly."""
    KX, toLL, _ = ctx(lat0, lon0)
    pad = 3 * S; la0, lo0 = toLL(X0 - pad, Y0 - pad); la1, lo1 = toLL(X0 + (nx - 1) * S + pad, Y0 + (ny - 1) * S + pad)
    res = max(S / 2, 1.0)  # source sample spacing in metres
    Wd = int(math.ceil((lo1 - lo0) * KX / res)); Hd = int(math.ceil((la1 - la0) * KY / res))
    out = np.zeros((Hd, Wd), np.float32)
    # The server keeps square pixels and silently widens the bbox to fit them, so ask in Web Mercator metres
    # (square there) with f=json, which reports the extent it really used, and sample by that extent.
    def mx(lo): return np.radians(lo) * 6378137.0
    def my(la): return np.log(np.tan(np.pi / 4 + np.radians(la) / 2)) * 6378137.0
    MX0, MX1, MY0, MY1 = mx(lo0), mx(lo1), my(la0), my(la1)
    px_m = (MX1 - MX0) / Wd  # mercator metres per source pixel (same both ways)
    Hd = int(math.ceil((MY1 - MY0) / px_m)); MY1 = MY0 + Hd * px_m; MX1 = MX0 + Wd * px_m
    out = np.zeros((Hd, Wd), np.float32); ext = {}
    def piece(r0, c0):
        h = min(chunk, Hd - r0); w = min(chunk, Wd - c0)
        bx0 = MX0 + c0 * px_m; bx1 = bx0 + w * px_m; by1 = MY1 - r0 * px_m; by0 = by1 - h * px_m
        u = ('https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
             f'?bbox={bx0:.3f},{by0:.3f},{bx1:.3f},{by1:.3f}&bboxSR=3857&imageSR=3857&size={w},{h}'
             '&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=json')
        r = get(u); assert r is not None, 'dem chunk failed'
        j = r.json(); e = j['extent']; ww, hh = j['width'], j['height']
        r2 = get(j['href']); assert r2 is not None, 'dem image failed'
        a = np.array(Image.open(io.BytesIO(r2.content)), np.float32)
        assert a.shape == (hh, ww), (a.shape, hh, ww)
        # resample the returned piece onto the requested pixel grid using its true extent
        cx = (bx0 + (np.arange(w) + 0.5) * px_m - e['xmin']) / (e['xmax'] - e['xmin']) * ww - 0.5
        cy = (e['ymax'] - (by1 - (np.arange(h) + 0.5) * px_m)) / (e['ymax'] - e['ymin']) * hh - 0.5
        CX, CY = np.meshgrid(cx.astype(np.float32), cy.astype(np.float32))
        return r0, c0, cv2.remap(a, CX, CY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    jobs = [(r0, c0) for r0 in range(0, Hd, chunk) for c0 in range(0, Wd, chunk)]
    with cf.ThreadPoolExecutor(4) as ex:
        for r0, c0, a in ex.map(lambda j: piece(*j), jobs): out[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = a
    # no-data (open ocean, -3.4e38 / 3.4e38 or odd negatives) becomes sea level
    bad = ~np.isfinite(out) | (out < -60) | (out > 9000)
    if bad.any(): out[bad] = 0.0 if (bad.mean() < 0.9) else np.median(out[~bad]) if (~bad).any() else 0.0
    gx, gy = np.meshgrid(X0 + np.arange(nx) * S, Y0 + np.arange(ny) * S); la, lo = toLL(gx, gy)
    ci = ((mx(lo) - MX0) / px_m - 0.5).astype(np.float32); ri = ((MY1 - my(la)) / px_m - 0.5).astype(np.float32)
    z = cv2.remap(out, ci, ri, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    print('dem', (nx, ny), 'S', S, 'src', (Wd, Hd), 'z', round(float(z.min()), 1), round(float(z.max()), 1))
    return z

TERR = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
def dem_terrarium(lat0, lon0, X0, Y0, nx, ny, S, z=14):
    """Outside the US: Mapzen terrarium tiles (SRTM-based, ~30 m). Same grid convention as dem()."""
    KX, toLL, _ = ctx(lat0, lon0)
    gx, gy = np.meshgrid(X0 + np.arange(nx) * S, Y0 + np.arange(ny) * S); la, lo = toLL(gx, gy); px, py = merc(la, lo, z)
    tx0, tx1 = int(px.min() // 256), int(px.max() // 256); ty0, ty1 = int(py.min() // 256), int(py.max() // 256)
    mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    def one(j):
        tx, ty = j; r = get(TERR.format(z=z, x=tx, y=ty)); assert r is not None, 'terrarium tile failed'
        a = np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')).astype(np.float32)
        return j, a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    with cf.ThreadPoolExecutor(8) as ex:
        for (tx, ty), a in ex.map(one, [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]):
            mos[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = a
    out = cv2.remap(mos, (px - tx0 * 256 - 0.5).astype(np.float32), (py - ty0 * 256 - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    print('terrarium', (nx, ny), 'S', S, 'z', round(float(out.min()), 1), round(float(out.max()), 1))
    return out

if os.environ.get('DEM') == 'terrarium': dem = dem_terrarium  # e.g. DEM=terrarium python3 fetch_direct.py elev ...

def elev(K, lat0, lon0, x0, x1, y0, y1, S=4):
    from hi_elev import write_elev
    nx = int((x1 - x0) / S) + 1; ny = int((y1 - y0) / S) + 1
    z = dem(lat0, lon0, x0, y0, nx, ny, S)
    np.save(f'/tmp/{K}_elev.npy', z)
    os.chdir(RC); write_elev(K, {'z': z, 'S': S, 'X0': x0, 'Y0': y0})

def rings(K, lat0, lon0):
    # mid: 6 km square, heights every 50 m (121 x 121), image 2184 px raw; far: 14.4 km, every 200 m (73 x 73), image 1120
    for name, R, S, px in (('mid', 3000, 50, 2184), ('far', 7200, 200, 1443)):
        N = int(2 * R / S) + 1
        z = dem(lat0, lon0, -R, -R, N, N, S)
        mpp = 2 * R / px; zz = min(19, zoom_for(lat0, mpp) + 1)
        a = render(lat0, lon0, -R, R, -R, R, px, px, zz)
        js = {'R': R, 'S': S, 'N': N, 'v': np.round(z).astype(int).ravel().tolist()}
        if name == 'mid':
            Image.fromarray(a).save(f'{RC}/aerial/{K}_midraw.png'); json.dump(js, open(f'{RC}/{K}_mid_h.json', 'w'), separators=(',', ':'))
        else:
            im = Image.fromarray(a).resize((1120, 1120), Image.LANCZOS)
            from PIL import ImageEnhance
            ImageEnhance.Color(im).enhance(1.1).save(f'{RC}/assets/{K}_far.jpg', quality=82)
            json.dump(js, open(f'{RC}/assets/{K}_far.json', 'w'), separators=(',', ':'))
        print(name, 'done')

if __name__ == '__main__':
    cmd, K = sys.argv[1], sys.argv[2]; f = list(map(float, sys.argv[3:]))
    {'osm': osm, 'aerial': aerial, 'elev': elev, 'rings': rings}[cmd](K, *f)
