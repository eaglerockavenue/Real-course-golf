import json, math, numpy as np
from PIL import Image
from scipy import ndimage as ndi
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
d=json.load(open('mp_raw.json'))
G=d['G']; z=np.cumsum(G['d'])/10.0; nx,ny=G['nx'],G['ny']; Z=z.reshape(ny,nx)
mn=math.floor(z.min()); q=np.round((z-mn)*10).astype(int); assert q.max()<4096
s=''.join(A64[v//64]+A64[v%64] for v in q)
hdr=f"ELEV {G['S']},{G['X0']},{G['X1']},{G['Y0']},{G['Y1']},{mn}"
def zat(x,y):
    gx=(x-G['X0'])/G['S']; gy=(y-G['Y0'])/G['S']; i=int(gx); j=int(gy); fx=gx-i; fy=gy-j
    return Z[j,i]*(1-fx)*(1-fy)+Z[j,i+1]*fx*(1-fy)+Z[j+1,i]*(1-fx)*fy+Z[j+1,i+1]*fx*fy
def pts(l):
    o=[];x=y=0
    for i,p in enumerate(l.split(' ')[1:]):
        a,b=map(int,p.split(','))
        if i==0:x,y=a,b
        else:x+=a;y+=b
        o.append((x,y))
    return o
L=d['geo'].strip().split('\n'); fits=[]
for l in L:
    if l[0]!='G': continue
    p=pts(l); gx=sum(a for a,_ in p)/len(p); gy=sum(b for _,b in p)/len(p); rows=[];rhs=[]
    for dx in range(-40,41,8):
        for dy in range(-40,41,8):
            if dx*dx+dy*dy>1600: continue
            rows.append([1,dx,dy,dx*dx,dx*dy,dy*dy]); rhs.append(zat(gx+dx,gy+dy))
    cf=np.linalg.lstsq(np.array(rows,float),np.array(rhs),rcond=None)[0]
    fits.append('%d,%d,%.2f,%.4f,%.4f,%.5f,%.5f,%.5f'%(gx,gy,*cf))
open('elev_mp.txt','w').write(hdr+'\n'+s+'\nGFIT '+';'.join(fits)+'\n')
open('geo_mp.txt','w').write(d['geo'].strip()+'\n')
# split by nine: holes in id order are Mountain, Valley, Desert
H=[l for l in L if l[0]=='H']; NM=['Ridgeline','Creekside','Canyon Crest']; nine=[NM.index(h[2]) for h in d['hid']]; starts=[pts(h)[0] for h in H]
for n,k in enumerate(['mpr','mpc','mpk']):
    out=[]
    for l in L:
        if l[0]=='H' and nine[H.index(l)]!=n: continue
        if l[0]=='T':
            c=pts(l)[0]; best=min(range(len(H)),key=lambda i:math.dist(starts[i],c))
            if nine[best]!=n: continue
        out.append(l)
    open(f'geo_{k}.txt','w').write('\n'.join(out)+'\n'); print(k,len(out),sum(1 for l in out if l[0]=='T'),'tees')
for key in ['far','mid']:
    f=d[key]; v=np.cumsum(f['d']).astype(int).tolist(); f2={'R':f['R'],'S':f['S'],'N':f['N'],'v':v}
    json.dump(f2,open('assets/mp_far.json' if key=='far' else 'mp_mid_h.json','w'),separators=(',',':'))
json.dump({'mp':{'lat0':d['lat0'],'lon0':d['lon0'],'bb':[-1430,1430,-840,840],'r':1.0}},open('plan7.json','w'))
print('elev',mn,z.max(),len(fits),'greens')
