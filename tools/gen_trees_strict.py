import json, sys, numpy as np
sys.path.insert(0,'tools')
from geoinfo import pts
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
K=sys.argv[1]; ex=json.loads(sys.argv[2]); mpp=(ex[1]-ex[0])/__import__('PIL.Image').Image.open(__import__('os').environ.get('AER',f'aerial/{K}_raw.png')).size[0]
a=np.asarray(Image.open(__import__('os').environ.get('AER','aerial/'+K+'_raw.png')).convert('RGB')).astype(float); R,G,B=a[...,0],a[...,1],a[...,2]; H,W=R.shape
lum=0.3*R+0.59*G+0.11*B; ls=ndi.gaussian_filter(lum,1.0); bg=ndi.uniform_filter(lum,61)
mk=Image.new('L',(W,H),0); d=ImageDraw.Draw(mk)
X=lambda x:(x-ex[0])/mpp; Y=lambda y:(ex[3]-y)/mpp
for l in open('geo_'+K+'.txt').read().strip().split('\n'):
    if l[0] in 'GFTB':
        p=[(X(x),Y(y)) for x,y in pts(l)]
        if len(p)>2: d.polygon(p,fill=255)
    if l[0]=='K': d.line([(X(x),Y(y)) for x,y in pts(l)],fill=255,width=4)
    if l[0]=='A':
        p=[(X(x),Y(y)) for x,y in pts(l)]; d.polygon(p,fill=255); d.line(p+[p[0]],fill=255,width=8)
cm=Image.new('L',(W,H),0); ImageDraw.Draw(cm).polygon([(X(x),Y(y)) for x,y in pts(next(l for l in open('geo_'+K+'.txt') if l[0]=='C'))],fill=255)
inC=ndi.binary_dilation(np.asarray(cm)>0,iterations=50)
rng_=np.zeros((H,W),bool)
turf=np.asarray(mk)>0; turf=ndi.binary_dilation(turf,iterations=2)
water=((B>G-6)&(lum<110)) if __import__('os').environ.get('NOWATER')!='1' else np.zeros_like(lum,bool)
tex=np.sqrt(np.maximum(ndi.uniform_filter(lum**2,5)-ndi.uniform_filter(lum,5)**2,0))
open_g=ndi.uniform_filter(((G>R+10)&(ls>70)).astype(float),15)
fw=Image.new('L',(W,H),0); dfw=ImageDraw.Draw(fw)
for l in open('geo_'+K+'.txt').read().strip().split('\n'):
    if l[0] in 'FG':
        p=[(X(x),Y(y)) for x,y in pts(l)]
        if len(p)>2: dfw.polygon(p,fill=255)
fd=ndi.distance_transform_edt(np.asarray(fw)==0)*mpp
dark=(ls<float(__import__('os').environ.get('LS','62')))&(~rng_|(ls<40))&(ls<bg-float(__import__('os').environ.get('BGD','10')))&(inC|(ls<70))&(G>R+float(__import__('os').environ.get('GR','4')))&(G>B+float(__import__('os').environ.get('GB','4')))&~turf&~water&(ls>20)&((tex>5)|(fd>22))
dark=ndi.binary_opening(dark,iterations=1)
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
json.dump(flat,open('assets/'+K+'_trees.json','w'),separators=(',',':')); print('trees',len(flat)//3)
im=Image.open('assets/'+K+'_aerial.jpg').convert('RGB').crop((100,0,900,700)); dd=ImageDraw.Draw(im)
for i in range(0,len(flat),3):
    px,py=X(flat[i])-100,Y(flat[i+1])-0; q=flat[i+2]/10/mpp
    if 0<=px<800 and 0<=py<700: dd.ellipse((px-q,py-q,px+q,py+q),outline=(255,0,255),width=1)
im.save('/tmp/'+K+'_tv.jpg',quality=85)
# keep the line of play open: nothing within ~9 m of a hole's centre line
from shapely.geometry import LineString, Point
lines=[LineString(pts(l)) for l in open('geo_'+K+'.txt').read().strip().split('\n') if l[0]=='H']
out=[]
for i in range(0,len(flat),3):
    p=Point(flat[i],flat[i+1]); r=flat[i+2]/10
    if min(L.distance(p) for L in lines)<9+r*0.6: continue
    out+=flat[i:i+3]
json.dump(out,open('assets/'+K+'_trees.json','w'),separators=(',',':')); print('after line clear',len(out)//3)
