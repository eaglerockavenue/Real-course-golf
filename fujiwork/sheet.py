from PIL import Image,ImageDraw
from holes import H
im=Image.open('/home/claude/rc/fuji_full.png').convert('RGB'); mpp=0.9734480301101687; x0=-760.2872; yt=990.2396
R=60; S=3; tiles=[]
for h in H:
    gx,gy=h[4]; L=(gx-R-x0)/mpp; T=(yt-gy-R)/mpp; c=im.crop((int(L),int(T),int(L+2*R/mpp),int(T+2*R/mpp))).resize((240,240))
    d=ImageDraw.Draw(c)
    for v in range(-R,R+1,20):
        p=(v+R)/(2*R)*240; col=(255,0,0) if v==0 else (255,160,160)
        d.line([(p,0),(p,240)],fill=col); d.line([(0,p),(240,p)],fill=col)
    d.text((3,3),'%d (%d,%d)'%(h[0],gx,gy),fill=(255,255,0))
    tiles.append(c)
sh=Image.new('RGB',(6*244,3*244),'white')
for i,t in enumerate(tiles): sh.paste(t,((i%6)*244,(i//6)*244))
sh.save('/tmp/greens.jpg',quality=88)
