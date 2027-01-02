# 첫 화면 · 머신 사진을 만들어요: python scenes.py <title|차 이름> 가로 세로 샘플 세밀함 스레드 파일.png
import sys,time,math; sys.path.insert(0,'.')
from look import *; import build as car, env, random
from cars import CARS
ID={c['id']:c for c in CARS}
def put(i,loc=(0,0,0),yaw=0,res=.012,steer=0): c=ID[i]; r,col=car.build(i,c['lv'],c['num'],res=res,steer=steer); r.location=loc; r.rotation_euler=(0,0,yaw); return r,col
def move(objs,v):
    s=bpy.context.scene; s.render.use_motion_blur=True; s.render.motion_blur_shutter=1.0
    for o in objs:
        p=o.location.copy(); o.location=p-Vector(v)/2; o.keyframe_insert('location',frame=0); o.location=p+Vector(v)/2; o.keyframe_insert('location',frame=2)
        act=o.animation_data.action
        for fc in (act.fcurves if hasattr(act,'fcurves') else act.layers[0].strips[0].channelbags[0].fcurves):
            for k in fc.keyframe_points: k.interpolation='LINEAR'
    s.frame_set(1)
def only(lights,cols):
    c=bpy.data.collections.new('recv')
    for k in cols:
        for o in k.objects: c.objects.link(o)
    for l in lights: l.light_linking.receiver_collection=c
def title(s,q):
    env.world(s,1.0); T=env.Track(bend=.0001,seed=5); r,K=put('crimson',(0,0,0),.0,res=q); c=cam((-4.2,-7.5,.74),(-1.95,-.6,1.02),33,s,.0)
    R=[put(i,(x,y,0),0,res=.014)[0] for i,x,y in (('bolt',-5.0,10.5),('titan',-1.3,15),('graphite',-3.9,27),('hound',3.5,10.5))]
    only([area((-.5,-1,4.4),(-.5,-1.001,0),.8,380,(.85,.92,1),sy=6), area((-9,1.5,3.2),(0,0,.5),1.0,700,(.80,.90,1),sy=7), area((3.5,-8.5,2.4),(0,-1,.4),.8,260,(1,.93,.88),sy=3), area((0,6.5,4.2),(0,.5,.6),3,700,(.55,.75,1),sy=1)],[K])
    c.data.dof.use_dof=True; c.data.dof.focus_distance=7.2; c.data.dof.aperture_fstop=1.6; move([c,r,*R],(0,-1.9,0))
def studio(s,i,q):
    s.view_settings.exposure=.45; bg=s.world.node_tree.nodes['Background']; bg.inputs[0].default_value=(.010,.012,.016,1); bg.inputs[1].default_value=1
    bpy.ops.mesh.primitive_plane_add(size=80); f=bpy.context.object; m,nt,b=car.newmat('fl'); b.inputs['Base Color'].default_value=(.008,.009,.011,1); b.inputs['Roughness'].default_value=.2; f.data.materials.append(m); env.fog(nt,16,(.010,.012,.016))
    _,K=put(i,res=q); c=cam((-5.0,-6.9,1.42),(0,-.05,.42),47,s); c.data.shift_x=.085; c.data.shift_y=-.075
    area((0,-.5,5),(0,-.501,0),3,70,(.8,.9,1),sy=5)
    only((area((-1.0,-.5,3.6),(-1.0,-.501,0),.4,170,sy=6),area((1.0,-.5,3.6),(1.0,-.501,0),.4,170,sy=6),area((-5,-2.6,1.9),(0,-.3,.5),.5,210,(.85,.93,1),sy=5),area((1.5,-7,1.6),(0,-1,.4),2.6,110,(1,1,1),sy=.5),area((2,7,2.6),(0,0,.6),5,260,(.8,.9,1),sy=.8)),[K])
if __name__=='__main__':
    w=sys.argv; name,W,H,spp,q,th,out=w[1],int(w[2]),int(w[3]),int(w[4]),float(w[5]),int(w[6]),w[7]; s=reset(); s.render.threads_mode='FIXED'; s.render.threads=th; s.cycles.sample_clamp_indirect=4; s.cycles.adaptive_threshold=.03; t=time.time()
    title(s,q) if name=='title' else studio(s,name,q)
    t1=time.time(); render(s,bpy.path.abspath(out) if out[0]=='/' else __import__('os').path.abspath(out),W,H,spp,False); print('DONE',name,round(t1-t,1),round(time.time()-t1,1))
