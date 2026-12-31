import pickle,re,json,math,collections
from shapely.geometry import *;from shapely.ops import unary_union,linemerge
from shapely.prepared import prep
from projection import P,INV
t,o,pl,c=pickle.load(open('cache/raw.pkl','rb'));res,ST,OV,cr=pickle.load(open('cache/routes.pkl','rb'))
W=box(-24300,-15200,24300,22600);W2=box(-24300,-15200,38000,33400);city=c['city']
q=lambda p:[round(v*1e5) for v in INV(*p)]
def enc(cs):
    a=[q(p) for p in cs];out=[*a[0]];
    for u,v in zip(a,a[1:]):
        if u!=v: out+=[v[0]-u[0],v[1]-u[1]]
    return out
def lines(g):
    if g.is_empty:return []
    if g.geom_type=='LineString':return [g]
    return [h for k in getattr(g,'geoms',[]) for h in lines(k)]
B=collections.defaultdict(list)
CL={'Expressway':0,'Major Arterial':1,'Minor Arterial':2,'Collector':2,'Local':3,'Expressway Ramp':4,'Major Arterial Ramp':4,'Minor Arterial Ramp':4,'Busway':3}
for (n,k),v in t.items():
    if k in CL:B[(n,CL[k])]+=v
out=city.buffer(12);po=prep(out)
CO={'motorway':0,'trunk':0,'primary':1,'secondary':1,'tertiary':2,'residential':3,'unclassified':3,'living_street':3,'motorway_link':4,'primary_link':4,'secondary_link':4}
for (n,k),v in o.items():
    if k in CO:
        for g in v:
            if po.contains(g):continue
            B[(n,CO[k])]+=lines(g.difference(out)) if po.intersects(g) else [g]
S=[]
for (n,k),v in B.items():
    g=linemerge(MultiLineString([[(round(x,0),round(y,0)) for x,y in l.coords] for l in v if l.length>3])) if v else None
    if g is None:continue
    L=[l.simplify(3) for l in lines(g.intersection(W2 if k<3 else W)) if l.length>12]
    if L:S.append([re.sub(r'^F G Gardiner Xy','Gardiner Expressway',n) if k!=4 else '',k,[enc(l.coords) for l in L]])
S.sort(key=lambda s:-s[1])
def dump(f,r):
    open('../docs/'+f,'w').write('[\n'+',\n'.join(json.dumps(x,separators=(',',':'),ensure_ascii=False) for x in r)+'\n]')
import os;os.makedirs('../docs',exist_ok=True)
dump('streets.json',S);print('streets',len(S))
# nature
lake_land=unary_union([city,Polygon([(-11650,-12850),(-12050,-13900),(-12700,-14700),*[P(b,a) for a,b in [(43.550,-79.583),(43.500,-79.615),(43.44,-79.66),(43.39,-79.71),(43.32,-79.79),(43.25,-79.80),(43.2,-80.6),(44.4,-80.6),(44.4,-78.4),(43.87,-78.5),(43.845,-78.93),(43.81,-79.03),(43.815,-79.085)]],(21300,8000),(20500,7450),(18500,7300),(0,3000),(-14000,-5000),(-13000,-10000)])]).buffer(15).buffer(-15)
water=box(-90000,-55000,80000,70000).difference(lake_land)
N=[]
def polys(g):
    return [g] if g.geom_type=='Polygon' else [h for k in getattr(g,'geoms',[]) for h in polys(k)]
def addp(kind,name,g,tol=5):
    g=g.simplify(tol)
    for p in polys(g):
        if p.area>2500:N.append([kind,name,[enc(p.exterior.coords)]+[enc(i.coords) for i in p.interiors if Polygon(i).area>2500]])
addp('w','',water,4)
gr=re.compile(r"(Park|Golf (Club|Course)|Cemetery|Ravine|Conservation Area|Woods|Woodlot|Greenway|Forest|Grounds|Gardens|Golf and Country Club|Country Club|Botanical Garden|Reserve|Common|Marsh|Greenbelt|Valley|Zoo|Parkland|Memorial Park.*|Parkette)$")
bad=re.compile(r'Library|School|Business|Condo|Industrial|Office|Trailer|Mobile|Baseball|Skate|Dog|Splash|Playground|Parking|Car Park|Towers?|Apartment|Plaza|Sherway|Maple Leaf|Church|Centre|Pool|Water Park|Exhibition|Mall')
for n,v in pl.items():
    if gr.search(n) and not bad.search(n):
        g=unary_union(v)
        if g.area>5000 and g.intersects(W) and g.area<3e7:addp('g',n,g.intersection(W))
    elif re.search(r'(Pond|Lake|Reservoir|Lagoon)$',n) and not re.search(r'School|Park|Condo',n):
        g=unary_union(v)
        if g.area>3000 and g.intersects(W):addp('w',n,g)
    elif re.match(r'(Toronto Pearson International Airport|Billy Bishop.*Airport|Downsview Airport)$',n):addp('a',n,unary_union(v))
for (n,k),v in o.items():
    if k=='unknown' and re.search(r'(River|Creek|River East Branch|River West Branch|Don River.*)$',n):
        for l in lines(linemerge(MultiLineString([list(x.coords) for x in v]) if v else MultiLineString()).intersection(W)):
            if l.length>80:N.append(['r',n,[enc(l.simplify(5).coords)]])
    elif k=='unknown' and re.search(r'(Subdivision|Union Station Rail Corridor|[Ss]pur)$',n):
        for l in lines(MultiLineString([list(x.coords) for x in v]).intersection(W)):
            if l.length>150:N.append(['t','',[enc(l.simplify(5).coords)]])
dump('nature.json',N);print(collections.Counter(x[0] for x in N))
# transit
OFF={('11','Queens Quay','CN Tower'):.42,('12','Queens Quay','CN Tower'):-.42,('11','CN Tower','Harbourfront'):.42,('12','CN Tower','Harbourfront'):-.42,('11','Harbourfront','Union'):.42,('12','Harbourfront','Union'):-.42,('3','Downsview Park','Downsview South'):.5,('4','Downsview South','Downsview Park'):.5,('1','Spadina','St George'):-.5,('2','Spadina','St George'):.5,('2','Kennedy','Lawrence East'):-.5,('7','Kennedy','Danforth'):.5}
T=[]
for r in res:
    pts=r['pts'];ss=r['stations'];cur=0;C=[pts[0]];ix=[0];parts=[]
    for a,b in zip(ss,ss[1:]):
        xb=OV.get((r['line'],b),ST[b]['xy']);j=next(i for i in range(cur+1,len(pts)) if pts[i]==xb)
        C+=list(LineString(pts[cur:j+1]).simplify(1).coords)[1:];cur=j;ix.append(len(C)-1)
        off=OFF.get((r['line'],a,b),0)
        if (r['line'],a,b)==('11','Jameson','Exhibition'):
            k=min(range(ix[-2],ix[-1]),key=lambda i:math.dist(C[i],ST['Liberty Village']['xy']));assert math.dist(C[k],ST['Liberty Village']['xy'])<1
            parts[-1][2]=k;parts+=[[.86,k,ix[-1]],[0,ix[-1],ix[-1]]];continue
        if parts and parts[-1][0]==off:parts[-1][2]=ix[-1]
        else:parts.append([off,ix[-2],ix[-1]])
    # keep every vertex so station indexes stay valid
    q0=[q(p) for p in C];en=[*q0[0]]
    for u,v in zip(q0,q0[1:]):en+=[v[0]-u[0],v[1]-u[1]]
    T.append(dict(line=r['line'],stations=ss,c=en,ix=ix,parts=parts))
clean=lambda x:re.sub(r'\(.*?\)\??|\?|\|.*','',x).replace('.?','').strip()
stn=[]
for s,v in ST.items():
    l=v['loc'];at=''
    if isinstance(l[0],str) and 'RAIL' not in l: at=re.sub(r'\s+',' ',(v.get('at') or clean(l[0]))+' & '+clean(l[1]))
    ls=sorted(cr[s],key=lambda x:99 if x=='UPX' else int(x))
    stn.append([v['name'],ls,*q(v['xy']),at])
ix={k:i for i,k in enumerate(ST)}
for r in T:r['ids']=[ix[x] for x in r.pop('stations')]
pair=['Liberty Village','Liberty Village UP']
json.dump(dict(links=[[ix[x] for x in pair]],routes=T,stations=stn,walk=[[*q(ST['Dundas West']['xy']),*q(OV[('UPX','Dundas West')])],[v for x in pair for v in q(ST[x]['xy'])]]),open('../docs/transit.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(stn),sum(len(s[1])>1 for s in stn),[ (s[0],s[4]) for s in stn if s[4]][:200:9])
