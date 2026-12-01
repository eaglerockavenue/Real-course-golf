import sys,math
k=sys.argv[1]; cap=float(sys.argv[2]) if len(sys.argv)>2 else 0.03
L=open(f'elev_{k}.txt').read().split('\n')
i=next(j for j,l in enumerate(L) if l.startswith('GFIT '))
out=[]
for f in L[i][5:].split(';'):
    v=list(map(float,f.split(','))); s=math.hypot(v[3],v[4])
    if s>cap: v[3]*=cap/s; v[4]*=cap/s
    for j in (5,6,7):
        if abs(v[j])>0.0004: v[j]=math.copysign(0.0004,v[j])
    out.append(','.join(f'{a:.5f}' if j>=3 else f'{a:.2f}' if j==2 else f'{a:g}' for j,a in enumerate(v)))
    print(round(s*100,1),end=' ')
L[i]='GFIT '+';'.join(out); open(f'elev_{k}.txt','w').write('\n'.join(L))
