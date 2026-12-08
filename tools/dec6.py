# decode pages from 1400x840 screenshots (PB cells) by blob ids, in order
import sys, glob, zlib, json, numpy as np
sys.path.insert(0,'/home/claude/rc/tools')
from decode4 import cells, chk
D='/tmp/claude-tool-results/65c61452-c75a-5bcd-bb18-bf9b0d99234e/'
def page(k,PB=5):
    f=glob.glob(D+'*'+k+'*.jpg')[0]; v=cells(f,PB,1400,840); ref=np.array([(v[i]+v[i+4])/2 for i in range(4)])
    lv=np.abs(v[8:,None]-ref[None,:]).argmin(1); dev=np.abs(v[8:]-ref[lv]).max(); n=len(lv)//4*4; q=lv[:n].reshape(-1,4)
    return (q[:,0]<<6|q[:,1]<<4|q[:,2]<<2|q[:,3]).astype(np.uint8).tobytes(), dev
def unpack(keys,PB=5):
    parts=[page(k,PB) for k in keys]; print('max dev',max(p[1] for p in parts))
    data=b''.join(p[0] for p in parts); n=int.from_bytes(data[:4],'big'); body=data[8:8+n]
    assert chk(body)==int.from_bytes(data[4:8],'big'), 'checksum'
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
