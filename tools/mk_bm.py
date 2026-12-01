import pickle, math, sys, json, numpy as np
sys.path.insert(0,'tools')
from bm_view import stitched, EX, view
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, LineString, Point
r=pickle.load(open('bm_hi.pkl','rb')); O=r['osm']
im=stitched(); a=np.asarray(im).astype(float); R,G,B=a[...,0],a[...,1],a[...,2]; H_,W_=R.shape
X=lambda x:x-EX[0]; Y=lambda y:EX[3]-y
course=[f for f in O if f['k']=='course' and f['nm']=='Black Mountain Golf Course'][0]; CP=Polygon(course['g']).buffer(25)
holes=sorted([f for f in O if f['k']=='hole'],key=lambda f:(0 if f['ref'].startswith('East') else 1,int(f['ref'].split()[1])))
lines=[LineString(h['g']) for h in holes]
def poly_from_mask(m,minA,maxA,simp=1.2):
    lab,n=ndi.label(m); out=[]
    for i in range(1,n+1):
        mm=lab==i; A=mm.sum()
        if A<minA or A>maxA: continue
        ys,xs=np.where(mm); y0,y1,x0,x1=ys.min()-2,ys.max()+3,xs.min()-2,xs.max()+3
        sub=np.zeros((y1-y0,x1-x0)); sub[ys-y0,xs-x0]=1; sub=ndi.gaussian_filter(sub,0.8)
        cs=measure.find_contours(sub,0.5)
        if not cs: continue
        c=max(cs,key=len); p=Polygon([(EX[0]+x0+q[1]+0.5, EX[3]-(y0+q[0]+0.5)) for q in c]).buffer(0)
        if p.is_empty or p.geom_type!='Polygon': continue
        p=p.simplify(simp)
        if p.area>=minA: out.append(p)
    return out
# bunkers: warm bright sand
sand=(R>142)&(G>126)&(R-G>=8)&(R-B>=28)&(R-B<92)
sand=ndi.binary_opening(sand,iterations=1); sand=ndi.binary_closing(sand,iterations=1)
B_all=poly_from_mask(sand,30,2500)
gim=((G-R)/(G+R+1)>0.03)|((G>R)&(G>B+12))
def ringgreen(p):
    q=p.buffer(7).difference(p.buffer(2)); x0,y0,x1,y1=[int(v) for v in q.bounds]; n=k=0
    for yy in range(y0,y1+1,2):
        for xx in range(x0,x1+1,2):
            if q.contains(Point(xx,yy)):
                py,px=int(Y(yy)),int(X(xx))
                if 0<=py<H_ and 0<=px<W_: n+=1; k+=gim[py,px]
    return k/max(n,1)
bunk=[p for p in B_all if CP.contains(p.centroid) and min(l.distance(p.centroid) for l in lines)<95 and 4*math.pi*p.area/p.length**2>0.1 and ringgreen(p)>0.55 and not (p.centroid.x<-355 and p.centroid.y>-300)]
# greens
lum=0.3*R+0.59*G+0.11*B; gi=(G-R)/(G+R+1)
sm=ndi.uniform_filter(lum,5); sd=np.sqrt(np.maximum(ndi.uniform_filter(lum*lum,5)-sm*sm,0))
greens=[]; info=[]
for h in holes:
    ex,ey=h['g'][-1]; best=None
    px,py=int(X(ex)),int(Y(ey)); w=60
    sub=(slice(py-w,py+w),slice(px-w,px+w))
    g_=gi[sub]; l_=sm[sub]; s_=sd[sub]
    for thr in (0.2,0.17,0.14,0.11,0.09):
        m=(g_>thr)&(l_>95)&(s_<7); m=ndi.binary_opening(m,iterations=2)
        lab,n=ndi.label(m)
        for i in range(1,n+1):
            mm=lab==i; A=mm.sum()
            if not(220<=A<=1300): continue
            cy,cx=ndi.center_of_mass(mm); d=math.hypot(cx-w,cy-w)
            if d>42: continue
            ys,xs=np.where(mm); bb=(ys.max()-ys.min()+1)*(xs.max()-xs.min()+1); fill=A/bb
            if fill<0.5: continue
            sc=d-fill*10
            if best is None or sc<best[0]: best=(sc,mm,thr,A,d)
        if best: break
    if best:
        full=np.zeros((H_,W_),bool); full[sub]=ndi.binary_fill_holes(ndi.binary_dilation(best[1],iterations=1)); ps=poly_from_mask(full,150,2000,1.0)
        if ps: greens.append(ps[0]); info.append((h['ref'],'auto',round(ps[0].area),round(best[4]))); continue
    greens.append(Point(ex,ey).buffer(15).simplify(0.8)); info.append((h['ref'],'ELLIPSE',707,0))
for i in info: print(i)
print('bunkers',len(bunk))
CARD=[396,466,140,351,359,569,447,148,427,363,141,393,552,165,371,364,326,524]; SI=[7,13,17,11,3,15,1,9,5,10,18,4,16,6,2,12,14,8]; YD=1.09361
CPin=Polygon(course['g']).buffer(-8)
def enc(code,pts):
    pts=[(int(round(x)),int(round(y))) for x,y in pts]; q=[pts[0]]+[p for i,p in enumerate(pts[1:]) if p!=pts[i]]
    return code+' '+' '.join([f'{q[0][0]},{q[0][1]}']+[f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1,len(q))])
out=[enc('C',list(CP.simplify(4).exterior.coords)[:-1])]; tot=0
for n,h in enumerate(holes):
    g=[tuple(p) for p in h['g']]; gc=greens[n].centroid; g[-1]=(gc.x,gc.y)
    L=sum(math.dist(g[i],g[i-1]) for i in range(1,len(g))); want=CARD[n]/YD; d=want-L  # +ve: move tee back
    ux,uy=g[0][0]-g[1][0],g[0][1]-g[1][1]; ul=math.hypot(ux,uy); ux/=ul; uy/=ul
    if d<0: d=max(d,-(ul-30))
    else:
        while d>0 and not CPin.contains(Point(g[0][0]+ux*d,g[0][1]+uy*d)): d-=5
        d=max(d,0)
    g[0]=(g[0][0]+ux*d,g[0][1]+uy*d); L2=sum(math.dist(g[i],g[i-1]) for i in range(1,len(g)))*YD; tot+=round(L2)
    print(h['ref'],'card',CARD[n],'plays',round(L2))
    out.append(enc(f"H{n+1}/{h['par']}/{SI[n]}",g))
    vx,vy=-uy,ux; t=g[0]; hw,hl=5,7
    out.append(enc('T',[(t[0]+vx*hw+ux*hl,t[1]+vy*hw+uy*hl),(t[0]-vx*hw+ux*hl,t[1]-vy*hw+uy*hl),(t[0]-vx*hw-ux*hl,t[1]-vy*hw-uy*hl),(t[0]+vx*hw-ux*hl,t[1]+vy*hw-uy*hl)]))
print('total',tot,sum(CARD))
for p in greens: out.append(enc('G',list(p.exterior.coords)[:-1]))
for p in bunk: out.append(enc('B',list(p.exterior.coords)[:-1]))
for f in O:
    if f['k'] in('water','lateral_water_hazard') and len(f['g'])>3:
        p=Polygon(f['g']).buffer(0)
        if p.area>60 and p.centroid.x>-720 and p.centroid.x<760 and p.centroid.y>-950: out.append(enc('A',f['g'][:-1] if f['g'][0]==f['g'][-1] else f['g']))
open('geo_bm.txt','w').write('\n'.join(out)+'\n')
pickle.dump({'holes':holes,'greens':greens,'bunk':bunk,'CP':CP},open('bm_trace.pkl','wb'))
def extra(d,P):
    for p in bunk: d.line([P(q) for q in p.exterior.coords],fill=(255,0,255),width=2)
    for p in greens: d.line([P(q) for q in p.exterior.coords],fill=(255,255,0),width=2)
    d.line([P(q) for q in CP.exterior.coords],fill=(255,128,0),width=1)
view(-560,-560,540,540,1,'/tmp/bm_all.jpg',extra)
