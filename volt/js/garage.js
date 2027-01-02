// 머신 선택 화면의 전시장: 고른 차가 천천히 돌아요. 손으로 밀어서 돌려 볼 수 있어요
import * as T3 from '../lib/three.js';
import { makeCar, carMeta } from './carmodel.js';
import { makeEnv } from './world.js';
const IDS = ['crimson', 'titan', 'blade', 'flash', 'aurora', 'graphite', 'hound', 'bolt'], YAW = 3.72;
export class Garage {
  constructor(V) {
    this.V = V; const s = this.s = new T3.Scene(); s.background = new T3.Color('#07090D'); s.environment = V.envs.studio ||= makeEnv(V.r, 'studio'); s.environmentIntensity = 1.35; this.cam = new T3.PerspectiveCamera(26, 1.4, .5, 60); this.yaw = YAW; this.spin = 0; this.t = 0; this.hold = false;
    const h = new T3.HemisphereLight('#AEBBD6', '#0A0B0E', .25), d = new T3.DirectionalLight('#DCE8FF', .9); d.position.set(.5, 1, .35); s.add(h, d);
    this.floor = new T3.Mesh(new T3.CircleGeometry(26, 48).rotateX(-Math.PI / 2), new T3.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec3 v; void main(){ v = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 v; void main(){ float r = length(v.xz); vec3 c = mix(vec3(.030, .037, .052), vec3(.0022, .0028, .0042), smoothstep(.5, 7.5, r)); gl_FragColor = vec4(c, mix(.80, 1., smoothstep(1.5, 5.5, r))); \n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n }' })); this.floor.renderOrder = 1; s.add(this.floor);
  }
  // 차를 바꾸거나 색을 바꿔요. 같은 차면 도는 각도는 그대로예요
  show(id, look) {
    this.V.ready?.(); const key = id + JSON.stringify(look); if (key === this.key) return; if (this.id !== id) { this.spin = 0; this.yaw = YAW; } this.key = key; this.id = id; if (this.car) { this.s.remove(this.car.root, this.mir.root, this.sh); this.car.dispose(); this.mir.dispose(); this.sh.material.dispose(); }
    const o = { phys: this.V.q > 1, look }, ix = IDS.indexOf(id), a = this.car = makeCar(id, ix, o), b = this.mir = makeCar(id, ix, o); b.setLod('lo'); b.root.scale.y = -1; const sh = this.sh = new T3.Mesh(this.V.shG, this.V.shM(new T3.Color(look.led || carMeta(id).lv.led || '#7FE3FF'))); sh.scale.set(4.6, 1, 8.2); sh.position.y = .012; sh.renderOrder = 2; for (const c of [a, b]) { c.U.uLamp.value = .12; c.U.uTail.value = 7; c.wheels(0, .38); } this.s.add(a.root, b.root, sh);
  }
  drag(dx) { this.yaw += dx * .008; this.spin = Math.max(-3, Math.min(3, dx * .25)); }
  // box: 차가 들어갈 자리 (화면 픽셀 x, y, w, h)
  frame(dt, box) {
    const V = this.V, W = V.w, H = V.h, cam = this.cam; if (!this.car || !W) return; this.s.environment = V.envs.studio; this.t += dt; if (!this.hold) { this.spin *= Math.exp(-dt * 2.2); this.yaw += (this.spin + (V.still ? 0 : .16)) * dt; }
    for (const o of [this.car.root, this.mir.root, this.sh]) o.rotation.y = this.yaw; cam.aspect = W / H; const vh = Math.max(5.1 / .96 * H / box.w, 3.1 * H / box.h), d = vh / 2 / Math.tan(cam.fov * Math.PI / 360); cam.position.set(0, .62 + d * .17, d * .985); cam.lookAt(0, .52, 0); cam.setViewOffset(W, H, W / 2 - (box.x + box.w / 2), H / 2 - (box.y + box.h / 2), W, H); cam.updateMatrixWorld();
    for (const c of [this.car, this.mir]) c.U.uUp.value.set(0, 1, 0).transformDirection(cam.matrixWorldInverse);
    if (V.comp) { const p = V.comp.passes[0], a = p.scene, b = p.camera, u = V.fin.uniforms; p.scene = this.s; p.camera = cam; u.uB.value = 0; u.uJ.value = 0; V.comp.render(); p.scene = a; p.camera = b; } else V.r.render(this.s, cam);
  }
}
