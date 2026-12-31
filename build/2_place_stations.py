import pickle,re,math,json
from shapely.geometry import *;from shapely.ops import unary_union,nearest_points
from stations import ST
from projection import P,INV
t,o,pl,c=pickle.load(open('cache/raw.pkl','rb'))
def street(rx):
    if rx=='RAIL':
        u=unary_union([g for (n,k),v in o.items() if k=='unknown' and re.search('Weston Subdivision',n) for g in v]);return u,u
    r=re.compile('^(?:'+rx+')$');L=[g for (n,k),v in t.items() if r.match(n) for g in v]
    L2=[g for (n,k),v in o.items() if k not in('unknown','footway','path','proposed') and r.match(n) for g in v]
    return unary_union(L or L2) if (L or L2) else None, unary_union(L2) if L2 else None
for i,s in ST.items():
    l=s['loc']
    if isinstance(l[0],float): s['xy']=P(l[1],l[0]);continue
    A,B=street(l[0]),street(l[1]);best=None
    for a in A:
        for b in B:
            if a is None or b is None: continue
            d=a.distance(b)
            if best is None or d<best[0]-5:
                g=a.buffer(12).intersection(b.buffer(12)) if d<20 else nearest_points(a,b)[0]
                best=(d,g)
    if not best: print('MISSING',i,l);continue
    d,g=best;q=[h.centroid for h in getattr(g,'geoms',[g])]
    mp=MultiPoint(q);sp=max(mp.centroid.distance(x) for x in q)
    if d>30 or sp>60: print('CHECK',i,l,'gap %.0f spread %.0f'%(d,sp),[tuple(round(v,4) for v in INV(x.x,x.y)) for x in q][:6])
    s['xy']=(mp.centroid.x,mp.centroid.y)
pickle.dump(ST,open('cache/st.pkl','wb'))
# offset of typed stations vs OSM rail
R=re.compile(r'^(Line [1-6] (?!.*(station|construct|site|Carhouse|bus))|Line 1|Yonge-Univ|Bloor-Danforth Line|Ontario Line$|Eglinton (Line|LRT West)|Hurontario)')
rail=unary_union([g for (n,k),v in o.items() if k=='unknown' and R.search(n) for g in v])
sub=unary_union([g for (n,k),v in o.items() if k=='unknown' and re.search('Weston Sub|Union Station Rail',n) for g in v])
for i,s in ST.items():
    if isinstance(s['loc'][0],float):
        p=Point(s['xy']);d=rail.distance(p),sub.distance(p)
        if min(d)>60: print('off',i,'%.0f %.0f'%d)
