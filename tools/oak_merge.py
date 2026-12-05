# Oak Quarry terrain: 4 m (or old 7 m) base everywhere, 2 m quarry lidar blended in, written at 3 m
import sys, pickle, numpy as np
from scipy.ndimage import map_coordinates
A64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
def old():
    L = open('/tmp/elev_oak_orig.txt').read().split('\n'); S, X0, X1, Y0, Y1, mn, sc = map(float, L[0].split()[1].split(','))
    nx = int(round((X1 - X0) / S)) + 1; ny = int(round((Y1 - Y0) / S)) + 1; s = L[1]
    q = np.array([A64.index(s[2 * i]) * 64 + A64.index(s[2 * i + 1]) for i in range(nx * ny)]).reshape(ny, nx) / sc + mn
    return {'z': q, 'X0': X0, 'Y0': Y0, 'S': S}
base = pickle.load(open(sys.argv[1], 'rb')) if len(sys.argv) > 1 else old()
q2 = pickle.load(open('/tmp/oak_q2.pkl', 'rb'))
S = 3; X0, X1, Y0, Y1 = -750, 738, -915, 933
xs = np.arange(X0, X1 + 0.1, S); ys = np.arange(Y0, Y1 + 0.1, S); XX, YY = np.meshgrid(xs, ys)
samp = lambda g: map_coordinates(g['z'], [(YY - g['Y0']) / g['S'], (XX - g['X0']) / g['S']], order=1, mode='nearest')
Zb = samp(base); Zq = samp(q2)
qx1 = q2['X0'] + (q2['z'].shape[1] - 1) * q2['S']; qy1 = q2['Y0'] + (q2['z'].shape[0] - 1) * q2['S']
d = np.minimum.reduce([XX - q2['X0'], qx1 - XX, YY - q2['Y0'], qy1 - YY]); w = np.clip(d / 25, 0, 1); w = w * w * (3 - 2 * w)
off = np.median((Zq - Zb)[w > 0.99]); print('base vs lidar median offset', round(float(off), 2))
Z = Zb * (1 - w) + Zq * w
sys.path.insert(0, 'tools'); from hi_elev import write_elev
write_elev('oak', {'z': Z, 'X0': X0, 'Y0': Y0, 'S': S})
