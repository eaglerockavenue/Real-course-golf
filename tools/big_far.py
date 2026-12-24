import sys, json, numpy as np
sys.path.insert(0,'/home/claude/rc/tools'); import fetch_direct as F
from PIL import Image, ImageEnhance
K=sys.argv[1]; lat0,lon0=float(sys.argv[2]),float(sys.argv[3]); R=int(sys.argv[4]); S=int(sys.argv[5]); PX=int(sys.argv[6])
N=int(2*R/S)+1
z=F.dem_terrarium(lat0,lon0,-R,-R,N,N,S,z=12) if len(sys.argv)>7 else F.dem(lat0,lon0,-R,-R,N,N,S)
old=json.load(open('/home/claude/rc/assets/'+K+'_far.json')); oN=old['N']; ov=np.array(old['v']).reshape(oN,oN)
# compare on the old grid points that fall on the new grid
diffs=[]
for j in range(0,oN,10):
  for i in range(0,oN,10):
    x=-old['R']+i*old['S']; y=-old['R']+j*old['S']
    ii=(x+R)/S; jj=(y+R)/S
    if ii==int(ii) and jj==int(jj): diffs.append(z[int(jj),int(ii)]-ov[j,i])
print('align check n',len(diffs),'mean',np.mean(diffs),'absmean',np.mean(np.abs(diffs)))
mpp=2*R/PX; zz=min(19,F.zoom_for(lat0,mpp)+1)
a=F.render(lat0,lon0,-R,R,-R,R,PX,PX,zz)
ImageEnhance.Color(Image.fromarray(a)).enhance(1.1).save('/home/claude/pipe/anfar/'+K+'_far.jpg',quality=84)
json.dump({'R':R,'S':S,'N':N,'v':np.round(z).astype(int).ravel().tolist()},open('/home/claude/pipe/anfar/'+K+'_far.json','w'),separators=(',',':'))
print('ok',N,z.max(),z.min())
