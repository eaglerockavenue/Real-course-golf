import json, sys, numpy as np
sys.path.insert(0,'tools')
from treefix import load
from treeqa import extent
from treeblob import hess, SIG
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
def detect(k, T=0.03, RT=0.3, Tt=0.045, dense=0.62):
    keep={'ike':0.8}.get(k,0.66)
    ex,lum,m,turf,W,H=load(k); Hs=hess(lum)
    a=np.asarray(Image.open(f'assets/{k}_aerial.jpg').convert('RGB').resize((W,H),Image.BICUBIC)).astype(float)/255
    rr,gg,bb=a[...,0],a[...,1],a[...,2]; vv=a.max(-1); sat=(vv-a.min(-1))/(vv+1e-6); green=(gg>=rr*0.95)&(gg>=bb*0.95)&(sat>0.12)
    green=ndi.uniform_filter(green.astype(float),3)>0.5
    Lf=float(np.median(lum[m['F']])) if m['F'].any() else float(np.median(lum[m['G']]))
    loc=ndi.uniform_filter(lum,41); l3=ndi.uniform_filter(lum,3); mu9=ndi.uniform_filter(lum,9); sd9=np.sqrt(np.maximum(ndi.uniform_filter(lum*lum,9)-mu9*mu9,0))
    wat=np.zeros((H,W),bool)
    try:
        from treeqa import masks as _m
    except Exception: pass
    old=json.load(open(f'assets/{k}_trees.json')) if not hasattr(detect,'src') else json.load(open(detect.src%k))
    cand=[]  # (strength, x_px, y_px, r)
    # 1) fresh blobs
    for si,s in enumerate(SIG):
        lmin,lmax=Hs[si]; cs=min(1.0,max(0.75,Lf/0.45)); thr=np.where(turf,Tt,T)*cs
        pk=(lmin==ndi.maximum_filter(lmin,size=int(2*s)+3))&(lmin>thr)&(lmin>np.where(turf,RT,0.22)*lmax)&green&(l3<loc-0.02)&(l3<0.42)&(sd9>0.032)
        if s>=4: pk&=(l3<0.72*Lf)
        pk&=(~turf)|(l3<0.6*Lf)
        ys,xs=np.where(pk)
        desert=k in ('rc','sc','mp','oak','tr')
        for y,x in zip(ys,xs):
            if s<2 and not desert:
                if lmin[y,x]<1.5*thr[y,x]: continue
                cand.append((float(lmin[y,x]),x,y,2.7))
            else: cand.append((float(lmin[y,x]),x,y,min(9,max(1.8,s*1.55))))
    # 2) dense woodland members of the old set
    for i in range(0,len(old),3):
        px=int(old[i]-ex[0]); py=int(ex[3]-old[i+1])
        if not(3<=px<W-3 and 3<=py<H-3) or turf[py,px]: continue
        if (loc[py,px]<dense*Lf and l3[py,px]<dense*Lf and green[py,px]) or (green[py,px] and ((mu9[py,px]<keep*Lf and sd9[py,px]>0.03) or (mu9[py,px]<max(keep,0.74)*Lf and sd9[py,px]>0.05))): cand.append((0.02,px,py,old[i+2]/10))
    cand.sort(key=lambda c:-c[0]); taken=np.zeros((H,W),bool); flat=[]
    for st,x,y,r in cand:
        if taken[y,x]: continue
        q=int(r*0.8)+1; taken[max(0,y-q):y+q+1,max(0,x-q):x+q+1]=True
        flat+=[int(round(ex[0]+x+0.5)),int(round(ex[3]-y-0.5)),int(round(r*10))]
    return ex,W,H,flat,len(old)//3
def viz(k,flat,ex,W,H,cx,cy,half,tag=''):
    im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB').resize((W,H),Image.BICUBIC)
    x0,y0=int(cx-half-ex[0]),int(ex[3]-(cy+half)); sc=max(2,900//(2*half))
    c=im.crop((x0,y0,x0+2*half,y0+2*half)).resize((2*half*sc,2*half*sc),Image.LANCZOS); o=Image.new('RGB',(c.size[0]*2,c.size[1])); o.paste(c,(0,0)); d=ImageDraw.Draw(c)
    for i in range(0,len(flat),3):
        px,py=(flat[i]-ex[0]-x0)*sc,(ex[3]-flat[i+1]-y0)*sc
        if 0<=px<c.size[0] and 0<=py<c.size[1]: q=flat[i+2]/10*sc; d.ellipse((px-q,py-q,px+q,py+q),outline=(0,255,0),width=2)
    o.paste(c,(c.size[0],0)); o.save(f'/tmp/viz_{k}{tag}.jpg',quality=85)
if __name__=='__main__':
    k=sys.argv[1]; ex,W,H,flat,n0=detect(k); print(k,n0,'->',len(flat)//3)
    if len(sys.argv)>4: viz(k,flat,ex,W,H,int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
