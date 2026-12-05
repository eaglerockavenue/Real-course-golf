import json, sys, numpy as np
sys.path.insert(0,'tools')
from geoinfo import pts
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
mpp=1492/2400; ex=[-752,740,-916,936]
a=np.asarray(Image.open('aerial/oak_raw.png').convert('RGB')).astype(float); R,G,B=a[...,0],a[...,1],a[...,2]; H,W=R.shape
lum=0.3*R+0.59*G+0.11*B; ls=ndi.gaussian_filter(lum,1.0); bg=ndi.uniform_filter(lum,61)
mk=Image.new('L',(W,H),0); d=ImageDraw.Draw(mk)
X=lambda x:(x-ex[0])/mpp; Y=lambda y:(ex[3]-y)/mpp
for l in open('geo_oak.txt').read().strip().split('\n'):
    if l[0] in 'GFTB':
        p=[(X(x),Y(y)) for x,y in pts(l)]
        if len(p)>2: d.polygon(p,fill=255)
    if l[0]=='K': d.line([(X(x),Y(y)) for x,y in pts(l)],fill=255,width=4)
    if l[0]=='A':
        p=[(X(x),Y(y)) for x,y in pts(l)]; d.polygon(p,fill=255); d.line(p+[p[0]],fill=255,width=8)
cm=Image.new('L',(W,H),0); ImageDraw.Draw(cm).polygon([(X(x),Y(y)) for x,y in pts(next(l for l in open('geo_oak.txt') if l[0]=='C'))],fill=255)
inC=ndi.binary_dilation(np.asarray(cm)>0,iterations=50)
rng_=np.zeros((H,W),bool)
turf=np.asarray(mk)>0; turf=ndi.binary_dilation(turf,iterations=2)
water=(B>G-6)&(lum<110)
tex=np.sqrt(np.maximum(ndi.uniform_filter(lum**2,5)-ndi.uniform_filter(lum,5)**2,0))
open_g=ndi.uniform_filter(((G>R+10)&(ls>70)).astype(float),15)
fw=Image.new('L',(W,H),0); dfw=ImageDraw.Draw(fw)
for l in open('geo_oak.txt').read().strip().split('\n'):
    if l[0] in 'FG':
        p=[(X(x),Y(y)) for x,y in pts(l)]
        if len(p)>2: dfw.polygon(p,fill=255)
fd=ndi.distance_transform_edt(np.asarray(fw)==0)*mpp
pond=Image.new('L',(W,H),0); dp=ImageDraw.Draw(pond)
for l in open('geo_oak.txt').read().strip().split('\n'):
    if l[0] in 'AW':
        p=[(X(x),Y(y)) for x,y in pts(l)]
        if len(p)>2: dp.polygon(p,fill=255)
water=ndi.binary_dilation(np.asarray(pond)>0,iterations=6)
dark=(ls<52)&(ls<bg-12)&(G>=R)&~turf&~water&inC&(ls>4)
dark=ndi.binary_opening(dark,iterations=1)
# drop long thin dark streaks (cliff-top shadows), keep round canopies
lab,nl=ndi.label(dark); objs=ndi.find_objects(lab); keep=np.zeros(nl+1,bool)
near_white=ndi.binary_dilation(ls>175,iterations=int(10/mpp))
for k,sl in enumerate(objs,1):
    yy,xx=np.nonzero(lab[sl]==k); n=len(yy)
    if n<4: continue
    cv=np.cov(np.vstack([yy,xx])) if n>2 else np.eye(2); ev=np.sort(np.linalg.eigvalsh(cv))
    elong=np.sqrt(ev[1]/max(ev[0],0.25)); length=4*np.sqrt(ev[1])*mpp
    wfrac=near_white[sl][lab[sl]==k].mean()
    if (elong>3.2 and length>18) or wfrac>0.5: continue
    keep[k]=True
dark=keep[lab]
dist=ndi.distance_transform_edt(dark)*mpp; flat=[]; taken=np.zeros((H,W),bool)
pk=np.argwhere((dist==ndi.maximum_filter(dist,size=11))&(dist>=1.6))
for y,x in sorted(pk.tolist(),key=lambda q:-dist[q[0],q[1]]):
    if taken[y,x]: continue
    r=min(float(dist[y,x])+0.8,6.5); q=int(r*0.95/mpp)+1; taken[max(0,y-q):y+q+1,max(0,x-q):x+q+1]=True
    flat+=[int(round(ex[0]+(x+0.5)*mpp)),int(round(ex[3]-(y+0.5)*mpp)),int(round(max(r,2.4)*10))]
big=dark&(dist>=2.2)&~taken; ys,xs=np.where(big); rng=np.random.default_rng(3)
for i in rng.permutation(len(ys)):
    y,x=ys[i],xs[i]
    if taken[y,x]: continue
    r=min(float(dist[y,x])+0.8,5); q=int(r/mpp)+1; taken[max(0,y-q):y+q+1,max(0,x-q):x+q+1]=True
    flat+=[int(round(ex[0]+(x+0.5)*mpp)),int(round(ex[3]-(y+0.5)*mpp)),int(round(max(r,2.4)*10))]
json.dump(flat,open('/tmp/oak_trees_new.json','w'),separators=(',',':')); print('trees',len(flat)//3)
im=Image.open('assets/oak_aerial.jpg').convert('RGB').crop((100,0,900,700)); dd=ImageDraw.Draw(im)
for i in range(0,len(flat),3):
    px,py=X(flat[i])-100,Y(flat[i+1])-0; q=flat[i+2]/10/mpp
    if 0<=px<800 and 0<=py<700: dd.ellipse((px-q,py-q,px+q,py+q),outline=(255,0,255),width=1)
im.save('/tmp/oak_tv.jpg',quality=85)
# keep the line of play open: nothing within ~9 m of a hole's centre line
from shapely.geometry import LineString, Point
lines=[LineString(pts(l)) for l in open('geo_oak.txt').read().strip().split('\n') if l[0]=='H']
out=[]
for i in range(0,len(flat),3):
    p=Point(flat[i],flat[i+1]); r=flat[i+2]/10
    if min(L.distance(p) for L in lines)<9+r*0.6: continue
    out+=flat[i:i+3]
json.dump(out,open('/tmp/oak_trees_new.json','w'),separators=(',',':')); print('after line clear',len(out)//3)

# no trees on the quarry walls: drop anything where the ground is steeper than ~40 degrees
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
EL=open('elev_oak.txt').read().split('\n'); S_,X0_,X1_,Y0_,Y1_,mn_,sc_=map(float,EL[0].split()[1].split(','))
nx_=int(round((X1_-X0_)/S_))+1; ny_=int(round((Y1_-Y0_)/S_))+1; s_=EL[1]
Z=np.array([A64.index(s_[2*i])*64+A64.index(s_[2*i+1]) for i in range(nx_*ny_)]).reshape(ny_,nx_)/sc_+mn_
gy,gx=np.gradient(Z,S_); slope=np.hypot(gx,gy); slope=ndi.maximum_filter(slope,3)
def steep(x,y):
    i=int(round((y-Y0_)/S_)); j=int(round((x-X0_)/S_))
    return 0<=i<ny_ and 0<=j<nx_ and slope[i,j]>0.85
out=[v for k in range(0,len(out),3) for v in out[k:k+3] if not steep(out[k],out[k+1])]
json.dump(out,open('/tmp/oak_trees_new.json','w'),separators=(',',':')); print('after slope',len(out)//3)
# hole 6 has no trees between the tee and the green (player's photos)
h6=next(LineString(pts(l)) for l in open('geo_oak.txt') if l.startswith('H6/'))
out=[v for k in range(0,len(out),3) for v in out[k:k+3] if h6.distance(Point(out[k],out[k+1]))>45]
json.dump(out,open('/tmp/oak_trees_new.json','w'),separators=(',',':')); print('after hole 6 clear',len(out)//3)
