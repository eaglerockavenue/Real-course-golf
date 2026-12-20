import sys; sys.path.insert(0,'/home/claude/rc/tools'); from geoinfo import pts
import numpy as np, cv2
from PIL import Image, ImageDraw
K='lid'; X0,X1,Y0,Y1=-500,500,-800,800
a=np.array(Image.open('/home/claude/pipe/lid_aerial_orig.jpg').convert('RGB')).astype(np.float32); H,W,_=a.shape
mpp=(X1-X0)/W
def px(p): return ((p[0]-X0)/(X1-X0)*W, (Y1-p[1])/(Y1-Y0)*H)
M={k:Image.new('L',(W,H),0) for k in 'CFRGTBW'}
for l in open(f'geo_{K}.txt'):
  t=l[0]; P=pts(l)
  if t in M and len(P)>2: ImageDraw.Draw(M[t]).polygon([px(p) for p in P],fill=255)
Hc=Image.new('L',(W,H),0)
for l in open(f'geo_{K}.txt'):
  if l[0]=='H':
    P=pts(l); ImageDraw.Draw(Hc).line([px(p) for p in P],fill=255,width=int(22/mpp),joint='curve')
M={k:np.array(v)>0 for k,v in M.items()}
corr=np.array(Hc)>0
L=a.mean(2); Lb=cv2.GaussianBlur(L,(0,0),12); det=(L-Lb)/255.0
rng=np.random.default_rng(4)
noise=cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),6); noise/=noise.std()+1e-6
noise2=cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),22); noise2/=noise2.std()+1e-6
sat=(a.max(2)-a.min(2)); dark=(L<95)&(a[:,:,1]>=a[:,:,2])   # existing pines and shadows
sandy=(L>140)&(sat<70)
turf=M['F']|M['R']|M['G']|M['T']
d_turf=cv2.distanceTransform((~(turf|corr)).astype(np.uint8),cv2.DIST_L2,5)*mpp
def tex(base,amp=0.9,n=0.06):
  f=1+amp*det+n*noise
  return np.clip(np.array(base,np.float32)[None,None,:]*f[:,:,None],0,255)
out=a.copy()
rough=tex((112,134,66),0.8,0.07)
fesc=tex((172,156,108),1.0,0.12)
mix=np.clip((d_turf-3)/10,0,1)                                   # green rough fades to fescue 6-20 m out
mix=np.clip(mix+0.25*noise2,0,1)[:,:,None]
waste=(noise2>1.5)&sandy                                         # keep some natural sandy waste patches
inC=M['C']&~turf&~M['B']&~M['W']&~dark
na=rough*(1-mix)+fesc*mix
out[inC&~waste]=na[inC&~waste]
out[inC&waste]=(a[inC&waste]*0.55+fesc[inC&waste]*0.45)
# outside course: tone bright construction sand toward sandy-fescue barrens
oc=~M['C']&sandy&~dark
out[oc]=a[oc]*0.45+tex((150,142,104),1.0,0.12)[oc]*0.55
out[M['F']]=tex((98,142,58),0.7,0.05)[M['F']]
for k,c in (('R',(92,150,64)),('G',(92,150,64)),('T',(102,146,62))): out[M[k]]=tex(c,0.4,0.03)[M[k]]
out[M['B']]=np.clip(a[M['B']]*0.25+np.array((226,212,178))*0.75,0,255)
# soft edges
o8=out.astype(np.uint8); bl=cv2.GaussianBlur(o8,(0,0),1.2)
edge=cv2.dilate(cv2.Canny((turf*255).astype(np.uint8),50,150),np.ones((3,3)))>0
o8[edge]=bl[edge]
Image.fromarray(o8).save(f'assets/{K}_aerial.jpg',quality=88)
t=Image.fromarray(o8); t.thumbnail((700,1120)); t.save('/tmp/lid_paint.jpg',quality=80)
