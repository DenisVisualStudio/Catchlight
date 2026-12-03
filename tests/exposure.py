# 曝光实测：18% 灰卡正对灯，改光圈 / ISO / 快门，量画面中心亮度（= 线性值 × 2^曝光补偿），看每档是不是正好 ×2 或 ÷2。
#   Blender -b --factory-startup -P 测试/exposure.py
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
bpy.ops.wm.read_factory_settings(use_empty=True)
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(here, '测试')); import psgpu; psgpu.enable()
import numpy as np, tempfile
import photo_studio; photo_studio.register()
from photo_studio import studio as S
sc = bpy.context.scene
S.setup_render(sc); sc.cycles.samples = 32; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
S.get_target(sc).location = (0, 0, 1.5); S.apply_world(sc)
bpy.ops.mesh.primitive_plane_add(size=0.6, location=(0, 0, 1.5), rotation=(math.radians(90), 0, 0))
m = bpy.data.materials.new('g'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.18, 0.18, 0.18, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
bpy.context.object.data.materials.append(m)
cam = S.add_camera(sc, 0, 3.0, 1.5, 'A7M5', 'L85', False)
sc.render.resolution_percentage = 6; sc.render.image_settings.file_format = 'OPEN_EXR'
out = os.path.join(tempfile.gettempdir(), 'ps_exp.exr')
def meas():
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(out, check_existing=False); w, h = im.size
    a = np.array(im.pixels[:]).reshape(h, w, 4); v = float(a[h//2-2:h//2+2, w//2-2:w//2+2, 1].mean()); bpy.data.images.remove(im)
    return v * 2 ** sc.view_settings.exposure
def run(kind, fx, steps):
    S.clear(sc, ('LIGHT',))
    S.add_light(sc, fx, 'STD', 'NONE', 25.0, 2.0, 1.5, f=8.0)
    p = cam.ps; p.fstop = 8.0; p.iso = 100; p.shutter = 125
    base = meas()
    mf = S.meter(S.roots(sc, 'LIGHT')[0], sc)
    want0 = 0.18 * (mf / 8.0) ** 2
    print('%s  基准 f/8 1/125 ISO100  测光表 f/%.1f  灰卡 = %.3f（按测光表应≈%.3f，差 %+.2f 档）' % (kind, mf, base, want0, math.log2(base / want0)))
    for label, fn, want in steps:
        p.fstop, p.iso, p.shutter = 8.0, 100, 125
        fn(p); v = meas()
        print('   %-22s 实测 %+5.2f 档   应为 %+5.2f 档' % (label, math.log2(v / base), want))
run('闪光灯 AD600Pro', 'AD600PRO', [
    ('光圈 f/8 → f/5.6', lambda p: setattr(p, 'fstop', 5.6), 1.0),
    ('光圈 f/8 → f/11', lambda p: setattr(p, 'fstop', 11.0), -1.0),
    ('光圈 f/8 → f/7.1 (1/3档)', lambda p: setattr(p, 'fstop', 7.1), 1/3),
    ('ISO 100 → 200', lambda p: setattr(p, 'iso', 200), 1.0),
    ('ISO 100 → 400', lambda p: setattr(p, 'iso', 400), 2.0),
    ('快门 1/125 → 1/60', lambda p: setattr(p, 'shutter', 60), 0.0),
    ('快门 1/125 → 1/250', lambda p: setattr(p, 'shutter', 250), 0.0),
    ('快门 1/125 → 1/500 (HSS)', lambda p: setattr(p, 'shutter', 500), -3.0),
])
run('常亮灯 SL300III', 'SL300III', [
    ('光圈 f/8 → f/5.6', lambda p: setattr(p, 'fstop', 5.6), 1.0),
    ('ISO 100 → 200', lambda p: setattr(p, 'iso', 200), 1.0),
    ('快门 1/125 → 1/60', lambda p: setattr(p, 'shutter', 60), 1.06),
    ('快门 1/125 → 1/30', lambda p: setattr(p, 'shutter', 30), 2.06),
    ('快门 1/125 → 1/250', lambda p: setattr(p, 'shutter', 250), -1.0),
])
l = S.roots(sc, 'LIGHT')[0]; cam.ps.fstop, cam.ps.iso, cam.ps.shutter = 8.0, 100, 125
b0 = meas(); l.ps.power -= 1.0; b1 = meas()
print('功率 −1.0  实测 %+5.2f 档   应为 −1.00 档' % math.log2(b1 / b0))
