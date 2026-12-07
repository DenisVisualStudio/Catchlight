# 悬浮拍摄控制条：参考 Lightroom Classic 联机拍摄条和 Capture One 的相机工具。
# 浮在“相机取景”视图的底部中间，独立于侧栏：机身 / 镜头、快门、光圈、ISO、白平衡（◀ ▶ 每次 1/3 档），
# 测光表指针（主光相对当前曝光差几档），右边一个大快门按钮。文字用 blf 画，按钮用 2D 手柄。
import math
import time

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix

from . import shoot
from . import studio as S
from .data import BODIES, LENSES
from .i18n import T

_handle = None


def _ui():
    p = bpy.context.preferences.system
    return p.ui_scale          # ui_scale 已经包含了高分屏倍数和用户的界面缩放；再乘 pixel_size 就放大了两遍（高分屏上东西大一倍）


def active(ctx):
    sc = ctx.scene
    rv = ctx.region_data
    return (getattr(sc, 'ps', None) is not None and sc.ps.capture_bar and sc.camera is not None
            and rv is not None and rv.view_perspective == 'CAMERA' and S.camera_root(sc) is not None)


CELLS = ('aspect', 'ss_sel', 'f_sel', 'iso_sel', 'wb')


def layout(region):
    """控制条各部分的位置（像素）。返回 dict：bar=(x, y, w, h)，cells=[(key, cx)]，shutter=(cx, cy, r)，meter=(x0, x1, cy)。
    字和间距都偏大、圆角大：很多用的人不熟 Blender，要一眼看得清、点得中。"""
    u0 = _ui()
    design = (168 + 116 * len(CELLS) + 156 + 84 + 24) * u0
    u = u0 * min(1.0, (region.width - 24 * u0) / design)      # 视图窄时整条等比缩小，不会挤出去
    h = 78 * u
    cell = 116 * u
    cam_w = 168 * u
    meter_w = 156 * u
    shut = 84 * u
    w = cam_w + cell * len(CELLS) + meter_w + shut + 24 * u
    x = (region.width - w) / 2
    y = 18 * u
    cells = []
    cx = x + cam_w
    for key in CELLS:
        cells.append((key, cx + cell / 2))
        cx += cell
    meter = (cx + 16 * u, cx + meter_w - 16 * u, y + h * 0.42)
    cx += meter_w
    shutter = (cx + shut / 2, y + h / 2, 28 * u)
    return dict(bar=(x, y, w, h), cells=cells, meter=meter, shutter=shutter, u=u, cam_w=cam_w, cell=cell)


def cam_rects(L):
    """拍摄条最左一格：上行机身、下行镜头，各是一个点击区域（点一下弹出型号菜单）。"""
    u = L['u']
    x, y, w, h = L['bar']
    cw = L['cam_w'] - 16 * u
    return (x + 10 * u, y + h * 0.5, cw, h * 0.42), (x + 10 * u, y + 6 * u, cw, h * 0.44)


def value_rect(L, key):
    """某一格中间数值的点击区域（左右小箭头之间）。"""
    u = L['u']
    x, y, w, h = L['bar']
    cx = dict(L['cells'])[key]
    return (cx - 30 * u, y + 6 * u, 60 * u, h - 12 * u)


def orient_rect(L):
    """画幅那一格中间（数值 + 小图标）的点击区域：点一下横拍 ↔ 竖拍。"""
    u = L['u']
    x, y, w, h = L['bar']
    cx = dict(L['cells'])['aspect']
    return (cx - 30 * u, y + 6 * u, 60 * u, h - 12 * u)


def _tris_round(x, y, w, h, r, n=8):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    c = (x + w / 2, y + h / 2)
    tris = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        tris += [c, p, q]
    return tris


def _aa_poly(pts, color, feather=None):
    """抗锯齿地填一个凸多边形：实心部分外面加一圈约 1 像素、透明度渐变到 0 的羽化边。
    （直接用三角形填，圆和圆角的边缘是一格一格的锯齿——用户反馈快门按钮锯齿严重。）"""
    n = len(pts)
    if n < 3:
        return
    f = feather if feather is not None else 1.1 * bpy.context.preferences.system.pixel_size
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    inner, outer = [], []
    for i in range(n):
        ax, ay = pts[i - 1]; bx, by = pts[i]; dx, dy = pts[(i + 1) % n]
        n1 = (by - ay, ax - bx); n2 = (dy - by, bx - dx)
        nx, ny = n1[0] + n2[0], n1[1] + n2[1]
        L = math.hypot(nx, ny) or 1.0
        nx, ny = nx / L, ny / L
        if nx * (bx - cx) + ny * (by - cy) < 0:
            nx, ny = -nx, -ny
        inner.append((bx - nx * f * 0.5, by - ny * f * 0.5))
        outer.append((bx + nx * f * 0.5, by + ny * f * 0.5))
    clear = (color[0], color[1], color[2], 0.0)
    pos, col = [], []
    for i in range(n):
        j = (i + 1) % n
        pos += [(cx, cy), inner[i], inner[j]]; col += [color, color, color]
        pos += [inner[i], outer[i], outer[j], inner[i], outer[j], inner[j]]; col += [color, clear, clear, color, clear, color]
    sh = gpu.shader.from_builtin('SMOOTH_COLOR')
    b = batch_for_shader(sh, 'TRIS', {'pos': pos, 'color': col})
    sh.bind()
    b.draw(sh)


def _round_pts(x, y, w, h, r, n=10):
    r = max(0.0, min(r, w / 2, h / 2))
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _fill_round(x, y, w, h, r, color, n=10):
    _aa_poly(_round_pts(x, y, w, h, r, n), color)


def _fill_circle(cx, cy, r, color, n=72):
    _aa_poly([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)], color)


def _ring(cx, cy, r, width, color, n=96):
    """抗锯齿的圆环（快门外圈）：内外两侧各一圈羽化。"""
    f = 1.1 * bpy.context.preferences.system.pixel_size
    clear = (color[0], color[1], color[2], 0.0)
    radii = ((r - width / 2 - f / 2, clear), (r - width / 2 + f / 2, color), (r + width / 2 - f / 2, color), (r + width / 2 + f / 2, clear))
    pos, col = [], []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for (r0, c0), (r1, c1) in zip(radii, radii[1:]):
            p = [(cx + rr * math.cos(a), cy + rr * math.sin(a)) for rr in (r0, r1) for a in (a0, a1)]
            pos += [p[0], p[2], p[3], p[0], p[3], p[1]]; col += [c0, c1, c1, c0, c1, c0]
    sh = gpu.shader.from_builtin('SMOOTH_COLOR')
    b = batch_for_shader(sh, 'TRIS', {'pos': pos, 'color': col})
    sh.bind()
    b.draw(sh)


def _arc(cx, cy, r, width, a0, a1, color, n=64):
    """抗锯齿的一段圆弧（角度用度，逆时针）。"""
    f = 1.1 * bpy.context.preferences.system.pixel_size
    clear = (color[0], color[1], color[2], 0.0)
    radii = ((r - width / 2 - f / 2, clear), (r - width / 2 + f / 2, color), (r + width / 2 - f / 2, color), (r + width / 2 + f / 2, clear))
    pos, col = [], []
    for i in range(n):
        b0, b1 = math.radians(a0 + (a1 - a0) * i / n), math.radians(a0 + (a1 - a0) * (i + 1) / n)
        for (r0, c0), (r1, c1) in zip(radii, radii[1:]):
            p = [(cx + rr * math.cos(a), cy + rr * math.sin(a)) for rr in (r0, r1) for a in (b0, b1)]
            pos += [p[0], p[2], p[3], p[0], p[3], p[1]]; col += [c0, c1, c1, c0, c1, c0]
    sh = gpu.shader.from_builtin('SMOOTH_COLOR')
    b = batch_for_shader(sh, 'TRIS', {'pos': pos, 'color': col})
    sh.bind()
    b.draw(sh)


def _bar(x0, y0, x1, y1, color):
    """抗锯齿的小横条 / 竖条（两端圆头）。"""
    _aa_poly(_round_pts(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), min(abs(x1 - x0), abs(y1 - y0)) / 2, 5), color)


def _fill(tris, color):
    sh = gpu.shader.from_builtin('UNIFORM_COLOR')
    b = batch_for_shader(sh, 'TRIS', {'pos': tris})
    sh.bind()
    sh.uniform_float('color', color)
    b.draw(sh)


def _line(pts, color, width=1.5):
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    b = batch_for_shader(sh, 'LINES', {'pos': [(x, y, 0) for x, y in pts]})
    sh.bind()
    sh.uniform_float('viewportSize', gpu.state.viewport_get()[2:])
    sh.uniform_float('lineWidth', width)
    sh.uniform_float('color', color)
    b.draw(sh)


def _text(s, x, y, size, color, center=True):
    f = 0
    blf.size(f, size)
    w, _ = blf.dimensions(f, s)
    blf.position(f, x - w / 2 if center else x, y, 0)
    blf.color(f, *color)
    blf.draw(f, s)


def meter_stops(sc):
    """测光表：最亮那盏开着的灯在主体处的测光值，相对相机当前光圈 / ISO 差几档（+ = 过曝）。"""
    r = S.camera_root(sc)
    vals = [S.meter(o, sc) for o in S.roots(sc, 'LIGHT') if o.ps.enabled]
    if not r or not vals:
        return None
    return 2 * math.log2(max(vals) / r.ps.fstop)


def draw():
    ctx = bpy.context
    if not active(ctx):
        return
    sc = ctx.scene
    r = S.camera_root(sc)
    p = r.ps
    L = layout(ctx.region)
    u = L['u']
    x, y, w, h = L['bar']
    gpu.state.blend_set('ALPHA')
    _fill_round(x, y, w, h, 24 * u, (0.07, 0.07, 0.075, 0.9), n=14)
    # 分隔线
    half = L['cell'] / 2
    seps = [x + L['cam_w']] + [cx + half for _, cx in L['cells']]
    seps.append(L['meter'][1] + 16 * u)
    for sx in seps:
        _line([(sx, y + 16 * u), (sx, y + h - 16 * u)], (1, 1, 1, 0.08), 1.0)
    lab = (0.66, 0.66, 0.68, 1.0)
    val = (0.96, 0.96, 0.96, 1.0)
    # 机身 / 镜头
    _text(BODIES[p.body]['name'], x + 24 * u, y + h * 0.56, 15 * u, val, center=False)
    _text('%s  ·  %g mm' % (LENSES[p.lens]['name'].split(' ')[-1], p.focal), x + 24 * u, y + h * 0.25, 12.5 * u, lab,
          center=False)
    for (rx, ry, rw, rh) in cam_rects(L):                 # ▾：机身 / 镜头可以点开换型号
        tx, ty, k = rx + rw - 8 * u, ry + rh * 0.5, 4.2 * u
        _fill([(tx - k, ty + k * 0.5), (tx + k, ty + k * 0.5), (tx, ty - k * 0.7)], (0.62, 0.62, 0.64, 1.0))
    # 画幅、快门、光圈、ISO、白平衡
    names = {'aspect': T('Aspect'), 'ss_sel': T('Shutter'), 'f_sel': T('Aperture'), 'iso_sel': 'ISO', 'wb': T('White Balance')}
    vals = {'aspect': S.aspect_label(p), 'ss_sel': ('1/%d' % p.shutter) if p.shutter > 1 else '1"', 'f_sel': 'f/%g' % round(p.fstop, 1),
            'iso_sel': '%d' % p.iso, 'wb': '%d K' % p.wb}
    for key, cx in L['cells']:
        name = names[key].upper() if names[key].isascii() else names[key]
        if key == 'aspect':                      # 标签左边画一个小方框：横着 = 横拍，竖着 = 竖拍（点中间切换）
            cw_, ch_ = S.sensor_crop(p)
            k = 11 * u / max(cw_, ch_)
            iw, ih = (ch_ * k, cw_ * k) if p.portrait else (cw_ * k, ch_ * k)
            blf.size(0, 11.5 * u)
            tw, _ = blf.dimensions(0, name)
            ix, iy = cx - (tw + iw + 6 * u) / 2, y + h - 19 * u - ih / 2 + 4 * u
            _line([(ix, iy), (ix + iw, iy), (ix + iw, iy), (ix + iw, iy + ih), (ix + iw, iy + ih), (ix, iy + ih),
                   (ix, iy + ih), (ix, iy)], (0.95, 0.82, 0.3, 1.0), 1.6)
            _text(name, ix + iw + 6 * u, y + h - 23 * u, 11.5 * u, lab, center=False)
        else:
            _text(name, cx, y + h - 23 * u, 11.5 * u, lab)
        _text(vals[key], cx, y + h * 0.25, 21 * u, val)
    hss = S.hss_factor(sc)
    if hss < 0.999:
        cx = dict(L['cells'])['ss_sel']
        _text('HSS %.1f' % math.log2(hss), cx, y + 5 * u, 10 * u, (1.0, 0.6, 0.25, 1.0))
    # 测光表：−3 … +3，每 1/3 档一个小刻度
    x0, x1, cy = L['meter']
    _text(T('Meter'), (x0 + x1) / 2, y + h - 23 * u, 11.5 * u, lab)
    ticks = []
    for i in range(-9, 10):
        tx = x0 + (x1 - x0) * (i + 9) / 18
        hh = (7 if i % 3 == 0 else 3.5) * u
        ticks += [(tx, cy), (tx, cy + hh)]
    _line(ticks, (0.85, 0.85, 0.85, 0.9), 1.2)
    for i, t in ((-9, '-3'), (0, '0'), (9, '+3')):
        _text(t, x0 + (x1 - x0) * (i + 9) / 18, cy - 15 * u, 10.5 * u, lab)
    d = meter_stops(sc)
    if d is not None:
        k = max(-3.2, min(3.2, d))
        px = x0 + (x1 - x0) * (k + 3) / 6
        col = (1.0, 0.82, 0.25, 1.0) if abs(d) <= 1 / 3 + 1e-3 else (1.0, 0.35, 0.3, 1.0) if abs(d) > 3 else (0.95, 0.95, 0.95, 1.0)
        _fill([(px, cy + 9 * u), (px - 5 * u, cy + 17 * u), (px + 5 * u, cy + 17 * u)], col)
        _text('%+.1f' % d, px, y + 5 * u, 10.5 * u, col)
    # ◀ ▶ 小箭头（点击区域见 arrow_rects）
    tri = []
    for key, d, (ax, ay, aw, ah) in arrow_rects(L):
        cx, cy, k = ax + aw / 2, y + h * 0.33, 5.5 * u
        if d < 0:
            tri += [(cx - k * 0.7, cy), (cx + k * 0.5, cy + k), (cx + k * 0.5, cy - k)]
        else:
            tri += [(cx + k * 0.7, cy), (cx - k * 0.5, cy + k), (cx - k * 0.5, cy - k)]
    _fill(tri, (0.62, 0.62, 0.64, 1.0))
    # 快门按钮：实心圆 + 外圈
    sx, sy, sr = L['shutter']
    _fill_circle(sx, sy, sr - 2 * u, (0.9, 0.9, 0.9, 1.0) if not shoot.busy() else (0.95, 0.8, 0.35, 1.0))
    _ring(sx, sy, sr + 4 * u, 2.2 * u, (0.85, 0.85, 0.85, 0.9))
    _draw_strip(sc, L)
    # 快门闪白：按下的一瞬间整个取景画面白一下，像真按了快门
    a = shoot.flash_alpha()
    if a > 0:
        rw, rh = ctx.region.width, ctx.region.height
        _fill([(0, 0), (rw, 0), (rw, rh), (0, 0), (rw, rh), (0, rh)], (1, 1, 1, 0.55 * a))
    gpu.state.blend_set('NONE')


STRIP_N = 6


def strip_layout(L, lst):
    """胶片条：拍摄条上方，最新的一张靠右（离快门最近）。返回 [(shot, x, y, w, h)]。"""
    u = L['u']
    x, y, w, h = L['bar']
    th = 50 * u
    gap = 6 * u
    out = []
    right = x + w
    for sh in reversed(lst[-STRIP_N:]):
        tw0, th0 = shoot.thumb_size(sh['thumb'])
        tw = th * (tw0 / max(1, th0))
        tw = max(th * 0.6, min(th * 1.8, tw))
        right_x = right - tw
        out.append((sh, right_x, y + h + 8 * u, tw, th))
        right = right_x - gap
    return out


def _draw_strip(sc, L):
    lst = shoot.shots(sc)
    if not lst:
        return
    u = L['u']
    tiles = strip_layout(L, lst)
    sh_img = gpu.shader.from_builtin('IMAGE')
    for sh, x, y, w, h in tiles:
        _fill_round(x - 2 * u, y - 2 * u, w + 4 * u, h + 4 * u, 7 * u, (0.07, 0.07, 0.075, 0.88))
        st = sh['status']
        tex = shoot.thumb_texture(sh['thumb']) if st == 'DONE' else None
        if tex is not None:
            b = batch_for_shader(sh_img, 'TRI_FAN', {'pos': [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                                                     'texCoord': [(0, 0), (1, 0), (1, 1), (0, 1)]})
            sh_img.bind()
            sh_img.uniform_sampler('image', tex)
            b.draw(sh_img)
        else:
            _fill_round(x, y, w, h, 3 * u, (0.16, 0.16, 0.17, 1.0))
            lab = (0.7, 0.7, 0.72, 1.0)
            if st == 'RENDERING':
                pr = shoot.progress(sh['name'])
                _fill_round(x + 6 * u, y + 8 * u, (w - 12 * u), 4 * u, 2 * u, (0.3, 0.3, 0.32, 1.0))
                _fill_round(x + 6 * u, y + 8 * u, max(4 * u, (w - 12 * u) * pr), 4 * u, 2 * u, (1.0, 0.82, 0.25, 1.0))
                _text('%d%%' % round(pr * 100), x + w / 2, y + h * 0.5, 10 * u, (0.95, 0.95, 0.95, 1.0))
            elif st == 'QUEUED':
                _text(T('Queued'), x + w / 2, y + h * 0.45, 9 * u, lab)
            elif st == 'DONE':
                _text('…', x + w / 2, y + h * 0.45, 10 * u, lab)
            else:
                _text(T('Failed') if st == 'FAILED' else T('Cancelled'), x + w / 2, y + h * 0.45, 9 * u, (1.0, 0.45, 0.4, 1.0))
        if sh.get('star'):
            _text('★', x + w - 8 * u, y + h - 13 * u, 11 * u, (1.0, 0.82, 0.25, 1.0))
        _text(sh['name'][-4:], x + 4 * u, y + h - 11 * u, 8 * u, (1, 1, 1, 0.85), center=False)
    # 张数
    done, waiting = shoot.status_text(sc)
    if tiles:
        _, x0, y0, _, h0 = tiles[-1]
        txt = '%s %d' % (T('Shots'), len(lst)) + (('  ·  %s %d' % (T('In queue'), waiting)) if waiting else '')
        f = 0
        blf.size(f, 11 * u)
        tw, _ = blf.dimensions(f, txt)
        _text(txt, x0 - 10 * u - tw, y0 + h0 / 2 - 4 * u, 11 * u, (0.85, 0.85, 0.87, 1.0), center=False)


_last_click = [0.0]


class PS_GT_hit(bpy.types.Gizmo):
    """拍摄条上的一个可点区域：大小就是给的矩形 / 圆（像素），鼠标移上去变亮，点一下直接执行操作。
    不用 Blender 自带的 2D 圆按钮：它的尺寸单位随界面缩放变，点击圈会大到几百像素、互相盖住。"""
    bl_idname = 'PS_GT_hit'
    __slots__ = ('rect', 'circle', 'op', 'kw', 'hot')

    def setup(self):
        self.rect = (0.0, 0.0, 0.0, 0.0)
        self.circle = False
        self.op = ''
        self.kw = {}
        self.hot = False

    def place(self, rect, op, circle=False, **kw):
        self.rect, self.op, self.circle, self.kw = rect, op, circle, kw

    def _inside(self, x, y):
        rx, ry, rw, rh = self.rect
        if self.circle:
            cx, cy, r = rx + rw / 2, ry + rh / 2, min(rw, rh) / 2
            return (x - cx) ** 2 + (y - cy) ** 2 <= r * r
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def test_select(self, context, location):
        hit = self._inside(*location)
        if hit != self.hot:                 # 鼠标移进 / 移出时主动重画，悬停高亮马上出现 / 消失
            self.hot = hit
            S.redraw_views()
        return 0 if hit else -1

    def draw(self, context):
        if not self.is_highlight:
            return
        rx, ry, rw, rh = self.rect
        gpu.state.blend_set('ALPHA')
        if self.circle:
            cx, cy, r = rx + rw / 2, ry + rh / 2, min(rw, rh) / 2
            _fill_circle(cx, cy, r, (1, 1, 1, 0.22))
        else:
            _fill_round(rx, ry, rw, rh, min(rw, rh) * 0.45, (1, 1, 1, 0.14))
        gpu.state.blend_set('NONE')

    def invoke(self, context, event):
        # 一次点击只执行一次：Blender 会在按下和松开时各调一次 invoke（录屏发现 ISO 一下跳两档、快门一下拍两张）
        now = time.time()
        if event.value == 'RELEASE' or now - _last_click[0] < 0.25:
            return {'FINISHED'}
        _last_click[0] = now
        if self.op:
            mod, name = self.op.split('.')
            try:
                getattr(getattr(bpy.ops, mod), name)('INVOKE_DEFAULT', **self.kw)
            except Exception as e:
                print('photo_studio: capture bar', self.op, e)
        return {'RUNNING_MODAL'}       # 一直占着这次点击直到松开：否则松开时的“单击”会穿过拍摄条，选中后面的背景纸 / 器材

    def modal(self, context, event, tweak):
        if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
            return {'FINISHED'}
        return {'RUNNING_MODAL'}


def _circle(cx, cy, r, n=40):
    tris = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        tris += [(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))]
    return tris


def arrow_rects(L):
    """每项左右两个小箭头的点击区域（像素矩形），和 draw() 画三角用的是同一套位置。"""
    u = L['u']
    x, y, w, h = L['bar']
    out = []
    for key, cx in L['cells']:
        for d in (-1, 1):
            ax = cx + d * 46 * u
            out.append((key, d, (ax - 12 * u, y + 8 * u, 24 * u, h * 0.55)))
    return out


class PS_GGT_capture(bpy.types.GizmoGroup):
    """控制条上能点的部分：每项左右两个小箭头（1/3 档）、大快门按钮、胶片条缩略图。外观全由 draw() 画，这里只管点击。"""
    bl_idname = 'PS_GGT_capture'
    bl_label = 'Studio Capture Bar'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'WINDOW'
    bl_options = {'PERSISTENT'}

    @classmethod
    def poll(cls, ctx):
        return active(ctx)

    def setup(self, ctx):
        self.arrows = [self.gizmos.new('PS_GT_hit') for _ in range(2 * len(CELLS))]
        self.orient = self.gizmos.new('PS_GT_hit')
        self.values = [self.gizmos.new('PS_GT_hit') for _ in CELLS[1:]]     # 每格中间的数值：点一下弹出完整列表
        self.body_gz = self.gizmos.new('PS_GT_hit')
        self.lens_gz = self.gizmos.new('PS_GT_hit')
        self.shut = self.gizmos.new('PS_GT_hit')
        self.tiles = [self.gizmos.new('PS_GT_hit') for _ in range(STRIP_N)]

    def draw_prepare(self, ctx):
        L = layout(ctx.region)
        r = S.camera_root(ctx.scene)
        for gz, (key, d, rect) in zip(self.arrows, arrow_rects(L)):
            if key == 'aspect':
                gz.place(rect, 'ps.aspect', delta=d)
            elif key == 'wb':
                gz.place(rect, 'ps.nudge', name=r.name if r else '', prop='wb', delta=100 * d)
            else:
                gz.place(rect, 'ps.stop', prop=key, delta=d)
        self.orient.place(orient_rect(L), 'ps.cell_menu', key='aspect')    # 2026-12-06 用户：点画幅要弹出全部比例竖排可选，不是只在 3:2 / 2:3 之间切
        for gz, key in zip(self.values, CELLS[1:]):
            gz.place(value_rect(L, key), 'ps.cell_menu', key=key)
        rb, rl = cam_rects(L)
        self.body_gz.place(rb, 'ps.cam_pick', what='body')
        self.lens_gz.place(rl, 'ps.cam_pick', what='lens')
        sx, sy, sr = L['shutter']
        R = sr + 4 * L['u']
        self.shut.place((sx - R, sy - R, 2 * R, 2 * R), 'ps.shoot', circle=True)
        tiles = strip_layout(L, shoot.shots(ctx.scene))
        for i, gz in enumerate(self.tiles):
            if i < len(tiles):
                sh, x, y, w, h = tiles[i]
                gz.hide = False
                gz.place((x, y, w, h), 'ps.shot_open', name=sh['name'])
            else:
                gz.hide = True
                gz.place((0, 0, 0, 0), '')


def register():
    global _handle
    if _handle is None:
        _handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_PIXEL')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
