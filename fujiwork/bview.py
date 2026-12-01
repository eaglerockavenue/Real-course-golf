from PIL import Image,ImageDraw
im=Image.open('/home/claude/rc/fuji_full.png').convert('RGB'); mpp=0.9734480301101687; x0=-760.2872; yt=990.2396
d=ImageDraw.Draw(im); P=lambda p:((p[0]-x0)/mpp,(yt-p[1])/mpp)
for ln in open('/home/claude/rc/geo_fuji.txt'):
    k=ln[0]; 
    if k not in 'BG': continue
    pts=[];x=y=0
    for i,p in enumerate(ln.split()[1:]):
        a,b=map(int,p.split(','))
        if i==0:x,y=a,b
        else:x+=a;y+=b
        pts.append(P((x,y)))
    d.polygon(pts,outline=(255,0,0) if k=='B' else (255,255,0),width=2)
import sys
a=list(map(float,sys.argv[1:5])); L=(a[0]-x0)/mpp;R=(a[1]-x0)/mpp;T=(yt-a[3])/mpp;B=(yt-a[2])/mpp
c=im.crop((int(L),int(T),int(R),int(B))); s=float(sys.argv[5]); c=c.resize((int(c.width*s),int(c.height*s))); c.save(sys.argv[6],quality=85); print(c.size)
