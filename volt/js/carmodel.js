// 차 모델: 계산식으로 만든 서로 다른 차 8대 (tools/cars/ 에서 만들어요). 유리 · 카본 · 무늬 · 문 틈은 차를 만든 계산식(carpaint.js)으로 픽셀마다 정해서 가까이 봐도 또렷해요
import * as T3 from '../lib/three.js';
import { PAINT } from './carpaint.js';
let META = null, BIN = null, NUM = null, TIER = 0; const geo = {};
// 차를 그리는 방식(TIER). 0: 칠을 픽셀마다 계산해서 가장 또렷해요. 1: 점마다 칠해 둔 색 + 주변 빛. 2: 빛까지 미리 칠해 둔 색이라 어떤 기기에서도 보여요.
// 그래픽칩에 따라 0 이 아무 말 없이 안 그려지는 기기가 있어서, 시작할 때 checkCars 가 몰래 그려 보고 안 보이면 다음 방식으로 바꿔요
export async function loadCars(base = '') { const [j, b] = await Promise.all([fetch(base + 'assets/cars.json').then((r) => r.json()), fetch(base + 'assets/cars.bin').then((r) => r.arrayBuffer())]); META = j; BIN = b; NUM = await new T3.TextureLoader().loadAsync(base + 'assets/num.png'); NUM.colorSpace = T3.SRGBColorSpace; NUM.anisotropy = 4; }
function build(g, body) {
  const q = new Int16Array(BIN, g.p, g.n * 4), p = new Float32Array(g.n * 3); for (let i = 0; i < g.n; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = q[i * 4 + k] / 8000;
  const o = new T3.BufferGeometry(); o.setAttribute('position', new T3.BufferAttribute(p, 3)); const nq = new Int8Array(BIN, g.nn, g.n * 4), nf = new Float32Array(g.n * 3); for (let i = 0; i < g.n; i++) for (let k = 0; k < 3; k++) nf[i * 3 + k] = nq[i * 4 + k] / 127; o.setAttribute('normal', new T3.BufferAttribute(nf, 3)); // 3바이트씩 끊은 값은 못 읽는 기기가 있어요
  if (body) { o.setAttribute('e1', new T3.BufferAttribute(new Int16Array(BIN, g.e1, g.n * 2), 2, true)); } else o.setAttribute('mid', new T3.BufferAttribute(new Float32Array(new Uint8Array(BIN, g.m, g.n * 4).filter((_, i) => i % 4 === 0)), 1));
  o.setIndex(new T3.BufferAttribute(new Uint16Array(BIN, g.idx, g.i), 1)); return o;
}
function geos(id) { if (geo[id]) return geo[id]; const m = META.find((x) => x.id === id), r = { m }; for (const l of ['hi', 'lo']) { r[l] = {}; for (const k of ['body', 'parts', 'wf', 'wr']) r[l][k] = build(m[l][k], k === 'body'); r[l].fl = m[l].wf.loc; r[l].rl = m[l].wr.loc; } return (geo[id] = r); }
const lin = (h) => new T3.Color(h);
// 아주 밝은 반사점이 화면을 하얗게 번지게 하지 않도록 밝기를 막아요
const CAP = ['#include <opaque_fragment>', 'outgoingLight = clamp(outgoingLight, vec3(0.), vec3(9.));\n#include <opaque_fragment>'];
const LAMP = `totalEmissiveRadiance += diffuseColor.rgb * vec3(.86,.93,1.) * uLamp * max(0., dot(normal, uUp));`;
// 카메라에 가까운 차는 유리처럼 비쳐 보여요: 한 점을 네 칸으로 나눠 그리는 기능(안티에일리어싱)으로 몇 칸만 칠해요. 점무늬로 흐리면 망사처럼 보여요
const SEE = ['#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.a = uFade;'];
const see = (m, U) => { const gl = (r, on) => { if (U.uFade.value < .99) { const g = r.getContext(); g[on ? 'enable' : 'disable'](g.SAMPLE_ALPHA_TO_COVERAGE); } }; m.onBeforeRender = (r) => gl(r, true); m.onAfterRender = (r) => gl(r, false); return m; };
function bodyMat(m, i, U, phys, look) {
  const L = { ...m.lv, ...look }, M = phys ? new T3.MeshPhysicalMaterial({ color: '#fff', metalness: .5, roughness: .3, clearcoat: 1, clearcoatRoughness: .04 }) : new T3.MeshStandardMaterial({ color: '#fff', metalness: .5, roughness: .22 });
  const u = { ...U, uA: { value: lin(L.base) }, uB: { value: lin(L.two || L.base) }, uS: { value: lin(L.stripe || '#F4F6F8') }, uMR: { value: new T3.Vector2(L.met ?? .55, L.rough ?? .27) }, uNum: { value: NUM }, uNC: { value: new T3.Vector4(...lin(L.stripe || '#fff').toArray(), look?.stripe && !m.lv.numbg ? 1 : look?.stripe && m.id === 'graphite' ? 2 : 0) }, uCar: { value: i }, uNP: { value: new T3.Vector4(...m.np) }, uSA: { value: new T3.Vector4(...m.st.a) }, uSM: { value: [...m.st.am, ...m.st.b, ...m.st.bm] }, uTile: { value: new T3.Vector2((i % 4) / 4, 1 - (Math.floor(i / 4) + 1) / 2) } };
  M.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 e1; varying vec2 vE; varying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvE = e1 * .5; vP = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec2 vE; varying vec3 vP; uniform int uCar; uniform vec4 uNP, uSA, uNC; uniform float uSM[10]; uniform vec3 uA, uB, uS, uUp; uniform vec2 uMR, uTile; uniform sampler2D uNum; uniform float uLamp, uFade; float gR, gM, gC, gG;
float aa(float d){ float w = max(fwidth(d), 1e-4); return smoothstep(-w, w, d); }
// 줄무늬: 점 사이를 어림하지 않고 여기서 바로 계산해서 또렷해요 (뜻은 tools/cars/shape.py 의 ST)
float stripe(float t, vec3 p){ float x = abs(p.x), q = t - uSA.x; if (uSA.w > 0.) q = mod(q, uSA.w) - uSA.w * .5; float y0 = uSM[3], y1 = uSM[4], k = y0 < y1 ? min(p.z - y0, y1 - p.z) : max(y1 - p.z, p.z - y0);
  float d = min(min(uSA.z - abs(abs(q) - uSA.y), x - uSM[0]), min(min(p.y - uSM[1], uSM[2] - p.y), k)); return max(d, min(min(uSM[6] - abs(x - uSM[5]), p.y - uSM[7]), min(p.z - uSM[8], uSM[9] - p.z))); }
float gap(float d){ float w = max(fwidth(d), 6e-4); return 1. - smoothstep(.0016 + w * .2, .0026 + w, abs(d)); }`)
      .replace('#include <color_fragment>', `
float ax = abs(vP.x), glass_, carb_, dark_, two_, st_, g1_, g2_, g3_; { float x = ax, y = vP.z, z = vP.y, ex = vE.x, au = vE.y; ${PAINT} }
vec3 c = mix(mix(uA, uB, aa(two_)), uS, aa(stripe(st_, vP)));
{ vec2 q = vec2((vP.z - uNP.x) * sign(-vP.x), vP.y - uNP.y) / uNP.z + .5, k = clamp(q, .012, .988); vec4 n = texture2D(uNum, uTile + vec2(k.x * .25, k.y * .5)); vec3 o = n.rgb / max(n.a, .01); if (uNC.w > 0.) o = uNC.w < 1.5 ? uNC.rgb : mix(vec3(.004), uNC.rgb, clamp(o.g * 1.15, 0., 1.)); if (ax > uNP.w && k == q) c = mix(c, o, n.a * step(.01, n.a)); }
c = mix(c, vec3(.004), max(gap(g1_), max(gap(g2_), gap(g3_)))); gM = uMR.x; gR = uMR.y; gC = 1.;
float cb = aa(carb_), gl = aa(glass_), dk = aa(dark_); vec2 w = floor((vP.xz + vP.yx * .7) * 55.); float ck = mod(w.x + w.y, 2.);
c = mix(c, vec3(.008 + .016 * ck), cb); gM = mix(gM, .0, cb); gR = mix(gR, .3 + .15 * ck, cb);
c = mix(c, vec3(.005, .006, .008), gl); gM = mix(gM, .0, gl); gR = mix(gR, .05, gl); c = mix(c, vec3(.005), dk); gR = mix(gR, .8, dk); gM = mix(gM, 1., dk); gC = 1. - dk; gG = gl;
diffuseColor.rgb = c;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gR;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = gM;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + LAMP);
    // 평평한 면에 조명이 통째로 비쳐도 번쩍이지 않게: 밝기가 무릎(kn)을 넘으면 천천히만 올라가요. 유리는 더 낮게
    s.fragmentShader = s.fragmentShader.replace(CAP[0], `outgoingLight = clamp(outgoingLight, vec3(0.), vec3(9.)); { float lm = max(outgoingLight.r, max(outgoingLight.g, outgoingLight.b)), kn = mix(.75, .22, gG), top = mix(1.5, .30, gG), ov = max(lm - kn, 0.); outgoingLight *= (min(lm, kn) + top * ov / (ov + top)) / max(lm, .001); }\n${CAP[0]}`);
    s.fragmentShader = s.fragmentShader.replace(...SEE);
    if (phys) s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.clearcoat *= gC;'); // 구멍 안은 반짝이지 않게
  };
  M.customProgramCacheKey = () => 'body' + phys; return M;
}
function partMat(m, U, look) {
  const L = { ...m.lv, ...look }, c = [['#0B0B0D', 0, .7], [L.ring || L.base, .3, .35], [L.rim || '#2A2D33', .95, .28], [L.lip || '#8B9099', 1, .22], ['#55585E', 1, .35], [L.cal || '#D9A017', .2, .35], ['#0B0C0F', .0, .32], ['#000', 0, .5], ['#000', 0, .5], ['#000', 0, .5], [L.base, L.met ?? .55, L.rough ?? .27], ['#08090C', 0, .05]], M = // 재료: 0 타이어 1 포인트 색 2 휠 3 테두리 4 금속 5 캘리퍼 6 카본 7 바닥불 8 전조등 9 후미등 10 차 색 11 유리
    new T3.MeshStandardMaterial({ color: '#fff', side: T3.DoubleSide });
  const u = { ...U, uC: { value: c.map((x) => lin(x[0])) }, uP: { value: c.map((x) => new T3.Vector2(x[1], x[2])) }, uLed: { value: lin(L.led || '#7FE3FF') } };
  M.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float mid; varying float vM;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvM = mid;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vM; uniform vec3 uC[12]; uniform vec2 uP[12]; uniform vec3 uLed, uUp; uniform float uLamp, uTail, uGlow, uFade;')
      .replace('#include <color_fragment>', 'int k = int(vM + .5); diffuseColor.rgb = uC[k];').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = uP[k].y;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = uP[k].x;')
      .replace('#include <emissivemap_fragment>', `${LAMP}\nif (k == 7) totalEmissiveRadiance = uLed * 6. * uGlow; if (k == 8) totalEmissiveRadiance = vec3(.82, .93, 1.) * 14. * uGlow; if (k == 9) totalEmissiveRadiance = vec3(1., .03, .04) * uTail;`).replace(...CAP).replace(...SEE);
  };
  M.customProgramCacheKey = () => 'part'; return M;
}
// ── 단순한 방식 (TIER 1 · 2) ──
// 칠 계산식(GLSL)을 그대로 자바스크립트로 바꿔서 점마다 무슨 칠인지 정해요: 0 차 색 1 두 번째 색 2 줄무늬 3 카본 4 유리 5 구멍
let PF = null; const cls = new WeakMap();
function paintOf(o, m, i) {
  if (cls.has(o)) return cls.get(o); PF ||= new Function('uCar', 'x', 'y', 'z', 'ex', 'au', 'let glass_, carb_, dark_, two_, st_, g1_, g2_, g3_; ' + PAINT.replace(/\bfloat /g, 'const ').replace(/\b(abs|min|max|sqrt|pow)\(/g, 'Math.$1(') + ' return [glass_, carb_, dark_, two_, st_];');
  const P = o.attributes.position.array, E = o.attributes.e1.array, n = P.length / 3, r = new Uint8Array(n), A = m.st.a, M = [...m.st.am, ...m.st.b, ...m.st.bm], { abs, min, max } = Math;
  for (let v = 0; v < n; v++) { const px = P[v * 3], py = P[v * 3 + 1], pz = P[v * 3 + 2], x = abs(px), [gl, cb, dk, tw, t] = PF(i, x, pz, py, E[v * 2] / 65534, E[v * 2 + 1] / 65534); let q = t - A[0]; if (A[3] > 0) q = ((q % A[3]) + A[3]) % A[3] - A[3] / 2; const k = M[3] < M[4] ? min(pz - M[3], M[4] - pz) : max(M[4] - pz, pz - M[3]), st = max(min(A[2] - abs(abs(q) - A[1]), x - M[0], py - M[1], M[2] - py, k), min(M[6] - abs(x - M[5]), py - M[7], pz - M[8], M[9] - pz)); r[v] = dk > 0 ? 5 : gl > 0 ? 4 : cb > 0 ? 3 : st > 0 ? 2 : tw > 0 ? 1 : 0; }
  cls.set(o, r); return r;
}
function tint(o, pal, kind) { // 색을 점에 칠해요. 빛나는 부분(pal 의 네 번째 값)은 빛을 안 받는 재료로 따로 묶어요
  const g = new T3.BufferGeometry(), P = o.attributes.position, N = o.attributes.normal, n = P.count, c = new Float32Array(n * 3), on = (v) => pal[kind[v]][3]; g.setAttribute('position', P); g.setAttribute('normal', N);
  for (let v = 0; v < n; v++) { const q = pal[kind[v]], y = N.array[v * 3 + 1], k = TIER < 2 || q[3] ? 1 : .34 + .62 * Math.max(0, y) + .14 * Math.abs(N.array[v * 3 + 2]), h = TIER < 2 || q[3] ? 0 : .035 * Math.max(0, y) ** 3; for (let j = 0; j < 3; j++) c[v * 3 + j] = q[j] * k + h; }
  g.setAttribute('color', new T3.BufferAttribute(c, 3)); const ix = o.index.array, a = [], b = []; for (let i = 0; i < ix.length; i += 3) (on(ix[i]) ? b : a).push(ix[i], ix[i + 1], ix[i + 2]); g.setIndex(a.concat(b)); g.addGroup(0, a.length, 0); g.addGroup(a.length, b.length, 1); return g;
}
function plain(G, i, look) {
  const m = G.m, L = { ...m.lv, ...look }, k = (h, e = 0) => { const c = lin(h); return [c.r * (e || 1), c.g * (e || 1), c.b * (e || 1), e > 0]; }, flat = new T3.MeshBasicMaterial({ vertexColors: true, side: T3.DoubleSide }), mat = [TIER < 2 ? new T3.MeshStandardMaterial({ vertexColors: true, metalness: .35, roughness: .32, side: T3.DoubleSide }) : flat, flat], all = [];
  const body = [k(L.base), k(L.two || L.base), k(L.stripe || '#F4F6F8'), k('#15171B'), k('#0E1116'), k('#050505')], part = [k('#15161A'), k(L.ring || L.base), k(L.rim || '#2A2D33'), k(L.lip || '#8B9099'), k('#55585E'), k(L.cal || '#D9A017'), k('#15171B'), k(L.led || '#7FE3FF', 2.5), k('#E6F2FF', 4), k('#FF2A30', 3), k(L.base), k('#0E1116')];
  return { mat, geo: (o, isBody) => { const g = tint(o, isBody ? body : part, isBody ? paintOf(o, m, i) : o.attributes.mid.array); all.push(g); return g; }, dispose: () => { for (const g of all) g.dispose(); flat.dispose(); mat[0].dispose(); } };
}
// 차 한 대. r 은 앞 · 뒤 바퀴 반지름, flame 은 불꽃이 나오는 곳. hi 는 가까울 때, lo 는 멀 때와 바닥에 비칠 때
export function makeCar(id, idx, { phys = true, look = {} } = {}) { // look: 꾸미기로 바꾼 색 값 (js/goals.js)
  const G = geos(id), U = { uLamp: { value: 0 }, uTail: { value: 7 }, uGlow: { value: 1 }, uFade: { value: 1 }, uUp: { value: new T3.Vector3(0, 1, 0) } }, root = new T3.Group(), tilt = new T3.Group(), easy = TIER ? plain(G, idx, look) : null, bm = easy ? easy.mat : bodyMat(G.m, idx, U, phys, look), pm = easy ? easy.mat : partMat(G.m, U, look), sets = {}, sh = (o, b) => easy ? easy.geo(o, b) : o, M = (g, m) => easy ? new T3.Mesh(g, m) : see(new T3.Mesh(g, m), U); root.add(tilt);
  for (const l of ['hi', 'lo']) {
    const g = new T3.Group(), ws = [], wg = { wf: sh(G[l].wf), wr: sh(G[l].wr) }; g.add(M(sh(G[l].body, true), bm), M(sh(G[l].parts), pm)); tilt.add(g);
    for (const [k, loc] of [['wf', G[l].fl], ['wr', G[l].rl]]) for (const s of [-1, 1]) { const st = new T3.Group(), w = M(wg[k], pm); st.position.set(s * loc[0], loc[1], loc[2]); st.rotation.y = s > 0 ? Math.PI : 0; st.add(w); root.add(st); ws.push({ st, w, s, f: k === 'wf', l }); st.userData.l = l; }
    sets[l] = { g, ws };
  }
  const car = { root, tilt, U, sets, near: easy ? .5 : .04, spin: 0, lod: '', r: [G.hi.fl[1], G.hi.rl[1]], flame: G.m.fl };
  car.setLod = (l) => { // 카메라 0번 층 = 화면, 1번 층 = 바닥에 비치는 모습
    if (car.lod === l) return; car.lod = l; for (const q of ['hi', 'lo']) { const on = q === l; for (const o of [sets[q].g, ...sets[q].ws.map((w) => w.st)]) o.traverse((x) => { x.layers.disableAll(); if (on) x.layers.enable(0); if (q === 'lo') x.layers.enable(1); }); }
  };
  car.wheels = (run, steer) => { for (const q of ['hi', 'lo']) for (const w of sets[q].ws) { const rot = run / car.r[w.f ? 0 : 1] % 6.2832; w.w.rotation.x = w.s > 0 ? rot : -rot; if (w.f) w.st.rotation.y = (w.s > 0 ? Math.PI : 0) - steer * .34; } };
  car.setLod('hi'); car.dispose = () => { if (easy) return easy.dispose(); bm.dispose(); pm.dispose(); }; return car;
}
export const carMeta = (id) => META.find((m) => m.id === id);

// ── 이 기기에서 차가 정말 보이는지 확인 ──
// 작은 그림(48×32)에 몸통과 부품을 따로 그려서, 차가 차지한 칸 수와 밝기를 세요. 그리다가 꺼진 적이 여러 번 있으면 처음부터 단순한 방식으로 시작해요
const KEY = 'volt-car', get = () => { try { return +localStorage.getItem(KEY) || 0; } catch { return 0; } }, put = (n) => { try { localStorage.setItem(KEY, n); } catch {} };
export const report = { tier: 0, log: [] };
function seen(r, env, phys, what) {
  const W = 48, H = 32, s = new T3.Scene(), rt = new T3.WebGLRenderTarget(W, H), cam = new T3.PerspectiveCamera(30, W / H, .5, 40), car = makeCar('crimson', 0, { phys }), px = new Uint8Array(W * H * 4), old = r.getClearColor(new T3.Color()), oa = r.getClearAlpha(); let n = 0, sum = 0;
  s.environment = env; s.environmentIntensity = 6; s.add(new T3.HemisphereLight(0, 0, 0), new T3.DirectionalLight(0, 0), car.root); car.U.uLamp.value = 0; car.U.uTail.value = 0; car.U.uGlow.value = 0; cam.position.set(5, 3, -7); cam.lookAt(0, .5, 0); const [b, p] = car.sets.hi.g.children; b.visible = what === 'body'; p.visible = !b.visible; for (const w of car.sets.hi.ws) w.st.visible = !b.visible;
  r.setClearColor(0, 0); r.setRenderTarget(rt); r.clear(); r.render(s, cam); r.readRenderTargetPixels(rt, 0, 0, W, H, px); r.setRenderTarget(null); r.setClearColor(old, oa); for (let i = 0; i < px.length; i += 4) if (px[i + 3] > 127) { n++; sum += Math.max(px[i], px[i + 1], px[i + 2]); }
  car.dispose(); rt.dispose(); const o = { n, lum: n ? Math.round(sum / n) : 0 }, ok = what === 'body' ? n > BODY[0] && o.lum > BODY[1] : n > PART[0] && o.lum > PART[1]; report.log.push(`${TIER}${phys ? 'p' : 's'} ${what} ${n}/${o.lum}${ok ? '' : ' X'}`); return ok;
}
const BODY = [120, 20], PART = [120, 14]; // 칸 수와 밝기. 잘 보이는 기기는 몸통 204칸 · 밝기 60 이상, 부품 202칸 · 45 이상이에요
export function checkCars(r, env, phys) {
  const was = get(); put(was + 1); TIER = was > 3 ? 2 : was > 1 ? 1 : 0; try { while (TIER < 2 && !(seen(r, env, phys, 'body') && seen(r, env, phys, 'part'))) TIER++; } catch (e) { console.error(e); TIER = 2; } put(was); report.tier = TIER; return TIER;
}
export const stumble = () => put(get() + 1), steady = () => { if (get() < 2) put(0); }; // 시작하자마자 그래픽이 꺼졌으면 세어 두고, 한동안 멀쩡하면 지워요
export const forceTier = (n) => { TIER = report.tier = n; }; // 확인 도구용
