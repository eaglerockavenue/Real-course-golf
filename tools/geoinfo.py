import sys, math, collections
def pts(l):
    o=[];x=y=0
    for i,p in enumerate(l.split(' ')[1:]):
        a,b=map(int,p.split(','))
        if i==0:x,y=a,b
        else:x+=a;y+=b
        o.append((x,y))
    return o
def load(f):
    L=open(f).read().strip().split('\n'); return L
if __name__=='__main__':
    L=load(sys.argv[1]); c=collections.Counter(l[0] for l in L); print(c)
    for l in L:
        if l[0]=='H':
            p=pts(l); d=sum(math.dist(p[i],p[i-1]) for i in range(1,len(p)))
            print(l.split(' ')[0], len(p), round(d*1.09361), p[0], p[-1])
