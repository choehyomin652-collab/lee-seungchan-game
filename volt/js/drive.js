// 운전 계산: 가속, 방향, 드리프트, 부스터, 벽, 점프, 떨어짐, 차끼리 부딪힘 (1초에 60번)
export const DT = 1 / 60, SHOW = 1.5 * 3.6; // 계기판은 실제 속도의 1.5배
export const LV_T = [.8, 1.6, 2.6], LV_B = [0, .5, 1.0, 1.6], MIN_DRIFT = 150 / SHOW;
const G = 30, clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export function spec([sp, ac, co, gu], t = 1) { return { top: (52 + .5 * (sp - 3)) * t, tau: 2.2 - .22 * (ac - 3), lat: 32 + 1.5 * (co - 3), rec: 1 - .18 * (gu - 3), mass: 1 + .22 * (gu - 3) }; }
export function newCar(m, i) { return { i, m, id: m.id, sp: spec(m.st, m.t), x: 0, z: 0, y: 0, vy: 0, a: 0, v: 0, st: 0, px: 0, pz: 0, path: 0, hint: 0, s: 0, d: 0, prog: 0, lap: 0, slip: 0, drift: 0, charge: 0, boost: 0, bmul: 1.3, air: 0, spin: 0, slow: 0, jam: 0, shield: 0, safe: 0, fall: 0, bump: 0, stall: 0, back: 0, item: null, roll: 0, rank: i + 1, fin: 0, mul: 1, rough: false, water: false, warn: 0, draft: 0, maxp: 0, rail: false, lastS: 0, idle: 0, cut: 0 }; }
export const level = (c) => c.charge >= LV_T[2] ? 3 : c.charge >= LV_T[1] ? 2 : c.charge >= LV_T[0] ? 1 : 0;
export function giveBoost(c, t, mul = 1.3) { c.boost = Math.max(c.boost, t); c.bmul = Math.max(c.boost > t ? c.bmul : 0, mul); }
export function place(c, T, path, s, d) { const p = T.at(T.paths[path], s, d); c.path = path; c.hint = p.i; c.x = p.x; c.z = p.z; c.y = p.y; c.vy = 0; c.a = p.a; c.s = s; c.d = d; c.lastS = path ? T.toMain(s) : s; c.px = c.pz = 0; c.slip = 0; c.drift = 0; c.charge = 0; }
// 한 걸음. go 가 false 면 출발 전이라 서 있어요. ev(이름, 차, 값) 은 소리와 효과용
export function stepCar(c, inp, T, go, ev) {
  const dt = DT, S = c.sp; for (const k of ['boost', 'slow', 'jam', 'shield', 'safe', 'bump', 'stall', 'warn']) if (c[k] > 0) c[k] = Math.max(0, c[k] - dt);
  if (c.boost <= 0) c.bmul = 1.3;
  if (c.fall > 0) { // 떨어지는 중: 1.5초 뒤 마지막 확인 지점으로
    c.fall -= dt; c.vy -= G * dt; c.y += c.vy * dt; c.x += Math.cos(c.a) * c.v * dt; c.z += Math.sin(c.a) * c.v * dt; c.v *= 1 - dt;
    if (c.fall <= 0) { const seg = T.len / T.data.checkpoints, lap = Math.floor(c.maxp / T.len), cp = Math.floor((c.maxp - lap * T.len) / seg) * seg; place(c, T, 0, cp, 0); c.prog = lap * T.len + cp; c.v = S.top * .45; c.safe = 2; c.fall = 0; c.rail = true; ev('back', c); } // 다시 온 뒤에는 다리를 다 건널 때까지 또 떨어지지 않아요
    return;
  }
  const lock = c.spin > 0, top0 = S.top * c.mul; if (lock) { c.spin = Math.max(0, c.spin - dt); if (c.spin === 0) c.safe = 2; }
  // 방향
  const want = lock ? 0 : clamp(inp.steer, -1, 1); c.st += clamp(want - c.st, -dt * 7, dt * 7);
  const v = Math.max(c.v, .01), gnd = c.air < .05; let w;
  // 드리프트 시작과 끝
  if (!c.drift && inp.drift && go && !lock && gnd && v > MIN_DRIFT && Math.abs(c.st) > .25) { c.drift = Math.sign(c.st); c.charge = 0; ev('drift', c); }
  if (c.drift) {
    if (!inp.drift || lock || v < MIN_DRIFT * .75) { const l = lock ? 0 : level(c); if (!inp.drift && l) { giveBoost(c, LV_B[l]); ev('boost', c, l); } c.drift = 0; c.charge = 0; }
    else { const o = level(c); c.charge += dt; if (level(c) > o) ev('level', c, level(c)); }
  }
  if (c.drift) w = c.drift * S.lat * 1.42 / Math.max(v, 16) * (.60 + .52 * c.st * c.drift);
  else w = c.st * Math.min(S.lat / Math.max(v, 11), 2.3);
  if (!gnd) w *= .35; if (v < 4) w *= v / 4;
  // 운전 도우미 (내 차만, 쉬움과 보통): 직접 운전하는 동안만 도와주고, 2초 넘게 손을 놓고 있으면 꺼져요
  c.idle = Math.abs(want) > .06 || c.drift ? 0 : c.idle + dt;
  if (inp.help && !c.drift && gnd && go) {
    let P = T.paths[c.path], h = c.hint, d = c.d; const H = inp.help, on = clamp(2.2 - c.idle, 0, 1);
    // 갈림길에서 지름길 쪽으로 꺾으면 도우미도 지름길로 데려다줘요. 반대로 꺾으면 그만둬요
    if (c.path ? c.s > 70 : c.s < T.sIn - 50 || c.s > T.sIn + 70) c.cut = 0; else if (!c.path) { const q = T.project(T.alley, c.x, c.z, 0, T.alley.n), t = c.st * T.side; c.cut = t < -.3 ? 0 : t > .3 && Math.abs(q.d) < T.alley.hw[q.i] + 2 ? c.cut + dt : c.cut > .14 ? c.cut : 0; if (c.cut > .14) { P = T.alley; h = q.i; d = q.d; } }
    const at = (k) => P.a[P.closed ? (h + k) % P.n : Math.min(P.n - 1, h + k)], dif = (a) => Math.atan2(Math.sin(a), Math.cos(a));
    if (Math.abs(c.st) < .06) { const e = dif(at(6) - c.a - (c.cut > .14 ? clamp(d * .04, -.2, .2) : 0)); if (Math.abs(e) < .6) w += e * (c.cut > .14 ? 2.2 : H.pull) * on; } // 손을 떼면 길 방향으로 바로 서요
    else { const e = dif(c.a - at(Math.round(v * .32))); if (e * c.st > 0) w *= clamp(1 - (Math.abs(e) - .12) / .2, 1 - H.guard, 1); } // 너무 많이 꺾으면 덜 돌아가요
    if (P !== T.paths[c.path] && c.s + v * .5 < T.gap[0]) { P = T.main; h = c.hint; d = c.d; } // 아직 입구 앞이면 큰길 벽부터 피해요
    const f = d + Math.sin(c.a - P.a[h]) * v * .5, o = Math.abs(f) - P.hw[h] + 1.6; if (o > 0) w -= Math.sign(f) * Math.min(.55, o * .14) * H.wall * on; // 벽에 닿기 직전이면 안쪽으로 돌려 줘요
  }
  c.a += w * dt; c.w = w;
  const sl = c.drift ? c.drift * (.34 + .12 * c.st * c.drift) : c.st * .05; c.slip += (sl - c.slip) * (1 - Math.exp(-dt * 7));
  // 속도
  let cap = top0, tau = S.tau; const bo = c.boost > 0;
  if (!bo) { cap *= c.drift ? .93 : 1 - (inp.help ? inp.help.loss : .17) * c.st * c.st * Math.min(1, v / 40); if (c.water) cap *= .62; else if (c.rough) cap *= .86; } else { cap = top0 * c.bmul; tau *= .5; }
  if (c.draft > .6) cap *= 1 + .10 * Math.min(1, (c.draft - .6) * 2); if (c.jam > 0) cap *= .75; if (c.slow > 0) cap = Math.min(cap, top0 * .4); if (lock) cap = top0 * .25; if (c.stall > 0) cap = 0; if (inp.brake && !lock) cap = Math.min(cap, -6);
  if (!go) { c.v = 0; } else if (c.v < cap) c.v = Math.min(cap, c.v + (Math.max(cap, top0) * 1.15 - c.v) / tau * dt); else c.v = Math.max(cap, c.v - (inp.brake ? 34 : lock || c.slow > 0 ? 60 : 24) * dt);
  // 움직이기 (부딪혀 밀리는 힘은 금방 줄어요)
  const e = Math.exp(-dt * 4.5); c.px *= e; c.pz *= e; c.x += (Math.cos(c.a) * c.v + c.px) * dt; c.z += (Math.sin(c.a) * c.v + c.pz) * dt;
  // 길 위의 자리
  let path = T.paths[c.path], p = T.project(path, c.x, c.z, c.hint), lim = path.hw[p.i] - 1.05;
  if (Math.abs(p.d) > lim - .4) { // 갈림길이면 다른 길로 옮겨 가요
    const o = T.paths[1 - c.path], ms = c.path ? T.toMain(p.s) : p.s;
    if (ms > T.sIn - 5 && ms < T.sOut + 5) { const q = T.project(o, c.x, c.z, 0, o.n); if (Math.abs(q.d) < o.hw[q.i] - 1.1 && (o.closed || (q.s > 4 && q.s < o.len - 4))) { c.path = 1 - c.path; path = o; p = q; lim = path.hw[p.i] - 1.05; } }
  }
  if (c.path === 1 && p.s > path.len - 1) { c.path = 0; path = T.paths[0]; p = T.project(path, c.x, c.z, 0, path.n); lim = path.hw[p.i] - 1.05; }
  if (c.path === 1 && p.s < 1) { c.path = 0; path = T.paths[0]; p = T.project(path, c.x, c.z, 0, path.n); lim = path.hw[p.i] - 1.05; }
  c.hint = p.i; c.s = p.s; c.d = p.d; c.rough = T.isRough(path, p.s, p.d); c.water = T.isWater(path, p.s);
  if (c.rail && !T.isOpen(path, p.s)) c.rail = false; const open = T.isOpen(path, p.s) && !inp.rail && !c.rail; // 쉬움에서는 다리에 보이지 않는 난간이 있어요
  if (open && Math.abs(p.d) > path.hw[p.i] + .5) { c.fall = 1.5; c.drift = 0; c.charge = 0; c.boost = 0; c.vy = Math.min(c.vy, 0); ev('fall', c); return; }
  if (!open && Math.abs(p.d) > lim) { // 벽
    const side = Math.sign(p.d), over = Math.abs(p.d) - lim; c.x += path.tz[p.i] * side * over; c.z -= path.tx[p.i] * side * over; c.d = side * lim;
    let da = c.a - path.a[p.i]; da = Math.atan2(Math.sin(da), Math.cos(da)); const into = Math.sin(da) * side;
    if (into > 0) { const out = Math.cos(da) < 0 ? Math.PI - Math.asin(.03) : 0; c.a = path.a[p.i] + (out || -side * Math.min(.06, into * .35)); }
    const pd = -c.px * path.tz[p.i] + c.pz * path.tx[p.i]; if (pd * side > 0) { c.px += path.tz[p.i] * pd; c.pz -= path.tx[p.i] * pd; }
    if (c.bump <= 0 && into > .05) { c.v *= 1 - .3 * clamp(into * 3.2, .35, 1); ev('wall', c, into); if (c.drift) { c.drift = 0; c.charge = 0; } } else c.v *= 1 - .35 * dt; c.bump = .5; c.scrape = .1;
  } else if (c.scrape > 0) c.scrape -= dt;
  // 높이: 길이 갑자기 낮아지면 떠올라요
  const h = T.height(path, p.s, c.d), h1 = T.height(path, p.s + 1.2 * Math.cos(c.a - path.a[p.i]), c.d); c.vy -= G * dt; c.y += c.vy * dt;
  if (c.y <= h) { if (c.air > .25) ev('land', c, c.air); c.y = h; c.vy = (h1 - h) / 1.2 * c.v; c.air = 0; } else if (c.y > h + .04) c.air += dt;
  // 얼마나 왔는지
  const ms = c.path ? T.toMain(p.s) : p.s; let dp = ms - c.lastS; if (dp > T.len / 2) dp -= T.len; if (dp < -T.len / 2) dp += T.len; c.lastS = ms; c.prog += dp; if (c.prog > c.maxp) c.maxp = c.prog;
  c.back = dp < -.02 && Math.cos(c.a - path.a[p.i]) < 0 ? c.back + dt : 0;
  if (c.back > 4) { c.back = 0; c.fall = dt / 2; } // 4초 넘게 거꾸로 가면 마지막 확인 지점에서 앞을 보고 다시 달려요
}
// 뒤바람: 앞차 바로 뒤를 0.6초 따라가면 최고 속도가 10%까지 올라요
export function drafts(cs) { for (const c of cs) { let on = false; if (c.v > 30 && c.fall <= 0 && c.spin <= 0) for (const o of cs) { if (o === c || o.fall > 0 || o.v < 25) continue; const dx = o.x - c.x, dz = o.z - c.z, f = dx * Math.cos(c.a) + dz * Math.sin(c.a), r = -dx * Math.sin(c.a) + dz * Math.cos(c.a); if (f > 4 && f < 34 && Math.abs(r) < 1.2 + f * .05) { on = true; break; } } c.draft = on ? Math.min(1.6, c.draft + DT) : Math.max(0, c.draft - DT * 1.6); } }
// 차끼리 부딪힘: 옆으로 밀고, 뒤에서 받으면 앞차가 조금 빨라져요.
// 겹친 만큼 한 번에 옮기면 순간이동처럼 보여서, 자리는 한 걸음에 MOVE 까지만 옮기고 나머지는 미는 속도로 풀어요
const MOVE = .05, PUSH = 9, TURN = 2.6;
export function collide(cs, ev) {
  for (let i = 0; i < cs.length; i++) for (let j = i + 1; j < cs.length; j++) {
    const a = cs[i], b = cs[j]; if (a.fall > 0 || b.fall > 0 || Math.abs(a.y - b.y) > 1.6) continue; const dx = b.x - a.x, dz = b.z - a.z; if (dx * dx + dz * dz > 25) continue;
    const ca = Math.cos(a.a), sa = Math.sin(a.a), f = dx * ca + dz * sa, r = -dx * sa + dz * ca, pf = 4.7 - Math.abs(f), pr = 2.02 - Math.abs(r); if (pf <= 0 || pr <= 0) continue;
    const ma = a.sp.mass, mb = b.sp.mass, wa = mb / (ma + mb), wb = 1 - wa, side = pr < pf * .7, s = (side ? r : f) >= 0 ? 1 : -1, nx = (side ? -sa : ca) * s, nz = (side ? ca : sa) * s, pen = side ? pr : pf; // n: a 에서 b 쪽
    const m = Math.min(MOVE, pen * .25); a.x -= nx * m * wa; a.z -= nz * m * wa; b.x += nx * m * wb; b.z += nz * m * wb;
    if (!side) { const R = s > 0 ? a : b, F = s > 0 ? b : a; if (R.v > F.v) { const d = R.v - F.v; R.v -= d * .6; F.v += d * .35; } // 뒤차는 옆으로 비켜나요
      const q = (r >= 0 ? 1 : -1) * (R === a ? -1 : 1), lx = -sa * q, lz = ca * q, k = Math.max(0, 2.2 - R.px * lx - R.pz * lz) * .4; R.px += lx * k; R.pz += lz * k; }
    // 비스듬히 파고드는 중이면 두 차를 조금씩 나란하게 돌려요. 안 그러면 미는 힘보다 빨리 파고들어서 한참 겹쳐 보여요
    const into = (Math.cos(b.a) * b.v - ca * a.v) * nx + (Math.sin(b.a) * b.v - sa * a.v) * nz; if (side && into < 0) { const g = Math.atan2(Math.sin(b.a - a.a), Math.cos(b.a - a.a)), t = Math.sign(g) * Math.min(TURN * DT, Math.abs(g) * .25); if (Math.abs(g) < 1.2) { a.a += t * wa * 2; b.a -= t * wb * 2; } }
    // 서로 멀어지는 속도가 모자란 만큼만 밀어요. 붙어 있는 동안 힘이 쌓여서 튕겨 나가지 않아요
    const go = (side ? 2.6 : .8) + Math.min(pen, .8) * 2.5, vn = (Math.cos(b.a) * b.v + b.px - Math.cos(a.a) * a.v - a.px) * nx + (Math.sin(b.a) * b.v + b.pz - Math.sin(a.a) * a.v - a.pz) * nz, k = clamp(go - vn, 0, 9); a.px -= nx * k * wa; a.pz -= nz * k * wa; b.px += nx * k * wb; b.pz += nz * k * wb; for (const c of [a, b]) { const p = Math.hypot(c.px, c.pz); if (p > PUSH) { c.px *= PUSH / p; c.pz *= PUSH / p; } } // 여럿이 끼어도 세게 튕기지 않게
    if (!(a.hitT > 0)) { ev('bump', a, b.i); a.hitT = .35; }
  }
  for (const c of cs) if (c.hitT > 0) c.hitT -= DT;
}
