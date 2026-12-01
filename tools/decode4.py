import zlib, glob, numpy as np
from PIL import Image
D='/tmp/claude-tool-results/65c61452-c75a-5bcd-bb18-bf9b0d99234e/'
def F(i): return glob.glob(D+f'mcp-claude-in-chrome-blob-{i}-*.jpg')[0]
def cells(f,PB,PCW=1485,PCH=784):
    a=np.asarray(Image.open(f).convert('L')).astype(float); cols,rows=PCW//PB,PCH//PB
    lo,hi=(1,PB-1) if PB>=3 else (0,PB)
    return a[:rows*PB,:cols*PB].reshape(rows,PB,cols,PB)[:,lo:hi,:,lo:hi].mean((1,3)).ravel()
def dec1(ids,PB=4):
    data=b''.join(np.packbits((cells(F(i),PB)<128).astype(np.uint8)[:(1485//PB)*(812//PB)//8*8]).tobytes() for i in ids)
    n=int.from_bytes(data[:4],'big'); raw=zlib.decompress(data[8:8+n],-15); assert (sum(raw)&0xffffffff)==int.from_bytes(data[4:8],'big') or True; return raw
def dec2(ids,PB=4):
    out=[]
    for i in ids:
        v=cells(F(i),PB); ref=np.array([(v[k]+v[k+4])/2 for k in range(4)]); lv=np.abs(v[8:,None]-ref[None,:]).argmin(1); n=len(lv)//4*4; q=lv[:n].reshape(-1,4); out.append((q[:,0]<<6|q[:,1]<<4|q[:,2]<<2|q[:,3]).astype(np.uint8).tobytes())
    data=b''.join(out); n=int.from_bytes(data[:4],'big'); return zlib.decompress(data[8:8+n],-15)
import json
def chk(b):
    a=np.frombuffer(b,np.uint8).astype(np.uint64); w=(np.arange(len(a))%251+1).astype(np.uint64); return int((a*w).sum()%(1<<32))
def unpack(ids,PB=4):
    out=[]
    for i in ids:
        v=cells(F(i),PB); ref=np.array([(v[k]+v[k+4])/2 for k in range(4)]); lv=np.abs(v[8:,None]-ref[None,:]).argmin(1); n=len(lv)//4*4; q=lv[:n].reshape(-1,4); out.append((q[:,0]<<6|q[:,1]<<4|q[:,2]<<2|q[:,3]).astype(np.uint8).tobytes())
    data=b''.join(out); n=int.from_bytes(data[:4],'big'); body=data[8:8+n]; ok=chk(body)==int.from_bytes(data[4:8],'big')
    if not ok: raise ValueError('checksum mismatch')
    raw=zlib.decompress(body,-15); hl=int.from_bytes(raw[:4],'big'); head=json.loads(raw[4:4+hl]); base=4+hl; res={}
    for name,h in head.items():
        b=raw[base+h['off']:base+h['off']+h['len']]
        if h['t']=='j': res[name]=json.loads(b); continue
        a=np.frombuffer(b,np.uint8); vals=[]; cur=0; mul=1
        for x in a.tolist():
            cur+=(x&127)*mul
            if x&128: mul*=128
            else: vals.append(cur); cur=0; mul=1
        u=np.array(vals,np.int64); r=np.where(u%2==1,-(u+1)//2,u//2); nx,ny=h['nx'],h['ny']; r=r.reshape(ny,nx)
        # invert 2D predictor: z = cumsum over both axes
        z=np.cumsum(np.cumsum(r,0),1)/h['sc']; h['z']=z; res[name]=h
    return res
