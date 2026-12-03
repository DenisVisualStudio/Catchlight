# 后台冒烟测试：直接从源码目录加载插件，搭演示场景并渲染一张小图。
# 用法：Blender -b --factory-startup -P 测试/smoke.py -- <输出目录> [预设]
import bpy, sys, os, importlib
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]; preset = args[1] if len(args) > 1 else 'THREE'
bpy.ops.wm.read_factory_settings(use_empty=True)
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), '测试')); import psgpu; psgpu.enable()   # 不能叫 gpu：会和 Blender 自带的 gpu 模块重名
import photo_studio
photo_studio.register()
from photo_studio import studio as S
sc = bpy.context.scene
bpy.ops.ps.demo()
if preset != 'THREE':
    S.apply_preset(sc, preset)
for o in S.roots(sc, 'LIGHT'):
    print('LIGHT', o.name, o.ps.fixture, o.ps.modifier, 'power %.2f' % o.ps.power, S.power_text(o),
          S.fstop_text(S.meter(o, sc)), 'W=%.1f' % S.part(o, 'lamp').data.energy)
print('EXPOSURE', sc.view_settings.exposure, sc.render.resolution_x, sc.render.resolution_y)
sc.cycles.samples = int(os.environ.get('PS_SAMPLES', 96))
sc.render.resolution_percentage = int(os.environ.get('PS_PCT', 40))
sc.render.filepath = os.path.join(out, 'smoke_%s.png' % preset)
bpy.ops.render.render(write_still=True)
# 俯视总览（看器材模型）
import math
cd = bpy.data.cameras.new('ov'); ov = bpy.data.objects.new('ov', cd); sc.collection.objects.link(ov)
ov.location = (-5.5, -6.5, 4.6); ov.rotation_euler = (math.radians(62), 0, math.radians(-40)); cd.lens = 32
keep = (sc.camera, sc.view_settings.exposure)
sc.camera = ov; sc.render.resolution_x = 1600; sc.render.resolution_y = 1000
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.6
sc.view_settings.exposure = 0
for o in S.roots(sc, 'LIGHT'):
    S.part(o, 'lamp').data.energy *= 0.02
sc.render.filepath = os.path.join(out, 'overview_%s.png' % preset)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'smoke.blend'))
