import sys, zlib, json
from PIL import Image
def decode(files, W=3124, H=1121, B=10):
    cols, rows = W // B, H // B
    bits = []
    for f in files:
        im = Image.open(f).convert('L'); sw, sh = im.size; sx, sy = sw / W, sh / H; px = im.load()
        for r in range(rows):
            for c in range(cols):
                x = int((c * B + B / 2) * sx); y = int((r * B + B / 2) * sy)
                bits.append(1 if px[x, y] < 128 else 0)
    data = bytearray()
    for i in range(0, len(bits) - 7, 8):
        v = 0
        for b in bits[i:i + 8]: v = v * 2 + b
        data.append(v)
    n = int.from_bytes(data[:4], 'big')
    return zlib.decompress(bytes(data[4:4 + n]), -15)
if __name__ == '__main__':
    out = decode(sys.argv[2:]); open(sys.argv[1], 'wb').write(out); print(len(out))
