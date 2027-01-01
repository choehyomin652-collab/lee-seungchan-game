// 아이템 5개: 뽑기, 쓰기, 날아가는 드론, 깔린 함정
import { DT, giveBoost } from './drive.js';
export const ITEMS = { nitro: '니트로', shield: '실드', drone: '추적 드론', trap: '전기 함정', jam: '전파 방해' };
const KEYS = ['nitro', 'shield', 'drone', 'trap', 'jam'];
// 순위별 나올 확률(%). 1위는 앞에 아무도 없어서 드론이 안 나와요
export const ODDS = { first: [15, 40, 0, 45, 0], mid: [30, 15, 35, 15, 5], low: [45, 10, 25, 5, 15] };
export const ROLL = 1.2, DRONE_V = 1.4, DRONE_T = 6, TRAP_T = 20, TRAP_MAX = 10;
export function pick(rank, rnd) { const o = rank === 1 ? ODDS.first : rank <= 5 ? ODDS.mid : ODDS.low; let r = rnd() * 100; for (let i = 0; i < 5; i++) { r -= o[i]; if (r < 0) return KEYS[i]; } return 'nitro'; }
export function hurt(c, kind, ev, by) { // 맞았을 때: 보호 중이면 아무 일 없고, 실드는 한 번 막아요
  if (c.fall > 0 || c.safe > 0 || c.spin > 0) return false;
  if (c.shield > 0) { c.shield = 0; c.safe = Math.max(c.safe, .6); ev('block', c); return false; }
  const r = c.sp.rec; if (kind === 'drone') { c.spin = r; c.v *= .45; } else { c.slow = r; c.safe = r + 2; } c.boost = 0; c.drift = 0; c.charge = 0; ev('hit', c, kind, by); return true;
}
export function useItem(R, c) {
  const k = c.item; if (!k || c.roll > 0 || c.spin > 0 || c.fall > 0) return false; c.item = null; const ev = R.ev;
  if (k === 'nitro') giveBoost(c, 1.5, 1.4);
  if (k === 'shield') c.shield = 6;
  if (k === 'drone') { const t = R.cars.filter((o) => o !== c && !o.fin && o.prog > c.prog).sort((a, b) => a.prog - b.prog)[0]; R.drones.push({ by: c.i, to: t ? t.i : -1, prog: c.prog + 4, d: c.d, t: DRONE_T, x: c.x, z: c.z, y: c.y + 1, a: c.a, n: R.nid++ }); }
  if (k === 'trap') { const x = c.x - Math.cos(c.a) * 4.6, z = c.z - Math.sin(c.a) * 4.6; R.traps.push({ x, z, y: c.y, s: c.path ? -999 : c.s - 4.6, d: c.d, t: TRAP_T, arm: .25, n: R.nid++ }); if (R.traps.length > TRAP_MAX) R.traps.shift(); }
  if (k === 'jam') for (const o of R.cars) if (o !== c && o.prog > c.prog && !o.fin) { if (o.safe > 0) continue; if (o.shield > 0) { o.shield = 0; ev('block', o); } else { o.jam = 2; ev('jammed', o); } }
  ev('use', c, k); return true;
}
export function stepItems(R) {
  const { T, cars, ev } = R;
  for (const q of R.cells) { if (q.off > 0) { q.off -= DT; continue; } for (const c of cars) { if (c.path || c.fall > 0 || c.air > .3) continue; const dx = c.x - q.x, dz = c.z - q.z; if (dx * dx + dz * dz < 4.4) { q.off = 2; ev('cell', c); if (!c.item && c.roll <= 0 && !c.fin) c.roll = ROLL; break; } } }
  for (const c of cars) if (c.roll > 0) { c.roll -= DT; if (c.roll <= 0) { c.roll = 0; c.item = pick(c.rank, R.rnd); ev('got', c, c.item); } }
  R.traps = R.traps.filter((t) => { t.t -= DT; if (t.arm > 0) t.arm -= DT; else for (const c of cars) { const dx = c.x - t.x, dz = c.z - t.z; if (dx * dx + dz * dz < 3.2 && Math.abs(c.y - t.y) < 1.2 && c.fall <= 0) { hurt(c, 'trap', ev); ev('zap', c); return false; } } return t.t > 0; });
  R.drones = R.drones.filter((d) => {
    d.t -= DT; d.prog += 52 * DRONE_V * DT; const t = d.to >= 0 ? cars[d.to] : null; if (t) { d.d += (t.d - d.d) * Math.min(1, DT * 3); const gap = t.prog - d.prog, eta = gap / Math.max(8, 52 * DRONE_V - t.v); if (eta < 2 && eta > 0) { if (t.warn <= 0) ev('warn', t); t.warn = .2; } }
    const s = ((d.prog % T.len) + T.len) % T.len, al = t && t.path === 1 && s > T.sIn && s < T.sOut, p = al ? T.at(T.alley, (s - T.sIn) / (T.sOut - T.sIn) * T.alley.len, d.d) : T.at(T.main, s, d.d); d.x = p.x; d.z = p.z; d.y = p.y + 1; d.a = p.a;
    if (t && d.prog >= t.prog - 3) { if (!t.fin) hurt(t, 'drone', ev, d.by); ev('boom', t); return false; } return d.t > 0;
  });
}
