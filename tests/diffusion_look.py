# 透光材料效果对比：同一盏裸闪光灯（标准罩）直打 / 隔 6×6 丝绸 / 隔 6×6 全网格布。相机光圈按测光表跟着调（曝光一样），看阴影软硬。
#   Blender -b --factory-startup -P 测试/diffusion_look.py -- <输出目录>
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '测试'))
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
import psgpu; psgpu.enable()
import photo_studio; photo_studio.register()
from photo_studio import studio as S
from photo_studio.data import F_STOPS
sc = bpy.context.scene
bpy.ops.ps.demo()
S.clear(sc, ('LIGHT',))
key = S.add_light(sc, 'AD600PRO', 'STD', 'NONE', -40.0, 3.0, 1.9, f=8.0)
cam = S.camera_root(sc)
t = S.target_loc(key); pv = S.pivot_world(key)
for case, card in (('bare', None), ('silk', 'BF6_SILK'), ('grid', 'BF6_GRID1')):
    S.clear(sc, ('CARD',))
    if card:
        c = S.add_card(sc, card, 0.0, 1.0)
        c.ps.aim = False
        mid = pv.lerp(t, 0.62)
        c.location = (mid.x, mid.y, 0.0); c.ps.height = mid.z
        bpy.context.view_layer.update()
        pvt = S.part(c, 'pivot'); pvt.rotation_euler = (t - pv).normalized().to_track_quat('Z', 'Y').to_euler()
        bpy.context.view_layer.update()
    m = S.meter(key, sc)
    cam.ps.fstop = min(F_STOPS, key=lambda f: abs(math.log2(f / m)))
    S.setup_render(sc); sc.cycles.samples = 256; sc.render.resolution_percentage = 40
    sc.render.filepath = os.path.join(out, 'look_%s.png' % case); bpy.ops.render.render(write_still=True)
    print('LOOK', case, 'meter f/%.1f' % m, 'camera f/%.1f' % cam.ps.fstop, flush=True)
