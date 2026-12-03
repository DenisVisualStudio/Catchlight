# 视口手柄：选中一盏灯 / 一块板 / 相机时出现。颜色避开 Blender 的 X / Y / Z（红 / 绿 / 蓝）：
#   紫色竖箭头：高度                 青绿色横箭头：到主体的距离
#   地面上青绿色左右弧形箭头：绕主体转（地面上淡淡一圈是它走的路线）
#   灯头 / 板子 / 相机旁的白色左右弧形箭头：水平转向；白色上下弧形箭头：俯仰
#     （一拖就自动关掉“对准主体”，从当前朝向接着转）
#   灯口上的黄色弧形箭头：功率，沿着拖一圈 = 10 档
#   器材上方的圆按钮：准心 = 对准主体（亮 = 开）；灯还有开关、单独亮
# 弧形箭头是自定义手柄（PS_GT_arc）：按下后鼠标沿箭头方向拖多远，器材就跟着转多远，没有角度上限；按住 Shift 微调。
import math

import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector

from . import studio as S
from .data import CARDS, FIXTURES, MODIFIERS
from .i18n import T

TURN = 2 * math.pi / 10.0  # 功率：沿弧拖一整圈 = 10 档

C_ORBIT = (0.25, 0.86, 0.78)   # 青绿（避开 Blender 选中时的橙色描边和 X/Y/Z 的红绿蓝）
C_HEIGHT = (0.72, 0.5, 1.0)    # 紫
C_ROT = (0.95, 0.93, 0.86)     # 暖白
C_POWER = (1.0, 0.86, 0.22)    # 黄


def _not_camera_view(ctx):
    """器材手柄只在布光总览里画，不画在相机取景的照片上。"""
    rv = getattr(ctx, 'region_data', None)
    return rv is None or rv.view_perspective != 'CAMERA'


def _root():
    try:
        r = S.find_root(bpy.context.view_layer.objects.active)
    except Exception:
        return None
    return r if r and r.ps.kind in ('LIGHT', 'CARD', 'CAMERA') else None


def _head(r):
    return S.part(r, 'pivot') or S.part(r, 'camera')


# ───────────── 读写数值 ─────────────
def _get_h():
    r = _root()
    return r.ps.height if r else 0.0


def _set_h(v):
    r = _root()
    if r:
        r.ps.height = max(0.1, min(6.0, v))


def _get_d():
    r = _root()
    return S.polar(r)[1] if r else 0.0


def _set_d(v):
    r = _root()
    if r:
        r.ps.distance = max(0.2, v)


def _get_a():
    r = _root()
    return S.polar(r)[2] if r else 0.0


def _set_a(v):
    r = _root()
    if r:
        r.ps.azimuth = v


def _get_p():
    r = _root()
    return r.ps.power * TURN if r else 0.0


def _set_p(v):
    r = _root()
    if r and r.ps.kind == 'LIGHT':
        lo = 10.0 - FIXTURES[r.ps.fixture]['stops']
        r.ps.power = max(lo, min(10.0, v / TURN))


def _angles(r):
    hd = _head(r)
    if r.ps.aim and hd is not None:
        return S.aim_angles(hd)
    return r.ps.tilt, r.ps.pan


def _get_tilt():
    r = _root()
    return _angles(r)[0] if r else 0.0


def _set_tilt(v):
    r = _root()
    if r and abs(v - _get_tilt()) > 1e-4:     # 用原值调用时不能关掉“对准主体”
        if r.ps.aim:
            r.ps.aim = False                   # 会按当前朝向记下俯仰和水平角
        r.ps.tilt = max(-math.pi / 2, min(math.pi / 2, v))


def _get_pan():
    r = _root()
    return _angles(r)[1] if r else 0.0


def _set_pan(v):
    r = _root()
    if r and abs(v - _get_pan()) > 1e-4:
        if r.ps.aim:
            r.ps.aim = False
        r.ps.pan = v


# ───────────── 自定义手柄：沿圆弧的一对弧形箭头 ─────────────
def _arc_tris(R, a0, sweep, w, head_len):
    """本地 XY 平面、半径 R 的圆上，从角度 a0 起转 sweep（弧度，正 = 逆时针）的一条带箭头弧线。"""
    sgn = 1.0 if sweep > 0 else -1.0
    body = sweep - sgn * min(abs(sweep) * 0.6, head_len / R)
    n = 12
    pts = []
    for i in range(n + 1):
        a = a0 + body * i / n
        c, s = math.cos(a), math.sin(a)
        pts.append(((R - w / 2) * c, (R - w / 2) * s, (R + w / 2) * c, (R + w / 2) * s))
    tris = []
    for p, q in zip(pts, pts[1:]):
        i0, o0, i1, o1 = (p[0], p[1], 0), (p[2], p[3], 0), (q[0], q[1], 0), (q[2], q[3], 0)
        tris += [i0, o0, o1, i0, o1, i1]
    ae, tip = a0 + body, a0 + sweep
    hw = w * 1.9
    tris += [((R - hw) * math.cos(ae), (R - hw) * math.sin(ae), 0), ((R + hw) * math.cos(ae), (R + hw) * math.sin(ae), 0),
             (R * math.cos(tip), R * math.sin(tip), 0)]
    return tris


def _arrows_shape(R, w, gap, sweep, head_len):
    """以本地 (R, 0, 0) 为中心、朝两边的一对弧形箭头 + 中间一个小方块（抓手）。"""
    g, s = gap / R, sweep / R
    tris = _arc_tris(R, g, s, w, head_len) + _arc_tris(R, -g, -s, w, head_len)
    k = w * 0.9
    sq = [(R - k, -k, 0), (R + k, -k, 0), (R + k, k, 0), (R - k, k, 0)]
    tris += [sq[0], sq[1], sq[2], sq[0], sq[2], sq[3]]
    return tris


class PS_GT_arc(bpy.types.Gizmo):
    """一对弧形箭头。绕本地 Z 轴转；按下后沿箭头的屏幕方向拖，拖多远转多远。"""
    bl_idname = 'PS_GT_arc'
    bl_target_properties = ({'id': 'offset', 'type': 'FLOAT', 'array_length': 1},)
    __slots__ = ('label', 'shape', 'shape_sel', 'shape_key', 'R', 'width', 'gap', 'sweep', 'head_len',
                 'init_value', 'init_mouse', 'dir2d', 'ppr', 'last_status')

    def setup(self):
        self.shape = None
        self.shape_sel = None
        self.shape_key = None
        self.label = ''
        self.R, self.width, self.gap, self.sweep, self.head_len = 1.0, 0.05, 0.1, 0.4, 0.1

    def set_arc(self, R, width, gap, sweep, head_len):
        key = (round(R, 3), round(width, 3), round(gap, 3), round(sweep, 3))
        if key != self.shape_key or self.shape is None:
            self.R, self.width, self.gap, self.sweep, self.head_len = R, width, gap, sweep, head_len
            self.shape = self.new_custom_shape('TRIS', _arrows_shape(R, width, gap, sweep, head_len))
            # 可抓取范围比看得见的箭头宽很多（细箭头很难正好按中）
            fat = max(width * 3.2, 0.06)
            self.shape_sel = self.new_custom_shape('TRIS', _arrows_shape(R, fat, max(0.0, gap - fat), sweep + fat, head_len + fat))
            self.shape_key = key

    def draw(self, context):
        if self.shape is not None:
            self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        if self.shape_sel is not None:
            self.draw_custom_shape(self.shape_sel, select_id=select_id)

    def invoke(self, context, event):
        self.init_value = self.target_get_value('offset')[0]
        self.init_mouse = Vector((event.mouse_region_x, event.mouse_region_y))
        M = self.matrix_world
        P = M @ Vector((self.R, 0.0, 0.0))
        T = (M.to_3x3() @ Vector((0.0, 1.0, 0.0)))     # 角度增加时这一点移动的方向（已含缩放）
        eps = 0.01
        p0 = location_3d_to_region_2d(context.region, context.region_data, P)
        p1 = location_3d_to_region_2d(context.region, context.region_data, P + T * self.R * eps)
        if p0 is None or p1 is None or (p1 - p0).length < 1e-3:
            self.dir2d, self.ppr = Vector((1.0, 0.0)), 240.0
        else:
            d = p1 - p0
            self.dir2d, self.ppr = d.normalized(), max(240.0, d.length / eps)   # 小圆弧不能太灵敏：至少 240 像素转 1 弧度
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        m = Vector((event.mouse_region_x, event.mouse_region_y)) - self.init_mouse
        delta = m.dot(self.dir2d) / self.ppr
        if 'PRECISE' in tweak:
            delta *= 0.2
        v = self.init_value + delta
        self.target_set_value('offset', [v])
        context.area.tag_redraw()
        # 状态栏：正在调什么、当前数值、怎么微调 / 取消（照 Blender 自己的提示样式）
        lab, cur = self.label, self.target_get_value('offset')[0]
        txt = ('%s  %+.1f %s' % (T(lab), cur / TURN, T('stops'))) if lab == 'Power' else ('%s  %.0f°' % (T(lab), math.degrees(cur)))

        # 只用纯文字。曾经在这里装一个 def draw(header, ctx, txt=txt) 的绘制函数，一拖就崩：
        # Blender 按函数的参数个数（3）建参数表却只填 2 个，第 3 个是空指针 → header_draw 里段错误。
        # 规矩：交给 status_text_set 的函数只能有 (header, context) 两个参数，不能带默认参数；要带数据用闭包。
        line = '%s      ⇧ %s      %s' % (txt, T('Fine'), T('Right-click: Cancel'))
        if line != getattr(self, 'last_status', None):
            self.last_status = line
            try:
                context.workspace.status_text_set(line)
            except Exception:
                pass
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        if cancel:
            self.target_set_value('offset', [self.init_value])
        context.area.tag_redraw()
        from . import ui
        ui._hint_on[0] = True
        ui._hint_kind[0] = None             # 状态栏还是拖动时的文字，强制换回器材提示
        ui.refresh_hint()


# ───────────── 自定义手柄：功率 = 一个“音量楔形” ─────────────
# 以前功率是一对黄色弧形箭头，用户反馈：看起来像是在旋转什么东西。现在是竖着的楔形（下尖上宽，像音量 / 亮度条），
# 填到当前功率的位置，上面一个 +、下面一个 −；往上拖 = 加功率。始终正对屏幕、大小按屏幕像素。
LEVEL_H, LEVEL_W = 64.0, 19.0          # 楔形的高、顶宽（像素，乘界面缩放）
LEVEL_PX_PER_STOP = 34.0               # 拖多少像素 = 1 档


def _rect(x0, y0, x1, y1):
    a, b, c, d = (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)
    return [a, b, c, a, c, d]


def _level_shape(f):
    H, W, t = LEVEL_H, LEVEL_W, 1.6
    f = max(0.0, min(1.0, f))
    tris = []
    # 楔形的轮廓（两条斜边 + 顶边）
    for sx in (-1, 1):
        tris += [(0, 0, 0), (sx * W / 2, H, 0), (sx * (W / 2 - t * 1.6), H, 0)]
    tris += _rect(-W / 2, H - t, W / 2, H)
    # 填充到当前功率
    if f > 0.01:
        tris += [(0, 0, 0), (-W / 2 * f, H * f, 0), (W / 2 * f, H * f, 0)]
    # 当前位置的横杠（抓手）
    y = H * f
    tris += _rect(-W / 2 - 7, y - 2.6, W / 2 + 7, y + 2.6)
    # ＋ 和 −
    tris += _rect(-6, H + 13, 6, H + 15.4) + _rect(-1.2, H + 8.2, 1.2, H + 20.2)
    tris += _rect(-6, -13.2, 6, -10.8)
    return tris


class PS_GT_level(bpy.types.Gizmo):
    """功率楔形条：往上拖加功率、往下拖减。数值单位是“档”（和面板里的 Power 一样）。"""
    bl_idname = 'PS_GT_level'
    bl_target_properties = ({'id': 'offset', 'type': 'FLOAT', 'array_length': 1},)
    __slots__ = ('shape', 'shape_sel', 'key', 'init_value', 'init_y', 'last_status')

    def setup(self):
        self.shape = None
        self.key = None
        self.shape_sel = self.new_custom_shape('TRIS', _rect(-LEVEL_W / 2 - 12, -18, LEVEL_W / 2 + 12, LEVEL_H + 24))

    def set_level(self, f):
        key = round(f, 2)
        if key != self.key or self.shape is None:
            self.key = key
            self.shape = self.new_custom_shape('TRIS', _level_shape(f))

    def draw(self, context):
        if self.shape is not None:
            self.draw_custom_shape(self.shape)

    def draw_select(self, context, select_id):
        self.draw_custom_shape(self.shape_sel, select_id=select_id)

    def invoke(self, context, event):
        self.init_value = self.target_get_value('offset')[0]
        self.init_y = event.mouse_y
        self.last_status = None
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        sysp = context.preferences.system
        d = (event.mouse_y - self.init_y) / (LEVEL_PX_PER_STOP * sysp.ui_scale)
        if 'PRECISE' in tweak:
            d *= 0.2
        self.target_set_value('offset', [self.init_value + d])
        context.area.tag_redraw()
        cur = self.target_get_value('offset')[0]
        line = '%s  %.1f      ⇧ %s      %s' % (T('Power'), cur, T('Fine'), T('Right-click: Cancel'))   # 只能用纯文字，见 PS_GT_arc.modal
        if line != self.last_status:
            self.last_status = line
            try:
                context.workspace.status_text_set(line)
            except Exception:
                pass
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        if cancel:
            self.target_set_value('offset', [self.init_value])
        context.area.tag_redraw()
        from . import ui
        ui._hint_on[0] = True
        ui._hint_kind[0] = None
        ui.refresh_hint()


def _get_pw():
    r = _root()
    return r.ps.power if r else 0.0


def _set_pw(v):
    r = _root()
    if r and r.ps.kind == 'LIGHT':
        lo = 10.0 - FIXTURES[r.ps.fixture]['stops']
        r.ps.power = max(lo, min(10.0, v))


class PS_GGT_rig(bpy.types.GizmoGroup):
    bl_idname = 'PS_GGT_rig'
    bl_label = 'Studio Rig Handles'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'3D', 'PERSISTENT', 'SHOW_MODAL_ALL'}

    @classmethod
    def poll(cls, ctx):
        return _root() is not None and _not_camera_view(ctx)

    def setup(self, ctx):
        def style(gz, color, alpha=0.92):
            gz.use_draw_scale = False
            gz.color = color
            gz.alpha = alpha
            gz.color_highlight = (1.0, 1.0, 1.0)
            gz.alpha_highlight = 1.0
            gz.use_draw_modal = True
            return gz

        def arrow(color, get, set_):
            gz = style(self.gizmos.new('GIZMO_GT_arrow_3d'), color)
            gz.line_width = 3
            gz.scale_basis = 0.28
            gz.target_set_handler('offset', get=get, set=set_)
            return gz

        def arc(color, get, set_, label):
            gz = style(self.gizmos.new(PS_GT_arc.bl_idname), color)
            gz.target_set_handler('offset', get=get, set=set_)
            gz.label = label
            return gz

        def button(icon, op):
            gz = self.gizmos.new('GIZMO_GT_button_2d')
            gz.icon = icon
            gz.draw_options = {'BACKDROP', 'OUTLINE'}
            gz.scale_basis = 0.13         # 小圆按钮（约 10pt 半径），不抢画面
            gz.color = (0.1, 0.1, 0.1)
            gz.alpha = 0.6
            gz.color_highlight = (0.32, 0.32, 0.32)
            gz.alpha_highlight = 0.9
            return gz, gz.target_set_operator(op)

        self.gz_h = arrow(C_HEIGHT, _get_h, _set_h)
        self.gz_d = arrow(C_ORBIT, _get_d, _set_d)
        self.gz_a = arc(C_ORBIT, _get_a, _set_a, 'Angle')
        self.gz_pan = arc(C_ROT, _get_pan, _set_pan, 'Pan')
        self.gz_tilt = arc(C_ROT, _get_tilt, _set_tilt, 'Tilt')
        self.gz_p = style(self.gizmos.new(PS_GT_level.bl_idname), C_POWER)
        self.gz_p.target_set_handler('offset', get=_get_pw, set=_set_pw)

    def draw_prepare(self, ctx):
        r = _root()
        if r is None:
            return
        loc = r.location
        t = S.target_loc(r)
        self.gz_h.matrix_basis = Matrix.Translation((loc.x, loc.y, 0.0))
        d = Vector((loc.x - t.x, loc.y - t.y, 0.0))
        dist = d.length
        if dist < 1e-4:
            d, dist = Vector((0, -1, 0)), 0.2
        dn = d.normalized()
        q = dn.to_track_quat('Z', 'Y')
        self.gz_d.matrix_basis = Matrix.Translation((t.x, t.y, 0.03)) @ q.to_matrix().to_4x4()
        # 绕主体转：地面上、器材所在位置的一对左右弧形箭头（本地 X 指向器材）
        rot_a = Matrix.Rotation(math.atan2(dn.y, dn.x), 4, 'Z')
        self.gz_a.matrix_basis = Matrix.Translation((t.x, t.y, 0.03)) @ rot_a
        self.gz_a.set_arc(dist, 0.05, 0.24, 0.42, 0.13)

        # 水平转向 / 俯仰：放在灯头（板子、相机）后上方，不挡住灯和附件
        hd = _head(r)
        for gz in (self.gz_tilt, self.gz_pan):
            gz.hide = hd is None
        if hd is not None:
            hm = hd.matrix_world
            c = hm.translation
            if r.ps.kind == 'LIGHT':
                md0 = MODIFIERS[r.ps.modifier]
                rad = min(0.5, max(0.2, max(md0['w'], md0.get('h', 0.0)) * 0.3))
            elif r.ps.kind == 'CARD':
                cd0 = CARDS[r.ps.card]
                rad = min(0.5, max(0.2, max(cd0['w'], cd0['h']) * 0.3))
            else:
                rad = 0.18
            xax = hm.col[0].xyz.normalized()
            fwd = -hm.col[2].xyz.normalized()
            up = xax.cross(fwd).normalized()
            z = Vector((0.0, 0.0, 1.0))
            back = Vector((-fwd.x, -fwd.y, 0.0))
            back = back.normalized() if back.length > 1e-4 else Vector((0.0, 1.0, 0.0))
            # 水平转向：绕世界 Z，箭头在灯头正后方，左右指
            self.gz_pan.matrix_basis = Matrix.Translation(c) @ Matrix((back, z.cross(back), z)).transposed().to_4x4()
            self.gz_pan.set_arc(rad, 0.034, 0.05, min(0.3, rad * 0.95), 0.08)
            # 俯仰：一对始终正对屏幕的上下弧形箭头，放在灯头侧面（不和竖直的高度箭头挤在一起）。
            # 往上拖 = 抬头，往下拖 = 低头。正对屏幕是为了从任何角度看都不会变成一条细线。
            vm = ctx.region_data.view_matrix.inverted()
            vz = vm.col[2].xyz.normalized()                       # 指向看的人
            vx = vm.col[0].xyz.normalized()                       # 屏幕右方
            wup = Vector((0.0, 0.0, 1.0))
            ty = (wup - vz * wup.dot(vz))
            ty = ty.normalized() if ty.length > 1e-4 else vm.col[1].xyz.normalized()
            tx = ty.cross(vz).normalized()
            P = c + vx * rad * 0.75
            self.gz_tilt.matrix_basis = Matrix.Translation(P - tx * rad) @ Matrix((tx, ty, vz)).transposed().to_4x4()
            self.gz_tilt.set_arc(rad, 0.034, 0.05, min(0.3, rad * 0.95), 0.08)

        is_light = r.ps.kind == 'LIGHT'
        lamp = S.part(r, 'lamp') if is_light else None
        self.gz_p.hide = not is_light
        if is_light:
            md = MODIFIERS[r.ps.modifier]
            size = max(md['w'], md.get('h', 0.0))
        else:
            size = 0.1
        rv = ctx.region_data
        sys = ctx.preferences.system
        px = 0.0
        if not is_light or lamp is None:
            return
        # 功率：柔光箱左边一个正对屏幕的“音量楔形”（往上拖加、往下拖减），大小按屏幕像素
        vm = rv.view_matrix.inverted()
        vx, vy, vz = vm.col[0].xyz.normalized(), vm.col[1].xyz.normalized(), vm.col[2].xyz.normalized()
        c = lamp.matrix_world.translation
        dl = abs((rv.view_matrix @ c).z) if rv.is_perspective else rv.view_distance
        pl = 2.0 * (dl if rv.is_perspective else 1.0) / max(1e-6, rv.window_matrix[0][0] * ctx.region.width)
        k = pl * sys.ui_scale                       # 本地 1 单位 = 1 个界面像素
        P = c - vx * (size / 2 + 0.1 + 26 * k) - vy * (LEVEL_H / 2 * k)
        self.gz_p.matrix_basis = Matrix.Translation(P) @ Matrix((vx, vy, vz)).transposed().to_4x4() @ Matrix.Scale(k, 4)
        lo = 10.0 - FIXTURES[r.ps.fixture]['stops']
        self.gz_p.set_level((r.ps.power - lo) / max(0.1, 10.0 - lo))


# ───────────── 器材上方的三个小圆按钮：对准主体 / 开关 / 单独亮 ─────────────
# 以前用 Blender 自带的图标圆按钮：图标是位图（放大发糊、有锯齿）、在圆里不居中、底色不统一、悬停没有说明（用户反馈太粗糙、
# 看不懂是什么）。现在自己画：统一的深色圆底，矢量图标（开着 = 琥珀黄，关着 = 灰），鼠标停上去在上方显示一句说明。
_btn_click = [0.0]
BTN_TIPS = {'aim': 'Aim at the subject (click to lock / free)', 'on': 'Light on / off', 'solo': 'Solo: only this light on'}


class PS_GT_rbtn(bpy.types.Gizmo):
    bl_idname = 'PS_GT_rbtn'
    __slots__ = ('pos', 'rad', 'kind', 'on', 'op', 'name', 'hot')

    def setup(self):
        self.pos, self.rad, self.kind, self.on, self.op, self.name = (0.0, 0.0), 12.0, 'aim', False, '', ''
        self.hot = False

    def test_select(self, context, location):
        dx, dy = location[0] - self.pos[0], location[1] - self.pos[1]
        hit = dx * dx + dy * dy <= (self.rad + 3) ** 2
        if hit != self.hot:                 # 鼠标移进 / 移出时主动重画一次，悬停高亮和说明才会马上出现 / 消失
            self.hot = hit
            S.redraw_views()
        return 0 if hit else -1

    def draw(self, context):
        from . import capture as C
        import blf
        cx, cy = self.pos
        R = self.rad
        u = R / 13.0
        gpu.state.blend_set('ALPHA')
        C._fill_circle(cx, cy, R, (0.22, 0.22, 0.24, 0.96) if self.is_highlight else (0.09, 0.09, 0.10, 0.88))
        C._ring(cx, cy, R - 0.5 * u, 1.0 * u, (1, 1, 1, 0.16))
        col = (1.0, 0.77, 0.24, 1.0) if self.on else (0.74, 0.74, 0.76, 1.0)
        w = 1.7 * u
        if self.kind == 'aim':                       # 准心：圆环 + 四条短线 + 中心点
            C._ring(cx, cy, R * 0.40, w, col)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = R * 0.40, R * 0.70
                C._bar(cx + dx * a - (w / 2 if dy else 0), cy + dy * a - (w / 2 if dx else 0),
                       cx + dx * b + (w / 2 if dy else 0), cy + dy * b + (w / 2 if dx else 0), col)
            C._fill_circle(cx, cy, 1.5 * u, col)
        elif self.kind == 'on':                      # 电源符号：缺口朝上的圆弧 + 一条竖线
            C._arc(cx, cy, R * 0.46, w, 90 + 38, 90 + 322, col)
            C._bar(cx - w / 2, cy + R * 0.06, cx + w / 2, cy + R * 0.66, col)
        else:                                        # 单独亮：字母 S（调音台、灯控台通用的 Solo）
            C._text('S', cx, cy - 4.6 * u, 13.5 * u, col)
        if self.is_highlight:                        # 悬停说明
            txt = T(BTN_TIPS[self.kind])
            blf.size(0, 12.5 * u)
            tw, _ = blf.dimensions(0, txt)
            pw, ph = tw + 20 * u, 26 * u
            x0 = max(4.0, min(context.region.width - pw - 4.0, cx - pw / 2))
            y0 = cy + R + 9 * u
            C._fill_round(x0, y0, pw, ph, ph / 2, (0.07, 0.07, 0.075, 0.94))
            C._text(txt, x0 + pw / 2, y0 + 8.5 * u, 12.5 * u, (0.96, 0.96, 0.96, 1.0))
        gpu.state.blend_set('NONE')

    def invoke(self, context, event):
        import time
        now = time.time()
        if event.value == 'RELEASE' or now - _btn_click[0] < 0.25:      # 一次点击只执行一次（见 capture.PS_GT_hit）
            return {'FINISHED'}
        _btn_click[0] = now
        try:
            mod, name = self.op.split('.')
            getattr(getattr(bpy.ops, mod), name)('INVOKE_DEFAULT', name=self.name)
        except Exception as e:
            print('photo_studio: rig button', self.op, e)
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        return {'FINISHED'} if (event.type == 'LEFTMOUSE' and event.value == 'RELEASE') else {'RUNNING_MODAL'}


class PS_GGT_rigbtn(bpy.types.GizmoGroup):
    bl_idname = 'PS_GGT_rigbtn'
    bl_label = 'Studio Rig Buttons'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'PERSISTENT'}

    @classmethod
    def poll(cls, ctx):
        return _root() is not None and _not_camera_view(ctx)

    def setup(self, ctx):
        self.btns = [self.gizmos.new('PS_GT_rbtn') for _ in range(3)]

    def draw_prepare(self, ctx):
        r = _root()
        if r is None:
            return
        is_light = r.ps.kind == 'LIGHT'
        if is_light:
            md = MODIFIERS[r.ps.modifier]
            size = max(md['w'], md.get('h', 0.0))
        elif r.ps.kind == 'CARD':
            size = max(CARDS[r.ps.card]['w'], CARDS[r.ps.card]['h'])
        else:
            size = 0.1
        top = S.pivot_world(r) + Vector((0, 0, size / 2 + 0.22))
        p = location_3d_to_region_2d(ctx.region, ctx.region_data, top)
        sysp = ctx.preferences.system
        u = sysp.ui_scale
        R, step = 13.0 * u, 33.0 * u
        lights = [o for o in S.roots(ctx.scene, 'LIGHT')]
        solo = is_light and r.ps.enabled and len(lights) > 1 and not any(o.ps.enabled for o in lights if o != r)
        specs = [('aim', 'ps.aim_toggle', r.ps.aim)]
        if is_light:
            specs += [('on', 'ps.toggle', r.ps.enabled), ('solo', 'ps.solo', solo)]
        for i, gz in enumerate(self.btns):
            if p is None or i >= len(specs):
                gz.hide = True
                continue
            gz.hide = False
            gz.kind, gz.op, gz.on = specs[i]
            gz.name = r.name
            gz.rad = R
            gz.pos = (round(p.x + 30 * u + step * i), round(p.y))       # 整排在紫色高度箭头右边；取整像素，三个严格在一条线上


# ───────────── 地面上淡淡一圈：绕主体转时走的路线 ─────────────
_handle = None


def _draw():
    r = _root()
    if r is None:
        return
    rv = bpy.context.region_data
    if rv is None or rv.view_perspective == 'CAMERA':
        return
    t = S.target_loc(r)
    _, dist, _ = S.polar(r)
    if dist < 0.1:
        return
    n = 96
    pts = []
    for i in range(n):
        for j in (i, i + 1):
            a = 2 * math.pi * j / n
            pts.append((t.x + dist * math.cos(a), t.y + dist * math.sin(a), 0.02))
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    b = batch_for_shader(sh, 'LINES', {'pos': pts})
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    sh.bind()
    sh.uniform_float('viewportSize', gpu.state.viewport_get()[2:])
    sh.uniform_float('lineWidth', 1.5)
    sh.uniform_float('color', (*C_ORBIT, 0.35))
    b.draw(sh)
    gpu.state.blend_set('NONE')


def register():
    global _handle
    if _handle is None:
        _handle = bpy.types.SpaceView3D.draw_handler_add(_draw, (), 'WINDOW', 'POST_VIEW')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None



# ───────────── 窗户手柄：右边缘拖宽、上边缘拖高、下面拖离地高度、底部横向拖左右位置 ─────────────
def _win():
    try:
        r = S.find_root(bpy.context.view_layer.objects.active)
    except Exception:
        return None
    return r if r and r.ps.kind == 'WINDOW' else None


def _wg(prop, k=1.0):
    def get():
        r = _win()
        return getattr(r.ps, prop) * k if r else 0.0
    return get


def _ws(prop, k=1.0):
    def set_(v):
        r = _win()
        if r:
            setattr(r.ps, prop, v / k)
    return set_


class PS_GGT_window(bpy.types.GizmoGroup):
    bl_idname = 'PS_GGT_window'
    bl_label = 'Studio Window Handles'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'3D', 'PERSISTENT', 'SHOW_MODAL_ALL'}

    @classmethod
    def poll(cls, ctx):
        return _win() is not None and _not_camera_view(ctx)

    def setup(self, ctx):
        def arrow(color, get, set_):
            gz = self.gizmos.new('GIZMO_GT_arrow_3d')
            gz.use_draw_scale = False
            gz.line_width = 3
            gz.scale_basis = 0.22
            gz.color = color
            gz.alpha = 0.92
            gz.color_highlight = (1.0, 1.0, 1.0)
            gz.alpha_highlight = 1.0
            gz.use_draw_modal = True
            gz.target_set_handler('offset', get=get, set=set_)
            return gz
        self.gz_w = arrow(C_ROT, _wg('win_w', 0.5), _ws('win_w', 0.5))
        self.gz_h = arrow(C_ROT, _wg('win_h'), _ws('win_h'))
        self.gz_sill = arrow(C_HEIGHT, _wg('sill'), _ws('sill'))
        self.gz_x = arrow(C_ORBIT, _wg('along'), _ws('along'))

    def draw_prepare(self, ctx):
        from . import room
        r = _win()
        if r is None:
            return
        base, ax, n = room.window_handles(r, ctx.scene)
        p = r.ps
        up = Vector((0.0, 0.0, 1.0))
        inset = n * 0.12

        def mat(origin, direction):
            q = direction.to_track_quat('Z', 'Y')
            return Matrix.Translation(origin) @ q.to_matrix().to_4x4()
        mid = base + up * (p.win_h / 2) + inset
        self.gz_w.matrix_basis = mat(mid, ax)                                   # 从窗中心指到右边缘
        self.gz_h.matrix_basis = mat(base + inset, up)                          # 从窗下沿指到上沿
        self.gz_sill.matrix_basis = mat(base - up * p.sill + inset + ax * (p.win_w / 2 + 0.15), up)   # 从地面指到窗下沿
        wall_mid = base - ax * p.along - up * p.sill + up * 0.05 + inset
        self.gz_x.matrix_basis = mat(wall_mid, ax)                              # 从墙中间沿墙指到窗的位置



# ───────────── 背景布手柄：宽、高、前后、左右 ─────────────
def _bd():
    try:
        r = S.find_root(bpy.context.view_layer.objects.active)
    except Exception:
        return None
    return r if r and r.ps.kind == 'STUDIO' and bpy.context.scene.ps.backdrop in ('PAPER', 'FABRIC', 'TEXTURE') else None


BD_BACK = 2.2      # 背景纸立面离背景原点的距离（geo_backdrop 里的 back）


def _bd_get_w():
    return bpy.context.scene.ps.bd_w / 2


def _bd_set_w(v):
    bpy.context.scene.ps.bd_w = max(0.8, v * 2)


def _bd_get_h():
    return bpy.context.scene.ps.bd_h


def _bd_set_h(v):
    bpy.context.scene.ps.bd_h = max(1.2, v)


def _bd_get_y():
    r = _bd()
    t = S.target_loc_scene(bpy.context.scene)
    return (r.location.y + BD_BACK - t.y) if r else 0.0


def _bd_set_y(v):
    r = _bd()
    if r:
        t = S.target_loc_scene(bpy.context.scene)
        r.location.y = t.y + max(0.5, v) - BD_BACK


def _bd_get_x():
    r = _bd()
    return r.location.x if r else 0.0


def _bd_set_x(v):
    r = _bd()
    if r:
        r.location.x = v


class PS_GGT_backdrop(bpy.types.GizmoGroup):
    bl_idname = 'PS_GGT_backdrop'
    bl_label = 'Studio Backdrop Handles'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'3D', 'PERSISTENT', 'SHOW_MODAL_ALL'}

    @classmethod
    def poll(cls, ctx):
        return _bd() is not None and _not_camera_view(ctx)

    def setup(self, ctx):
        def arrow(color, get, set_):
            gz = self.gizmos.new('GIZMO_GT_arrow_3d')
            gz.use_draw_scale = False
            gz.line_width = 3
            gz.scale_basis = 0.25
            gz.color = color
            gz.alpha = 0.92
            gz.color_highlight = (1.0, 1.0, 1.0)
            gz.alpha_highlight = 1.0
            gz.use_draw_modal = True
            gz.target_set_handler('offset', get=get, set=set_)
            return gz
        self.gz_w = arrow(C_ROT, _bd_get_w, _bd_set_w)
        self.gz_h = arrow(C_ROT, _bd_get_h, _bd_set_h)
        self.gz_y = arrow(C_ORBIT, _bd_get_y, _bd_set_y)
        self.gz_x = arrow(C_ORBIT, _bd_get_x, _bd_set_x)
        gz = self.gizmos.new('GIZMO_GT_button_2d')
        gz.icon = 'X'
        gz.draw_options = {'BACKDROP', 'OUTLINE'}
        gz.scale_basis = 0.13
        gz.color = (0.35, 0.1, 0.1)
        gz.alpha = 0.75
        gz.color_highlight = (0.6, 0.15, 0.15)
        gz.alpha_highlight = 0.95
        gz.target_set_operator('ps.backdrop_remove')
        self.gz_del = gz

    def draw_prepare(self, ctx):
        r = _bd()
        if r is None:
            return
        s = ctx.scene.ps
        M = r.matrix_world
        R = M.to_3x3().normalized()
        xa, ya, za = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), Vector((0, 0, 1))

        def mat(origin, direction):
            q = direction.to_track_quat('Z', 'Y')
            return Matrix.Translation(origin) @ q.to_matrix().to_4x4()
        wall = M @ Vector((0.0, BD_BACK - 0.05, 0.0))
        self.gz_w.matrix_basis = mat(wall + za * (s.bd_h * 0.55), xa)          # 从中间指到右边缘
        self.gz_h.matrix_basis = mat(wall + xa * 0.0, za)                      # 从地面指到上沿
        t = S.target_loc_scene(ctx.scene)
        self.gz_y.matrix_basis = mat(Vector((t.x, t.y, 0.03)), ya)            # 从主体脚下指到背景立面：前后距离
        self.gz_x.matrix_basis = mat(Vector((0.0, (M @ Vector((0, BD_BACK - 0.6, 0))).y, 0.03)), xa)   # 左右
        self.gz_del.matrix_basis = Matrix.Translation(M @ Vector((s.bd_w / 2, BD_BACK - 0.05, s.bd_h + 0.15)))
