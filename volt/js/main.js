// 게임 시작과 흐름: 처음 화면 → 서킷 고르기 → 머신 선택 → 경기 → 결과. 계산은 1초에 60번, 그리기는 화면 속도에 맞춰요
import { TRACKS } from '../data/tracks.js';
import { MACHINES } from '../data/machines.js';
import { buildTrack } from './track.js';
import { Race, COUNT } from './race.js';
import { DT } from './drive.js';
import { UI } from './ui.js';
import { Sound } from './sound.js';
import { fix, look, points, LOOKS, Watch } from './goals.js';
import { visit, visitCar } from './visit.js';
const KEY = 'volt-save', ALL = TRACKS.map(buildTrack), S = fix(Object.assign({ car: 0, lv: 0, sound: true, music: true, q: 0 }, (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } })()));
let T = ALL.find((t) => t.data.id === S.track), W = null, G = null, pre = null; // W 미션 세기, G 전시장, pre 미리 보는 꾸미기
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch {} }, snd = new Sound(S.sound, S.music), test = new URLSearchParams(location.search).get('test') === '', dev = new URLSearchParams(location.search).has('test'); // ?test 는 확인 도구용
let stale = false, V = null, loading = null, R = null, paused = false, acc = 0, last = 0, endT = 0, slow = 0, frames = 0, autoQ = S.autoQ || 0, bad = 0, good = 0, raised = false, back = 0; // back: 일시정지를 풀고 3, 2, 1 을 세는 중에 남은 시간
const BACK = .7;
const guessQ = () => Math.min(innerWidth, innerHeight) < 540 ? 2 : 3, quality = () => S.q || autoQ || guessQ(), set = () => { ui.settings(S, pre); save(); }, wait = () => new Promise((f) => requestAnimationFrame(() => setTimeout(f))), style = (p) => look(S, MACHINES[S.car].id, p);
// 전시장에 지금 고른 차를 세워요
const stand = async () => { await load(); if (ui.scr !== 'select') return; if (!G) { const { Garage } = await import('./garage.js'); G ||= new Garage(V); } G.show(MACHINES[S.car].id, style(pre)); ui.el.select.classList.add('live'); };
// 3D 부분은 처음 화면을 보여 준 뒤에 불러와요
function load() { return loading ||= (async () => { const [{ View }] = await Promise.all([import('./view.js'), ...['italic 800 40px Barlow', '400 92px Gasoek'].map((f) => document.fonts?.load(f, 'VOLT 호텔').catch(() => {}))]); ui.loading(!ui.el.load.hidden, .25); const v = new View(document.getElementById('view'), T, quality()); await v.load((f) => ui.loading(!ui.el.load.hidden, f)); v.still = matchMedia('(prefers-reduced-motion: reduce)').matches; v.resize(innerWidth, innerHeight); V = v; seen(v); return v; })().catch((e) => { loading = null; console.error(e); visitCar({ car: -1, err: String(e?.message || e) }); throw e; }); }
// 접속 기록에 이 기기에서 차가 어떻게 그려지는지도 적어요
async function seen(v) { try { const g = v.r.getContext(), d = g.getExtension('WEBGL_debug_renderer_info'); visitCar({ car: (await import('./carmodel.js')).report.tier, q: v.q, gpu: String(g.getParameter(d ? d.UNMASKED_RENDERER_WEBGL : g.RENDERER)) }); } catch {} }
async function race() {
  pre = null; ui.clear(); paused = false; back = 0; snd.ready('race'); if (!V) { ui.loading(true, .1); try { await load(); } catch { ui.loading(true, 0, navigator.onLine === false ? '인터넷 연결을 확인해 주세요' : '이 기기에서 3D 화면을 열지 못했어요'); return; } }
  // 자동으로 낮춘 화질은 20초 넘게 부드러웠으면 한 단계 올려 봐요. 올려서 다시 느려지면 사흘 동안은 그대로 둬요
  if (!S.q && autoQ && good > 7 && Date.now() > (S.wait || 0)) { autoQ = S.autoQ = autoQ + 1 >= guessQ() ? 0 : autoQ + 1; raised = true; save(); } good = bad = 0; if (V.q !== quality()) V.setQuality(quality());
  if (V.T !== T) { ui.loading(true, .6); await wait(); V.setTrack(T); ui.loading(true, .9); await wait(); } ui.setTrack(T);
  const o = MACHINES.filter((_, i) => i !== S.car); for (let i = o.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } o.splice(5, 0, MACHINES[S.car]);
  R = new Race({ T, grid: o, me: 5, level: S.lv, seed: (Math.random() * 1e9) | 0 }); W = new Watch(S, T, S.lv, S.car); endT = 0; acc = 0; V.setRace(R, 5, style()); ui.startRace(R); ui.show('hud'); ui.loading(false); V.frame(0, 1); last = performance.now(); slow = frames = 0; snd.music('race', () => R.t + COUNT); // 곡의 첫 박이 출발 신호와 딱 맞아요
}
const act = {
  click: () => snd.click(), title: () => { if (stale) return location.reload(); R = null; snd.quiet(); snd.music('menu'); ui.show('title'); set(); }, 
  tracks: () => { if (stale) return location.reload(); R = null; pre = null; snd.quiet(); snd.music('menu'); ui.show('tracks'); set(); load().catch(() => {}); }, track: (i) => { S.track = TRACKS[i].id; T = ALL[i]; set(); },
  select: () => { if (stale) return location.reload(); R = null; pre = null; snd.quiet(); snd.music('menu'); snd.ready('race'); ui.show('select'); set(); stand().catch(() => {}); }, race,
  // 열린 꾸미기는 바로 입히고, 잠긴 것은 미리 보기만 해요
  look: (k, id) => { const x = LOOKS[k].find((q) => q.id === id), c = MACHINES[S.car].id; if (x.need <= points(S)) { (S.look[c] ||= {})[k] = id; pre = null; } else pre = { [k]: id }; set(); if (ui.scr === 'select') stand().catch(() => {}); },
  peek: () => { const p = pre; pre = null; set(); if (p) stand().catch(() => {}); }, hold: (v) => { if (G) G.hold = v; }, spin: (dx) => G?.drag(dx),
  car: (i) => { S.car = i; pre = null; set(); stand().catch(() => {}); }, level: (i) => { S.lv = i; set(); }, sound: (v, m) => { S.sound = v ?? !S.sound; if (m !== undefined) { S.music = m; snd.setMusic(m); } snd.set(S.sound); set(); }, keep: () => save(), quality: (i) => { S.q = i ? 4 - i : 0; autoQ = S.autoQ = 0; set(); if (V && V.q !== quality()) { V.setQuality(quality()); V.frame(0, 1); } },
  // 풀 때는 3, 2, 1 을 세고 나서 달려요. 세는 동안 다시 누르면 도로 멈춰요
  pause: (v) => { if (ui.scr !== 'hud' || !R || R.done) return; const held = paused && !back; v ??= !held; if (v === held) return; if (v) { paused = true; back = 0; ui.count(0); ui.clear(); snd.quiet(); snd.dim(true); } else if (R.t > 0 && !test) { back = BACK * 3; ui.count(3); snd.event({ k: 'count', i: -1 }, R); } else go(); ui.dialog('pause', v); last = performance.now(); },
};
function go() { paused = false; back = 0; ui.count(0); snd.dim(false); last = performance.now(); acc = 0; }
const ui = new UI(ALL, act); ui.setTrack(T); ui.show('title'); set(); snd.track = 'menu';
function step() { for (const c of R.cars) { const o = c.o || (c.o = {}); o.x = c.x; o.y = c.y; o.z = c.z; o.a = c.a; } const I = ui.read(); R.step(I); I.use = false; for (const e of R.take()) { V.event(e); ui.event(e, R); snd.event(e, R); W.event(e, R); if (e.k === 'lap' && e.i === R.me && e.v === T.laps - 1) snd.tempo(1.06); } W.step(R); const m = W.take(); if (m) { ui.toast('미션 완료: ' + m.t, false, 2.6); save(); } }
function finish() { const g = W.finish(R); save(); snd.quiet(); snd.music('menu'); V.mode = 'orbit'; ui.result(R, g); ui.show('result'); }
function tick(now) {
  requestAnimationFrame(tick); const dt = Math.min(.1, (now - last) / 1000); last = now; if (ui.scr === 'select' && G && V) { G.frame(dt, ui.box()); return; } if (!R || !V || ui.scr === 'title' || ui.scr === 'tracks' || ui.scr === 'select') return; if (paused) { if (back > 0) { const n = Math.ceil(back / BACK); back = Math.max(0, back - dt); const m = Math.ceil(back / BACK); if (!m) go(); else if (m !== n) { ui.count(m); snd.event({ k: 'count', i: -1 }, R); } } return; }
  acc = Math.min(acc + dt, DT * 8); while (acc >= DT) { step(); acc -= DT; } const c = R.cars[R.me]; V.frame(dt, acc / DT, R); if (ui.scr === 'hud') { ui.frame(R, dt); snd.drive(R, c); }
  if (R.done && ui.scr === 'hud') { endT += dt; if (endT > 1.9) finish(); }
  // 느리면 화질을 한 단계 낮춰요 (자동일 때만)
  if (ui.scr === 'hud' && R.t > 1 && !test) { frames++; slow += dt; if (slow > 2.5) { const fps = frames / slow; slow = frames = 0; good = fps > 54 ? good + 1 : 0; bad = fps < (V.q === 3 ? 45 : 33) ? bad + 1 : 0; if (!S.q && V.q > 1 && (bad > 1 || bad && fps < 24)) { autoQ = S.autoQ = V.q - 1; if (raised) { raised = false; S.wait = Date.now() + 3 * 864e5; } bad = good = 0; save(); V.setQuality(autoQ); } } }
}
addEventListener('resize', () => V && (V.resize(innerWidth, innerHeight), paused && R && V.frame(0, 1))); document.addEventListener('visibilitychange', () => { if (document.hidden) { act.pause(true); snd.hush(true); } else { snd.hush(false); last = performance.now(); } });
for (const k of ['pointerdown', 'keydown', 'touchend']) addEventListener(k, () => snd.unlock(), { passive: true });
matchMedia('(orientation: portrait) and (pointer: coarse)').addEventListener?.('change', (e) => e.matches && act.pause(true));
visit(); snd.ready('menu'); if (!test) requestAnimationFrame((t) => { last = t; tick(t); }); setTimeout(() => load().catch(() => {}), 400);
if (dev) window.volt = { S, DT, place: (await import('./drive.js')).place, step, ui, act, get T() { return T; }, get G() { return G; }, get W() { return W; }, get R() { return R; }, get V() { return V; }, load, go(sec, f) { const n = Math.round(sec * 60); for (let i = 0; i < n && R; i++) { f?.(R, ui, i); if (i >= n - 45) { for (const c of R.cars) c.o = null; } const I = ui.read(), q = V.render; R.step(I); I.use = false; for (const e of R.take()) { V.event(e); ui.event(e, R); W.event(e, R); } W.step(R); W.take(); V.render = () => {}; if (i >= n - 60) V.frame(DT, 1); V.render = q; ui.frame(R, DT); } V.frame(0, 1); }, end() { finish(); V.frame(.016, 1); } };
// 주소 끝에 ?info 를 붙이면 기기 정보를 보여 줘요 (차가 안 보이는 기기가 있을 때 이 화면을 찍어서 원인을 찾아요)
if (new URLSearchParams(location.search).has('info')) { const e = document.body.appendChild(document.createElement('pre')), er = []; e.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:99;margin:0;padding:8px 10px;max-width:70vw;white-space:pre-wrap;font:12px/1.4 monospace;color:#fff;background:#000c;pointer-events:none'; const ce = console.error; console.error = (...a) => { er.push(a.map(String).join(' ').replace(/\s+/g, ' ').slice(0, 300)); ce(...a); }; addEventListener('error', (x) => er.push(x.message)); const car = (await import('./carmodel.js')).report, ver = (await globalThis.caches?.keys().catch(() => []))?.filter((k) => k.startsWith('volt-')).join(' ');
  setInterval(() => { const g = V?.r.getContext(), d = g?.getExtension('WEBGL_debug_renderer_info'); e.textContent = `${ver || 'volt'} q${V?.q ?? '-'} ${innerWidth}x${innerHeight}@${devicePixelRatio}\n${g ? g.getParameter(d ? d.UNMASKED_RENDERER_WEBGL : g.RENDERER) : 'GL -'}\ncar ${car.tier} [${car.log.join(', ')}] lost ${V?.losts || 0} half ${g ? !!g.getExtension('EXT_color_buffer_float') + '/' + !!g.getExtension('EXT_color_buffer_half_float') : '-'}\n${navigator.userAgent}\n${er.slice(0, 4).join('\n')}`; }, 1000); }
if ('serviceWorker' in navigator && /^https:$/.test(location.protocol)) { const had = navigator.serviceWorker.controller; navigator.serviceWorker.register('sw.js').catch(() => {}); navigator.serviceWorker.addEventListener('controllerchange', () => { if (!had) return; if (ui.scr === 'hud' || ui.scr === 'result') stale = true; else location.reload(); }); } // 새 버전을 받으면 바로 바꿔요. 경기 중이면 끝나고 나올 때 바꿔서, 옛 파일과 새 파일이 섞이지 않아요
