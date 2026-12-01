import json, sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
def fix(img_path, h, out):
    im=np.asarray(Image.open(img_path).convert('RGB')).astype(float); H,W=im.shape[:2]
    N=h['N']; z=np.array(h['v'],float).reshape(N,N)[::-1]
    z=ndi.zoom(z,(H/N,W/N),order=1)
    r,g,b=im[...,0],im[...,1],im[...,2]; lum=im.mean(-1)
    blue=((b>r+8)&(lum<140))|(lum<14)
    land=(r>b+6)&(lum>30)
    sea=(z<=0.5)|(blue&(z<25))|((z<=8)&~land); sea=ndi.binary_opening(sea,iterations=2)
    dist=ndi.distance_transform_edt(sea)*(2*h['R']/W)   # metres from shore
    rng=np.random.default_rng(3); n=ndi.gaussian_filter(rng.normal(0,1,(H,W)),2)*4
    base=np.stack([20+n,62+n*1.2,92+n*1.4],-1)
    keep=np.clip(1-dist/350,0,1)[...,None]*0.7           # keep real near-shore water colour
    keep=keep*(lum[...,None]>14)*(np.abs(b-g)[...,None]<60)*~(((lum>95)&((im.max(-1)-im.min(-1))<0.3*im.max(-1)))[...,None])
    res=np.where(sea[...,None], im*keep+base*(1-keep), im)
    Image.fromarray(np.clip(res,0,255).astype(np.uint8)).save(out,quality=84)
k=sys.argv[1]
fix(f'assets/{k}_far.jpg', json.load(open(f'assets/{k}_far.json')), f'assets/{k}_far.jpg')
fix(f'assets/{k}_mid.jpg', json.load(open(f'assets/{k}_mid.json')), f'assets/{k}_mid.jpg')
Image.open(f'assets/{k}_far.jpg').resize((500,500)).save('/tmp/lvfar.jpg'); Image.open(f'assets/{k}_mid.jpg').resize((500,500)).save('/tmp/lvmid.jpg')
