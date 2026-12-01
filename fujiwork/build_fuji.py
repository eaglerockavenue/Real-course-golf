import json, math, numpy as np, cv2
from PIL import Image, ImageDraw
from holes import H, line
GC = {1:(102,580),2:(190,445),3:(167,165),4:(269,545),5:(373,128),6:(446,550),7:(70,717),8:(19,510),9:(-26,170),
      10:(-105,-330),11:(-349,-768),12:(-495,-473),13:(-445,-292),14:(-370,-655),15:(-280,-113),16:(-210,-505),17:(-110,-456),18:(-23,-51)}
H = [(n,p,c,yd,GC[n],pts) for (n,p,c,yd,g,pts) in H]
D = json.load(open('../fuji_data.json'))
mpp=0.9734480301101687; x0=-760.2872; yt=990.2396
img = np.asarray(Image.open('../fuji_full.png').convert('RGB')).astype(float)
Hh, Ww = img.shape[:2]
lines = {h[0]: line(h) for h in H}
def enc(pts):
    pts=[(int(round(x)),int(round(y))) for x,y in pts]; out=['%d,%d'%pts[0]]
    for i in range(1,len(pts)): out.append('%d,%d'%(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]))
    return ' '.join(out)
L=[]
boundary=[f['g'] for f in D['feats'] if f['k']=='C'][0]
L.append('C '+enc(boundary[:-1]))
for f in D['feats']:
    if f['k']=='A': L.append('A '+enc(f['g'][:-1]))
# holes
for h in H:
    n,par,hcp,yd,g,_=h; l=lines[n]
    L.append('H%d/%d/%d '%(n,par,hcp)+enc(l))
# greens: ellipse aligned with approach direction
greens=[]
for h in H:
    n,par=h[0],h[1]; l=lines[n]; g=h[4]; a=l[-2]; dx,dy=g[0]-a[0],g[1]-a[1]; d=math.hypot(dx,dy); ux,uy=dx/d,dy/d
    A,B=(17,13) if par>3 else (15,13)
    poly=[]
    for k in range(16):
        t=2*math.pi*k/16; ca,sa=math.cos(t)*A,math.sin(t)*B
        wob=1+0.06*math.sin(3*t+n)
        poly.append((g[0]+(ca*ux-sa*uy)*wob, g[1]+(ca*uy+sa*ux)*wob))
    greens.append(poly); L.append('G '+enc(poly))
# tees
for h in H:
    t=lines[h[0]][0]; L.append('T %d,%d'%(round(t[0]),round(t[1])))
# bunkers from sand mask
R_,G_,B_=img[...,0],img[...,1],img[...,2]
mn_=np.minimum(np.minimum(R_,G_),B_); mx_=np.maximum(np.maximum(R_,G_),B_)
sand=((mn_>172)&(mx_-mn_<48)).astype(np.uint8)
mask=Image.new('L',(Ww,Hh),0); ImageDraw.Draw(mask).polygon([((x-x0)/mpp,(yt-y)/mpp) for x,y in boundary],fill=1)
sand&=np.asarray(mask)
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))
op=cv2.morphologyEx(sand,cv2.MORPH_OPEN,k)
op=cv2.morphologyEx(op,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
cnts,_=cv2.findContours(op,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
def near_hole(x,y,lim):
    best=1e9
    for l in lines.values():
        for i in range(1,len(l)):
            ax,ay=l[i-1]; bx,by=l[i]; vx,vy=bx-ax,by-ay; t=max(0,min(1,((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy))); best=min(best,math.hypot(ax+t*vx-x,ay+t*vy-y))
    return best<lim
nb=0
def inpoly(x,y,poly):
    c=False; j=len(poly)-1
    for i in range(len(poly)):
        xi,yi=poly[i]; xj,yj=poly[j]
        if ((yi>y)!=(yj>y)) and (x<(xj-xi)*(y-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
for c in cnts:
    a=cv2.contourArea(c)*mpp*mpp
    if a<10 or a>1600: continue
    (cx,cy),(w,hh),ang=cv2.minAreaRect(c)
    if min(w,hh)*mpp<2.6: continue
    if max(w,hh)/max(1,min(w,hh))>6: continue
    ap=cv2.approxPolyDP(c,1.2,True).reshape(-1,2)
    if len(ap)<3: continue
    pts=[(x0+px*mpp, yt-py*mpp) for px,py in ap]
    mx,my=sum(p[0] for p in pts)/len(pts),sum(p[1] for p in pts)/len(pts)
    if not near_hole(mx,my,75): continue
    if mx<-40 and 40<my<150: continue
    if -70<mx<70 and -15<my<110: continue
    if mx<-400 and -280<my<-150: continue
    if any(inpoly(mx,my,g) for g in greens): continue
    L.append('B '+enc(pts)); nb+=1
open('../geo_fuji.txt','w').write('\n'.join(L)+'\n')
# elevation + green fits
S,X0,X1,Y0,Y1,mn=D['elevHead']; nx=(X1-X0)//S+1; ny=(Y1-Y0)//S+1
A64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'; idx={c:i for i,c in enumerate(A64)}
e=D['enc']; z=np.array([mn+(idx[e[2*i]]*64+idx[e[2*i+1]])/10 for i in range(nx*ny)]).reshape(ny,nx)
def zat(x,y):
    gx=(x-X0)/S; gy=(y-Y0)/S; i=int(math.floor(gx)); j=int(math.floor(gy)); fx=gx-i; fy=gy-j
    i=max(0,min(nx-2,i)); j=max(0,min(ny-2,j))
    return z[j,i]*(1-fx)*(1-fy)+z[j,i+1]*fx*(1-fy)+z[j+1,i]*(1-fx)*fy+z[j+1,i+1]*fx*fy
fits=[]
for h in H:
    gx,gy=h[4]; rows=[];rhs=[]
    for dx in range(-40,41,8):
        for dy in range(-40,41,8):
            if dx*dx+dy*dy>1600: continue
            rows.append([1,dx,dy,dx*dx,dx*dy,dy*dy]); rhs.append(zat(gx+dx,gy+dy))
    c=np.linalg.lstsq(np.array(rows,float),np.array(rhs),rcond=None)[0]
    fits.append('%d,%d,%.2f,%.4f,%.4f,%.5f,%.5f,%.5f'%(gx,gy,c[0],c[1],c[2],c[3],c[4],c[5]))
open('../elev_fuji.txt','w').write('ELEV %d,%d,%d,%d,%d,%d\n%s\nGFIT %s\n'%(S,X0,X1,Y0,Y1,mn,e,';'.join(fits)))
print('bunkers',nb,'z range',z.min(),z.max())
for h in H: print(h[0], [tuple(round(v) for v in p) for p in lines[h[0]]], round(zat(*lines[h[0]][0])), round(zat(*h[4])))
