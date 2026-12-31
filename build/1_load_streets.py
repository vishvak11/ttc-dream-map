import json,glob,re,math,gzip,pickle,collections
import mapbox_vector_tile as mvt
from shapely.geometry import *
from shapely.ops import unary_union,linemerge
from shapely.strtree import STRtree
LON0,LAT0=-79.4,43.7
KX=111320*math.cos(math.radians(LAT0));KY=111130
P=lambda lo,la:((lo-LON0)*KX,(la-LAT0)*KY)
# ---- TCL
tcl=collections.defaultdict(list)
Z=14;N=2**Z
for f in glob.glob('sources/centreline/tiles/vector/14/*/*.pbf'):
    x,y=int(f.split('/')[-2]),int(f.split('/')[-1][:-4])
    b=open(f,'rb').read()
    if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
    L=mvt.decode(b,default_options={'y_coord_down':True})['streets'];E=L['extent']
    clip=box(0,0,E,E)
    def cv(c):
        X=(x+c[0]/E)/N;Y=(y+c[1]/E)/N
        return P(X*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*Y)))))
    for ft in L['features']:
        g=ft['geometry'];pr=ft['properties']
        g=shape(g).intersection(clip)
        for h in getattr(g,'geoms',[g]):
            if h.geom_type=='LineString' and len(h.coords)>1: tcl[(pr['name'],pr['class'])].append(LineString([cv(c) for c in h.coords]))
S=[]
for f in glob.glob('sources/osm/data/streets_*.json'): S+=json.load(open(f))
def split(pts):
    out=[];cur=[pts[0]]
    ang=lambda a,b:math.atan2(b[1]-a[1],b[0]-a[0])
    dif=lambda a,b:abs((a-b+math.pi)%(2*math.pi)-math.pi)
    for i in range(1,len(pts)):
        a,b=pts[i-1],pts[i];d=math.dist(a,b)
        if d==0: continue
        brk=False
        if d>60:
            A=ang(a,b);t=[]
            if len(cur)>1:t.append(dif(ang(cur[-2],a),A))
            if i+1<len(pts) and math.dist(b,pts[i+1])>0:t.append(dif(A,ang(b,pts[i+1])))
            brk=d>1500 or (t and max(t)>.45 and (d>130 or max(t)>1.2))
        if brk:
            if len(cur)>1:out.append(LineString(cur))
            cur=[b]
        else:cur.append(b)
    if len(cur)>1:out.append(LineString(cur))
    return out
def rings(pts):
    out=[];i=0
    while i<len(pts):
        j=next((k for k in range(i+3,len(pts)) if pts[k]==pts[i]),None)
        if j is None:break
        p=Polygon(pts[i:j+1]).buffer(0);out.append(p);i=j+1
    return out
osm=collections.defaultdict(list);poly=collections.defaultdict(list)
for s in S:
    pts=[P(c['lng'],c['lat']) for c in s['coordinates']]
    if len(pts)<2:continue
    osm[(s['name'],s['type'])]+=split(pts)
    if s['type']=='unknown':
        r=[p for p in rings(pts) if not p.is_empty]
        if r:poly[s['name']]+=r
city={}
for f in ['sources/boundary/simple.geojson']:
    d=json.load(open(f));print(f,len(d['features']),list(d['features'][0]['properties'].items())[:4])
    city['city']=unary_union([Polygon([P(*c[:2]) for c in r[0]]) if 1 else 0 for ft in d['features'] for r in ([ft['geometry']['coordinates']] if ft['geometry']['type']=='Polygon' else ft['geometry']['coordinates'])]).buffer(8).buffer(-8)
pickle.dump((dict(tcl),dict(osm),dict(poly),city),open('cache/raw.pkl','wb'))
print(len(tcl),len(osm),len(poly),{k:(v.geom_type,v.area/1e6) for k,v in city.items()})
