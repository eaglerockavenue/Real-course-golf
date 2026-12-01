# new-format stitch: rows are 1485x812 screenshots, top 784 px valid
import json, math, sys, pickle
import numpy as np
from PIL import Image, ImageEnhance, ImageDraw
from scipy import ndimage as ndi
PL={'pv':dict(rows=2,mpp=1.0,X0=-720,Y1=840,pk='pv_hi.pkl',pre='pv'),'bm':dict(rows=2,mpp=1.0,X0=-700,Y1=700,pk='bm_hi.pkl',pre='bm'),
    'tr':dict(rows=2,mpp=1.25,X0=-928,Y1=980,pk='tr_hi.pkl',pre='tr')}
def stitch(pat,rows):
    c=Image.new('RGB',(1443,840*rows))
    for j in range(rows):
        im=Image.open(pat%j).convert('RGB'); assert im.size==(1443,840),im.size
        c.paste(im,(0,j*840))
    return c
out={}
for k in sys.argv[1:]:
    p=PL[k]; r=p['mpp']; geo=open(f'geo_{k}.txt').read()
    canvas=stitch(f'aerial/{k}_r%d.jpg',p['rows']); W,H=canvas.size
    ex=[p['X0'],p['X0']+W*r,p['Y1']-H*r,p['Y1']]
    pass
    a=np.asarray(canvas).astype(float); R_,G_,B_=a[...,0],a[...,1],a[...,2]; mpp=r
    turf=((G_>R_*1.05)&(G_>B_*1.15)&(G_>90)).astype(float); sand=((R_>170)&(G_>160)&(B_>120)&(abs(R_-G_)<35)).astype(float)
    mask=Image.new('L',(W,H),0); smask=Image.new('L',(W,H),0); d=ImageDraw.Draw(mask); ds=ImageDraw.Draw(smask)
    X=lambda x:(x-ex[0])/mpp; Y=lambda y:(ex[3]-y)/mpp
    for line in geo.strip().split('\n'):
        t=line[0]
        if t not in 'GFB': continue
        pts=[];x=y=0
        for ii,pp in enumerate(line.split(' ')[1:]):
            q,ww=map(int,pp.split(','))
            if ii==0:x,y=q,ww
            else:x+=q;y+=ww
            pts.append((X(x),Y(y)))
        if len(pts)>2:(ds if t=='B' else d).polygon(pts,fill=255)
    m=np.asarray(mask)/255.0; sm=np.asarray(smask)/255.0; best=None; RR=int(14/mpp)
    for dy in range(-RR,RR+1):
        for dx in range(-RR,RR+1):
            mm=np.roll(np.roll(m,dy,0),dx,1); ss=np.roll(np.roll(sm,dy,0),dx,1)
            sc=(mm*turf).sum()/max(1,mm.sum())+1.5*(ss*sand).sum()/max(1,ss.sum())
            if best is None or sc>best[0]: best=(sc,dx,dy)
    shx,shy=-best[1]*mpp,best[2]*mpp
    ex=[ex[0]+shx,ex[1]+shx,ex[2]+shy,ex[3]+shy]
    canvas.save(f'assets/{k}_aerial.jpg',quality=84)
    # far / mid
    fa=stitch(f'aerial/{k}_far%d.jpg',2).crop((0,0,1443,1443)); fa_a=np.asarray(fa).astype(float); dark=fa_a.max(-1)<0
    if dark.any(): fa_a[dark]=[38,70,78]; fa=Image.fromarray(fa_a.astype('uint8'))
    ImageEnhance.Color(fa.resize((1120,1120),Image.LANCZOS)).enhance(1.1).save(f'assets/{k}_far.jpg',quality=82)
    stitch(f'aerial/{k}_mid%d.jpg',2).crop((0,0,1443,1443)).save(f'aerial/{k}_midraw.png')
    pk=pickle.load(open(p['pk'],'rb'))
    for t in ['far','mid']:
        h=pk[p['pre']+t]; z=np.round(h['z']).astype(int); N=h['nx']; assert z.shape==(N,N)
        json.dump({'R':-h['X0'],'S':h['S'],'N':N,'v':z.ravel().tolist()},open(f'assets/{k}_far.json' if t=='far' else f'{k}_mid_h.json','w'),separators=(',',':'))
    # trees
    s=mpp/1.0; w2,h2=int(W*s),int(H*s); b=np.asarray(canvas.resize((w2,h2),Image.BILINEAR)).astype(float)/255
    rr,gg,bb_=b[...,0],b[...,1],b[...,2]; vv=b.max(-1); mn=b.min(-1); sat=(vv-mn)/(vv+1e-6); lum=0.3*rr+0.59*gg+0.11*bb_
    bg=ndi.uniform_filter(lum,25); green=(gg>=rr*0.95)&(gg>=bb_*0.95)
    tm=ndi.binary_opening((lum<0.36)&(lum<bg-0.035)&green&(sat>0.12),iterations=1)
    dist=ndi.distance_transform_edt(tm); mx=ndi.maximum_filter(dist,size=7); peaks=np.argwhere((dist==mx)&(dist>=1.5))
    taken=np.zeros_like(tm); flat=[]
    for (yy,xx) in sorted(peaks.tolist(),key=lambda q:-dist[q[0],q[1]]):
        if taken[yy,xx]: continue
        rad=float(dist[yy,xx])+0.8
        taken[max(0,int(yy-rad)):min(h2,int(yy+rad)+1),max(0,int(xx-rad)):min(w2,int(xx+rad)+1)]=True
        gx=ex[0]+(xx+0.5)/w2*(ex[1]-ex[0]); gy=ex[3]-(yy+0.5)/h2*(ex[3]-ex[2])
        if rad>=1.6: flat+=[int(round(gx)),int(round(gy)),int(round(min(rad,9)*10))]
    open(f'assets/{k}_trees.json','w').write(json.dumps(flat,separators=(',',':')))
    out[k]={'aerial':[round(e,2) for e in ex],'shift':[round(shx,1),round(shy,1)],'trees':len(flat)//3,'size':canvas.size,'score':round(best[0],3)}
    print(k,out[k])
    # overlay preview
    pv=canvas.copy(); dr=ImageDraw.Draw(pv)
    X=lambda x:(x-ex[0])/mpp; Y=lambda y:(ex[3]-y)/mpp
    for line in geo.strip().split('\n'):
        t=line[0]
        if t not in 'GFBHTW': continue
        pts=[];x=y=0
        for ii,pp in enumerate(line.split(' ')[1:]):
            q,ww=map(int,pp.split(','))
            if ii==0:x,y=q,ww
            else:x+=q;y+=ww
            pts.append((X(x),Y(y)))
        col={'G':(0,255,0),'F':(255,255,0),'B':(255,0,255),'H':(255,0,0),'T':(0,255,255),'W':(0,128,255)}[t]
        dr.line(pts+([pts[0]] if t!='H' else []),fill=col,width=2)
    for i in range(0,len(flat),3): x,y=X(flat[i]),Y(flat[i+1]); dr.point((x,y),fill=(255,255,255))
    pv.save(f'/tmp/{k}_ov.jpg',quality=80)
m=json.load(open('assets/meta9.json')); m.update(out); json.dump(m,open('assets/meta9.json','w'))
