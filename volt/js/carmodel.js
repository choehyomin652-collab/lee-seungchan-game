// 차 모델: 계산식으로 만든 서로 다른 차 8대 (tools/cars/ 에서 만들어요). 유리 · 카본 · 무늬 · 문 틈은 차를 만든 계산식(carpaint.js)으로 픽셀마다 정해서 가까이 봐도 또렷해요
import * as T3 from '../lib/three.js';
import { PAINT } from './carpaint.js';
let META = null, BIN = null, NUM = null; const geo = {};
export async function loadCars(base = '') { const [j, b] = await Promise.all([fetch(base + 'assets/cars.json').then((r) => r.json()), fetch(base + 'assets/cars.bin').then((r) => r.arrayBuffer())]); META = j; BIN = b; NUM = await new T3.TextureLoader().loadAsync(base + 'assets/num.png'); NUM.colorSpace = T3.SRGBColorSpace; NUM.anisotropy = 4; }
function build(g, body) {
  const q = new Int16Array(BIN, g.p, g.n * 4), p = new Float32Array(g.n * 3); for (let i = 0; i < g.n; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = q[i * 4 + k] / 8000;
  const o = new T3.BufferGeometry(); o.setAttribute('position', new T3.BufferAttribute(p, 3)); o.setAttribute('normal', new T3.BufferAttribute(new Int8Array(BIN, g.nn, g.n * 4).filter((_, i) => i % 4 !== 3), 3, true));
  if (body) { o.setAttribute('e1', new T3.BufferAttribute(new Int16Array(BIN, g.e1, g.n * 2), 2, true)); } else o.setAttribute('mid', new T3.BufferAttribute(new Float32Array(new Uint8Array(BIN, g.m, g.n * 4).filter((_, i) => i % 4 === 0)), 1));
  o.setIndex(new T3.BufferAttribute(new Uint16Array(BIN, g.idx, g.i), 1)); return o;
}
function geos(id) { if (geo[id]) return geo[id]; const m = META.find((x) => x.id === id), r = { m }; for (const l of ['hi', 'lo']) { r[l] = {}; for (const k of ['body', 'parts', 'wf', 'wr']) r[l][k] = build(m[l][k], k === 'body'); r[l].fl = m[l].wf.loc; r[l].rl = m[l].wr.loc; } return (geo[id] = r); }
const lin = (h) => new T3.Color(h);
// 아주 밝은 반사점이 화면을 하얗게 번지게 하지 않도록 밝기를 막아요
const CAP = ['#include <opaque_fragment>', 'outgoingLight = clamp(outgoingLight, vec3(0.), vec3(9.));\n#include <opaque_fragment>'];
const LAMP = `totalEmissiveRadiance += diffuseColor.rgb * vec3(.86,.93,1.) * uLamp * max(0., dot(normal, uUp));`;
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
if (uFade < .99 && fract(52.98 * fract(dot(floor(gl_FragCoord.xy), vec2(.0671, .00584)))) > uFade) discard;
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
      .replace('#include <color_fragment>', 'if (uFade < .99 && fract(52.98 * fract(dot(floor(gl_FragCoord.xy), vec2(.0671, .00584)))) > uFade) discard;\nint k = int(vM + .5); diffuseColor.rgb = uC[k];').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = uP[k].y;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = uP[k].x;')
      .replace('#include <emissivemap_fragment>', `${LAMP}\nif (k == 7) totalEmissiveRadiance = uLed * 6. * uGlow; if (k == 8) totalEmissiveRadiance = vec3(.82, .93, 1.) * 14. * uGlow; if (k == 9) totalEmissiveRadiance = vec3(1., .03, .04) * uTail;`).replace(...CAP);
  };
  M.customProgramCacheKey = () => 'part'; return M;
}
// 차 한 대. r 은 앞 · 뒤 바퀴 반지름, flame 은 불꽃이 나오는 곳. hi 는 가까울 때, lo 는 멀 때와 바닥에 비칠 때
export function makeCar(id, idx, { phys = true, look = {} } = {}) { // look: 꾸미기로 바꾼 색 값 (js/goals.js)
  const G = geos(id), U = { uLamp: { value: 0 }, uTail: { value: 7 }, uGlow: { value: 1 }, uFade: { value: 1 }, uUp: { value: new T3.Vector3(0, 1, 0) } }, root = new T3.Group(), tilt = new T3.Group(), bm = bodyMat(G.m, idx, U, phys, look), pm = partMat(G.m, U, look), sets = {}; root.add(tilt);
  for (const l of ['hi', 'lo']) {
    const g = new T3.Group(), ws = []; g.add(new T3.Mesh(G[l].body, bm), new T3.Mesh(G[l].parts, pm)); tilt.add(g);
    for (const [k, loc] of [['wf', G[l].fl], ['wr', G[l].rl]]) for (const s of [-1, 1]) { const st = new T3.Group(), w = new T3.Mesh(G[l][k], pm); st.position.set(s * loc[0], loc[1], loc[2]); st.rotation.y = s > 0 ? Math.PI : 0; st.add(w); root.add(st); ws.push({ st, w, s, f: k === 'wf', l }); st.userData.l = l; }
    sets[l] = { g, ws };
  }
  const car = { root, tilt, bm, pm, U, sets, spin: 0, lod: '', r: [G.hi.fl[1], G.hi.rl[1]], flame: G.m.fl };
  car.setLod = (l) => { // 카메라 0번 층 = 화면, 1번 층 = 바닥에 비치는 모습
    if (car.lod === l) return; car.lod = l; for (const q of ['hi', 'lo']) { const on = q === l; for (const o of [sets[q].g, ...sets[q].ws.map((w) => w.st)]) o.traverse((x) => { x.layers.disableAll(); if (on) x.layers.enable(0); if (q === 'lo') x.layers.enable(1); }); }
  };
  car.wheels = (run, steer) => { for (const q of ['hi', 'lo']) for (const w of sets[q].ws) { const rot = run / car.r[w.f ? 0 : 1] % 6.2832; w.w.rotation.x = w.s > 0 ? rot : -rot; if (w.f) w.st.rotation.y = (w.s > 0 ? Math.PI : 0) - steer * .34; } };
  car.setLod('hi'); car.dispose = () => { bm.dispose(); pm.dispose(); }; return car;
}
export const carMeta = (id) => META.find((m) => m.id === id);
