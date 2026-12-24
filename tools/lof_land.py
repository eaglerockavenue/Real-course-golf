import sys, numpy as np, cv2
sys.path.insert(0,'/home/claude/rc/tools'); from hi_elev import write_elev
from PIL import Image
K='lof'; X0,X1,Y0,Y1,S=-700,700,-620,620,4
z=np.load(f'/tmp/{K}_elev.npy').astype(np.float32); ny,nx=z.shape
a=np.array(Image.open(f'assets/{K}_aerial.jpg').convert('RGB')).astype(np.int16); H,W,_=a.shape
xs=X0+np.arange(nx)*S; ys=Y0+np.arange(ny)*S
px=np.clip(((xs-X0)/(X1-X0)*W).astype(int),0,W-1); py=np.clip(((Y1-ys)/(Y1-Y0)*H).astype(int),0,H-1)
s=cv2.blur(a.astype(np.uint8),(7,7)).astype(np.int16)
P=s[py][:,px]; r,g,b=P[...,0],P[...,1],P[...,2]
water=(b>g+4)&(b>r+12)
low=z<0.6
land=low&~water
print('low',low.mean(),'water',water.mean(),'raise',land.mean())
t=np.where(land,3.4,z)
t=cv2.GaussianBlur(t,(0,0),2.0)
z2=np.where(low, np.where(water, z, np.maximum(t,2.2)), np.maximum(z, t*0+z))
np.save(f'/tmp/{K}_elev_fixed.npy',z2); np.save(f'/tmp/{K}_elev.npy',z2)
write_elev(K,{'z':z2,'S':S,'X0':X0,'Y0':Y0}); print('ok', float(z2.min()), float((z2<1.8).mean()))
