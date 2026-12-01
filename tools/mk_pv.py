import pickle, math, sys, numpy as np
sys.path.insert(0,'tools')
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, LineString, Point
r=pickle.load(open('pv_hi.pkl','rb')); O=r['osm']
ex=[-720,723,-840,840]; X=lambda x:x-ex[0]; Y=lambda y:ex[3]-y
YD=1.09361
PAR=[4,3,5,3,4,4,4,5,4, 4,5,5,4,4,3,4,3,4]
CARD=[402,167,498,208,350,363,447,511,412, 403,550,588,366,346,139,388,202,434]
SI=[8,16,18,6,14,2,10,12,4, 1,9,7,13,11,17,5,15,3]
TEES=[(20,-100),(-120,-541),(-322,-549),(-320,-30),(-590,-75),(-290,-50),(-225,-445),(-150,-30),(-112,-500),
      (-54,49),(-365,255),(240,200),(-200,372),(215,310),(435,568),(530,535),(215,240),(340,205)]
VIA={12:[(40,330)]}
greens={}
for f in O:
    if f['k']=='green' and f['nm'][:1].isdigit():
        n=int(''.join(c for c in f['nm'] if c.isdigit())); greens[n]=f['g']
course=[f for f in O if f['k']=='course'][0]['g']; CP=Polygon(course).buffer(0)
def enc(code,q):
    q=[(int(round(x)),int(round(y))) for x,y in q]; q=[q[0]]+[p for i,p in enumerate(q[1:]) if p!=q[i]]
    return code+' '+' '.join([f'{q[0][0]},{q[0][1]}']+[f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1,len(q))])
out=[enc('C',list(CP.simplify(3).exterior.coords)[:-1])]; lines=[]; tot=0
for n in range(1,19):
    G=Polygon(greens[n]); gc=G.centroid; t=TEES[n-1]; p=[t]+VIA.get(n,[])+[(gc.x,gc.y)]
    L=sum(math.dist(p[i],p[i-1]) for i in range(1,len(p)))*YD; tot+=L
    print(n,PAR[n-1],'card',CARD[n-1],'plays',round(L),'inC',CP.contains(Point(t)))
    out.append(enc(f'H{n}/{PAR[n-1]}/{SI[n-1]}',p)); lines.append(LineString(p))
    ux,uy=p[1][0]-t[0],p[1][1]-t[1]; ul=math.hypot(ux,uy); ux/=ul; uy/=ul; vx,vy=-uy,ux
    out.append(enc('T',[(t[0]+vx*5+ux*7,t[1]+vy*5+uy*7),(t[0]-vx*5+ux*7,t[1]-vy*5+uy*7),(t[0]-vx*5-ux*7,t[1]-vy*5-uy*7),(t[0]+vx*5-ux*7,t[1]+vy*5-uy*7)]))
    out.append(enc('G',greens[n][:-1] if greens[n][0]==greens[n][-1] else greens[n]))
print('total',round(tot),sum(CARD))
for f in O:
    if f['k']=='water' and len(f['g'])>3: out.append(enc('A',f['g'][:-1] if f['g'][0]==f['g'][-1] else f['g']))
    if f['k']=='cartpath' and len(f['g'])>1: out.append(enc('K',f['g']))
# bunkers from the photo
a=np.asarray(Image.open('aerial/pv_raw.png').convert('RGB')).astype(float); R,Gc,B=a[...,0],a[...,1],a[...,2]
lum=(R+Gc+B)/3; bgL=ndi.uniform_filter(lum,35); sat=a.max(-1)-a.min(-1)
sand=(lum>120)&(lum-bgL>20)&(sat<80)&(R>=Gc-8)&(R-B>=12)
sand=ndi.binary_closing(ndi.binary_opening(sand,iterations=1),iterations=2)
gi=Gc-R
def polys(m,minA,maxA,simp=0.9):
    lab,k=ndi.label(m); res=[]
    for i in range(1,k+1):
        mm=lab==i; A=mm.sum()
        if A<minA or A>maxA: continue
        ys,xs=np.where(mm); y0,x0=ys.min()-2,xs.min()-2; sub=np.zeros((ys.max()-y0+3,xs.max()-x0+3)); sub[ys-y0,xs-x0]=1
        cs=measure.find_contours(ndi.gaussian_filter(sub,0.7),0.5)
        if not cs: continue
        p=Polygon([(ex[0]+x0+q[1]+0.5, ex[3]-(y0+q[0]+0.5)) for q in max(cs,key=len)]).buffer(0)
        if p.geom_type=='Polygon' and p.area>=minA: res.append(p.simplify(simp))
    return res
def ring(p):
    q=p.buffer(6).difference(p.buffer(1.5)); x0,y0,x1,y1=[int(v) for v in q.bounds]; n=k=0
    for yy in range(y0,y1+1,2):
        for xx in range(x0,x1+1,2):
            if q.contains(Point(xx,yy)):
                py,px=int(Y(yy)),int(X(xx))
                if 0<=py<a.shape[0] and 0<=px<a.shape[1]: n+=1; k+=(gi[py,px]>-3 and lum[py,px]<150)
    return k/max(n,1)
G_all=[Polygon(greens[n]) for n in greens]
bunk=[p for p in polys(sand,30,4500) if CP.contains(p.centroid) and min(l.distance(p.centroid) for l in lines)<75 and ring(p)>0.55
      and 4*math.pi*p.area/p.length**2>0.33 and not p.buffer(-2.3).is_empty and not any(g.intersects(p) for g in G_all) and min(Point(t).distance(p) for t in TEES)>25 and p.distance(Point(50,-90))>60]
print('bunkers',len(bunk))
out+=[enc('B',list(p.exterior.coords)[:-1]) for p in bunk]
open('geo_pv.txt','w').write('\n'.join(out)+'\n')
im=Image.open('aerial/pv_raw.png').convert('RGB'); d=ImageDraw.Draw(im)
for p in bunk: d.line([(X(x),Y(y)) for x,y in p.exterior.coords],fill=(255,0,255),width=2)
for l in lines: d.line([(X(x),Y(y)) for x,y in l.coords],fill=(255,0,0),width=2)
for i,l in enumerate(lines): d.text((X(l.coords[0][0])+4,Y(l.coords[0][1])),str(i+1),fill=(255,255,255))
im.crop((80,120,1360,1560)).save('/tmp/pv_tr.jpg',quality=85)
