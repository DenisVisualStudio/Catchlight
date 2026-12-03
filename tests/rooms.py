# 四种写实影棚风格各渲一张（日光 + 开窗），检查材质和光线。
#   Blender -b --factory-startup -P 测试/rooms.py -- <输出目录>
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.join(here, '测试')); import psgpu; psgpu.enable()
import photo_studio; photo_studio.register()
from photo_studio import studio as S, room
sc = bpy.context.scene
bpy.ops.ps.demo()
sc.ps.backdrop = 'NONE'
sc.ps.room_size = 'M'; sc.ps.room_on = True
bpy.ops.ps.add_window(wall='E'); bpy.ops.ps.add_window(wall='E'); bpy.ops.ps.add_window(wall='N')
for w in S.roots(sc, 'WINDOW'):
    w.ps.win_h = 2.2; w.ps.sill = 0.6
sc.ps.env = 'SKY'; sc.ps.sun_place = True; sc.ps.city = 'TORONTO'; sc.ps.month = 9; sc.ps.day = 20; sc.ps.hour = 15.5; sc.ps.north = math.radians(-60)
cam = S.camera_root(sc); cam.ps.portrait = False; cam.ps.lens = 'L24'; cam.ps.azimuth = math.radians(-25); cam.ps.distance = 3.2; cam.ps.height = 1.5
cam.ps.f_sel = '13'; cam.ps.ss_sel = '13'; cam.ps.iso_sel = '9'   # f/4, 1/30, ISO 400
sc.cycles.samples = 128; sc.render.resolution_percentage = 40
for st in room.ROOM_STYLES:
    sc.ps.room_style = st
    S.setup_render(sc)
    sc.render.filepath = os.path.join(out, 'room_%s.png' % st); bpy.ops.render.render(write_still=True)
    print('ROOM', st, 'EV', round(S.exposure_value(sc), 1))
