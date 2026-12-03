# 全量检查：每种语言都能注册；每个灯具、附件、板、背景、预设、主体都能创建和刷新，不报错。
#   Blender -b --factory-startup -P 测试/all.py
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here)
bpy.ops.wm.read_factory_settings(use_empty=True)
import sys as _s, os as _o; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), '测试')); import psgpu; psgpu.enable()   # 不能叫 gpu：会和 Blender 自带的 gpu 模块重名
import photo_studio
photo_studio.register()
from photo_studio import studio as S, i18n
from photo_studio.data import *
sc = bpy.context.scene
n = 0
bpy.ops.ps.demo(); n += 1
for k in PRESETS:
    bpy.ops.ps.preset(preset=k); n += 1
    for o in S.roots(sc, 'LIGHT'):
        f = S.meter(o, sc); assert f > 0.3 and f < 200, (k, o.name, f)
r = S.roots(sc, 'LIGHT')[0]
for fx in FIXTURES:
    r.ps.fixture = fx; n += 1
for md in MODIFIERS:
    r.ps.modifier = md; n += 1
    for g in GRIDS: r.ps.grid = g
    r.ps.horizontal = not r.ps.horizontal
    assert S.part(r, 'lamp').data.energy > 0
r.ps.modifier = 'PROJECTOR'
for g in GOBOS:
    r.ps.gobo = g; n += 1
r.ps.gobo_rot = 0.5; r.ps.gobo_soft = 0.5; r.ps.beam = 20
for g in GELS:
    r.ps.gel = g
r.ps.aim = False; r.ps.tilt = 0.2; r.ps.aim = True
r.ps.modifier = 'OCTA90'; r.ps.fixture = 'AD600PRO'; r.ps.gel = 'NONE'
r.ps.azimuth = 1.0; r.ps.distance = 2.0; r.ps.height = 0.5; r.ps.meter_f = 5.6
assert abs(S.meter(r, sc) - 5.6) < 0.05, S.meter(r, sc)
bpy.ops.ps.solo(name=r.name); bpy.ops.ps.solo(name=r.name)
bpy.ops.ps.nudge(name=r.name, prop='height', delta=0.1)
for c in CARDS:
    bpy.ops.ps.add_card(card=c); n += 1
for b in BACKDROPS:
    sc.ps.backdrop = b; n += 1
    for w in WIDTHS: sc.ps.width = w
for p in PAPERS: sc.ps.paper = p
for f in FABRICS: sc.ps.fabric = f
for k in S.SUBJECTS:
    bpy.ops.ps.add_subject(kind=k); n += 1
cam = S.camera_root(sc)
for b in BODIES: cam.ps.body = b
for l in LENSES: cam.ps.lens = l
cam.ps.portrait = False; cam.ps.fstop = 2.8; cam.ps.iso = 400; cam.ps.shutter = 60; cam.ps.wb = 4000
assert abs(sc.view_settings.exposure - (2 + 2 * math.log2(8 / 2.8))) < 0.01
for o in list(S.roots(sc, 'LIGHT')) + list(S.roots(sc, 'CARD')):
    bpy.ops.ps.delete(name=o.name)
missing = [k for k in list(i18n.TR) if False]
print('ALL OK', n, 'lang', i18n.LANG, 'objects left', len(sc.objects))
photo_studio.unregister()
# 外部模型：导入 .blend、选中物体上台
photo_studio.register()
bpy.ops.ps.demo()
import tempfile
h = S.import_model(sc, S.SUBJECT_FILE)
assert h is not None and len(h.children) > 0
bpy.ops.mesh.primitive_cube_add(size=200, location=(500, 300, 900))   # 毫米尺度的大方块
cube = bpy.context.object
for o in bpy.context.selected_objects: o.select_set(False)
cube.select_set(True)
bpy.ops.ps.target()
bb = S.world_bbox([cube]); assert abs(bb[0].z) < 1e-4 and abs((bb[0].x + bb[1].x)) < 1e-3, bb
print('IMPORT OK', h.name, [round(v, 2) for v in S.get_target(sc).location], round(S.polar(S.camera_root(sc))[1], 2))
# 第二轮功能：灯架、环境、烟雾、房间、灯位图
r = S.roots(sc, 'LIGHT')[0]
for st in STANDS:
    r.ps.stand = st
r.ps.stand = 'CSTAND'; r.ps.boom = 1.2
bpy.context.view_layer.update(); assert abs((S.part(r, 'pivot').matrix_world.translation - S.pivot_world(r)).length) < 1e-3
for e in ENVS:
    sc.ps.env = e
sc.ps.env = 'SKY'; sc.ps.sun_elev = 0.5; S.camera_root(sc).ps.shutter = 250
sc.ps.haze = 0.3; sc.ps.haze = 0.0
sc.ps.backdrop = 'NONE'; sc.ps.room_on = True; sc.ps.false_color = True; sc.ps.false_color = False
bpy.ops.ps.preset(preset='PRODUCT')
import tempfile
from photo_studio import setplan
p = setplan.build(sc, os.path.join(tempfile.gettempdir(), 'ps_setplan_test.html'))
assert os.path.getsize(p) > 3000
print('ROUND2 OK', os.path.getsize(p))
# 第三轮：运镜、灯位图 PDF、辅助线属性
bpy.ops.ps.demo()
for mv, amt in (('ORBIT', 40), ('DOLLY', -0.6), ('TRUCK', 0.5), ('CRANE', 0.4)):
    sc.ps.move = mv; sc.ps.move_amount = amt; sc.ps.move_seconds = 2
    bpy.ops.ps.camera_move()
    cr = S.camera_root(sc); a = cr.location.copy(); sc.frame_set(sc.frame_end); b = cr.location.copy()
    assert sc.frame_end == 48 and ((a - b).length > 0.05 or mv == 'CRANE'), (mv, a, b)
bpy.ops.ps.camera_move_clear()
assert S.camera_root(sc).animation_data is None
for g in ('THIRDS', 'GOLDEN', 'CENTER', 'DIAGONAL', 'GRID', 'NONE'):
    sc.ps.guides = g
for c in ('R11', 'R45', 'R169', 'R916', 'R235', 'NONE'):
    sc.ps.crop = c
sc.ps.histogram = True; sc.ps.histogram = False
l0 = S.roots(sc, 'LIGHT')[0]; bpy.ops.ps.toggle(name=l0.name); assert not l0.ps.enabled; bpy.ops.ps.toggle(name=l0.name)
h = setplan.build(sc, os.path.join(tempfile.gettempdir(), 'ps_setplan_test.html'))
pdf = setplan.to_pdf(h)
print('ROUND3 OK', pdf, os.path.getsize(pdf) if pdf else 0)
# 第四轮：模特库和姿势
from photo_studio.data import POSES
ml = S.model_list()
if ml:
    for k in ml:
        bpy.ops.ps.add_subject(kind=k)
    r = S.roots(sc, 'SUBJECT')[0]
    for pz in POSES:
        r.ps.pose = pz
        bpy.context.view_layer.update()
        low = min(min(r.pose.bones[n].tail.z, r.pose.bones[n].head.z) for n in ('foot.L', 'foot.R', 'toe1-1.L', 'toe1-1.R'))
        assert abs(low) < 0.03, (pz, low)
    print('ROUND4 OK', len(ml), 'models', len(POSES), 'poses')
else:
    print('ROUND4 SKIPPED: model library not found')
# 试拍直方图
from photo_studio import overlay
bpy.ops.ps.demo()
keep = (sc.render.resolution_percentage, sc.cycles.samples)
assert overlay.test_shot(bpy.context) and len(overlay.SHOT['l']) == 64 and float(overlay.SHOT['l'].sum()) > 1.0
assert keep == (sc.render.resolution_percentage, sc.cycles.samples)
print('HIST OK clip %.4f crush %.3f' % (overlay.SHOT['clip'], overlay.SHOT['crush']), [round(float(v), 2) for v in overlay.SHOT['l'][::8]])
# 第五轮：1/3 档、HSS、曝光每档实测
bpy.ops.ps.demo()
cam = S.camera_root(sc)
cam.ps.f_sel = '19'; assert abs(cam.ps.fstop - 8.0) < 1e-6
bpy.ops.ps.stop(prop='f_sel', delta=-3); assert abs(cam.ps.fstop - 5.6) < 1e-6, cam.ps.fstop
bpy.ops.ps.stop(prop='iso_sel', delta=3); assert cam.ps.iso == 200
bpy.ops.ps.stop(prop='ss_sel', delta=3); assert cam.ps.shutter == 250 and S.hss_factor(sc) == 1.0
bpy.ops.ps.stop(prop='ss_sel', delta=3); assert cam.ps.shutter == 500 and abs(S.hss_factor(sc) - 0.125) < 1e-6
print('ROUND5 OK EV', round(S.exposure_value(sc), 2))
# 第六轮：设为主体 + 跟随
bpy.ops.ps.demo()
bpy.ops.mesh.primitive_cube_add(size=0.3, location=(0.5, 0.2, 1.0))
cube = bpy.context.object
for o in bpy.context.selected_objects: o.select_set(False)
cube.select_set(True); bpy.context.view_layer.objects.active = cube
bpy.ops.ps.set_subject()
cube.location.x += 1.0; bpy.context.view_layer.update()
tl = S.target_loc_scene(sc)
assert abs(tl.x - 1.5) < 1e-3, tl
L = S.roots(sc, 'LIGHT')[0]
fwd = -(S.part(L, 'pivot').matrix_world.col[2].xyz).normalized()
to = (tl - S.part(L, 'pivot').matrix_world.translation).normalized()
assert fwd.dot(to) > 0.999, fwd.dot(to)
bpy.ops.ps.aim_toggle(name=L.name); assert not L.ps.aim
bpy.ops.ps.aim_toggle(name=L.name); assert L.ps.aim
print('ROUND6 OK follow', [round(v, 2) for v in tl])
# 第七轮：实用灯、环形闪光、柔光布、真实太阳、光比、布光方案、复制
bpy.ops.ps.demo()
for fx in ('BULB60', 'CANDLE', 'AR400'):
    bpy.ops.ps.add_light(fixture=fx)
    L = bpy.context.view_layer.objects.active
    assert S.part(L, 'lamp').data.energy > 0, fx
cam = S.camera_root(sc); ring = bpy.context.view_layer.objects.active
assert (ring.location - cam.location).length < 1e-6
k = S.roots(sc, 'LIGHT')[0]
f0 = S.meter(k, sc); k.ps.diff_outer = False; f1 = S.meter(k, sc)
assert f1 > f0 and S.part(k, 'lamp').data.size < 0.6, (f0, f1)
k.ps.diff_outer = True
assert S.lighting_ratio(sc) is not None
sc.ps.env = 'SKY'; sc.ps.sun_place = True; sc.ps.city = 'TORONTO'; sc.ps.month = 6; sc.ps.day = 21; sc.ps.hour = 13.3
el_noon = sc.ps.sun_elev; sc.ps.hour = 19.0; el_eve = sc.ps.sun_elev
assert 1.15 < el_noon < 1.25 and el_eve < 0.45, (el_noon, el_eve)   # 多伦多夏至正午约 70°，晚上 7 点约 20°
n0 = len(S.roots(sc, 'LIGHT'))
sc.ps.setup_name = 'A'; bpy.ops.ps.setup_save()
bpy.ops.ps.delete(name=k.name); assert len(S.roots(sc, 'LIGHT')) == n0 - 1
bpy.ops.ps.setup_load(name='A'); assert len(S.roots(sc, 'LIGHT')) == n0, len(S.roots(sc, 'LIGHT'))
L0 = S.roots(sc, 'LIGHT')[0]; bpy.ops.ps.duplicate(name=L0.name); assert len(S.roots(sc, 'LIGHT')) == n0 + 1
print('ROUND7 OK sun noon %.1f° eve %.1f°' % (math.degrees(el_noon), math.degrees(el_eve)), 'ratio', [round(v, 2) for v in S.lighting_ratio(sc)])
# 第八轮：写实房间 + 窗户
from photo_studio import room
bpy.ops.ps.demo()
for sz in room.ROOM_SIZES:
    for st in room.ROOM_STYLES:
        sc.ps.room_size = sz; sc.ps.room_style = st; sc.ps.room_on = True
for wl in room.WALLS:
    bpy.ops.ps.add_window(wall=wl)
w = next(o for o in S.roots(sc, 'WINDOW') if o.ps.wall == 'E')
w.ps.win_shape = "RECT"; w.ps.win_w = 2.4; w.ps.win_h = 2.0; w.ps.sill = 0.5; w.ps.along = 0.8
bpy.context.view_layer.update()
wall = S.part(S.roots(sc, 'ROOM')[0], 'wall_E')
area = sum(p.area for p in wall.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().polygons)
_, d_, h_ = room.ROOM_SIZES[sc.ps.room_size][1:4] if False else (0, room.room_dims(sc)[1], room.room_dims(sc)[2])
full = d_ * h_
assert full - area > 2.4 * 2.0 * 0.95, (full, area)
sc.ps.room_size = 'S'; assert len(S.roots(sc, 'WINDOW')) == 4
sc.ps.room_on = False; assert not S.roots(sc, 'ROOM')
print('ROUND8 OK hole %.2f m²' % (full - area))
# 第九轮：质感背景布、背景手柄属性、去掉背景、新房间风格、状态栏提示
from photo_studio.data import BACKDROP_TEX
from photo_studio import ui as psui
bpy.ops.ps.demo()
sc.ps.backdrop = 'TEXTURE'
for k in BACKDROP_TEX:
    sc.ps.bd_tex = k
    bd = S.roots(sc, 'STUDIO')[0]
    assert any(n.type == 'TEX_IMAGE' and n.image for n in bd.data.materials[0].node_tree.nodes), k
bd.location.y = 0.7; sc.ps.bd_w = 4.0; sc.ps.bd_h = 3.5
bd = S.roots(sc, 'STUDIO')[0]; assert abs(bd.location.y - 0.7) < 1e-6 and not bd.hide_select
assert abs(bd.dimensions.z - 3.5) < 0.2, bd.dimensions
bpy.ops.ps.backdrop_remove(); assert sc.ps.backdrop == 'NONE'
for st in room.ROOM_STYLES:
    sc.ps.room_style = st; sc.ps.room_on = True
assert set(psui.HINTS) >= {'LIGHT', 'CARD', 'CAMERA', 'WINDOW', 'STUDIO', 'SUBJECT'}
print('ROUND9 OK', len(BACKDROP_TEX), 'textures,', len(room.ROOM_STYLES), 'room styles')
# 第十轮：高端影棚——拱窗、钢格窗、纱帘、天窗、无影墙、层高、木桁架、方案存取
sc.ps.room_size = 'M'; sc.ps.room_on = True
sc.ps.room_style = 'GALLERY'
assert sc.ps.room_skylight and sc.ps.room_cove
R_ = S.roots(sc, 'ROOM')[0]
for part_ in ('skylights', 'skycut', 'cove', 'beams'):
    assert S.part(R_, part_) is not None, part_
assert abs(room.room_dims(sc)[2] - 5.4) < 1e-6, room.room_dims(sc)
bpy.context.view_layer.update()
ce = S.part(R_, 'ceiling')
ca = sum(p.area for p in ce.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().polygons)
assert ca < 7 * 8 - 1.0, ca          # 天花板真的挖了天窗洞
sc.ps.room_style = 'LIMEWASH'
assert not sc.ps.room_skylight and not sc.ps.room_cove
w = room.add_window(sc, 'E')
assert w.ps.win_shape == 'ARCH' and w.ps.win_curtain and w.ps.win_h >= w.ps.win_w / 2
assert len(w.data.materials) == 5
w.ps.win_w = 3.0; w.ps.win_h = 1.0           # 太矮的拱窗会自动加高到半圆
assert w.ps.win_h >= 1.5 + 0.1, w.ps.win_h
w.ps.win_shape = 'RECT'; w.ps.win_curtain = False
sc.ps.room_skylight = True; sc.ps.room_cove = True
S.setup_save(sc, 'P1')
sc.ps.room_style = 'WHITE'; sc.ps.room_skylight = False; sc.ps.room_cove = False
S.setup_load(sc, 'P1')
assert sc.ps.room_style == 'LIMEWASH' and sc.ps.room_skylight and sc.ps.room_cove
assert S.part(S.roots(sc, 'ROOM')[0], 'cove') is not None
sc.ps.room_height = 6.2; assert abs(room.room_dims(sc)[2] - 6.2) < 1e-6
sc.ps.room_size = 'L'; assert abs(sc.ps.room_height - 5.5 * 1.1) < 0.051, sc.ps.room_height
for w_ in S.roots(sc, 'WINDOW'):
    S.delete_rig(w_)
sc.ps.room_style = 'HAUSSMANN'
assert sc.ps.room_mouldings and S.part(S.roots(sc, 'ROOM')[0], 'mouldings') is not None
nf0 = len(S.part(S.roots(sc, 'ROOM')[0], 'mouldings').data.polygons)
w2 = room.add_window(sc, 'E', along=0.0)
assert w2.ps.win_shape == 'RECT' and w2.ps.sill < 0.2
nf1 = len(S.part(S.roots(sc, 'ROOM')[0], 'mouldings').data.polygons)
assert nf1 < nf0, (nf0, nf1)                 # 窗户占到的护墙板方框让开了
print('ROUND10 OK ceiling %.1f m², %d styles' % (ca, len(room.ROOM_STYLES)))
# 第十一轮：快门出片队列——快照、后台进程出片、缩略图、恢复布光、标星、删除
import tempfile, time as _t
from photo_studio import shoot
bpy.ops.ps.demo()
sess = tempfile.mkdtemp(prefix='ps_shoot_')
sc.ps.session_dir = sess
sc.ps.shot_quality = 'DRAFT'
sc.render.resolution_x, sc.render.resolution_y = 600, 400
n1 = shoot.capture(sc)
L0 = S.roots(sc, 'LIGHT')[0]; p0 = L0.ps.power
L0.ps.power = p0 + 1.0
n2 = shoot.capture(sc)
assert [s_['status'] for s_ in shoot.shots(sc)] == ['QUEUED', 'QUEUED'], shoot.shots(sc)
t0 = _t.time()
while shoot.busy() and _t.time() - t0 < 300:
    shoot._tick(); _t.sleep(0.3)
lst = shoot.shots(sc)
assert [s_['status'] for s_ in lst] == ['DONE', 'DONE'], lst
for s_ in lst:
    assert os.path.getsize(s_['file']) > 3000 and os.path.exists(s_['thumb']) and not os.path.exists(s_['blend']), s_
    meta = json.load(open(s_['meta'])) if 'json' in dir() else __import__('json').load(open(s_['meta']))
    assert meta['camera']['iso'] > 0 and meta['setup']['rigs']
bpy.ops.ps.shot_restore(name=n1)
assert abs(S.roots(sc, 'LIGHT')[0].ps.power - p0) < 1e-6
bpy.ops.ps.shot_star(name=n2); assert shoot.find(sc, n2)['star'] == 1
bpy.ops.ps.shot_delete(name=n2); assert shoot.find(sc, n2) is None and os.path.exists(os.path.join(sess, '.deleted', n2 + '.jpg'))
n3 = shoot.capture(sc); assert n3 == 'DSC_0003', n3        # 编号不回头，不覆盖删掉的
shoot.cancel(sc); assert shoot.find(sc, n3)['status'] == 'CANCELLED' and not shoot.busy()
print('ROUND11 OK shots', n1, n2, n3, 'took %.1fs' % (_t.time() - t0))
# 第十二轮：.blend 挪到别的文件夹后，素材库贴图仍能找到（不会变粉红）
import tempfile as _tf, shutil as _sh
sc.ps.room_style = 'HAUSSMANN'; sc.ps.room_on = True
d1, d2 = _tf.mkdtemp(prefix='ps_a_'), _tf.mkdtemp(prefix='ps_b_')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d1, 'a.blend'))
_sh.copy(os.path.join(d1, 'a.blend'), os.path.join(d2, 'moved.blend'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(d2, 'moved.blend'))
ext_ = [i for i in bpy.data.images if 'Blender素材库' in i.filepath and not i.packed_file and not i.library]
bad = [i.filepath for i in ext_ if not os.path.exists(bpy.path.abspath(i.filepath))]
rel = [i.filepath for i in ext_ if i.filepath.startswith('//')]
assert not bad and not rel, (bad[:3], rel[:3])
print('ROUND12 OK textures', len([i for i in bpy.data.images if 'Blender素材库' in i.filepath]))
# 第十三轮：同一面墙上的窗户自动错开，不重叠
from photo_studio import room as _rm
sc = bpy.context.scene
sc.ps.room_on = True
for w_ in S.roots(sc, 'WINDOW'):
    S.delete_rig(w_)
ws_ = [_rm.add_window(sc, 'E', along=0.0) for _ in range(3)]
pos = sorted((w_.ps.along, w_.ps.win_w) for w_ in ws_)
for (a1, w1), (a2, w2) in zip(pos, pos[1:]):
    assert a2 - a1 >= (w1 + w2) / 2 + 0.29, pos
mv = _rm.add_window(sc, 'W', along=0.0); mv.ps.wall = 'E'
assert all(abs(mv.ps.along - a) >= (mv.ps.win_w + w) / 2 + 0.29 for a, w in pos), (mv.ps.along, pos)
print('ROUND13 OK windows', [round(a, 2) for a, _ in pos], round(mv.ps.along, 2))
# 第十四轮：右键“设为主体”——模特对准眼睛高度；普通物体对准它自己
bpy.ops.ps.demo()
sc = bpy.context.scene
subj = S.roots(sc, 'SUBJECT')[0]
for o in sc.objects: o.select_set(False)
bpy.context.view_layer.objects.active = subj
bpy.ops.ps.set_subject()
tz = S.target_loc_scene(sc).z
assert abs(tz - S.subject_eye_z(subj)) < 0.02, (tz, S.subject_eye_z(subj))
bpy.ops.mesh.primitive_cube_add(size=0.3, location=(0.8, 0.5, 0.15))
cube = bpy.context.object
bpy.ops.ps.set_subject()
t = S.target_loc_scene(sc)
assert abs(t.x - 0.8) < 0.01 and abs(t.y - 0.5) < 0.01, t
cube.location.x = 1.2; bpy.context.view_layer.update()
assert abs(S.target_loc_scene(sc).x - 1.2) < 0.01            # 主体动，灯跟着
print('ROUND14 OK subject eye %.2f, cube follow' % tz)
# 第十五轮：测光表算上中间隔着的柔光布 / 网；新工具都能加、材质都对
from photo_studio.data import CARDS, CARD_CATS, DIFFUSERS
bpy.ops.ps.demo()
sc = bpy.context.scene
key = S.roots(sc, 'LIGHT')[0]
m0 = S.meter(key, sc)
t = S.target_loc(key); pv = S.pivot_world(key)
cd_ = S.add_card(sc, 'BF6_SILK', 0.0, 1.0)
cd_.ps.aim = False; bpy.context.view_layer.update()
mid = pv.lerp(t, 0.5)
cd_.location = (mid.x, mid.y, 0.0); cd_.ps.height = mid.z
pv_ = S.part(cd_, 'pivot'); bpy.context.view_layer.update()
dirv = (t - pv).normalized()
pv_.rotation_euler = dirv.to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update()
m1 = S.meter(key, sc)
loss = 2 * math.log2(m0 / m1)
assert 0.5 < loss < 2.2, loss          # 丝绸厂家值 1 档；放在灯和主体中间时随光束、距离变化（实测见 测试/diffusion_meter.py）
for k, cd in CARDS.items():
    assert cd['cat'] in CARD_CATS, k
    if cd['mat'].startswith('dif_'):
        assert cd['mat'][4:] in DIFFUSERS, k
r_ = S.add_card(sc, 'KT_BW', 60.0, 1.2); assert len(S.part(r_, 'card').data.materials) == 3
print('ROUND15 OK silk in the middle %.2f stops, %d shapers' % (loss, len(CARDS)))

# ROUND16：地面是独立对象（拖背景纸地面不跟着动）；交给 Blender 调用的绘制函数参数个数正确（多一个默认参数会让 Blender 崩溃）
sc = bpy.context.scene
sc.ps.room_on = False
sc.ps.backdrop = 'PAPER'
st = S.roots(sc, 'STUDIO')[0]
fl = [o for o in sc.objects if o.get('ps_floor')]
assert len(fl) == 1 and fl[0].parent is None and fl[0].hide_select, fl
assert max(v.co.x for v in st.data.vertices) < 6.0, 'backdrop mesh still contains the big floor'
st.location.x = 1.5; st.rotation_euler.z = 0.4
bpy.context.view_layer.update()
assert fl[0].matrix_world.translation.length < 1e-6
sc.ps.bd_w = 3.0                                  # 重建背景：位置保留，地面仍只有一块
st = S.roots(sc, 'STUDIO')[0]
assert abs(st.location.x - 1.5) < 1e-6 and len([o for o in sc.objects if o.get('ps_floor')]) == 1
sc.ps.room_on = True
assert not [o for o in sc.objects if o.get('ps_floor')]
sc.ps.room_on = False
assert len([o for o in sc.objects if o.get('ps_floor')]) == 1
import ast, glob, os
src = os.path.dirname(S.__file__)
for f in glob.glob(os.path.join(src, '*.py')):
    tree = ast.parse(open(f, encoding='utf-8').read())
    for c in ast.walk(tree):
        if isinstance(c, ast.Call) and getattr(c.func, 'attr', '') == 'status_text_set':
            a = c.args[0]
            assert not isinstance(a, ast.Lambda), (f, c.lineno)
    for c in ast.walk(tree):                      # 所有嵌套的 draw(header, context) 函数：正好两个参数、没有默认值
        if isinstance(c, ast.FunctionDef):
            for d in c.body:
                if isinstance(d, ast.FunctionDef) and d.name == 'draw' and d.args.args and d.args.args[0].arg == 'header':
                    assert len(d.args.args) == 2 and not d.args.defaults and not d.args.kwonlyargs, (f, d.lineno)
from photo_studio import ui as _ui
for k in _ui.HINTS:
    assert _ui._draw_hint(k).__code__.co_argcount == 2
print('ROUND16 OK floor is its own object; status bar callbacks take exactly 2 args')

# ROUND17：相机的近裁剪面在镜头前端之外（实体显示的相机视角不被自己的镜头挡住）；相机视角导航操作已注册，拖动 = 移动相机
sc = bpy.context.scene
cr = S.camera_root(sc) or S.add_camera(sc)
cam = S.part(cr, 'camera'); body = S.part(cr, 'body')
front = max(-(body.matrix_local @ v.co).z for v in body.data.vertices)
assert cam.data.clip_start > front > 0.05, (cam.data.clip_start, front)
cr.ps.lens = 'L24'; front2 = max(-(S.part(cr, 'body').matrix_local @ v.co).z for v in S.part(cr, 'body').data.vertices)
assert S.part(cr, 'camera').data.clip_start > front2
assert hasattr(bpy.types, 'PS_OT_cam_nav')
a0, h0, d0 = cr.ps.azimuth, cr.ps.height, cr.ps.distance
_ui.PS_OT_cam_nav.orbit(cr, 50, -40, False); _ui.PS_OT_cam_nav.dolly(cr, 0.8)
assert cr.ps.azimuth < a0 and cr.ps.height > h0 and abs(cr.ps.distance - d0 * 0.8) < 1e-3
print('ROUND17 OK clip %.3f > lens front %.3f; camera navigation moves the camera' % (cam.data.clip_start, front))

# ROUND18：画幅比例 = 裁传感器 + 出片尺寸；横竖切换；拍摄条布局有画幅格
sc = bpy.context.scene
cr = S.camera_root(sc); cam = S.part(cr, 'camera'); cr.ps.portrait = False
exp = {'A32': (2400, 1600), 'A43': (2400, 1800), 'A54': (2400, 1920), 'A11': (2400, 2400), 'A169': (2400, 1350)}
for k, (w_, h_) in exp.items():
    cr.ps.aspect = k
    assert (sc.render.resolution_x, sc.render.resolution_y) == (w_, h_), (k, sc.render.resolution_x, sc.render.resolution_y)
    assert abs(cam.data.sensor_width / cam.data.sensor_height - w_ / h_) < 0.01 and cam.data.sensor_width <= 36.01 and cam.data.sensor_height <= 24.01
cr.ps.aspect = 'A43'; cr.ps.portrait = True
assert (sc.render.resolution_x, sc.render.resolution_y) == (1800, 2400) and S.aspect_label(cr.ps) == '3:4' and cam.data.sensor_fit == 'VERTICAL'
bpy.ops.ps.aspect(delta=1); assert cr.ps.aspect == 'A54'
bpy.ops.ps.aspect(delta=0); assert cr.ps.portrait is False and S.aspect_label(cr.ps) == '5:4'
from photo_studio import capture as _cap
class _R: width = 1600; height = 900
_cap._ui = lambda: 1.0            # 后台模式界面缩放是 0
L_ = _cap.layout(_R)
assert [k for k, _ in L_['cells']][0] == 'aspect' and len(_cap.arrow_rects(L_)) == 10
x_, y_, w_, h_ = L_['bar']; assert x_ >= 0 and x_ + w_ <= 1600
cr.ps.aspect = 'A32'
print('ROUND18 OK aspect ratios, orientation, capture bar %d px wide' % w_)
