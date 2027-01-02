"""배경음악 두 곡을 만들어 volt/assets 에 mp3 로 넣어요. 음도 소리도 모두 이 파일에서 직접 만들어요 (다른 곡이나 녹음은 쓰지 않아요).
  python volt/tools/make-music.py            (numpy scipy numba pyloudnorm, 그리고 ffmpeg 이 있어야 해요)
경기 곡: 3.6초 도입부(3, 2, 1 신호마다 쿵) -> 출발과 함께 시작 -> 64마디 반복. 메뉴 곡: 24마디 반복.
반복 지점은 js/sound.js 의 SONGS 에 있어요. 길이를 바꾸면 마지막에 나오는 숫자로 고쳐요."""
import os, subprocess, sys
import numpy as np
from numba import njit
from scipy.signal import butter, fftconvolve, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
import pyloudnorm

SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets'); rng = np.random.default_rng(11)
hz = lambda m: 440 * 2 ** ((np.asarray(m, float) - 69) / 12)
SCALE = {4, 6, 7, 9, 11, 0, 2}  # 마단조
def key(m):  # 음계 밖의 음은 가장 가까운 음으로
    for d in (0, 1, -1):
        if (m + d) % 12 in SCALE: return m + d
DEG = [x for x in range(128) if x % 12 in SCALE]
def under(m, k): return DEG[DEG.index(m) - k]  # 음계를 따라 k 칸 아래 (화음 넣을 때)
@njit
def saw(f, ph):
    o = np.empty(len(f)); p = ph
    for i in range(len(f)):
        d = f[i] / 44100; p += d
        if p >= 1: p -= 1
        v = 2 * p - 1
        if p < d: t = p / d; v -= t + t - t * t - 1
        elif p > 1 - d: t = (p - 1) / d; v -= t * t + t + t + 1
        o[i] = v
    return o
@njit
def lp(x, fc, res):  # 24dB 저역 통과, 밝기가 시간에 따라 바뀌어요
    a = np.zeros(4); o = np.empty(len(x))
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], 18000.) / 44100); k = res; u = x[i]
        for s in (0, 2):
            h = 1 / (1 + g * (g + k)); v3 = u - a[s + 1]; v1 = h * a[s] + g * h * v3; v2 = a[s + 1] + g * v1; a[s] = 2 * v1 - a[s]; a[s + 1] = 2 * v2 - a[s + 1]; u = v2; k = 1.2
        o[i] = u
    return o
def flt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=-1)
def T(n): return np.arange(n) / SR
def adsr(n, a, d, s, r):  # n: 누르는 길이, 그 뒤 r 초 동안 사라져요
    t = T(n + int(r * SR)); e = np.minimum(t / a, 1) * (s + (1 - s) * np.exp(-np.maximum(t - a, 0) / d)); m = n; e[m:] = e[m - 1 if m else 0] * np.exp(-T(len(e) - m) / (r / 5)); e[-64:] *= np.linspace(1, 0, 64); return e
noise = lambda n: rng.standard_normal(n)
def pan(x, p): a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)]) * 1.414
class Mix:
    def __init__(s, n): s.n = n; s.b = {}
    def add(s, bus, at, x, v=1.):
        if x.ndim == 1: x = np.stack([x, x])
        b = s.b.setdefault(bus, np.zeros((2, s.n))); at = int(at); e = min(s.n, at + x.shape[1])
        if e > at: b[:, at:e] += x[:, :e - at] * v
def verb(x, rt=2.2, dark=5200):  # 울림
    n = int(rt * SR); ir = np.stack([noise(n), noise(n)]) * np.exp(-6.9 * T(n) / rt); ir = flt(flt(ir, 'low', dark), 'high', 260); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); ir = np.pad(ir, ((0, 0), (int(.018 * SR), 0))); return fftconvolve(x, ir, axes=1)[:, :x.shape[1]]
def echo(x, d, fb=.42, n=6):  # 좌우로 오가는 메아리
    o = np.zeros_like(x); m = flt(x.mean(0), 'high', 350)
    for i in range(1, n + 1):
        k = d * i
        if k < len(m): m2 = flt(m, 'low', 6500 / i ** .5, 1); o[(i + 1) % 2, k:] += m2[:len(m) - k] * fb ** (i - 1); o[i % 2, k:] += m2[:len(m) - k] * fb ** (i - 1) * .25
    return o
# ---- 악기 ----
def stack(m, n, det, voices=7):  # 살짝 어긋난 톱니파 여러 개: 넓고 두꺼운 소리
    o = np.zeros((2, n))
    for i in range(voices): x = (i - (voices - 1) / 2) / max(1, (voices - 1) / 2); o += pan(saw(np.full(n, hz(m + x * det)), rng.random()), x * .85 * (-1) ** i)
    return o / voices ** .5
def chord(ms, n, a=.02, r=.5, f0=500, f1=2600, det=.14, sus=.8):
    e = adsr(n, a, .6, sus, r); N = len(e); o = sum(stack(m, N, det) for m in ms) * e / len(ms) ** .5; fc = f0 + (f1 - f0) * np.linspace(0, 1, N); return np.stack([lp(o[0], fc, .9), lp(o[1], fc, .9)])
def pluck(m, n, bright=5200, decay=.11, p=0.):
    e = adsr(n, .002, decay, .0, .12); N = len(e); f = np.full(N, hz(m)); x = saw(f, rng.random()) + .6 * saw(f * 1.006, rng.random()) + .4 * np.sign(np.sin(2 * np.pi * hz(m - 12) * T(N))); return pan(lp(x, 350 + bright * np.exp(-T(N) / (decay * .8)), .7) * e * .5, p)
def reese(m, n, f0, f1, wob):  # 낮게 우는 베이스
    e = adsr(n, .004, .5, .85, .05); N = len(e); t = T(N); f = hz(m); o = []
    for k in (0, 1):
        x = sum(saw(np.full(N, f * 2 ** (c / 1200)), q) for c, q in ((-19 - 3 * k, .1 + .3 * k), (17 + 4 * k, .55), (3 * k, .8), (1206 - 9 * k, .3))); o.append(np.tanh(1.5 * lp(x, f0 + (f1 - f0) * (.5 - .5 * np.cos(2 * np.pi * wob * t)) + 900 * np.exp(-t / .05), .55)))
    return np.stack(o) * e
def bell(m, n): e = adsr(n, .002, .22, .0, .3); t = T(len(e)); f = hz(m); return np.sin(2 * np.pi * f * t + 1.9 * np.exp(-t * 16) * np.sin(2 * np.pi * f * 3.01 * t)) * e
def sub(m, n): e = adsr(n, .006, 1, .95, .05); return np.tanh(1.3 * np.sin(2 * np.pi * hz(m) * T(len(e)))) * e
def lead(notes, step, n, bright=4200, harm=0, soft=False):  # 멜로디: 음이 미끄러지듯 이어져요
    f = np.zeros(n); g = np.zeros(n); vib = np.zeros(n); last = None
    for m, s, l in notes:
        a = int(s * step); b = min(n, int((s + l) * step)); m = under(m, harm) if harm else m; k = b - a; gl = np.full(k, float(m))
        if last is not None and a - last[1] < step: gl += (last[0] - m) * np.exp(-T(k) / .014)
        f[a:] = m; f[a:b] = gl; vib[a:b] = np.clip((T(k) - .16) / .25, 0, 1); e = np.minimum(T(k) / .006, 1) * (.72 + .28 * np.exp(-T(k) / .12)); r = min(k, int(.03 * SR)); e[-r:] *= np.linspace(1, .0, r); g[a:b] = e; last = (m, b)
    f[f == 0] = notes[0][0]; F = hz(f + .16 * vib * np.sin(2 * np.pi * 5.6 * T(n))); ph = np.cumsum(F) / SR
    if soft: x = np.sin(2 * np.pi * ph) + .28 * np.sin(4 * np.pi * ph) + .10 * np.sin(6 * np.pi * ph); return np.stack([x, x]) * g * .6
    o = []
    for k in (0, 1): x = saw(F * 2 ** ((6 + 2 * k) / 1200), .2) + saw(F * 2 ** ((-7 + 3 * k) / 1200), .7) + .55 * saw(F * .5, .4 + .2 * k); o.append(lp(x, bright * (.55 + .45 * g), .8) * g * .42)
    return np.stack(o)
# ---- 드럼 ----
def kick(f=47, d=10.): n = int(.34 * SR); t = T(n); x = np.sin(2 * np.pi * np.cumsum(f + 190 * np.exp(-t * 42)) / SR) * np.exp(-t * d); x += flt(noise(n), 'high', 2500) * np.exp(-t * 420) * .35; x[-400:] *= np.linspace(1, 0, 400); return np.tanh(1.9 * x) * .95
def snare(tail=17.): n = int(.36 * SR); t = T(n); x = .75 * np.sin(2 * np.pi * np.cumsum(188 + 90 * np.exp(-t * 60)) / SR) * np.exp(-t * 24) + .3 * np.sin(2 * np.pi * 331 * t) * np.exp(-t * 30) + flt(noise(n), 'band', [900, 7000]) * np.exp(-t * tail) * .62 + flt(noise(n), 'high', 7000) * np.exp(-t * tail * 1.5) * .3; x[-400:] *= np.linspace(1, 0, 400); return np.tanh(1.7 * x)
def hat(d): n = int(min(.5, 7 / d) * SR); t = T(n); return (flt(noise(n), 'high', 8200, 4) * .5 + flt(sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (3217, 4421, 5573, 6709, 7919)), 'high', 8500, 4) * .16) * np.exp(-t * d)
def crash(): n = int(2.6 * SR); t = T(n); return np.stack([(flt(noise(n), 'high', 3200) * .5 + flt(sum(np.sign(np.sin(2 * np.pi * f * t + k)) for f in (2311, 3457, 4603, 6011, 7333)), 'high', 4200) * .07) * (np.exp(-t * 2.1) + .5 * np.exp(-t * 14)) * np.linspace(1, 0, n) for k in (0, 1)])
def tom(f): n = int(.3 * SR); t = T(n); return np.tanh(1.5 * np.sin(2 * np.pi * np.cumsum(f * (1 + .7 * np.exp(-t * 30))) / SR) * np.exp(-t * 12)) * .8
def rise(n, a=300, b=9000): t = np.linspace(0, 1, n); x = np.stack([noise(n), noise(n)]); fc = a * (b / a) ** t; return np.stack([lp(x[k], fc, .35) - lp(x[k], fc * .45, 1.) for k in (0, 1)]) * t ** 2.2
def boom(): n = int(1.3 * SR); t = T(n); x = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(44 + 130 * np.exp(-t * 16)) / SR) * np.exp(-t * 4.2)); return x * np.linspace(1, 0, n) + flt(noise(n), 'low', 1400) * np.exp(-t * 16) * .35
def duck(n, hits, deep=.6, tau=.075):  # 킥이 칠 때 다른 소리를 살짝 비켜 줘요
    g = np.ones(n)
    for h, v in hits: k = min(n - h, int(.45 * SR)); g[h:h + k] = np.minimum(g[h:h + k], 1 - deep * v * np.exp(-T(k) / tau))
    return uniform_filter1d(g, 90)
def master(x, lufs, air=.7):  # 크기 맞추기, 튀는 곳 누르기. air: 높은 소리를 얼마나 더 밝게
    x = flt(x, 'high', 30); x = x + air * flt(x, 'high', 3000, 1)
    for _ in range(3): x = x * 10 ** ((lufs - pyloudnorm.Meter(SR).integrated_loudness(x.T)) / 20); p = maximum_filter1d(np.abs(x).max(0), 441); g = np.minimum(1, .84 / np.maximum(p, 1e-6)); g = uniform_filter1d(np.minimum(g, uniform_filter1d(g, 2600)), 441); x = np.tanh(x * g * .9) / .9
    return x
def save(name, x, kbps):
    import wave; w = os.path.join(os.environ.get('WAVDIR', '/tmp'), name + '.wav'); f = wave.open(w, 'wb'); f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x.T, -1, 1) * 32767).astype('<i2').tobytes()); f.close()
    o = os.path.join(OUT, name + '.mp3'); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-map_metadata', '-1', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', o], check=True); print(name, f'{x.shape[1] / SR:.2f}초', os.path.getsize(o) // 1024, 'KB')

CH = {'Em': (40, [64, 67, 71, 74, 78]), 'C': (36, [60, 64, 67, 71, 74]), 'G': (43, [62, 67, 71, 74, 81]), 'D': (38, [62, 66, 69, 74, 76]), 'Am': (45, [60, 64, 69, 71, 76]), 'Bm': (47, [62, 66, 71, 74, 78])}
# 멜로디 8마디 (음, 시작, 길이 · 8분 음표): 3 3 2 로 밀고 나가는 리듬
A = [(71, 0, 3), (76, 3, 3), (78, 6, 2), (79, 8, 5), (78, 13, 1.5), (76, 14.5, 1.5), (76, 16, 3), (79, 19, 3), (78, 22, 2), (76, 24, 3), (74, 27, 3), (71, 30, 2), (74, 32, 3), (71, 35, 3), (74, 38, 2), (79, 40, 5), (81, 45, 1.5), (83, 46.5, 1.5), (81, 48, 6), (78, 54, 2), (74, 56, 3), (76, 59, 3), (78, 62, 2)]
B = A[:17] + [(83, 46.5, 1.5), (81, 48, 3), (83, 51, 3), (86, 54, 2), (88, 56, 5), (86, 61, 1), (83, 62, 2)]
B = [x for i, x in enumerate(B) if not (x[1] == 46.5 and i > 17)]

def race():
    ST = 3802; BAR = ST * 16; L = BAR * 64; TAIL = 4 * SR; I = int(3.6 * SR); M = Mix(L + TAIL); hits = []; prog = lambda b: ['Em', 'C', 'G', 'D'][b // 2 % 4] if not 0 <= b < 16 else ['Em', 'Em', 'C', 'D'][b // 2 % 4]
    K, S, H, O, G = kick(), snare(), [hat(75) for _ in range(6)], hat(13), flt(snare(40), 'high', 500); R = hat(7.5); C = crash(); big = lambda b: 48 <= b
    for b in range(64):  # 드럼: 쿵 칫 탁 칫 / 반 박자 앞당긴 쿵
        at = b * BAR; brk, build = 32 <= b < 40, 40 <= b < 48; kk = [0, 10]; sn = [4, 12]
        if b % 4 == 1: kk = [0, 7, 10]
        if b % 4 == 3: kk = [0, 2, 10]
        if brk: kk, sn = ([0], [8]) if b % 2 == 0 else ([0, 11], [8])
        if build: kk, sn = ([0, 4, 8, 12] if b < 46 else []), []
        if b % 8 == 7 and not brk and not build: sn = [4, 10, 12, 13, 14, 15]; kk = [0, 2, 8]
        for s in kk: M.add('kick', at + s * ST, K, .95); hits.append((at + s * ST, 1.))
        for s in sn: v = 1 if s in (4, 12, 8) else .55 + .1 * (s - 12 if s > 12 else 0); M.add('snare', at + s * ST, S, .8 * v); hits.append((at + s * ST, .45 * v))
        if not brk and not build:
            for s, v in ((7, .2), (9, .13), (15, .16)): M.add('snare', at + s * ST, pan(G, .25), v)
        if build:  # 점점 빨라지는 북
            q = 4 if b < 44 else 2 if b < 46 else 1
            for s in range(0, 16 if b < 47 else 12, q): M.add('roll', at + s * ST, S, .16 + .34 * ((b - 40) * 16 + s) / 128)
        for s in range(16):
            if brk and s % 4 != 2 or b == 47 and s > 11: continue
            v = (.62 if s % 4 == 2 else .36 if s % 2 == 0 else .17) * (1 + .15 * rng.standard_normal()); M.add('hat', at + s * ST, pan(H[rng.integers(6)], .3 if s % 2 else -.15), v * (1.15 if big(b) else 1))
        if not brk and not build and b >= 8:
            for s in (2, 6, 10, 14): M.add('hat', at + s * ST, pan(R if b >= 16 else O, -.35), .2 if s % 8 == 2 else .27)
        if b in (0, 8, 16, 24, 32, 48, 56): M.add('crash', at, C, .34 if b % 16 == 0 else .2)
        if b % 16 == 15:
            for j, f in enumerate((210, 175, 140, 110)): M.add('snare', at + (8 + j * 2) * ST, pan(tom(f), -.5 + j * .33), .5)
    riff = [(0, 6, 0), (6, 2, 12), (10, 4, 0), (14, 2, 7), (16, 6, 0), (22, 4, 12), (26, 3, 10), (29, 3, 7)]; calm = [(0, 10, 0), (10, 6, 0), (16, 10, 0), (26, 6, 7)]
    for b in range(0, 64, 2):
        r, ch = CH[prog(b)]; at = b * BAR; brk, build = 32 <= b < 40, 40 <= b < 48; op = [1300, 2600, 1900, 3600][b // 2 % 4]
        if not brk:
            for s, l, o in (calm if 16 <= b < 32 else riff):
                if b == 46 and s >= 16: break
                n = int(l * ST * .96); q = key(r + o); M.add('bass', at + s * ST, reese(q, n, 420, op * (.55 if 16 <= b < 32 else 1), 1 / (ST * (4 if b % 8 < 4 else 2) / SR) / 2), .30 * (.4 + .6 * (b - 38) / 10 if build else 1)); w = q - 12 if q - 12 >= 28 else q; build or M.add('sub', at + s * ST, sub(w if w < 46 else w - 12, n), .29)
        else: M.add('sub', at, sub(r - 12 if r >= 40 else r, int(BAR * 1.9)), .3)
        n = int(BAR * 1.97)
        if b >= 16: M.add('pad', at, chord([m - 12 if m > 76 else m for m in ch], n, a=.25 if brk else .03, f0=700 if brk else 1900, f1=3800 if brk else 4200 if not build else 1200 + 700 * (b - 38)), .17 if brk else .13 if b < 48 else .16)
        else:  # 첫 부분: 짧게 끊어 치는 화음
            for s in (0, 3, 6, 11, 16, 19, 22, 30): M.add('stab', at + s * ST, chord(ch[:4], int(ST * 1.1), a=.003, r=.12, f0=6500, f1=1500, sus=.5), .40 if s % 16 == 0 else .30)
        seq = [0, 2, 4, 1, 3, 4, 2, 5, 0, 3, 4, 2, 5, 3, 1, 4]; tones = ch + [ch[0] + 12]
        if b >= 8 and b != 46:  # 반짝이는 아르페지오
            for s in range(32): a = s % 8 in (0, 3, 6); M.add('arp', at + s * ST, pluck(tones[seq[s % 16]] + (12 if s >= 16 and s % 4 == 3 else 0), int(ST * .9), 7500 if a else 4200, .1, .55 * (-1) ** s), (.50 if a else .30) * (1.1 if brk or build else .8 if b < 48 else .9))
    for b in (24, 28, 48, 50, 52, 56, 58, 60):  # 멜로디가 길게 머물 때 받아 주는 종소리
        ch = CH[prog(b)][1]
        for j, k in enumerate((0, 1, 2, 3, 4, 2, 3, 4)): M.add('arp', b * BAR + (20 + j) * ST, pan(bell(ch[k] + 12, ST), -.7 + j * .2), .30)
    P = [(71, 0, 6), (76, 6, 2), (79, 8, 8), (76, 16, 6), (74, 22, 2), (71, 24, 8), (74, 32, 6), (79, 38, 2), (78, 40, 8), (81, 48, 6), (78, 54, 2), (76, 56, 8)]  # 쉬어 가는 부분의 멜로디
    for b, N, h in ((16, A, 0), (24, B, 0), (48, A, 1), (56, B, 1)):
        n = BAR * 8 + ST; x = lead(N, ST * 2, n); M.add('lead', b * BAR, x, .46)
        if h or b == 24: M.add('lead2', b * BAR, lead(N, ST * 2, n, 3200, 5), .24)
        if h: M.add('lead2', b * BAR, lead([(m + 12, s, l) for m, s, l in N], ST * 2, n, 6000), .13)
    M.add('soft', 32 * BAR, lead(P, ST * 2, BAR * 8 + ST, soft=True), .3); M.add('lead2', 32 * BAR, lead(P, ST * 2, BAR * 8 + ST, 2600), .14); M.add('fx', 40 * BAR, rise(BAR * 8 - ST * 4, 250, 9500), .24); M.add('fx', 30 * BAR, rise(BAR * 2, 400, 6000), .14); M.add('fx', 62 * BAR, rise(BAR * 2, 400, 8000), .2); M.add('boom', 48 * BAR, boom(), .6); M.add('boom', 32 * BAR, boom(), .5)
    D = ST * 6; d = duck(L + TAIL, hits); b = M.b; wet = b['lead'] * .2 + b['lead2'] * .3 + b['arp'] * .25 + b['pad'] * .25 + b['stab'] * .35 + b['snare'] * .07 + b['roll'] * .2 + b['soft'] * .5 + b['crash'] * .2
    mel = b['lead'] + b['lead2'] + b['soft']; x = b['kick'] + b['snare'] + b['roll'] + b['hat'] + b['crash'] + b['fx'] + b['boom'] + b['bass'] * d + b['sub'] * d + (b['pad'] + b['stab'] + echo(b['stab'], ST * 3) * .4) * (.35 + .65 * d) + (b['arp'] + echo(b['arp'], ST * 3, .5) * .55) * (.5 + .5 * d) + mel + echo(mel, D, .4) * .34 + verb(wet, 2.1) * 1.1 * (.4 + .6 * d)
    N = Mix(I + TAIL); n = I  # 도입부: 3, 2, 1 에 맞춘 북 + 커지는 바람
    for i, s in enumerate((.6, 1.6, 2.6)): N.add('a', s * SR, boom(), .5 + .1 * i); N.add('v', s * SR, chord([40, 52, 59, 64][:2 + i], int(.2 * SR), a=.004, r=.5, f0=2200, f1=500, sus=.5), .3)
    N.add('v', 0, chord([52, 59, 64, 67, 74], n - 2000, a=1.2, r=.05, f0=250, f1=5200), .26); N.add('a', 0, rise(n, 260, 11000), .32)
    for i in range(8): N.add('a', n - int((8 - i) * .125 * SR), S, .1 + .05 * i)
    N.add('a', n, boom(), .6); it = N.b['a'] + N.b['v'] + verb(N.b['v'] + N.b['a'] * .1, 1.6) * .5
    full = np.zeros((2, I + L + TAIL + L)); full[:, :I + TAIL] += it; full[:, I:I + L + TAIL] += x; full[:, I + L:I + L + L] += x[:, :L]; full = full[:, :I + L + int(2.6 * SR)]; save('race', master(full, -13), 128); print('  경기 곡', 'start', I / SR, 'loop', I / SR + 2, 'len', L / SR)

def menu():
    ST = 7350; BAR = ST * 16; L = BAR * 24; TAIL = 5 * SR; M = Mix(L + TAIL); hits = []; K, S = kick(44, 7.5), snare(22); S = flt(S, 'low', 9000); H = hat(90); O = hat(16); prog = ['Em', 'C', 'G', 'D', 'Em', 'C', 'G', 'D', 'Em', 'C', 'Am', 'Bm']
    for b in range(24):
        r, ch = CH[prog[b // 2]]; at = b * BAR; thin = b < 4 or 20 <= b
        for s in ([0, 10] if b % 2 == 0 else [0, 7, 10]): M.add('kick', at + s * ST, K, .62); hits.append((at + s * ST, .8))
        if not b < 2:
            for s in (4, 12): M.add('snare', at + s * ST, S, .42)
        for s in range(0, 16, 1 if b >= 8 else 2):
            if s % 2 == 0 or rng.random() < .7: M.add('hat', at + s * ST, pan(H, .35 * (-1) ** (s // 2)), .48 if s % 4 == 2 else .2)
        if b % 2: M.add('hat', at + 14 * ST, pan(O, -.3), .26)
        M.add('pad', at, chord([m - 12 for m in ch[1:]] + [ch[0]], int(BAR * .99), a=.35, r=.9, f0=900, f1=3200 if b < 8 else 4200), .24); w = r - 12 if r - 12 >= 28 else r
        for s, l, o in ((0, 6, 0), (6, 3, 0), (10, 4, 7 if b % 2 else 0), (14, 2, 12)): n = int(l * ST * .9); q = key(r + o); M.add('sub', at + s * ST, sub(w if o == 0 else key(w + o), n), .24); M.add('bass', at + s * ST, reese(q, n, 300, 1100, 1.5), .13)
        tones = ch + [ch[0] + 12]; seq = [0, 2, 4, 3, 5, 2, 4, 1, 0, 3, 4, 2, 5, 4, 3, 1]
        for s in range(16):
            if not thin or s % 2 == 0: a = s % 8 in (0, 3, 6); M.add('arp', at + s * ST, pluck(tones[seq[s]], int(ST * .8), 6000 if a else 3200, .15, .6 * (-1) ** s), .42 if a else .25)
        if b % 8 == 0: M.add('crash', at, flt(crash(), 'low', 9000), .16)
    M.add('mel', 8 * BAR, lead(A, ST * 2, BAR * 8 + ST, soft=True), .24); M.add('mel2', 8 * BAR, lead(A, ST * 2, BAR * 8 + ST, 3400), .17)
    half = [(71, 0, 6), (79, 6, 2), (78, 8, 7), (76, 16, 5), (74, 22, 2), (76, 24, 7), (72, 32, 6), (76, 38, 2), (81, 40, 7), (78, 48, 6), (74, 54, 2), (71, 56, 8)]
    M.add('mel', 16 * BAR, lead(half, ST * 2, BAR * 8 + ST, soft=True), .26); M.add('mel2', 16 * BAR, lead(half, ST * 2, BAR * 8 + ST, 2400), .07)
    b = M.b; d = duck(L + TAIL, hits, .4, .11); mel = b['mel'] + b['mel2']; x = b['kick'] + b['snare'] + b['hat'] + b['crash'] + (b['sub'] + b['bass'] + b['pad']) * d + b['arp'] + echo(b['arp'], ST * 3, .5) * .6 + mel + echo(mel, ST * 3, .4) * .3 + verb(mel * .5 + b['arp'] * .4 + b['pad'] * .3 + b['snare'] * .3, 2.8, 4200) * 1.1
    full = np.zeros((2, L + L)); k = min(TAIL + L, 2 * L); full[:, :k] += x[:, :k]; full[:, L:] += x[:, :L]; full = full[:, :L + int(2.6 * SR)]; save('menu', master(full, -15, 1.5), 112); print('  메뉴 곡', 'loop', 2.25, 'len', L / SR)
for k in sys.argv[1:] or ('race', 'menu'): {'race': race, 'menu': menu}[k]()
