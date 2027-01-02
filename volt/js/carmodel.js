// 차 모델: 계산식으로 만든 하이퍼카 8대. 몸통은 점마다 "경계까지의 거리"가 들어 있어서 무늬와 유리가 또렷해요
import * as T3 from '../lib/three.js';
let META = null, BIN = null, NUM = null; const geo = {};
export async function loadCars(base = '') { const [j, b] = await Promise.all([fetch(base + 'assets/cars.json').then((r) => r.json()), fetch(base + 'assets/cars.bin').then((r) => r.arrayBuffer())]); META = j; BIN = b; NUM = await new T3.TextureLoader().loadAsync(base + 'assets/num.png'); NUM.colorSpace = T3.SRGBColorSpace; NUM.anisotropy = 4; }
function build(g, body) {
  const q = new Int16Array(BIN, g.p, g.n * 4), p = new Float32Array(g.n * 3); for (let i = 0; i < g.n; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = q[i * 4 + k] / 8000;
  const o = new T3.BufferGeometry(); o.setAttribute('position', new T3.BufferAttribute(p, 3)); o.setAttribute('normal', new T3.BufferAttribute(new Int8Array(BIN, g.nn, g.n * 4).filter((_, i) => i % 4 !== 3), 3, true));
  if (body) { o.setAttribute('e1', new T3.BufferAttribute(new Int8Array(BIN, g.e1, g.n * 4), 4, true)); o.setAttribute('e2', new T3.BufferAttribute(new Int8Array(BIN, g.e2, g.n * 4), 4, true)); } else o.setAttribute('mid', new T3.BufferAttribute(new Float32Array(new Uint8Array(BIN, g.m, g.n * 4).filter((_, i) => i % 4 === 0)), 1));
  o.setIndex(new T3.BufferAttribute(new Uint16Array(BIN, g.idx, g.i), 1)); return o;
}
function geos(id) { if (geo[id]) return geo[id]; const m = META.find((x) => x.id === id), r = { m }; for (const l of ['hi', 'lo']) { r[l] = {}; for (const k of ['body', 'parts', 'wf', 'wr']) r[l][k] = build(m[l][k], k === 'body'); r[l].fl = m[l].wf.loc; r[l].rl = m[l].wr.loc; } return (geo[id] = r); }
const lin = (h) => new T3.Color(h);
// 아주 밝은 반사점이 화면을 하얗게 번지게 하지 않도록 밝기를 막아요
const CAP = ['#include <opaque_fragment>', 'outgoingLight = clamp(outgoingLight, vec3(0.), vec3(9.));\n#include <opaque_fragment>'];
const LAMP = `totalEmissiveRadiance += diffuseColor.rgb * vec3(.86,.93,1.) * uLamp * max(0., dot(normal, uUp));`;
function bodyMat(m, i, U, phys, look) {
  const L = { ...m.lv, ...look }, M = phys ? new T3.MeshPhysicalMaterial({ color: '#fff', metalness: .5, roughness: .3, clearcoat: 1, clearcoatRoughness: .04 }) : new T3.MeshStandardMaterial({ color: '#fff', metalness: .5, roughness: .22 });
  const u = { ...U, uA: { value: lin(L.base) }, uB: { value: lin(L.two || L.base) }, uS: { value: lin(L.stripe || '#F4F6F8') }, uMR: { value: new T3.Vector2(L.met ?? .55, L.rough ?? .27) }, uNum: { value: NUM }, uTile: { value: new T3.Vector2((i % 4) / 4, 1 - (Math.floor(i / 4) + 1) / 2) } };
  M.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 e1; attribute vec4 e2; varying vec4 vE; varying float vS; varying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvE = e1 * .127; vS = e2.x * .127; vP = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec4 vE; varying float vS; varying vec3 vP; uniform vec3 uA, uB, uS, uUp; uniform vec2 uMR, uTile; uniform sampler2D uNum; uniform float uLamp, uFade; float gR, gM, gC;
float aa(float d){ float w = max(fwidth(d), 1e-4); return smoothstep(-w, w, d); }
float gap(float d){ float w = max(fwidth(d), 6e-4); return 1. - smoothstep(.0016 + w * .2, .0026 + w, abs(d)); }`)
      .replace('#include <color_fragment>', `
if (uFade < .99 && fract(52.98 * fract(dot(floor(gl_FragCoord.xy), vec2(.0671, .00584)))) > uFade) discard;
vec3 c = mix(mix(uA, uB, aa(vE.w)), uS, aa(vS)); float ax = abs(vP.x);
if (ax > .70) { vec2 q = vec2((vP.z - .84) * sign(-vP.x), vP.y - .585) / .34 + .5; if (q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1.) { vec4 n = texture2D(uNum, uTile + vec2(q.x * .25, q.y * .5)); c = mix(c, n.rgb / max(n.a, .01), n.a * step(.01, n.a)); } }
float g = 0.; if (vP.y > .3) g = max(g, gap(vP.z + .66 + (vP.y - .5) * .35)); if (ax > .5) g = max(g, gap(vP.z - .46 - (vP.y - .5) * .45)); if (vP.z > 1. && ax > .3) g = max(g, gap(vP.z - 1.99)); if (vP.z < -1. && ax > .45) g = max(g, gap(vP.z + 2.06 - (vP.y - .4) * .35));
c = mix(c, vec3(.004), g); gM = uMR.x; gR = uMR.y; gC = 1.;
float cb = aa(vE.y), gl = aa(vE.x), dk = aa(vE.z); vec2 w = floor((vP.xz + vP.yx * .7) * 55.); float ck = mod(w.x + w.y, 2.);
c = mix(c, vec3(.008 + .016 * ck), cb); gM = mix(gM, .0, cb); gR = mix(gR, .3 + .15 * ck, cb);
c = mix(c, vec3(.005, .006, .008), gl); gM = mix(gM, .0, gl); gR = mix(gR, .05, gl); c = mix(c, vec3(.005), dk); gR = mix(gR, .8, dk); gM *= 1. - dk; gC = 1. - dk;
diffuseColor.rgb = c;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gR;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = gM;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + LAMP);
    s.fragmentShader = s.fragmentShader.replace(...CAP);
    if (phys) s.fragmentShader = s.fragmentShader.replace('#include <clearcoat_normal_fragment_begin>', '#include <clearcoat_normal_fragment_begin>').replace('material.clearcoat = clearcoat;', 'material.clearcoat = clearcoat * gC;');
  };
  M.customProgramCacheKey = () => 'body' + phys; return M;
}
function partMat(m, U, look) {
  const L = { ...m.lv, ...look }, c = [['#0B0B0D', 0, .7], [L.ring || L.base, .3, .35], [L.rim || '#2A2D33', .95, .28], [L.lip || '#8B9099', 1, .22], ['#55585E', 1, .35], [L.cal || '#D9A017', .2, .35], ['#0B0C0F', .0, .32], ['#000', 0, .5], ['#000', 0, .5], ['#000', 0, .5]], M = new T3.MeshStandardMaterial({ color: '#fff' });
  const u = { ...U, uC: { value: c.map((x) => lin(x[0])) }, uP: { value: c.map((x) => new T3.Vector2(x[1], x[2])) }, uLed: { value: lin(L.led || '#7FE3FF') } };
  M.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float mid; varying float vM;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvM = mid;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vM; uniform vec3 uC[10]; uniform vec2 uP[10]; uniform vec3 uLed, uUp; uniform float uLamp, uTail, uGlow, uFade;')
      .replace('#include <color_fragment>', 'if (uFade < .99 && fract(52.98 * fract(dot(floor(gl_FragCoord.xy), vec2(.0671, .00584)))) > uFade) discard;\nint k = int(vM + .5); diffuseColor.rgb = uC[k];').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = uP[k].y;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = uP[k].x;')
      .replace('#include <emissivemap_fragment>', `${LAMP}\nif (k == 7) totalEmissiveRadiance = uLed * 6. * uGlow; if (k == 8) totalEmissiveRadiance = vec3(.82, .93, 1.) * 14. * uGlow; if (k == 9) totalEmissiveRadiance = vec3(1., .03, .04) * uTail;`).replace(...CAP);
  };
  M.customProgramCacheKey = () => 'part'; return M;
}
// 차 한 대. hi 는 가까울 때, lo 는 멀 때와 바닥에 비칠 때
export function makeCar(id, idx, { phys = true, look = {} } = {}) { // look: 꾸미기로 바꾼 색 값 (js/goals.js)
  const G = geos(id), U = { uLamp: { value: 0 }, uTail: { value: 7 }, uGlow: { value: 1 }, uFade: { value: 1 }, uUp: { value: new T3.Vector3(0, 1, 0) } }, root = new T3.Group(), tilt = new T3.Group(), bm = bodyMat(G.m, idx, U, phys, look), pm = partMat(G.m, U, look), sets = {}; root.add(tilt);
  for (const l of ['hi', 'lo']) {
    const g = new T3.Group(), ws = []; g.add(new T3.Mesh(G[l].body, bm), new T3.Mesh(G[l].parts, pm)); tilt.add(g);
    for (const [k, loc] of [['wf', G[l].fl], ['wr', G[l].rl]]) for (const s of [-1, 1]) { const st = new T3.Group(), w = new T3.Mesh(G[l][k], pm); st.position.set(s * loc[0], loc[1], loc[2]); st.rotation.y = s > 0 ? Math.PI : 0; st.add(w); root.add(st); ws.push({ st, w, s, f: k === 'wf', l }); st.userData.l = l; }
    sets[l] = { g, ws };
  }
  const car = { root, tilt, bm, pm, U, sets, spin: 0, lod: '' };
  car.setLod = (l) => { // 카메라 0번 층 = 화면, 1번 층 = 바닥에 비치는 모습
    if (car.lod === l) return; car.lod = l; for (const q of ['hi', 'lo']) { const on = q === l; for (const o of [sets[q].g, ...sets[q].ws.map((w) => w.st)]) o.traverse((x) => { x.layers.disableAll(); if (on) x.layers.enable(0); if (q === 'lo') x.layers.enable(1); }); }
  };
  car.wheels = (rot, steer) => { for (const q of ['hi', 'lo']) for (const w of sets[q].ws) { w.w.rotation.x = w.s > 0 ? rot : -rot; if (w.f) w.st.rotation.y = (w.s > 0 ? Math.PI : 0) - steer * .34; } };
  car.setLod('hi'); car.dispose = () => { bm.dispose(); pm.dispose(); }; return car;
}
export const carMeta = (id) => META.find((m) => m.id === id);
