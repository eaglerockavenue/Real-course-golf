from PIL import Image,ImageDraw
from holes import H,line
im=Image.open('/home/claude/rc/fuji_full.png').convert('RGB'); mpp=0.9734480301101687; x0=-760.2872; yt=990.2396
d=ImageDraw.Draw(im)
P=lambda p:((p[0]-x0)/mpp,(yt-p[1])/mpp)
for h in H:
    l=line(h); d.line([P(p) for p in l],fill=(255,0,255),width=3)
    g=P(h[4]); d.ellipse([g[0]-14,g[1]-14,g[0]+14,g[1]+14],outline=(255,255,0),width=3)
    t=P(l[0]); d.rectangle([t[0]-6,t[1]-6,t[0]+6,t[1]+6],fill=(0,255,255)); d.text((t[0]+8,t[1]),str(h[0]),fill=(255,255,255))
    d.text((g[0]+16,g[1]-8),'G%d'%h[0],fill=(255,255,0))
im=im.crop((150,150,1400,1900)); im=im.resize((im.width*7//10,im.height*7//10)); im.save('/tmp/routing.jpg',quality=85); print(im.size)
