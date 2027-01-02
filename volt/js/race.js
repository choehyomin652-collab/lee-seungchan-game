// 경기 하나: 출발 신호, 바퀴, 순위, 아이템, 결과. 화면과 소리는 몰라도 돌아가요
import { DT, newCar, place, stepCar, collide, drafts, giveBoost } from './drive.js';
import { LEVELS, newBrain, think } from './ai.js';
import { stepItems, useItem } from './items.js';
export const COUNT = 3.6;
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export class Race {
  // grid: 출발 자리 순서대로 머신. me: 내 차의 자리(0부터), 없으면 -1
  constructor({ T, grid, me = -1, level = 1, seed = 1, log = true }) {
    this.T = T; this.me = me; this.level = level; this.rnd = rng(seed); this.t = -COUNT; this.evs = []; this.log = log; this.nid = 1; this.drones = []; this.traps = []; this.done = false; this.cells = T.cells; for (const c of T.cells) c.off = 0;
    this.ev = (k, c, v, w) => { if (this.log) this.evs.push({ k, i: c ? c.i : -1, v, w }); }; this.leadChange = false; this.hold = null; this.cnt = 4; this.effort = 1;
    this.cars = grid.map((m, i) => { const c = newCar(m, i); place(c, T, 0, T.len - 9 - Math.floor(i / 2) * 9 - (i % 2) * 3.5, i % 2 ? 3.6 : -3.6); c.prog = c.s - T.len; c.maxp = 0; if (T.data.tune) c.sp.top *= T.data.tune[m.id] || 1; return c; });
    this.brains = this.cars.map((c, i) => i === me ? null : newBrain(c, level, this.rnd)); { const o = this.brains.filter(Boolean); for (let i = o.length - 1; i > 0; i--) { const j = Math.floor(this.rnd() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } o.forEach((b, i) => { b.mul = b.lv.mul - b.lv.spread * i / Math.max(1, o.length - 1); b.rival = 1 - i / Math.max(1, o.length - 1); }); this.cars.forEach((c, i) => { if (i !== me) c.mul = this.brains[i].mul; }); } this.lead = -1;
  }
  step(inp) {
    const T = this.T, go = this.t >= 0, was = this.t; this.t += DT; const t = this.t;
    if (t < 0) { const n = Math.ceil(t < -.6 ? t + .0001 : -.0001) * -1; const k = t < -3 ? 4 : Math.ceil(-t); if (k !== this.cnt && k <= 3) { this.cnt = k; this.ev('count', null, k); } }
    if (was < 0 && t >= 0) { this.ev('go', null); this.cars.forEach((c, i) => { if (i === this.me) { if (this.hold !== null && this.hold < -.2) { c.stall = .5; this.ev('stall', c); } else if (this.hold !== null) { giveBoost(c, 1); this.ev('start', c); } } else if (this.rnd() < this.brains[i].lv.start) { giveBoost(c, 1); this.ev('start', c); } }); }
    if (this.me >= 0 && inp) { if (inp.drift && !this.prevD) { if (t < 0) this.hold = t; else if (t <= .2 && this.hold === null) { this.hold = t; giveBoost(this.cars[this.me], 1); this.ev('start', this.cars[this.me]); } } if (!inp.drift && t < 0) this.hold = null; this.prevD = inp.drift; }
    const P = this.me >= 0 ? this.cars[this.me] : null; if (P && go) this.effort += ((P.idle < 3 ? 1 : 0) - this.effort) * DT / 5; // 손을 놓고 있는 사람은 기다려 주지 않아요
    for (const c of this.cars) {
      // 나보다 멀리 앞선 차는 조금 기다려 주고, 멀리 뒤처진 차는 조금 따라붙어요. 그래서 늘 옆에 누군가 있어요
      let q; if (c.i === this.me && !c.fin && inp) q = inp; else { const B = this.brains[c.i] || (this.brains[c.i] = newBrain(c, 2, this.rnd)); q = think(this, c, B); if (P && c !== P && !P.fin) { const g = c.prog - P.prog, f = (x, d) => Math.min(1, Math.max(0, x - 25) / d); c.mul = B.mul * (1 - B.lv.wait * this.effort * f(g, 150) + B.lv.chase * B.rival * f(-g, 80)); } }
      if (this.level === 0) q.rail = true; if (c.i === this.me) q.help = LEVELS[this.level].help;
      if (q.use && go) useItem(this, c); stepCar(c, q, T, go, this.ev);
    }
    if (go) { collide(this.cars, this.ev); drafts(this.cars); stepItems(this); }
    for (const c of this.cars) { const l = Math.max(0, Math.floor(c.prog / T.len)); if (!c.fin && l > c.lap && c.prog > 0) { c.lap = l; if (!c.laps) c.laps = []; c.laps.push(t); if (l >= T.laps) { c.fin = t; c.item = null; this.ev('finish', c); } else this.ev('lap', c, l); } }
    this.order = this.cars.slice().sort((a, b) => a.fin && b.fin ? a.fin - b.fin : a.fin ? -1 : b.fin ? 1 : b.prog - a.prog); this.order.forEach((c, i) => { c.rank = i + 1; });
    const L = this.order[0]; if (go && L.i !== this.lead) { if (this.lead >= 0 && L.prog > T.len * (T.laps - 1)) this.leadChange = true; this.lead = L.i; }
    if (!this.done && (this.me >= 0 ? P.fin : this.cars.every((c) => c.fin))) this.done = true;
  }
  // 결과표: 아직 달리는 차는 남은 거리로 기록을 계산해요
  result() { const end = this.T.len * this.T.laps; return this.cars.map((c) => ({ c, t: c.fin || this.t + Math.max(.01, end - c.prog) / Math.max(20, c.prog / Math.max(1, this.t)) })).sort((a, b) => a.t - b.t); }
  take() { const e = this.evs; this.evs = []; return e; }
}
