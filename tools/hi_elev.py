import sys, json, math, pickle, numpy as np
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
def write_elev(k, h, geo=None):
    Z=h['z']; ny,nx=Z.shape; S=h['S']; X0,Y0=h['X0'],h['Y0']; X1=X0+(nx-1)*S; Y1=Y0+(ny-1)*S
    mn=math.floor(Z.min()); sc=10 if (Z.max()-mn)*10<4095 else 5; q=np.round((Z-mn)*sc).astype(int).ravel(); assert q.max()<4096,(Z.max()-mn)
    s=''.join(A64[v//64]+A64[v%64] for v in q)
    def zat(x,y):
        gx=min(max((x-X0)/S,0),nx-1.001); gy=min(max((y-Y0)/S,0),ny-1.001); i=int(gx); j=int(gy); fx=gx-i; fy=gy-j
        return Z[j,i]*(1-fx)*(1-fy)+Z[j,i+1]*fx*(1-fy)+Z[j+1,i]*(1-fx)*fy+Z[j+1,i+1]*fx*fy
    def pts(l):
        o=[];x=y=0
        for i,p in enumerate(l.split(' ')[1:]):
            a,b=map(int,p.split(','))
            if i==0:x,y=a,b
            else:x+=a;y+=b
            o.append((x,y))
        return o
    fits=[]
    for l in open(geo or f'geo_{k}.txt').read().strip().split('\n'):
        if l[0]!='G': continue
        p=pts(l); gx=sum(a for a,_ in p)/len(p); gy=sum(b for _,b in p)/len(p); rows=[];rhs=[]
        for dx in range(-40,41,8):
            for dy in range(-40,41,8):
                if dx*dx+dy*dy>1600: continue
                rows.append([1,dx,dy,dx*dx,dx*dy,dy*dy]); rhs.append(zat(gx+dx,gy+dy))
        cf=np.linalg.lstsq(np.array(rows,float),np.array(rhs),rcond=None)[0]
        fits.append('%d,%d,%.2f,%.4f,%.4f,%.5f,%.5f,%.5f'%(gx,gy,*cf))
    open(f'elev_{k}.txt','w').write(f"ELEV {S},{X0},{X1},{Y0},{Y1},{mn},{sc}\n"+s+'\nGFIT '+';'.join(fits)+'\n'); print(k,'elev',nx,ny,S,mn,round(float(Z.max()),1),'sc',sc,len(fits),'greens')
if __name__=='__main__':
    r=pickle.load(open(sys.argv[1],'rb'))
    for a in sys.argv[2:]:
        k,key=a.split(':'); write_elev(k,r[key])
