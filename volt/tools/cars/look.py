import bpy, math, sys, numpy as np
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.cycles.max_bounces=6; s.cycles.glossy_bounces=4; s.cycles.diffuse_bounces=2; s.cycles.transmission_bounces=2; s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False; s.render.threads_mode='AUTO'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; return s
def cam(loc,to,lens,s,roll=0):
    c=bpy.data.cameras.new('c'); c.lens=lens; o=bpy.data.objects.new('cam',c); s.collection.objects.link(o); o.location=loc; d=Vector(to)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); o.rotation_euler.rotate_axis('Z',roll); s.camera=o; return o
def area(loc,to,size,power,color=(1,1,1),sy=None,s=None,cam_vis=False):
    l=bpy.data.lights.new('a','AREA'); l.energy=power; l.color=color; l.size=size; 
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('a',l); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam_vis; return o
def render(s,path,w,h,spp,transparent=False):
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.cycles.samples=spp; s.render.filepath=path; s.render.film_transparent=transparent; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA' if transparent else 'RGB'; bpy.ops.render.render(write_still=True)
