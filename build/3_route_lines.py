import pickle,re,math,json,heapq,collections
from shapely.geometry import *;from shapely.ops import unary_union
from shapely.strtree import STRtree
import numpy as np
from scipy.spatial import cKDTree
from projection import P,INV
t,o,pl,c=pickle.load(open('cache/raw.pkl','rb'));ST=pickle.load(open('cache/st.pkl','rb'))
D='>' # direct
SC='St.? Clair Avenue (West|East)';EG='Eglinton Avenue (West|East)';SH='Sheppard Avenue (West|East)';FI='Finch Avenue West'
L1='Yonge-University-Spadina Line|Line 1.*';L2='Bloor-Danforth Line|Line 2 Bloor-Danforth';OL='Ontario Line';KS='Weston Subdivision|Union Station Rail Corridor|Metrolinx.*Subdivision|.*[Ss]pur|.*Pearson.*'
E5='Line 5 Eglinton|Eglinton Line|Eglinton-Crosstown LRT|Eglinton LRT West Extension|Eglinton Crosstown West Extension'
L4='Line 4 Sheppard';L6='Line 6 Finch West'
J='Jane Street'
TW='Mississauga Transitway'
# each route: list alternating station, street-regex, station ...  "," chains stations on the same regex
R=[
('1',[ (J,"Major Mackenzie,Canada's Wonderland,Vaughan Mills,Vaughan Metropolitan Centre"),(L1,'Highway 407,Pioneer Village,York University,Finch West,Downsview Park,Sheppard West,Wilson,Yorkdale,Flemington,Glencairn,Cedarvale,St Clair West,Dupont,Spadina,St George,Museum,Queen\'s Park,St Patrick,Osgoode,St Andrew,Union,King,Queen,TMU,College,Wellesley,Bloor,Rosedale,Summerhill,St Clair,Davisville,Eglinton,Lawrence,York Mills,Sheppard Yonge,North York Centre,Finch'),('Yonge Street','Cummer,Steeles,Royal Orchard,Langstaff'),(D,'Richmond Hill Centre'),('Yonge Street|High Tech Road|Bantry.*','Hillcrest'),('Yonge Street|Major Mac[Kk]enzie Drive East','Richmond Hill GO')]),
('2',[('x','Sherway Gardens'),('The West Mall|The East Mall|North Queen Street|Queensway','Cloverdale'),('Dundas Street West','Kipling'),(L2,'Islington,Royal York,Old Mill,Jane,Runnymede,High Park,Keele,Dundas West,Lansdowne,Dufferin,Ossington,Christie,Bathurst,Spadina,St George,Bay,Bloor,Sherbourne,Castle Frank,Broadview,Chester,Pape,Donlands,Greenwood,Coxwell,Woodbine,Main Street,Victoria Park,Warden,Kennedy'),('Scarborough Subway Extension|'+EG+'|Danforth Road|McCowan Road','Lawrence East'),('McCowan Road','Scarborough Town Centre,Sheppard-McCowan')]),
('3',[('x','Downsview Park'),(D,'Downsview South'),('Keele Street','North Park,Del Ray'),('Newmarket Subdivision','Caledonia'),(D,'Rogers'),(D,'Corso Italia'),('Dufferin Street','Wallace Emerson,Dufferin,Dufferin Grove,Little Portugal'),('Dufferin Street','Liberty Village'),('VIA3','Exhibition'),(OL,'King West,Chinatown,Osgoode,Queen,Moss Park,Distillery District,East Harbour,Leslieville,Gerrard,Pape,Cosburn,Thorncliffe Park'),('Overlea Boulevard|Don Mills Road','Flemingdon Park,Don Valley'),('Don Mills Road','Don Mills (Lawrence),Graydon Hall,Don Mills')]),
('4',[('x','Jane Heights'),(SH,'Arleta,Downsview South'),(D,'Downsview Park,Sheppard West'),(SH,'Faywood,Earl Bales,Sheppard Yonge'),(L4+'|'+SH,"Bayview,Bessarion,Leslie,Don Mills,Consumers,Sullivan,O'Shanter,Agincourt,Brimley,Sheppard-McCowan,Markham North,Neilson,Sheppard-Morningside")]),
('5',[('x','Mississauga City Centre / Square One'),(TW+'|Rathburn Road West|Station Gate Road','Central Parkway'),(TW,'Dixie,Centennial Park,Renforth'),(EG+'|'+E5,"Martin Grove,Princess,Richview,Hilltop,Scarlett,Roselands"),(E5+'|'+EG,"Mount Dennis,Keelesdale,Caledonia,Fairbank,Oakwood,Cedarvale,Forest Hill,Chaplin,Avenue,Eglinton,Mount Pleasant,Leaside,Laird,Sunnybrook Park,Don Valley,Aga Khan Park & Museum,Wynford,Sloane,O'Connor,Pharmacy,Golden Mile,Birchmount,Kennedy")]),
('5',[('x','Renforth'),('VIA5','Pearson Airport')]),
('6',[('x','Pearson Airport'),('Airport Road|Dixon Road|Terminal 1.*','Dixon'),('Highway 27( [NS])?','Woodbine GO,Rexdale'),('Highway 27( [NS])?|Humber College Boulevard|'+L6,'Humber College'),(L6+'|'+FI,'Westmore,Smithfield,Albion,Mount Olive,Rowntree Mills,Pearldale,Milvan Rumike,Emery,Norfinch Oakdale,Jane & Finch,Tobermory,Sentinel,Finch West')]),
('7',[('x','Kennedy'),(EG,'Danforth,Eglinton GO,Markham,Kingston'),('Kingston Road','Guildwood,Galloway,Kingston-Lawrence,Morningside'),('Morningside Avenue|Ellesmere Road','UTSC'),('Morningside Avenue|Military Trail','Sheppard-Morningside')]),
('8',[('x','Jane-Dundas'),('Dundas Street West','St Johns,Junction,Dundas West,Roncesvalles,College West,Dufferin Grove,Dovercourt,Trinity Bellwoods,Alexandra Park,Kensington'),(D,"Queen's Park"),('College Street|Carlton Street','College,Jarvis,Parliament'),('Carlton Street|Parliament Street|Gerrard Street East','Riverdale,Gerrard,Greenwood Park,Eastwood,Bowmore,Norwood'),('Gerrard Street East|Main Street','Main Street')]),
('9',[('x','Jane-Dundas'),(J+'|'+SC,'Runnymede North'),(SC,'Gunns,Stockyards,Old Weston,Carleton,Earlscourt,Corso Italia,Alberta,Wychwood,St Clair West,Russell Hill,Deer Park,St Clair')]),
('10',[('x','Highway 407'),(J,'Steeles West,Shoreham,Jane & Finch,Jane Heights,Sheridan,Black Creek,Brookhaven,Cobalt'),('Weston Road|'+EG,'Mount Dennis'),(D,'Smythe Park'),(J,'Jane-Dundas,Annette,Jane'),('Bloor Street West|Windermere Avenue','Swansea'),('Windermere Avenue','Windermere')]),
('11',[('x','Long Branch'),('Lake Shore Boulevard West|Long Branch Avenue','Lakeshore South,Mimico,Park Lawn'),('Lake Shore Boulevard West','Humber Loop'),('The Queensway','Windermere,Parkdale'),('The Queensway|Queen Street West','Queensway'),('King Street West','Jameson'),('VIA11','Exhibition'),('Manitoba Drive|Fleet Street','Fort York'),('Bathurst Street|Queens Quay West','Billy Bishop Airport'),('Queens Quay (West|East)','Queens Quay,CN Tower,Harbourfront,Lower Jarvis,Cherry'),(D,'Villiers'),(D,'East Harbour'),(D,'Pinewood'),('Commissioners Street','Tommy Thompson Park'),('Leslie Street|Lake Shore Boulevard East','Woodbine Park'),('Lake Shore Boulevard East|Queen Street East|Woodbine Avenue','Beaches'),('Queen Street East','Neville Park'),('Queen Street East|Victoria Park Avenue|Kingston Road','Bingham')]),
('11',[('x','Harbourfront'),('Bay Street','Union')]),
('12',[('x','Spadina'),('Spadina Avenue|Lower Spadina Avenue|Spadina Crescent','Harbord,Knox,Kensington,Chinatown,Fashion District,Blue Jays Way,Queens Quay'),('Queens Quay (West|East)','CN Tower,Harbourfront'),('Bay Street','Union')]),
('UPX',[('x','Pearson Airport'),(KS,'Woodbine GO'),('VIAU','Weston'),(KS,'Mount Dennis,Stockyards,Dundas West,Liberty Village UP,Union')]),
]
VIA5=[(43.6700,-79.5985),(43.6765,-79.6085)]
LOW=P(-79.42590,43.63520)
OV={('UPX','Dundas West'):P(-79.4506,43.6581)}
# graph
names=[];segs=[]
allrx=[re.compile('^(?:'+r+')$') for _,q in R for r,_ in q if r not in(D,'x','VIA5','VIAU','VIA3','VIA11')]
def add(d,keep):
    for (n,k),v in d.items():
        if keep(n,k): 
            for g in v: segs.append((n,list(g.coords)))
rail=re.compile('^(?:'+'|'.join([L1,L2,OL,KS,E5,L4,L6,'Newmarket Subdivision','Scarborough Subway Extension'])+')$')
road=lambda n,k:any(r.match(n) for r in allrx)
cityb=c['city'].buffer(-60)
add(t,lambda n,k:k not in('Laneway','Trail') and road(n,k))
add(o,lambda n,k:k=='unknown' and rail.match(n))
from shapely.prepared import prep
cp=prep(c['city'].buffer(-150))
for (n,k),v in o.items():
    if k not in('unknown','footway','path','proposed','cycleway','steps') and road(n,k):
        for g in v:
            if not cp.contains(g): segs.append((n,list(g.coords)))
V=[];idx={};adj=collections.defaultdict(list)
def node(p):
    k=(round(p[0],1),round(p[1],1))
    if k not in idx: idx[k]=len(V);V.append(k)
    return idx[k]
for n,cs in segs:
    # densify
    pts=[cs[0]]
    for a,b in zip(cs,cs[1:]):
        m=max(1,int(math.dist(a,b)//60));pts+=[(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m) for i in range(1,m+1)]
    q=[node(p) for p in pts]
    for a,b in zip(q,q[1:]):
        if a!=b:d=math.dist(V[a],V[b]);adj[a].append((b,d,n));adj[b].append((a,d,n))
Va=np.array(V);T=cKDTree(Va)
for a,b in T.query_pairs(45):
    d=math.dist(V[a],V[b])
    if d>25 and len(adj[a])>1 and len(adj[b])>1: continue
    adj[a].append((b,d,None));adj[b].append((a,d,None))
tw=[i for i in adj if any(n==TW for _,_,n in adj[i])]
for i in tw:
    if len({v for v,_,_ in adj[i]})<2:
        for j in sorted(tw,key=lambda j:math.dist(V[i],V[j]))[:14]:
            d=math.dist(V[i],V[j])
            if 45<d<700: adj[i].append((j,d,None));adj[j].append((i,d,None))
print(len(V))
def path(A,B,rx):
    r=re.compile('^(?:'+rx+')$');cost={}
    good=lambda n:n is not None and r.match(n)
    ok=np.array([any(good(n) for _,_,n in adj[i]) for i in range(len(V))]) if rx not in OKC else OKC[rx];OKC[rx]=ok
    I=np.where(ok)[0];Q=TC.setdefault(rx,cKDTree(Va[I]))
    da,ia=Q.query(A,k=12);db,ib=Q.query(B,k=12)
    tgt={int(I[i]):d for d,i in zip(db,ib) if d<np.inf}
    dist={};pq=[];pre={}
    for d,i in zip(da,ia):
        if d<np.inf: heapq.heappush(pq,(d*3,int(I[i]),-1))
    best=(1e18,None)
    while pq:
        d,u,p=heapq.heappop(pq)
        if u in dist: continue
        dist[u]=d;pre[u]=p
        if d>best[0]:break
        if u in tgt and d+tgt[u]*3<best[0]:best=(d+tgt[u]*3,u)
        for v,w,n in adj[u]:
            if v not in dist: heapq.heappush(pq,(d+w*(1 if good(n) else 3 if n is None else 9),v,u))
    if best[1] is None: return None
    u=best[1];out=[]
    while u!=-1: out.append(V[u]);u=pre[u]
    return out[::-1]
OKC={};TC={}
KEEP={('UPX','Woodbine GO'),('10','Weston'),('8','Dovercourt'),('11','Exhibition'),('7','UTSC'),('8','Bowmore'),('8','Eastwood')}
cross=collections.defaultdict(set)
for ln,q in R:
    for r,ss in q:
        for s in ss.split(','): cross[s].add(ln)
def rounded(pts,cut=110,keep=()):
    out=[pts[0]]
    for i in range(1,len(pts)-1):
        a,b,d=pts[i-1],pts[i],pts[i+1]
        if b in keep: out.append(b);continue
        la,lb=math.dist(a,b),math.dist(b,d)
        if min(la,lb)<1:continue
        ka,kb=min(cut,la/2)/la,min(cut,lb/2)/lb
        p=(b[0]+(a[0]-b[0])*ka,b[1]+(a[1]-b[1])*ka);r=(b[0]+(d[0]-b[0])*kb,b[1]+(d[1]-b[1])*kb)
        for t_ in (0,.2,.4,.6,.8,1):
            u=1-t_;out.append((u*u*p[0]+2*u*t_*b[0]+t_*t_*r[0],u*u*p[1]+2*u*t_*b[1]+t_*t_*r[1]))
    return out+[pts[-1]]
res=[];moved=[];SN={};NOSNAP={'Vaughan Metropolitan Centre','Sherway Gardens','Kipling','Richmond Hill GO','UTSC','Humber Loop'}
# snap single-line stations to street/rail first
for ln,q in R:
    seq=[];prev=None;pts=[];keep=set()
    for rx,ss in q:
        for s in ss.split(','):
            xy=OV.get((ln,s),ST[s]['xy'])
            if rx not in(D,'x','VIA5','VIAU','VIA3','VIA11') and len(cross[s])==1 and (isinstance(ST[s]['loc'][0],float) or rx==TW) and s not in NOSNAP:
                rr=re.compile('^(?:'+rx+')$');I=SN.setdefault(rx,[i for i in range(len(V)) if any(n and rr.match(n) for _,_,n in adj[i])])
                if I:
                    d,i=cKDTree(Va[I]).query(xy)
                    if 8<d<230: moved.append((s,round(d)));xy=V[I[i]];ST[s]['xy']=xy
            if prev is not None:
                if rx==D: mid=[]
                elif rx=='VIA5': mid=[P(b,a) for a,b in VIA5]
                elif rx=='VIA3': mid=[LOW]
                elif rx=='VIA11': mid=[m for m in list(LineString(path(prev,ST['Liberty Village']['xy'],'King Street West')).simplify(9).coords) if math.dist(m,prev)>55 and math.dist(m,ST['Liberty Village']['xy'])>55]+[ST['Liberty Village']['xy'],LOW];keep.add(ST['Liberty Village']['xy'])
                elif rx=='VIAU': mid=[P(b,a) for a,b in [(43.7063,-79.5628),(43.7040,-79.5270)]]
                else:
                    mid=path(prev,xy,rx)
                    if not mid: print('NOPATH',ln,s);mid=[]
                    L=LineString([prev]+mid+[xy]).length;dd=math.dist(prev,xy)
                    if L>1.34*dd and (ln,s) not in KEEP: print('direct',ln,seq[-1],s,'%.2f'%(L/dd)); mid=[]
                    elif max(math.dist(prev,mid[0]) if mid else 0,math.dist(xy,mid[-1]) if mid else 0)>90: print('detour',ln,seq[-1],'->',s,'%.2f'%(L/dd),'ends %.0f %.0f'%(math.dist(prev,mid[0]),math.dist(xy,mid[-1])))
                    if len(mid)>1: mid=list(LineString(mid).simplify(9).coords)
                    # drop vertices hugging stations
                    mid=[m for m in mid if math.dist(m,prev)>55 and math.dist(m,xy)>55]
                pts+=mid
            pts.append(xy);keep.add(xy) if len(cross[s])>1 or 1 else 0
            seq.append(s);prev=xy
    # gentle: single line stations that sit off-line get pulled onto neighbours' line
    res.append(dict(line=ln,stations=seq,pts=rounded(pts,110,keep)))
pickle.dump((res,ST,OV,dict(cross)),open('cache/routes.pkl','wb'))
print({r['line']+str(i):(len(r['stations']),round(LineString(r['pts']).length/1000,1)) for i,r in enumerate(res)})
print('unused',[s for s in ST if s not in cross],len(cross))
