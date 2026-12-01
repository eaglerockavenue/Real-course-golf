import json, sys, glob, numpy as np
from PIL import Image
from scipy import ndimage as ndi
D='/tmp/claude-tool-results/65c61452-c75a-5bcd-bb18-bf9b0d99234e'
def bake(k, ids, patch):
    ims=[Image.open(glob.glob(f'{D}/mcp-claude-in-chrome-blob-{i}-*.png')[0]).convert('RGB').resize((1092,1092)) for i in ids]
    raw=Image.new('RGB',(2184,2184))
    for im,(x,y) in zip(ims,[(0,0),(1092,0),(0,1092),(1092,1092)]): raw.paste(im,(x,y))
    im=np.asarray(raw).astype(float)
    if patch:
        for ox,oy in [(0,0),(1092,0),(0,1092),(1092,1092)]:
            cx,cy=ox+132,oy+408; y0,y1,x0,x1=cy-16,cy+30,cx-8,cx+24; im[y0:y1,x0:x1]=im[y0-50:y1-50,x0:x1]
    H,W=im.shape[:2]
    m=json.load(open(f'{k}_mid_h.json')); N=m['N']; z=np.array(m['v'],float).reshape(N,N)[::-1]
    z=ndi.zoom(z,W/N,order=3)[:H,:W]; px=6000/W; z=ndi.gaussian_filter(z,40/px)
    gy,gx=np.gradient(z,px)
    az=np.deg2rad(250); alt=np.deg2rad(28); sx,sy=np.sin(az),np.cos(az)
    nx,ny,nz=-gx,gy,np.ones_like(gx); n=np.sqrt(nx**2+ny**2+nz**2)
    shade=np.clip((nx*np.cos(alt)*sx+ny*np.cos(alt)*sy+nz*np.sin(alt))/n,0,1)
    hill=ndi.gaussian_filter(np.clip((np.hypot(gx,gy)-0.06)/0.2,0,1),8)
    base=im/255.0; s=shade[...,None]
    graded=base*(0.74+0.5*s)*np.concatenate([1+0.12*s,1+0.04*s,1-0.08*s],-1)
    out=base*(1-hill[...,None])+np.clip(graded,0,1)*hill[...,None]
    lu=out.mean(2,keepdims=True); out=np.clip(lu+(out-lu)*1.22,0,1)
    lu=out.mean(2,keepdims=True); out=np.clip(lu+(out-lu)*1.08,0,1); out=np.clip((out-0.45)*1.2+0.44,0,1)
    o=Image.fromarray((out*255).astype(np.uint8)).resize((2048,2048),Image.LANCZOS); o.save(f'assets/{k}_mid.jpg',quality=82)
    json.dump({'R':3000,'S':50,'N':N,'v':m['v']},open(f'assets/{k}_mid.json','w'),separators=(',',':'))
    o.resize((300,300)).save(f'/tmp/mid_{k}.jpg'); print(k,'ok')
bake('rc',['1795491326408','1795491326410','1795491326412','1795491326414'],True)
bake('mar',['1795491449472','1795491449473','1795491449475','1795491449476'],True)
bake('an',['1795491476877','1795491476878','1795491476880','1795491476881'],False)
