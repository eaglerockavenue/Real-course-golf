# fair-weather cumulus sky for the dome: rows = zenith (top) .. 0.52*pi below zenith (bottom), columns = full azimuth
import numpy as np, sys
from scipy.ndimage import map_coordinates
from PIL import Image
W, H = 8192, 2048; seed = int(sys.argv[1]) if len(sys.argv) > 1 else 3; cov = float(sys.argv[2]) if len(sys.argv) > 2 else 0.56
out = sys.argv[3] if len(sys.argv) > 3 else '/home/claude/rc/assets/sky_fair.jpg'
rng = np.random.default_rng(seed); N = 256; G = rng.random((N, N))
def noise(x, y): return map_coordinates(G, [y % N, x % N], order=3, mode='grid-wrap')
th = (np.arange(H) + 0.5) / H * 0.52 * np.pi          # angle from zenith
az = (np.arange(W) + 0.5) / W * 2 * np.pi
TH, AZ = np.meshgrid(th, az, indexing='ij'); el = np.pi / 2 - TH
sel = np.clip(np.sin(el), 0.02, 1)
d = 1.6 / sel                                          # km to a cloud deck 1.6 km up
px, py = d * np.cos(AZ), d * np.sin(AZ)
def fbm(x, y, o=6):
    s, a, f, n = 0, 0.5, 1, 0
    for i in range(o): s += a * noise(x * f + i * 37.1, y * f - i * 21.7); n += a; a *= 0.5; f *= 2.03
    return s / n
base = fbm(px * 2.2, py * 2.2, 3)                      # where cloud fields are
det = fbm(px * 7.0 + 11, py * 7.0 - 5, 6)              # puffy detail
dens = base * 0.62 + det * 0.38
c = np.clip((dens - cov) / 0.03, 0, 1); c = c * c * (3 - 2 * c)
core = np.clip((dens - cov - 0.05) / 0.12, 0, 1)        # thick centres read greyer from below
sun = np.array([-0.78, 0.33]); sun /= np.linalg.norm(sun)
lit = fbm((px + sun[0] * 0.1) * 7.0 + 11, (py + sun[1] * 0.1) * 7.0 - 5, 6) * 0.38 + base * 0.62
rim = np.clip((dens - lit) * 6 + 0.5, 0, 1)            # edge facing the sun is brighter
# sky: deep blue up top, paler toward the horizon
t = np.clip(1 - el / (np.pi / 2), 0, 1)
zen, mid, hor = np.array([38, 98, 196]), np.array([92, 150, 222]), np.array([196, 214, 230])
sky = np.where(t[..., None] < 0.6, zen + (mid - zen) * (t / 0.6)[..., None] ** 1.2, mid + (hor - mid) * ((t - 0.6) / 0.4).clip(0, 1)[..., None] ** 1.6)
cloud = (np.array([250, 251, 252]) * (1 - 0.12 * core[..., None]) * (0.93 + 0.07 * rim[..., None]))
cloud = cloud - np.array([10, 8, 2]) * core[..., None]
from scipy.ndimage import gaussian_filter
below = np.roll(c, -int(H * 0.012), axis=0)          # cloud cover a little toward the horizon
bot = gaussian_filter(np.clip(c - below, 0, 1), 2)       # flat bases read grey from below
cloud = cloud - np.array([46, 40, 30]) * bot[..., None]
top = gaussian_filter(np.clip(c - np.roll(c, int(H * 0.008), axis=0), 0, 1), 1.5)
cloud = np.minimum(255, cloud + 6 * top[..., None])
fade = np.clip((el - np.radians(1.5)) / np.radians(9), 0, 1) ** 0.7  # distant clouds melt into haze
hi = np.clip((np.radians(50) - el) / np.radians(22), 0, 1)  # clouds sit low in the sky, as in the photos
a = (c * fade * hi)[..., None] * 0.98
img = sky * (1 - a) + cloud * a
hz = np.clip(1 - el / np.radians(4), 0, 1)[..., None]  # soft haze band at the horizon
img = img * (1 - hz * 0.6) + np.array([206, 218, 228]) * hz * 0.6
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out, quality=88)
print(out, round(float(c.mean()), 3))
