# 视口手柄：选中一盏灯 / 一块板 / 相机时出现。颜色避开 Blender 的 X / Y / Z（红 / 绿 / 蓝）：
#   紫色竖箭头：高度                 青绿色横箭头：到主体的距离
#   地面上青绿色左右弧形箭头：绕主体转（地面上淡淡一圈是它走的路线）
#   灯头 / 板子 / 相机旁的白色左右弧形箭头：水平转向；白色上下弧形箭头：俯仰
#     （一拖就自动关掉“对准主体”，从当前朝向接着转）
#   灯口上的黄色弧形箭头：功率，沿着拖一圈 = 10 档
#   器材上方的圆按钮：准心 = 对准主体（亮 = 开）；灯还有开关、单独亮
# 弧形箭头是自定义手柄（PS_GT_arc）：按下后鼠标沿箭头方向拖多远，器材就跟着转多远，没有角度上限；按住 Shift 微调。
import math
import os

import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector

from . import studio as S
from .data import CARDS, FIXTURES, LENSES, MODIFIERS
from .i18n import T

TURN = 2 * math.pi / 10.0  # 功率：沿弧拖一整圈 = 10 档

C_ORBIT = (0.25, 0.86, 0.78)   # 青绿（避开 Blender 选中时的橙色描边和 X/Y/Z 的红绿蓝）
C_HEIGHT = (0.72, 0.5, 1.0)    # 紫
C_ROT = (0.95, 0.93, 0.86)     # 暖白
C_POWER = (1.0, 0.86, 0.22)    # 黄
C_FOLD = (1.0, 0.56, 0.72)     # 粉：V 板折角
C_USE = (0.25, 0.86, 0.42)     # 绿：正在用的那台相机（和选中的橙色描边区分）


def _px(ctx, P):
    """世界坐标 P 处，1 个界面像素相当于多少米（手柄按屏幕大小画，离远离近都一样好抓）。"""
    rv = ctx.region_data
    d = abs((rv.view_matrix @ Vector(P)).z) if rv.is_perspective else 1.0
    return 2.0 * d / max(1e-6, rv.window_matrix[0][0] * ctx.region.width) * ctx.preferences.system.ui_scale


def _tip(context, world, text, dy=30.0):
    """在 3D 手柄旁边画一条说明（屏幕像素坐标）。3D 手柄的 draw() 里当前是视图的 3D 矩阵，这里临时换成像素正交投影。"""
    region = context.region
    p = location_3d_to_region_2d(region, context.region_data, Vector(world))
    if p is None or not text:
        return
    from . import capture as C
    import blf
    u = context.preferences.system.ui_scale
    W, H = float(region.width), float(region.height)
    gpu.matrix.push()
    gpu.matrix.push_projection()
    try:
        gpu.matrix.load_identity()
        gpu.matrix.load_projection_matrix(Matrix(((2 / W, 0, 0, -1), (0, 2 / H, 0, -1), (0, 0, -1, 0), (0, 0, 0, 1))))
        gpu.state.blend_set('ALPHA')
        blf.size(0, 12.5 * u)
        tw, _ = blf.dimensions(0, text)
        pw, ph = tw + 20 * u, 26 * u
        x0 = max(4.0, min(W - pw - 4.0, p.x - pw / 2))
        y0 = max(4.0, min(H - ph - 4.0, p.y + dy * u))
        C._fill_round(x0, y0, pw, ph, ph / 2, (0.07, 0.07, 0.075, 0.94))
        C._text(text, x0 + pw / 2, y0 + 8.5 * u, 12.5 * u, (0.96, 0.96, 0.96, 1.0))
        gpu.state.blend_set('NONE')
    finally:
        gpu.matrix.pop_projection()
        gpu.matrix.pop()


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
                 'init_value', 'init_mouse', 'dir2d', 'ppr', 'last_status', 'tip', 'show')

    def setup(self):
        self.shape = None
        self.shape_sel = None
        self.shape_key = None
        self.label = ''
        self.tip = ''            # 鼠标停上去时的说明（英文原文，画的时候翻译）
        self.show = None         # 可选：把当前数值写成文字的函数（状态栏和拖动时的读数用）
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
        if self.tip and (self.is_highlight or self.is_modal):
            txt = self.show(self.target_get_value('offset')[0]) if (self.is_modal and self.show) else T(self.tip)
            _tip(context, self.matrix_world @ Vector((self.R, 0.0, 0.0)), txt)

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
        if self.show:
            txt = self.show(cur)
        else:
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


# V 板折角：手柄的数值是“每片板从展平往里折了多少”（θ），夹角 = π − 2θ
def _vflat(r):
    return r is not None and r.ps.kind == 'CARD' and CARDS[r.ps.card]['geo'] == 'vflat'


def _get_fold():
    r = _root()
    return (math.pi - r.ps.fold) / 2 if _vflat(r) else 0.0


def _set_fold(v):
    r = _root()
    if _vflat(r) and abs(v - _get_fold()) > 1e-5:
        r.ps.fold = max(0.0, min(math.pi, math.pi - 2.0 * v))


def _fold_text(v):
    return '%s  %.0f°' % (T('Fold'), math.degrees(max(0.0, min(math.pi, math.pi - 2.0 * v))))


# 相机焦距：镜头前面一对黄色前后箭头，往前拖 = 拉长焦距（推近），往后拖 = 变广
_focal0 = [50.0]
_focal_k = [0.005]      # 手柄那里 1 个界面像素 = 多少米（draw_prepare 里更新）：焦距按屏幕上拖了多远算，离远离近手感一样


def _get_focal():
    r = _root()
    _focal0[0] = r.ps.focal if r else 50.0
    return 0.0


def _set_focal(v):
    r = _root()
    if r is None or r.ps.kind != 'CAMERA':
        return
    f = round(min(600.0, max(8.0, _focal0[0] * math.exp(v / max(1e-6, _focal_k[0]) / 150.0))))
    if abs(f - r.ps.focal) > 0.4:
        r.ps.focal = f


def _focal_text():
    r = _root()
    return '%s  %d mm' % (T('Focal Length'), round(r.ps.focal)) if r else ''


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
        # V 板折角：两片板上沿各一对粉色弧形箭头，抓哪一片都行，两片一起开合
        self.gz_fold = [arc(C_FOLD, _get_fold, _set_fold, 'Fold') for _ in range(2)]
        for gz in self.gz_fold:
            gz.tip = 'Fold: open / close the V-flat'
            gz.show = _fold_text
        self.gz_focal = style(self.gizmos.new('PS_GT_slide'), C_POWER, 0.95)
        self.gz_focal.set_shape('move')
        self.gz_focal.tip = 'Focal length: drag forward to zoom in'
        self.gz_focal.show = _focal_text
        self.gz_focal.target_set_handler('offset', get=_get_focal, set=_set_focal)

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

        cam = S.part(r, 'camera') if r.ps.kind == 'CAMERA' else None
        self.gz_focal.hide = cam is None
        if cam is not None:
            cmw = cam.matrix_world
            fwd = -cmw.col[2].xyz.normalized()
            L = LENSES[r.ps.lens]['len'] if r.ps.lens in LENSES else 0.1
            P = cmw.translation + fwd * (L + 0.05)
            k = _px(ctx, P)
            _focal_k[0] = k
            P = P + fwd * (SL_L + 8.0) * k                      # 整对箭头都在镜头前面，不压在镜头上
            vz = ctx.region_data.view_matrix.inverted().col[2].xyz.normalized()
            zz = vz - fwd * vz.dot(fwd)
            zz = zz.normalized() if zz.length > 1e-3 else cmw.col[1].xyz.normalized()
            self.gz_focal.matrix_basis = Matrix.Translation(P) @ Matrix((fwd, zz.cross(fwd), zz)).transposed().to_4x4() @ Matrix.Scale(k, 4)

        card = S.part(r, 'card') if _vflat(r) else None
        for gz in self.gz_fold:
            gz.hide = card is None
        if card is not None:
            cd0 = CARDS[r.ps.card]
            cm = card.matrix_world
            R3 = cm.to_3x3().normalized()
            O = cm @ Vector((0.0, cd0['h'] / 2 + 0.03, 0.0))
            th = (math.pi - r.ps.fold) / 2
            for gz, sgn in zip(self.gz_fold, (1.0, -1.0)):
                X = Vector((sgn * math.cos(th), 0.0, -math.sin(th)))     # 这片板现在指的方向（板自己的坐标）
                Z = Vector((0.0, sgn, 0.0))                              # 合页轴；绕它正转 = 往里合
                gz.matrix_basis = Matrix.Translation(O) @ (R3 @ Matrix((X, Z.cross(X), Z)).transposed()).to_4x4()
                gz.set_arc(cd0['w'] * 0.8, 0.05, 0.07, 0.4, 0.13)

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
BTN_TIPS = {'aim': 'Aim at the subject (click to lock / free)', 'on': 'Light on / off', 'solo': 'Solo: only this light on',
            'swap': 'Swap for another model of the same kind', 'view': 'Look through this camera'}


class PS_GT_rbtn(bpy.types.Gizmo):
    bl_idname = 'PS_GT_rbtn'
    __slots__ = ('pos', 'rad', 'kind', 'on', 'op', 'name', 'hot', 'pending')

    def setup(self):
        self.pos, self.rad, self.kind, self.on, self.op, self.name = (0.0, 0.0), 12.0, 'aim', False, '', ''
        self.hot = False
        self.pending = None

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
        elif self.kind == 'swap':                    # 换型号：上下两支方向相反的箭头 ⇄
            col = (0.92, 0.92, 0.94, 1.0)
            for sy, sx in ((1, 1), (-1, -1)):
                y = cy + sy * 3.4 * u
                C._bar(cx - 6.2 * u, y - w / 2, cx + 6.2 * u, y + w / 2, col)
                C._aa_poly([(cx + sx * 3.4 * u, y - 3.6 * u), (cx + sx * 3.4 * u, y + 3.6 * u), (cx + sx * 8.0 * u, y)], col)
        elif self.kind == 'view':                    # 用这台相机看：一只眼睛（正在用 = 绿）
            col = (*C_USE, 1.0) if self.on else (0.92, 0.92, 0.94, 1.0)
            C._arc(cx, cy - R * 0.546, R * 0.85, w, 40, 140, col)
            C._arc(cx, cy + R * 0.546, R * 0.85, w, 220, 320, col)
            C._fill_circle(cx, cy, R * 0.21, col)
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
        if self.kind == 'swap':             # 弹菜单的按钮：等松开鼠标再弹（按下就弹，松开那一下会落到菜单上）
            self.pending = (context.window, context.area, context.region)
        else:
            self._run()
        return {'RUNNING_MODAL'}

    def _run(self):
        try:
            mod, name = self.op.split('.')
            getattr(getattr(bpy.ops, mod), name)('INVOKE_DEFAULT', name=self.name)
        except Exception as e:
            print('photo_studio: rig button', self.op, e)

    def _popup(self):
        """松开后下一拍再弹菜单：手柄自己的事件处理完了，菜单才收得到后面的鼠标事件。"""
        pend, self.pending = self.pending, None
        if not pend:
            return
        op, name = self.op, self.name

        def later():
            try:
                w, a, r = pend
                mod, nm = op.split('.')
                with bpy.context.temp_override(window=w, area=a, region=r):
                    getattr(getattr(bpy.ops, mod), nm)('INVOKE_DEFAULT', name=name)
            except Exception as e:
                print('photo_studio: rig button', op, e)
            return None
        bpy.app.timers.register(later, first_interval=0.02)

    def modal(self, context, event, tweak):
        if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
            self._popup()
            return {'FINISHED'}
        return {'RUNNING_MODAL'}

    def exit(self, context, cancel):
        if not cancel:
            self._popup()
        else:
            self.pending = None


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
        self.btns = [self.gizmos.new('PS_GT_rbtn') for _ in range(4)]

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
        if r.ps.kind == 'CAMERA':
            specs = [('view', 'ps.cam_use', S.camera_in_use(ctx.scene, r))] + specs
        if is_light:
            specs += [('on', 'ps.toggle', r.ps.enabled), ('solo', 'ps.solo', solo)]
        if r.ps.kind in ('LIGHT', 'CARD'):
            specs += [('swap', 'ps.swap_menu', False)]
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
_handle2 = [None]


def _used_cam(ctx):
    """要标出来的“在用”相机：场景里有两台以上相机时才标（只有一台没什么好区分的）。"""
    try:
        sc = ctx.scene
        cams = S.roots(sc, 'CAMERA')
        if len(cams) < 2:
            return None
        return next((c for c in cams if S.camera_in_use(sc, c)), None)
    except Exception:
        return None


def _draw_used():
    """正在用的相机：脚下一圈绿环（3D）。不换材质，渲染预览不会因此重新开始算。"""
    ctx = bpy.context
    rv = ctx.region_data
    if rv is None or rv.view_perspective == 'CAMERA':
        return
    c = _used_cam(ctx)
    if c is None:
        return
    loc = c.matrix_world.translation
    rad = min(0.5, 0.2 + c.ps.height * 0.2) + 0.09
    n = 72
    pts = []
    for i in range(n):
        for j in (i, i + 1):
            a = 2 * math.pi * j / n
            pts.append((loc.x + rad * math.cos(a), loc.y + rad * math.sin(a), 0.015))
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    b = batch_for_shader(sh, 'LINES', {'pos': pts})
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    sh.bind()
    sh.uniform_float('viewportSize', gpu.state.viewport_get()[2:])
    sh.uniform_float('lineWidth', 3.0 * ctx.preferences.system.ui_scale)
    sh.uniform_float('color', (*C_USE, 0.95))
    b.draw(sh)
    gpu.state.blend_set('NONE')


def _draw_used_tag():
    """正在用的相机头顶一个绿色小标签（屏幕像素）。"""
    ctx = bpy.context
    rv = ctx.region_data
    if rv is None or rv.view_perspective == 'CAMERA':
        return
    c = _used_cam(ctx)
    if c is None:
        return
    from . import capture as C
    import blf
    p = location_3d_to_region_2d(ctx.region, rv, c.matrix_world.translation + Vector((0, 0, c.ps.height + 0.12)))
    if p is None:
        return
    u = ctx.preferences.system.ui_scale
    txt = T('In Use')
    blf.size(0, 11.5 * u)
    tw, _ = blf.dimensions(0, txt)
    pw, ph = tw + 30 * u, 22 * u
    x0, y0 = round(p.x - pw / 2), round(p.y + 4 * u)
    if S.find_root(ctx.view_layer.objects.active) == c:      # 选中时右上有一排按钮、按钮上方会出说明：标签让到按钮右边同一排
        q = location_3d_to_region_2d(ctx.region, rv, S.pivot_world(c) + Vector((0, 0, 0.05 + 0.22)))
        if q is not None:
            x0, y0 = round(q.x + 30 * u + 33 * u * 2 - 5 * u), round(q.y - ph / 2)      # 两个按钮的右边（左边是镜头前的焦距箭头，不能挡）
    gpu.state.blend_set('ALPHA')
    C._fill_round(x0, y0, pw, ph, ph / 2, (0.05, 0.16, 0.08, 0.92))
    C._fill_circle(x0 + 11 * u, y0 + ph / 2, 3.6 * u, (*C_USE, 1.0))
    C._text(txt, x0 + pw / 2 + 6 * u, y0 + 6.6 * u, 11.5 * u, (0.80, 1.0, 0.84, 1.0))
    gpu.state.blend_set('NONE')


def _draw():
    try:
        _draw_used()
    except Exception as e:
        print('photo_studio: used camera', e)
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
        _handle2[0] = bpy.types.SpaceView3D.draw_handler_add(_draw_used_tag, (), 'WINDOW', 'POST_PIXEL')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
    if _handle2[0] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle2[0], 'WINDOW')
        _handle2[0] = None



# ───────────── 窗户手柄 v2（2026-12-06 重做）─────────────
# 以前是四支 Blender 自带的长箭头（宽、高各一支暖白，窗台高度紫，沿墙位置青绿），都从别处老远伸过来，看不出各管什么。
# 现在全部贴在它管的地方，按屏幕像素画（离远离近一样大），鼠标停上去有一句说明，拖动时旁边显示读数：
#   窗户正中：青绿色 ← → = 沿墙左右挪；紫色 ↑ ↓ = 整扇上下挪（窗台高度）
#   四条边的中点：暖白色“抓手”（一道短杠 + 两侧小三角）= 拖这条边改宽 / 高，对面那条边不动
def _win():
    try:
        r = S.find_root(bpy.context.view_layer.objects.active)
    except Exception:
        return None
    return r if r and r.ps.kind == 'WINDOW' else None


def _win_room(r):
    """这面墙的长度和层高。"""
    from . import room
    sc = bpy.context.scene
    return room._wall_frame(sc, r.ps.wall)[3], room.room_dims(sc)[2]


def _win_apply(r, **kw):
    """一次改几个数，只刷新一遍（拖一条边要同时改宽度和位置）。"""
    with S.Lock():
        for k, v in kw.items():
            setattr(r.ps, k, v)
    S.refresh(r, bpy.context.scene, True)


def _win_get(which):
    def get():
        r = _win()
        if r is None:
            return 0.0
        p = r.ps
        return {'x': p.along, 'z': p.sill, 'right': p.along + p.win_w / 2, 'left': p.along - p.win_w / 2,
                'top': p.sill + p.win_h, 'bottom': p.sill}[which]
    return get


def _win_set(which):
    def set_(v):
        r = _win()
        if r is None or abs(v - _win_get(which)()) < 1e-5:
            return
        p = r.ps
        L, H = _win_room(r)
        if which == 'x':
            _win_apply(r, along=v)
        elif which == 'z':
            _win_apply(r, sill=max(0.0, v))
        elif which == 'right':                       # 左边不动
            left = p.along - p.win_w / 2
            w = max(0.3, min(v, L / 2 - 0.1) - left)
            _win_apply(r, win_w=w, along=left + w / 2)
        elif which == 'left':                        # 右边不动
            right = p.along + p.win_w / 2
            w = max(0.3, right - max(v, -L / 2 + 0.1))
            _win_apply(r, win_w=w, along=right - w / 2)
        elif which == 'top':                         # 窗台不动
            _win_apply(r, win_h=max(0.3, min(v, H - 0.05) - p.sill))
        else:                                        # 下边：上沿不动
            top = p.sill + p.win_h
            z = max(0.0, min(v, top - 0.3))
            _win_apply(r, sill=z, win_h=top - z)
    return set_


def _win_text(which):
    def text(_v=None):
        r = _win()
        if r is None:
            return ''
        p = r.ps
        if which == 'x':
            return '%s  %+.2f m' % (T('Along the Wall'), p.along)
        if which == 'z':
            return '%s  %.2f m' % (T('Sill Height'), p.sill)
        if which in ('left', 'right'):
            return '%s  %.2f m' % (T('Width'), p.win_w)
        if which == 'top':
            return '%s  %.2f m' % (T('Height'), p.win_h)
        return '%s  %.2f m   %s  %.2f m' % (T('Sill Height'), p.sill, T('Height'), p.win_h)
    return text


WIN_TIPS = {'x': 'Slide along the wall', 'z': 'Raise / lower the window (sill height)',
            'left': 'Drag this edge: width', 'right': 'Drag this edge: width',
            'top': 'Drag this edge: height', 'bottom': 'Drag this edge: sill and height'}

# 形状都画在本地 XY 平面，单位是界面像素，本地 X = 拖动方向
SL_R0, SL_L = 9.0, 36.0            # 正中的箭头：离中心多远起、到多远止


def _shape_move(fat=False):
    """从中心朝两头的一对直箭头（中间留空，横竖两对十字交叉时不打架）。"""
    tris = []
    if fat:
        for s in (1, -1):
            tris += _rect(min(s * (SL_R0 - 1), s * (SL_L + 8)), -11, max(s * (SL_R0 - 1), s * (SL_L + 8)), 11)
        return tris
    t, hl, hw = 2.4, 13.0, 8.0
    for s in (1, -1):
        tris += _rect(min(s * SL_R0, s * (SL_L - hl)), -t, max(s * SL_R0, s * (SL_L - hl)), t)
        tris += [(s * (SL_L - hl), -hw, 0), (s * (SL_L - hl), hw, 0), (s * SL_L, 0, 0)]
    return tris


def _shape_grip(fat=False):
    """边上的抓手：沿着边的一道短杠，两侧各一个小三角指向能拖的方向。"""
    if fat:
        return _rect(-17, -22, 17, 22)
    tris = _rect(-2.8, -17, 2.8, 17)
    for s in (1, -1):
        tris += [(s * 6.5, -5.5, 0), (s * 6.5, 5.5, 0), (s * 13.5, 0, 0)]
    return tris


class PS_GT_slide(bpy.types.Gizmo):
    """沿一条直线拖的手柄（本地 X 方向）：鼠标沿这个方向在屏幕上拖多远，数值就按实际距离（米）变多少。Shift 微调。"""
    bl_idname = 'PS_GT_slide'
    bl_target_properties = ({'id': 'offset', 'type': 'FLOAT', 'array_length': 1},)
    __slots__ = ('shape', 'shape_sel', 'tip', 'show', 'init_value', 'init_mouse', 'dir2d', 'ppm', 'last_status')

    def setup(self):
        self.shape = None
        self.shape_sel = None
        self.tip = ''
        self.show = None

    def set_shape(self, kind):
        fn = _shape_move if kind == 'move' else _shape_grip
        self.shape = self.new_custom_shape('TRIS', fn())
        self.shape_sel = self.new_custom_shape('TRIS', fn(True))

    def draw(self, context):
        if self.shape is not None:
            self.draw_custom_shape(self.shape)
        if self.is_modal and self.show:
            _tip(context, self.matrix_world.translation, self.show())
        elif self.is_highlight and self.tip:
            _tip(context, self.matrix_world.translation, T(self.tip))

    def draw_select(self, context, select_id):
        if self.shape_sel is not None:
            self.draw_custom_shape(self.shape_sel, select_id=select_id)

    def invoke(self, context, event):
        self.init_value = self.target_get_value('offset')[0]
        self.init_mouse = Vector((event.mouse_region_x, event.mouse_region_y))
        self.last_status = None
        M = self.matrix_world
        P = M.translation
        ax = M.col[0].xyz.normalized()
        p0 = location_3d_to_region_2d(context.region, context.region_data, P)
        p1 = location_3d_to_region_2d(context.region, context.region_data, P + ax * 0.1)
        if p0 is None or p1 is None or (p1 - p0).length < 0.5:
            self.dir2d, self.ppm = Vector((1.0, 0.0)), 200.0
        else:
            d = p1 - p0
            self.dir2d, self.ppm = d.normalized(), max(25.0, d.length / 0.1)   # 这条线几乎正对镜头时别太灵敏
        return {'RUNNING_MODAL'}

    def modal(self, context, event, tweak):
        m = Vector((event.mouse_region_x, event.mouse_region_y)) - self.init_mouse
        delta = m.dot(self.dir2d) / self.ppm
        if 'PRECISE' in tweak:
            delta *= 0.2
        self.target_set_value('offset', [self.init_value + delta])
        context.area.tag_redraw()
        line = '%s      ⇧ %s      %s' % (self.show() if self.show else '', T('Fine'), T('Right-click: Cancel'))   # 只能用纯文字，见 PS_GT_arc.modal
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
        def slide(which, color, kind):
            gz = self.gizmos.new(PS_GT_slide.bl_idname)
            gz.use_draw_scale = False
            gz.color = color
            gz.alpha = 0.95
            gz.color_highlight = (1.0, 1.0, 1.0)
            gz.alpha_highlight = 1.0
            gz.use_draw_modal = True
            gz.set_shape(kind)
            gz.tip = WIN_TIPS[which]
            gz.show = _win_text(which)
            gz.target_set_handler('offset', get=_win_get(which), set=_win_set(which))
            return gz
        self.gz = {'x': slide('x', C_ORBIT, 'move'), 'z': slide('z', C_HEIGHT, 'move')}
        for which in ('left', 'right', 'top', 'bottom'):
            self.gz[which] = slide(which, C_ROT, 'grip')

    def draw_prepare(self, ctx):
        from . import room
        r = _win()
        if r is None:
            return
        base, ax, n = room.window_handles(r, ctx.scene)      # 窗下沿中点、沿墙方向、朝屋里方向
        p = r.ps
        up = Vector((0.0, 0.0, 1.0))
        inset = n * 0.12                                     # 手柄浮在窗框和纱帘前面一点
        c = base + up * (p.win_h / 2) + inset

        def put(which, pos, xdir, ydir):
            k = _px(ctx, pos)
            M = Matrix((xdir, ydir, xdir.cross(ydir))).transposed().to_4x4()
            self.gz[which].matrix_basis = Matrix.Translation(pos) @ M @ Matrix.Scale(k, 4)
        put('x', c, ax, up)
        put('z', c, up, ax)
        put('right', c + ax * (p.win_w / 2), ax, up)
        put('left', c - ax * (p.win_w / 2), ax, up)
        put('top', base + up * p.win_h + inset, up, ax)
        put('bottom', base + inset, up, ax)



# ───────────── 房间的墙：点中一面墙 → 四面墙各一个青绿 ←→ 手柄（拖 = 这面墙往外 / 往里挪），紫色 ↑↓ = 层高 ─────────────
# 2026-12-06 用户：“整个房子前后左右的墙应该可以移动，我想把它延长，跟窗户一样的设置”。
# 拖的是墙离主体（原点）的距离；对面的墙不动，别的墙上的窗户留在原地。
def _room_wall():
    try:
        ob = bpy.context.view_layer.objects.active
    except Exception:
        return None
    if ob is None or not str(ob.get('ps_part', '')).startswith('wall_'):
        return None
    r = S.find_root(ob)
    return (r, ob['ps_part'][5:]) if r and r.ps.kind == 'ROOM' else None


WALL_PROP = {'E': 'room_wall_e', 'W': 'room_wall_w', 'N': 'room_wall_n', 'S': 'room_wall_s'}


def _wall_dist(key):
    from . import room
    x0, x1, y0, y1 = room.room_box(bpy.context.scene)
    return {'E': x1, 'W': -x0, 'N': y1, 'S': -y0}[key]


def _reselect_wall(key):
    """重建房间后墙是新对象：把选中和激活还给同一面墙，手柄才不会在拖动中消失。"""
    rs = S.roots(bpy.context.scene, 'ROOM')
    if not rs:
        return
    ob = S.part(rs[0], 'wall_' + key)
    if ob is not None:
        try:
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
        except Exception:
            pass


def _wall_get(key):
    def get():
        return _wall_dist(key) if key != 'H' else _room_h()
    return get


def _room_h():
    from . import room
    return room.room_dims(bpy.context.scene)[2]


def _wall_set(key):
    def set_(v):
        cur = _wall_get(key)()
        if abs(v - cur) < 0.005:
            return
        hit = _room_wall()
        act = hit[1] if hit else key
        sc = bpy.context.scene
        if key == 'H':
            sc.ps.room_height = max(2.6, min(12.0, v))
        else:
            setattr(sc.ps, WALL_PROP[key], max(0.5, min(60.0, v)))   # 主体（原点）至少留在墙里 0.5 米
        _reselect_wall(act if act != 'H' else 'N')
    return set_


def _wall_text(key):
    def text(_v=None):
        from . import room
        w, d, h = room.room_dims(bpy.context.scene)[:3]
        if key == 'H':
            return '%s  %.2f m' % (T('Ceiling Height'), h)
        return '%.2f × %.2f m' % (w, d)
    return text


class PS_GGT_room(bpy.types.GizmoGroup):
    bl_idname = 'PS_GGT_room'
    bl_label = 'Studio Room Wall Handles'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'3D', 'PERSISTENT', 'SHOW_MODAL_ALL'}

    @classmethod
    def poll(cls, ctx):
        return _room_wall() is not None and _not_camera_view(ctx)

    def setup(self, ctx):
        def slide(key, color, kind, tip):
            gz = self.gizmos.new(PS_GT_slide.bl_idname)
            gz.use_draw_scale = False
            gz.color = color
            gz.alpha = 0.95
            gz.color_highlight = (1.0, 1.0, 1.0)
            gz.alpha_highlight = 1.0
            gz.use_draw_modal = True
            gz.set_shape(kind)
            gz.tip = tip
            gz.show = _wall_text(key)
            gz.target_set_handler('offset', get=_wall_get(key), set=_wall_set(key))
            return gz
        self.gz = {k: slide(k, C_ORBIT, 'move', 'Drag this wall: move it in / out') for k in 'EWNS'}
        self.gz['H'] = slide('H', C_HEIGHT, 'grip', 'Drag: ceiling height')

    def draw_prepare(self, ctx):
        from . import room
        hit = _room_wall()
        if hit is None:
            return
        if os.environ.get('PS_DEBUG') and not getattr(PS_GGT_room, '_dbg', False):
            PS_GGT_room._dbg = True
            print('PS_DEBUG 挪墙手柄 draw_prepare', hit[1], [tuple(round(x, 2) for x in self.gz[k].matrix_basis.translation) for k in 'EWNSH'])
        sc = ctx.scene
        h = room.room_dims(sc)[2]
        up = Vector((0.0, 0.0, 1.0))
        for k in 'EWNS':
            o, ax, n, L = room._wall_frame(sc, k)
            pos = o + up * min(1.6, h * 0.4) + n * 0.15            # 墙面中间、视线高度，浮在墙前一点
            out = -n                                               # 本地 X = 往外 = 数值变大
            k_ = _px(ctx, pos)
            M = Matrix((out, up, out.cross(up))).transposed().to_4x4()
            self.gz[k].matrix_basis = Matrix.Translation(pos) @ M @ Matrix.Scale(k_, 4)
        o, ax, n, L = room._wall_frame(sc, hit[1])
        pos = o + up * (h - 0.25) + n * 0.15
        k_ = _px(ctx, pos)
        M = Matrix((up, ax, up.cross(ax))).transposed().to_4x4()
        self.gz['H'].matrix_basis = Matrix.Translation(pos) @ M @ Matrix.Scale(k_, 4)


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
