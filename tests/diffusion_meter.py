# 柔光布放在灯和主体之间不同位置时，主体处实际照度 vs 测光表。灰卡放在主体（目标点）处朝灯。
#   Blender -b --factory-startup -P 测试/diffusion_meter.py
import bpy, sys, os, math, tempfile
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '测试'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import psgpu; psgpu.enable()
import numpy as np
import photo_studio; photo_studio.register()
from photo_studio import studio as S
sc = bpy.context.scene
S.setup_render(sc); sc.cycles.samples = int(os.environ.get('PS_SAMPLES', 384)); sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
sc.cycles.max_bounces = 12; sc.cycles.diffuse_bounces = 6; sc.cycles.transmission_bounces = 12; sc.cycles.transparent_max_bounces = 32
S.get_target(sc).location = (0, 0, 1.5); sc.ps.ambient = 0.0; S.apply_world(sc)
key = S.add_light(sc, os.environ.get('PS_FX', 'AD600PRO'), os.environ.get('PS_MOD', 'STD'), 'NONE', 0.0, 3.0, 1.5, f=8.0)
S.set_target(sc, (0, 0, 1.5)); bpy.context.view_layer.update()
t = S.target_loc(key); assert abs(t.z - 1.5) < 1e-3, t; pv = S.pivot_world(key); dirv = (t - pv).normalized()
bpy.ops.mesh.primitive_plane_add(size=0.2, location=t)
card = bpy.context.object; card.rotation_euler = (-dirv).to_track_quat('Z', 'Y').to_euler()
m = bpy.data.materials.new('g'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.18, 0.18, 0.18, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
card.data.materials.append(m)
c = bpy.data.objects.new('mcam', bpy.data.cameras.new('mcam')); sc.collection.objects.link(c)
side = dirv.cross(__import__('mathutils').Vector((0, 0, 1))).normalized()
c.location = t - dirv * 0.5 + side * 0.25
c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 85; sc.camera = c
sc.render.resolution_x = sc.render.resolution_y = 64; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'OPEN_EXR'
out = os.path.join(tempfile.gettempdir(), 'ps_dm2.exr')
def meas():
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(out, check_existing=False); w, h = im.size
    a = np.array(im.pixels[:]).reshape(h, w, 4); v = float(a[h//2-5:h//2+5, w//2-5:w//2+5, 1].mean()); bpy.data.images.remove(im)
    return v
base = meas(); m0 = S.meter(key, sc)
for cardk in os.environ.get('PS_CARDS', 'BF6_SILK,BF6_GRID1').split(','):
    for frac in (0.3, 0.62, 0.85):
        S.clear(sc, ('CARD',))
        cc = S.add_card(sc, cardk, 0.0, 1.0); cc.ps.aim = False
        mid = pv.lerp(t, frac); cc.location = (mid.x, mid.y, 0.0); cc.ps.height = mid.z
        bpy.context.view_layer.update()
        S.part(cc, 'pivot').rotation_euler = dirv.to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update()
        S.part(cc, 'card').visible_camera = False
        assert (S.part(cc, 'card').matrix_world.translation - mid).length < 0.02, (S.part(cc, 'card').matrix_world.translation, mid)
        v = meas(); m1 = S.meter(key, sc)
        print('DM %-10s 位置 %.2f（离主体 %.2f 米）  实测 %.2f 档   测光表 %.2f 档   差 %+.2f' % (
            cardk, frac, (1 - frac) * (t - pv).length, math.log2(base / v), 2 * math.log2(m0 / m1), math.log2(base / v) - 2 * math.log2(m0 / m1)), flush=True)
