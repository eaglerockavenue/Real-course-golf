import math, json, sys, numpy as np
sys.path.insert(0,'/home/claude/rc/tools'); from geoinfo import pts
from PIL import Image
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
K='phs'; EX=[-1300,1300,-850,850]; R0='/home/claude/rc/'
img=Image.open(R0+'assets/phs_aerial.jpg').convert('RGB'); W_,H_=img.size; M=(EX[1]-EX[0])/W_
a=np.asarray(img).astype(np.float32); R,G,B=a[...,0],a[...,1],a[...,2]
px=lambda x:(x-EX[0])/M; py=lambda y:(EX[3]-y)/M; wx=lambda i:EX[0]+(i+0.5)*M; wy=lambda j:EX[3]-(j+0.5)*M
lum=(R+G+B)/3; sm=ndi.uniform_filter(lum,5); sd=np.sqrt(np.maximum(ndi.uniform_filter(lum*lum,5)-sm*sm,0)); gi=G-R; gb=G-B
GJ=json.load(open('/mnt/user-data/uploads/3a03cc0f-pelican_ocean_south_routing.geojson'))
lat0,lon0=33.5842,-117.8494; mx=111320*math.cos(math.radians(lat0)); my=110950
loc=lambda q:((q[0]-lon0)*mx,(q[1]-lat0)*my)
def enc(code,q):
  q=[(int(round(x)),int(round(y))) for x,y in q]; q=[q[0]]+[p for i,p in enumerate(q[1:]) if p!=q[i]]
  return code+' '+' '.join([f'{q[0][0]},{q[0][1]}']+[f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1,len(q))])
def contour_poly(mask,ox,oy,simp=0.8):
  cs=measure.find_contours(ndi.gaussian_filter(mask.astype(float),0.8),0.5)
  if not cs: return None
  c=max(cs,key=len); p=Polygon([(wx(ox+q[1]),wy(oy+q[0])) for q in c]).buffer(0)
  return p.simplify(simp) if p.geom_type=='Polygon' else None
L=open(R0+f'geo_{K}.txt').read().rstrip('\n').split('\n')
G0=[Polygon(pts(l)).buffer(0) for l in L if l[:1]=='G' and len(pts(l))>2]
H=[(l.split()[0],pts(l)) for l in L if l.startswith('H')]
lines=[LineString(p) for _,p in H]
out=[l for l in L if l[:1] not in 'C']
newG=[]
for (name,p),ft in zip(H,GJ['features']):
  e=Point(p[-1])
  if G0 and min(g.distance(e) for g in G0)<8: continue
  f=loc(ft['properties']['green_front']); b=loc(ft['properties']['green_back']); c=p[-1]
  depth=max(22,min(42,math.dist(f,b)+8)); wid=depth*0.72
  ang=math.atan2(b[1]-f[1],b[0]-f[0]); ca,sa=math.cos(ang),math.sin(ang)
  # try photo-detected green first
  w=int(34/M); cx,cy=int(px(c[0])),int(py(c[1])); sl=(slice(max(0,cy-w),cy+w),slice(max(0,cx-w),cx+w)); best=None
  for thr in (3.0,4.0,5.0,6.5):
    m=(sd[sl]<thr)&(gi[sl]>4)&(sm[sl]>70); m=ndi.binary_opening(m,iterations=2); lab,k=ndi.label(m)
    for i in range(1,k+1):
      mm=lab==i; A=mm.sum()*M*M
      if not (250<=A<=1400): continue
      ys,xs=np.where(mm); dd=math.hypot(wx(sl[1].start+xs.mean())-c[0],wy(sl[0].start+ys.mean())-c[1])
      if dd>16: continue
      q=contour_poly(mm,sl[1].start,sl[0].start)
      if q is None or 4*math.pi*q.area/q.length**2<0.55: continue
      if best is None or dd<best[0]: best=(dd,q)
    if best: break
  if best: g=best[1]; how='photo'
  else:
    g=Polygon([(c[0]+depth/2*math.cos(t)*ca-wid/2*math.sin(t)*sa, c[1]+depth/2*math.cos(t)*sa+wid/2*math.sin(t)*ca) for t in np.linspace(0,2*math.pi,28,endpoint=False)]); how='oval'
  newG.append(g); out.append(enc('G',list(g.exterior.coords)[:-1])); print(name,'green',how,round(g.area))
allG=G0+newG
# fairways from turf colour near each par 4/5 line, skipping the first 35% of the tee leg
turf=(gi>8)&(gb>4)&(sm>50)&(sd<14)
turf=ndi.binary_opening(ndi.binary_closing(turf,iterations=2),iterations=3)
fz=[]
for (name,p),ln in zip(H,lines):
  par=int(name.split('/')[1])
  if par==3: continue
  start=0.35*math.dist(p[0],p[1]); sub=LineString([ln.interpolate(d) for d in np.linspace(start,ln.length-12,40)])
  fz.append(sub.buffer(26))
FZ=unary_union(fz).difference(unary_union([g.buffer(4) for g in allG]))
lab,k=ndi.label(turf); nF=0
for i,sl in enumerate(ndi.find_objects(lab),1):
  mm=lab[sl]==i
  if mm.sum()*M*M<500: continue
  q=contour_poly(np.pad(mm,2),sl[1].start-2,sl[0].start-2,1.2)
  if q is None: continue
  q=q.intersection(FZ)
  for part in (q.geoms if q.geom_type=='MultiPolygon' else [q]):
    if part.geom_type=='Polygon' and part.area>400:
      part=part.buffer(3).buffer(-3).simplify(1.5)
      if part.geom_type=='Polygon' and part.area>400: out.append(enc('F',list(part.exterior.coords)[:-1])); nF+=1
print('fairways',nF)
CP=unary_union([l.buffer(55) for l in lines]).buffer(30).buffer(-30)
for part in (CP.geoms if CP.geom_type=='MultiPolygon' else [CP]):
  out.insert(0,enc('C',list(part.simplify(3).exterior.coords)[:-1]))
open(R0+f'geo_{K}.txt','w').write('\n'.join(out)+'\n'); print('C parts',len(CP.geoms) if CP.geom_type=='MultiPolygon' else 1)
