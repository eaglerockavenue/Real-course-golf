import json, sys, numpy as np
sys.path.insert(0,'tools')
from treefix import load, score
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
k=sys.argv[1]; cx,cy,half=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); t1,t2=float(sys.argv[5]),float(sys.argv[6])
ex,lum,m,turf,W,H=load(k); bg=ndi.uniform_filter(lum,31); Lf=float(np.median(lum[m['F']])) if m['F'].any() else float(np.median(lum[m['G']]))
im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB').resize((W,H),Image.BICUBIC)
x0,y0=int(cx-half-ex[0]),int(ex[3]-(cy+half)); sc=1000//(2*half) or 1; sc=max(sc,2)
c=im.crop((x0,y0,x0+2*half,y0+2*half)).resize((2*half*sc,2*half*sc),Image.LANCZOS); o=Image.new('RGB',(c.size[0]*2,c.size[1])); o.paste(c,(0,0)); d=ImageDraw.Draw(c)
flat=json.load(open(f'assets/{k}_trees.json'))
for i in range(0,len(flat),3):
    s=score(lum,bg,flat[i],flat[i+1],flat[i+2]/10,ex,W,H)
    if not s: continue
    px,py=(s[2]-x0)*sc,(s[3]-y0)*sc
    if 0<=px<c.size[0] and 0<=py<c.size[1]:
        r=s[0]/Lf; col=(0,255,0) if r<t1 else ((255,255,0) if r<t2 else (255,0,0)); q=flat[i+2]/10*sc; d.ellipse((px-q,py-q,px+q,py+q),outline=col,width=2)
o.paste(c,(c.size[0],0)); o.save(f'/tmp/viz_{k}.jpg',quality=85); print(o.size)
