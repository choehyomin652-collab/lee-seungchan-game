// 트랙 숫자에서 길을 만들어요: 1m 마다 위치, 방향, 높이, 폭, 휘어진 정도
const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
function resample(pts, closed, step = 1) {
  const P = closed ? [...pts, pts[0]] : pts, D = [0];
  for (let i = 1; i < P.length; i++) D.push(D[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
  const len = D[D.length - 1], n = Math.round(len / step), ds = len / n, x = [], z = [];
  for (let i = 0, j = 0, m = closed ? n : n + 1; i < m; i++) {
    const s = Math.min(i * ds, len); while (j < D.length - 2 && D[j + 1] < s) j++;
    const t = (s - D[j]) / (D[j + 1] - D[j] || 1); x.push(lerp(P[j][0], P[j + 1][0], t)); z.push(lerp(P[j][1], P[j + 1][1], t));
  }
  return { len, ds, x, z };
}
function smooth(a, r, closed, times = 2) {
  const n = a.length;
  for (let q = 0; q < times; q++) { const b = a.slice(); for (let i = 0; i < n; i++) { if (!closed && (i < r || i >= n - r)) continue; let s = 0; for (let k = -r; k <= r; k++) s += b[(i + k + n) % n]; a[i] = s / (2 * r + 1); } }
  return a;
}
function finish(p, closed) { // 방향, 오른쪽 방향, 휘어짐(왼쪽 -, 오른쪽 +)
  const n = p.x.length, at = (i) => closed ? (i + n) % n : clamp(i, 0, n - 1); p.n = n; p.closed = closed; p.a = []; p.k = [];
  for (let i = 0; i < n; i++) p.a.push(Math.atan2(p.z[at(i + 1)] - p.z[at(i - 1)], p.x[at(i + 1)] - p.x[at(i - 1)]));
  for (let i = 0; i < n; i++) { let d = p.a[at(i + 3)] - p.a[at(i - 3)]; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; p.k.push(d / (6 * p.ds)); }
  p.tx = p.a.map(Math.cos); p.tz = p.a.map(Math.sin); return p;
}
export function buildTrack(D) {
  const pts = [D.start.slice()]; let cx = D.start[0], cz = D.start[1];
  for (const c of D.line) {
    const m = 60;
    for (let i = 1; i <= m; i++) { const t = i / m; if (c[0] === 'L') pts.push([lerp(cx, c[1], t), lerp(cz, c[2], t)]); else pts.push([(1 - t) ** 2 * cx + 2 * t * (1 - t) * c[1] + t * t * c[3], (1 - t) ** 2 * cz + 2 * t * (1 - t) * c[2] + t * t * c[4]]); }
    cx = c[c.length - 2]; cz = c[c.length - 1];
  }
  pts.pop();
  const main = resample(pts, true); smooth(main.x, 10, true); smooth(main.z, 10, true); { const r = resample(main.x.map((x, i) => [x, main.z[i]]), true); Object.assign(main, r); } finish(main, true);
  const N = main.n, L = main.len, H = D.height;
  const hAt = (s) => { let j = 0; while (j < H.length - 2 && H[j + 1][0] <= s) j++; const t = clamp((s - H[j][0]) / (H[j + 1][0] - H[j][0] || 1), 0, 1); return lerp(H[j][1], H[j + 1][1], t); };
  main.y = []; main.hw = []; main.zone = [];
  for (let i = 0; i < N; i++) { const s = i * main.ds; main.y.push(hAt(s)); let z = 0; while (z < D.zones.length - 1 && D.zones[z + 1].s <= s) z++; main.zone.push(z); main.hw.push(D.zones[z].w / 2); }
  { const o = main.y.slice(); for (let i = 0; i < N; i++) { const s = i * main.ds; if (D.sharp.some((q) => Math.abs(s - q) < 9)) continue; let a = 0; for (let k = -6; k <= 6; k++) a += o[(i + k + N) % N]; main.y[i] = a / 13; } }
  smooth(main.hw, 9, true);
  // 지름길
  const A = D.alley, cr = []; for (let i = 0; i < A.line.length - 1; i++) { const g = (k) => A.line[clamp(k, 0, A.line.length - 1)], [a, b, c, d] = [g(i - 1), g(i), g(i + 1), g(i + 2)]; for (let j = 0; j < 20; j++) { const t = j / 20, f = (q) => .5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t * t * t); cr.push([f(0), f(1)]); } } cr.push(A.line[A.line.length - 1]);
  const alley = finish(resample(cr, false), false); alley.hw = alley.x.map((_, i) => { const e = Math.min(i, alley.n - 1 - i) * alley.ds, t = clamp((98 - e) / 40, 0, 1); return A.w / 2 + 2.2 * t * t * (3 - 2 * t); }); // 들어가고 나오는 곳은 넓어요
  main.b = main.x.map(() => 0); alley.b = alley.x.map(() => 0); // 옆으로 1m 갈 때 바닥이 높아지는 정도
  const T = { data: D, main, alley, len: L, name: D.name, laps: D.laps, paths: [main, alley] };
  T.project = (path, x, z, hint, far = 14) => { // 가장 가까운 길 위의 점
    const n = path.n; let bi = hint | 0, bd = 1e9;
    const lo = far >= n ? 0 : bi - far, hi = far >= n ? n - 1 : bi + far;
    for (let i = lo; i <= hi; i++) { const j = path.closed ? ((i % n) + n) % n : clamp(i, 0, n - 1), dx = x - path.x[j], dz = z - path.z[j], q = dx * dx + dz * dz; if (q < bd) { bd = q; bi = j; } }
    const dx = x - path.x[bi], dz = z - path.z[bi], f = dx * path.tx[bi] + dz * path.tz[bi];
    return { i: bi, s: bi * path.ds + f, d: -dx * path.tz[bi] + dz * path.tx[bi] };
  };
  const p0 = T.project(main, alley.x[0], alley.z[0], 0, N), p1 = T.project(main, alley.x[alley.n - 1], alley.z[alley.n - 1], 0, N);
  T.sIn = p0.s; T.sOut = p1.s; T.side = Math.sign(T.project(main, alley.x[45], alley.z[45], 0, N).d); // side: 지름길이 갈라지는 쪽 (왼쪽 -1)
  T.at = (path, s, d = 0) => { // 거리 s, 옆으로 d 인 곳의 위치
    const n = path.n; let q = s / path.ds; if (path.closed) q = ((q % n) + n) % n; else q = clamp(q, 0, n - 1.001); const i = Math.floor(q), t = q - i, j = path.closed ? (i + 1) % n : i + 1; let a = path.a[j] - path.a[i]; if (a > 3.2) a -= 2 * Math.PI; if (a < -3.2) a += 2 * Math.PI; a = path.a[i] + a * t;
    return { x: lerp(path.x[i], path.x[j], t) - Math.sin(a) * d, z: lerp(path.z[i], path.z[j], t) + Math.cos(a) * d, y: lerp(path.y[i] + path.b[i] * d, path.y[j] + path.b[j] * d, t), a, k: lerp(path.k[i], path.k[j], t), hw: lerp(path.hw[i], path.hw[j], t), i };
  };
  T.height = (path, s, d = 0) => { const n = path.n; let q = s / path.ds; if (path.closed) q = ((q % n) + n) % n; else q = clamp(q, 0, n - 1.001); const i = Math.floor(q), j = path.closed ? (i + 1) % n : i + 1; return lerp(path.y[i] + path.b[i] * d, path.y[j] + path.b[j] * d, q - i); };
  // 지름길이 큰길과 겹치는 곳은 바닥 높이(y, b)도 달린 거리(m)도 큰길과 똑같고, 그 사이는 고르게 이어요. 안 그러면 한쪽 바닥이 떠서 차와 화면을 덮어요
  { const n = alley.n, q = alley.x.map((x, i) => T.project(main, x, alley.z[i], 0, N)), on = (i) => Math.abs(q[i].d) < main.hw[q[i].i] + alley.hw[i] + 2; let i0 = 0, i1 = n - 1; while (on(i0 + 1)) i0++; while (on(i1 - 1)) i1--;
    alley.y = []; alley.m = []; const set = (i) => { const s = q[i].s, g = (T.height(main, s + 2) - T.height(main, s - 2)) / 4; alley.y[i] = T.height(main, s); alley.m[i] = s; alley.b[i] = -g * Math.sin(alley.a[i] - main.a[q[i].i]); };
    for (let i = 0; i < n; i++) if (i <= i0 || i >= i1) set(i); for (let i = i0 + 1; i < i1; i++) { const t = (i - i0) / (i1 - i0); alley.y[i] = lerp(alley.y[i0], alley.y[i1], t); alley.m[i] = lerp(alley.m[i0], alley.m[i1], t); alley.b[i] = alley.b[i0] * Math.max(0, 1 - (i - i0) / 12) + alley.b[i1] * Math.max(0, 1 - (i1 - i) / 12); }
    for (let k = 0; k < 40; k++) for (let i = i0 + 1; i < i1; i++) if (Math.min(i - i0, i1 - i) < 14) alley.y[i] = (alley.y[i - 1] + 2 * alley.y[i] + alley.y[i + 1]) / 4; }
  { const g = []; for (let i = Math.max(0, Math.floor(T.sIn - 10)); i < T.sIn + 130; i++) { const j = i % N, x = main.x[j] - main.tz[j] * main.hw[j] * T.side, z = main.z[j] + main.tx[j] * main.hw[j] * T.side, q = T.project(alley, x, z, 0, alley.n); if (Math.abs(q.d) < alley.hw[q.i]) g.push(i * main.ds); } T.gap = [g[0], g[g.length - 1]]; } // 지름길 입구로 큰길 벽이 열린 곳
  T.toMain = (sa) => { const q = clamp(sa / alley.ds, 0, alley.n - 1.001), i = Math.floor(q); return lerp(alley.m[i], alley.m[i + 1], q - i); };
  T.toAlley = (s) => { let a = 0, b = alley.n - 1; while (b - a > 1) { const k = (a + b) >> 1; alley.m[k] <= s ? a = k : b = k; } return (a + clamp((s - alley.m[a]) / (alley.m[b] - alley.m[a] || 1), 0, 1)) * alley.ds; };
  T.isOpen = (path, s) => path === main && s > D.open[0] && s < D.open[1];
  T.isRough = (path, s, d) => path === main && D.rough.some((r) => s > r[0] && s < r[1] && d > r[2] && d < r[3]);
  T.isWater = (path, s) => path === alley && s / alley.len > A.water[0] && s / alley.len < A.water[1];
  // 달리기 좋은 선: 길 폭 안에서 가장 덜 꺾이게 펴요
  const line = (path, margin) => {
    const st = 5, m = Math.floor(path.n / st), ix = [...Array(m).keys()].map((i) => i * st), d = ix.map(() => 0), px = ix.map((i) => path.x[i]), pz = ix.map((i) => path.z[i]);
    for (let q = 0; q < 1600; q++) for (let i = 0; i < m; i++) {
      if (!path.closed && (i === 0 || i === m - 1)) continue; const a = (i - 1 + m) % m, b = (i + 1) % m, j = ix[i], mx = (px[a] + px[b]) / 2, mz = (pz[a] + pz[b]) / 2, lim = Math.max(.1, path.hw[j] - margin);
      const t = clamp(-(mx - path.x[j]) * path.tz[j] + (mz - path.z[j]) * path.tx[j], -lim, lim); d[i] += (t - d[i]) * .6; px[i] = path.x[j] - path.tz[j] * d[i]; pz[i] = path.z[j] + path.tx[j] * d[i];
    }
    const out = [], k = []; for (let i = 0; i < path.n; i++) { const q = i / st, a = Math.min(m - 1, Math.floor(q)), b = path.closed ? (a + 1) % m : Math.min(m - 1, a + 1); out.push(lerp(d[a], d[b], clamp(q - a, 0, 1))); }
    smooth(out, 6, path.closed, 1);
    for (let i = 0; i < path.n; i++) { const g = (j) => { j = path.closed ? (j + path.n) % path.n : clamp(j, 0, path.n - 1); return [path.x[j] - path.tz[j] * out[j], path.z[j] + path.tx[j] * out[j]]; }, [a, b, c] = [g(i - 8), g(i), g(i + 8)], x1 = b[0] - a[0], z1 = b[1] - a[1], x2 = c[0] - b[0], z2 = c[1] - b[1]; k.push(2 * (x1 * z2 - z1 * x2) / ((Math.hypot(x1, z1) * Math.hypot(x2, z2) * Math.hypot(x1 + x2, z1 + z2)) || 1)); }
    path.line = out; path.lk = k;
  };
  line(main, 2.6); line(alley, 1.9);
  T.cells = []; D.cells.forEach((s, r) => { const p = T.at(main, s), w = p.hw - 2.4; for (let i = 0; i < 4; i++) { const d = lerp(-w, w, i / 3), q = T.at(main, s, d); T.cells.push({ x: q.x, z: q.z, y: q.y, s, d, row: r, off: 0 }); } });
  return T;
}
