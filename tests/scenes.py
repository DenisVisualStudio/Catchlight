# 新功能效果图：房间窗光 + 烟雾、产品顶光（C 架横臂）总览、灯位图。
#   Blender -b --factory-startup -P 测试/scenes.py -- <输出目录>
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), '测试')); import psgpu; psgpu.enable()   # 不能叫 gpu：会和 Blender 自带的 gpu 模块重名
import photo_studio; photo_studio.register()
from photo_studio import studio as S, setplan
sc = bpy.context.scene
bpy.ops.ps.demo()
sc.cycles.samples = 160; sc.render.resolution_percentage = 40
def shot(name):
    sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
# 1 房间 + 日光 + 烟雾
sc.ps.backdrop = 'NONE'; sc.ps.room_on = True; sc.ps.room_style = 'DAYLIGHT'; sc.ps.env = 'SKY'
sc.ps.sun_elev = math.radians(28); sc.ps.sun_rot = math.radians(-100); sc.ps.haze = 0.25
S.clear(sc, ('LIGHT', 'CARD'))
cam = S.camera_root(sc); cam.ps.portrait = False; cam.ps.lens = 'L35'; cam.ps.fstop = 4.0; cam.ps.iso = 400; cam.ps.shutter = 60
cam.ps.azimuth = math.radians(25); cam.ps.distance = 3.4; cam.ps.height = 1.4
shot('room_window')
print('SKY strength', sc.world.node_tree.nodes['Background'].inputs[1].default_value, 'exposure', sc.view_settings.exposure)
# 2 产品顶光：总览
sc.ps.haze = 0; sc.ps.env = 'STUDIO'; sc.ps.backdrop = 'PAPER'; sc.ps.paper = 'GREY'
cam.ps.fstop = 8; cam.ps.iso = 100; cam.ps.shutter = 125
bpy.ops.ps.preset(preset='PRODUCT')
setplan.build(sc, os.path.join(out, 'setplan.html'))
cd = bpy.data.cameras.new('ov'); ov = bpy.data.objects.new('ov', cd); sc.collection.objects.link(ov)
ov.location = (-3.6, -4.2, 3.0); ov.rotation_euler = (math.radians(64), 0, math.radians(-40)); cd.lens = 35
sc.camera = ov; sc.render.resolution_x = 1600; sc.render.resolution_y = 1100; sc.render.resolution_percentage = 60
sc.ps.ambient = 0.7; sc.view_settings.exposure = 0
for o in S.roots(sc, 'LIGHT'):
    S.part(o, 'lamp').data.energy *= 0.03
shot('product_overview')
