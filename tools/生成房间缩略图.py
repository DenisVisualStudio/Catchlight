# 渲染每种房间风格的小图到 photo_studio/thumbs/room_<风格>.png（侧栏风格选择器用）。改了房间风格后重新跑：
#   Blender -b --factory-startup -P 工具/生成房间缩略图.py [-- 风格...]
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, '测试')); import psgpu
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
psgpu.enable()
import photo_studio; photo_studio.register()
from photo_studio import studio as S, room
out = os.path.join(here, 'photo_studio', 'thumbs')
sc = bpy.context.scene
bpy.ops.ps.demo()
S.clear(sc, ('LIGHT', 'CARD'))
sc.ps.backdrop = 'NONE'
sc.ps.room_size = 'M'; sc.ps.room_on = True
sc.ps.env = 'SKY'; sc.ps.sun_place = True; sc.ps.city = 'TORONTO'; sc.ps.month = 9; sc.ps.day = 20; sc.ps.hour = 15.0; sc.ps.north = math.radians(-60)
cam = S.camera_root(sc); cam.ps.portrait = False; cam.ps.lens = 'L24'; cam.ps.distance = 4.4; cam.ps.height = 1.5; cam.ps.azimuth = math.radians(-35)
cam.ps.fstop = 2.8; cam.ps.iso = 1250; cam.ps.shutter = 30; cam.ps.wb = 6500
sc.render.resolution_x = sc.render.resolution_y = 384; sc.render.resolution_percentage = 100
sc.cycles.samples = 256
for st in (args or list(room.ROOM_STYLES)):
    for w in S.roots(sc, 'WINDOW'):
        S.delete_rig(w)
    sc.ps.room_style = st
    room.add_window(sc, 'E', along=-1.0)
    room.add_window(sc, 'N', along=1.6)
    S.refresh_camera(cam, sc)
    S.setup_render(sc)
    sc.render.filepath = os.path.join(out, 'room_%s.png' % st)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 384, 384, 100
    bpy.ops.render.render(write_still=True)
    print('THUMB', st)
