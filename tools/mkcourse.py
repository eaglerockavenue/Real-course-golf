import json, math, sys, numpy as np
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'; idx={c:i for i,c in enumerate(A64)}
def parse(geo):
    out=[]
    for ln in geo.strip().split('\n'):
        pts=[];x=y=0
        for i,p in enumerate(ln.split(' ')[1:]):
            a,b=map(int,p.split(','))
            if i==0:x,y=a,b
            else:x+=a;y+=b
            pts.append((x,y))
        out.append((ln.split(' ')[0],pts))
    return out
for k in sys.argv[1:]:
    c=json.load(open(f'{k}_data.json'))[k]
    open(f'geo_{k}.txt','w').write(c['geo'].strip()+'\n')
    hd,s=c['elev'].split('\n'); f=list(map(float,hd.split(' ')[1].split(','))); S,X0,X1,Y0,Y1,mn=f[:6]; sc=f[6] if len(f)>6 else 10
    nx=int((X1-X0)/S)+1; ny=int((Y1-Y0)/S)+1
    z=np.array([mn+(idx[s[2*i]]*64+idx[s[2*i+1]])/sc for i in range(nx*ny)]).reshape(ny,nx)
    def zat(x,y):
        gx=(x-X0)/S; gy=(y-Y0)/S; i=int(math.floor(gx)); j=int(math.floor(gy)); fx=gx-i; fy=gy-j
        i=max(0,min(nx-2,i)); j=max(0,min(ny-2,j))
        return z[j,i]*(1-fx)*(1-fy)+z[j,i+1]*fx*(1-fy)+z[j+1,i]*(1-fx)*fy+z[j+1,i+1]*fx*fy
    fits=[]
    for head,pts in parse(c['geo']):
        if head!='G': continue
        gx=sum(p[0] for p in pts)/len(pts); gy=sum(p[1] for p in pts)/len(pts); rows=[];rhs=[]
        for dx in range(-40,41,8):
            for dy in range(-40,41,8):
                if dx*dx+dy*dy>1600: continue
                rows.append([1,dx,dy,dx*dx,dx*dy,dy*dy]); rhs.append(zat(gx+dx,gy+dy))
        cf=np.linalg.lstsq(np.array(rows,float),np.array(rhs),rcond=None)[0]
        fits.append('%d,%d,%.2f,%.4f,%.4f,%.5f,%.5f,%.5f'%(gx,gy,*cf))
    open(f'elev_{k}.txt','w').write(c['elev'].strip()+'\nGFIT '+';'.join(fits)+'\n')
    json.dump(c['far'],open(f'assets/{k}_far.json','w'),separators=(',',':'))
    print(k,len(fits),'greens', z.min(), z.max())
