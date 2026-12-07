# 摆放（2026-12-06 用户要求，做进 Catchlight，装了插件的人都能用）：
#   1. 点到一个产品的任何零件 → 选中整套（最近的 ["整套"] 祖先；没有标记就选最顶层的父级）。面板里可关掉。
#   2. 选中整套时视图里直接出现 Blender 自带的移动箭头 + 旋转圈（不用按 G / R 快捷键）；选中灯、相机等摄影棚器材时
#      还是只用它们自己的手柄（自带手柄会关掉，免得两套手柄叠在一起）。
#   3. 拖动时算它和下面那个面的关系：悬空 → 提示“悬空 N mm”；往下压进桌面 → 提示“穿模”；
#      松手后：穿进去一点 → 自动放回表面；压下去超过自身一半高度 → 落到下面最近的一个面（比如从桌面掉到地上）；
#      悬空 4 mm 以内 → 吸附下去；更高的悬空保留（可能就是要悬空），面板 / 提示里可一键“落下”。
#   4. 可调结构：零件组的空物体带 ["ps_adj"] = 'lift'（沿本地 Z 升降，米）或 'tilt'（绕本地 X 俯仰，度），
#      ["ps_min"] / ["ps_max"] 范围、["ps_handle"] 手柄位置（本地坐标）、["ps_sign"] 方向；选中整套时出现紫色手柄，
#      拖手柄就升降 / 俯仰（例：Studio Display XDR 的升降 + 俯仰支架）。
import math
import time

import blf
import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Matrix, Vector

from . import cables
from . import studio as S
from .i18n import T

_owner = object()
_busy = [False]
_state = {'name': '', 'mat': None, 'gap': None, 'h': 0.0, 'moved': 0.0, 'note': ''}
_handle = [None]
TRANSFORM_OPS = ('TRANSFORM_OT_translate', 'TRANSFORM_OT_rotate', 'TRANSFORM_OT_transform', 'TRANSFORM_OT_resize',
                 'GIZMOGROUP_OT_gizmo_tweak', 'VIEW3D_OT_transform_gizmo', 'TRANSFORM_OT_trackball')


def _on(sc, key):
    try:
        return getattr(sc.ps, key)
    except Exception:
        return True


# ───────────── 1. 整套 ─────────────
def set_root(ob):
    """这个零件属于哪一整套。摄影棚自己的器材 / 房间 / 窗户返回 None（它们有自己的选择规则）。"""
    if ob is None or S.find_root(ob) is not None:
        return None
    o, top = ob, ob
    while o is not None:
        if o.get('整套') or o.get('ps_set'):
            return o
        top = o
        o = o.parent
    return top


# ───────────── 1b. 产品中心（2026-12-06 用户：选中一个产品，手柄中心为什么不在产品中心？以后默认不要出现）─────────────
def robust_box(r):
    """整套零件的包围盒；去掉尺寸离谱的零件（模型里常有一块巨大的隐形底板 / 阴影片）"""
    # 只量这一套自己的零件：挂在它下面的别的整套（桌上的充电座、台灯……）不算（2026-12-07：书桌把手被算到充电座中心）
    parts = [o for o in _parts(r) if set_root(o) is r] or _parts(r)
    if not parts:
        return None
    sizes = sorted(max(o.dimensions) for o in parts)
    med = sizes[len(sizes) // 2]
    keep = [o for o in parts if not (max(o.dimensions) > 0.5 and max(o.dimensions) > 4 * med)] or parts
    return _box(keep)


def center_root(r):
    """把整套的把手（空物体）挪到产品包围盒中心，零件在世界里不动。可调结构的 ps_rest 跟着改。"""
    if r is None or r.type != 'EMPTY':
        return False
    b = robust_box(r)
    if b is None:
        return False
    c = (b[0] + b[1]) / 2
    if (r.matrix_world.translation - c).length < 0.003:
        r['ps_centered'] = True
        return False
    kids = list(r.children)
    keep = {k.name: (k.matrix_world.copy(), k.location.copy()) for k in kids}
    M = r.matrix_world.copy(); M.translation = c
    r.matrix_world = M
    bpy.context.view_layer.update()
    for k in kids:
        mw, old = keep[k.name]
        # 子物体：直接按父级的新矩阵换算 basis，不依赖 matrix_world 的延迟更新（2026-12-07：桌上的充电座被带着飞到半空）
        k.matrix_basis = (M @ k.matrix_parent_inverse).inverted() @ mw
        rest = k.get('ps_rest')
        if rest is not None and len(rest) >= 3:
            d = k.location - old
            k['ps_rest'] = [rest[0] + d.x, rest[1] + d.y, rest[2] + d.z] + list(rest[3:])
    r['ps_centered'] = True
    return True


def fix_parent_inverse(r):
    """父级带缩放（犀牛导入的毫米单位空物体 = 0.001）时，面板里的位置会显示成几十万 mm、缩放 1000。
    把父级的变换吸收进 matrix_parent_inverse：面板显示真实数值、缩放 1，东西不动，仍然跟着父级走。"""
    p = r.parent
    if p is None:
        return False
    sc = r.matrix_basis.to_scale()
    if all(abs(v - 1.0) < 1e-3 for v in sc):
        return False
    mw = r.matrix_world.copy()
    r.matrix_parent_inverse = p.matrix_world.inverted()
    r.matrix_world = mw
    return True


def center_parts(r):
    """零件自己的原点也放到零件中心（点到单个零件时手柄也在它身上）；共用网格、带子物体的零件不动。"""
    n = 0
    for o in r.children_recursive:
        if o.type != 'MESH' or o.children or o.data.users > 1 or not o.data.vertices:
            continue
        bb = [Vector(v) for v in o.bound_box]
        lc = sum(bb, Vector()) / 8
        if lc.length < 0.005:
            continue
        o.data.transform(Matrix.Translation(-lc))
        o.matrix_basis = o.matrix_basis @ Matrix.Translation(lc)
        n += 1
    return n


def center_all(sc):
    n = 0
    for o in sc.objects:
        if (o.get('整套') or o.get('ps_set')) and S.find_root(o) is None:
            fix_parent_inverse(o)
            n += center_root(o)
            center_parts(o)
    return n


def _views():
    for scr in bpy.data.screens:
        for a in scr.areas:
            if a.type == 'VIEW_3D':
                yield a.spaces.active


def gizmo_mode(on):
    """整套（家具、电器……）选中 → 自带移动 + 旋转手柄打开；摄影棚器材 / 没选东西 → 关掉。"""
    for sp in _views():
        try:
            if sp.show_gizmo_object_translate != on:
                sp.show_gizmo_object_translate = on
            if sp.show_gizmo_object_rotate != on:
                sp.show_gizmo_object_rotate = on
        except Exception:
            pass


def on_active():
    if _busy[0]:
        return
    try:
        ctx = bpy.context
        sc = ctx.scene
        vl = ctx.view_layer
        ob = vl.objects.active
        r = set_root(ob)
        if r is not None and r is not ob and _on(sc, 'place_whole') and not r.hide_select and r.visible_get():
            _busy[0] = True
            try:
                ob.select_set(False)
                r.select_set(True)
                vl.objects.active = r
            finally:
                _busy[0] = False
            ob = r
        if r is not None and _on(sc, 'place_center'):
            _busy[0] = True
            try:
                fix_parent_inverse(r)
                if not r.get('ps_centered'):
                    center_root(r)
                    center_parts(r)
            finally:
                _busy[0] = False
        gizmo_mode(r is not None and _on(sc, 'place_gizmos') and not str(ob.get('ps_part', '')).startswith('wall_'))
        _state['name'] = ''
    except Exception as e:
        print('photo_studio: placement active', e)


def subscribe():
    bpy.msgbus.clear_by_owner(_owner)
    bpy.msgbus.subscribe_rna(key=(bpy.types.LayerObjects, 'active'), owner=_owner, args=(), notify=on_active)


# ───────────── 2. 落在哪个面上 ─────────────
def _parts(r):
    return [o for o in [r] + list(r.children_recursive)
            if o.type in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT') and o.visible_get() and not o.hide_render
            and max(o.dimensions) < 20.0]


def _box(parts):
    P = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P)))
    hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
    return lo, hi


def _down_hits(sc, dg, own, x, y, z_from, below=None, max_n=24):
    """从 (x, y, z_from) 往下打射线，跳过自己的零件和朝下 / 竖直的面，返回第一个朝上的面的高度（没有 = None）。
    below：只要比它低的面。"""
    o = Vector((x, y, z_from))
    d = Vector((0, 0, -1))
    for _ in range(max_n):
        hit, loc, nrm, _i, ob, _m = sc.ray_cast(dg, o, d)
        if not hit:
            return None
        src = getattr(ob, 'original', ob)
        if src.name in own or nrm.z < 0.3 or (below is not None and loc.z >= below - 1e-5) or src.get('ps_part') == 'cutter':
            if src.name in own:
                # 产品底面和台面重合（正好放在面上）时，跳过自己的面会把台面一起跳过 → 往上补一条极短的射线找回来
                up = sc.ray_cast(dg, loc + d * 2e-4, -d, distance=3e-4)
                if up[0]:
                    s2 = getattr(up[4], 'original', up[4])
                    if s2.name not in own and up[2].z >= 0.3 and not (below is not None and up[1].z >= below - 1e-5):
                        return up[1].z
            o = loc + d * 1e-4
            continue
        return loc.z
    return None


def measure(sc, r):
    """返回 (离下面的面多高 gap, 自身高度, 面的高度, 再下一层面的高度)；gap < 0 = 穿进去了。"""
    parts = _parts(r)
    if not parts:
        return None
    lo, hi = _box(parts)
    own = {o.name for o in [r] + list(r.children_recursive)}
    dg = bpy.context.evaluated_depsgraph_get()
    ins = 0.18
    xs = [lo.x + (hi.x - lo.x) * t for t in (ins, 0.5, 1 - ins)]
    ys = [lo.y + (hi.y - lo.y) * t for t in (ins, 0.5, 1 - ins)]
    hits = [h for x in xs for y in ys for h in [_down_hits(sc, dg, own, x, y, hi.z + 1e-3)] if h is not None]
    if not hits:
        return None
    surf = max(hits)
    nxt = [h for x in xs for y in ys for h in [_down_hits(sc, dg, own, x, y, surf - 1e-4, below=surf - 0.002)] if h is not None]
    return lo.z - surf, hi.z - lo.z, surf, (max(nxt) if nxt else None)


def _transforming():
    try:
        for w in bpy.context.window_manager.windows:
            for op in getattr(w, 'modal_operators', ()):
                if op.bl_idname in TRANSFORM_OPS:
                    return True
    except Exception:
        pass
    return False


def _lift(r, dz):
    M = r.matrix_world.copy()
    M.translation.z += dz
    r.matrix_world = M


def settle(sc, r, force=False):
    """松手后：穿模 → 放回表面；压下去超过一半高度 → 落到下一层；小悬空 → 吸下去；force = 不管多高都落下。"""
    m = measure(sc, r)
    if m is None:
        return ''
    gap, h, surf, nxt = m
    if gap < -max(0.5 * h, 0.004) and nxt is not None:
        _lift(r, nxt - (surf + gap))
        return T('Dropped to the surface below')
    if gap < -0.0003:
        _lift(r, -gap)
        return T('Lifted out of the surface')
    if 0.0003 < gap and (gap < 0.004 or force):
        _lift(r, -gap)
        return T('Snapped onto the surface')
    return ''


def _tick():
    """拖动过程中每 0.1 秒量一次（不在每个 depsgraph 更新里打射线，拖起来不卡）；停手后自动落位。"""
    try:
        ctx = bpy.context
        sc = ctx.scene
        ob = ctx.view_layer.objects.active
        r = ob if (ob is not None and set_root(ob) is ob) else None
        # 手柄开关也在这里对一下：撤销 / 重做、脚本改了选择时不会触发“激活物体变了”的通知
        gizmo_mode(r is not None and ob.select_get() and _on(sc, 'place_gizmos'))
        if r is None or not _on(sc, 'place_drop'):
            if _state['name']:
                _state['name'] = ''
                _redraw()
            return 0.25
        M = r.matrix_world.copy()
        if _state['name'] != r.name:
            _state.update(name=r.name, mat=M, gap=None, moved=0.0, note='')
            m = measure(sc, r)
            _state['gap'] = m[0] if m else None
            _state['h'] = m[1] if m else 0.0
            _redraw()
            return 0.1
        if M != _state['mat']:
            _state['mat'] = M
            _state['moved'] = time.time()
            if _on(sc, 'place_cables'):
                cables.reroute_for(sc, r)
            m = measure(sc, r)
            _state['gap'] = m[0] if m else None
            _state['note'] = ''
            _redraw()
        elif _state['moved'] and not _transforming() and time.time() - _state['moved'] > 0.15:
            _state['moved'] = 0.0
            note = settle(sc, r)
            bpy.context.view_layer.update()      # 落位后先刷新，走线 / 测距用的是新位置
            if note:
                _state['note'] = note
                bpy.ops.ed.undo_push(message=note)
            if _on(sc, 'place_cables'):
                cables.reroute_for(sc, r)
            m = measure(sc, r)
            _state['gap'] = m[0] if m else None
            _state['mat'] = r.matrix_world.copy()
            _redraw()
    except Exception as e:
        print('photo_studio: placement tick', e)
    return 0.1


def _redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


def _draw():
    """选中整套时在它上方写一行状态：悬空多少 / 穿模多少 / 刚刚自动落位。"""
    try:
        ctx = bpy.context
        r = ctx.view_layer.objects.active
        if r is None or r.name != _state['name'] or _state['gap'] is None:
            return
        g = _state['gap']
        if _state['note']:
            txt, col = _state['note'], (0.75, 1.0, 0.8, 1.0)
        elif g > 0.0005:
            txt, col = '%s %.0f mm' % (T('Floating'), g * 1000), (1.0, 0.82, 0.35, 1.0)
        elif g < -0.0005:
            txt, col = '%s %.0f mm' % (T('Intersecting'), -g * 1000), (1.0, 0.45, 0.4, 1.0)
        else:
            return
        parts = _parts(r)
        if not parts:
            return
        lo, hi = _box(parts)
        p = location_3d_to_region_2d(ctx.region, ctx.region_data, Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z)))
        if p is None:
            return
        u = ctx.preferences.system.ui_scale
        f = 0
        blf.size(f, 13 * u)
        w, hgt = blf.dimensions(f, txt)
        import gpu
        from gpu_extras.batch import batch_for_shader
        x0, y0 = p.x - w / 2 - 8 * u, p.y + 14 * u
        sh = gpu.shader.from_builtin('UNIFORM_COLOR')
        b = batch_for_shader(sh, 'TRIS', {'pos': [(x0, y0), (x0 + w + 16 * u, y0), (x0 + w + 16 * u, y0 + hgt + 12 * u),
                                                  (x0, y0), (x0 + w + 16 * u, y0 + hgt + 12 * u), (x0, y0 + hgt + 12 * u)]})
        gpu.state.blend_set('ALPHA')
        sh.uniform_float('color', (0.08, 0.08, 0.08, 0.72))
        b.draw(sh)
        gpu.state.blend_set('NONE')
        blf.position(f, x0 + 8 * u, y0 + 6 * u, 0)
        blf.color(f, *col)
        blf.draw(f, txt)
    except Exception:
        pass


class PS_OT_place_drop(bpy.types.Operator):
    bl_idname = 'ps.place_drop'
    bl_label = T('Drop to Surface')
    bl_description = T('Put the selected object down on the nearest surface below it')
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        r = set_root(ctx.view_layer.objects.active)
        if r is None:
            return {'CANCELLED'}
        settle(ctx.scene, r, force=True)
        _state['name'] = ''
        return {'FINISHED'}


class PS_OT_place_center(bpy.types.Operator):
    bl_idname = 'ps.place_center'
    bl_label = T('Handles to Product Centres')
    bl_description = T('Move every product handle (and part origin) to the middle of the product, without moving anything')
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        for o in ctx.scene.objects:
            if o.get('ps_centered'):
                del o['ps_centered']
        n = center_all(ctx.scene)
        self.report({'INFO'}, '%s: %d' % (T('Handles to Product Centres'), n))
        return {'FINISHED'}


class PS_OT_cables_reroute(bpy.types.Operator):
    bl_idname = 'ps.cables_reroute'
    bl_label = T('Re-route All Cables')
    bl_description = T('Lay every cable again from port to port: along the surface, over the back edge, down to the next level')
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        n = 0
        for o in ctx.scene.objects:
            if o.get('ps_cable'):
                n += bool(cables.route(ctx.scene, o))
        self.report({'INFO'}, '%s: %d' % (T('Re-route All Cables'), n))
        return {'FINISHED'}


class PS_OT_power_strip(bpy.types.Operator):
    bl_idname = 'ps.power_strip'
    bl_label = T('Power Strip Under Desk')
    bl_description = T('Mount a power strip under the selected desk; every cable that went to the floor plugs into it, and one cable runs to a wall socket')
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, ctx):
        return set_root(ctx.view_layer.objects.active) is not None

    def execute(self, ctx):
        cables.install_strip(ctx.scene, set_root(ctx.view_layer.objects.active))
        return {'FINISHED'}


# ───────────── 4. 可调结构（升降 / 俯仰） ─────────────
def adjusters(r):
    return [o for o in r.children_recursive if o.get('ps_adj') in ('lift', 'tilt')] if r is not None else []


def adj_get(name):
    def get():
        o = bpy.data.objects.get(name)
        if o is None:
            return 0.0
        v = float(o.get('ps_val', 0.0))
        if o['ps_adj'] == 'tilt':                  # 手柄按“在手柄处走了多远（米）”拖：角度 × 力臂
            return math.radians(v) * _arm(o)
        return v
    return get


def _arm(o):
    hp = Vector(o.get('ps_handle', (0, 0, 0.25)))
    return max(0.05, Vector((0, hp.y, hp.z)).length)


def adj_apply(o, v):
    v = max(float(o.get('ps_min', -1e9)), min(float(o.get('ps_max', 1e9)), v))
    o['ps_val'] = v
    rest = o.get('ps_rest')
    if rest is None:
        o['ps_rest'] = list(o.location) + list(o.rotation_euler)
        rest = o['ps_rest']
    if o['ps_adj'] == 'lift':
        o.location = (rest[0], rest[1], rest[2] + v)
    else:
        o.rotation_euler = (rest[3] + math.radians(v) * float(o.get('ps_sign', 1.0)), rest[4], rest[5])


def adj_set(name):
    def set_(val):
        o = bpy.data.objects.get(name)
        if o is None:
            return
        if o['ps_adj'] == 'tilt':
            val = math.degrees(val / _arm(o))
        adj_apply(o, val)
    return set_


def adj_text(name):
    def text(_v=None):
        o = bpy.data.objects.get(name)
        if o is None:
            return ''
        v = float(o.get('ps_val', 0.0))
        if o['ps_adj'] == 'tilt':
            return '%s  %+.0f°' % (T('Tilt'), v)
        return '%s  %+.0f mm' % (T('Height'), v * 1000)
    return text


class PS_GGT_adjust(bpy.types.GizmoGroup):
    bl_idname = 'PS_GGT_adjust'
    bl_label = 'Adjustable Parts'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'3D', 'PERSISTENT', 'SHOW_MODAL_ALL'}

    @classmethod
    def poll(cls, ctx):
        r = set_root(ctx.view_layer.objects.active)
        return bool(adjusters(r))

    def setup(self, ctx):
        self.gz = {}

    def _make(self, o):
        from . import gizmos as G
        gz = self.gizmos.new(G.PS_GT_slide.bl_idname)
        gz.use_draw_scale = False
        gz.color = G.C_HEIGHT if o['ps_adj'] == 'lift' else G.C_ORBIT
        gz.alpha = 0.95
        gz.color_highlight = (1.0, 1.0, 1.0)
        gz.alpha_highlight = 1.0
        gz.use_draw_modal = True
        gz.set_shape('move')
        gz.tip = 'Drag: raise / lower' if o['ps_adj'] == 'lift' else 'Drag: tilt'
        gz.show = adj_text(o.name)
        gz.target_set_handler('offset', get=adj_get(o.name), set=adj_set(o.name))
        self.gz[o.name] = gz
        return gz

    def draw_prepare(self, ctx):
        from . import gizmos as G
        r = set_root(ctx.view_layer.objects.active)
        adj = adjusters(r)
        names = {o.name for o in adj}
        for n in list(self.gz):
            if n not in names:
                self.gz[n].hide = True
        for o in adj:
            gz = self.gz.get(o.name) or self._make(o)
            gz.hide = False
            M = o.matrix_world
            pos = M @ Vector(o.get('ps_handle', (0, 0, 0.25)))
            R = M.to_3x3().normalized()
            if o['ps_adj'] == 'lift':
                xdir, ydir = R.col[2].normalized(), R.col[0].normalized()
            else:                                          # 俯仰：手柄在屏幕上沿，前后拖
                xdir, ydir = (R.col[1] * -float(o.get('ps_sign', 1.0))).normalized(), R.col[0].normalized()
            k = G._px(ctx, pos)
            B = Matrix((xdir, ydir, xdir.cross(ydir))).transposed().to_4x4()
            gz.matrix_basis = Matrix.Translation(pos) @ B @ Matrix.Scale(k, 4)


CLASSES = (PS_OT_place_drop, PS_OT_place_center, PS_OT_cables_reroute, PS_OT_power_strip, PS_GGT_adjust)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    subscribe()
    if _handle[0] is None:
        _handle[0] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), 'WINDOW', 'POST_PIXEL')
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.5, persistent=True)


def unregister():
    bpy.msgbus.clear_by_owner(_owner)
    if _handle[0] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle[0], 'WINDOW')
        _handle[0] = None
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
