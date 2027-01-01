// 사람처럼 모는 가상의 운전자로 난이도를 재요: 늦게 반응하고, 방향만 누르거나(초보) 드리프트 1단계까지 써요(익숙)
//   node volt/tools/auto-drive.js 24        여섯 가지 모두
//   node volt/tools/auto-drive.js 24 a0     하나만 (a 초보, b 익숙 · 0 쉬움, 1 보통, 2 어려움)
import { buildTrack } from '../js/track.js'; import city from '../data/track-city.js'; import { MACHINES } from '../data/machines.js'; import { Race, rng } from '../js/race.js'; import { level } from '../js/drive.js';
const n = +process.argv[2] || 24, T = buildTrack(city), cl = (v, a, b) => v < a ? a : v > b ? b : v;
const only = process.argv[3]; for (const kind of ['초보', '익숙']) for (let lv = 0; lv < 3; lv++) { if (only && only !== (kind === '초보' ? 'a' : 'b') + lv) continue; const rk = [], tm = [], ev = {}; for (let k = 0; k < n; k++) {
  const rnd = rng(k + 5), m = MACHINES[k % 8], o = MACHINES.filter((x) => x !== m); for (let i = 6; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } o.splice(5, 0, m);
  const R = new Race({ T, grid: o, me: 5, level: lv, seed: k + 70 }), c = R.cars[5], q = [], d = kind === '초보' ? 15 : 10; let g = 0, dr = false, it = 0;
  while (!R.done && g++ < 60 * 200) { const P = T.paths[c.path], s = c.s + 9 + c.v * .42, p = T.at(P, s, (rnd() - .5) * .4), a = Math.atan2(p.z - c.z, p.x - c.x) - c.a, e = Math.atan2(Math.sin(a), Math.cos(a)); q.push(e); const x = q.length > d ? q.shift() : 0; let st = Math.abs(x) < .035 ? 0 : cl(x * 7, -1, 1), b = false;
    if (kind === '초보') { st = Math.sign(st) * (Math.abs(st) > .3 ? 1 : 0); } else { const k1 = P.k[(c.hint + Math.round(c.v * .5)) % P.n] || 0; if (!dr && Math.abs(k1) > .009 && c.v > 32 && Math.abs(st) > .3 && Math.sign(st) === Math.sign(k1)) dr = true; if (dr && (level(c) >= 1 && Math.abs(k1) < .006 || !c.drift && R.t > 1 && Math.abs(k1) < .006 || level(c) >= 2)) dr = false; if (c.drift) { const k2 = 2 * Math.sin(x) / (9 + c.v * .42), f = k2 * c.v * c.v / (c.sp.lat * 1.42) * c.drift; st = cl((f - .6) / .52, -1, 1) * c.drift; } }
    it = c.item ? it + 1 : 0; R.step({ steer: st, drift: dr, brake: b, use: it > 90 }); for (const z of R.take()) if (z.i === 5) ev[z.k] = (ev[z.k] || 0) + 1 / n; }
  const r = R.result(); rk.push(r.findIndex((x) => x.c === c) + 1); tm.push(c.fin || 999); }
  const av = (a) => a.reduce((x, y) => x + y, 0) / a.length; console.log(kind, '난이도', lv, '평균 등수', av(rk).toFixed(1), '1등', rk.filter((x) => x === 1).length + '/' + n, '기록', av(tm).toFixed(1), '가장 빠름', Math.min(...tm).toFixed(1), ['wall', 'fall', 'hit', 'drift', 'boost', 'use'].map((k) => k + ' ' + (ev[k] || 0).toFixed(1)).join(' ')); }
