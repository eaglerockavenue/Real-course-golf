import zlib, json, numpy as np, sys
sys.path.insert(0,'/home/claude/rc/tools')
from decode4 import cells, F, chk
def pagebytes(i,PB=4,PCW=1280,PCH=None):
    PCH = PCH or int(__import__("os").environ.get("PCH", "832"))
    v=cells(F(i),PB,PCW,PCH); ref=np.array([(v[k]+v[k+4])/2 for k in range(4)]); lv=np.abs(v[8:,None]-ref[None,:]).argmin(1); n=len(lv)//4*4; q=lv[:n].reshape(-1,4)
    return (q[:,0]<<6|q[:,1]<<4|q[:,2]<<2|q[:,3]).astype(np.uint8).tobytes(), ref
def unpack5(ids):
    data=b''.join(pagebytes(i)[0] for i in ids); n=int.from_bytes(data[:4],'big'); body=data[8:8+n]
    if chk(body)!=int.from_bytes(data[4:8],'big'): raise ValueError('checksum mismatch')
    raw=zlib.decompress(body,-15); hl=int.from_bytes(raw[:4],'big'); head=json.loads(raw[4:4+hl]); base=4+hl; res={}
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
if __name__=='__main__':
    b,ref=pagebytes(sys.argv[1]); print(ref, int.from_bytes(b[:4],'big'), len(b))
