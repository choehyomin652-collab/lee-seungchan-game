import sys, os; sys.path.insert(0, '.')
from look import *; import build as car; from cars import CARS
# 쓰기: prev.py f34,rear,side 차이름... (q_<차>_<보기>.png)
V = {'f34': ((-4.2, -5.7, 1.45), (0, -.1, .42), 50), 'r34': ((3.8, 5.7, 1.7), (0, .2, .45), 50), 'rear': ((.0, 7.4, 2.7), (0, 0, .5), 50), 'side': ((-9, 0, .8), (0, 0, .55), 62), 'top': ((-.01, -.0, 10), (0, 0, 0), 62), 'fr': ((-1.2, -7.2, .9), (0, 0, .48), 62)}
for cid in sys.argv[2:]:
    s = reset(); bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.05, .06, .08, 1); bg.inputs[1].default_value = .9
    bpy.ops.mesh.primitive_plane_add(size=60); f = bpy.context.object; m, nt, b = car.newmat('fl'); b.inputs['Base Color'].default_value = (.02, .022, .026, 1); b.inputs['Roughness'].default_value = .22; f.data.materials.append(m)
    area((0, -1, 4.2), (0, 0, 0), 1.6, 360, sy=6, s=s); area((-5, -3, 2.4), (0, -.5, .5), .8, 300, (.75, .87, 1), sy=5); area((5, 2, 2.2), (0, .5, .5), .8, 340, (.7, .85, 1), sy=5); area((0, 7, 2.5), (0, 0, .6), 5, 260, (1, 1, 1), sy=1); area((-6, 3, 2.5), (0, 0, .5), 2, 160, sy=3)
    s.render.threads_mode = 'FIXED'; s.render.threads = 1; C = next(c for c in CARS if c['id'] == cid); car.build(cid, C['lv'], C['num'], res=.016)
    for k in sys.argv[1].split(','): cam(*V[k], s); render(s, f'{os.getcwd()}/q_{cid}_{k}.png', 720, 405, 10)
