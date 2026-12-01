import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
import sys; k=sys.argv[1]; raw=Image.new('RGB',(1560,1560))
for j in range(3):
    im=Image.open(f'aerial/mid_{k}_{j}.jpg').convert('RGB'); sx=im.size[0]/3124; sy=im.size[1]/1121
    raw.paste(im.crop((0,0,round(3120*sx),round(1040*sy))).resize((1560,520),Image.LANCZOS),(0,j*520))
raw=raw.resize((2184,2184),Image.LANCZOS); im=np.asarray(raw).astype(float); H,W=im.shape[:2]
m=json.load(open(f'{k}_mid_h.json')); N=m['N']; z=np.array(m['v'],float).reshape(N,N)[::-1]
z=ndi.zoom(z,W/N,order=3)[:H,:W]; m0=json.load(open(f'{k}_mid_h.json')); px=2*m0['R']/W; z=ndi.gaussian_filter(z,40/px)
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
json.dump({'R':m['R'],'S':m['S'],'N':N,'v':m['v']},open(f'assets/{k}_mid.json','w'),separators=(',',':'))
o.resize((600,600)).save(f'/tmp/mid_{k}.jpg'); print('ok')
