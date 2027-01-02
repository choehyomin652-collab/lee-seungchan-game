// 모으는 목표: 메달, 미션, 점수로 여는 색 · 휠 · 조명. 화면과 3D 를 몰라도 돌아가요
import { TRACKS } from '../data/tracks.js';
import { MACHINES } from '../data/machines.js';
export const MEDAL = ['', '동메달', '은메달', '금메달']; // 번호가 곧 점수예요 (3위 1점, 2위 2점, 1위 3점)
const MP = 2; // 미션 하나의 점수
export const MISSIONS = [
  { id: 'start', t: '출발 부스터 성공하기' },
  { id: 'boost', t: '한 경기에서 3단계 부스터 3번 쓰기' },
  { id: 'cut', t: '한 경기에서 지름길 3번 지나기' },
  { id: 'drone', t: '한 경기에서 추적 드론 2번 맞히기' },
  { id: 'block', t: '실드로 공격 막기' },
  { id: 'clean', t: '벽에 한 번도 안 부딪히고 3위 안에 들기' },
  { id: 'last', t: '마지막 바퀴에 역전해서 우승하기' },
  { id: 'city', t: '밤 도시를 1분 35초 안에 완주하기', time: 95 },
  { id: 'ridge', t: '노을 산길을 2분 5초 안에 완주하기', time: 125 },
  { id: 'all', t: '머신 8대로 모두 완주하기' },
];
// 꾸미기: need 점을 모으면 열려요. lv 는 js/carmodel.js 의 색 값을 바꿔요. c 는 화면에 보이는 색이에요
export const LOOKS = {
  p: [
    { id: '', name: '처음 색', need: 0 },
    { id: 'ocean', name: '딥 오션', need: 4, c: ['#0A3C9C', '#12A4E8'], lv: { base: '#06245E', two: '#0B8FD6', stripe: '#E8F4FF', met: .8, rough: .2 } },
    { id: 'forest', name: '포레스트', need: 9, c: ['#0F5233', '#E9C46A'], lv: { base: '#0A3B24', two: '#0A3B24', stripe: '#E9C46A', met: .55, rough: .24 } },
    { id: 'copper', name: '로즈 코퍼', need: 13, c: ['#B4593A', '#F3C9A8'], lv: { base: '#8E3B22', two: '#1A1414', stripe: '#F3C9A8', met: .95, rough: .26 } },
    { id: 'violet', name: '일렉트릭 퍼플', need: 20, c: ['#4A16B0', '#D233E6'], lv: { base: '#37109A', two: '#C12BD6', stripe: '#F4F6F8', met: .85, rough: .2 } },
    { id: 'stealth', name: '스텔스 블랙', need: 25, c: ['#15171C', '#DB1428'], lv: { base: '#0C0D10', two: '#0C0D10', stripe: '#DB1428', met: .2, rough: .62 } },
    { id: 'chrome', name: '리퀴드 실버', need: 32, c: ['#F2F5F9', '#7C8591'], lv: { base: '#C9CED6', two: '#C9CED6', stripe: '#0B0D11', met: 1, rough: .08 } },
    { id: 'gold', name: '챔피언 골드', need: 38, c: ['#F6CC5A', '#8A5A0C'], lv: { base: '#C08A1E', two: '#14110A', stripe: '#FFF1C9', met: 1, rough: .16 } },
  ],
  w: [
    { id: '', name: '처음 휠', need: 0 },
    { id: 'bronze', name: '브론즈 휠', need: 6, c: ['#D7A85A', '#7A4E1C'], lv: { rim: '#A8752E', lip: '#D7A85A', ring: '#1A1410' } },
    { id: 'white', name: '화이트 휠', need: 17, c: ['#FFFFFF', '#AEB6C1'], lv: { rim: '#ECEEF2', lip: '#FFFFFF', ring: '#DB1428' } },
    { id: 'red', name: '레이싱 레드 휠', need: 29, c: ['#FF3B50', '#8E0A1B'], lv: { rim: '#C3122A', lip: '#FF4A5C', ring: '#0B0D11' } },
  ],
  g: [
    { id: '', name: '처음 조명', need: 0 },
    { id: 'violet', name: '바이올렛 조명', need: 2, c: ['#C79BFF', '#8A3CFF'], lv: { led: '#9A4DFF' } },
    { id: 'mint', name: '민트 조명', need: 15, c: ['#9BFFDF', '#1FE8A0'], lv: { led: '#2BFFB0' } },
    { id: 'gold', name: '골드 조명', need: 22, c: ['#FFE29A', '#FFAE1F'], lv: { led: '#FFB52B' } },
  ],
};
export const KINDS = { p: '색', w: '휠', g: '조명' };
export const MAX = TRACKS.length * 9 + MISSIONS.length * MP;
const ALL = Object.entries(LOOKS).flatMap(([k, a]) => a.filter((x) => x.need).map((x) => ({ ...x, kind: k }))).sort((a, b) => a.need - b.need);
// 저장된 값을 읽어서 빠진 것을 채워요 (예전 저장도 그대로 이어져요)
export function fix(S) {
  const o = (v) => v && typeof v === 'object' && !Array.isArray(v) ? v : {}; S.bt = o(S.bt); S.md = o(S.md); S.ms = o(S.ms); S.look = o(S.look); S.cars = S.cars | 0; S.guide = S.guide | 0; S.guideN = S.guideN | 0;
  if (S.best > 0 && !S.bt.city) S.bt.city = S.best; delete S.best; // 예전에는 서킷이 하나였어요
  for (const t of TRACKS) { const m = Array.isArray(S.md[t.id]) ? S.md[t.id] : []; S.md[t.id] = [0, 1, 2].map((i) => Math.min(3, Math.max(0, m[i] | 0))); S.bt[t.id] = +S.bt[t.id] > 0 ? +S.bt[t.id] : 0; }
  if (!TRACKS.some((t) => t.id === S.track)) S.track = TRACKS[0].id; if (!(S.car >= 0 && S.car < MACHINES.length)) S.car = 0; if (!(S.lv >= 0 && S.lv < 3)) S.lv = 0; return S;
}
export const points = (S) => TRACKS.reduce((n, t) => n + S.md[t.id].reduce((a, b) => a + b, 0), 0) + MISSIONS.filter((m) => S.ms[m.id]).length * MP;
export const next = (S) => { const p = points(S); return ALL.find((x) => x.need > p) || null; };
// 이 차에 지금 쓸 수 있는 꾸미기. o 를 주면 아직 안 열린 것도 미리 볼 수 있어요
export function look(S, car, o) { const c = { ...(S.look[car] || {}), ...(o || {}) }, p = points(S), lv = {}; for (const k in LOOKS) { const x = LOOKS[k].find((q) => q.id === (c[k] || '')); if (x && x.lv && (o?.[k] !== undefined || x.need <= p)) Object.assign(lv, x.lv); } return lv; }
export const chosen = (S, car, k) => { const id = (S.look[car] || {})[k] || '', x = LOOKS[k].find((q) => q.id === id); return x && x.need <= points(S) ? id : ''; };
// 경기 한 판을 지켜보면서 미션과 메달을 세요
export class Watch {
  constructor(S, T, level, car) { this.S = S; this.T = T; this.level = level; this.car = car; this.before = points(S); this.done = []; this.n = { wall: 0, boost: 0, cut: 0, drone: 0 }; this.al = false; this.late = false; }
  give(id) { if (this.S.ms[id]) return; this.S.ms[id] = 1; const m = MISSIONS.find((x) => x.id === id); this.done.push(m); this.fresh = m; }
  // 방금 이룬 미션이 있으면 한 번 알려 줘요
  take() { const m = this.fresh; this.fresh = null; return m; }
  event(e, R) {
    const me = R.me, n = this.n; if (e.k === 'hit' && e.v === 'drone' && e.w === me && e.i !== me && ++n.drone >= 2) this.give('drone'); if (e.i !== me) return;
    if (e.k === 'start') this.give('start'); if (e.k === 'block') this.give('block'); if (e.k === 'wall') n.wall++; if (e.k === 'boost' && e.v === 3 && ++n.boost >= 3) this.give('boost');
    if (e.k === 'lap' && e.v === this.T.laps - 1) this.late = R.cars[me].rank > 1;
  }
  step(R) { const c = R.cars[R.me], T = this.T; if (c.path === 1) { if (!this.al && c.s < T.alley.len * .3) this.al = true; } else if (this.al) { this.al = false; if (c.s > T.sOut - 30 && ++this.n.cut >= 3) this.give('cut'); } }
  finish(R) {
    const S = this.S, c = R.cars[R.me], rank = R.result().findIndex((x) => x.c === c) + 1, id = this.T.data.id, m = Math.max(0, 4 - rank), old = S.md[id][this.level], best = !S.bt[id] || c.fin < S.bt[id], p0 = points(S); for (let i = 0; i <= this.level; i++) S.md[id][i] = Math.max(S.md[id][i], m); const up = points(S) - p0; // 어려운 단계에서 받은 메달은 쉬운 단계에도 채워져요
    if (best) S.bt[id] = c.fin;
    S.cars |= 1 << this.car; if (S.cars === (1 << MACHINES.length) - 1) this.give('all'); if (!this.n.wall && rank <= 3) this.give('clean'); if (this.late && rank === 1) this.give('last'); for (const q of MISSIONS) if (q.time && q.id === id && c.fin <= q.time) this.give(q.id);
    const p = points(S); return { rank, medal: m, up, isNew: m > old, best, done: this.done, pts: p, got: p - this.before, open: ALL.filter((x) => x.need > this.before && x.need <= p) };
  }
}
export { MP };
