import json, numpy as np
from PIL import Image, ImageEnhance
from scipy import ndimage as ndi
mpp=0.9734480301101687; x0=-760.2872; yt=990.2396
canvas=Image.open('fuji_full.png').convert('RGB'); W,H=canvas.size
ex=[x0, x0+W*mpp, yt-H*mpp, yt]
canvas=ImageEnhance.Contrast(ImageEnhance.Color(canvas).enhance(1.12)).enhance(1.05)
canvas.save('assets/fuji_aerial.jpg',quality=84)
fa=Image.new('RGB',(1120,1120))
for j in range(2):
    im=Image.open(f'aerial/far_fuji_{j}.jpg').convert('RGB'); sx=im.size[0]/3124; sy=im.size[1]/1121
    fa.paste(im.crop((0,0,round(2240*sx),round(1120*sy))).resize((1120,560),Image.LANCZOS),(0,j*560))
ImageEnhance.Color(fa).enhance(1.1).save('assets/fuji_far.jpg',quality=82)
json.dump(json.load(open('fuji_data.json'))['far'],open('assets/fuji_far.json','w'),separators=(',',':'))
s=mpp; w2,h2=int(W*s),int(H*s); b=np.asarray(canvas.resize((w2,h2),Image.BILINEAR)).astype(float)/255
rr,gg,bb_=b[...,0],b[...,1],b[...,2]; vv=b.max(-1); mn=b.min(-1); sat=(vv-mn)/(vv+1e-6); lum=0.3*rr+0.59*gg+0.11*bb_
bg=ndi.uniform_filter(lum,25); green=(gg>=rr*0.95)&(gg>=bb_*0.95)
tm=ndi.binary_opening((lum<0.36)&(lum<bg-0.035)&green&(sat>0.12),iterations=1)
dist=ndi.distance_transform_edt(tm); mx=ndi.maximum_filter(dist,size=7); peaks=np.argwhere((dist==mx)&(dist>=1.5))
taken=np.zeros_like(tm); flat=[]
for (yy,xx) in sorted(peaks.tolist(),key=lambda q:-dist[q[0],q[1]]):
    if taken[yy,xx]: continue
    rad=float(dist[yy,xx])+0.8
    taken[max(0,int(yy-rad)):min(h2,int(yy+rad)+1),max(0,int(xx-rad)):min(w2,int(xx+rad)+1)]=True
    gx=ex[0]+(xx+0.5)/w2*(ex[1]-ex[0]); gy=ex[3]-(yy+0.5)/h2*(ex[3]-ex[2])
    if rad>=1.6: flat+=[int(round(gx)),int(round(gy)),int(round(min(rad,9)*10))]
open('assets/fuji_trees.json','w').write(json.dumps(flat,separators=(',',':')))
print([round(e,2) for e in ex], len(flat)//3)
