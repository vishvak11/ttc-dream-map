import pickle,re,json,math,collections
from shapely.geometry import *;from shapely.prepared import prep
import numpy as np;from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
from projection import P,INV
t,o,pl,c=pickle.load(open('cache/raw.pkl','rb'))
W=box(-24300,-15200,24300,22600)
segs=[]
for (n,k),v in t.items():
    if k in('Major Arterial','Minor Arterial','Collector','Local','Trail','Access Road','Other','Pending'):
        for g in v: segs.append(list(g.coords))
inn=prep(c['city'].buffer(-40));pw=prep(W)
OK={'primary','secondary','tertiary','residential','unclassified','living_street','service','footway','path','cycleway','pedestrian','track','primary_link','secondary_link','tertiary_link','steps'}
for (n,k),v in o.items():
    if k in OK:
        inside_ok=k in('footway','path','pedestrian','cycleway','steps')
        for g in v:
            if pw.intersects(g) and not inn.contains(g): segs.append(list(g.coords))
            elif inside_ok and inn.contains(g): segs.append(list(g.coords))
isl=prep(box(*P(-79.405,43.605),*P(-79.348,43.6335)))
segs=[g for g in segs if not isl.intersects(LineString(g))]
# merge vertices within 2 m
A=np.array([p for s in segs for p in s]);T=cKDTree(A);pr=T.query_pairs(2.0,output_type='ndarray')
N=len(A);_,lab=connected_components(coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(N,N)),directed=False)
M=lab.max()+1;cnt=np.bincount(lab);X=np.stack([np.bincount(lab,A[:,i])/cnt for i in(0,1)],1)
adj=collections.defaultdict(dict)
def link(a,b):
    if a!=b:d=float(math.dist(X[a],X[b]));adj[a][b]=d;adj[b][a]=d
i=0
for s in segs:
    for j in range(len(s)-1):link(int(lab[i+j]),int(lab[i+j+1]))
    i+=len(s)
# dead ends reach the nearest unlinked vertex within 22 m; then join components within 45 m
KT=cKDTree(X);dead=[a for a in list(adj) if len(adj[a])==1]
for a in dead:
    for b in KT.query_ball_point(X[a],22):
        if b!=a and b in adj and b not in adj[a] and not any(b in adj[z] for z in adj[a]):link(a,b)
def comps():
    r,cc=[],[]
    for a in adj:
        for b in adj[a]:r.append(a);cc.append(b)
    return connected_components(coo_matrix((np.ones(len(r)),(r,cc)),shape=(M,M)),directed=False)[1]
L=comps();big=np.bincount(L).argmax()
main=np.where(L==big)[0];KM=cKDTree(X[main]);best={}
for a in adj:
    if L[a]!=big:
        d,j=KM.query(X[a])
        if d<45 and (L[a] not in best or d<best[L[a]][0]):best[L[a]]=(d,a,int(main[j]))
for d,a,b in best.values():link(a,b)
L=comps();big=np.bincount(L).argmax();keep={a for a in adj if L[a]==big};print('nodes',len(keep),'of',len(adj))
hub=[a for a in keep if len(adj[a])!=2];hs=set(hub);E=[];seen=set()
for a in hub:
    for b in adj[a]:
        if (a,b) in seen:continue
        path=[a,b];d=adj[a][b]
        while path[-1] not in hs:
            u=path[-1];n=next(z for z in adj[u] if z!=path[-2]);d+=adj[u][n];path.append(n)
        seen.add((a,b));seen.add((path[-1],path[-2]))
        if path[-1]==a and d<60:continue
        E.append((a,path[-1],d,path))
# parallel edges: keep; trim dead stubs < 25 m
deg=collections.Counter(x for e in E for x in e[:2]);E=[e for e in E if not(e[2]<25 and min(deg[e[0]],deg[e[1]])==1)]
ids={}
for a,b,_,_ in E:
    for z in(a,b):ids.setdefault(z,len(ids))
q=lambda p:[round(v*1e5) for v in INV(*p)]
rows=[]
for a,b,d,p in E:
    g=list(LineString([X[z] for z in p]).simplify(6).coords);qs=[q(z) for z in g];f=[*qs[0]]
    for u,v in zip(qs,qs[1:]):f+=[v[0]-u[0],v[1]-u[1]]
    rows.append([ids[a],ids[b],round(d),*f])
open('../docs/walk.json','w').write('[\n'+',\n'.join(json.dumps(r,separators=(',',':')) for r in rows)+'\n]')
print('hubs',len(ids),'edges',len(rows))
