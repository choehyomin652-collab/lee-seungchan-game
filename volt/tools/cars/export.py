# 게임용 가벼운 차 모델 내보내기: 8대 x (가까운 모양, 먼 모양) -> cars.bin + cars.json + num.png
#   python export.py 차이름...   (차마다 out_<차>.bin/json)   그다음   python export.py merge <assets 폴더>
# 유리 · 카본 · 무늬 · 문 틈은 shape.py 의 paint() 계산식을 셰이더로 번역해서 픽셀마다 정해요:   python export.py glsl <js 폴더>
import sys, re, json, os
sys.path.insert(0, '.')
import numpy as np
from cars import CARS
ORDER = [c['id'] for c in CARS]
blob = bytearray()
def put(a):
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(a.tobytes()); return o
def pad4(a): return np.concatenate([a, np.zeros((len(a), 4 - a.shape[1]), a.dtype)], 1)
def pack(P, N, I, ex):
    """위치는 1/8 mm 정수, 방향은 작은 정수. 블렌더(x 옆, y 길이, z 위) -> 게임(x 옆, y 위, z 앞쪽이 -)"""
    Q = np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1); R = np.stack([-N[:, 0], N[:, 2], N[:, 1]], 1); assert len(Q) < 65536, len(Q)
    d = dict(n=len(Q), i=int(I.size)); d['p'] = put(pad4(np.clip(np.round(Q * 8000), -32767, 32767).astype('<i2'))); d['nn'] = put(pad4(np.clip(np.round(R * 127), -127, 127).astype(np.int8)))
    for k, a in ex.items(): d[k] = put(a)
    d['idx'] = put(I.reshape(-1).astype('<u2')); return d
if sys.argv[1] == 'merge':
    from PIL import Image
    out = sys.argv[2]; meta = []; tile = Image.new('RGBA', (1024, 512))
    for i, k in enumerate(ORDER):
        m = json.load(open(f'out_{k}.json')); b = open(f'out_{k}.bin', 'rb').read()
        while len(blob) % 4: blob.append(0)
        o = len(blob); blob.extend(b)
        for l in ('hi', 'lo'):
            for g in m[l].values():
                for a in ('p', 'nn', 'e1', 'm', 'idx'):
                    if a in g: g[a] += o
        meta.append(m); tile.paste(Image.open(f'cache/num_{k}.png').resize((256, 256), Image.LANCZOS), ((i % 4) * 256, (i // 4) * 256))
    open(out + '/cars.bin', 'wb').write(blob); json.dump(meta, open(out + '/cars.json', 'w'), ensure_ascii=False, separators=(',', ':')); tile.save(out + '/num.png', optimize=True); print('total', len(blob) // 1024, 'KB'); sys.exit()
if sys.argv[1] == 'glsl':   # 칠 계산식을 화면 코드로: python export.py glsl <js 폴더>
    from shape import FLEET
    b = ' else '.join(f"if (uCar == {i}) {{ {FLEET[k]().glsl()} }}" for i, k in enumerate(ORDER)); open(sys.argv[2] + '/carpaint.js', 'w').write("// 차마다 유리 · 카본 · 구멍 · 두 번째 색 · 무늬 · 문 틈이 어디인지 정하는 계산식.\n// 직접 고치지 말고 tools/cars/shape.py 를 고친 뒤 python export.py glsl 로 다시 만들어요\nexport const PAINT = `" + b + "`;\n"); print(len(b), '글자', b.count('float t'), '줄'); sys.exit()
import bpy, build as B
from shape import FLEET
MID = dict(tire=0, ring=1, rim=2, lip=3, disc=4, cal=5, carbon=6, led=7, head=8, tail=9, paint=10, glass=11)
def matid(n): n = re.sub(r'\.\d+$', '', n); return next(v for k, v in MID.items() if n.endswith(k))
def tri(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = np.array(o.matrix_world); nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lt = me.loop_triangles; n = len(lt); vi = np.empty(n * 3, np.int32); lt.foreach_get('vertices', vi); sn = np.empty(n * 9, np.float32); lt.foreach_get('split_normals', sn)
    P = (co @ M[:3, :3].T + M[:3, 3])[vi]; N = sn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    if np.linalg.det(M[:3, :3]) < 0: P = P.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); N = N.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
    a = P.reshape(-1, 3, 3); ok = np.repeat(np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-9, 3); m = matid(o.data.materials[0].name); e.to_mesh_clear(); return P[ok], N[ok], np.full(int(ok.sum()), m, np.uint8)
def merge(gs):
    P = np.concatenate([g[0] for g in gs]); N = np.concatenate([g[1] for g in gs]); m = np.concatenate([g[2] for g in gs]); key = np.concatenate([np.round(P * 4000), np.round(N * 40), m[:, None]], 1).astype(np.int32); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return pack(P[ix], N[ix], inv.ravel(), dict(m=pad4(m[ix][:, None])))
def decimate(v, t, target):
    me = bpy.data.meshes.new('d'); me.from_pydata(v.tolist(), [], t.tolist()); o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('w', 'WELD'); m.merge_threshold = 1e-4; m = o.modifiers.new('m', 'DECIMATE'); m.ratio = min(1, target / len(t)); m.use_symmetry = True; m.symmetry_axis = 'X'
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); x = e.to_mesh(); x.calc_loop_triangles(); V = np.array([p.co[:] for p in x.vertices], np.float32); T = np.array([q.vertices[:] for q in x.loop_triangles], np.int32); e.to_mesh_clear(); bpy.data.objects.remove(o); return V, T
def snap(c, V, n=3):
    for _ in range(n): d = c.f(*V.T); V = (V - c.normal(V) * np.clip(d, -.02, .02)[:, None] * .7).astype(np.float32)
    return V
RNG = .5   # 거리는 ±0.5 m 까지 (작은 정수 2바이트)
def fields(c, V, lv): x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; return np.clip(np.stack([c.base(x, y, z) - c.cab(x, y, z) - .010, c.aux(x, y, z)], 1), -RNG, RNG)   # 유리가 올라온 정도, 카본 덧판
def refine(c, V, T, lv, err, short, rounds, cap):
    """무늬 경계가 지나가는데 직선으로 어림이 안 되는 모서리만 반으로 나눠요"""
    for _ in range(rounds):
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); U, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(3, -1).T; L = np.linalg.norm(V[U[:, 0]] - V[U[:, 1]], axis=1); mid = snap(c, (V[U[:, 0]] + V[U[:, 1]]) / 2, 2)
        F = fields(c, V, lv); a, b = F[U[:, 0]], F[U[:, 1]]; sc = np.zeros(len(U)); Nv = c.normal(V); na, nb = Nv[U[:, 0]], Nv[U[:, 1]]; nm = c.normal(mid)
        for w in (.25, .5, .75):
            G = fields(c, mid if w == .5 else snap(c, (V[U[:, 0]] * (1 - w) + V[U[:, 1]] * w).astype(np.float32), 1), lv); e = np.abs(G - (a * (1 - w) + b * w)); near = (a * b < 0) | (a * G < 0) | (np.minimum(np.minimum(np.abs(a), np.abs(b)), np.abs(G)) < .003); sc = np.maximum(sc, np.where(near, e, 0).max(1))
        bend = np.linalg.norm(mid - (V[U[:, 0]] + V[U[:, 1]]) / 2, axis=1); dot = lambda p, q: (p * q).sum(1); turn = (dot(na, nb) < .93) & (dot(na, nm) < .985) & (dot(nb, nm) < .985) & (L > short * 1.8)   # 둥근 모서리는 방향이 확 바뀌는 곳도 나눠요
        mark = (L > short) & ((sc > err) | (bend > err * 1.2)) | (turn & (err < .01)); room = (cap - len(T)) // 2
        if room <= 0 or not mark.any(): break
        if mark.sum() > room: q = np.where(mark, sc + bend * .5 + .001, 0); mark &= q >= np.sort(q)[-room]
        ni = np.full(len(U), -1); ni[mark] = len(V) + np.arange(mark.sum()); V = np.vstack([V, mid[mark]]).astype(np.float32); out = []
        for (p, q, r), (i, j, k) in zip(T.tolist(), ni[inv].tolist()):
            n = (i >= 0) + (j >= 0) + (k >= 0)
            if n == 0: out.append((p, q, r)); continue
            if n == 3: out += [(p, i, k), (i, q, j), (k, j, r), (i, j, k)]; continue
            while not (i >= 0 and (n == 1 or j >= 0)): p, q, r, i, j, k = q, r, p, j, k, i
            out += [(p, i, r), (i, q, r)] if n == 1 else [(i, q, j), (p, i, j), (p, j, r)]
        T = np.array(out, np.int32)
    return V, T
def bodymesh(c, lv, target, err, short, rounds, cap):
    v, t, n = c.mesh(.013 if err < .01 else .02); V, T = decimate(v, t, target); V = snap(c, V); V, T = refine(c, V, T, lv, err, short, rounds, cap); N = c.normal(V); q = V[T]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); k = np.linalg.norm(fn, axis=1) > 1e-9; T, q, fn = T[k], q[k], fn[k]; bad = (fn * N[T].sum(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]
    # 꺾인 모서리: 면 쪽으로 조금 들어간 곳의 방향을 써서 또렷하게
    q = V[T]; c3 = q.mean(1, keepdims=True); p = (q * .62 + c3 * .38).reshape(-1, 3).astype(np.float32); p = snap(c, p, 1); Ni = c.normal(p); Nv = N[T.ravel()]; cr = (Ni * Nv).sum(1) < .982; Nc = np.where(cr[:, None], Ni, Nv); key = np.concatenate([T.reshape(-1, 1), np.round(Nc * 14)], 1).astype(np.int32); _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = T.ravel()[ix]
    F = np.round(fields(c, V, lv) / RNG * 32767).astype('<i2')[vi]; return pack(V[vi], Nc[ix], inv.ravel(), dict(e1=F.copy()))
def run(cid, lv, num, S, tgt):
    bpy.ops.wm.read_factory_settings(use_empty=True); B.SET.update(S); c = FLEET[cid](); root, col = B.build(cid, lv, num, body=False); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); parts = []; wheels = {}
    for o in col.objects:
        if o.type not in ('MESH', 'CURVE'): continue
        if o.parent is not None and o.parent.name.startswith(cid + '_w'):
            e = o.parent
            if e.location.x < 0: continue
            r, l = e.rotation_euler.copy(), e.location.copy(); e.rotation_euler = (0, 0, 0); e.location = (0, 0, 0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); wheels.setdefault('wf' if l.y < 0 else 'wr', dict(loc=[l.x, l.z, l.y], g=[]))['g'].append(tri(o, dg)); e.rotation_euler = r; e.location = l; continue
        parts.append(tri(o, dg))
    out = dict(body=bodymesh(c, lv, *tgt), parts=merge(parts))
    for k, w in wheels.items(): out[k] = merge(w['g']); out[k]['loc'] = [round(float(x), 4) for x in w['loc']]
    print(cid, {k: v['i'] // 3 for k, v in out.items()}, flush=True); return out
for cid in sys.argv[1:]:
    C = next(c for c in CARS if c['id'] == cid); blob = bytearray(); lv = C['lv']; c = FLEET[cid](); B.decal(C['num'], lv.get('numfg', '#0A0B0E'), lv.get('numbg', '#F4F6F8'), os.path.abspath(f'cache/num_{cid}.png')) if os.path.isdir('cache') else os.makedirs('cache')
    m = dict(id=cid, num=C['num'], np=[c.num[0], c.num[1], c.num[2], c.num[3]], fl=c.FLAME, st=c.ST, lv=lv, hi=run(cid, lv, C['num'], dict(seg=28, ns=9, pr=8, tube=0, bevel=False, line=.5), (6500, .004, .022, 5, 10500)), lo=run(cid, lv, C['num'], dict(seg=12, ns=3, pr=5, tube=0, bevel=False, line=.2), (1200, .014, .07, 3, 2400)))
    open(f'out_{cid}.bin', 'wb').write(blob); json.dump(m, open(f'out_{cid}.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('   ', cid, len(blob) // 1024, 'KB', flush=True)
