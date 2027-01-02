# 몸통(shape.py)에 부품(날개 · 불빛 · 바퀴 · 배기구 …)을 붙여 블렌더 물체로 만들어요
import bpy, bmesh, numpy as np, math, os
from shape import FLEET
Q = dict(hi=True)                                            # 게임용 가벼운 모양을 만들 때 숫자를 줄여요 (export.py)
SET = dict(seg=96, ns=25, pr=18, tube=2, bevel=True, line=1.)
def qn(n): return max(2, int(round(n * SET['line'])))
def hexc(h): h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)
def link(o, col): col.objects.link(o); return o
def mesh(name, v, f, col, mat=None, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, x)) for x in f]); m.update()
    if smooth: m.shade_smooth()
    o = bpy.data.objects.new(name, m); link(o, col)
    if mat: m.materials.append(mat)
    return o
def fixn(o): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def bevel(o, w=.004, seg=2):
    if SET['bevel']: b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'
    return o
def box(c, s): return [(c[0] + a * s[0] / 2, c[1] + b * s[1] / 2, c[2] + d * s[2] / 2) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def prism(name, pts, axis, c, t, col, mat, bv=.004):
    """다각형을 axis 방향으로 t 만큼 두껍게. 'x' 면 (y,z), 'y' 면 (x,z), 'z' 면 (x,y)"""
    n = len(pts); mk = dict(x=lambda p, h: (h, p[0], p[1]), y=lambda p, h: (p[0], h, p[1]), z=lambda p, h: (p[0], p[1], h))[axis]; v = [mk(p, c - t / 2) for p in pts] + [mk(p, c + t / 2) for p in pts]
    return bevel(fixn(mesh(name, v, [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col, mat, False)), bv)
def tube(name, pts, r, col, mat):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = SET['tube']; s = c.splines.new('POLY'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*map(float, q), 1)
    c.use_fill_caps = True; c.materials.append(mat); return link(bpy.data.objects.new(name, c), col)
def ring(name, c, r, t, col, mat, n=28, ax='y', el=1.):
    a = np.linspace(0, 2 * math.pi, qn(n) + 5); f = dict(y=lambda p, q: (c[0] + p, c[1], c[2] + q), x=lambda p, q: (c[0], c[1] + p, c[2] + q), z=lambda p, q: (c[0] + p, c[1] + q, c[2]))[ax]; return tube(name, [f(r * math.cos(k), r * el * math.sin(k)) for k in a], t, col, mat)
def lathe(name, prof, col, mat, n=None, loc=None, rot=None):
    """(x, 반지름) 을 x 축으로 돌려 만든 모양"""
    n = n or SET['seg']; v = []; f = []; m = len(prof)
    for i in range(n): a = 2 * math.pi * i / n; v += [(x, r * math.cos(a), r * math.sin(a)) for x, r in prof]
    for i in range(n):
        for j in range(m - 1): f.append((i * m + j, i * m + j + 1, ((i + 1) % n) * m + j + 1, ((i + 1) % n) * m + j))
    o = fixn(mesh(name, v, f, col, mat))
    if loc: o.location = loc
    if rot: o.rotation_euler = rot
    return o
def ball(name, c, s, col, mat, rot=(0, 0, 0)):
    hi = SET['bevel']; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24 if hi else 12, v_segments=14 if hi else 7, radius=1); m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); m.shade_smooth(); m.materials.append(mat); o = link(bpy.data.objects.new(name, m), col); o.scale = s; o.location = c; o.rotation_euler = rot; return o
def foil(name, span, y, z, ch, ang, col, mat, camber=.10, th=.12, sweep=0, dz=0, x0=None):
    """날개. x0 을 주면 x0 ~ span 만 (한쪽)"""
    t = np.linspace(0, 1, SET['pr']); yt = 5 * th * (.2969 * np.sqrt(t) - .126 * t - .3516 * t ** 2 + .2843 * t ** 3 - .1036 * t ** 4); cm = -camber * 4 * t * (1 - t); pr = [(a, c + b) for a, b, c in zip(t, yt, cm)][::-1] + [(a, c - b) for a, b, c in zip(t, yt, cm)][1:-1]
    v = []; f = []; n = len(pr); ns = SET['ns']; ca, sa = math.cos(ang), math.sin(ang)
    for i in range(ns):
        q = -1 + 2 * i / (ns - 1); X = q * span if x0 is None else x0 + (span - x0) * (i / (ns - 1)); k = (X / abs(span)) ** 2
        for a, b in pr: v.append((X, y + sweep * k + a * ch * ca - b * ch * sa, z + dz * k + a * ch * sa + b * ch * ca))
    for i in range(ns - 1):
        for j in range(n): f.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    return fixn(mesh(name, v, f + [tuple(range(n))[::-1], tuple(range((ns - 1) * n, ns * n))], col, mat))
def strip(name, A, B, t, col, mat):
    """두 줄 사이를 잇는 얇은 판 (낮은 앞유리, 바퀴 덮개)"""
    A, B = np.array(A, float), np.array(B, float); n = len(A); d = np.cross(np.gradient(A, axis=0), B - A); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; v = np.vstack([A, B, A + d * t, B + d * t]); f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1) for i in range(n - 1)] + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)]; return mesh(name, v, f, col, mat)
# ---------------------------------------------------------------- 재질 (사진용. 게임에서는 carmodel.js 가 같은 번호로 칠해요)
def newmat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def pbsdf(nt, **k):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return b
def simple(name, c, met=0, rough=.5, coat=0, em=None, es=0):
    m, nt, b = newmat(name); I = b.inputs; I['Base Color'].default_value = hexc(c); I['Metallic'].default_value = met; I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .04
    if em: I['Emission Color'].default_value = hexc(em); I['Emission Strength'].default_value = es
    return m
def carbon_nodes(nt, b, scale=150):
    L = nt.links; tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (.5, .6, .785); ch = nt.nodes.new('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = scale; ch.inputs['Color1'].default_value = (.006, .0065, .008, 1); ch.inputs['Color2'].default_value = (.022, .024, .028, 1)
    L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], ch.inputs['Vector']); L.new(ch.outputs['Color'], b.inputs['Base Color']); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .28; mr.inputs['To Max'].default_value = .5; L.new(ch.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs[0], b.inputs['Roughness']); b.inputs['Metallic'].default_value = .0; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .08
def carbon():
    m = bpy.data.materials.get('carbon')
    if not m: m, nt, b = newmat('carbon'); carbon_nodes(nt, b)
    return m
def bodymat(name, L0, num):
    m, nt, b0 = newmat(name); N = nt.nodes; L = nt.links; N.remove(b0); out = N['Material Output']
    def attr(a): n = N.new('ShaderNodeAttribute'); n.attribute_name = a; return n
    def step(a, w=.0012): r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = -w; r.inputs['From Max'].default_value = w; L.new(attr(a).outputs['Fac'], r.inputs['Value']); return r.outputs[0]
    def line(a, w=.0018): q = N.new('ShaderNodeMath'); q.operation = 'ABSOLUTE'; L.new(attr(a).outputs['Fac'], q.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = w; r.inputs['From Max'].default_value = w * 1.9; r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0; L.new(q.outputs[0], r.inputs['Value']); return r.outputs[0]
    def mixc(f, a, b):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(f, x.inputs[0])
        for s, v in ((6, a), (7, b)):
            if isinstance(v, tuple): x.inputs[s].default_value = v
            else: L.new(v, x.inputs[s])
        return x.outputs[2]
    def mixs(f, a, b): x = N.new('ShaderNodeMixShader'); L.new(f, x.inputs[0]); L.new(a.outputs[0], x.inputs[1]); L.new(b.outputs[0], x.inputs[2]); return x
    paint = pbsdf(nt, Metallic=L0.get('met', .55), Roughness=L0.get('rough', .27), Coat_Weight=1.0, Coat_Roughness=.03); col = mixc(step('two'), hexc(L0['base']), hexc(L0.get('two', L0['base']))); col = mixc(step('stripe'), col, hexc(L0.get('stripe', '#F4F6F8')))
    im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(num); im.extension = 'CLIP'; L.new(attr('duv').outputs['Vector'], im.inputs['Vector']); col = mixc(im.outputs['Alpha'], col, im.outputs['Color']); gl = line('g1')
    for g in ('g2', 'g3'): mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(gl, mx.inputs[0]); L.new(line(g), mx.inputs[1]); gl = mx.outputs[0]
    col = mixc(gl, col, (.004, .004, .005, 1)); L.new(col, paint.inputs['Base Color']); cb = pbsdf(nt); carbon_nodes(nt, cb); glass = pbsdf(nt, Base_Color=(.006, .007, .009, 1), Roughness=.03, Coat_Weight=1.0, Coat_Roughness=.0, IOR=1.6); dark = pbsdf(nt, Base_Color=(.006, .006, .007, 1), Roughness=.75)
    s = mixs(step('carb'), paint, cb); s = mixs(step('glass'), s, glass); s = mixs(step('dark'), s, dark); L.new(s.outputs[0], out.inputs['Surface']); return m
def decal(num, fg, bg, path):
    from PIL import Image, ImageDraw, ImageFont
    W = H = 512; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); sk = lambda p: [(x + (H - y) * .18 - 40, y) for x, y in p]
    if bg: d.polygon(sk([(70, 20), (400, 20), (440, 60), (440, 492), (110, 492), (70, 452)]), fill=bg)
    f = ImageFont.truetype(os.environ.get('NUMFONT', 'num.ttf'), 400); t = Image.new('L', (W, H), 0); ImageDraw.Draw(t).text((W / 2 - 4, H / 2), num, font=f, fill=255, anchor='mm')
    if not bg: t = t.transform((W, H), Image.AFFINE, (1, .18, -46, 0, 1, 0), Image.BICUBIC)
    im.paste(Image.new('RGBA', (W, H), fg), (0, 0), t); im.save(path); return path
# ---------------------------------------------------------------- 바퀴
def wheel(R, W, col, M, style):
    """축이 x, 바깥이 +x"""
    h = W / 2; ri = R * (.62 if style == 'block' else .70); O = []; L = lambda *a, **k: O.append(lathe(*a, **k))
    L('tire', [(-h * .8, ri), (-h * .96, ri + .02), (-h, R * .84), (-h * .93, R * .95), (-h * .80, R * .988), (-h * .4, R), (h * .4, R), (h * .80, R * .988), (h * .93, R * .95), (h, R * .84), (h * .97, ri + .022), (h * .86, ri)], col, M['tire'])
    if style != 'block': L('ring', [(h * .998, R * .80), (h * 1.006, R * .805), (h * 1.006, R * .825), (h * .998, R * .83)], col, M['ring'])
    L('rim', [(-h * .85, ri * 1.01), (-h * .5, ri * .93), (h * .35, ri * .90), (h * .70, ri * .95), (h * .88, ri * .985), (h * .93, ri * 1.015), (h * .88, ri * 1.03)], col, M['lip'])
    if style not in ('disc', 'cover'): L('disc', [(-h * .18, .05), (-h * .18, ri * .80), (-h * .03, ri * .80), (-h * .03, .05)], col, M['disc']); L('hub', [(-h * .1, .075), (h * .42, .062), (h * .50, .05), (h * .52, .0)], col, M['rim'])
    L('nut', [(h * .5, .030), (h * .70, .028), (h * .72, .022), (h * .72, 0)], col, M['ring'], 6); v = []; f = []; fv = []; ff = []
    def bar(r0, a0, r1, a1, w0, w1, x0, x1, d, V=v, F=f):
        p0 = np.array([x0, r0 * math.cos(a0), r0 * math.sin(a0)]); p1 = np.array([x1, r1 * math.cos(a1), r1 * math.sin(a1)]); t = p1 - p0; t[0] = 0; t /= np.linalg.norm(t); s = np.array([0, -t[2], t[1]]); b = len(V)
        for p, w in ((p0, w0), (p1, w1)):
            for sx, dd in ((-1, 0), (1, 0), (.55, 1), (-.55, 1)): V.append(p + s * w / 2 * sx + np.array([dd * d - d / 2, 0, 0]))
        F += [(b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i) for i in range(4)] + [(b + 3, b + 2, b + 1, b), (b + 4, b + 5, b + 6, b + 7)]
    n = dict(y=9, star=5, mesh=12, turb=14, eight=8, block=6, disc=5, cover=6)[style]
    for i in range(n):
        a = 2 * math.pi * i / n; s = math.pi / n
        if style == 'y': bar(.045, a, ri * .58, a, .036, .026, h * .40, h * .56, .03); bar(ri * .55, a, ri * .96, a + s * .52, .022, .018, h * .55, h * .78, .026); bar(ri * .55, a, ri * .96, a - s * .52, .022, .018, h * .55, h * .78, .026)
        if style == 'star': bar(.04, a, ri * .97, a, .085, .070, h * .36, h * .74, .040); bar(.10, a, ri * .90, a, .030, .024, h * .46, h * .84, .020)
        if style == 'mesh': bar(.05, a, ri * .96, a + s * 1.1, .018, .014, h * .42, h * .78, .022); bar(.05, a, ri * .96, a - s * 1.1, .018, .014, h * .42, h * .78, .022)
        if style == 'turb': bar(.05, a, ri * .96, a + .30, .030, .046, h * .42, h * .76, .016)
        if style == 'eight': bar(.05, a, ri * .62, a, .050, .038, h * .52, h * .60, .034); bar(ri * .60, a, ri * .97, a, .038, .074, h * .60, h * .74, .030)
        if style == 'block': bar(.05, a, ri * .96, a, .062, .050, h * .40, h * .58, .046); bar(ri * .93, a + s, ri * 1.02, a + s, .030, .030, h * .86, h * .92, .030)
        if style == 'disc': bar(ri * .46, a - .10, ri * .90, a + .10, .016, .026, h * .80, h * .86, .010)
        if style == 'cover': bar(ri * .20, a, ri * .88, a, .010, .016, h * .84, h * .90, .006)
    if style in ('disc', 'cover'): L('rim', [(h * .70, ri * 1.0), (h * .88, ri * .97), (h * .86, ri * .70), (h * .78, ri * .30), (h * .76, 0)] if style == 'disc' else [(h * .80, ri * 1.0), (h * .92, ri * .97), (h * .88, ri * .40), (h * .84, 0)], col, M['rim'])
    o = fixn(mesh('spokes', v, f, col, M['ring' if style in ('disc', 'cover') else 'rim'], False)); O.append(bevel(o, .003))
    if style == 'block': # 흙길용 굵은 돌기
        k = 20 if SET['bevel'] or SET['seg'] > 20 else 10
        for i in range(k):
            for e in (-1, 1):
                a = 2 * math.pi * (i + (.5 if e > 0 else 0)) / k; c = np.array([e * h * .55, 0, R * .995]); w = math.pi * R / k * .62; V, F = box((c[0], 0, c[2]), (h * .80, w * 1.15, .034)); b = len(fv); ca, sa = math.cos(a), math.sin(a); fv += [(p[0], p[1] * ca - p[2] * sa, p[1] * sa + p[2] * ca) for p in V]; ff += [tuple(b + q for q in z) for z in F]
        O.append(fixn(mesh('knob', fv, ff, col, M['tire'], False)))
    if style not in ('disc', 'cover'): O.append(bevel(mesh('cal', *box((-.02, ri * .62, 0), (.06, .07, .16)), col, M['cal'], False), .012, 3))
    return O
# ---------------------------------------------------------------- 차마다 다른 부품
class Kit:
    def __init__(s, c, col, M, L): s.c, s.col, s.M, s.L = c, col, M, L
    def plate(s, half, z, t=.022, m='carb'): return prism('plate', half + [(-a, b) for a, b in half[::-1] if a > 1e-6], 'z', z, t, s.col, s.M[m], .005)
    def side(s, pts, x, t=.012, m='carb'): [prism('side', pts, 'x', q * x, t, s.col, s.M[m], .003) for q in (-1, 1)]
    def both(s, pts, r, m): [tube('bt', [(q * a, b, d) for a, b, d in pts], r, s.col, s.M[m]) for q in (-1, 1)]
    def face(s, xz, r=.0085, m='head', off=.004): s.both([(a, s.c.front(a, b) - off, b) for a, b in xz], r, m)   # 앞면에 붙은 불빛
    def tail(s, xz, r=.0095, m='tail', off=.004, one=False): p = [(a, s.c.back(a, b) + off, b) for a, b in xz]; tube('tl', p, r, s.col, s.M[m]) if one else s.both(p, r, m)
    def mirror(s, x, y, dz=.13, sx=(.095, .055, .040), m='carb', base=None): z = s.c.top(x - .06, y + .04) + dz if base is None else base; s.both([(x - .09, y + .05, z - dz), (x - .02, y, z)], .008, 'carb'); [ball('mir', (q * x, y, z + .005), sx, s.col, s.M[m], (0, 0, q * .15)) for q in (-1, 1)]
    def diff(s, y0, y1, w0, w1, z0, z1, fins):
        v = [(-w0, y0, z0), (w0, y0, z0), (w1, y1, z1), (-w1, y1, z1)]; v += [(a, b, d + .014) for a, b, d in v]; bevel(fixn(mesh('diff', v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s.col, s.M['carb'], False)), .004); k = (z1 - z0) / (y1 - y0)
        for x in fins: prism('fin', [(y0 + .05, z0 - .004), (y1, z1 - .125), (y1, z1), (y0 + .03, z0 + .02)], 'x', x, .009, s.col, s.M['carb'], .002)
    def pipe(s, x, y, z, r, n=None, L=.16, m='disc', rot=math.pi / 2): [lathe('pipe', [(-L, r * .9), (0, r), (.004, r * .96), (0, r * .86), (-L * .9, r * .80), (-L * .9, 0)], s.col, s.M[m], n, (q * x, y, z), (0, 0, rot)) for q in ((-1, 1) if x else (1,))]
    def driver(s, x, y, z, k=1.):
        C, M = s.col, s.M; ball('helm', (x, y, z), (.118 * k, .140 * k, .128 * k), C, M['ring']); ball('visor', (x, y - .030 * k, z + .008), (.108 * k, .125 * k, .060 * k), C, M['glass']); ball('body', (x, y + .05, z - .26), (.21 * k, .15, .17), C, M['tire']); ring('sw', (x, y - .30, z - .20), .115, .012, C, M['carb'], 16)
def crimson(K):
    c, col, M = K.c, K.col, K.M; half = [(0, -2.50), (.26, -2.53), (.50, -2.60), (.97, -2.46), (1.0, -2.40), (1.0, -1.93), (.52, -1.84)]; K.plate(half, .085); K.plate([(.45, -1.1), (.98, -1.02), (1.01, -.8), (1.0, .55), (.93, .98), (.45, 1.0)], .085, .02)
    K.side([(-2.45, .09), (-1.95, .09), (-1.97, .245), (-2.12, .235), (-2.44, .135)], 1.0); K.side([(-2.44, .09), (-2.0, .09), (-2.0, .24), (-2.30, .22)], .30); K.side([(-.98, .09), (.95, .09), (.90, .15), (-.2, .17), (-.92, .24)], 1.0); K.mirror(.70, -.60, .16)
    for s in (-1, 1):
        for zz, yy in ((.36, -2.02), (.455, -1.97)): o = prism('can', [(s * .90, yy - .08), (s * 1.005, yy + .04), (s * 1.005, yy + .24), (s * .93, yy + .22)], 'z', 0, .007, col, M['carb'], .002); o.rotation_euler.x = .30; o.location = (0, -(yy * (math.cos(.3) - 1)), zz - yy * math.sin(.3))
        o = foil('fw', .21, -2.30, .205, .17, .30, col, M['carb'], .08, .10); o.location.x = s * .40; o = foil('fw2', .21, -2.14, .265, .11, .55, col, M['ring'], .08, .10); o.location.x = s * .40
    K.diff(1.95, 2.50, .72, .80, .09, .30, (-.78, -.48, -.2, .2, .48, .78)); wz, wy, sp = 1.16, 2.26, .965; foil('main', sp, wy, wz, .30, .10, col, M['carb'], .09, .11, -.03); foil('flap', sp, wy + .285, wz + .050, .135, .42, col, M['carb'], .07, .10, -.03)
    K.side([(wy - .06, wz + .10), (wy + .46, wz + .19), (wy + .50, wz + .02), (wy + .40, wz - .20), (wy + .16, wz - .17), (wy - .05, wz - .04)], sp + .006, .014); K.both([(sp + .0145, wy + .46, wz + .19), (sp + .0145, wy + .50, wz + .02)], .005, 'tail')
    K.side([(1.90, .66), (2.10, .62), (2.16, .80), (2.20, wz - .06), (wy + .06, wz + .055), (wy + .20, wz + .045), (wy + .20, wz + .09), (wy + .02, wz + .13), (2.10, wz + .02), (2.0, .90)], .27); tube('wl', [(q * sp, wy - .006 - .03 * q * q, wz + .006) for q in np.linspace(-1, 1, qn(25))], .0045, col, M['led'])
    y = np.linspace(.75, 2.02, 14); prism('fin', [(a, c.top(0, a) - .02) for a in y] + [(2.14, .66), (2.20, 1.04), (1.75, 1.08), (1.15, c.top(0, 1.15) + .02)], 'x', 0, .014, col, M['carb'])
    fy = lambda a, b: -2.265 + .42 * (b - .16) + .30 * max(a - .80, 0) - .004; q = np.linspace(0, 1, qn(12)); [K.both([(.60 + e * a, fy(.60 + e * a, z0 + u * a), z0 + u * a) for a in q], .0085, 'head') for e, z0, u in ((.30, .345, .075), (.24, .315, .06))]
    tube('tl', [(a, 2.452 - .05 * abs(a) ** 4, .565) for a in np.linspace(-.78, .78, qn(41))], .009, col, M['tail']); K.both([(.78, 2.43, .565), (.79, 2.43, .42)], .009, 'tail'); tube('rain', [(-.05, 2.47, .36), (.05, 2.47, .36)], .014, col, M['tail'])
    K.both([(.50, -2.606, .085), (.965, -2.468, .085), (1.004, -2.40, .085)], .0045, 'led'); K.both([(1.008, -.78, .102), (1.008, .5, .102)], .0045, 'led')
def titan(K):
    c, col, M = K.c, K.col, K.M; K.plate([(0, -2.52), (.84, -2.52), (1.0, -2.36), (1.005, -1.97), (.55, -1.86)], .125, .026); K.side([(-2.48, .12), (-1.98, .12), (-1.98, .30), (-2.34, .28)], 1.0); K.side([(-.98, .12), (.84, .12), (.80, .20), (-.92, .20)], .985, .02)
    for z in (.49, .533, .576, .619, .662): prism('bar', [(-.48, z - .008), (.48, z - .008), (.48, z + .008), (-.48, z + .008)], 'y', -2.335, .03, col, M['carb'], .002)
    for x in (.575, .72): # 네모난 전조등 네 개
        [bevel(mesh('hl', *box((q * x, -2.335, .575 + dz), (.105, .03, .040)), col, M['head'], False), .006) for q in (-1, 1) for dz in (-.029, .029)]
    tube('tl', [(-.78, 2.352, .742), (.78, 2.352, .742)], .010, col, M['tail']); [bevel(mesh('tb', *box((q * x, 2.345, .655), (.075, .03, .085)), col, M['tail'], False), .006) for q in (-1, 1) for x in (.52, .62, .72)]  # 긴 줄 하나와 네모 세 칸
    for dz in (0, .068): K.both([(.90, -.72, .215 + dz * .6), (.975, -.55, .205 + dz), (1.0, .62, .205 + dz), (1.012, .80, .200 + dz)], .030, 'disc')  # 옆으로 나온 배기관
    wz = 1.34; foil('wing', .90, 1.98, wz, .33, .13, col, M['carb'], .09, .12); foil('flap', .90, 2.29, wz + .075, .13, .48, col, M['ring'], .06, .10); K.side([(1.90, wz - .11), (1.92, wz + .07), (2.43, wz + .20), (2.45, wz - .02), (2.30, wz - .13)], .907, .016, 'ring'); K.side([(1.98, .94), (2.24, .95), (2.20, wz + .02), (2.04, wz)], .46, .016); tube('wl', [(-.90, 1.975, wz + .005), (.90, 1.975, wz + .005)], .0045, col, M['led'])
    K.diff(1.95, 2.44, .70, .74, .16, .36, (-.66, -.33, 0, .33, .66)); K.mirror(.93, -.34, .10, (.085, .06, .05), 'paint'); K.both([(.55, -2.526, .125), (.84, -2.526, .125), (1.006, -2.36, .125), (1.008, -2.1, .125)], .0045, 'led'); K.both([(.998, -.9, .135), (.998, .7, .135)], .0045, 'led'); K.pipe(.56, 2.40, .30, .050)
    for s in (-1, 1): ball('pin', (s * .60, -2.05, c.top(.60, -2.05)), (.020, .020, .010), col, M['disc'])
def blade(K):
    c, col, M = K.c, K.col, K.M; K.plate([(0, -2.60), (.46, -2.55), (.86, -2.26), (1.0, -1.98), (.98, -1.90), (.55, -1.84)], .105, .016); K.plate([(.50, -1.0), (.95, -.96), (1.005, -.70), (1.005, .86), (.55, .95)], .115, .018); K.side([(-.92, .115), (.92, .115), (.98, .30), (.90, .30), (.70, .155), (-.70, .165)], 1.0)
    for z, e, r_ in ((.520, .835, .0105), (.488, .80, .0065)): K.face([(.675, z), (e, z)], r_)
    K.face([(a, .352) for a in np.linspace(.10, .56, qn(8))], .0055)
    tube('tl', [(a, 2.335 - .02 * abs(a), .765) for a in np.linspace(-.86, .86, qn(20))], .010, col, M['tail']); K.both([(.86, 2.315, .765), (.80, 2.25, .55)], .009, 'tail'); K.pipe(.115, 2.33, .62, .068, 6)
    for i, y in enumerate((.98, 1.18, 1.38, 1.58, 1.78, 1.98)): z = float(np.interp(y, [.72, 1.25, 2.3], [1.055, .865, .845])); w = .40 + .05 * i * .6; prism('louv', [(y - .085, z + .065), (y + .075, z + .030), (y + .078, z + .016), (y - .08, z + .050)], 'x', 0, w * 2, col, M['carb'], .002)
    foil('wing', .90, 2.12, .985, .27, .10, col, M['carb'], .07, .09); K.side([(1.72, .865), (2.02, .94), (2.40, 1.075), (2.45, 1.0), (2.36, .86), (2.28, .80)], .905, .016, 'ring'); tube('wl', [(-.90, 2.395, 1.018), (.90, 2.395, 1.018)], .005, col, M['tail'])
    K.diff(1.92, 2.44, .74, .82, .13, .37, (-.78, -.52, -.26, 0, .26, .52, .78)); K.mirror(.90, -.60, .09, (.10, .045, .024)); K.both([(.46, -2.556, .105), (.866, -2.262, .105), (1.004, -1.98, .105)], .0045, 'led'); K.both([(1.010, -.72, .13), (1.010, .80, .13)], .0045, 'led')
def flash(K):
    c, col, M = K.c, K.col, K.M; K.plate([(0, -2.38), (.44, -2.36), (.80, -2.18), (.95, -1.92), (.92, -1.84), (.5, -1.8)], .105, .018); K.plate([(.45, -.98), (.92, -.94), (.955, -.72), (.965, .80), (.5, .88)], .11, .018); q = np.linspace(0, 1, qn(8))
    for k in range(3): K.face([(.60 + .19 * a, .405 + .046 * k + .012 * math.sin(a * 3.1)) for a in q], .0078)
    for s in (-1, 1): # 낮은 바람막이, 목받침 앞 고리
        a = np.linspace(-1.25, 1.25, qn(18) + 3); A = [(s * .335 + .262 * math.sin(t), -.02 - .375 * math.cos(t), .735) for t in a]; B = [(s * .335 + .235 * math.sin(t), .03 - .345 * math.cos(t), .735 + .155 * math.cos(t * .95) ** .6) for t in a]; strip('ws', A, B, .010, col, M['glass']); tube('wr', B, .006, col, M['disc'])
        h = [(s * .335 + .16 * math.cos(t), .335, .74 + .285 * math.sin(t) ** .7) for t in np.linspace(.05, math.pi - .05, qn(12) + 5)]; tube('hoop', h, .019, col, M['disc'])
    K.driver(-.335, .08, .865, .98); prism('seat', [(.16, .36), (.30, .42), (.33, .86), (.24, .86), (.16, .52)], 'x', -.335, .30, col, M['carb'], .01); prism('ton', [(.335 + .245 * math.cos(t), -.01 + .34 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], 'z', .655, .02, col, M['tire'], .002)
    tube('tl', [(a, c.back(a, .735) + .004, .735) for a in np.linspace(-.66, .66, qn(24))], .010, col, M['tail']); K.tail([(.70, .70), (.72, .64), (.70, .58)], .010); K.pipe(.085, 2.33, .50, .050); tube('rn', [(-.05, 2.30, .355), (.05, 2.30, .355)], .012, col, M['tail'])
    K.diff(1.90, 2.38, .62, .70, .11, .32, (-.6, -.3, 0, .3, .6)); K.mirror(.80, -.50, .10, (.060, .060, .045), 'paint'); z = c.top(.66, .92); lathe('cap', [(0, .062), (.016, .060), (.022, .040), (.016, .030), (.016, 0)], col, M['disc'], None, (.66, .92, z - .004), (0, -math.pi / 2, 0)); K.both([(.44, -2.366, .105), (.80, -2.186, .105), (.954, -1.93, .105)], .0045, 'led'); K.both([(.968, -.70, .115), (.968, .72, .115)], .0045, 'led')
def aurora(K):
    c, col, M = K.c, K.col, K.M; K.plate([(0, -2.50), (.30, -2.47), (.72, -2.28), (.93, -1.98), (.90, -1.86), (.5, -1.8)], .10, .016); K.plate([(.42, -.98), (.90, -.94), (.95, -.6), (.97, 2.0), (.72, 2.10), (.30, 1.6)], .10, .016); q = np.linspace(0, 1, qn(14))
    K.face([(.56 + .17 * math.sin(a * 2.4), .33 + .27 * a) for a in q], .0085); K.face([(.05 + .20 * a, .335 + .01 * a) for a in q], .007)
    K.side([(1.45, .76), (2.10, .98), (2.52, 1.16), (2.86, 1.18), (2.80, .74), (2.66, .55), (2.2, .68)], .79, .018, 'paint'); K.both([(.79, 2.868, 1.17), (.79, 2.812, .76), (.79, 2.79, .60)], .009, 'tail'); K.both([(.80, 1.50, .782), (.80, 2.10, .995), (.80, 2.52, 1.172)], .005, 'led')
    foil('wing', .785, 2.44, .86, .30, .12, col, M['carb'], .08, .10); tube('wl', [(-.78, 2.735, .897), (.78, 2.735, .897)], .006, col, M['tail']); lathe('jet', [(-.20, .075), (0, .088), (.006, .080), (0, .070), (-.12, .050), (-.12, 0)], col, M['disc'], None, (0, 2.62, .435), (0, 0, math.pi / 2)); ring('jl', (0, 2.625, .435), .078, .006, col, M['tail'], 16)
    K.diff(1.75, 2.35, .30, .34, .12, .30, (-.3, -.1, .1, .3)); K.mirror(.80, -.70, .07, (.085, .045, .022)); K.both([(.30, -2.476, .10), (.72, -2.286, .10), (.935, -1.985, .10)], .0045, 'led'); K.both([(.962, -.55, .10), (.975, 1.9, .10)], .0045, 'led')
def graphite(K):
    c, col, M = K.c, K.col, K.M; r = .026
    K.both([(.44, -2.10, .44), (.44, -2.34, .55), (.44, -2.36, .86), (.44, -2.12, .965)], r, 'carb'); [tube('bar', [(-.66 if z < .7 else -.44, -2.36 + (.03 if z < .7 else 0), z), (.66 if z < .7 else .44, -2.36 + (.03 if z < .7 else 0), z)], r, col, M['carb']) for z in (.57, .86)]; K.both([(.66, -2.33, .57), (.80, -2.10, .56)], r, 'carb')
    prism('skid', [(-2.24, .52), (-1.86, .30), (-1.80, .30), (-1.80, .34), (-2.20, .56)], 'x', 0, .96, col, M['disc'], .006); K.plate([(0, -1.84), (.48, -1.84), (.82, -.84), (.82, .82), (.50, 1.9), (0, 1.9)], .325, .03)
    for x in (.24,): [lathe('lamp', [(-.07, .03), (-.05, .085), (.03, .098), (.034, .090), (.02, .084)], col, M['carb'], None, (q * x, -2.37, .985), (0, 0, -math.pi / 2)) for q in (-1, 1)]; [lathe('lf', [(.0, .084), (.012, .050), (.014, 0)], col, M['head'], None, (q * x, -2.375, .985), (0, 0, -math.pi / 2)) for q in (-1, 1)]
    for z in (.675, .735, .795): K.both([(a, c.front(a, z) - .005, z) for a in (.56, .76)], .011, 'head')
    prism('pod', [(-.34, 1.50), (-.36, 1.60), (-.28, 1.635), (-.08, 1.60), (-.05, 1.50)], 'x', 0, 1.06, col, M['carb'], .008); [tube('rl', [(x - .075, -.362, 1.562), (x + .075, -.362, 1.562)], .022, col, M['head']) for x in (-.40, -.20, .20, .40)]
    K.both([(.90, -.78, .44), (.985, -.70, .43), (.985, .70, .43), (.90, .78, .44)], .034, 'carb'); [prism('flap', [(q * .70, .17), (q * 1.0, .17), (q * 1.0, .56), (q * .70, .56)], 'y', y, .014, col, M['ring'], .003) for q in (-1, 1) for y in (-.84, 1.875)]
    foil('sp', .74, .84, 1.575, .30, .05, col, M['carb'], .05, .10); K.side([(.80, 1.50), (1.18, 1.56), (1.18, 1.63), (.82, 1.61)], .745, .014, 'ring'); e = wheel(.385, .26, col, M, 'block'); an = math.atan2(.425, .80)
    for o in e: o.rotation_euler = (an, -math.pi / 2, 0); o.location = (0, 1.50, 1.335); o.rotation_mode = 'XYZ'
    K.both([(.06, .98, 1.50), (.06, 1.50, 1.47), (.06, 1.92, 1.06)], .016, 'ring')
    tube('snk', [(.80, -1.05, 1.04), (.855, -.90, 1.10), (.80, -.36, 1.50), (.80, -.34, 1.60)], .034, col, M['carb']); prism('snh', [(-.44, 1.58), (-.44, 1.68), (-.26, 1.67), (-.26, 1.58)], 'x', .80, .09, col, M['carb'], .006); tube('ant', [(-.62, .62, 1.52), (-.63, .84, 2.00)], .004, col, M['carb'])
    K.tail([(.74, .60), (.74, .76), (.74, .90)], .017, off=.012); K.tail([(.66, .62), (.66, .86)], .009, off=.010); [ring('hook', (q * .42, 2.20, .50), .045, .013, col, M['ring'], 12, 'x') for q in (-1, 1)]; [ring('hook', (q * .30, -2.28, .46), .040, .013, col, M['ring'], 12, 'x') for q in (-1, 1)]
    K.mirror(.96, -.62, .10, (.07, .05, .065), 'carb', 1.16); K.both([(.95, -.70, .475), (.95, .70, .475)], .0045, 'led'); K.both([(.10, -2.245, .625), (.44, -2.24, .625)], .005, 'led'); K.pipe(.50, 2.20, .42, .045)
def hound(K):
    c, col, M = K.c, K.col, K.M; K.plate([(0, -2.44), (.42, -2.42), (.80, -2.22), (.96, -1.96), (.93, -1.88), (.5, -1.84)], .11, .02); K.plate([(.45, -1.02), (.90, -.98), (.945, -.78), (.965, .82), (.5, .9)], .115, .02)
    for z, w in ((.315, .50), (.375, .555), (.430, .50)): tube('gr', [(a * w, -2.215 - .06 * (1 - a * a), z) for a in np.linspace(-1, 1, qn(9))], .008, col, M['lip' if z == .375 else 'carb'])
    q = np.linspace(0, 1, qn(14)); K.face([(.575 + .25 * a, .565 + .125 * math.sin(.35 + 2.1 * a)) for a in q], .0095); K.face([(.64 + .15 * a, .585 + .035 * math.sin(.6 + 1.9 * a)) for a in q], .007); [K.face([(x - .012, .655 - .01 * abs(x - .70) * 10), (x + .012, .655 - .01 * abs(x - .70) * 10)], .012) for x in (.655, .715, .775)]  # 눈썹 모양 전조등
    lp = [(.33, .695), (.36, .765), (.70, .765), (.735, .70), (.71, .635), (.36, .67), (.33, .695)]; K.both([(a, 2.275, b) for a, b in lp], .0105, 'tail'); K.both([(.42, 2.262, .716), (.66, 2.262, .706)], .013, 'tail')  # 길쭉한 고리 모양 후미등
    K.diff(1.92, 2.42, .64, .72, .12, .33, (-.62, -.31, 0, .31, .62)); [K.pipe(x, 2.40, .385, .046) for x in (.34, .46)]; K.mirror(.80, -.62, .12, (.060, .085, .045), 'paint'); tube('dl', [(a, 2.365 - .0 * a, 1.0) for a in np.linspace(-.66, .66, 5)], .005, col, M['tail'])
    z = c.top(.52, 1.32); lathe('cap', [(0, .060), (.018, .056), (.022, .036), (.016, .028), (.016, 0)], col, M['disc'], None, (.52, 1.32, z - .006), (0, -math.pi / 2 + .32, 0)); K.both([(.42, -2.426, .11), (.80, -2.226, .11), (.964, -1.97, .11)], .0045, 'led'); K.both([(.960, -.74, .12), (.970, .74, .12)], .0045, 'led')
    for x in (.30, .38, .46): K.both([(x, y, c.top(x, y) + .001) for y in (-1.30, -1.12)], .009, 'tire')
def bolt(K):
    c, col, M = K.c, K.col, K.M; B = lambda p, r=.013, m='carb': K.both(p, r, m)
    foil('fw1', .97, -2.60, .105, .30, .05, col, M['carb'], .05, .08, .10, .012)
    for q in (-1, 1): foil('fw2', q * .97, -2.38, .150, .17, .22, col, M['ring'], .07, .09, .08, .015, q * .16); foil('fw3', q * .97, -2.25, .195, .15, .38, col, M['paint'], .07, .09, .07, .02, q * .22)
    K.side([(-2.52, .075), (-2.05, .075), (-2.03, .20), (-2.12, .33), (-2.30, .32), (-2.50, .16)], .975, .012, 'paint'); K.side([(-2.50, .10), (-2.38, .10), (-2.34, .24), (-2.46, .25)], .085, .012); B([(.984, -2.49, .175), (.984, -2.31, .325)], .007, 'head'); B([(.984, -2.50, .078), (.984, -2.06, .078)], .0045, 'led')
    K.plate([(0, -1.0), (.24, -1.0), (.66, -.66), (.80, -.35), (.80, 1.02), (.56, 1.20), (.50, 2.0), (0, 2.0)], .075, .02); K.side([(-.60, .075), (.95, .075), (.92, .12), (-.30, .15)], .80); B([(.806, -.42, .085), (.806, .98, .085)], .0055, 'led')
    for p in ([(.16, -1.74, .47), (.72, -1.50, .48)], [(.19, -1.26, .52), (.72, -1.50, .48)], [(.14, -1.76, .27), (.74, -1.50, .21)], [(.20, -1.22, .23), (.74, -1.50, .21)], [(.19, -1.46, .53), (.72, -1.50, .25)], [(.13, 1.16, .46), (.66, 1.48, .48)], [(.09, 1.80, .40), (.66, 1.48, .48)], [(.16, 1.12, .20), (.68, 1.48, .21)], [(.08, 1.86, .24), (.68, 1.48, .21)], [(.07, 1.48, .35), (.66, 1.48, .35)]): B(p)
    for y, R in ((c.FA, c.FR), (c.RA, c.RR)): [lathe('duct', [(-.05, 0), (-.05, .15), (.05, .17), (.05, .0)], col, M['carb'], 12, (q * (.66 if y < 0 else .58), y, R), (0, 0, 0)) for q in (-1, 1)]
    for q in (-1, 1): # 앞바퀴 위 작은 날개
        t = np.linspace(.35, 1.75, qn(8) + 2); e = .705 * q; w = .11 * q; strip('brow', [(e, c.FA + (c.FR + .035) * math.cos(a), c.FR + (c.FR + .035) * math.sin(a)) for a in t], [(e + w, c.FA + (c.FR + .028) * math.cos(a), c.FR + (c.FR + .028) * math.sin(a)) for a in t], .008, col, M['carb'])
    K.driver(0, .03, .775, .96); tube('halo', [(0, -.66, .64), (0, -.50, .80), (0, -.40, .872)], .020, col, M['carb']); t = np.linspace(-2.25, 2.25, qn(22) + 5); tube('halo', [(.25 * math.sin(a), -.02 - .385 * math.cos(a), .882 - .07 * max(0, abs(a) - 1.35)) for a in t], .024, col, M['carb'])
    K.mirror(.50, -.44, .13, (.075, .04, .035), 'paint', .72); prism('fin', [(.60, .94), (1.30, .875), (1.80, .84), (1.88, .55), (1.5, .62), (1.0, .78)], 'x', 0, .012, col, M['paint'], .003); wz = .905
    foil('rw', .60, 1.94, wz - .02, .29, .14, col, M['carb'], .10, .12, 0, .03); foil('rf', .60, 2.20, wz + .065, .15, .52, col, M['ring'], .07, .10); K.side([(1.84, wz + .08), (2.38, wz + .15), (2.43, .72), (2.30, .30), (2.02, .30), (1.92, .62)], .607, .014, 'paint'); foil('bw', .59, 2.08, .40, .20, .30, col, M['carb'], .08, .11); prism('pyl', [(1.96, .38), (2.12, .38), (2.16, wz - .02), (2.05, wz - .03)], 'x', 0, .018, col, M['carb'], .004)
    B([(.60, 2.425, .74), (.60, 2.345, .46)], .010, 'tail'); [tube('rain', [(-.045, 2.20, z), (.045, 2.20, z)], .012, col, M['tail']) for z in (.265, .30, .335)]; tube('wl', [(-.6, 2.345, wz + .140), (.6, 2.345, wz + .140)], .006, col, M['tail']); K.diff(1.75, 2.28, .42, .46, .08, .24, (-.44, -.15, .15, .44)); K.pipe(0, 2.19, .46, .045)
    K.face([(.075 + .0 * a, .0) for a in ()], .007) if 0 else B([(.105, -2.36, .325), (.132, -2.05, .385), (.150, -1.80, .44)], .0065, 'head')
PARTS = dict(crimson=crimson, titan=titan, blade=blade, flash=flash, aurora=aurora, graphite=graphite, hound=hound, bolt=bolt); CACHE = 'cache'
def build(cid, lv, num, res=.012, steer=0., led=14, body=True):
    """차 한 대를 만들어 (뿌리, 모음) 을 돌려줘요"""
    c = FLEET[cid](); col = bpy.data.collections.new(cid); bpy.context.scene.collection.children.link(col); root = link(bpy.data.objects.new(cid + '_root', None), col); n = cid
    M = dict(tire=simple(n + 'tire', '#0B0B0D', 0, .62), ring=simple(n + 'ring', lv.get('ring', lv['base']), .3, .35, .5), rim=simple(n + 'rim', lv.get('rim', '#2A2D33'), .95, .24, .3), lip=simple(n + 'lip', lv.get('lip', '#8B9099'), 1, .2), disc=simple(n + 'disc', '#55585E', 1, .35), cal=simple(n + 'cal', lv.get('cal', '#D9A017'), .2, .35, 1), carb=carbon(),
             led=simple(n + 'led', '#000000', em=lv.get('led', '#7FE3FF'), es=led), head=simple(n + 'head', '#000000', em='#EAF6FF', es=led * 1.6), tail=simple(n + 'tail', '#000000', em='#FF1E28', es=led * 1.1), paint=simple(n + 'paint', lv['base'], lv.get('met', .55), lv.get('rough', .27), 1), glass=simple(n + 'glass', '#0A0B0E', 0, .04, 1))
    if body:
        os.makedirs(CACHE, exist_ok=True); v, t, N = c.mesh(res); me = bpy.data.meshes.new(cid + '_body'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(len(t) * 3); me.loops.foreach_set('vertex_index', t.astype(np.int32).ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start', np.arange(0, len(t) * 3, 3, dtype=np.int32)); me.update(); me.shade_smooth(); me.normals_split_custom_set_from_vertices(N.astype(np.float32))
        A = c.attrs(v, lv); y0, z0, s, xm = c.num; ok = np.abs(v[:, 0]) > xm; A['duv'] = np.stack([np.where(ok, (v[:, 1] - y0) * np.sign(v[:, 0]) / s + .5, -5), np.where(ok, (v[:, 2] - z0) / s + .5, -5), np.zeros(len(v))], 1)
        for k, a in A.items():
            if a.ndim == 2: me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.astype(np.float32).ravel())
            else: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32).ravel())
        me.materials.append(bodymat(cid + '_paint', lv, decal(num, lv.get('numfg', '#0A0B0E'), lv.get('numbg', '#F4F6F8'), os.path.abspath(f'{CACHE}/num_{cid}.png')))); link(bpy.data.objects.new(cid + '_body', me), col)
    PARTS[cid](Kit(c, col, M, lv))
    for ya, R, W, T in ((c.FA, c.FR, c.WF, c.TF), (c.RA, c.RR, c.WR, c.TR)):
        for s in (-1, 1):
            e = link(bpy.data.objects.new(cid + '_w', None), col)
            for o in wheel(R, W, col, M, lv.get('wheel', 'y')): o.parent = e
            e.location = (s * (T - W / 2), ya, R); e.rotation_euler = (.3 * (s + 2) + ya, 0, (0 if s > 0 else math.pi) + (steer if ya < 0 else 0))
    for o in col.objects:
        if o is not root and o.parent is None: o.parent = root
    return root, col
