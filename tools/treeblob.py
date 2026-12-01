import json, sys, numpy as np
sys.path.insert(0,'tools')
from treefix import load
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
SIG=[1.5,2.5,4.0,6.0]
def hess(lum):
    out=[]
    for s in SIG:
        xx=ndi.gaussian_filter(lum,s,order=(0,2))*s*s; yy=ndi.gaussian_filter(lum,s,order=(2,0))*s*s; xy=ndi.gaussian_filter(lum,s,order=(1,1))*s*s
        tr=xx+yy; df=np.sqrt(((xx-yy)/2)**2+xy**2); out.append((tr/2-df, tr/2+df))  # lmin,lmax
    return out
def classify(k, T=0.03, RT=0.3, Tt=0.045, dense=0.62):
    ex,lum,m,turf,W,H=load(k); Hs=hess(lum); flat=json.load(open(f'assets/{k}_trees.json'))
    Lf=float(np.median(lum[m['F']])) if m['F'].any() else float(np.median(lum[m['G']]))
    loc=ndi.uniform_filter(lum,41)  # neighbourhood brightness: dense woodland is dark all around
    keep=[];res=[]
    for i in range(0,len(flat),3):
        x,y,r=flat[i],flat[i+1],flat[i+2]/10; px=int(x-ex[0]); py=int(ex[3]-y)
        if not(3<=px<W-3 and 3<=py<H-3): res.append(0); continue
        best=-1;br=0
        for si,s in enumerate(SIG):
            if not(0.45*r<=s<=1.3*r+0.6): continue
            # search small neighbourhood for the blob centre
            lm=Hs[si][0][py-2:py+3,px-2:px+3]; j=np.unravel_index(lm.argmax(),lm.shape); v=lm[j]; mx=Hs[si][1][py-2+j[0],px-2+j[1]]
            if v>best: best=v; br=v/max(mx,1e-6)
        inturf=turf[py,px]
        ok=(best>(Tt if inturf else T) and br>RT)
        if not ok and not inturf and loc[py,px]<dense*Lf and lum[py-1:py+2,px-1:px+2].mean()<dense*Lf: ok=True   # inside dense dark woodland
        res.append(1 if ok else 0)
    return ex,lum,W,H,flat,res
def viz(k,cx,cy,half,**kw):
    ex,lum,W,H,flat,res=classify(k,**kw)
    im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB').resize((W,H),Image.BICUBIC)
    x0,y0=int(cx-half-ex[0]),int(ex[3]-(cy+half)); sc=max(2,900//(2*half))
    c=im.crop((x0,y0,x0+2*half,y0+2*half)).resize((2*half*sc,2*half*sc),Image.LANCZOS); o=Image.new('RGB',(c.size[0]*2,c.size[1])); o.paste(c,(0,0)); d=ImageDraw.Draw(c)
    for n,i in enumerate(range(0,len(flat),3)):
        px,py=(flat[i]-ex[0]-x0)*sc,(ex[3]-flat[i+1]-y0)*sc
        if 0<=px<c.size[0] and 0<=py<c.size[1]:
            q=flat[i+2]/10*sc; d.ellipse((px-q,py-q,px+q,py+q),outline=(0,255,0) if res[n] else (255,0,0),width=2)
    o.paste(c,(c.size[0],0)); o.save(f'/tmp/viz_{k}.jpg',quality=85); print(k,sum(res),len(res))
if __name__=='__main__':
    viz(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
