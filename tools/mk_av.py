import math, sys
sys.path.insert(0,'tools')
from geoinfo import pts
YD=1.09361
card=[351,391,147,362,508,188,393,519,348,489,178,369,346,190,445,387,568,413]
L=open('geo_av_raw.txt').read().strip().split('\n')
tees=[]
for l in L:
    if l[0]=='T':
        p=pts(l); tees.append((sum(a for a,_ in p)/len(p), sum(b for _,b in p)/len(p)))
def plen(p): return sum(math.dist(p[i],p[i-1]) for i in range(1,len(p)))*YD
out=[]; tot=0
for l in L:
    if l[0]!='H': out.append(l); continue
    hd=l.split(' ')[0]; n=int(hd[1:].split('/')[0]); p=pts(l); s=p[0]; nx=p[1]
    fx,fy=nx[0]-s[0],nx[1]-s[1]; fl=math.hypot(fx,fy); fx/=fl; fy/=fl
    best=None
    for t in tees:
        bx,by=s[0]-t[0],s[1]-t[1]; d=math.hypot(bx,by)
        if d>300: continue
        if d>12:
            cos=(bx*fx+by*fy)/d
            if cos<0.75: continue
        q=[t]+(p[1:] if len(p)>2 or d>12 else p[1:])
        # keep first waypoint only; tee replaces forward tee start
        ln=plen(q); e=abs(ln-card[n-1])
        if best is None or e<best[0]: best=(e,t,ln,d)
    e,t,ln,d=best; q=[(round(t[0]),round(t[1]))]+p[1:]
    if n==10: q=[(250,-607)]+p
    if n==11: q=[(488,-232)]+p[1:]
    ln=plen(q)
    # fine trim: slide tee along first segment toward card if off by more than 8 yd and within 25 yd
    tot+=round(ln); print(n, 'card',card[n-1],'got',round(ln),'back',round(d))
    s2=' '.join([f'{q[0][0]},{q[0][1]}']+[f'{q[i][0]-q[i-1][0]},{q[i][1]-q[i-1][1]}' for i in range(1,len(q))])
    out.append(hd+' '+s2)
print('total',tot,sum(card))
open('geo_av.txt','w').write('\n'.join(out)+'\n')
