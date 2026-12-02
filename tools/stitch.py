# stitch screenshot crops into an image: python3 stitch.py out.jpg W H cw ch id1 id2 ... (row-major tiles of cw x ch)
import sys, glob
from PIL import Image
D = '/tmp/claude-tool-results/65c61452-c75a-5bcd-bb18-bf9b0d99234e/'
out, W, H, cw, ch = sys.argv[1], *map(int, sys.argv[2:6]); ids = sys.argv[6:]
im = Image.new('RGB', (W, H)); cols = -(-W // cw)
for k, i in enumerate(ids):
    r, c = divmod(k, cols); w = min(cw, W - c * cw); h = min(ch, H - r * ch)
    im.paste(Image.open(glob.glob(D + f'mcp-claude-in-chrome-blob-{i}*.jpg')[0]).convert('RGB').crop((0, 0, w, h)), (c * cw, r * ch))
im.save(out, quality=86) if out.endswith('.jpg') else im.save(out)
print(out, im.size)
