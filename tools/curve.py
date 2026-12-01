import sys, math, json, re, numpy as np
sys.path.insert(0,'tools')
from geoinfo import pts
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from shapely.geometry import LineString, Polygon, Point
SRC=open('game.js').read()
def extent(k):
    m=re.search(r"\n  %s: \{.*?aerial: \[([^\]]+)\]"%k,SRC,re.S); return [float(v) for v in m.group(1).split(',')]
def enc(code,q):
    q=[(int(round(x)),int(round(y))) for x,y in q]; q=[q[0]]+[p for i,p in enumerate(q[1:]) if p!=q[i]]
    return code+' '+' '.join([f'{q[0][0]},{q[0][1]}']+[f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1,len(q))])
def turfmap(k):
    ex=extent(k); im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB'); W=int(ex[1]-ex[0]); H=int(ex[3]-ex[2])
    a=np.asarray(im.resize((W,H),Image.BILINEAR)).astype(float); R,G,B=a[...,0],a[...,1],a[...,2]
    lum=0.3*R+0.59*G+0.11*B; gr=G-(R+B)/2
    mu=ndi.uniform_filter(lum,7); sd=np.sqrt(np.maximum(ndi.uniform_filter(lum*lum,7)-mu*mu,0))
    L=open(f'geo_{k}.txt').read().strip().split('\n'); Gs=[pts(l) for l in L if l[0]=='G']
    mk=Image.new('L',(W,H),0); d=ImageDraw.Draw(mk)
    for g in Gs: d.polygon([(x-ex[0],ex[3]-y) for x,y in g],fill=255)
    m=np.asarray(mk)>0
    lref=np.median(lum[m]); sref=np.percentile(sd[m],80)
    t=np.clip((lum-(lref-35))/25,0,1)*np.clip((gr+2)/10,0,1)*np.clip(1-(sd-sref)/(2*sref+1),0,1)
    return ex, ndi.uniform_filter(t,9)
def bend(k, tol=12, keep_len=True, only=None, lam=0.06):
    ex,T=turfmap(k); H,W=T.shape
    L=open(f'geo_{k}.txt').read().strip().split('\n'); holes=[(i,l) for i,l in enumerate(L) if l[0]=='H']
    greens=[Polygon(pts(l)).centroid for l in L if l[0]=='G']; tees=[Point(pts(l)[0]) for _,l in holes]
    def S(x,y):
        px=int(x-ex[0]); py=int(ex[3]-y)
        return T[py,px] if 0<=px<W and 0<=py<H else 0
    changed={}
    for idx,l in holes:
        hd=l.split(' ')[0]; n=int(hd[1:].split('/')[0]); par=hd.split('/')[1]; p=pts(l)
        if par not in('4','5') or len(p)!=2 or (only and n not in only): continue
        (tx,ty),(gx,gy)=p; Ln=math.dist(p[0],p[1]); ux,uy=(gx-tx)/Ln,(gy-ty)/Ln; vx,vy=-uy,ux
        ns=int(Ln/8); offs=np.arange(-90,91,3); M=len(offs)
        sc=np.zeros((ns+1,M))
        for i in range(ns+1):
            s=i*Ln/ns
            for j,o in enumerate(offs):
                x=tx+ux*s+vx*o; y=ty+uy*s+vy*o; v=S(x,y)
                # stay off other holes' greens and tees
                q=Point(x,y)
                if any(q.distance(g)<25 for gi,g in enumerate(greens) if gi!=n-1) : v-=0.6
                sc[i,j]=v
        # taper: at ends offset must be 0
        INF=-1e9; dp=np.full((ns+1,M),INF); bk=np.zeros((ns+1,M),int); z=list(offs).index(0)
        dp[0,z]=sc[0,z]
        for i in range(1,ns+1):
            for j in range(M):
                lo,hi=max(0,j-3),min(M,j+4)
                c=dp[i-1,lo:hi]-lam*np.abs(offs[lo:hi]-offs[j])
                b=int(np.argmax(c)); dp[i,j]=c[b]+sc[i,j]; bk[i,j]=lo+b
        j=z; path=[]
        for i in range(ns,-1,-1): path.append(offs[j]); j=bk[i,j]
        path=path[::-1]; path=ndi.uniform_filter1d(np.array(path,float),5)
        P=[(tx+ux*(i*Ln/ns)+vx*path[i], ty+uy*(i*Ln/ns)+vy*path[i]) for i in range(ns+1)]
        P[0]=(tx,ty); P[-1]=(gx,gy)
        simp=list(LineString(P).simplify(tol).coords)
        straight_score=sum(S(tx+ux*s,ty+uy*s) for s in np.linspace(0,Ln,60))/60
        curve_score=sum(S(*LineString(simp).interpolate(t,normalized=True).coords[0]) for t in np.linspace(0,1,60))/60
        if len(simp)<=2 or curve_score<straight_score+0.08: continue
        simp=simp[:4]+[simp[-1]] if len(simp)>5 else simp
        if keep_len:
            L0=Ln; L1=LineString(simp).length; d=L1-L0; a,b=simp[0],simp[1]; sl=math.dist(a,b)
            t=min(d,sl-40)/sl; simp[0]=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
        changed[n]=(simp, round(straight_score,2), round(curve_score,2), max(abs(v) for v in path))
        L[idx]=enc(hd,simp)
    return L, changed, ex
if __name__=='__main__':
    k=sys.argv[1]; L,ch,ex=bend(k)
    for n,(s,a,b,m) in sorted(ch.items()): print(k,n,'turf straight',a,'curved',b,'max off',round(m),'pts',len(s))
    if '-w' in sys.argv: open(f'geo_{k}.txt','w').write('\n'.join(L)+'\n')
    im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB'); W=int(ex[1]-ex[0]); H=int(ex[3]-ex[2]); im=im.resize((W,H)); d=ImageDraw.Draw(im)
    old=open(f'geo_{k}.txt').read().strip().split('\n')
    for l in L:
        if l[0]=='H':
            n=int(l.split(' ')[0][1:].split('/')[0]); q=pts(l); d.line([(x-ex[0],ex[3]-y) for x,y in q],fill=(255,0,0) if n not in ch else (255,255,0),width=3); d.text((q[0][0]-ex[0]+4,ex[3]-q[0][1]),str(n),fill=(255,255,255))
    im.save(f'/tmp/curve_{k}.jpg',quality=80)
