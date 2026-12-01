import json, sys, math
sys.path.insert(0,'tools')
import treeblob2
from treeblob2 import detect
from treeqa import count
from geoinfo import pts
from PIL import Image, ImageDraw
treeblob2.detect.src='bak_trees/%s_trees.json'
panes=[]
for k in sys.argv[1:]:
    ex,W,H,flat,n0=detect(k)
    from treeqa import masks
    mk,_,_=masks(k,ex); wm=mk['A']|mk['W']|mk['G']; ff=[]
    for i in range(0,len(flat),3):
        px=int(flat[i]-ex[0]); py=int(ex[3]-flat[i+1])
        if 0<=px<W and 0<=py<H and wm[py,px]: continue
        ff+=flat[i:i+3]
    flat=ff; json.dump(flat,open(f'assets/{k}_trees.json','w'),separators=(',',':'))
    c=count(k,flat,ex); print(k,n0,'->',len(flat)//3,'on F/G/B/T',c['F'],c['G'],c['B'],c['T'])
    Hs=[pts(l) for l in open(f'geo_{k}.txt').read().strip().split('\n') if l[0]=='H']; p=Hs[min(4,len(Hs)-1)]; cx=(p[0][0]+p[-1][0])/2; cy=(p[0][1]+p[-1][1])/2; half=130; sc=3
    im=Image.open(f'assets/{k}_aerial.jpg').convert('RGB').resize((W,H),Image.BICUBIC); x0,y0=int(cx-half-ex[0]),int(ex[3]-(cy+half))
    cr=im.crop((x0,y0,x0+2*half,y0+2*half)).resize((2*half*sc,2*half*sc),Image.LANCZOS); raw=cr.copy(); d=ImageDraw.Draw(cr)
    for i in range(0,len(flat),3):
        px,py=(flat[i]-ex[0]-x0)*sc,(ex[3]-flat[i+1]-y0)*sc
        if 0<=px<cr.size[0] and 0<=py<cr.size[1]: q=flat[i+2]/10*sc; d.ellipse((px-q,py-q,px+q,py+q),outline=(0,255,0) if flat[i+2]>=22 else (255,220,0),width=2)
    d.text((6,6),k,fill=(255,255,255)); panes.append((k,raw,cr))
for n in range(0,len(panes),2):
    o=Image.new('RGB',(780*2,780*2))
    for j,(k,raw,cr) in enumerate(panes[n:n+2]): o.paste(raw,(0,j*780)); o.paste(cr,(780,j*780))
    o.save(f'/tmp/pass_{n//2}.jpg',quality=82)
