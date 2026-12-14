import sys
from PIL import Image, ImageDraw
im=Image.open('/home/claude/rc/aerial/ph_g.png').convert('RGB')
M=0.75; X0=-1575; Y1=900
x0,y0,x1,y1=map(float,sys.argv[1:5]); out=sys.argv[5]; sc=float(sys.argv[6]) if len(sys.argv)>6 else 1
px=lambda x:(x-X0)/M; py=lambda y:(Y1-y)/M
c=im.crop((int(px(x0)),int(py(y1)),int(px(x1)),int(py(y0))))
c=c.resize((int(c.width*sc),int(c.height*sc)))
d=ImageDraw.Draw(c)
g=int(sys.argv[7]) if len(sys.argv)>7 else 50
import math
for gx in range(int(math.ceil(x0/g)*g),int(x1)+1,g):
    X=(px(gx)-px(x0))*sc; d.line([(X,0),(X,c.height)],fill=(255,255,0) if gx%250==0 else (200,200,200),width=1)
    d.text((X+2,2),str(gx),fill=(255,255,0))
for gy in range(int(math.ceil(y0/g)*g),int(y1)+1,g):
    Y=(py(gy)-py(y1))*sc; d.line([(0,Y),(c.width,Y)],fill=(255,255,0) if gy%250==0 else (200,200,200),width=1)
    d.text((2,Y+2),str(gy),fill=(255,255,0))
for extra in sys.argv[8:]:
    pass
c.save(out,quality=85)
print(c.size)
