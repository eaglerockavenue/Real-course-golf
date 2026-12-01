import json, sys, numpy as np
from scipy import ndimage as ndi
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
d=json.load(open(sys.argv[1])); M=d['M']; r=np.array(d['d'],dtype=np.int64)
out={}; pos=0; stats=[]
for k,x0,y0,nx,ny,_ in M:
    n=nx*ny; res=r[pos:pos+n].reshape(ny,nx); pos+=n
    z=np.zeros((ny,nx),np.int64)
    for j in range(ny):
        for i in range(nx):
            if i==0 and j==0: p=0
            elif j==0: p=z[j,i-1]
            elif i==0: p=z[j-1,i]
            else: p=z[j,i-1]+z[j-1,i]-z[j-1,i-1]
            z[j,i]=p+res[j,i]
    zm=z/50.0                        # 2 cm units -> metres
    zm=ndi.gaussian_filter(zm,0.9,mode="nearest")   # take the edge off lidar speckle
    base=np.floor(zm.min()*50)/50; q=np.clip(np.round((zm-base)*50),0,4095).astype(int)
    s=''.join(A64[v//64]+A64[v%64] for v in q.ravel())
    out.setdefault(k,[]).append([x0,y0,nx,ny,round(float(base),2),s])
    gy,gx=np.gradient(zm,2); stats.append((k,float(np.percentile(np.hypot(gx,gy),90))))
for k,g in out.items(): json.dump({'S':2,'g':g},open(f'assets/{k}_greens.json','w'),separators=(',',':'))
import collections; c=collections.defaultdict(list)
for k,v in stats: c[k].append(v)
print({k:round(float(np.median(v))*100,1) for k,v in c.items()}, 'median p90 slope %')
