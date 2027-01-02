import bpy, math, random, numpy as np
from mathutils import Vector
import build as car
from build import mesh, box, simple, hexc, newmat, tube, prism, link
FOG=(.020,.030,.052)
def fog(nt,L=170,col=FOG):
    """aerial haze inside a material: fades the surface toward the sky colour with distance"""
    N=nt.nodes; K=nt.links; out=[n for n in N if n.type=='OUTPUT_MATERIAL'][0]; src=out.inputs['Surface'].links[0].from_socket
    cd=N.new('ShaderNodeCameraData'); m=N.new('ShaderNodeMath'); m.operation='DIVIDE'; m.inputs[1].default_value=-L; K.new(cd.outputs['View Distance'],m.inputs[0]); e=N.new('ShaderNodeMath'); e.operation='EXPONENT'; K.new(m.outputs[0],e.inputs[0]); s=N.new('ShaderNodeMath'); s.operation='SUBTRACT'; s.inputs[0].default_value=1; K.new(e.outputs[0],s.inputs[1])
    em=N.new('ShaderNodeEmission'); em.inputs[0].default_value=(*col,1); mx=N.new('ShaderNodeMixShader'); K.new(s.outputs[0],mx.inputs[0]); K.new(src,mx.inputs[1]); K.new(em.outputs[0],mx.inputs[2]); K.new(mx.outputs[0],out.inputs['Surface'])
def emis(name,c,st,L=260):
    m,nt,b=newmat(name); nt.nodes.remove(b); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=hexc(c); e.inputs[1].default_value=st; nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs['Surface']); fog(nt,L); return m
def asphalt():
    m,nt,b=newmat('asphalt'); N=nt.nodes; K=nt.links; g=N.new('ShaderNodeNewGeometry')
    def noise(sc,det=4): n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; K.new(g.outputs['Position'],n.inputs['Vector']); return n.outputs[0]
    r=N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.42; r.inputs['From Max'].default_value=.62; r.inputs['To Min'].default_value=.10; r.inputs['To Max'].default_value=.42; K.new(noise(.35),r.inputs['Value']); K.new(r.outputs[0],b.inputs['Roughness'])
    b.inputs['Base Color'].default_value=(.014,.015,.018,1); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.10; bp.inputs['Distance'].default_value=.01; K.new(noise(60,2),bp.inputs['Height']); K.new(bp.outputs[0],b.inputs['Normal']); fog(nt); return m
def windows(name,warm,st,cu=1.9,cv=3.4,th=.60):
    m,nt,b=newmat(name); N=nt.nodes; K=nt.links; b.inputs['Base Color'].default_value=(.010,.012,.018,1); b.inputs['Roughness'].default_value=.35
    g=N.new('ShaderNodeNewGeometry'); sp=N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Position'],sp.inputs[0])
    def M(op,a,b_=None):
        n=N.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b_)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: K.new(v,n.inputs[i])
        return n.outputs[0]
    u=M('DIVIDE',M('ADD',sp.outputs[0],sp.outputs[1]),cu); v=M('DIVIDE',sp.outputs[2],cv); fu,fv=M('FLOOR',u),M('FLOOR',v); oi=N.new('ShaderNodeObjectInfo')
    cb=N.new('ShaderNodeCombineXYZ'); K.new(fu,cb.inputs[0]); K.new(fv,cb.inputs[1]); K.new(oi.outputs['Random'],cb.inputs[2]); wn=N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions='3D'; K.new(cb.outputs[0],wn.inputs['Vector'])
    lit=M('GREATER_THAN',wn.outputs['Value'],th); mu=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',M('FRACT',u),.5)),.36); mv=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',M('FRACT',v),.5)),.27)
    nz=N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Normal'],nz.inputs[0]); side=M('LESS_THAN',M('ABSOLUTE',nz.outputs[2]),.5)
    f=M('MULTIPLY',M('MULTIPLY',lit,mu),M('MULTIPLY',mv,side)); K.new(M('MULTIPLY',f,M('MULTIPLY',M('POWER',wn.outputs['Value'],6.0),st)),b.inputs['Emission Strength'])
    mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; K.new(M('GREATER_THAN',M('FRACT',M('MULTIPLY',wn.outputs['Value'],37.0)),warm),mx.inputs[0]); mx.inputs[6].default_value=hexc('#FFC27A'); mx.inputs[7].default_value=hexc('#8FC4FF'); K.new(mx.outputs[2],b.inputs['Emission Color']); fog(nt,230); return m
def textimg(txt,w,h,fg,bg,path,size=.72,font='num.ttf'):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im); d.text((w/2,h/2),txt,font=ImageFont.truetype(font,int(h*size)),fill=fg,anchor='mm'); im.save(path); return path
def chevimg(path,fg='#FF3A2E',bg='#0A0C10'):
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(512,256),bg); d=ImageDraw.Draw(im)
    for k in range(3): x=40+k*150; d.polygon([(x,30),(x+60,30),(x+140,128),(x+60,226),(x,226),(x+80,128)],fill=fg)
    im.save(path); return path
def imgmat(name,path,st):
    import os
    m,nt,b=newmat(name); nt.nodes.remove(b); e=nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value=st; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.abspath(path)); uv=nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uv.outputs[0],t.inputs[0]); nt.links.new(t.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs['Surface']); fog(nt,260); return m
def quad(name,p,col,mat):
    o=mesh(name,p,[(0,1,2,3)],col,mat,False); uv=o.data.uv_layers.new(name='UVMap'); 
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
    return o
class Track:
    HW=7.2
    def __init__(s,bend=1.0,seed=3,lights=True,start=True):
        s.bend=bend; s.col=col=bpy.data.collections.new('env'); bpy.context.scene.collection.children.link(col); rnd=random.Random(seed)
        ys=np.concatenate([np.arange(140,-120,-1.0),np.arange(-120,-460,-2.0)]); s.ys=ys; W=s.HW
        def strip(name,off,mat,z0=0.0,z1=0.0,sel=None,step=1):
            v=[];f=[]
            for i,y in enumerate(ys): p0=s.pt(y,off[0],z0); p1=s.pt(y,off[1],z1); v+= [p0,p1]
            for i in range(len(ys)-1):
                if sel is None or sel(i,ys[i]): f.append((2*i,2*i+1,2*i+3,2*i+2))
            return mesh(name,v,f,col,mat,False)
        s.road=strip('road',(-W-3.2,W+3.2),asphalt())
        ln=simple('line','#D8DEE6',0,.35,em='#DCE8F5',es=.35); fog(ln.node_tree); red=simple('kr','#C0121C',0,.4,em='#FF2A30',es=.25); fog(red.node_tree)
        for q in(-1,1): strip('edge',(q*W,q*W+q*.16),ln,.006,.006); strip('k1',(q*(W+.35),q*(W+1.05)),red,.012,.05,lambda i,y:int(y//2)%2==0); strip('k2',(q*(W+.35),q*(W+1.05)),ln,.012,.05,lambda i,y:int(y//2)%2==1)
        strip('mid',(-.07,.07),ln,.005,.005,lambda i,y:int(y//3)%3==0)
        conc=simple('conc','#15181E',0,.45); fog(conc.node_tree); stl=simple('steel','#20242C',.8,.4); fog(stl.node_tree)
        LR=emis('ledR','#FF2A36',9); LB=emis('ledB','#6FC8FF',9); LW=emis('ledW','#EAF4FF',22); LA=emis('ledA','#FF9A3A',9)
        for q,ld in((-1,LR),(1,LB)):
            w=W+3.2; strip('wall',(q*w,q*(w+.02)),conc,0,1.0); strip('wallt',(q*(w+.02),q*(w+.4)),conc,1.0,1.0); strip('wled',(q*(w-.012),q*(w-.008)),ld,.80,.86); strip('wled2',(q*(w-.012),q*(w-.008)),ld,.16,.185)
            strip('fence',(q*(w+.3),q*(w+.32)),stl,2.9,2.96)
            for y in np.arange(120,-330,-6): a=s.pt(y,q*(w+.3),1.0); b=(a[0],a[1],a[2]+1.95); tube('post',[a,b],.03,col,stl)
        # chevrons on the outside of the bend
        cv=imgmat('chev',chevimg('cache/chev.png'),5); side=-1 if bend>0 else 1
        for y in np.arange(-46,-250,-8.0):
            a=s.pt(y,side*(W+3.15),0); b=s.pt(y-4.6,side*(W+3.15),0); p=[(b[0],b[1],1.15),(a[0],a[1],1.15),(a[0],a[1],2.5),(b[0],b[1],2.5)] if side<0 else [(a[0],a[1],1.15),(b[0],b[1],1.15),(b[0],b[1],2.5),(a[0],a[1],2.5)]
            quad('chev',p,col,cv)
        # lamp posts with pools of light
        for i,y in enumerate(np.arange(112,-330,-22)):
            for q in(-1,1):
                a=s.pt(y,q*(W+4.0),0); t=s.pt(y,q*(W-1.2),8.6); tube('lp',[a,(a[0],a[1],8.2),(t[0],t[1],8.7)],.07,col,stl); mesh('lh',*box((t[0],t[1],8.6),(1.7,.42,.07)),col,LW,False)
                if lights and -150<y<60: 
                    l=bpy.data.lights.new('lamp','AREA'); l.shape='RECTANGLE'; l.size=1.7; l.size_y=.5; l.energy=900; l.color=(.86,.93,1); o=bpy.data.objects.new('lamp',l); col.objects.link(o); o.location=(t[0],t[1],8.5); o.visible_camera=False; o.visible_glossy=False
        # gantries
        for k,y in enumerate([-34,-96,-170,52] if start else [-96,-170]): s.gantry(y,k,stl,LW,LR,LB)
        # city
        mats=[windows('win%d'%i,w,st,cu,cv,th) for i,(w,st,cu,cv,th) in enumerate([(.35,5,.95,2.3,.66),(.7,4.5,1.25,2.1,.72),(.2,5.5,.75,2.5,.74)])]
        for i in range(150):
            q=rnd.choice((-1,1)); y=rnd.uniform(130,-470); d=rnd.uniform(34,135); w,dp=rnd.uniform(10,24),rnd.uniform(10,24); h=rnd.uniform(12,38)+(rnd.random()**2.2)*105*min(1,d/50); p=s.pt(y,q*(W+d),0)
            o=mesh('b',*box((0,0,0),(w,dp,h)),col,mats[i%3],False); o.location=(p[0],p[1],h/2-1); o.rotation_euler.z=rnd.choice((0,.4,-.5,.8))
            if rnd.random()<.28: z=h-1; tube('roof',[(p[0]-w/2,p[1]+dp/2,z),(p[0]+w/2,p[1]+dp/2,z)],.16,col,rnd.choice((LR,LB,LA)))
        # big screens
        sc=[('VOLT GP','#F4F6F8','#A80C18'),('FULL CHARGE','#0B0D11','#D9DEE6'),('NO LIMIT','#F4F6F8','#0D2E8C')]
        for i,(y,q,h0) in enumerate([(-62,1,7),(-110,-1,9),(-165,1,10),(88,-1,9),(70,1,7)]):
            t=sc[i%3]; m=imgmat('scr%d'%i,textimg(t[0],1024,320,t[1],t[2],'cache/scr%d.png'%i,.60),2.4); c=s.pt(y,q*(W+9),0); a=(c[0]-5.5,c[1]-q*1.5,h0); b=(c[0]+5.5,c[1]+q*1.5,h0); 
            if y<0: a,b=b,a
            quad('scr',[a,b,(b[0],b[1],h0+3.5),(a[0],a[1],h0+3.5)],col,m); tube('sp',[(c[0],c[1],0),(c[0],c[1],h0)],.22,col,stl)
        s.LB,s.LR,s.LA,s.LW,s.stl=LB,LR,LA,LW,stl
    def cx(s,y): d=np.maximum(0,-y-22.); return float(s.bend*(.0021*d**2/(1+d*.0035)))-0.0
    def pt(s,y,off,z=0):
        e=.5; t=(s.cx(y-e)-s.cx(y+e))/(2*e); n=1/math.sqrt(1+t*t); d=max(0,-y-60); return (s.cx(y)+off*n, y+off*t*n, z+.00022*d*d/(1+d*.006)*0+z*0)
    def gantry(s,y,k,stl,LW,LR,LB):
        w=s.HW+3.6; a=s.pt(y,-w); b=s.pt(y,w); H=7.2
        for p in(a,b): mesh('gp',*box((p[0],p[1],H/2),(.5,.5,H)),s.col,stl,False)
        for dz in(0,1.3): tube('gb',[(a[0],a[1],H+dz),(b[0],b[1],H+dz)],.13,s.col,stl)
        n=14
        for i in range(n): f=lambda q:(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q); u,v=f(i/n),f((i+1)/n); tube('gt',[(*u,H+(0 if i%2 else 1.3)),(*v,H+(1.3 if i%2 else 0))],.06,s.col,stl)
        tube('gl',[(a[0],a[1]+.2,H-.18),(b[0],b[1]+.2,H-.18)],.05,s.col,LR if k%2==0 else LB); tube('gl2',[(a[0],a[1]-.2,H-.18),(b[0],b[1]-.2,H-.18)],.05,s.col,LW)
def world(s,st=1.0):
    nt=s.world.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],r.inputs[0]); e=r.color_ramp.elements; e[0].position=0; e[0].color=(.030,.040,.066,1); e[1].position=.55; e[1].color=(.003,.005,.011,1); n=e.new(.12); n.color=(.018,.024,.046,1); nt.links.new(r.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=st
def capsule(col,loc,LB,rot=0,name='cap'):
    """item pickup: hexagonal power cell"""
    gl=bpy.data.materials.get('cell')
    if not gl:
        gl,nt,b=newmat('cell'); b.inputs['Base Color'].default_value=(.02,.10,.14,1); b.inputs['Roughness'].default_value=.08; b.inputs['Alpha'].default_value=.38; b.inputs['Emission Color'].default_value=hexc('#2FC9FF'); b.inputs['Emission Strength'].default_value=.5
        bpy.data.materials.new('x')
    e=bpy.data.objects.new(name,None); link(e,col); e.location=loc; e.rotation_euler=(.12,0,rot); e.scale=(1.35,)*3; hx=lambda r,z:[(r*math.cos(a),r*math.sin(a),z) for a in [math.pi/3*i for i in range(6)]]
    R,h=.52,.55; v=hx(R*.72,-h)+hx(R,-h*.62)+hx(R,h*.62)+hx(R*.72,h); f=[tuple(range(6))[::-1],tuple(range(18,24))]+[(6*k+i,6*k+(i+1)%6,6*k+6+(i+1)%6,6*k+6+i) for k in range(3) for i in range(6)]; o=mesh('c',v,f,col,gl,False); o.parent=e
    for r,z in((R*1.0,-h*.62),(R*1.0,h*.62)): p=hx(r,z); t=tube('r',p+[p[0]],.030,col,LB); t.parent=e
    for i in range(6): a,b=hx(R,-h*.62)[i],hx(R,h*.62)[i]; t=tube('p',[a,b],.018,col,LB); t.parent=e
    b=[(.05,.0,.36),(-.20,.0,-.03),(-.02,.0,-.03),(-.07,.0,-.36),(.20,.0,.06),(.02,.0,.06)]; 
    q=prism('bolt',[(x,z) for x,_,z in b],'x',0,.07,col,bpy.data.materials['ledA'],.004); q.rotation_euler.z=math.pi/2; q.parent=e; return e
