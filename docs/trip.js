// Trip engine: walking on the real street network + rides on the dream network.
// makePlanner(edges, stations, routes) -> { plan(a, b) } where a and b are [lng, lat].
self.TRIP = {
  walk: 5000 / 60,                            // metres per minute (5 km/h)
  modes: {                                    // cruise m/s, seconds lost per stop, average wait in minutes
    metro:   { v: 15,  stop: 45, wait: 2 },   // train every 4 min; v is the grade-separated speed
    surface: { v: 15,  stop: 45, wait: 3 },   // every 6 min
    up:      { v: 22,  stop: 70, wait: 7.5 }  // every 15 min
  },
  mode: l => l === 'UPX' ? 'up' : ['6', '7', '9', '11', '12'].includes(l) ? 'surface' : 'metro',
  street: 9.5,                                // cruise m/s wherever a line runs at street level
  change: 0,                                  // extra minutes to walk between platforms (none; only the wait counts)
  exit: 1                                     // minutes from street to platform, or back
};
// Street-level stretches, as [from, to] in stops along each route; .35 = 35% of the way to the next stop.
// Adds r.cuts (start and end points) and r.hollow (street-level geometry of each leg) to every route.
self.markStreetLevel = function (ROUTES, S) {
  const m = (a, b) => Math.hypot((a[0] - b[0]) * .7230, a[1] - b[1]);
  for (const r of ROUTES) {
    const at = n => r.ids.findIndex(i => S[i].n === n), end = r.ids.length - 1;
    const surf = ['7', '9', '11', '12'].includes(r.line) ? [[0, end]] : r.line === '6' ? [[at('Westmore'), end]]
      : r.line === '5' && at('Laird') > 0 ? [[at('Laird') + .35, at('Sunnybrook Park') + .55], [at('Aga Khan Park & Museum'), end]] : [];
    const point = x => {
      const k = Math.min(Math.floor(x), end - 1), i = r.ix[k], j = r.ix[k + 1]; let L = 0; for (let n = i; n < j; n++) L += m(r.c[n], r.c[n + 1]); let d = L * (x - k);
      for (let n = i; n < j; n++) { const l = m(r.c[n], r.c[n + 1]); if (d <= l || n === j - 1) { const t = l ? Math.min(1, d / l) : 0, u = r.c[n], v = r.c[n + 1]; return { i: n + t, p: [u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t] }; } d -= l; }
    };
    r.cuts = surf.map(([a, b]) => [point(a), point(b)]);
    r.hollow = r.ids.slice(1).map((_, k) => surf.map(([a, b]) => [Math.max(a, k), Math.min(b, k + 1)]).filter(([a, b]) => b > a).map(([a, b]) => {
      const u = a === k ? { i: r.ix[k], p: r.c[r.ix[k]] } : point(a), v = b === k + 1 ? { i: r.ix[k + 1], p: r.c[r.ix[k + 1]] } : point(b);
      return [u.p, ...r.c.filter((_, n) => n > u.i && n < v.i), v.p];
    }));
  }
};
self.makePlanner = function (E, S, ROUTES, LINKS = []) {
  const T = self.TRIP, KX = 111320 * Math.cos(43.7 * Math.PI / 180), KY = 111130;
  const XY = p => [(p[0] + 79.4) * KX, (p[1] - 43.7) * KY], LL = p => [p[0] / KX - 79.4, p[1] / KY + 43.7];
  // ---- street graph in compact arrays
  let N = 0; for (const e of E) N = Math.max(N, e[0] + 1, e[1] + 1);
  const M = E.length, head = new Int32Array(N + 1), to = new Int32Array(2 * M), via = new Int32Array(2 * M);
  for (const e of E) { head[e[0] + 1]++; head[e[1] + 1]++; }
  for (let i = 0; i < N; i++) head[i + 1] += head[i];
  const at = head.slice();
  E.forEach((e, i) => { to[at[e[0]]] = e[1]; via[at[e[0]]++] = i; to[at[e[1]]] = e[0]; via[at[e[1]]++] = i; });
  const geo = i => { const e = E[i]; let x = e[3], y = e[4]; const o = [XY([x / 1e5, y / 1e5])]; for (let k = 5; k < e.length; k += 2) { x += e[k]; y += e[k + 1]; o.push(XY([x / 1e5, y / 1e5])); } return o; };
  const CELL = 200, grid = new Map(), key = (a, b) => a * 100003 + b;
  for (let i = 0; i < M; i++) {
    const g = geo(i), seen = new Set();
    for (let k = 1; k < g.length; k++) {
      const [ax, ay] = g[k - 1], [bx, by] = g[k], n = Math.ceil(Math.hypot(bx - ax, by - ay) / 90) || 1;
      for (let s = 0; s <= n; s++) { const c = key(Math.floor((ax + (bx - ax) * s / n) / CELL), Math.floor((ay + (by - ay) * s / n) / CELL)); if (!seen.has(c)) { seen.add(c); (grid.get(c) || grid.set(c, []).get(c)).push(i); } }
    }
  }
  // nearest point on any street
  function snap(ll) {
    const p = XY(ll), cx = Math.floor(p[0] / CELL), cy = Math.floor(p[1] / CELL); let best = null;
    for (let r = 0; r < 12; r++) {
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
        if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue;
        for (const id of grid.get(key(cx + i, cy + j)) || []) {
          const g = geo(id); let run = 0;
          for (let k = 1; k < g.length; k++) {
            const a = g[k - 1], b = g[k], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1e-9;
            const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L / L)), q = [a[0] + dx * t, a[1] + dy * t], d = Math.hypot(p[0] - q[0], p[1] - q[1]);
            if (!best || d < best.d) best = { d, id, q, k, run: run + L * t };
            run += L;
          }
        }
      }
      if (best && best.d < r * CELL) break;
    }
    if (!best) return null;
    const g = geo(best.id); let L = 0; for (let k = 1; k < g.length; k++) L += Math.hypot(g[k][0] - g[k - 1][0], g[k][1] - g[k - 1][1]);
    const f = L ? E[best.id][2] / L : 1;
    return { off: best.d, id: best.id, q: best.q, run: best.run * f, da: best.run * f, db: (L - best.run) * f, toA: [best.q, ...g.slice(0, best.k).reverse()], toB: [best.q, ...g.slice(best.k)] };
  }
  // shortest walk from one point to every street corner
  function flood(s) {
    const D = new Float64Array(N).fill(Infinity), prev = new Int32Array(N).fill(-1), hk = [], hv = [];
    const push = (k, v) => { let i = hk.length; hk.push(k); hv.push(v); while (i) { const p = (i - 1) >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hv[i] = hv[p]; i = p; } hk[i] = k; hv[i] = v; };
    const pop = () => { const v = hv[0], k = hk[0], lk = hk.pop(), lv = hv.pop(), n = hk.length; if (n) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && hk[c + 1] < hk[c]) c++; if (hk[c] >= lk) break; hk[i] = hk[c]; hv[i] = hv[c]; i = c; } hk[i] = lk; hv[i] = lv; } return [k, v]; };
    const e = E[s.id]; D[e[0]] = s.da; push(s.da, e[0]);
    if (s.db < D[e[1]]) { D[e[1]] = s.db; push(s.db, e[1]); }
    while (hk.length) { const [k, u] = pop(); if (k > D[u]) continue; for (let i = head[u]; i < head[u + 1]; i++) { const v = to[i], d = k + E[via[i]][2]; if (d < D[v]) { D[v] = d; prev[v] = via[i]; push(d, v); } } }
    return { s, D, prev };
  }
  const reach = (F, t) => { const e = E[t.id]; let d = Math.min(F.D[e[0]] + t.da, F.D[e[1]] + t.db); if (F.s.id === t.id) d = Math.min(d, Math.abs(F.s.run - t.run)); return d + F.s.off + t.off; };
  function trace(F, t) {
    const e = E[t.id], a = F.D[e[0]] + t.da, b = F.D[e[1]] + t.db;
    if (F.s.id === t.id && Math.abs(F.s.run - t.run) <= Math.min(a, b)) return [F.s.q, t.q].map(LL);
    const viaA = a <= b; let u = viaA ? e[0] : e[1], out = (viaA ? t.toA : t.toB).slice();
    while (F.prev[u] >= 0) { const id = F.prev[u], g = geo(id), x = E[id]; if (x[0] === u) { out.push(...g); u = x[1]; } else { out.push(...g.reverse()); u = x[0]; } }
    const first = E[F.s.id];
    out.push(...((first[0] === u && (first[1] !== u || F.s.da <= F.s.db)) ? F.s.toA : F.s.toB).slice().reverse());
    return out.reverse().map(LL);
  }
  const ST = S.map(s => snap(s.p));
  // ---- train patterns: branches run through onto the main line
  const P = [], len = c => { let d = 0; for (let i = 1; i < c.length; i++) { const a = XY(c[i - 1]), b = XY(c[i]); d += Math.hypot(a[0] - b[0], a[1] - b[1]); } return d; };
  const legs = r => r.ids.slice(1).map((_, i) => { const c = r.c.slice(r.ix[i], r.ix[i + 1] + 1); const h = r.hollow[i]; return { c, h, d: len(c), s: h.reduce((x, y) => x + len(y), 0) }; });
  const rev = p => ({ line: p.line, ids: p.ids.slice().reverse(), legs: p.legs.slice().reverse().map(l => ({ ...l, c: l.c.slice().reverse() })) });
  const add = p => { P.push(p, rev(p)); }, base = ROUTES.map(r => ({ line: r.line, ids: r.ids, legs: legs(r) }));
  const cut = (p, i, j) => ({ line: p.line, ids: p.ids.slice(i, j + 1), legs: p.legs.slice(i, j) }), join = (a, b) => ({ line: a.line, ids: a.ids.concat(b.ids.slice(1)), legs: a.legs.concat(b.legs) });
  for (const line of new Set(ROUTES.map(r => r.line))) {
    const [m, ...br] = base.filter(p => p.line === line); add(m);
    for (const b of br) { const k = m.ids.indexOf(b.ids[0]); add(join(rev(b), cut(m, k, m.ids.length - 1))); if (line === '11') add(join(cut(m, 0, k), b)); }
  }
  for (const p of P) { const m = T.modes[T.mode(p.line)]; p.t = p.legs.map(l => ((l.d - l.s) / m.v + l.s / T.street + m.stop) / 60); p.w = m.wait; }

  // on-street transfers between two nearby stations
  const FEET = LINKS.flatMap(([a, b]) => [[a, b], [b, a]]).map(([a, b]) => { const F = flood(ST[a]), m = reach(F, ST[b]); return { a, b, m, w: m / T.walk, path: () => trace(F, ST[b]) }; });

  function search(acc, egr, ban) {
    const K = 4, n = S.length, arr = [acc.map(w => w + T.exit)], from = [null], out = [];
    for (let k = 1; k <= K; k++) {
      const A = arr[k - 1].slice().fill(Infinity), B = new Array(n), prevA = arr[k - 1];
      for (const p of P) {
        if (ban.has(p.line)) continue;
        let on = Infinity, bi = -1;
        for (let i = 0; i < p.ids.length; i++) {
          const s = p.ids[i]; if (i) on += p.t[i - 1];
          if (on < A[s] - 1e-6) { A[s] = on; B[s] = { p, bi, i }; }
          const last = k > 1 && from[k - 1][s];
          if (last && last.p.line === p.line) continue;
          const g = prevA[s] + p.w + (k > 1 ? T.change : 0);
          if (g < on) { on = g; bi = i; }
        }
      }
      const R = A.slice();
      for (const f of FEET) if (B[f.a] && R[f.a] + f.w < A[f.b]) { A[f.b] = R[f.a] + f.w; B[f.b] = { foot: f, p: B[f.a].p, ride: B[f.a] }; }
      arr.push(A); from.push(B);
      let best = Infinity, at = -1; for (let s = 0; s < n; s++) if (A[s] + egr[s] < best) { best = A[s] + egr[s]; at = s; }
      if (at < 0) continue;
      const rides = []; let s = at, ok = true;
      for (let j = k; j >= 1; j--) { let b = from[j][s]; if (!b) { ok = false; break; } const foot = b.foot; if (foot) { b = b.ride; s = foot.a; } rides.unshift({ foot,  line: b.p.line, p: b.p, a: b.bi, b: b.i, from: b.p.ids[b.bi], to: s, stops: b.i - b.bi, wait: b.p.w, ride: b.p.t.slice(b.bi, b.i).reduce((x, y) => x + y, 0), end: b.p.ids[b.p.ids.length - 1] }); s = b.p.ids[b.bi]; }
      if (ok) out.push({ rides, first: s, last: at, time: best + T.exit });
    }
    return out;
  }
  function plan(a, b) {
    const sa = snap(a), sb = snap(b);
    if (!sa || !sb || sa.off > 600 || sb.off > 600) return { error: !sa || sa.off > 600 ? 'a' : 'b' };
    const FA = flood(sa), FB = flood(sb), dw = reach(FA, sb), W = d => d / T.walk;
    const cap = f => { const d = ST.map(t => W(reach(f, t))), lim = Math.max(30, d.slice().sort((x, y) => x - y)[2]); return d.map(x => x <= lim ? x : Infinity); };
    const acc = cap(FA), egr = cap(FB), pool = [], tried = new Set();
    const run = ban => { const id = [...ban].sort().join(); if (tried.has(id)) return []; tried.add(id); const r = search(acc, egr, ban); pool.push(...r); return r; };
    const first = run(new Set()).sort((x, y) => x.time - y.time)[0];
    if (first) for (const r of first.rides) { const n = run(new Set([r.line])).sort((x, y) => x.time - y.time)[0]; if (n) for (const q of n.rides) run(new Set([r.line, q.line])); }
    const walk = { walk: true, time: W(dw), metres: dw, steps: [{ k: 'walk', m: dw, t: W(dw), path: () => trace(FA, sb) }] };
    pool.sort((x, y) => x.time - y.time || x.rides.length - y.rides.length);
    const got = new Set(), keep = [];
    for (const o of pool) {
      const id = o.rides.map(r => r.line).join('>');
      if (got.has(id)) continue; got.add(id);
      if (keep.length && o.time > Math.max(keep[0].time * 1.6, keep[0].time + 12)) break;
      if (o.time > walk.time + 3) break;
      // skip trips that leave a line and come back to it, or add a change for no real gain
      const mine = o.rides.map(r => r.line);
      if (new Set(mine).size < mine.length && pool.some(q => q.rides.length < mine.length && q.time <= o.time + 3)) continue;
      if (pool.some(q => q.rides.length < mine.length && q.time <= o.time + 0.5 && q.rides.every(r => mine.includes(r.line)))) continue;
      // skip detours that only add a line to a quicker trip
      if (keep.some(q => { const L = o.rides.map(r => r.line); return q.rides.length < L.length && q.rides.every(r => L.includes(r.line)); })) continue;
      if (o.rides.at(-1).foot) continue;
      let extra = 0; const ma = reach(FA, ST[o.first]), mb = reach(FB, ST[o.last]), steps = [{ k: 'walk', m: ma, t: W(ma) + T.exit, to: o.first, path: () => trace(FA, ST[o.first]) }];
      o.rides.forEach((r, i) => { const f = i && o.rides[i - 1].foot; if (f) { steps.push({ k: 'walk', m: f.m, t: f.w + T.change, from: f.a, to: f.b, path: f.path }); extra += f.m; } else if (i) steps.push({ k: 'change', at: r.from, t: T.change }); steps.push({ k: 'ride', ...r, path: () => r.p.legs.slice(r.a, r.b).flatMap(l => l.c) }); });
      steps.push({ k: 'walk', m: mb, t: W(mb) + T.exit, from: o.last, path: () => trace(FB, ST[o.last]).reverse() });
      keep.push({ ...o, steps, metres: ma + mb + extra });
      if (keep.length === 4) break;
    }
    return { options: keep.concat(walk).sort((x, y) => x.time - y.time) };
  }
  return { plan, patterns: P };
};
