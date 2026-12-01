import sys, numpy as np
from PIL import Image
import colorsys
def grade(path,out=None,amt=0.8,dk=0.06,vmax=0.72):
    a=np.asarray(Image.open(path).convert('RGB')).astype(float)/255
    import matplotlib.colors as mc
    h=mc.rgb_to_hsv(a); H,S,V=h[...,0]*360,h[...,1],h[...,2]
    # vegetation-ish: brown through olive, not bright (sand, roofs, roads stay)
    w=np.clip((H-12)/10,0,1)*np.clip((95-H)/15,0,1)*np.clip((vmax-V)/0.1,0,1)*np.clip((S-0.1)/0.08,0,1)*amt
    H2=H+(104-H)*w; S2=np.clip(S*(1+0.25*w)+0.06*w,0,1); V2=V*(1-dk*w)
    o=mc.hsv_to_rgb(np.stack([H2/360,S2,V2],-1)); Image.fromarray((o*255).astype('uint8')).save(out or path,quality=86)
if __name__=='__main__':
    grade(sys.argv[1],amt=float(sys.argv[2]),dk=float(sys.argv[3]),vmax=float(sys.argv[4]))
