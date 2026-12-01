import pickle, sys, json
from PIL import Image, ImageDraw
EX=[-700,743,-980,700]
def stitched():
    c=Image.new('RGB',(1443,1680))
    for j in range(2): c.paste(Image.open(f'aerial/bm_r{j}.jpg').convert('RGB'),(0,j*840))
    return c
def view(x0,y0,x1,y1,sc,out,extra=None,grid=100,img=None):
    im=img or stitched(); X=lambda x:(x-EX[0]); Y=lambda y:(EX[3]-y)
    c=im.crop((X(x0),Y(y1),X(x1),Y(y0))).resize(((x1-x0)*sc,(y1-y0)*sc),Image.LANCZOS); d=ImageDraw.Draw(c)
    P=lambda p:((p[0]-x0)*sc,(y1-p[1])*sc)
    for gx in range((x0//grid+1)*grid,x1,grid): d.line([P((gx,y0)),P((gx,y1))],fill=(255,255,255,60),width=1); d.text((P((gx,y1))[0]+2,2),str(gx),fill=(255,255,0))
    for gy in range((y0//grid+1)*grid,y1,grid): d.line([P((x0,gy)),P((x1,gy))],fill=(255,255,255),width=1); d.text((2,P((x0,gy))[1]+2),str(gy),fill=(255,255,0))
    O=pickle.load(open('bm_hi.pkl','rb'))['osm']
    for f in O:
        if f['k']=='hole': d.line([P(p) for p in f['g']],fill=(255,0,0),width=2); d.text(P(f['g'][0]),f['ref'].replace('East ','E').replace('North ','N'),fill=(255,255,255))
        elif f['k'] in('water','lateral_water_hazard') and len(f['g'])>2 and extra!='nowater': d.line([P(p) for p in f['g']],fill=(0,200,255),width=1)
        elif f['k'] in('green','bunker','tee'): d.line([P(p) for p in f['g']],fill=(255,0,255),width=1)
    if callable(extra): extra(d,P)
    c.save(out,quality=85); print(c.size)
if __name__=='__main__':
    a=[int(v) for v in sys.argv[1:6]]; view(*a,sys.argv[6])
