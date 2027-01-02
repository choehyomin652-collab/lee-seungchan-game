# 차 8대의 몸통 모양 (계산식). y: 길이 (앞이 -), x: 옆, z: 위. 단위 m. 좌우 대칭이라 x 는 절댓값으로 계산해요
import functools, numpy as np
from scipy.interpolate import PchipInterpolator as P
from skimage.measure import marching_cubes
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def mn(*a): return functools.reduce(np.minimum, a)
def mx(*a): return functools.reduce(np.maximum, a)
def cl(a, lo=0., hi=1.): return np.minimum(np.maximum(a, lo), hi)
def li(v, xs, ys):
    if not isinstance(v, GL): return np.interp(v, xs, ys).astype(np.float32)
    o = ys[0]
    for i in range(len(xs) - 1): o = o + (cl(v, xs[i], xs[i + 1]) - xs[i]) * ((ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]))
    return o
def cvx(px, py, pts):
    """볼록한 다각형까지의 거리 (안쪽이 -). 셰이더로도 번역돼요"""
    a = np.array([q[:2] for q in pts], float); e = np.roll(a, -1, 0) - a; n2 = np.roll(e, -1, 0); c = e[:, 0] * n2[:, 1] - e[:, 1] * n2[:, 0]; assert (c > 0).all() or (c < 0).all(), pts; g = 1 if c[0] > 0 else -1; L = np.hypot(e[:, 0], e[:, 1])
    return mx(*[(px - p[0]) * float(g * d[1] / l) - (py - p[1]) * float(g * d[0] / l) for p, d, l in zip(a, e, L)])
def pc(v, xs, ys): return P(xs, ys)(np.clip(v, xs[0], xs[-1])).astype(np.float32)   # 부드러운 곡선 (모양에만)
class GL:
    """계산식을 그대로 따라 걸으면서 GLSL 코드를 적는 기록기: 차 모양을 고치면 화면 코드도 같이 바뀌어요"""
    code = []; ids = {}
    def __init__(s, t): s.t = t
    @staticmethod
    def put(t):
        if t not in GL.ids: GL.ids[t] = f't{len(GL.ids)}'; GL.code.append(f'float {GL.ids[t]} = {t};')
        return GL(GL.ids[t])
    @staticmethod
    def s(v):
        if isinstance(v, GL): return v.t
        q = f'{float(v):.5g}'; return q if '.' in q or 'e' in q else q + '.'
    def __array_ufunc__(s, u, m, *a, **k):
        x = [GL.s(v) for v in a]; n = u.__name__
        if n in ('add', 'subtract') and a[1] is not s and not isinstance(a[1], GL) and float(a[1]) == 0: return a[0]
        if n in ('add', 'subtract', 'multiply', 'divide', 'true_divide'): return GL.put(f"{x[0]} {dict(add='+', subtract='-', multiply='*').get(n, '/')} {x[1] if x[1][0] != '-' else '(' + x[1] + ')'}")
        if n == 'power': return GL.put(f'{x[0]} * {x[0]}' if float(a[1]) == 2 else f'pow(max({x[0]}, 0.), {x[1]})')
        if n == 'square': return GL.put(f'{x[0]} * {x[0]}')
        if n == 'negative': return GL.put(f'-{x[0]}')
        return GL.put(f"{dict(minimum='min', maximum='max', absolute='abs', sqrt='sqrt')[n]}({', '.join(x)})")
    __add__ = lambda s, o: np.add(s, o); __radd__ = lambda s, o: np.add(o, s) if not (not isinstance(o, GL) and float(o) == 0) else s; __sub__ = lambda s, o: np.subtract(s, o); __rsub__ = lambda s, o: np.subtract(o, s); __mul__ = lambda s, o: np.multiply(s, o); __rmul__ = lambda s, o: np.multiply(o, s); __truediv__ = lambda s, o: np.divide(s, o); __rtruediv__ = lambda s, o: np.divide(o, s); __neg__ = lambda s: np.negative(s); __pow__ = lambda s, o: np.power(s, o)
    def clip(s, a, b, **k): return cl(s, a, b)
def loft(x, y, z, st):
    """단면이 둥근 사각형인 덩어리. 줄마다: y, 가운데 x, 반폭, 위, 아래, 각진 정도"""
    st = np.array(st, float); ys = st[:, 0]; yc = np.clip(y, ys[0], ys[-1]); I = lambda i: P(ys, st[:, i])(yc).astype(np.float32)
    cx, a, t, b, n = I(1), I(2), I(3), I(4), I(5); c = t * .42 + b * .58; up = t - c; dn = c - b
    hz = np.where(z > c, up, dn); u = np.abs(x - cx) / a; v = np.abs(z - c) / hz; r = (u ** n + v ** n + 1e-9) ** (1 / n)
    d = (r - 1) * np.minimum(a, np.minimum(up, dn) * 1.1); over = np.maximum(ys[0] - y, y - ys[-1])
    return np.where(over > 0, np.sqrt(np.maximum(d, 0) ** 2 + over ** 2), d)
def rnd(pts, n=4):
    """꼭짓점을 둥글린 다각형. 점마다 (a, b) 또는 (a, b, 둥글기)"""
    o = []; m = len(pts)
    for i, q in enumerate(pts):
        c = np.array(q[:2], float); r = q[2] if len(q) > 2 else 0
        if r <= 0: o.append(c); continue
        A = np.array(pts[i - 1][:2], float) - c; B = np.array(pts[(i + 1) % m][:2], float) - c; la, lb = np.hypot(*A), np.hypot(*B); ra, rb = min(r, la * .48), min(r, lb * .48); p0, p1 = c + A / la * ra, c + B / lb * rb
        for k in range(n + 1): t = k / n; o.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * c + t * t * p1)
    return np.array(o, np.float32)
def sd(px, py, pts):
    """다각형까지의 거리 (안쪽이 -)"""
    V = rnd(pts); d = np.full(np.broadcast(px, py).shape, 1e9, np.float32); s = np.ones_like(d); n = len(V)
    for i in range(n):
        a, b = V[i], V[i - 1]; e = b - a; wx, wy = px - a[0], py - a[1]; t = np.clip((wx * e[0] + wy * e[1]) / (e @ e + 1e-12), 0, 1)
        d = np.minimum(d, (wx - e[0] * t) ** 2 + (wy - e[1] * t) ** 2)
        c1 = py >= a[1]; c2 = py < b[1]; c3 = e[0] * wy > e[1] * wx; f = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3); s = np.where(f, -s, s)
    return s * np.sqrt(d)
def bx(x, y, z, c, h, r=0.): # 둥근 상자
    q = [np.abs(v - c[i]) - h[i] + r for i, v in enumerate((x, y, z))]; return np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(mx(*q), 0) - r
class Body:
    FA, RA, FR, RR, WF, WR, TF, TR = -1.42, 1.40, .345, .365, .30, .35, .985, .985   # 앞·뒤 바퀴의 자리, 반지름, 폭, 바깥 면
    LIM = (1.10, -2.55, 2.55, .04, 1.25); pad = .045; inner = .07; num = (.84, .585, .34, .70)        # 번호: 앞뒤 자리, 높이, 크기, 이보다 바깥 면에만
    def aux(s, x, y, z): return np.full(len(x), -1., np.float32)   # 점에 저장하는 값 하나 더 (카본 덧판 등 식이 복잡한 것)
    def holes(s, x, y, z): return s.cuts(x, y, z)                 # 안이 어두운 구멍
    KEYS = ('glass', 'carb', 'dark', 'two', 'st', 'g1', 'g2', 'g3')
    def glsl(s):
        """paint() 를 GLSL 로 번역해요. x 옆, y 앞뒤, z 높이, ex · au 는 점에 저장한 값"""
        GL.code, GL.ids = [], {}; A = {k: -1. for k in s.KEYS}; A.update(g1=1., g2=1., g3=1.); s.paint(A, GL('x'), GL('y'), GL('z'), GL('ex'), GL('au'), .008 - s.holes(GL('x'), GL('y'), GL('z'))); return ' '.join(GL.code) + ' ' + ' '.join(f"{k}_ = {GL.s(A[k])};" for k in s.KEYS)
    def wells(s, x, y, z):
        d = None
        for a, r, w, t in ((s.FA, s.FR, s.WF, s.TF), (s.RA, s.RR, s.WR, s.TR)):
            q = s.arch(y - a, z - r, r + s.pad); q = np.maximum(q, (t - w - s.inner) - x); d = q if d is None else np.minimum(d, q)
        return d
    def arch(s, y, z, r): return np.sqrt(y * y + np.minimum(z, 0) ** 2 * .25 + np.maximum(z, 0) ** 2) - r
    def f(s, x, y, z): x = np.abs(x).astype(np.float32); return smax(s.solid(x, y, z), -s.cuts(x, y, z), .010)
    def cuts(s, x, y, z): return s.wells(x, y, z)
    def solid(s, x, y, z): return smin(s.base(x, y, z), s.cab(x, y, z), .018)
    def normal(s, v, e=.0025):
        v = v.astype(np.float32); g = []
        for i in range(3): o = np.zeros(3, np.float32); o[i] = e; g.append(s.f(*(v + o).T) - s.f(*(v - o).T))
        g = np.stack(g, 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
    def mesh(s, res):
        w, y0, y1, z0, z1 = s.LIM; X = np.arange(-res * 1.5, w, res, np.float32); Y = np.arange(y0, y1, res, np.float32); Z = np.arange(z0, z1, res, np.float32); V = np.empty((len(X), len(Y), len(Z)), np.float32)
        for i in range(0, len(Y), 60): V[:, i:i + 60] = s.f(*np.meshgrid(X, Y[i:i + 60], Z, indexing='ij'))
        v, t, _, _ = marching_cubes(V, 0, spacing=(res,) * 3); v += np.array([X[0], Y[0], Z[0]]); keep = (v[t][:, :, 0] > -res * .01).all(1) | ((v[t][:, :, 0] > 0).any(1)); t = t[keep]; v[:, 0] = np.maximum(v[:, 0], 0)
        u = np.unique(t); m = np.full(len(v), -1); m[u] = np.arange(len(u)); v = v[u]; t = m[t]
        for _ in range(3): d = s.f(*v.T.astype(np.float32)); n = s.normal(v); v = v - n * np.clip(d, -res, res)[:, None] * .7; v[:, 0] = np.maximum(v[:, 0], 0)
        n = s.normal(v); n[v[:, 0] < 1e-5, 0] = 0; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        nv = len(v); V2 = np.vstack([v, v * [-1, 1, 1]]); N2 = np.vstack([n, n * [-1, 1, 1]]); T2 = np.vstack([t[:, ::-1], t + nv]); a = V2[T2]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        if (fn * N2[T2[:, 0]]).sum(1).mean() < 0: T2 = T2[:, ::-1]
        return V2, T2, N2
    def hit(s, p, d, L=3., n=900):
        """점 p 에서 d 방향으로 쏘아 몸통에 처음 닿는 곳"""
        t = np.linspace(0, L, n, dtype=np.float32); q = np.array(p, np.float32)[:, None] + np.array(d, np.float32)[:, None] * t; k = s.f(*q); i = int(np.argmax(k < 0)); return tuple(float(c) for c in q[:, i])
    def top(s, x, y): return s.hit((x, y, 1.8), (0, 0, -1), 1.75)[2]
    def front(s, x, z): return s.hit((x, -2.9, z), (0, 1, 0), 2.6)[1]
    def back(s, x, z): return s.hit((x, 3.1, z), (0, -1, 0), 2.6)[1]
    def side(s, y, z): return s.hit((1.3, y, z), (-1, 0, 0), 1.3)[0]
    # 줄무늬. a: 무늬 값 st 에서 (가운데, 둘로 벌리기, 반폭, 반복 간격) · am: 그리는 곳 (옆 최소, 높이 최소, 높이 최대, 앞뒤 시작, 끝. 시작 > 끝이면 그 사이만 빼요) · b: 가운데서 잰 (자리, 반폭) · bm: (높이 최소, 앞뒤 시작, 끝)
    ST = dict(a=[0, 0, -1, 0], am=[0, 0, 9, -9, 9], b=[0, -1], bm=[0, -9, 9])
    def stripe(s, t, x, y, z):
        c, e, w, p = s.ST['a']; m, h0, h1, y0, y1 = s.ST['am']; q = t - c
        if p: q = (q + 100 * p) % p - p / 2
        d = w - np.abs(np.abs(q) - e); k = np.minimum(y - y0, y1 - y) if y0 < y1 else np.maximum(y1 - y, y - y0); d = mn(d, x - m, z - h0, h1 - z, k); c, w = s.ST['b']; h0, y0, y1 = s.ST['bm']; return np.maximum(d, mn(w - np.abs(x - c), z - h0, y - y0, y1 - y))
    def attrs(s, v, L):
        x, y, z = np.abs(v[:, 0]).astype(np.float32), v[:, 1].astype(np.float32), v[:, 2].astype(np.float32); A = {k: np.full(len(x), -1., np.float32) for k in ('glass', 'carb', 'dark', 'two', 'st')}; A.update({k: np.full(len(x), 1., np.float32) for k in ('g1', 'g2', 'g3')})
        s.paint(A, x, y, z, s.base(x, y, z) - s.cab(x, y, z) - .010, s.aux(x, y, z), .008 - s.holes(x, y, z)); A['glass'] = np.minimum(A['glass'], -A['dark']); A['carb'] = np.minimum(A['carb'], -A['dark']); A['stripe'] = s.stripe(A['st'], x, y, z); return A
# ---------------------------------------------------------------- 1 크림슨: 르망 프로토타입
class Crimson(Body):
    inner = .015
    ST = dict(Body.ST, a=[0, .028, .017, 0], am=[0, .40, 9, .72, -.90])
    FLAME = [[.2, .46, 2.30]]
    FA, RA, FR, RR = -1.46, 1.44, .345, .365; LIM = (1.13, -2.62, 2.72, .04, 1.26)
    FF = [(-2.44,.70,.08,.34,.16,2.6),(-2.30,.735,.17,.475,.13,2.7),(-2.12,.76,.205,.575,.12,2.7),(-1.85,.78,.228,.70,.12,2.6),(-1.46,.79,.235,.79,.12,2.6),(-1.1,.79,.23,.765,.12,2.6),(-.7,.775,.21,.67,.13,2.6),(-.25,.745,.185,.585,.15,2.6),(.3,.70,.15,.52,.2,2.6)]
    TUB = [(-2.46,0,.10,.27,.19,1.7),(-2.3,0,.17,.32,.165,1.6),(-2.0,0,.245,.405,.15,1.55),(-1.6,0,.32,.51,.14,1.6),(-1.2,0,.40,.61,.13,1.75),(-.9,0,.46,.65,.13,2.0),(-.4,0,.52,.66,.12,2.4),(.6,0,.54,.68,.12,2.6),(1.5,0,.5,.64,.14,2.6),(2.25,0,.42,.56,.22,2.8)]
    POD = [(-.72,.62,.10,.44,.16,2.8),(-.45,.63,.22,.53,.13,3.0),(0,.64,.29,.61,.12,3.2),(.5,.655,.305,.685,.12,3.2),(1.0,.67,.30,.74,.12,3.0),(1.5,.67,.26,.74,.14,2.8)]
    RF = [(.35,.70,.13,.60,.16,2.6),(.7,.745,.205,.735,.13,2.5),(1.05,.775,.24,.85,.12,2.5),(1.42,.785,.25,.905,.12,2.5),(1.8,.78,.24,.875,.12,2.5),(2.12,.765,.205,.79,.18,2.4),(2.38,.745,.15,.70,.30,2.3),(2.52,.735,.04,.60,.50,2.2)]
    CAN = [(-1.28,0,.14,.585,.42,2.0),(-1.08,0,.33,.675,.42,2.15),(-.75,0,.455,.825,.4,2.3),(-.35,0,.52,.965,.4,2.45),(.05,0,.535,1.02,.4,2.5),(.45,0,.50,1.005,.4,2.45),(1.0,0,.40,.92,.4,2.2),(1.5,0,.29,.82,.4,2.0),(2.0,0,.20,.73,.4,2.0),(2.35,0,.10,.65,.42,2.0)]
    def cab(s, x, y, z): return loft(x, y, z, s.CAN)
    def base(s, x, y, z):
        d = smin(loft(x, y, z, s.FF), smin(loft(x, y, z, s.POD), loft(x, y, z, s.RF), .10), .075); d = smin(d, loft(x, y, z, s.TUB), .03)
        return smin(d, np.maximum(np.maximum(x - .72, z - (.70 - .10 * cl(y - 1.5))), np.maximum(.30 - z, np.maximum(1.2 - y, y - 2.36))), .05)
    def solid(s, x, y, z):
        d = smin(s.base(x, y, z), s.cab(x, y, z), .022); zc = 1.03 - .16 * np.clip(y - .25, 0, 2); d = smin(d, np.maximum((np.sqrt((x / .15) ** 2 + ((z - zc) / .060) ** 2) - 1) * .060, np.maximum(.10 - y, y - 1.5)), .035)
        d = smax(d, (-2.265 + .42 * (z - .16)) - y + .30 * np.maximum(x - .80, 0) - 9 * cl(.50 - x), .022); return smax(smax(d, .10 - z, .02), y - 2.44, .02)
    def aux(s, x, y, z): return mn(loft(x, y, z, s.FF), loft(x, y, z, s.POD), loft(x, y, z, s.RF), s.cab(x, y, z)) - loft(x, y, z, s.TUB) - .004 - 3 * np.maximum(y - .2, 0)
    def duct(s, x, y, z): return np.maximum(np.maximum((.90 - .30 * cl((y + .52) / 1.1)) - x, np.abs(y + .05) - .60), np.maximum(z - (.50 + .07 * (y + .5)), .20 - z))
    def cuts(s, x, y, z): return np.minimum(s.duct(x, y, z), s.holes(x, y, z))
    def holes(s, x, y, z):
        b = np.maximum(np.sqrt(((z - .60) / .115) ** 2 + ((x - .80) / .125) ** 2) * .115 - .115, np.maximum(.56 - y, y - .95)); c = np.maximum((np.sqrt((x / .118) ** 2 + ((z - 1.046) / .030) ** 2) - 1) * .030, np.maximum(.05 - y, y - .45))
        t = np.maximum(np.maximum(x - .80, np.abs(z - .44) - .145), 2.30 - y); return mn(b, c, t, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        g = np.minimum(np.minimum(ex, (.60 - (z - .72) * .55) - y), np.maximum(-(y + .20), np.minimum((.952 - .10 * cl(y - .2)) - z, y + .155)))
        lens = np.minimum(np.minimum(-2.245 + .42 * (z - .16) + .30 * np.maximum(x - .80, 0) - y, z - .215), x - .56); A['glass'] = np.maximum(g, lens)
        sill = (.235 + .05 * np.clip(y + .6, 0, 2) - .10 * cl(-1.1 - y)) - z
        pil = np.minimum(np.minimum(ex + .004, np.maximum(.03 - np.abs(y + .178), z - (.932 - .10 * cl(y - .2)))), .66 - y); A['carb'] = mx(au, sill, np.minimum(y - 2.06, .655 - z), pil)
        A['carb'] = np.maximum(A['carb'], .008 - s.duct(x, y, z))
        cx = li(y, [q[0] for q in s.FF if q[0] < .1] + [q[0] for q in s.RF], [q[1] for q in s.FF if q[0] < .1] + [q[1] for q in s.RF]); A['st'] = x - cx
        A['g1'] = np.minimum(y + .66 + (z - .5) * .35, z - .30); A['g2'] = np.minimum(y - .46 - (z - .5) * .45, x - .5); A['g3'] = np.minimum(y - 1.99, x - .3)
# ---------------------------------------------------------------- 8 타이탄: 와이드 머슬카
class Titan(Body):
    ST = dict(Body.ST, a=[-.028, 0, .011, 0])
    FLAME = [[.56, .30, 2.42]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.45, 1.38, .355, .375, .32, .40, 1.0, 1.0; LIM = (1.10, -2.55, 2.55, .06, 1.34); num = (.06, .60, .40, .70)
    S = [(-2.30,.17),(-2.37,.34,.03),(-2.43,.70,.05),(-2.34,.815,.06),(-.40,.915,.2),(.7,.92,.2),(2.24,.965,.05),(2.43,1.02,.025),(2.36,.80,.03),(2.38,.50,.05),(2.24,.24,.05),(2.05,.17)]
    G = [(-.78,.70),(-.56,.90),(.10,1.265,.14),(.66,1.275,.28),(1.86,.99,.12),(2.02,.70)]
    def flare(s, x, y, z):
        o = None
        for a, r in ((s.FA, s.FR), (s.RA, s.RR)):
            n = 3.4; q = ((np.abs(y - a) / (r + .155)) ** n + (np.abs(np.maximum(z - r, -.3)) / (r + .115)) ** n + 1e-9) ** (1 / n) - 1; q = q * (r + .12); q = smax(q, x - (1.012 - .10 * np.maximum(z - .62, 0)), .03); q = np.maximum(np.maximum(q, .62 - x), .20 - z); o = q if o is None else np.minimum(o, q)
        return o
    def base(s, x, y, z):
        hw = pc(y, [-2.45,-2.2,-1.45,-.6,.3,1.4,2.2,2.45], [.80,.90,.935,.90,.90,.955,.925,.86]); hz = pc(z, [.1,.42,.66,.92,1.1], [-.07,-.012,0,-.055,-.13])
        dome = .030 * cl((.44 - x) / .10) * cl((-.45 - y) / .2) * cl((y + 2.3) / .5); d = smax(sd(y, z - dome + .05 * np.maximum(x - .5, 0) ** 2 * 2, s.S), x - hw - hz, .045)
        scp = np.maximum(sd(y, z, [(-1.42,.80),(-1.36,1.005,.02),(-.60,.97,.06),(-.45,.86)]), x - .235 + (z - .9) * .12); return smin(smin(d, s.flare(x, y, z), .018), scp, .012)
    def cab(s, x, y, z): yy = y - .17 * (x / .7) ** 2 * cl((.5 - y) / .8); return smax(sd(yy, z, s.G), (x - li(y, [-.6,.5,1.95], [.80,.79,.66]) + (z - .90) * .50) * .90, .06)
    def cuts(s, x, y, z):
        gr = np.maximum(np.maximum(np.abs(z - .575) - .125, x - .80), y + 2.27 + .25 * (z - .575)); lo = np.maximum(np.maximum(np.abs(z - .285) - .065, x - .56), y + 2.24); sc = np.maximum(np.maximum(np.abs(z - .945) - .038, x - .19), np.maximum(y + 1.22, -1.6 - y))
        tl = np.maximum(np.maximum(np.abs(z - .665) - .115, x - .82), 2.325 - y); v = np.maximum(np.maximum(np.abs(z - .62 - .25 * (y + .74)) - .035, np.abs(y + .74) - .13), .86 - x); return mn(gr, lo, sc, tl, v, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        t = .90 - (z - .90) * .30; sidew = np.minimum(np.minimum(1.215 - .16 * np.clip(y - .55, 0, 2) ** 1.4 - z, y - (-.60 + (z - .90) * 1.72) - .075), np.minimum(1.18 - .55 * (z - .9) - y, np.abs(y - .40 - .1 * (z - 1)) - .028)); wind = np.minimum((-.60 + (z - .90) * 1.80 + .30 * x * x) + .02 - y, .64 - .42 * (z - .9) - x); rear = np.minimum(np.minimum(y - .96, .47 - x), 1.72 - y)
        A['glass'] = np.minimum(ex, np.maximum(np.maximum(sidew, wind), rear)); A['carb'] = mx(.235 - z, au, np.minimum(y - 2.30, .56 - z))
        A['two'] = (.46 + .035 * (y + 2.4)) - z; A['st'] = A['two']; hd = np.minimum(np.minimum(.72 - x, -.52 - y), y + 2.26); A['g1'] = np.minimum(np.minimum(y + .56, .98 - .25 * cl((.5 - z) * 2) - y), z - .27); A['g2'] = np.minimum(hd, z - .6); A['g3'] = np.minimum(np.minimum(y - 1.90, .66 - x), z - .85)
    def aux(s, x, y, z): return s.smooth(x, y, z) - s.flare(x, y, z) - .004
    def smooth(s, x, y, z): hw = pc(y, [-2.45,-2.2,-1.45,-.6,.3,1.4,2.2,2.45], [.80,.90,.935,.90,.90,.955,.925,.86]); return smax(sd(y, z + .05 * np.maximum(x - .5, 0) ** 2 * 2, s.S), x - hw - pc(z, [.1,.42,.66,.92,1.1], [-.07,-.012,0,-.055,-.13]), .045)
# ---------------------------------------------------------------- 27 블레이드: 쐐기형 슈퍼카
class Blade(Body):
    inner = .03
    ST = dict(Body.ST, a=[.05, 0, .014, 0])
    FLAME = [[.115, .62, 2.36]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.40, 1.36, .335, .37, .29, .37, .965, .99; LIM = (1.10, -2.60, 2.50, .05, 1.20); num = (-.16, .46, .30, .70); pad = .04
    S = [(-2.25,.13),(-2.46,.245,.01),(-2.47,.30,.01),(-.95,.70,.03),(.55,.79,.1),(1.35,.90,.06),(2.26,.875,.01),(2.33,.80,.01),(2.12,.40,.02),(2.05,.17)]
    G = [(-1.22,.58),(-.02,1.095,.04),(.52,1.10,.06),(2.20,.895,.01),(2.24,.60)]
    def arch(s, y, z, r): y = np.abs(y); return mx(y - r * 1.02, (y * .80 + z * .60) - r * .985, z - r * .95)
    def base(s, x, y, z):
        hw = pc(y, [-2.5,-2.15,-1.85,-1.4,-.45,.35,1.25,2.05,2.35], [.50,.80,.935,.975,.905,.925,1.0,.985,.90]); hz = li(z, [.10,.60,.90,1.2], [-.14,0,-.13,-.28]); d = smax(sd(y - .16 * x, z, s.S), (x - hw - hz) * .94, .012)
        fe = mx(sd(y, z, [(-2.24,.34),(-1.66,.765,.06),(-1.10,.785,.06),(-.30,.72),(-.3,.5),(-2.2,.3)]), x - hw - hz + .008, (.56 - .25 * (y + 1.4) * cl(-y - .9) + .55 * (z - .62)) - x); return smin(d, fe, .010)
    def cab(s, x, y, z):
        yy = y - .22 * x * cl((.3 - y) / .9); d = smax(sd(yy, z, s.G), (x - li(y, [-1.1,.4,1.3,2.3], [.74,.80,.86,.90]) + (z - .72) * .78) * .80, .014)
        ch = np.maximum((li(y, [.5,.72,1.25,2.3], [1.2,1.055,.865,.845]) - z), x - li(y, [.6,1.0,2.3], [.40,.50,.62])); return smax(d, -ch, .008)
    def cuts(s, x, y, z):
        it = np.maximum(cvx(y, z, [(-.10,.585),(.98,.735),(.98,.40),(.62,.36)]), (.925 - .24 * cl((y + .10) / .8)) - x); fr = np.maximum(np.maximum(cvx(x, z, [(.26,.165),(.80,.185),(.84,.31),(.34,.235)]), y + 1.98), -2.7 - y)
        rr = np.maximum(cvx(x, z, [(-.5,.50),(.80,.50),(.90,.75),(-.5,.75)]), 2.13 + .25 * (z - .5) - y); return mn(it, fr, rr, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        yw = -1.10 + (z - .63) * 2.33; wind = np.minimum(yw + .22 * x + .06 - y, .66 - .78 * (z - .74) - x); side = np.minimum(np.minimum(1.03 - .05 * cl(y) - z, y - yw - .22 * x - .10), np.minimum(.72 - .9 * (z - .8) - y, 1.)); A['glass'] = np.minimum(ex - .004, np.maximum(wind, side)); A['glass'] = np.maximum(np.minimum(A['glass'], 1.072 - z), mn(.052 - np.abs(z - .508), -1.78 - y, x - .56))
        deck = np.minimum(np.minimum(li(y, [.6,1.0,2.3], [.40,.50,.62]) - .004 - x, y - .66), np.minimum(2.16 - y, 1.)); A['dark'] = np.maximum(A['dark'], np.minimum(deck, z - .80))
        A['carb'] = mx(.215 + .05 * cl(y + .9) - z, np.minimum(y - 2.0, .48 - z), np.minimum(-2.02 + .1 * x - y, .235 - z), np.minimum(z - 1.075, y - .0)); A['two'] = (y * .62 - .42) - (z - .5) * 1.1; A['st'] = A['two']
        A['g1'] = np.minimum(np.minimum(y + .72 - (z - .5) * .5, .50 + (z - .5) * .9 - y), z - .25); A['g2'] = np.minimum(np.minimum(.60 + .1 * (y + 1.5) - x, -1.02 + .2 * x - y), y + 2.22 - .2 * x); A['g2'] = np.minimum(A['g2'], z - .33); A['g3'] = np.minimum(y - 1.95, x - .64)
# ---------------------------------------------------------------- 5 플래시: 지붕 없는 스피드스터
class Flash(Body):
    inner = .03
    ST = dict(Body.ST, a=[.030, 0, .012, 0], am=[0, .40, 9, -9, 9])
    FLAME = [[.085, .50, 2.36]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.36, 1.28, .335, .355, .28, .34, .955, .975; LIM = (1.06, -2.45, 2.42, .05, 1.10); num = (-.08, .44, .30, .70)
    B = [(-2.30,0,.44,.37,.20,2.0),(-2.18,0,.66,.46,.15,2.2),(-1.9,0,.82,.55,.12,2.6),(-1.36,0,.885,.63,.11,3.0),(-.6,0,.885,.665,.11,3.2),(.1,0,.885,.69,.11,3.2),(.8,0,.91,.735,.11,3.0),(1.35,0,.925,.775,.11,2.9),(1.95,0,.87,.765,.15,2.7),(2.25,0,.77,.755,.34,2.6)]
    F = [(-2.16,.66,.10,.40,.2,2.2),(-1.95,.70,.19,.585,.15,2.3),(-1.62,.72,.232,.76,.13,2.5),(-1.30,.725,.24,.812,.13,2.5),(-.85,.72,.22,.745,.13,2.4),(-.3,.70,.17,.62,.15,2.3)]
    R = [(.35,.72,.15,.68,.16,2.3),(.8,.735,.215,.81,.13,2.3),(1.28,.745,.235,.875,.12,2.3),(1.75,.735,.215,.83,.14,2.3),(2.22,.70,.13,.72,.3,2.3)]
    H = [(.30,.335,.17,.92,.5,2.3),(.42,.335,.185,.975,.5,2.3),(.62,.335,.18,.975,.5,2.3),(1.1,.33,.15,.90,.5,2.2),(1.7,.31,.105,.815,.5,2.1),(2.2,.28,.05,.76,.5,2.0)]
    def base(s, x, y, z):
        d = smin(smin(loft(x, y, z, s.B), loft(x, y, z, s.F), .10), loft(x, y, z, s.R), .10); tail = np.maximum(sd(y, z, [(1.7,.60),(1.95,.765,.15),(2.30,.845,.012),(2.33,.825,.01),(2.24,.66)]), x - .80 + .25 * np.maximum(y - 2, 0)); return smin(d, tail, .05)
    def cab(s, x, y, z): return loft(x, y, z, s.H)
    def solid(s, x, y, z):
        cowl = np.maximum(sd(y, z, [(-.80,.60),(-.42,.755,.10),(-.28,.765,.02),(-.1,.60)]), x - .66); return smin(smin(s.base(x, y, z), cowl, .09), s.cab(x, y, z), .05)
    def cuts(s, x, y, z):
        u = x - .335; ck = np.maximum((np.sqrt((u / .262) ** 2 + ((y + .01) / .36) ** 2) - 1) * .26, .30 - z); m = np.maximum((((x / .52) ** 2.6 + (np.abs(z - .325) / .085) ** 2.6 + 1e-9) ** (1 / 2.6) - 1) * .085, y + 2.05)
        g = np.maximum((((np.abs(y - .60) / .22) ** 2 + ((z - .52 - .12 * (y - .6)) / .12) ** 2 + 1e-9) ** .5 - 1) * .12, .84 - .10 * cl((y - .38) / .4) - x); rr = np.maximum(np.maximum(np.abs(z - .50) - .10, x - .62), 2.20 - y); return mn(ck, m, g * 1., rr, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        A['carb'] = mx(.20 + .03 * cl(y + .5) - z, np.minimum(y - 2.10, .62 - z)); A['two'] = li(y, [-2.3,-.5,.4,2.3], [.30,.62,.60,.44]) - x; A['st'] = -A['two']
        A['g1'] = np.minimum(np.minimum(y + .50, .40 - y), np.minimum(z - .28, .60 - z)); A['g2'] = np.minimum(np.minimum(y - .98, .56 - x), 2.02 - y); A['g2'] = np.minimum(A['g2'], z - .6); A['g3'] = np.minimum(-.62 - y, z - .55)
# ---------------------------------------------------------------- 33 오로라: 꼬리가 둘로 갈라진 유선형
class Aurora(Body):
    ST = dict(Body.ST, a=[.05, 0, .013, 0], am=[.42, 0, 9, -9, 9])
    FLAME = [[0, .435, 2.64]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.34, 1.34, .335, .335, .25, .24, .925, .895; LIM = (1.10, -2.55, 2.92, .05, 1.16); num = (.62, .47, .32, .70)
    B = [(-2.42,0,.22,.31,.21,1.9),(-2.25,0,.46,.39,.16,1.9),(-1.9,0,.60,.50,.12,1.9),(-1.3,0,.64,.60,.11,2.0),(-.6,0,.66,.66,.10,2.2),(.3,0,.62,.68,.10,2.3),(1.1,0,.46,.64,.12,2.2),(1.8,0,.27,.57,.18,2.0),(2.4,0,.11,.49,.27,1.9),(2.62,0,.04,.43,.36,1.9)]
    F = [(-2.22,.63,.07,.36,.18,2.0),(-1.95,.685,.18,.56,.13,2.2),(-1.6,.70,.235,.735,.11,2.4),(-1.28,.70,.25,.785,.11,2.4),(-.75,.70,.24,.72,.10,2.4),(-.1,.715,.21,.62,.10,2.4),(.5,.74,.19,.60,.10,2.4)]
    R = [(-.1,.73,.12,.52,.12,2.3),(.5,.755,.20,.70,.11,2.5),(1.05,.765,.225,.815,.10,2.8),(1.6,.77,.22,.815,.11,2.8),(2.2,.775,.17,.72,.17,2.4),(2.65,.775,.10,.585,.28,2.1),(2.84,.77,.035,.50,.40,2.0)]
    C = [(-1.42,0,.10,.58,.42,1.9),(-1.2,0,.27,.70,.42,2.0),(-.8,0,.43,.895,.4,2.1),(-.35,0,.49,1.03,.4,2.2),(.1,0,.48,1.065,.4,2.2),(.6,0,.41,1.02,.4,2.1),(1.2,0,.28,.88,.4,2.0),(1.8,0,.14,.70,.4,1.9),(2.15,0,.05,.58,.42,1.9)]
    def wells(s, x, y, z):
        f = np.maximum(np.sqrt((y - s.FA) ** 2 + (z - s.FR) ** 2) - s.FR - .035, (s.TF - s.WF - .07) - x); r = np.maximum(np.sqrt((y - s.RA) ** 2 + (z - s.RR) ** 2) - s.RR - .04, np.maximum((s.TR - s.WR - .05) - x, np.minimum(x - s.TR - .008, z - .235))); return np.minimum(f, r)
    def base(s, x, y, z): br = bx(x, y, z, (.35, 1.05, .30), (.42, .85, .14), .10); return smin(smin(smin(loft(x, y, z, s.F), loft(x, y, z, s.R), .12), loft(x, y, z, s.B), .07), br, .06)
    def cab(s, x, y, z): return loft(x, y, z, s.C)
    def cuts(s, x, y, z):
        m = np.maximum(cvx(x, z, [(.30,.20,.02),(.60,.20,.03),(.60,.32,.05),(.34,.28,.03)]), y + 1.95); v = np.maximum(np.maximum(np.abs(z - .47 - .05 * (y + .3)) - .055, np.abs(y + .52) - .30), (.94 - .16 * cl((y + .82) / .6)) - x); return mn(m, v, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        A['glass'] = np.minimum(np.minimum(ex, 1.02 - .12 * (z - .7) - y), np.maximum(np.abs(y - .26 - .5 * (1.0 - z)) - .03, -1.)); A['carb'] = mx(.185 - z, np.minimum(np.minimum(y - 1.0, .55 - x), .30 - z), np.minimum(ex, y - 1.02 + .12 * (z - .7)))
        t = (y - .35) * .9 - (z - .45) * .8; A['two'] = np.minimum(t, x - .42); A['st'] = t; A['g1'] = np.minimum(np.minimum(y + .62 + .3 * (z - .5), .36 + .5 * (z - .4) - y), z - .24); A['g2'] = np.minimum(-1.10 - .6 * x * x - y + .5 * x, .9); A['g2'] = np.minimum(A['g2'], z - .42); A['g3'] = np.minimum(np.minimum(y - s.RA + .46, s.RA + .46 - y), np.minimum(x - .80, .52 - z))
# ---------------------------------------------------------------- 64 그래파이트: 사막 랠리카
class Graphite(Body):
    ST = dict(Body.ST, a=[0, 0, .052, .17], am=[.5, .55, .95, .34, .90], b=[.25, .05], bm=[.90, -1.95, -1.0])
    FLAME = [[.50, .42, 2.24]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.36, 1.34, .425, .425, .30, .30, 1.0, 1.0; LIM = (1.10, -2.40, 2.40, .20, 1.66); num = (.06, .74, .40, .70); pad = .075
    S = [(-1.98,.36),(-2.20,.54,.02),(-2.24,.80,.03),(-2.08,.93,.03),(-.92,1.035,.05),(.8,1.07,.2),(1.98,1.05,.03),(2.14,.96,.02),(2.16,.72,.03),(1.96,.40,.02)]
    G = [(-1.14,.86),(-.94,1.03),(-.28,1.50,.04),(.86,1.525,.05),(1.66,1.10,.03),(1.72,.9)]
    def arch(s, y, z, r): y = np.abs(y); return mx(y - r, (y * .74 + z * .67) - r * .97, z - r * .93)
    def flare(s, x, y, z):
        o = None
        for a, r in ((s.FA, s.FR), (s.RA, s.RR)): q = np.maximum(s.arch(y - a, z - r, r + .165), x - (1.012 - .55 * np.maximum(z - .86, 0))); q = np.maximum(np.maximum(q, .66 - x), .42 - z); o = q if o is None else np.minimum(o, q)
        return o
    def aux(s, x, y, z): return s.low(x, y, z) - s.flare(x, y, z) - .003
    def low(s, x, y, z): hw = li(y, [-2.3,-2.0,-1.3,-.4,.5,1.4,2.0,2.2], [.70,.86,.90,.885,.89,.90,.875,.80]); hz = li(z, [.3,.72,1.08,1.3], [-.10,0,-.075,-.2]); return smax(sd(y - .14 * x, z, s.S), x - hw - hz, .014)
    def base(s, x, y, z): return smin(s.low(x, y, z), s.flare(x, y, z), .008)
    def cab(s, x, y, z):
        yy = y - .12 * x * cl((.2 - y) / .8); d = smax(sd(yy, z, s.G), (x - li(y, [-1,.6,1.7], [.80,.80,.74]) + (z - 1.03) * .36) * .94, .018); sc = np.maximum(sd(y, z, [(-.12,1.44),(-.08,1.615,.01),(.35,1.60,.03),(.75,1.50)]), x - .22 + (z - 1.5) * .2); return smin(d, sc, .008)
    def cuts(s, x, y, z):
        g = np.maximum(np.maximum(np.abs(z - .715) - .085, x - .50), y + 2.13); sc = np.maximum(np.maximum(np.abs(z - 1.565) - .030, x - .175), np.maximum(y - .02, -.4 - y)); v = np.maximum(cvx(y, z, [(.50,1.14),(1.02,1.14),(.84,1.34),(.62,1.38)]), .60 - x)
        rr = np.maximum(np.maximum(np.abs(z - .66) - .07, x - .60), 2.10 - y); h = np.maximum(np.maximum(np.abs(y + 1.25) - .17 - .0, np.abs(x - .36) - .11), .95 - z + .0 * y); return mn(g, sc, v, rr, h, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        yw = -.94 + (z - 1.03) * 1.405; wind = np.minimum(yw + .12 * x + .05 - y, .735 - .36 * (z - 1.03) - x); side = np.minimum(np.minimum(1.435 - z, y - yw - .12 * x - .075), .44 - .15 * (z - 1.1) - y); A['glass'] = np.minimum(np.minimum(ex - .006, 1.46 - z), np.maximum(wind, side))
        A['carb'] = mx(.50 - z, au, z - 1.47, np.minimum(y - .98, ex)); A['st'] = y - .62 - (z - .75) * .75
        A['g1'] = np.minimum(np.minimum(y + .78 - .2 * (z - .8), .46 - .1 * (z - .8) - y), np.minimum(z - .56, 1.045 - z)); A['g2'] = np.minimum(np.minimum(.60 - x, -1.02 - y), z - .85); A['g3'] = np.minimum(y - 1.90, z - .5)
# ---------------------------------------------------------------- 11 하운드: 긴 보닛 패스트백 GT
class Hound(Body):
    inner = .03
    ST = dict(Body.ST, a=[.125, 0, .010, 0], am=[0, .5, 9, -9, 9], b=[0, .085], bm=[.5, -9, 9])
    FLAME = [[.40, .385, 2.42]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.44, 1.34, .345, .36, .28, .34, .955, .975; LIM = (1.08, -2.50, 2.50, .05, 1.30); num = (.00, .56, .36, .70)
    B = [(-2.36,0,.34,.50,.30,2.2),(-2.24,0,.58,.60,.20,2.3),(-1.95,0,.78,.69,.14,2.6),(-1.44,0,.865,.765,.12,2.9),(-.7,0,.865,.82,.12,3.1),(.1,0,.855,.845,.12,3.1),(.8,0,.88,.855,.12,3.0),(1.35,0,.91,.875,.12,2.9),(1.9,0,.86,.88,.17,2.8),(2.22,0,.77,.875,.34,2.7)]
    F = [(-2.26,.60,.09,.50,.30,2.0),(-2.05,.67,.175,.66,.18,2.1),(-1.7,.705,.243,.79,.14,2.6),(-1.40,.71,.255,.83,.13,2.6),(-.9,.70,.22,.775,.13,2.4),(-.3,.68,.17,.70,.15,2.4)]
    R = [(.30,.69,.15,.74,.16,2.3),(.85,.73,.215,.87,.13,2.3),(1.34,.745,.235,.94,.12,2.3),(1.85,.725,.20,.91,.16,2.3),(2.24,.68,.13,.86,.32,2.3)]
    C = [(-.62,0,.36,.83,.5,2.2),(-.42,0,.555,.94,.5,2.5),(-.05,0,.635,1.115,.5,2.7),(.28,0,.655,1.205,.5,2.7),(.62,0,.645,1.215,.5,2.6),(1.1,0,.58,1.15,.5,2.4),(1.6,0,.48,1.025,.5,2.2),(2.1,0,.38,.90,.5,2.1)]
    def base(s, x, y, z):
        d = smin(smin(loft(x, y, z, s.B), loft(x, y, z, s.F), .085), loft(x, y, z, s.R), .09); tail = np.maximum(sd(y, z, [(1.72,.70),(1.98,.90,.12),(2.34,1.015,.01),(2.365,.995,.01),(2.24,.78)]), x - .78 + .3 * np.maximum(y - 2, 0)); return smin(d, tail, .05)
    def cab(s, x, y, z): return loft(x, y, z, s.C)
    def solid(s, x, y, z): hb = np.maximum(sd(y, z, [(-2.0,.66),(-1.5,.80,.2),(-.75,.885,.2),(-.35,.84)]), x - .26 - .08 * (y + 1.5)); return smin(smin(s.base(x, y, z), hb, .05), s.cab(x, y, z), .030)
    def cuts(s, x, y, z):
        m = np.maximum(cvx(x, z, [(-.5,.25),(.40,.255),(.60,.335),(.50,.455),(-.5,.49)]), y + 2.12); lo = np.maximum(cvx(x, z, [(.66,.24),(.80,.28),(.80,.43,.02),(.69,.40)]), y + 1.98); g = None
        for k in range(3): yy = y + .86 - .105 * k - .30 * (z - .58); q = np.maximum(np.maximum(np.abs(yy) - .030, np.abs(z - .575) - .115 + .012 * k), .83 - x); g = q if g is None else np.minimum(g, q)
        rr = np.maximum(cvx(x, z, [(-.5,.69),(.76,.60),(.76,.79),(.30,.79),(-.5,.73)]), 2.19 - y); return mn(m, lo, g, rr, s.wells(x, y, z))
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        yw = -.60 + (z - .84) * 1.95; wind = np.minimum(yw + .30 * x * x + .045 - y, .60 - .22 * (z - .84) - x); side = np.minimum(np.minimum(np.minimum(1.145 - .22 * np.clip(y - .5, 0, 2) ** 1.5 - z, y - yw - .30 * x * x - .035), 1.20 - y), np.abs(y - .50 - .15 * (z - 1)) - .026); rear = np.minimum(np.minimum(y - .98, .40 - .14 * (y - 1) - x), 1.80 - y); A['glass'] = np.minimum(ex - .004, np.maximum(np.maximum(wind, side), rear))
        A['carb'] = mx(.195 + .02 * cl(y + .5) - z, np.minimum(y - 2.06, .54 - z)); A['st'] = x; A['g1'] = np.minimum(np.minimum(y + .46, .84 + .3 * (z - .5) - y), np.minimum(z - .25, 9.)); A['g2'] = np.minimum(np.minimum(.56 + .05 * (y + 2) - x, -.66 + .2 * x * x - y), y + 2.16 - .25 * x * x); A['g2'] = np.minimum(A['g2'], z - .55); A['g3'] = np.minimum(np.minimum(y - 1.86, .58 - x), z - .8)
# ---------------------------------------------------------------- 70 볼트: 바퀴가 드러난 포뮬러
class Bolt(Body):
    ST = dict(Body.ST, a=[.05, 0, .013, 0])
    FLAME = [[0, .46, 2.22]]
    FA, RA, FR, RR, WF, WR, TF, TR = -1.50, 1.48, .345, .36, .30, .39, 1.0, 1.0; LIM = (.95, -2.62, 2.30, .05, 1.06); num = (.52, .36, .30, .55)
    B = [(-2.52,0,.085,.285,.20,2.4),(-2.35,0,.115,.325,.205,2.5),(-1.9,0,.150,.425,.215,2.7),(-1.4,0,.195,.535,.195,3.0),(-.95,0,.245,.625,.15,3.2),(-.5,0,.30,.675,.11,3.4),(0,0,.33,.69,.09,3.4),(.5,0,.32,.69,.09,3.2),(1.0,0,.235,.62,.10,2.9),(1.5,0,.155,.52,.13,2.6),(2.05,0,.085,.42,.22,2.4),(2.15,0,.05,.39,.26,2.4)]
    A = [(.25,0,.155,.975,.5,2.3),(.36,0,.165,.985,.5,2.3),(.62,0,.165,.955,.5,2.3),(1.0,0,.125,.84,.4,2.2),(1.5,0,.080,.69,.3,2.1),(2.0,0,.045,.52,.3,2.0)]
    D = [(-.42,.545,.17,.535,.20,4),(-.34,.55,.215,.56,.15,4),(0,.555,.235,.565,.10,3.8),(.45,.53,.235,.535,.09,3.4),(.85,.46,.20,.465,.09,3.0),(1.25,.36,.14,.37,.09,2.6),(1.6,.27,.07,.28,.10,2.4)]
    def base(s, x, y, z): return smin(loft(x, y, z, s.B), loft(x, y, z, s.D), .05)
    def cab(s, x, y, z): return loft(x, y, z, s.A)
    def solid(s, x, y, z): return smin(s.base(x, y, z), s.cab(x, y, z), .05)
    def cuts(s, x, y, z):
        c = np.maximum((np.sqrt((x / .225) ** 2 + ((y + .06) / .36) ** 2) - 1) * .22, .34 - z); p = np.maximum(bx(x, y, z, (.56, -.42, .415), (.155, .22, .085), .03), -1.); a = np.maximum((np.sqrt((x / .115) ** 2 + ((z - .880) / .055) ** 2) - 1) * .06, y - .42); return mn(c, p, a)
    def paint(s, A, x, y, z, ex, au, dk):
        A['dark'] = dk
        A['carb'] = mx(.165 - z, np.minimum(-2.28 - y, 1.)); t = (y - .10) * .8 - (z - .45) * .9; A['two'] = np.maximum(t, np.minimum(-1.62 - y + (z - .3) * .6, 1.)); A['st'] = A['two']; A['g1'] = y + 1.08 + .2 * (z - .4); A['g2'] = np.minimum(y - .62 - .4 * (z - .5), z - .58); A['g3'] = np.minimum(y + .12 + .35 * (z - .3), x - .40)
FLEET = dict(crimson=Crimson, titan=Titan, blade=Blade, flash=Flash, aurora=Aurora, graphite=Graphite, hound=Hound, bolt=Bolt)
if __name__ == '__main__':
    import time, sys
    for k in sys.argv[1:] or FLEET: t = time.time(); v, f, n = FLEET[k]().mesh(.02); print(k, v.shape, f.shape, round(time.time() - t, 1), v.min(0).round(2), v.max(0).round(2), flush=True)
