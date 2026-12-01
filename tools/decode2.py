import zlib, numpy as np
from PIL import Image
def bits_of(files, W=3124, H=1121, B=8):
    cols, rows = W // B, H // B; out=[]
    for f in files:
        a = np.asarray(Image.open(f).convert('L')).astype(float); sh, sw = a.shape; sx, sy = sw / W, sh / H
        for r in range(rows):
            for c in range(cols):
                x0=int((c*B+B*0.3)*sx); x1=max(x0+1,int((c*B+B*0.7)*sx)); y0=int((r*B+B*0.3)*sy); y1=max(y0+1,int((r*B+B*0.7)*sy))
                out.append(a[y0:y1+1,x0:x1+1].mean())
    return np.array(out)
def decode(files, B=8):
    v = bits_of(files, B=B); bits = (v < 128).astype(np.uint8)
    data = np.packbits(bits[: len(bits)//8*8]).tobytes()
    n = int.from_bytes(data[:4], 'big')
    return zlib.decompress(data[4:4+n], -15), v
