// 컴퓨터 레이서: 사람과 똑같이 방향, 드리프트, 브레이크, 아이템만 눌러요
import { DT, LV_T, MIN_DRIFT, level } from './drive.js';
// mul 은 최고 속도 배율, spread 는 가장 잘하는 차와 못하는 차의 차이
// wait 는 나보다 앞선 차가 기다려 주는 정도, chase 는 뒤처진 차가 따라붙는 정도 (잘하는 차일수록 많이), help 는 내 차의 운전 도우미
export const LEVELS = [
  { name: '쉬움', say: '운전을 많이 도와줘요', mul: .925, spread: .18, maxLv: 1, slip: 1 / 5, alley: 0, item: 'late', start: .15, wait: .22, chase: .13, help: { pull: 1.8, guard: .9, wall: 1, loss: .08 } },
  { name: '보통', say: '운전을 조금 도와줘요', mul: .978, spread: .25, maxLv: 2, slip: 1 / 12, alley: .25, item: 'ok', start: .4, wait: .28, chase: .07, help: { pull: 1.4, guard: .82, wall: .8, loss: .1 } },
  { name: '어려움', say: '도움 없이 빠른 상대와 겨뤄요', mul: .977, spread: 0, maxLv: 3, slip: 1 / 30, alley: .6, item: 'smart', start: .8, wait: .06, chase: .02, help: null },
];
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
export function newBrain(c, lv, rnd) { return { lv: LEVELS[lv], rnd, off: (rnd() - .5) * 1.6, err: 0, zone: -1, side: 0, wait: 0, hold: 0, alley: false, lane: 0, t: rnd() * 9 }; }
export function think(R, c, B) {
  const T = R.T, L = B.lv, inp = { steer: 0, drift: false, brake: false, use: false }, v = Math.max(c.v, 6), temper = c.m.temper; B.t += DT;
  // 지름길로 갈지: 부스터나 니트로가 있을 때만
  if (c.path === 0) { const g = T.sIn - c.s; if (g > 20 && g < 24 + v * DT) B.alley = (c.boost > .6 || c.item === 'nitro' && !c.roll) && B.rnd() < L.alley; if (c.s > T.sIn + 70 || c.s < T.sIn - 60) B.alley = false; }
  const path = T.paths[c.path], look = 7 + v * (c.drift ? .30 : .34);
  // 코너마다 실수할지 정해요
  const zi = c.path ? 9 : path.zone[c.hint]; if (zi !== B.zone) { B.zone = zi; if (B.rnd() < L.slip) B.err = .55 + B.rnd() * .5; }
  let tx, tz;
  if (B.alley && c.path === 0 && c.s > T.sIn - 22) { const p = T.at(T.alley, Math.max(4, c.s - T.sIn + look), 0); tx = p.x; tz = p.z; }
  else {
    let s = c.s + look, q = path; if (c.path === 1 && s > path.len - 2) { q = T.main; s = T.sOut + (s - path.len); }
    const p0 = T.at(q, s); let d = q.line[p0.i] + (c.path ? 0 : B.off * (temper === 'inside' ? .2 : 1)), lim = p0.hw - 2.0;
    if (c.path === 0) {
      // 앞차 피하기, 몸싸움, 함정 피하기, 에너지 셀 먹기
      let near = null, nd = 99; for (const o of R.cars) { if (o === c || o.fall > 0) continue; const g = o.prog - c.prog; if (g > 0 && g < 16 && g < nd && Math.abs(o.d - c.d) < 2.7) { near = o; nd = g; } }
      if (near && (near.v < c.v + 3 || nd < 7)) { const r = near.d > 0 ? -1 : 1; if (!B.side) B.side = Math.abs(near.d - c.d) > .6 ? Math.sign(c.d - near.d) : r; d = near.d + B.side * 3.0; if (Math.abs(d) > lim) { B.side = -B.side; d = near.d + B.side * 3.0; } } else B.side = 0;
      if (temper === 'push') for (const o of R.cars) if (o !== c && Math.abs(o.prog - c.prog) < 3.5 && Math.abs(o.d - c.d) < 4.2 && B.t % 6 < 1.2) d = c.d + Math.sign(o.d - c.d) * 2;
      if (L.maxLv > 1) for (const t of R.traps) { const g = t.s - c.s; if (g > 0 && g < 34 && Math.abs(t.d - c.d) < 2) d = t.d + (t.d > 0 ? -2.8 : 2.8); }
      if (!c.item && !c.roll) { let b = null, bg = 99; for (const k of T.cells) { const g = k.s - c.s; if (g > 2 && g < 60 && k.off <= 0) { const w = Math.abs(k.d - c.d); if (w < bg) { bg = w; b = k; } } } if (b && b.s - c.s > look * .5) d = b.d; else if (b) d = b.d; }
      for (const r of T.data.rough) if (L.maxLv > 1 && c.s + look > r[0] - 6 && c.s < r[1] && d > r[2] - 1 && d < r[3] + 1) { const a = r[2] - 1.4, b = r[3] + 1.4; d = a < -lim ? b : b > lim ? a : Math.abs(d - a) < Math.abs(d - b) ? a : b; }
      if (T.data.open[0] - 20 < s && s < T.data.open[1] + 6) lim -= 1.1;
    }
    B.lane += (clamp(d, -lim, lim) - B.lane) * Math.min(1, DT * 5); const p = T.at(q, s, c.path ? q.line[p0.i] : B.lane); tx = p.x; tz = p.z;
  }
  const dx = tx - c.x, dz = tz - c.z, D = Math.hypot(dx, dz) || 1; let al = Math.atan2(dz, dx) - c.a; al = Math.atan2(Math.sin(al), Math.cos(al)); const k = 2 * Math.sin(al) / D;
  const need = k * v * v / c.sp.lat;
  // 앞쪽 코너: 얼마나 급하고 얼마나 길게 이어지는지
  const ka = (a) => { const s = c.s + a; if (c.path === 1) return path.k[clamp(Math.floor(s / path.ds), 0, path.n - 1)]; return path.lk[((Math.floor(s / path.ds) % path.n) + path.n) % path.n]; };
  let avg = 0, far = 0; for (let i = 0; i < 6; i++) { avg += ka(4 + i * v * .09); far += ka(v * .25 + i * v * .2); } avg /= 6; far /= 6;
  if (B.err > 0) B.err -= DT;
  const goal = temper === 'drift' ? Math.min(3, L.maxLv + 1) : L.maxLv;
  if (!c.drift) {
    inp.steer = clamp(need * 1.15, -1, 1); const same = Math.sign(avg) === Math.sign(far);
    if (B.err <= 0 && v > MIN_DRIFT + 2 && Math.abs(avg) > .0062 && Math.abs(far) > .0045 && same && Math.sign(need) === Math.sign(avg) && Math.abs(need) > .32 && c.air < .05) { inp.drift = true; inp.steer = Math.sign(avg); }
  } else {
    inp.drift = true; const f = k * v * v / (c.sp.lat * 1.42) * c.drift; inp.steer = clamp((f - .60) / .52, -1, 1) * c.drift; const l = level(c);
    const out = f < .05 && avg * c.drift < .004; if (l >= goal && (Math.abs(avg) < .009 || c.charge > LV_T[goal - 1] + .25) || out || f < -.25 || avg * c.drift < -.002) inp.drift = false;
  }
  if (B.err > 0) inp.steer *= .55;
  // 너무 빠르면 브레이크
  let vm = 99; for (let i = 1; i < 7; i++) { const q = Math.abs(ka(i * v * .13)); vm = Math.min(vm, Math.sqrt(c.sp.lat * (c.drift || L.maxLv > 1 ? 1.5 : 1.25) / Math.max(q, 1e-4)) + i * 1.6); } if (v > vm && Math.abs(need) > 1.05) inp.brake = true;
  // 아이템
  if (c.item && !c.roll) {
    B.wait += DT; const ahead = R.cars.find((o) => o.rank === c.rank - 1), behind = R.cars.find((o) => o.rank === c.rank + 1), g1 = ahead ? ahead.prog - c.prog : 999, g2 = behind ? c.prog - behind.prog : 999, str = Math.abs(far) < .004 && Math.abs(avg) < .004; let u = false;
    if (L.item === 'late') u = B.wait > 3;
    else if (c.item === 'nitro') u = (str && c.boost <= 0 && !c.drift) || (B.alley && c.path === 1) || B.wait > 9;
    else if (c.item === 'shield') u = L.item === 'smart' ? c.warn > 0 || B.wait > 14 : B.wait > 2.5 || c.warn > 0;
    else if (c.item === 'drone') u = (g1 < 90 && g1 > 6 && (L.item !== 'smart' || (ahead && ahead.safe <= 0 && ahead.shield <= 0))) || B.wait > 8;
    else if (c.item === 'trap') u = g2 < (L.item === 'smart' ? 22 : 35) || B.wait > 8;
    else if (c.item === 'jam') u = B.wait > (L.item === 'smart' ? .8 : 1.6);
    if (u && B.wait > .5) { inp.use = true; B.wait = 0; }
  } else B.wait = 0;
  return inp;
}
