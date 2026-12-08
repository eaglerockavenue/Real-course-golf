import sys,glob,zlib,numpy as np; sys.path.insert(0,'/home/claude/rc/tools')
from decode4 import cells, chk
from fixlast2 import parse
D='/tmp/claude-tool-results/65c61452-c75a-5bcd-bb18-bf9b0d99234e/'
def decode_known(keys,last,PB=5,W=1400,H=840):
    pages=[]
    for k,lb in zip(keys,last):
        v=cells(glob.glob(D+'*'+k+'*.jpg')[0],PB,W,H); ref=np.array([(v[j]+v[j+4])/2 for j in range(4)])
        lv=np.abs(v[8:,None]-ref[None,:]).argmin(1); n=len(lv)//4*4; q=lv[:n].reshape(-1,4)
        b=bytearray((q[:,0]<<6|q[:,1]<<4|q[:,2]<<2|q[:,3]).astype(np.uint8).tobytes())
        if lb is not None: b[-1]=lb
        pages.append(b)
    data=b''.join(pages); n=int.from_bytes(data[:4],'big'); body=data[8:8+n]
    assert chk(body)==int.from_bytes(data[4:8],'big'),'checksum'
    return parse(zlib.decompress(body,-15))
