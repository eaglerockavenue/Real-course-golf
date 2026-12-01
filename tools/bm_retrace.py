import numpy as np, sys, math, json
sys.path.insert(0,'tools')
from geoinfo import pts
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, Point, LineString
ex=[-700.0, 743.0, -980.0, 700.0]; X=lambda x:x-ex[0]; Y=lambda y:ex[3]-y
a=np.asarray(Image.open('ge/bm_ref.png').convert('RGB')).astype(float); R,G,B=a[...,0],a[...,1],a[...,2]; H_,W_=R.shape
valid=np.load('ge/bm_ref_w.npy')
L=open('geo_bm.txt').read().strip().split('\n')
holes=[pts(l) for l in L if l[0]=='H']; lines=[LineString(h) for h in holes]
CP=Polygon(pts([l for l in L if l[0]=='C'][0])).buffer(30)
def polys(m,minA,maxA,simp=0.9):
    lab,n=ndi.label(m); out=[]
    for i in range(1,n+1):
        mm=lab==i; A=mm.sum()
        if A<minA or A>maxA: continue
        ys,xs=np.where(mm); y0,x0=ys.min()-2,xs.min()-2; sub=np.zeros((ys.max()-y0+3,xs.max()-x0+3)); sub[ys-y0,xs-x0]=1
        cs=measure.find_contours(ndi.gaussian_filter(sub,0.7),0.5)
        if not cs: continue
        p=Polygon([(ex[0]+x0+q[1]+0.5, ex[3]-(y0+q[0]+0.5)) for q in max(cs,key=len)]).buffer(0)
        if p.geom_type=='Polygon' and p.area>=minA: out.append(p.simplify(simp))
    return out
lum=(R+G+B)/3
bgL=ndi.uniform_filter(lum,35); sat=a.max(-1)-a.min(-1)
sand=(lum>118)&(lum-bgL>20)&(sat<75)&(R>=G-6)&(R-B>=16)&valid
sand=ndi.binary_opening(sand,iterations=1); sand=ndi.binary_closing(sand,iterations=2)
gi=(G-R)
def ringgreen(p):
    q=p.buffer(6).difference(p.buffer(1.5)); x0,y0,x1,y1=[int(v) for v in q.bounds]; n=k=0
    for yy in range(y0,y1+1,2):
        for xx in range(x0,x1+1,2):
            if q.contains(Point(xx,yy)):
                py,px=int(Y(yy)),int(X(xx))
                if 0<=py<H_ and 0<=px<W_: n+=1; k+=(gi[py,px]>-3 and lum[py,px]<150)
    return k/max(n,1)
bunk=[p for p in polys(sand,12,2500) if CP.contains(p.centroid) and min(l.distance(p.centroid) for l in lines)<75 and ringgreen(p)>0.55 and not (p.centroid.x<-350) and 4*math.pi*p.area/p.length**2>0.33 and p.minimum_rotated_rectangle.length>0 and not p.buffer(-2.3).is_empty and p.area>=35]
# greens: smooth, green, near hole end
sm=ndi.uniform_filter(lum,5); sd=np.sqrt(np.maximum(ndi.uniform_filter(lum*lum,5)-sm*sm,0))
greens=[]; info=[]
oldG=[Polygon(pts(l)) for l in L if l[0]=='G']
for n,h in enumerate(holes):
    ex_,ey=h[-1]; px,py=int(X(ex_)),int(Y(ey)); w=55; sub=(slice(py-w,py+w),slice(px-w,px+w))
    best=None
    for thr in (5.0,4.0,3.0,2.5):
        m=(gi[sub]>8)&(sd[sub]<thr)&(sm[sub]>90); m=ndi.binary_opening(m,iterations=2); lab,k=ndi.label(m)
        for i in range(1,k+1):
            mm=lab==i; A=mm.sum()
            if not(250<=A<=1400): continue
            cy,cx=ndi.center_of_mass(mm); d=math.hypot(cx-w,cy-w)
            if d>35: continue
            ys,xs=np.where(mm); fill=A/((np.ptp(ys)+1)*(np.ptp(xs)+1))
            if fill<0.5: continue
            sc=d-fill*12
            if best is None or sc<best[0]: best=(sc,mm,A,d)
        if best: break
    if best:
        full=np.zeros((H_,W_),bool); full[sub]=ndi.binary_fill_holes(ndi.binary_closing(best[1],iterations=2)); ps=polys(full,200,2000,0.8)
        if ps: greens.append(ps[0]); info.append((n+1,'ge',round(ps[0].area),round(best[3]))); continue
    greens.append(oldG[n]); info.append((n+1,'kept',round(oldG[n].area),0))
for i in info: print(i)
print('bunkers',len(bunk))
def enc(code,q):
    q=[(int(round(x)),int(round(y))) for x,y in q]; q=[q[0]]+[p for i,p in enumerate(q[1:]) if p!=q[i]]
    return code+' '+' '.join([f'{q[0][0]},{q[0][1]}']+[f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1,len(q))])
out=[l for l in L if l[0] not in 'GB']
out+= [enc('G',list(p.exterior.coords)[:-1]) for p in greens] + [enc('B',list(p.exterior.coords)[:-1]) for p in bunk]
# re-aim hole ends at new green centres
o2=[]
for l in out:
    if l[0]=='H':
        hd=l.split(' ')[0]; n=int(hd[1:].split('/')[0]); p=pts(l); c=greens[n-1].centroid; p[-1]=(c.x,c.y); l=enc(hd,p)
    o2.append(l)
open('geo_bm.txt','w').write('\n'.join(o2)+'\n')
im=Image.open('ge/bm_ref.png').convert('RGB'); d=ImageDraw.Draw(im)
for p in bunk: d.line([(X(x),Y(y)) for x,y in p.exterior.coords],fill=(255,0,255),width=2)
for p in greens: d.line([(X(x),Y(y)) for x,y in p.exterior.coords],fill=(255,255,0),width=2)
for h in holes: d.line([(X(x),Y(y)) for x,y in h],fill=(255,0,0),width=1)
im.crop((130,60,1290,1100)).save('/tmp/bm_tr.jpg',quality=85)
