import sys,glob,zlib,json,itertools,numpy as np; sys.path.insert(0,'/home/claude/rc/tools')
from decode4 import cells, chk
D='/tmp/claude-tool-results/65c61452-c75a-5bcd-bb18-bf9b0d99234e/'
M=1<<32
def decode_fix(keys,PB=5,W=1400,H=840):
    pages=[]
    for k in keys:
        v=cells(glob.glob(D+'*'+k+'*.jpg')[0],PB,W,H); ref=np.array([(v[j]+v[j+4])/2 for j in range(4)])
        lv=np.abs(v[8:,None]-ref[None,:]).argmin(1); n=len(lv)//4*4; q=lv[:n].reshape(-1,4)
        pages.append(bytearray((q[:,0]<<6|q[:,1]<<4|q[:,2]<<2|q[:,3]).astype(np.uint8).tobytes()))
    per=len(pages[0]); data=bytearray(b''.join(pages)); n=int.from_bytes(data[:4],'big'); tgt=int.from_bytes(data[4:8],'big')
    pos=[pi*per+per-1 for pi in range(len(pages)) if pi*per+per-1-8<n]
    for bi in pos: data[bi]&=~3
    base=chk(bytes(data[8:8+n])); need=(tgt-base)%M
    w=[(bi-8)%251+1 for bi in pos]; h=len(w)//2; A,B=w[:h],w[h:]
    def sums(ws):
        s=np.zeros(1,np.int64); 
        for x in ws: s=(s[:,None]+np.arange(4,dtype=np.int64)[None,:]*x).ravel()
        return s%M
    SA=sums(A); SB=sums(B)
    idx={}
    order=np.argsort(SA); sa=SA[order]
    for jb,sb in enumerate(SB.tolist()):
        want=(need-sb)%M; k=np.searchsorted(sa,want)
        if k<len(sa) and sa[k]==want:
            ia=int(order[k]); lv=[]
            for _ in A: lv.append(ia%4); ia//=4
            lv=lv[::-1]; jbb=jb; lb=[]
            for _ in B: lb.append(jbb%4); jbb//=4
            lb=lb[::-1]; 
            for bi,l in zip(pos,lv+lb): data[bi]|=l
            body=bytes(data[8:8+n])
            if chk(body)!=tgt:
                for bi in pos: data[bi]&=~3
                continue
            try: return parse(zlib.decompress(body,-15))
            except Exception:
                for bi in pos: data[bi]&=~3
                continue
    raise ValueError('no fix')
def parse(raw):
    hl=int.from_bytes(raw[:4],'big'); head=json.loads(raw[4:4+hl]); base=4+hl; res={}
    for name,h in head.items():
        b=raw[base+h['off']:base+h['off']+h['len']]
        if h['t']=='j': res[name]=json.loads(b); continue
        a=np.frombuffer(b,np.uint8); vals=[]; cur=0; mul=1
        for x in a.tolist():
            cur+=(x&127)*mul
            if x&128: mul*=128
            else: vals.append(cur); cur=0; mul=1
        u=np.array(vals,np.int64); r=np.where(u%2==1,-(u+1)//2,u//2).reshape(h['ny'],h['nx']); h['z']=np.cumsum(np.cumsum(r,0),1)/h['sc']; res[name]=h
    return res
