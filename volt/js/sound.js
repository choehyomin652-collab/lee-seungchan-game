// 소리: 엔진, 바람, 드리프트, 부스터, 아이템은 파일 없이 브라우저가 만들고, 배경음악 두 곡은 tools/make-music.py 로 만든 파일을 틀어요
const SONGS = { race: { loop: 5.6, len: 3802 * 1024 / 44100, vol: .48 }, menu: { loop: 2.25, len: 64, vol: .5 } }; // loop 초부터 len 초만큼 되풀이해요
let AC = null, out, sfx, mus, nb; const now = () => AC.currentTime, cl = (v, a, b) => v < a ? a : v > b ? b : v;
export class Sound {
  constructor(on, mu = true) { this.on = on; this.mu = mu; this.dm = false; this.track = ''; this.rate = 1; }
  unlock() { // 첫 터치 뒤에만 소리를 낼 수 있어요
    if (!AC) { const K = window.AudioContext || window.webkitAudioContext; if (!K) return; AC = new K(); out = AC.createGain(); const cp = AC.createDynamicsCompressor(); cp.threshold.value = -14; cp.ratio.value = 5; out.connect(cp); cp.connect(AC.destination); sfx = AC.createGain(); sfx.gain.value = .8; sfx.connect(out); mus = AC.createGain(); mus.gain.value = this.mu ? 1 : 0; mus.connect(out); out.gain.value = this.on ? 1 : 0; nb = AC.createBuffer(1, AC.sampleRate * 2, AC.sampleRate); const d = nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; this.voices(); if (this.track) this.play(); }
    if (AC.state !== 'running') AC.resume().catch(() => {});
  }
  set(on) { this.on = on; if (AC) out.gain.setTargetAtTime(on ? 1 : 0, now(), .03); }
  setMusic(on) { this.mu = on; this.dim(this.dm); }
  hush(v) { if (AC) v ? AC.suspend() : AC.resume(); }
  voices() {
    const noise = (type, f, q) => { const s = AC.createBufferSource(), b = AC.createBiquadFilter(), g = AC.createGain(); s.buffer = nb; s.loop = true; b.type = type; b.frequency.value = f; b.Q.value = q; g.gain.value = 0; s.connect(b); b.connect(g); g.connect(sfx); s.start(); return { b, g }; };
    const eng = () => { const g = AC.createGain(), f = AC.createBiquadFilter(), p = AC.createStereoPanner ? AC.createStereoPanner() : null, o = [['sawtooth', 1, .5], ['sawtooth', 1.007, .4], ['square', .5, .42], ['triangle', 3.02, .22]].map(([t, m, v]) => { const s = AC.createOscillator(), a = AC.createGain(); s.type = t; a.gain.value = v; s.connect(a); a.connect(f); s.start(); return { s, m }; }); f.type = 'lowpass'; f.Q.value = 2.5; g.gain.value = 0; f.connect(g); if (p) { g.connect(p); p.connect(sfx); } else g.connect(sfx); return { o, f, g, p }; };
    this.e = eng(); this.r = eng(); this.wind = noise('bandpass', 700, .5); this.skid = noise('bandpass', 1700, 5); this.jet = noise('bandpass', 420, .8);
  }
  quiet() { if (!AC) return; for (const v of [this.e, this.r, this.wind, this.skid, this.jet]) v.g.gain.setTargetAtTime(0, now(), .08); }
  drive(R, c) { // 매 화면마다: 엔진과 바람
    if (!AC) return; const t = now(), rev = (e, v, load, vol) => { const x = cl(v / 56, 0, 1.35), gear = Math.min(5, Math.floor(x * 5.2)), in_ = x * 5.2 - gear, hz = 52 + gear * 7 + in_ * (64 - gear * 3) + (x > 1 ? 18 : 0); for (const o of e.o) o.s.frequency.setTargetAtTime(hz * o.m, t, .035); e.f.frequency.setTargetAtTime(300 + 1500 * in_ * load + 900 * x, t, .06); e.g.gain.setTargetAtTime(vol, t, .06); };
    const wait = R.t < 0, lv = wait ? 8 + (R.hold !== null ? 24 : 0) : c.v; rev(this.e, lv, c.boost > 0 ? 1.4 : 1, c.fall > 0 ? .04 : .115); let n = null, nd = 40; for (const o of R.cars) { if (o === c) continue; const d = Math.hypot(o.x - c.x, o.z - c.z); if (d < nd) { nd = d; n = o; } } rev(this.r, n ? n.v * 1.04 : 20, 1, n ? .085 * (1 - nd / 40) ** 1.5 : 0); if (n && this.r.p) this.r.p.pan.setTargetAtTime(cl((-(n.x - c.x) * Math.sin(c.a) + (n.z - c.z) * Math.cos(c.a)) / 9, -1, 1), t, .05);
    this.wind.g.gain.setTargetAtTime(cl((c.v - 18) / 50, 0, 1) ** 2 * .16, t, .1); this.wind.b.frequency.setTargetAtTime(500 + c.v * 16, t, .1); this.skid.g.gain.setTargetAtTime(c.drift && c.air < .05 ? .10 : c.scrape > 0 ? .13 : 0, t, .04); this.skid.b.frequency.setTargetAtTime(c.drift ? 1250 + Math.min(2.6, c.charge) * 260 : 2600, t, .05); this.jet.g.gain.setTargetAtTime(c.boost > 0 ? .34 : 0, t, .07);
  }
  tone(type, f0, f1, d, v, at = 0, to = sfx) { const t = now() + at, o = AC.createOscillator(), g = AC.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + d); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .006); g.gain.exponentialRampToValueAtTime(.0005, t + d); o.connect(g); g.connect(to); o.start(t); o.stop(t + d + .03); }
  hiss(type, f0, f1, q, d, v, at = 0, to = sfx) { const t = now() + at, s = AC.createBufferSource(), b = AC.createBiquadFilter(), g = AC.createGain(); s.buffer = nb; b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f0, t); b.frequency.exponentialRampToValueAtTime(f1, t + d); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .005); g.gain.exponentialRampToValueAtTime(.0005, t + d); s.connect(b); b.connect(g); g.connect(to); s.start(t, Math.random()); s.stop(t + d + .03); }
  click() { this.unlock(); if (AC) { this.tone('square', 880, 1320, .05, .05); } }
  event(e, R) {
    if (!AC) return; const c = e.i >= 0 ? R.cars[e.i] : null, me = R.cars[R.me], mine = c === me, near = c && !mine ? cl(1 - Math.hypot(c.x - me.x, c.z - me.z) / 60, 0, 1) : 1, k = e.k;
    if (k === 'count') { this.tone('square', 440, 440, .16, .16); this.tone('sine', 880, 880, .2, .12); } if (k === 'go') { this.tone('square', 880, 880, .5, .18); this.tone('sawtooth', 440, 880, .4, .1); this.hiss('bandpass', 400, 3000, .8, .6, .3); }
    if (mine) {
      if (k === 'level') { const f = [0, 660, 880, 1175][e.v]; this.tone('triangle', f, f * 1.5, .16, .22); this.tone('square', f * 2, f * 2, .07, .05); } if (k === 'boost' || k === 'start') { this.hiss('bandpass', 300, 2600, .7, .55, .5); this.tone('sawtooth', 110, 420, .4, .15); } if (k === 'wall') { this.hiss('lowpass', 900, 120, 1, .28, .8); this.tone('sine', 120, 45, .25, .5); } if (k === 'land') this.hiss('lowpass', 500, 90, 1, .2, .6); if (k === 'cell') { this.tone('sine', 1320, 1980, .12, .2); this.tone('sine', 1760, 2640, .18, .14, .06); for (let i = 0; i < 9; i++) this.tone('square', 700 + (i % 3) * 160, 700 + (i % 3) * 160, .035, .035, .12 + i * .115); } if (k === 'got') { [784, 988, 1319].forEach((f, i) => this.tone('triangle', f, f, .18, .2, i * .05)); }
      if (k === 'warn') for (let i = 0, a = 0; i < 9; i++) { this.tone('square', 1500, 1500, .06, .12, a); a += .34 * .8 ** i; } if (k === 'jammed') { this.hiss('bandpass', 3000, 500, 4, .7, .4); for (let i = 0; i < 8; i++) this.tone('square', 200 + Math.random() * 1400, 200 + Math.random() * 900, .06, .08, i * .07); } if (k === 'fall') this.tone('sine', 500, 90, 1, .25); if (k === 'stall') this.tone('sawtooth', 180, 60, .4, .2); if (k === 'lap') [659, 880].forEach((f, i) => this.tone('triangle', f, f, .22, .2, i * .1)); if (k === 'finish') [523, 659, 784, 1047, 1319].forEach((f, i) => { this.tone('triangle', f, f, .5, .22, i * .11); this.tone('sawtooth', f / 2, f / 2, .4, .05, i * .11); });
    }
    if (near <= 0) return; const v = near * near; if (k === 'bump' && (mine || e.v === R.me)) { this.hiss('lowpass', 1200, 200, 1, .14, .5); this.tone('sine', 160, 70, .14, .3); }
    if (k === 'use') { if (e.v === 'nitro') { this.hiss('bandpass', 250, 3800, .6, .9, .6 * v); this.tone('sawtooth', 90, 560, .6, .18 * v); } if (e.v === 'shield') [523, 784, 1175].forEach((f, i) => this.tone('sine', f, f * 1.01, .5, .16 * v, i * .06)); if (e.v === 'drone') { this.tone('sawtooth', 300, 1100, .35, .14 * v); this.hiss('highpass', 1500, 5000, 1, .3, .2 * v); } if (e.v === 'trap') this.tone('square', 240, 90, .22, .18 * v); if (e.v === 'jam') { this.tone('sawtooth', 1800, 90, .7, .13 * v); this.hiss('bandpass', 4000, 300, 3, .7, .3 * v); } }
    if (k === 'hit' && e.v === 'drone') { this.hiss('lowpass', 2600, 70, .8, .8, 1 * v); this.tone('sine', 150, 32, .7, .7 * v); } if (k === 'hit' && e.v === 'trap') { for (let i = 0; i < 7; i++) this.hiss('bandpass', 2500 + Math.random() * 3000, 1200, 7, .06, .6 * v, i * .06); this.tone('sawtooth', 120, 60, .5, .16 * v); } if (k === 'block') { this.tone('sine', 1568, 1047, .4, .25 * v); this.hiss('highpass', 4000, 8000, 1, .2, .2 * v); }
  }
  // 배경음악: 파일을 받아 풀어 두고, 바뀔 때는 서서히 넘어가요
  get(name) { const s = SONGS[name]; return s.raw ||= fetch(`assets/${name}.mp3`).then((r) => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).catch((e) => { s.raw = null; throw e; }); }
  ready(name) { this.get(name).catch(() => {}); }
  music(name, at = null) { if (name === this.track && !at) return; this.track = name; this.rate = 1; this.dim(false); this.play(at); } // at: 곡의 몇 초부터 틀지 (경기는 출발 신호에 맞춰요)
  async play(at) {
    const id = this.id = (this.id || 0) + 1, name = this.track, s = SONGS[name]; if (!AC || !s) return; if (this.cur) { const { n, g } = this.cur, t = now(), d = at ? .25 : .9; this.cur = null; const v = g.gain.value; g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(v, t); g.gain.setTargetAtTime(0, t, d / 4); n.stop(t + d); }
    let b; try { b = await (s.buf ||= this.get(name).then((a) => AC.decodeAudioData(a))); } catch { s.raw = s.buf = null; return; } if (id !== this.id) return;
    const n = AC.createBufferSource(), g = AC.createGain(), t = now(); n.buffer = b; n.loop = true; n.loopStart = s.loop; n.loopEnd = s.loop + s.len; n.playbackRate.value = this.rate; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(s.vol, t + (at ? .05 : .9)); n.connect(g); g.connect(mus); n.start(t, Math.max(0, at ? at() : 0)); this.cur = { n, g };
  }
  tempo(r) { this.rate = r; if (this.cur) this.cur.n.playbackRate.setTargetAtTime(r, now(), .25); }
  dim(v) { this.dm = v; if (AC) mus.gain.setTargetAtTime(this.mu ? v ? .4 : 1 : 0, now(), .12); }
}
