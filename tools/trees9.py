import json, sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
def run(k, T1, D, win=None, minr=1.6):
    ex=json.load(open('assets/meta9.json'))[k]['aerial']; canvas=Image.open(f'assets/{k}_aerial.jpg').convert('RGB'); W,H=canvas.size
    mpp=(ex[1]-ex[0])/W; w2,h2=int(W*mpp),int(H*mpp); b=np.asarray(canvas.resize((w2,h2),Image.BICUBIC)).astype(float)/255
    rr,gg,bb_=b[...,0],b[...,1],b[...,2]; vv=b.max(-1); mn=b.min(-1); sat=(vv-mn)/(vv+1e-6); lum=0.3*rr+0.59*gg+0.11*bb_
    bg=ndi.uniform_filter(lum,31); green=(gg>=rr*0.95)&(gg>=bb_*0.95)
    tm=ndi.binary_opening((lum<T1)&(lum<bg-D)&green&(sat>0.12),iterations=1)
    dist=ndi.distance_transform_edt(tm); mx=ndi.maximum_filter(dist,size=7); peaks=np.argwhere((dist==mx)&(dist>=1.5))
    taken=np.zeros_like(tm); flat=[]
    for (yy,xx) in sorted(peaks.tolist(),key=lambda q:-dist[q[0],q[1]]):
        if taken[yy,xx]: continue
        rad=float(dist[yy,xx])+0.8
        taken[max(0,int(yy-rad)):min(h2,int(yy+rad)+1),max(0,int(xx-rad)):min(w2,int(xx+rad)+1)]=True
        gx=ex[0]+(xx+0.5)/w2*(ex[1]-ex[0]); gy=ex[3]-(yy+0.5)/h2*(ex[3]-ex[2])
        if rad>=minr: flat+=[int(round(gx)),int(round(gy)),int(round(min(rad,9)*10))]
    open(f'assets/{k}_trees.json','w').write(json.dumps(flat,separators=(',',':'))); print(k,len(flat)//3)
    if win:
        x0,y1,x1,y0=win; X=lambda x:(x-ex[0])/mpp; Y=lambda y:(ex[3]-y)/mpp; sc=6
        c=canvas.crop((int(X(x0)),int(Y(y1)),int(X(x1)),int(Y(y0)))); c=c.resize((c.size[0]*sc,c.size[1]*sc),Image.LANCZOS); dr=ImageDraw.Draw(c)
        for i in range(0,len(flat),3):
            x,y,r=flat[i],flat[i+1],flat[i+2]/10
            if x0<x<x1 and y0<y<y1:
                px=(X(x)-int(X(x0)))*sc; py=(Y(y)-int(Y(y1)))*sc; q=r/mpp*sc; dr.ellipse((px-q,py-q,px+q,py+q),outline=(255,0,0),width=2)
        c.save(f'/tmp/{k}_t.jpg')
if __name__=='__main__':
    k=sys.argv[1]; run(k,float(sys.argv[2]),float(sys.argv[3]),[int(v) for v in sys.argv[4:8]] if len(sys.argv)>7 else None)
