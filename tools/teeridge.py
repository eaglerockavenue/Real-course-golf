# fill dips between neighbouring tee pads so a forward tee pad never blocks the view from a tee behind it
# python3 teeridge.py K X0 Y0 S   (reads /tmp/K_elev.npy, writes it back and rewrites elev_K.txt)
import sys, math, os, numpy as np
sys.path.insert(0, '/home/claude/rc/tools')
from geoinfo import pts
from hi_elev import write_elev
K = sys.argv[1]; X0, Y0, S = map(float, sys.argv[2:5])
z = np.load(f'/tmp/{K}_elev.npy'); ny, nx = z.shape
L = [l for l in open(f'/home/claude/rc/geo_{K}.txt').read().split('\n') if l]
H = [pts(l) for l in L if l[0] == 'H']
T = [pts(l)[0] for l in L if l[0] == 'T']
gy, gx = np.mgrid[0:ny, 0:nx]; X = X0 + gx * S; Y = Y0 + gy * S
def padh(t):
    m = (X - t[0]) ** 2 + (Y - t[1]) ** 2 < 5 ** 2
    return float(z[m].max()) if m.any() else None
n = 0
for h in H:
    a0 = np.array(h[0], float); b0 = np.array(h[1], float); u = (b0 - a0) / np.linalg.norm(b0 - a0)
    # tees of this hole: near the first leg, behind or up to 140 m along it
    mine = sorted([t for t in T if -60 < np.dot(np.array(t) - a0, u) < 140 and abs(u[0] * (t[1] - a0[1]) - u[1] * (t[0] - a0[0])) < 25], key=lambda t: np.dot(np.array(t) - a0, u))
    for a, b in zip(mine, mine[1:]):
        d = math.dist(a, b)
        if d > 60 or d < 6: continue
        ha, hb = padh(a), padh(b)
        A = np.array(a, float); B = np.array(b, float); v = (B - A) / d
        s = np.clip((X - A[0]) * v[0] + (Y - A[1]) * v[1], 0, d); px = A[0] + v[0] * s; py = A[1] + v[1] * s
        off = np.hypot(X - px, Y - py); m = off < 9
        want = ha + (hb - ha) * s / d - 0.25 - np.clip(off - 4, 0, None) * 0.3
        low = m & (z < want)
        if low.any(): z[low] = want[low]; n += int(low.sum())
print(K, 'tee ridge cells raised', n)
np.save(f'/tmp/{K}_elev.npy', z)
os.chdir('/home/claude/rc'); write_elev(K, {'z': z, 'S': S, 'X0': X0, 'Y0': Y0})
