import sys,math; sys.path.insert(0,'tools')
from geoinfo import pts
from shapely.geometry import LineString, Polygon, MultiPolygon
from shapely.ops import unary_union
for k in sys.argv[1:]:
    L=[l for l in open(f'geo_{k}.txt').read().strip().split('\n') if l[0]!='C']
    g=[]
    for l in L:
        p=pts(l)
        if l[0]=='H': g.append(LineString(p).buffer(75))
        elif l[0] in 'GTBF' and len(p)>2: g.append(Polygon(p).buffer(0).buffer(45))
    u=unary_union(g).buffer(60).buffer(-60)
    if isinstance(u,MultiPolygon):
        # bridge the pieces with corridors between nearest points
        parts=sorted(u.geoms,key=lambda a:-a.area); base=parts[0]
        for q in parts[1:]:
            from shapely.ops import nearest_points
            a,b=nearest_points(base,q); base=unary_union([base,q,LineString([a,b]).buffer(40)])
        u=base
    u=Polygon(u.exterior).simplify(6)
    c=[(round(x),round(y)) for x,y in list(u.exterior.coords)[:-1]]
    s='C '+' '.join([f'{c[0][0]},{c[0][1]}']+[f'{c[i][0]-c[i-1][0]},{c[i][1]-c[i-1][1]}' for i in range(1,len(c))])
    open(f'geo_{k}.txt','w').write('\n'.join([s]+L)+'\n'); print(k,len(c),'pts area ha',round(u.area/1e4))
