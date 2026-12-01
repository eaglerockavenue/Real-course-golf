import json, re, sys, math, numpy as np
sys.path.insert(0,'tools')
from geoinfo import pts
from treeqa import extent, masks
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
def load(k):
    ex=extent(k); im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB'); W=int(ex[1]-ex[0]); H=int(ex[3]-ex[2])
    a=np.asarray(im.resize((W,H),Image.BICUBIC)).astype(float)/255; lum=0.3*a[...,0]+0.59*a[...,1]+0.11*a[...,2]
    m,_,_=masks(k,ex)
    cor=Image.new('L',(W,H),0); d=ImageDraw.Draw(cor)
    for l in open(f'geo_{k}.txt').read().strip().split('\n'):
        if l[0]!='H': continue
        par=int(l.split(' ')[0].split('/')[1]) if '/' in l.split(' ')[0] else 4
        p=pts(l); L=sum(math.dist(p[i],p[i-1]) for i in range(1,len(p))); s0=30 if par==3 else 60
        # sub-line from s0
        q=[]; acc=0
        for i in range(1,len(p)):
            seg=math.dist(p[i],p[i-1])
            if acc+seg>s0:
                t=max(0,(s0-acc)/seg) if not q else 0
                if not q: q.append((p[i-1][0]+(p[i][0]-p[i-1][0])*t,p[i-1][1]+(p[i][1]-p[i-1][1])*t))
                q.append(p[i])
            acc+=seg
        if len(q)>1: d.line([(x-ex[0],ex[3]-y) for x,y in q],fill=255,width=24)
    m['C']=np.asarray(cor)>0
    turf=m['F']|m['G']|m['B']|m['T']|m['C']
    return ex,lum,m,turf,W,H
def score(lum,bg,x,y,r,ex,W,H):
    px=int(x-ex[0]); py=int(ex[3]-y)
    if not(2<=px<W-2 and 2<=py<H-2): return None
    v=lum[py-1:py+2,px-1:px+2].mean(); return v, bg[py,px], px, py
if __name__=='__main__':
    for k in sys.argv[1:]:
        ex,lum,m,turf,W,H=load(k); bg=ndi.uniform_filter(lum,31); Lf=float(np.median(lum[m['F']])) if m['F'].any() else float(np.median(lum[m['G']]))
        flat=json.load(open(f'assets/{k}_trees.json')); ins=[];outs=[]
        for i in range(0,len(flat),3):
            s=score(lum,bg,flat[i],flat[i+1],flat[i+2]/10,ex,W,H)
            if not s: continue
            (ins if turf[s[3],s[2]] else outs).append(s[0]/Lf)
        pc=lambda a:[round(float(v),2) for v in np.percentile(a,[10,25,50,75,90])] if len(a) else []
        print(k,'Lf',round(Lf,2),'turf-zone',len(ins),pc(ins),'elsewhere',len(outs),pc(outs))
