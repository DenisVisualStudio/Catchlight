# 高端设计型影棚风格（石灰墙 / 画廊 / 水磨石 / 老建筑）各渲一张广角，看空间、材质、窗、天窗、无影墙、纱帘。
#   Blender -b --factory-startup -P 测试/premium.py -- <输出目录> [风格...]
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
only = args[1:] or ['HAUSSMANN', 'LIMEWASH', 'GALLERY', 'TERRAZZO', 'HERITAGE']
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.join(here, '测试')); import psgpu; psgpu.enable()
import photo_studio; photo_studio.register()
from photo_studio import studio as S, room
sc = bpy.context.scene
bpy.ops.ps.demo()
sc.ps.backdrop = 'NONE'
sc.ps.room_size = os.environ.get('PS_SIZE', 'M'); sc.ps.room_on = True
sc.ps.env = 'SKY'; sc.ps.sun_place = True; sc.ps.city = 'TORONTO'; sc.ps.month = 9; sc.ps.day = 20; sc.ps.hour = 15.5; sc.ps.north = math.radians(-60)
cam = S.camera_root(sc); cam.ps.portrait = False; cam.ps.lens = 'L24'; cam.ps.distance = float(os.environ.get('PS_DIST', 4.2)); cam.ps.height = 1.6; cam.ps.azimuth = math.radians(-20)
cam.ps.fstop = 5.6; cam.ps.shutter = 8; cam.ps.iso = 320; cam.ps.wb = 6200   # 环境光和 f/4 1/30 ISO640 一样亮，闪光多 2 档余量
# 闪光按相机光圈配：主光正好、辅光低 1.5 档、轮廓光高 1/3 档（不然人会过曝 4 档多）
for o_ in S.roots(sc, 'LIGHT'):
    k_ = {'Key': 1.0, 'Fill': 2 ** -0.75, 'Rim': 2 ** (1 / 6)}.get(o_.name.split('.')[0], 1.0)
    o_.ps.power = S.power_for_f(o_, sc, cam.ps.fstop * k_)
sc.cycles.samples = int(os.environ.get('PS_SAMPLES', 160)); sc.render.resolution_percentage = int(os.environ.get('PS_RES', 50))
for st in only:
    for w in S.roots(sc, 'WINDOW'):
        S.delete_rig(w)
    sc.ps.room_style = st
    for wall, al in (('E', -2.2), ('E', 1.2), ('W', 0.0)):
        room.add_window(sc, wall, along=al)
    S.setup_render(sc)
    sc.render.filepath = os.path.join(out, 'premium_%s.png' % st); bpy.ops.render.render(write_still=True)
    print('PREMIUM', st, 'h', round(room.room_dims(sc)[2], 2), 'sky', sc.ps.room_skylight, 'cove', sc.ps.room_cove,
          'objs', len([o for o in sc.objects if o.ps.kind in ('ROOM', 'WINDOW') or (o.parent and o.parent.ps.kind in ('ROOM', 'WINDOW'))]))
