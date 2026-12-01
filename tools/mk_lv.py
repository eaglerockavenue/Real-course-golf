import json, math, numpy as np
from matplotlib.path import Path
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
K='lv'; d=json.load(open(f'{K}_raw.json'))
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
L=d['geo'].strip().split('\n')
C=Path(pts([l for l in L if l[0]=='C'][0]))
out=[]
for l in L:
    if l[0]=='K':
        p=pts(l); inside=sum(C.contains_point(q,radius=-25) or C.contains_point(q,radius=25) for q in p)
        if inside < len(p)*0.6: continue
    out.append(l)
print('lines',len(L),'->',len(out))
fits=[]
for l in out:
    if l[0]!='G': continue
    p=pts(l); gx=sum(a for a,_ in p)/len(p); gy=sum(b for _,b in p)/len(p); rows=[];rhs=[]
    for dx in range(-40,41,8):
        for dy in range(-40,41,8):
            if dx*dx+dy*dy>1600: continue
            rows.append([1,dx,dy,dx*dx,dx*dy,dy*dy]); rhs.append(zat(gx+dx,gy+dy))
    cf=np.linalg.lstsq(np.array(rows,float),np.array(rhs),rcond=None)[0]
    fits.append('%d,%d,%.2f,%.4f,%.4f,%.5f,%.5f,%.5f'%(gx,gy,*cf))
open(f'elev_{K}.txt','w').write(hdr+'\n'+s+'\nGFIT '+';'.join(fits)+'\n')
open(f'geo_{K}.txt','w').write('\n'.join(out)+'\n')
for key in ['far','mid']:
    f=d[key]; v=np.cumsum(f['d']).astype(int).tolist(); f2={'R':f['R'],'S':f['S'],'N':f['N'],'v':v}
    json.dump(f2,open(f'assets/{K}_far.json' if key=='far' else f'{K}_mid_h.json','w'),separators=(',',':'))
json.dump({K:{'lat0':d['lat0'],'lon0':d['lon0'],'bb':[-640,640,-1040,1040],'r':1.0}},open('plan7.json','w'))
print('elev',mn,z.max(),len(fits),'greens')
