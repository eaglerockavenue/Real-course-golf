import json, sys, pickle, numpy as np
sys.path.insert(0,'tools')
from treeqa import masks
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
def run(k, raw, ex, out=None, viz=None):
    a=np.asarray(Image.open(raw).convert('RGB')).astype(float); R,G,B=a[...,0],a[...,1],a[...,2]; H,W=R.shape
    lum=0.3*R+0.59*G+0.11*B; ls=ndi.gaussian_filter(lum,1.0); bg=ndi.uniform_filter(lum,61)
    m,_,_=masks(k,ex); wat=ndi.binary_dilation(m['A']|m['W'],iterations=5); turf=ndi.binary_dilation(m['G']|m['B']|m['T'],iterations=3)
    dark=(ls<86)&(ls<bg-7)&(G>R+6)&(G>B+8)&~wat&~turf&(ls>40)
    dark=ndi.binary_opening(dark,iterations=1)
    dist=ndi.distance_transform_edt(dark); flat=[]; taken=np.zeros((H,W),bool)
    pk=np.argwhere((dist==ndi.maximum_filter(dist,size=9))&(dist>=2.0))
    for y,x in sorted(pk.tolist(),key=lambda q:-dist[q[0],q[1]]):
        if taken[y,x]: continue
        r=min(float(dist[y,x])+1.0,9.5); q=int(r*0.9)+1; taken[max(0,y-q):y+q+1,max(0,x-q):x+q+1]=True
        flat+=[int(round(ex[0]+x+0.5)),int(round(ex[3]-y-0.5)),int(round(max(r,2.7)*10))]
    # fill big dark masses with extra crowns
    big=dark&(dist>=3)&~taken; ys,xs=np.where(big); rng=np.random.default_rng(3)
    for i in rng.permutation(len(ys)):
        y,x=ys[i],xs[i]
        if taken[y,x]: continue
        r=min(float(dist[y,x])+1.0,7); q=int(r)+1; taken[max(0,y-q):y+q+1,max(0,x-q):x+q+1]=True
        flat+=[int(round(ex[0]+x+0.5)),int(round(ex[3]-y-0.5)),int(round(max(r,2.7)*10))]
    json.dump(flat,open(out or f'assets/{k}_trees.json','w'),separators=(',',':')); print(k,'trees',len(flat)//3)
    if viz:
        x0,y1,half,sc=viz; im=Image.open(raw).convert('RGB'); X=lambda x:x-ex[0]; Y=lambda y:ex[3]-y
        c=im.crop((X(x0),Y(y1),X(x0)+2*half,Y(y1)+2*half)).resize((2*half*sc,2*half*sc),Image.LANCZOS); d=ImageDraw.Draw(c)
        for i in range(0,len(flat),3):
            px,py=(X(flat[i])-X(x0))*sc,(Y(flat[i+1])-Y(y1))*sc
            if 0<=px<c.size[0] and 0<=py<c.size[1]: q=flat[i+2]/10*sc; d.ellipse((px-q,py-q,px+q,py+q),outline=(0,255,0),width=2)
        c.save(f'/tmp/{k}_tv.jpg',quality=85)
    return flat
if __name__=='__main__':
    run('bm','aerial/bm_aerial_raw2.jpg',[-700.0,743.0,-980.0,700.0],viz=(-150,350,200,3))
