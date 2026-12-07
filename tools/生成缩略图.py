# 渲染器材缩略图到 photo_studio/thumbs/。改了附件/灯具/板的外形或增删了条目后重新跑：
#   Blender -b --factory-startup -P 工具/生成缩略图.py [-- 只渲染的前缀，如 md_ ；或单独一件，如 cd_VFLAT_S ]
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
only = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1 else ''
one = only if len(only) > 3 else ''      # 也可以只渲染一件：-- cd_VFLAT_S
only = only[:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), '测试')); import psgpu; psgpu.enable()   # 不能叫 gpu：会和 Blender 自带的 gpu 模块重名
import photo_studio
photo_studio.register()
from photo_studio import studio as S
from photo_studio.data import MODIFIERS, FIXTURES, CARDS
out = os.path.join(here, 'photo_studio', 'thumbs'); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
S.setup_render(sc)
sc.cycles.samples = 48; sc.cycles.use_adaptive_sampling = False
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 192
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
sc.ps.ambient = 1.2; S.apply_world(sc)
tgt = S.get_target(sc); tgt.location = (0, -10, 1.5)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
aim = bpy.data.objects.new('aim', None); sc.collection.objects.link(aim)
c = cam.constraints.new('TRACK_TO'); c.target = aim; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cd.lens = 70
# 一盏柔和的补光，让黑色外壳有层次
fill = bpy.data.lights.new('f', 'AREA'); fill.size = 4; fill.energy = 300
fo = bpy.data.objects.new('f', fill); sc.collection.objects.link(fo); fo.location = (-3, -4, 4)
c2 = fo.constraints.new('TRACK_TO'); c2.target = aim; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'

def shoot(name, root, size, center_z, az=-38, el=12, hide_stand=True):
    if hide_stand:
        root.hide_render = True
    aim.location = (0, 0, center_z) if not isinstance(center_z, tuple) else center_z
    d = max(0.9, size * 2.9)
    a, e = math.radians(az), math.radians(el)
    cam.location = (aim.location.x + d * math.sin(a) * math.cos(e), aim.location.y - d * math.cos(a) * math.cos(e), aim.location.z + d * math.sin(e))
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)

def dim(root):
    lamp = S.part(root, 'lamp'); L = lamp.data
    md = MODIFIERS[root.ps.modifier]
    if md['optic'] == 'AREA':
        area = L.size * (L.size_y if L.shape == 'RECTANGLE' else L.size * 0.785)
        L.energy = 6.0 * area / max(0.05, S.spread_gain(math.degrees(L.spread)) * 3.14)
    elif md['optic'] == 'POINT':
        L.energy = 60 * (md['w'] / 2) ** 2 * 40
    else:
        L.energy = 3

if not only or only == 'md_':
    for k, md in MODIFIERS.items():
        if one and one != 'md_' + k:
            continue
        S.clear(sc, ('LIGHT', 'CARD'))
        r = S.add_light(sc, 'AD600PRO', k, 'NONE', 0, 0.0, 1.5)
        r.location = (0, 0, 0)
        r.ps.aim = False; r.ps.tilt = 0; r.ps.pan = math.radians(180)   # 出光方向朝 -Y（朝相机）
        dim(r)
        size = max(md['w'], md.get('h', 0), md['depth'] + 0.25, 0.3)
        front = r.get('ps_front', 0.3)
        shoot('md_' + k, r, size, (0, -front * 0.5, 1.5))
if not only or only == 'fx_':
    for k, fx in FIXTURES.items():
        if one and one != 'fx_' + k:
            continue
        S.clear(sc, ('LIGHT', 'CARD'))
        r = S.add_light(sc, k, 'STD', 'NONE', 0, 0.0, 1.5)
        r.location = (0, 0, 0)
        r.ps.aim = False; r.ps.tilt = 0; r.ps.pan = math.radians(180)
        dim(r)
        shoot('fx_' + k, r, 0.42, (0, -0.05, 1.5), az=-50, el=14)
if not only or only == 'cd_':
    for k, cdd in CARDS.items():
        if one and one != 'cd_' + k:
            continue
        S.clear(sc, ('LIGHT', 'CARD'))
        r = S.add_card(sc, k, 0, 0.0)
        r.location = (0, 0, 0)
        r.ps.aim = False; r.ps.tilt = 0; r.ps.pan = math.radians(180)
        size = max(cdd['w'], cdd['h']) * 0.72 + 0.2
        shoot('cd_' + k, r, size, (0, 0, r.ps.height), az=-32, el=8, hide_stand=False)
print('DONE', len(os.listdir(out)))
