import json, re, sys, numpy as np
sys.path.insert(0,'tools')
from geoinfo import pts
from PIL import Image, ImageDraw
SRC=open('game.js').read()
def extent(k):
    kk={'mp':'mpr','sc':'scv'}.get(k,k); m=re.search(r"\n  %s: \{.*?aerial: \[([^\]]+)\]"%kk,SRC,re.S); return [float(v) for v in m.group(1).split(',')]
def masks(k, ex, mpp=1.0):
    W=int((ex[1]-ex[0])/mpp); H=int((ex[3]-ex[2])/mpp); out={}
    geos=[f'geo_{k}.txt'] if k not in('sc','mp') else [f'geo_{k}.txt']
    for code in 'FGBTAW':
        im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im)
        for l in open(geos[0]).read().strip().split('\n'):
            if l[0]!=code: continue
            p=[((x-ex[0])/mpp,(ex[3]-y)/mpp) for x,y in pts(l)]
            if len(p)>2: d.polygon(p,fill=255)
            elif code=='T': x,y=p[0]; d.ellipse((x-6,y-6,x+6,y+6),fill=255)
        out[code]=np.asarray(im)>0
    return out,W,H
def count(k, flat, ex=None):
    ex=ex or extent(k); m,W,H=masks(k,ex); c={'F':0,'G':0,'B':0,'T':0,'n':len(flat)//3,'big':0}
    for i in range(0,len(flat),3):
        x,y,r=flat[i],flat[i+1],flat[i+2]/10; px=int(x-ex[0]); py=int(ex[3]-y)
        if r>=2.2: c['big']+=1
        if 0<=px<W and 0<=py<H and r>=2.2:
            for code in 'FGBT':
                if m[code][py,px]: c[code]+=1
    return c
if __name__=='__main__':
    for k in sys.argv[1:]:
        print(k, count(k, json.load(open(f'assets/{k}_trees.json'))))
