# 摆放 / 产品中心 / 自动走线 / 天花板隐藏 的自动检查（2026-12-06）
#   Blender -b --factory-startup -P 测试/placement_cables.py
import bpy, sys, os
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
bpy.ops.wm.read_factory_settings(use_empty=True)
import photo_studio
photo_studio.register()
from photo_studio import placement, cables, room
from mathutils import Vector, Matrix
sc = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.location = (0, -3, 1.2); cam.rotation_euler = (1.3, 0, 0); sc.camera = cam


def box(name, lo, hi, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = name
    o.scale = [(h - l) for l, h in zip(lo, hi)]; o.location = [(h + l) / 2 for l, h in zip(lo, hi)]
    bpy.context.view_layer.update()
    if parent:
        mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
    return o


def set_root(name, at):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e['整套'] = True
    e.location = at; bpy.context.view_layer.update(); return e


# 书桌 0.75 高，桌后沿 y=0.4；增高架 0.15 高，后沿 y=0.3，腿在 x=±0.5
desk = set_root('书桌', (0, 0, 0)); box('桌面', (-1, -0.4, 0.72), (1, 0.4, 0.75), desk)
riser = set_root('增高架', (0, 0, 0)); box('架面', (-0.6, 0.0, 0.88), (0.6, 0.3, 0.9), riser)
box('左腿', (-0.6, 0.0, 0.75), (-0.55, 0.3, 0.88), riser); box('右腿', (0.55, 0.0, 0.75), (0.6, 0.3, 0.88), riser)
# 产品：把手故意放在世界原点（模拟“中心点不在产品上”）
dev = set_root('声卡', (0, 0, 0)); box('声卡壳', (-0.3, 0.05, 0.75), (-0.12, 0.17, 0.80), dev)
mac = set_root('主机', (0, 0, 0)); box('主机壳', (0.1, 0.05, 0.75), (0.3, 0.25, 0.85), mac)
bpy.context.view_layer.update()

# 1. 产品中心
assert placement.center_root(dev)
c = dev.matrix_world.translation
assert (c - Vector((-0.21, 0.11, 0.775))).length < 1e-3, c
print('产品中心 OK', tuple(round(v, 3) for v in c))

# 2. 自动走线：声卡背面 → 主机背面；声卡 → 地面
pa = cables.make_port(sc, dev, Vector((-0.21, 0.171, 0.77)), Vector((0, 1, 0)), 'pa')
pb = cables.make_port(sc, mac, Vector((0.2, 0.251, 0.78)), Vector((0, 1, 0)), 'pb')
for nm, b in (('线1', 'pb'), ('线2', cables.FLOOR)):
    cu = bpy.data.curves.new(nm, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.002
    cab = bpy.data.objects.new(nm, cu); sc.collection.objects.link(cab)
    cab['ps_cable'] = True; cab['ps_a'] = 'pa'; cab['ps_b'] = b; cab['ps_r'] = 0.002
bpy.context.view_layer.update()
assert cables.reroute_for(sc, dev) == 2


def pts(n):
    o = bpy.data.objects[n]; return [o.matrix_world @ Vector(p.co[:3]) for p in o.data.splines[0].points]


p = pts('线1')
assert (p[0] - pa.matrix_world.translation).length < 1e-4 and (p[-1] - pb.matrix_world.translation).length < 1e-4
assert min(q.z for q in p) > 0.749, '线1 不能穿过桌面'
assert pts('线2')[-1].z < 0.01, '电源线要垂到地上'
# 声卡挪到增高架上面 → 线要从增高架后沿垂下来
M = dev.matrix_world.copy(); M.translation += Vector((0, 0, 0.14)); dev.matrix_world = M
bpy.context.view_layer.update(); print('before', placement.measure(sc, dev)); print('settle', placement.settle(sc, dev, force=True)); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); lo, hi = placement._box(placement._parts(dev)); print('box', lo, hi)
for x_ in (-0.25, -0.21):
    print('hit', sc.ray_cast(dg, Vector((x_, 0.11, hi.z + 0.001)), Vector((0, 0, -1)))[:2], sc.ray_cast(dg, Vector((x_, 0.11, hi.z + 0.001)), Vector((0, 0, -1)))[4])
_m = placement.measure(sc, dev); print('measure', _m); assert abs(_m[0]) < 1e-3, '声卡应落在增高架上'
cables.reroute_for(sc, dev)
p = pts('线1')
assert p[0].z > 0.88 and p[-1].z < 0.8
assert any(q.y > 0.3 for q in p), '应从增高架后沿垂下'
assert min(q.z for q in p) > 0.749
print('自动走线 OK', len(p), '个控制点')

# 3. 房间重建后天花板仍隐藏
sc.ps.room_on = True
room.build_room(sc)
ce = [o for o in sc.objects if o.get('ps_part') == 'ceiling']
assert ce and all(not o.visible_camera and o.hide_select and o.display_type == 'WIRE' for o in ce), '天花板必须隐藏'
sc.ps.room_wall_n = 6.0
ce = [o for o in sc.objects if o.get('ps_part') == 'ceiling']
assert all(not o.visible_camera for o in ce), '挪墙重建后天花板也必须隐藏'
print('天花板隐藏 OK')

# 4. 父整套（书桌）挪把手时，挂在下面的子整套（桌上的充电座）不能被带走（2026-12-07：Belkin 被顶到半空 16 cm）
dk = set_root('测试书桌', (3, 0, 0.3))
box('测试书桌_桌面', (2.0, -0.4, 0.70), (4.0, 0.4, 0.745), dk)
ch = set_root('测试充电座', (2.5, 0.0, 0.8))
mw = ch.matrix_world.copy(); ch.parent = dk; ch.matrix_world = mw
cp = box('测试充电座_底', (2.45, -0.05, 0.745), (2.55, 0.05, 0.85), ch)
bpy.context.view_layer.update()
before = cp.matrix_world.translation.copy()
dk['ps_centered'] = False; ch['ps_centered'] = False
placement.center_all(sc); bpy.context.view_layer.update()
assert (cp.matrix_world.translation - before).length < 1e-5, '子整套被父整套带走了'
c_ = (placement.robust_box(dk)[0] + placement.robust_box(dk)[1]) / 2
assert abs(c_.x - 3.0) < 0.01, '书桌把手应在书桌自己的中心，不算桌上的东西'
print('嵌套整套 OK')

# 5. 地插：插线板的电源线要真的插进地插（线头到插头尾部）
desk2 = set_root('测试书桌2', (6, 0, 0.3))
box('测试书桌2_桌面', (5.0, -0.4, 0.70), (7.0, 0.4, 0.745), desk2)
box('测试墙', (4.5, 0.9, 0), (7.5, 1.0, 2.5))
bpy.context.view_layer.update()
strip = cables.install_strip(sc, desk2, n=4, side=1.0)
bpy.context.view_layer.update()
fo = bpy.data.objects.get('地插_插头尾部'); cb = bpy.data.objects.get('线_插线板电源')
assert fo and fo.get('ps_floor_outlet') and cb, '应建好地插和电源线'
p = pts('线_插线板电源')
assert (p[-1] - fo.matrix_world.translation).length < 1e-4, '线头要插到地插插头尾部'
assert min(q.z for q in p) > -1e-4, '线不能穿到地面下面'
assert bpy.data.objects.get('墙插座') is None, '不再用墙插座'
print('地插 OK')
print('ALL OK placement_cables')
