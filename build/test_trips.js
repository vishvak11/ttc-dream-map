global.self=global;const fs=require('fs');require('../docs/trip.js');
const R=f=>JSON.parse(fs.readFileSync(__dirname+'/../docs/'+f));
const dec=a=>{let x=a[0],y=a[1];const o=[[x/1e5,y/1e5]];for(let i=2;i<a.length;i+=2){x+=a[i];y+=a[i+1];o.push([x/1e5,y/1e5])}return o};
const t=R('transit.json'),S=t.stations.map(([n,l,x,y])=>({n,l,p:[x/1e5,y/1e5]})),RT=t.routes.map(r=>({line:r.line,ids:r.ids,ix:r.ix,c:dec(r.c)}));
markStreetLevel(RT,S);console.time('build');const W=R('walk.json');const pl=makePlanner(W,S,RT,t.links);console.timeEnd('build');
const id=n=>S.findIndex(s=>s.n===n);
const ride=(l,a,b)=>{const p=pl.patterns.find(p=>p.line===l&&p.ids.indexOf(id(a))>=0&&p.ids.indexOf(id(b))>p.ids.indexOf(id(a)));return p.t.slice(p.ids.indexOf(id(a)),p.ids.indexOf(id(b))).reduce((x,y)=>x+y,0).toFixed(1)};
console.log('Finch-Union',ride('1','Finch','Union'),'VMC-Union',ride('1','Vaughan Metropolitan Centre','Union'),'Kipling-Kennedy',ride('2','Kipling','Kennedy'),'Sheppard',ride('4','Sheppard Yonge','Leslie'),'L5',ride('5','Mount Dennis','Kennedy'),'L6',ride('6','Humber College','Finch West'),'UP',ride('UPX','Pearson Airport','Union'));
// station continuity
for(const r of RT)r.ids.forEach((s,i)=>{const a=r.c[r.ix[i]],b=S[s].p;const d=Math.hypot((a[0]-b[0])*80000,(a[1]-b[1])*111000);if(d>5)console.log('off',r.line,S[s].n,d)});
const show=(n,a,b)=>{console.time('plan');const r=pl.plan(a,b);console.timeEnd('plan');console.log('##',n,r.error||'');for(const o of r.options||[]){console.log(' ',o.time.toFixed(0)+'min',o.walk?'walk '+Math.round(o.metres)+'m':o.steps.map(s=>s.k==='walk'?`w${Math.round(s.m)}m`:s.k==='change'?'chg':`L${s.line} ${S[s.from].n}>${S[s.to].n} (${s.stops},${s.ride.toFixed(0)}m)`).join(' | '));
 let sum=0;for(const s of o.steps)sum+=s.t??s.wait+s.ride;if(Math.abs(sum-o.time)>.01)console.log('SUM MISMATCH',sum,o.time);
 let last=null;for(const s of o.steps){if(!s.path)continue;const p=s.path();if(last){const d=Math.hypot((p[0][0]-last[0])*80000,(p[0][1]-last[1])*111000);if(d>260)console.log('   gap',s.k,Math.round(d))}last=p.at(-1);if(s.k==='walk'){let L=0;for(let i=1;i<p.length;i++)L+=Math.hypot((p[i][0]-p[i-1][0])*80484,(p[i][1]-p[i-1][1])*111130);if(Math.abs(L-s.m)>s.m*.12+120)console.log('   walk geom',Math.round(L),Math.round(s.m))}}}};
show('High Park -> UTSC',[-79.4637,43.6465],[-79.187,43.784]);
show('CN Tower -> Casa Loma',[-79.3871,43.6426],[-79.4094,43.678]);
show('Square One -> Eaton Ctr',[-79.643,43.593],[-79.3807,43.6544]);
show('short',[-79.3871,43.6426],[-79.3807,43.6453]);
show('York U -> Pearson',[-79.5019,43.7735],[-79.612,43.6832]);
show('Pearson -> Kennedy',[-79.612,43.6832],[-79.2637,43.7325]);
show('Islands',[-79.378,43.6205],[-79.38,43.65]);show('Rosedale-Leslieville',[-79.38,43.68],[-79.33,43.664]);
show('same',[-79.38,43.68],[-79.38,43.68]);

show('Weston -> Little Portugal',[-79.5136,43.7003],[-79.4286,43.6422]);show('Pearson -> Exhibition',[-79.6124,43.6845],[-79.419,43.6362]);show('Jameson King -> Union',[-79.436,43.6372],[-79.3806,43.6453]);
console.log(S.length,'stations');for(const l of new Set(RT.map(r=>r.line))){const p=pl.patterns.filter(p=>p.line===l).sort((a,b)=>b.ids.length-a.ids.length)[0];const d=p.legs.reduce((s,x)=>s+x.d,0)/1000,m=p.t.reduce((a,b)=>a+b,0);console.log('SPD',l,d.toFixed(1)+'km',m.toFixed(0)+'min',(d/m*60).toFixed(1)+'km/h')}

console.log('DV-Kennedy',ride('5','Don Valley','Kennedy'),'Pearson-Humber',ride('6','Pearson Airport','Humber College'),'Finch surf',ride('6','Westmore','Finch West'));
for(const r of RT){const h=r.hollow.flat();if(h.length)console.log(r.line,'hollow km',(h.reduce((s,c)=>{let L=0;for(let i=1;i<c.length;i++)L+=Math.hypot((c[i][0]-c[i-1][0])*80484,(c[i][1]-c[i-1][1])*111130);return s+L},0)/1000).toFixed(1))}
console.log('12: Spadina-QQ',ride('12','Spadina','Queens Quay'),'Spadina-Union',ride('12','Spadina','Union'));
show('Harbord -> stadium',[-79.4036,43.6627],[-79.3906,43.6408]);show('Junction -> Blue Jays Way',S[id('Junction')].p,S[id('Blue Jays Way')].p);
