// 화면 없이 경기를 여러 판 돌려 기록을 재요
//   node volt/tools/auto-race.js 100 1        보통 난이도 100판
//   node volt/tools/auto-race.js 100 1 ridge        노을 산길에서 (아무것도 안 쓰면 밤 도시)
//   node volt/tools/auto-race.js 100 1 ridge solo   차마다 혼자 달린 기록
import { buildTrack } from '../js/track.js'; import { TRACKS } from '../data/tracks.js'; import { MACHINES } from '../data/machines.js'; import { Race, rng } from '../js/race.js'; import { DT } from '../js/drive.js';
const n = +process.argv[2] || 100, lv = +(process.argv[3] ?? 1), solo = process.argv.includes('solo'), T = buildTrack(TRACKS.find((t) => process.argv.includes(t.id)) || TRACKS[0]), t0 = Date.now(), f = (x) => x.toFixed(1).padStart(6);
if (solo) { for (const m of MACHINES) { const R = new Race({ T, grid: [m], level: lv, seed: 7 }); let g = 0; while (!R.done && g++ < 18000) R.step(); const e = R.evs.reduce((o, x) => (o[x.k] = (o[x.k] || 0) + 1, o), {}); console.log(m.name.padEnd(6, '　'), f(R.cars[0].fin), (R.cars[0].laps || []).map((x, i, a) => f(x - (a[i - 1] || 0))).join(' '), JSON.stringify(e)); } process.exit(); }
const st = Object.fromEntries(MACHINES.map((m) => [m.id, { win: 0, pod: 0, sum: 0, time: 0, hit: 0, wall: 0, fall: 0, item: 0 }])); let lead = 0, stuck = 0, dnf = 0, last = []; const rnd = rng(99); let first = 0, lasts = 0;
for (let k = 0; k < n; k++) {
  const grid = MACHINES.slice(); for (let i = 7; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [grid[i], grid[j]] = [grid[j], grid[i]]; }
  const R = new Race({ T, grid, level: lv, seed: 1000 + k }), still = grid.map(() => 0); let g = 0, bad = false;
  while (!R.done && g++ < 60 * 180) { R.step(); if (R.t > 1) for (const c of R.cars) { still[c.i] = !c.fin && c.v < 3 ? still[c.i] + DT : 0; if (still[c.i] > 5) bad = true; } for (const e of R.take()) { const c = e.i >= 0 ? st[R.cars[e.i].id] : null; if (c && e.k === 'hit') c.hit++; if (c && e.k === 'wall') c.wall++; if (c && e.k === 'fall') c.fall++; if (c && e.k === 'use') c.item++; } }
  if (bad) stuck++; if (!R.done) dnf++; if (R.leadChange) lead++; const o = R.result(); o.forEach((x, i) => { const s = st[x.c.id]; if (!i) s.win++; if (i < 3) s.pod++; s.sum += i + 1; s.time += x.t; }); first += o[0].t; lasts += o[7].t;
}
console.log(`${n}판 · 난이도 ${lv} · ${((Date.now() - t0) / 1000).toFixed(1)}초 · 마지막 바퀴에 1위가 바뀐 판 ${lead} · 5초 넘게 멈춘 판 ${stuck} · 완주 못 한 판 ${dnf} · 1등 평균 ${(first / n).toFixed(1)}초 · 8등 평균 ${(lasts / n).toFixed(1)}초`);
console.log('머신        1위  3위안  평균등수  평균기록  맞음  벽   떨어짐 아이템'); for (const m of MACHINES) { const s = st[m.id]; console.log(m.name.padEnd(6, '　'), String(s.win).padStart(4), String(s.pod).padStart(5), (s.sum / n).toFixed(2).padStart(8), (s.time / n).toFixed(1).padStart(9), (s.hit / n).toFixed(1).padStart(6), (s.wall / n).toFixed(1).padStart(5), (s.fall / n).toFixed(2).padStart(6), (s.item / n).toFixed(1).padStart(6)); }
