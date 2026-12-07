# 核心：几何模型、材质、灯光换算、各种“棚内器材”的创建与刷新。
#
# 光度模型（校准见 AGENTS.md）：
#   · 闪光灯：GN²(ISO100, 米) = K² · Ws · 2^(附件增益档)，K = 2.65（600Ws 标准罩 ≈ GN65）
#   · 常亮灯：GN² = 0.4 · lux@1m · 快门秒数 · 2^增益（入射式测光常数 C=250）
#   · 场景曝光：f/8、ISO100 时 view_settings.exposure = 0；EV = log2(ISO/100) − 2·log2(N/8)
#   · Blender 面光源瓦数 = π·GN²/64 ÷ g(spread)，g 为实测的“每瓦轴上照度×距离²”
import math
import os

import bpy
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector

from .data import (ASPECTS, ASPECT_ORDER, BACKDROP_TEX, BODIES, CARDS, DIFFUSERS, FABRICS, FIXTURES, GELS, GRIDS, LENSES, MODIFIERS, PAPERS, POSES, PRESETS,
                   WIDTHS)
from .i18n import T

K2 = 2.65 ** 2
# 灰卡实测（测试/exposure.py）：渲染比测光表暗 0.22 档 → 灯的瓦数统一乘 2^0.22，测光表和画面对上
METER_CAL = 2 ** 0.22
# (Blender spread°, 实测光束角°（半强度全角）, 每瓦轴上 E·d²)  —— Blender 5.3 Cycles 实测
SPREAD_T = [(10, 6.3, 102.42), (20, 11.4, 28.44), (30, 16.5, 13.04), (45, 24.3, 5.889),
            (60, 32.3, 3.323), (90, 49.4, 1.459), (120, 69.6, 0.7972), (150, 92.8, 0.4879),
            (180, 120.4, 0.3181)]
FSTOPS = [1, 1.1, 1.2, 1.4, 1.6, 1.8, 2, 2.2, 2.5, 2.8, 3.2, 3.5, 4, 4.5, 5, 5.6, 6.3, 7.1, 8, 9, 10,
          11, 13, 14, 16, 18, 20, 22, 25, 29, 32, 36, 40, 45, 51, 57, 64, 72, 80, 90]

_lock = 0  # >0 时属性回调不刷新（批量设置时用）


class Lock:
    def __enter__(self):
        global _lock
        _lock += 1

    def __exit__(self, *a):
        global _lock
        _lock -= 1


def locked():
    return _lock > 0


def beam_to_spread(beam):
    t = SPREAD_T
    if beam <= t[0][1]:
        return t[0][0]
    for (s0, b0, _), (s1, b1, _) in zip(t, t[1:]):
        if beam <= b1:
            return s0 + (s1 - s0) * (beam - b0) / (b1 - b0)
    return 180.0


def spread_gain(spread):
    t = SPREAD_T
    spread = min(180.0, max(10.0, spread))
    for (s0, _, g0), (s1, _, g1) in zip(t, t[1:]):
        if spread <= s1:
            k = (spread - s0) / (s1 - s0)
            return math.exp(math.log(g0) + (math.log(g1) - math.log(g0)) * k)
    return t[-1][2]


def fstop_text(n):
    if n <= 0:
        return '–'
    best = min(FSTOPS, key=lambda f: abs(math.log(f / n)))
    if n < FSTOPS[0] * 0.9:
        return '< f/1'
    return 'f/%g' % best


# ───────────────────────── 几何 ─────────────────────────
def ring(z, rx, ry=None, n=24, rot=0.0):
    ry = rx if ry is None else ry
    return [(rx * math.cos(rot + 2 * math.pi * i / n), ry * math.sin(rot + 2 * math.pi * i / n), z)
            for i in range(n)]


def rect(z, w, h):
    return [(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)]


class Geo:
    """攒顶点和面，最后生成一个网格。环（ring）一律从 +Z 看逆时针。"""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add_ring(self, pts, M=None):
        o = len(self.v)
        if M is not None:
            pts = [tuple(M @ Vector(p)) for p in pts]
        self.v += pts
        return list(range(o, o + len(pts)))

    def loft(self, a, b, mat=0):  # a 在上（+Z），b 在下，法线朝外
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            self.f.append((a[i], b[i], b[j], a[j]))
            self.m.append(mat)

    def cap(self, a, up=True, mat=0):
        self.f.append(tuple(a) if up else tuple(reversed(a)))
        self.m.append(mat)

    def shell(self, rings, mat=0, M=None, cap_top=True, cap_bottom=True):
        """rings：从上到下的一串环。"""
        idx = [self.add_ring(r, M) for r in rings]
        for a, b in zip(idx, idx[1:]):
            self.loft(a, b, mat)
        if cap_top:
            self.cap(idx[0], True, mat)
        if cap_bottom:
            self.cap(idx[-1], False, mat)

    def cyl(self, p0, p1, r, r1=None, n=12, mat=0):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 1e-6:
            return
        M = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        self.shell([ring(d.length, r if r1 is None else r1, n=n), ring(0, r, n=n)], mat, M)

    def box(self, c, size, mat=0, M=None):
        T_ = Matrix.Translation(c)
        self.shell([rect(size[2] / 2, size[0], size[1]), rect(-size[2] / 2, size[0], size[1])], mat,
                   T_ if M is None else M @ T_)

    def transform(self, M):
        self.v = [tuple(M @ Vector(p)) for p in self.v]

    def to_mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        if self.f:
            me.polygons.foreach_set('material_index', self.m)
            me.polygons.foreach_set('use_smooth', [True] * len(self.f))
            try:
                me.set_sharp_from_angle(angle=math.radians(35))
            except Exception:
                pass
        me.update()
        return me


BALL_R = 0.019        # 球形云台的球
NECK_LEN = 0.03       # 球颈（没俯仰时的长度；俯仰后由约束拉伸着始终连到球上）


def cam_bottom(portrait):
    """机身底面比光轴低多少（竖拍时侧面朝下）。"""
    return 0.0675 if portrait else 0.048


def ball_drop(portrait):
    """球心比相机光轴低多少：机身底 + 快装板 + 夹座 + 球颈。"""
    return cam_bottom(portrait) + 0.026 + NECK_LEN


def geo_camhead(portrait):
    """跟着相机一起俯仰的那半个云台：快装板 + 夹座（相机本地坐标，−Y = 机身下方）。材质槽：0 黑。"""
    g = Geo()
    b = cam_bottom(portrait)
    g.box((0, -(b + 0.005), 0.0), (0.052, 0.010, 0.062))
    g.cyl((0, -(b + 0.010), 0.0), (0, -(b + 0.026), 0.0), 0.018, n=20)
    g.cyl((0.016, -(b + 0.018), 0.0), (0.040, -(b + 0.018), 0.0), 0.007, n=10)
    return g


def geo_neck():
    """球颈：沿本地 +Y，长 NECK_LEN。"""
    g = Geo()
    g.cyl((0, 0, 0), (0, NECK_LEN, 0), 0.008, n=14)
    return g


def geo_stand(h, tripod=False, ball=None):
    """灯架 / 三脚架。材质槽：0 金属管，1 黑色塑料件，2 铜色接头。
    ball = 球形云台的球心比 h 低多少：给了就只做到球碗和球为止（快装板、球颈是跟着相机俯仰的单独零件，见 refresh_camera）。"""
    g = Geo()
    if tripod:
        hub = max(0.15, h - 0.30)
        foot = min(0.5, 0.2 + h * 0.2)
        ctop = max(0.1, h - 0.12) if ball is None else max(0.08, h - ball - 0.03)
        g.cyl((0, 0, min(hub - 0.12, ctop - 0.05)), (0, 0, ctop), 0.015, n=16)
        g.cyl((0, 0, hub - 0.03), (0, 0, hub + 0.035), 0.04, n=20, mat=1)
        for k in range(3):
            a = math.radians(90 + 120 * k)
            c, s_ = math.cos(a), math.sin(a)
            top = Vector((0.03 * c, 0.03 * s_, hub))
            end = Vector((foot * c, foot * s_, 0.012))
            mid = top.lerp(end, 0.5)
            g.cyl(top, mid, 0.015, n=12)
            g.cyl(mid, end, 0.011, n=12)
            g.cyl(mid - (end - top).normalized() * 0.03, mid + (end - top).normalized() * 0.012, 0.018, n=12, mat=1)
            g.cyl((end.x, end.y, 0), (end.x, end.y, 0.025), 0.016, n=12, mat=1)
        if ball is not None:
            zb = h - ball
            g.cyl((0, 0, zb - 0.042), (0, 0, zb - 0.006), 0.029, n=24, mat=1)   # 球碗
            g.cyl((0.026, 0, zb - 0.024), (0.062, 0, zb - 0.024), 0.009, n=10, mat=1)   # 锁紧旋钮
            R = BALL_R
            g.shell([ring(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), n=20) for a in range(10, 171, 20)],
                    M=Matrix.Translation((0, 0, zb)))
            return g
        g.cyl((0, 0, h - 0.125), (0, 0, h - 0.075), 0.03, n=20, mat=1)     # 云台
        g.cyl((0, 0, h - 0.08), (0, 0, h - 0.052), 0.022, n=20)
        g.cyl((0.03, 0, h - 0.1), (0.075, 0, h - 0.1), 0.01, n=10, mat=1)
        g.box((0, 0, h - 0.046), (0.07, 0.05, 0.01), mat=1)
        return g
    leg_top = min(0.72, max(0.12, h * 0.4))
    foot = min(0.52, 0.2 + h * 0.17)
    n = 3 if h > 1.3 else 2 if h > 0.6 else 1
    z0, top = 0.06, max(0.12, h - 0.035)
    radii = (0.0175, 0.015, 0.0125)
    for i in range(n):
        a_, b_ = z0 + (top - z0) * i / n, z0 + (top - z0) * (i + 1) / n
        g.cyl((0, 0, a_), (0, 0, b_), radii[i], n=16)
        if i < n - 1:
            g.cyl((0, 0, b_ - 0.04), (0, 0, b_), radii[i] + 0.007, n=16, mat=1)
            g.cyl((radii[i], 0, b_ - 0.02), (radii[i] + 0.042, 0, b_ - 0.02), 0.009, n=10, mat=1)
    low = leg_top * 0.3
    g.cyl((0, 0, leg_top - 0.022), (0, 0, leg_top + 0.022), 0.027, n=16, mat=1)
    g.cyl((0, 0, low - 0.016), (0, 0, low + 0.016), 0.025, n=16, mat=1)
    g.cyl((0.02, 0, leg_top), (0.062, 0, leg_top), 0.009, n=10, mat=1)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        c, s_ = math.cos(a), math.sin(a)
        top_p = Vector((0.022 * c, 0.022 * s_, leg_top))
        end = Vector((foot * c, foot * s_, 0.014))
        g.cyl(top_p, end, 0.0095, n=10)
        g.cyl((0.02 * c, 0.02 * s_, low), top_p.lerp(end, 0.55), 0.006, n=8)
        g.cyl((end.x, end.y, 0), (end.x, end.y, 0.024), 0.015, n=12, mat=1)
    g.cyl((0, 0, top), (0, 0, h), 0.008, n=12, mat=2)
    return g


def geo_cstand(h):
    """C 型架：三条高低错开的平腿 + 立柱 + 夹头。"""
    g = Geo()
    for k, z in enumerate((0.035, 0.075, 0.115)):
        a = math.radians(90 + 120 * k)
        e = Vector((0.5 * math.cos(a), 0.5 * math.sin(a), z))
        g.cyl((0, 0, z), e, 0.012, n=12)
        g.cyl((e.x, e.y, z), (e.x, e.y, 0.0), 0.012, n=12)
        g.cyl((e.x, e.y, 0.0), (e.x, e.y, 0.012), 0.016, n=12, mat=1)
    top = max(0.2, h - 0.03)
    g.cyl((0, 0, 0.02), (0, 0, 0.16), 0.024, n=16)
    g.cyl((0, 0, 0.12), (0, 0, top * 0.6), 0.0175, n=16)
    g.cyl((0, 0, top * 0.55), (0, 0, top), 0.014, n=16)
    g.cyl((0, 0, top * 0.6 - 0.04), (0, 0, top * 0.6), 0.024, n=16, mat=1)
    g.cyl((0.014, 0, top * 0.6 - 0.02), (0.06, 0, top * 0.6 - 0.02), 0.009, n=10, mat=1)
    g.cyl((-0.03, 0, h), (0.03, 0, h), 0.034, n=20, mat=1)            # 夹头
    g.cyl((0.03, 0, h), (0.075, 0, h), 0.012, n=10, mat=1)
    return g


def geo_boom(L):
    """横臂：从夹头伸到灯头，后面带配重。"""
    g = Geo()
    if L <= 0:
        return g
    back = min(0.6, L * 0.5)
    g.cyl((0, -back, 0), (0, L, 0), 0.0095, n=12)
    g.cyl((0, -back - 0.02, 0), (0, -back + 0.1, 0), 0.03, n=16, mat=1)
    g.cyl((0, L - 0.03, 0), (0, L + 0.012, 0), 0.016, n=12, mat=1)
    return g


def _yoke(g, w, hh):
    """U 型支架，返回接头的 y 位置。"""
    x = w / 2 + 0.02
    yb = -hh / 2 - 0.045
    for sx in (-1, 1):
        g.cyl((sx * x, 0, 0), (sx * x, yb, 0), 0.009, n=10, mat=1)
        g.cyl((sx * (w / 2), 0, 0), (sx * (x + 0.012), 0, 0), 0.016, n=12, mat=1)
    g.cyl((-x, yb, 0), (x, yb, 0), 0.009, n=10, mat=1)
    return yb + 0.022


def geo_head(fx, flip=False):
    """灯头：沿本地 Z，出光方向 −Z。材质槽：0 机身，1 金属环，2 磨砂灯罩，3 屏幕。返回 (Geo, 卡口位置 z)。"""
    g = Geo()
    h = fx['head']
    st = fx['style']
    if st in ('socket', 'candle', 'ring'):
        if st == 'socket':                                     # 灯座 + 灯线
            g.cyl((0, 0, 0.05), (0, 0, -0.03), 0.017, n=20)
            g.cyl((0, 0, -0.03), (0, 0, -0.045), 0.014, n=20, mat=1)
            zf = -0.045
        elif st == 'candle':                                   # 蜡烛：白蜡 + 烛芯，朝上
            g.cyl((0, 0, 0.0), (0, 0, -0.11), 0.022, n=24, mat=2)
            g.cyl((0, 0, -0.11), (0, 0, -0.122), 0.0012, n=6)
            zf = -0.122
        else:                                                  # 环形闪光：电源盒
            g.box((0, -0.06, 0.02), (0.11, 0.05, 0.16))
            g.box((0, -0.035, 0.07), (0.07, 0.003, 0.04), mat=3)
            zf = -0.02
        if flip:
            g.transform(Matrix.Rotation(math.pi, 4, 'Y'))
        return g, zf
    if h[0] == 'cyl':
        r, L = h[1] / 2, h[2]
        zb, zf = 0.6 * L, -0.4 * L
        g.shell([ring(zb, r * 0.82, n=32), ring(zb - 0.006, r * 0.96, n=32), ring(zb - 0.02, r, n=32),
                 ring(zf + 0.02, r, n=32), ring(zf + 0.006, r * 0.97, n=32), ring(zf, r * 0.88, n=32)])
        g.shell([ring(zf + 0.055, r * 1.014, n=32), ring(zf + 0.035, r * 1.014, n=32)], mat=1,
                cap_top=False, cap_bottom=False)
        g.shell([ring(zf, r * 0.62, n=24), ring(zf - 0.012, r * 0.55, n=24), ring(zf - 0.02, r * 0.38, n=24)],
                mat=2, cap_top=False)                                                    # 灯管保护罩
        if st.startswith('profoto'):
            g.shell([ring(zb + 0.003, r * 0.72, n=32), ring(zb, r * 0.72, n=32)], mat=3)  # 圆形大屏
            g.shell([ring(zb - 0.03, r * 1.008, n=32), ring(zb - 0.037, r * 1.008, n=32)], mat=2,
                    cap_top=False, cap_bottom=False)                                     # 白色腰线
            g.shell([ring(zf + 0.11, r * 1.012, n=32), ring(zf + 0.075, r * 1.012, n=32)], mat=1,
                    cap_top=False, cap_bottom=False)
            if st == 'profoto_h':                                                        # 顶部提手
                y = r + 0.034
                g.cyl((0, y, zb - 0.02), (0, y, zb - 0.15), 0.01, n=10)
                for z in (zb - 0.02, zb - 0.15):
                    g.cyl((0, r - 0.006, z), (0, y, z), 0.009, n=10)
        elif st == 'prohead':
            g.cyl((0, 0, zb), (0, 0, zb + 0.03), r * 0.5, n=20)
            g.cyl((0, -r * 0.3, zb + 0.02), (0, -r - 0.22, zb + 0.16), 0.007, n=8)       # 电缆
            y = r + 0.03
            g.cyl((0, y, zb - 0.02), (0, y, zf + 0.06), 0.009, n=10)
            for z in (zb - 0.02, zf + 0.06):
                g.cyl((0, r - 0.006, z), (0, y, z), 0.008, n=10)
        else:                                                                           # Godox 外拍灯 / 影室灯
            g.shell([ring(zb - 0.045, r * 1.008, n=32), ring(zb - 0.052, r * 1.008, n=32)], mat=1,
                    cap_top=False, cap_bottom=False)
            g.box((0, r * 0.2, zb + 0.0015), (r * 1.0, r * 0.5, 0.003), mat=3)          # 屏幕
            g.cyl((0, -r * 0.42, zb), (0, -r * 0.42, zb + 0.012), r * 0.24, n=24, mat=1)
            if st == 'ad':                                                               # 后置电池
                g.shell([rect(zb + 0.004, r * 1.5, r * 0.7), rect(zb - L * 0.42, r * 1.5, r * 0.7)],
                        M=Matrix.Translation((0, -r * 0.82, 0)))
            if fx['ws'] >= 300:                                                          # 提手
                y = r + 0.036
                g.cyl((0, y, zb - 0.045), (0, y, zf + 0.07), 0.009, n=10)
                for z in (zb - 0.045, zf + 0.07):
                    g.cyl((0, r - 0.006, z), (0, y, z), 0.008, n=10)
        yb = -r * (1.15 if st == 'ad' else 1.0)
    else:
        w, hh, L = h[1], h[2], h[3]
        zb, zf = 0.6 * L, -0.4 * L
        rr = min(w, hh) * 0.42
        if st == 'speedlight':                                                           # 机顶闪：灯头 + 竖机身
            g.shell([rect(zb * 0.5, w * 0.96, hh * 0.9), rect(zf + 0.006, w, hh), rect(zf, w * 0.96, hh * 0.95)])
            g.box((0, 0, zf - 0.001), (w * 0.86, hh * 0.8, 0.002), mat=2)
            g.box((0, -hh / 2 - 0.075, zb * 0.5 - 0.03), (w * 0.92, 0.15, 0.05))
            g.box((0, -hh / 2 - 0.07, zb * 0.5 - 0.004), (w * 0.6, 0.06, 0.003), mat=3)
            g.cyl((-w / 2, -hh / 2 + 0.005, zb * 0.5 - 0.03), (w / 2, -hh / 2 + 0.005, zb * 0.5 - 0.03), 0.014, n=12, mat=1)
            yb = -hh / 2 - 0.15
        else:
            g.shell([rect(zb, w * 0.94, hh * 0.94), rect(zb - 0.008, w, hh), rect(zf + 0.008, w, hh),
                     rect(zf, w * 0.94, hh * 0.94)])
            g.shell([ring(zf, rr), ring(zf - 0.012, rr)], mat=1)
            g.shell([ring(zf - 0.012, rr * 0.8), ring(zf - 0.022, rr * 0.55)], mat=2, cap_top=False)
            g.box((0, hh * 0.12, zb + 0.0015), (w * 0.62, hh * 0.42, 0.003), mat=3)
            for i in range(-1, 2):
                g.cyl((i * w * 0.2, -hh * 0.3, zb), (i * w * 0.2, -hh * 0.3, zb + 0.006), min(w, hh) * 0.07, n=12, mat=1)
            yb = -hh / 2
            if st in ('cob', 'fresnel'):
                for i in range(8):                                                       # 散热片
                    z = zb - 0.03 - i * (L * 0.6) / 8
                    for sx in (-1, 1):
                        g.box((sx * (w / 2 + 0.004), 0, z), (0.01, hh * 0.78, 0.008))
                    g.box((0, hh / 2 + 0.004, z), (w * 0.78, 0.01, 0.008))
                yb = _yoke(g, w, hh)
            if st == 'fresnel':                                                          # 菲涅尔透镜 + 四叶挡板
                for k in range(1, 4):
                    g.shell([ring(zf - 0.022, rr * 0.25 * k), ring(zf - 0.026, rr * 0.25 * k - 0.006)], mat=2,
                            cap_top=False, cap_bottom=False)
                th, fl = math.radians(38), 0.13
                for sy in (1, -1):
                    M = Matrix.Translation((0, sy * hh / 2, zf - 0.012)) @ Matrix.Rotation(sy * th, 4, 'X')
                    g.box((0, 0, -fl / 2), (w, 0.003, fl), M=M)
                for sx in (1, -1):
                    M = Matrix.Translation((sx * w / 2, 0, zf - 0.012)) @ Matrix.Rotation(-sx * th, 4, 'Y')
                    g.box((0, 0, -fl / 2), (0.003, hh * 0.8, fl), M=M)
        zf -= 0.012
    # 灯架接头：支臂 + 俯仰锁紧旋钮
    g.box((0, yb - 0.022, 0), (0.034, 0.06, 0.046))
    g.cyl((0.017, yb - 0.03, 0), (0.06, yb - 0.03, 0), 0.013, n=12)
    g.cyl((0.06, yb - 0.03, 0), (0.07, yb - 0.03, 0), 0.02, n=14)
    if flip:
        g.transform(Matrix.Rotation(math.pi, 4, 'Y'))
    return g, zf


def _ribs(g, idx, r=0.004, mat=0):
    """沿一串环的同位顶点连成骨架条。"""
    n = len(idx[0])
    for k in range(n):
        for a, b in zip(idx, idx[1:]):
            g.cyl(g.v[a[k]], g.v[b[k]], r, n=6, mat=mat)


EGG_CELL = {'G10': 0.025, 'G20': 0.035, 'G30': 0.045, 'G40': 0.05}


def geo_eggcrate(md, p, z0):
    """柔光箱前面的布蜂巢（egg crate）：一格格黑布隔片，格子越深光束越窄（深度 = 格宽 / tan(角度)）。"""
    deg = GRIDS[p.grid][0]
    cell = EGG_CELL.get(p.grid, 0.045)
    depth = cell / math.tan(math.radians(deg))
    g = Geo()
    if md['shape'] == 'RECT':
        w, h = (md['h'], md['w']) if p.horizontal else (md['w'], md['h'])

        def ext(a, along_w):
            return (h / 2) if along_w else (w / 2)
    else:
        R = md['w'] / 2 * 0.97
        w = h = 2 * R

        def ext(a, along_w):
            return math.sqrt(max(0.0, R * R - a * a))
    for along_w in (True, False):
        span = w if along_w else h
        n = max(1, int(span / cell))
        for i in range(1, n):
            a = -span / 2 + span * i / n
            e = ext(a, along_w)
            if e < 0.01:
                continue
            if along_w:
                quad = [(a, -e, z0), (a, e, z0), (a, e, z0 - depth), (a, -e, z0 - depth)]
            else:
                quad = [(-e, a, z0), (e, a, z0), (e, a, z0 - depth), (-e, a, z0 - depth)]
            o = len(g.v)
            g.v += quad
            g.f.append((o, o + 1, o + 2, o + 3))
            g.m.append(0)
    return g


def refresh_eggcrate(root, scene, lamp, md):
    """有蜂巢、而且附件是柔光箱 / 八角箱时，在发光面前面画出蜂巢。只给相机看：
    它对光的影响（光束变窄、减光）已经按厂家数据算进灯里了，几何再挡一遍就重复了。"""
    p = root.ps
    egg = part(root, 'egg')
    want = md['optic'] == 'AREA' and bool(GRIDS.get(p.grid)) and md['body'] in ('softbox', 'bowl')
    if not want:
        if egg is not None:
            bpy.data.objects.remove(egg)
        return
    if egg is None:
        egg = new_obj(scene, root.name + '.egg', bpy.data.meshes.new('egg'), lamp.parent, 'egg')
        for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
            try:
                setattr(egg, k, False)
            except Exception:
                pass
    egg.location = (0, 0, 0)
    set_mesh(egg, geo_eggcrate(md, p, lamp.location.z - 0.003), [material('black')])


def geo_modifier(md, zf, head_len, horizontal=False):
    """附件外壳。返回 (Geo, 光源位置 z, 材质名列表)。材质槽 0 = 外黑内银/白的布或金属，1 = 金属件。"""
    g = Geo()
    d = md['depth']
    body = md['body']
    shell = ['shell_' + md['inner'], 'metal']
    if body == 'softbox':
        w, h = (md['h'], md['w']) if horizontal else (md['w'], md['h'])
        g.cyl((0, 0, zf + 0.004), (0, 0, zf - 0.036), 0.088, n=28, mat=1)           # 卡口环
        rings = [rect(zf - 0.03, 0.17, 0.17), rect(zf - d + 0.045, w, h), rect(zf - d, w, h)]
        idx = [g.add_ring(r) for r in rings]
        g.loft(idx[0], idx[1])
        g.loft(idx[1], idx[2])
        g.cap(idx[0], True)
        _ribs(g, idx[:2], 0.0055)
        m = 0.012                                                                      # 前口收边
        g.shell([rect(zf - d + 0.002, w + m, h + m), rect(zf - d - 0.004, w + m, h + m),
                 rect(zf - d - 0.004, w - m, h - m)], cap_top=False, cap_bottom=False)
        return g, zf - d + 0.028, shell
    if body == 'umbrella':
        R = md['w'] / 2
        zr = 0.4 * head_len + 0.12  # 伞口平面在灯头后方，灯头反向朝伞
        n = md['sides']
        idx = [g.add_ring(ring(zr + d * (1 - (i / 6) ** 2), max(0.006, R * i / 6), n=n)) for i in range(7)]
        for a_, b_ in zip(idx, idx[1:]):
            g.loft(a_, b_)
        g.cap(idx[0], True)
        _ribs(g, idx, 0.003, mat=1)
        g.cyl((0, 0, -0.2), (0, 0, zr + d + 0.03), 0.004, n=8, mat=1)
        g.cyl((0, 0, zr + d - 0.01), (0, 0, zr + d + 0.03), 0.012, n=12, mat=1)
        return g, zr - 0.003, shell
    if body == 'shoot':  # 透射伞：伞面朝主体鼓出
        R = md['w'] / 2
        zr = zf - 0.12
        n = md['sides']
        idx = [g.add_ring(ring(zr - d * (1 - (i / 6) ** 2), max(0.006, R * i / 6), n=n)) for i in range(6, -1, -1)]
        for a_, b_ in zip(idx, idx[1:]):
            g.loft(a_, b_)
        g.cap(idx[-1], False)
        _ribs(g, idx, 0.003, mat=1)
        g.cyl((0, 0, zr - d), (0, 0, 0.15), 0.004, n=8, mat=1)
        return g, zr - d - 0.004, ['white', 'metal']
    if body == 'lantern':
        R = md['w'] / 2
        g.cyl((0, 0, zf + 0.004), (0, 0, zf - 0.04), 0.088, n=28, mat=1)
        g.shell([ring(zf - 0.04, 0.09, n=24), ring(zf - 0.05 - R * 0.25, R * 0.7, n=24)], cap_top=False,
                cap_bottom=False)
        return g, zf - 0.03 - R, ['shell_white', 'metal']
    if body == 'bulb':                                         # 梨形灯泡（磨砂玻璃）
        rings = [ring(zf - 0.104 * t, 0.012 + 0.018 * math.sin(math.pi * min(1.0, t * 1.25)) + 0.008 * t, n=24)
                 for t in (0.0, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95, 1.0)]
        rings[-1] = ring(zf - 0.108, 0.004, n=24)
        g.shell(rings, mat=1)
        return g, zf - 0.065, ['metal', 'frost']
    if body == 'flame':
        return g, zf - 0.012, ['body']
    if body == 'ring':                                         # 环形闪光：套在镜头上的圆环
        R = md['w'] / 2
        g.shell([ring(zf, R, n=40), ring(zf - 0.04, R, n=40), ring(zf - 0.045, R * 0.98, n=40)], cap_top=True, cap_bottom=False)
        g.shell([ring(zf - 0.045, R * 0.98, n=40), ring(zf - 0.045, R * 0.45, n=40)], mat=1, cap_top=False, cap_bottom=False)
        return g, zf - 0.047, ['body', 'frost']
    if body == 'bare':
        g.cyl((0, 0, zf), (0, 0, zf - 0.01), 0.04, n=24, mat=1)
        return g, zf - 0.02 - md['w'] / 2, ['body', 'metal']
    if body == 'panel':  # LED 灯管 / 平板：薄壳体 + 发光面
        w, h = (md['h'], md['w']) if horizontal else (md['w'], md['h'])
        g.box((0, 0, zf - d / 2 - 0.02), (w + 0.016, h + 0.016, d))
        g.cyl((0, 0, zf), (0, 0, zf - 0.02), 0.03, n=16, mat=1)
        return g, zf - d - 0.024, ['body', 'metal']
    if body == 'barrel':
        r = md['w'] / 2
        g.cyl((0, 0, zf + 0.004), (0, 0, zf - 0.03), 0.085, n=28, mat=1)
        g.shell([ring(zf - 0.03, r * 0.9, n=32), ring(zf - 0.045, r, n=32), ring(zf - d + 0.03, r, n=32),
                 ring(zf - d + 0.02, r * 1.1, n=32), ring(zf - d - 0.012, r * 1.1, n=32)], cap_bottom=False)
        for k in (0.45, 0.62):
            g.shell([ring(zf - d * k, r * 1.035, n=32), ring(zf - d * k - 0.03, r * 1.035, n=32)], mat=1,
                    cap_top=False, cap_bottom=False)
        g.cyl((0, r, zf - d * 0.3), (0, r + 0.03, zf - d * 0.3), 0.01, n=10, mat=1)
        return g, zf - d - 0.016, ['body', 'accent']
    # bowl：标准罩 / 八角 / 抛物线 / 美人碟 / 束光筒
    n = md['sides']
    fabric = md['cat'] in ('Octa', 'Parabolic')
    R = md['w'] / 2 / math.cos(math.pi / n)
    r0 = 0.085 if fabric else 0.07
    rot = math.pi / n
    lip = 0.045 if fabric else 0.0
    idx = []
    for i in range(9):
        t = i / 8
        idx.append(g.add_ring(ring(zf - 0.02 - (d - 0.02 - lip) * t, r0 + (R - r0) * (t ** md['curve']), n=n, rot=rot)))
    if fabric:
        idx.append(g.add_ring(ring(zf - d, R, n=n, rot=rot)))
    for a_, b_ in zip(idx, idx[1:]):
        g.loft(a_, b_)
    g.cap(idx[0], True)
    g.cyl((0, 0, zf + 0.004), (0, 0, zf - 0.03), r0 + 0.004, n=28, mat=1)             # 卡口环
    if fabric:
        _ribs(g, idx[:9], 0.0045)
        return g, zf - d + 0.028, shell
    Rf = md['w'] / 2
    g.shell([ring(zf - d + 0.004, R + 0.004, n=n, rot=rot), ring(zf - d - 0.003, R + 0.004, n=n, rot=rot),
             ring(zf - d - 0.003, R - 0.002, n=n, rot=rot)], cap_top=False, cap_bottom=False)   # 卷边
    if md['cat'] == 'Beauty Dish':                                                     # 中心反射碟
        zc = zf - d * 0.72
        g.shell([ring(zc, 0.075, n=28), ring(zc - 0.004, 0.075, n=28)], mat=1)
        for k in range(3):
            a = math.radians(120 * k + 30)
            g.cyl((0.06 * math.cos(a), 0.06 * math.sin(a), zc), (0.06 * math.cos(a), 0.06 * math.sin(a), zf - 0.03),
                  0.003, n=6, mat=1)
    return g, zf - d - 0.004, shell


VFLAT_FOLD = math.radians(116.0)     # V 板默认张开的夹角（两片板之间；以前写死成每片从展平往里折 32°）
BLINDS_SLAT = math.radians(38.0)     # 百叶默认的叶片角度


def geo_card(cd, fold=None, slat=None):
    """fold：V 板两片之间的夹角（弧度，0 = 合上，π = 展平）；slat：百叶叶片角度。不给就用默认值。"""
    g = Geo()
    w, h, kind = cd['w'], cd['h'], cd['geo']
    if kind == 'disk':
        g.shell([ring(0.004, w / 2, n=48), ring(-0.004, w / 2, n=48)])
        g.shell([ring(0.008, w / 2 + 0.008, n=48), ring(-0.008, w / 2 + 0.008, n=48)], mat=1,
                cap_top=False, cap_bottom=False)
    elif kind == 'vflat':
        # 两片板绕中缝（本地 Y 轴，过原点）像合页一样转；板往本地 +Z 垫半个厚度，完全合上时两片正好贴在一起不穿插
        th = (math.pi - max(0.0, min(math.pi, VFLAT_FOLD if fold is None else fold))) / 2
        for sgn in (1, -1):
            M = Matrix.Rotation(sgn * th, 4, 'Y') @ Matrix.Translation((sgn * w / 2, 0, 0.006))
            g.box((0, 0, 0), (w, h, 0.012), M=M)
        g.cyl((0, -h / 2, 0), (0, h / 2, 0), 0.007, n=8)           # 中缝的胶带合页
    elif kind == 'curtain':
        nx = 60
        top, bot = [], []
        for i in range(nx + 1):
            x = -w / 2 + w * i / nx
            z = 0.035 * math.sin(i / nx * math.pi * 2 * 9) + 0.012 * math.sin(i / nx * 37.0)
            top.append((x, h / 2, z))
            bot.append((x, -h / 2, z * 1.25))
        a, b = g.add_ring(top), g.add_ring(bot)
        for i in range(nx):
            g.f.append((a[i], b[i], b[i + 1], a[i + 1]))
            g.m.append(0)
        g.cyl((-w / 2 - 0.08, h / 2 + 0.01, 0), (w / 2 + 0.08, h / 2 + 0.01, 0), 0.012, mat=1)
    elif kind == 'blinds':
        n = int(h / 0.05)
        R = Matrix.Rotation(BLINDS_SLAT if slat is None else slat, 4, 'X')
        for i in range(n):
            y = -h / 2 + (i + 0.5) * h / n
            g.box((0, 0, 0), (w, 0.046, 0.002), M=Matrix.Translation((0, y, 0)) @ R)
        for x in (-w / 2 - 0.015, w / 2 + 0.015):
            g.box((x, 0, 0), (0.02, h, 0.03), mat=1)
    elif kind == 'window':
        bar = 0.06
        for x in (-w / 2, w / 2):
            g.box((x, 0, 0), (bar, h + bar, 0.04))
        for y in (-h / 2, h / 2):
            g.box((0, y, 0), (w, bar, 0.04))
        g.box((0, 0, 0), (0.03, h, 0.03))
        for y in (-h / 6, h / 6):
            g.box((0, y, 0), (w, 0.03, 0.03))
    elif kind == 'board2':              # 一面白一面黑的 KT 板
        d = cd.get('d', 0.005)
        g.box((0, 0, d / 4), (w, h, d / 2))
        g.box((0, 0, -d / 4), (w, h, d / 2), mat=2)
    elif card_transmit(cd) is not None:
        # 透光的布 / 纸 / 网 / 玻璃：只做一层面（做成有厚度的盒子，光会穿过前后两层，透过率变成平方）
        o = len(g.v)
        g.v += [(-w / 2, -h / 2, 0.0), (w / 2, -h / 2, 0.0), (w / 2, h / 2, 0.0), (-w / 2, h / 2, 0.0)]
        g.f.append((o, o + 1, o + 2, o + 3))
        g.m.append(0)
        if cd['frame']:
            for x in (-w / 2, w / 2):
                g.cyl((x, -h / 2, 0), (x, h / 2, 0), 0.009, n=8, mat=1)
            for y in (-h / 2, h / 2):
                g.cyl((-w / 2, y, 0), (w / 2, y, 0), 0.009, n=8, mat=1)
    else:
        g.box((0, 0, 0), (w, h, cd.get('d', 0.006)))
        if cd['frame']:
            for x in (-w / 2, w / 2):
                g.cyl((x, -h / 2, 0), (x, h / 2, 0), 0.009, n=8, mat=1)
            for y in (-h / 2, h / 2):
                g.cyl((-w / 2, y, 0), (w / 2, y, 0), 0.009, n=8, mat=1)
    return g


def geo_camera(lens, portrait):
    """相机 + 镜头 + 引闪器。材质槽：0 机身，1 金属环，2 镜片。"""
    g = Geo()
    g.shell([rect(0.045, 0.128, 0.09), rect(0.04, 0.135, 0.096), rect(-0.006, 0.135, 0.096),
             rect(-0.012, 0.128, 0.09)])
    g.shell([rect(0.032, 0.036, 0.09), rect(-0.03, 0.036, 0.09), rect(-0.036, 0.03, 0.082)],
            M=Matrix.Translation((0.052, -0.002, 0)))                                  # 手柄
    g.shell([rect(0.028, 0.06, 0.03), rect(-0.01, 0.06, 0.03), rect(-0.014, 0.05, 0.024)],
            M=Matrix.Translation((0, 0.058, 0.012)))                                   # 取景器
    g.box((0, 0.06, 0.05), (0.03, 0.022, 0.012))                                        # 眼罩
    g.cyl((0.052, 0.046, -0.02), (0.052, 0.054, -0.02), 0.011, n=14, mat=1)            # 快门
    g.cyl((-0.045, 0.046, 0.02), (-0.045, 0.056, 0.02), 0.014, n=16, mat=1)            # 拨盘
    g.box((0, 0.084, 0.014), (0.042, 0.022, 0.058))                                     # 引闪器
    r, L = lens['dia'] / 2, lens['len']
    z0 = -0.012
    g.cyl((0, 0, z0 + 0.002), (0, 0, z0 - 0.006), r * 0.9, n=32, mat=1)                # 卡口
    g.shell([ring(z0 - 0.006, r * 0.84, n=32), ring(z0 - 0.022, r, n=32), ring(z0 - L + 0.014, r, n=32),
             ring(z0 - L + 0.004, r * 1.04, n=32), ring(z0 - L, r * 1.04, n=32), ring(z0 - L, r * 0.86, n=32),
             ring(z0 - L + 0.012, r * 0.8, n=32)], cap_top=False, cap_bottom=False)
    g.shell([ring(z0 - L + 0.012, r * 0.8, n=32), ring(z0 - L + 0.016, r * 0.5, n=32)], mat=2, cap_top=False)
    for k0, k1 in ((0.30, 0.52), (0.60, 0.80)):                                         # 对焦环 / 变焦环
        g.shell([ring(z0 - L * k0, r * 1.022, n=32), ring(z0 - L * k1, r * 1.022, n=32)], mat=1,
                cap_top=False, cap_bottom=False)
    if portrait:
        g.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
    return g


def geo_backdrop(kind, width, no_floor=False, height=None, folds=None):
    """背景。材质槽：0 背景面，1 金属架，2 地面（只有无影墙用）。
    大地面不在这里：它是单独的对象（geo_floor / add_studio），否则拖背景纸时整块地面跟着一起动。"""
    g = Geo()
    if kind == 'VOID':
        return g
    if kind == 'NONE':
        return g
    if kind == 'ROOM_OLD':  # 房间：左墙带一扇窗。墙和天花板 = 槽 0，窗框 = 槽 1，地面 = 槽 2
        x0, x1, y0, y1, H = -3.5, 3.5, -5.0, 4.0, 3.2
        wy0, wy1, wz0, wz1 = -0.4, 1.6, 0.8, 2.5

        def quad(pts, mat=0):
            g.cap(g.add_ring(pts), True, mat)
        quad([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], 2)
        quad([(x0, y1, H), (x1, y1, H), (x1, y0, H), (x0, y0, H)])
        quad([(x0, y1, 0), (x1, y1, 0), (x1, y1, H), (x0, y1, H)])
        quad([(x1, y0, 0), (x0, y0, 0), (x0, y0, H), (x1, y0, H)])
        quad([(x1, y1, 0), (x1, y0, 0), (x1, y0, H), (x1, y1, H)])
        for (ya, yb_, za, zb_) in ((y0, wy0, 0, H), (wy1, y1, 0, H), (wy0, wy1, 0, wz0), (wy0, wy1, wz1, H)):
            quad([(x0, ya, za), (x0, yb_, za), (x0, yb_, zb_), (x0, ya, zb_)])
        ym, zm = (wy0 + wy1) / 2, (wz0 + wz1) / 2
        for y in (wy0, ym, wy1):
            g.box((x0, y, zm), (0.06, 0.05, wz1 - wz0), mat=1)
        for z in (wz0, zm, wz1):
            g.box((x0, ym, z), (0.06, wy1 - wy0 + 0.05, 0.05), mat=1)
        g.box((x0 + 0.08, ym, wz0 - 0.02), (0.2, wy1 - wy0 + 0.1, 0.03), mat=1)      # 窗台
        return g
    if kind == 'CYC':
        width, front, back, height, r, stands = 9.0, 5.0, 4.0, 4.2, 1.2, False
    else:
        front, back, r, stands = 3.2, 2.2, 0.6, True
        height = height or 2.75
    prof = [(-front, 0.0), (back - r, 0.0)]
    for i in range(1, 17):
        a = math.radians(90 * i / 16)
        prof.append((back - r + r * math.sin(a), r - r * math.cos(a)))
    prof.append((back, height * 0.6))
    prof.append((back, height))
    if folds is None:
        folds = kind == 'FABRIC'
    nx = 48 if folds else 1
    cols = []
    for j in range(nx + 1):
        x = -width / 2 + width * j / nx
        pts = []
        for y, z in prof:
            fold = 0.0
            if folds:
                k = max(0.0, min(1.0, z / 0.8))
                fold = k * (0.022 * math.sin(x * 9.0) + 0.012 * math.sin(x * 23.0 + 1.0))
            pts.append((x, y + fold, z + 0.002))
        cols.append(g.add_ring(pts))
    for L, Rr in zip(cols, cols[1:]):
        for i in range(len(prof) - 1):
            g.f.append((L[i], Rr[i], Rr[i + 1], L[i + 1]))
            g.m.append(0)
    if stands:
        yb = back + 0.06
        for sx in (-1, 1):
            x = sx * (width / 2 + 0.1)
            g.cyl((x, yb, 0.03), (x, yb, height + 0.08), 0.016, mat=1)
            for k in range(3):
                a = math.radians(90 + 120 * k)
                g.cyl((x, yb, 0.35), (x + 0.35 * math.cos(a), yb + 0.35 * math.sin(a), 0.008), 0.009, mat=1)
        g.cyl((-width / 2 - 0.12, yb - 0.05, height + 0.03), (width / 2 + 0.12, yb - 0.05, height + 0.03),
              0.035, n=20, mat=0)
    return g


def geo_floor():
    """影棚地面：24 米见方，固定在原点不动。"""
    g = Geo()
    s = 12.0
    g.cap(g.add_ring([(-s, -s, -0.001), (s, -s, -0.001), (s, s, -0.001), (-s, s, -0.001)]), True, 0)
    return g


def geo_bust():
    g = Geo()
    g.shell([ring(1.50, 0.050, 0.055, 20), ring(1.40, 0.058, 0.062, 20), ring(1.37, 0.19, 0.10, 20),
             ring(1.30, 0.225, 0.115, 20), ring(1.10, 0.185, 0.12, 20), ring(0.98, 0.17, 0.11, 20)])
    g.cyl((0, 0, 0.02), (0, 0, 1.0), 0.02)
    g.shell([ring(0.02, 0.22, n=32), ring(0.0, 0.22, n=32)])
    return g


# ───────────────────────── 材质 ─────────────────────────
def _nodes(m):
    try:
        if m.node_tree is None:
            m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    return nt


def _bsdf(nt, color, rough, metal=0.0, spec=None):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if spec is not None and 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = spec
    return b


def diffuser_parts(key):
    """透光材料的能量分配（都是 0..1，加起来 ≤ 1）：直接透过、散射透过、正面反射。"""
    name, stops, haze, kind, tint = DIFFUSERS[key]
    T = 2.0 ** -stops
    # 玻璃 / 亚克力的菲涅尔反光只加在朝向观察者的一面（外观），透过的光不再额外扣
    ts, td = T * (1.0 - haze), T * haze
    if kind == 'net':
        r = 0.02                           # 黑网：没透过去的都被黑线吸收
    elif kind == 'glass':
        r = 0.0
    else:
        r = max(0.0, 0.92 - T)             # 白色材料约 8% 被吸收，其余反射回来（正面也是一块反光板）
    return ts, td, r, kind, tint


def transmission(key):
    """材料的总透过率（测光表用）。不透光的材料返回 None。"""
    if key.startswith('dif_') and key[4:] in DIFFUSERS:
        ts, td, r, kind, tint = diffuser_parts(key[4:])
        return ts + td
    return None


def _diffuser(m, nt, out, key):
    """真实透光：透明（直透，光源的影子和硬影还在）+ 半透明（散射成柔光）+ 漫反射（正面反光），
    按厂家减光档数分配能量。玻璃 / 亚克力外面再套一层菲涅尔镜面反光。黑网的网眼是真的孔。"""
    N, L = nt.nodes, nt.links
    ts, td, r, kind, tint = diffuser_parts(key)

    def col(k):
        return (tint[0] * k, tint[1] * k, tint[2] * k, 1.0)
    if kind == 'net':
        # 两个方向的黑线，开孔面积正好 = 透过率：(1−c)² = T
        c = 1.0 - math.sqrt(ts)
        tc = N.new('ShaderNodeTexCoord')
        sep = N.new('ShaderNodeSeparateXYZ')
        L.new(tc.outputs['Object'], sep.inputs[0])
        open_ = None
        for axis in ('X', 'Y'):
            mul = N.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = 280.0      # 网眼约 3.6 毫米
            L.new(sep.outputs[axis], mul.inputs[0])
            fr = N.new('ShaderNodeMath')
            fr.operation = 'FRACT'
            L.new(mul.outputs[0], fr.inputs[0])
            gt = N.new('ShaderNodeMath')
            gt.operation = 'GREATER_THAN'
            gt.inputs[1].default_value = c
            L.new(fr.outputs[0], gt.inputs[0])
            if open_ is None:
                open_ = gt
            else:
                both = N.new('ShaderNodeMath')
                both.operation = 'MULTIPLY'
                L.new(open_.outputs[0], both.inputs[0])
                L.new(gt.outputs[0], both.inputs[1])
                open_ = both
        thread = _bsdf(nt, (0.01, 0.01, 0.01), 0.9)
        tr = N.new('ShaderNodeBsdfTransparent')
        mix = N.new('ShaderNodeMixShader')
        L.new(open_.outputs[0], mix.inputs[0])
        L.new(thread.outputs[0], mix.inputs[1])
        L.new(tr.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs[0])
        m.diffuse_color = (0.02, 0.02, 0.02, 0.5)
    else:
        tr = N.new('ShaderNodeBsdfTransparent')
        tr.inputs[0].default_value = col(ts)
        tl = N.new('ShaderNodeBsdfTranslucent')
        tl.inputs[0].default_value = col(td)
        df = N.new('ShaderNodeBsdfDiffuse')
        df.inputs[0].default_value = col(r)
        a1 = N.new('ShaderNodeAddShader')
        L.new(tr.outputs[0], a1.inputs[0])
        L.new(tl.outputs[0], a1.inputs[1])
        a2 = N.new('ShaderNodeAddShader')
        L.new(a1.outputs[0], a2.inputs[0])
        L.new(df.outputs[0], a2.inputs[1])
        last = a2
        if kind in ('glass', 'acrylic'):
            gl = N.new('ShaderNodeBsdfGlossy')
            gl.inputs['Roughness'].default_value = 0.0 if key == 'GLASS' else 0.05 if kind == 'acrylic' else 0.25
            fz = N.new('ShaderNodeFresnel')
            fz.inputs['IOR'].default_value = 1.5
            # 只在朝着观察方向的那一面算菲涅尔：从背面来的光线 Fresnel 节点会当成“在玻璃里面”（全反射），把透过来的光都变成反射
            geo = N.new('ShaderNodeNewGeometry')
            front = N.new('ShaderNodeMath')
            front.operation = 'SUBTRACT'
            front.inputs[0].default_value = 1.0
            L.new(geo.outputs['Backfacing'], front.inputs[1])
            fk = N.new('ShaderNodeMath')
            fk.operation = 'MULTIPLY'
            L.new(fz.outputs[0], fk.inputs[0])
            L.new(front.outputs[0], fk.inputs[1])
            mx = N.new('ShaderNodeMixShader')
            L.new(fk.outputs[0], mx.inputs[0])
            L.new(a2.outputs[0], mx.inputs[1])
            L.new(gl.outputs[0], mx.inputs[2])
            last = mx
        L.new(last.outputs[0], out.inputs[0])
        a = 0.15 if kind == 'glass' and key == 'GLASS' else 1.0 - 0.6 * (ts + td)
        m.diffuse_color = (*col(min(1.0, 0.35 + r + td * 0.5))[:3], max(0.12, a))
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m['ps_transmission'] = transmission('dif_' + key)
    m['ps_ts'], m['ps_td'] = ts, td
    return m


SIMPLE_MATS = {  # 颜色, 粗糙度, 金属度, 高光
    'metal': ((0.02, 0.02, 0.02), 0.4, 1.0, None),
    'body': ((0.025, 0.025, 0.027), 0.5, 0.0, None),
    'accent': ((0.6, 0.6, 0.6), 0.35, 1.0, None),
    'black': ((0.008, 0.008, 0.008), 0.95, 0.0, 0.1),
    'white': ((0.85, 0.85, 0.85), 0.9, 0.0, 0.2),
    'silver': ((0.9, 0.9, 0.9), 0.3, 1.0, None),
    'gold': ((0.95, 0.68, 0.30), 0.3, 1.0, None),
    'mirror': ((0.95, 0.95, 0.95), 0.02, 1.0, None),
    'paper': ((0.18, 0.18, 0.18), 0.92, 0.0, 0.2),
    'floor': ((0.16, 0.16, 0.16), 0.7, 0.0, None),
    'void': ((0.004, 0.004, 0.004), 1.0, 0.0, 0.0),
    'subject': ((0.60, 0.44, 0.35), 0.48, 0.0, None),
    'eye': ((0.85, 0.85, 0.83), 0.12, 0.0, None),
    'iris': ((0.045, 0.028, 0.02), 0.15, 0.0, None),
    'frost': ((0.9, 0.9, 0.9), 0.55, 0.0, None),
    'brass': ((0.75, 0.55, 0.25), 0.35, 1.0, None),
    'glass': ((0.02, 0.02, 0.03), 0.03, 0.0, 1.0),
}


def material(key):
    name = 'PS ' + key
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt = _nodes(m)
    N, Lk = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial')
    if key.startswith('shell_'):  # 附件外壳：外面黑布，里面银或白
        o = _bsdf(nt, (0.012, 0.012, 0.012), 0.9, 0.0, 0.1)
        i = _bsdf(nt, (0.85, 0.85, 0.85), 0.45, 1.0) if key.endswith('silver') else \
            _bsdf(nt, (0.85, 0.85, 0.85), 0.8, 0.0, 0.2)
        geo = N.new('ShaderNodeNewGeometry')
        mix = N.new('ShaderNodeMixShader')
        Lk.new(geo.outputs['Backfacing'], mix.inputs[0])
        Lk.new(o.outputs[0], mix.inputs[1])
        Lk.new(i.outputs[0], mix.inputs[2])
        Lk.new(mix.outputs[0], out.inputs[0])
        m.diffuse_color = (0.03, 0.03, 0.03, 1)
        return m
    if key.startswith('dif_'):
        return _diffuser(m, nt, out, key[4:])
    if key == 'poly':                   # 泡沫板（聚苯乙烯）：很白很哑，表面一粒粒的珠子
        b = _bsdf(nt, (0.86, 0.86, 0.85), 0.95, 0.0, 0.15)
        tc = N.new('ShaderNodeTexCoord')
        vo = N.new('ShaderNodeTexVoronoi')
        vo.inputs['Scale'].default_value = 260.0
        Lk.new(tc.outputs['Object'], vo.inputs['Vector'])
        bump = N.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.25
        bump.inputs['Distance'].default_value = 0.0015
        Lk.new(vo.outputs['Distance'], bump.inputs['Height'])
        Lk.new(bump.outputs[0], b.inputs['Normal'])
        Lk.new(b.outputs[0], out.inputs[0])
        m.diffuse_color = (0.93, 0.93, 0.92, 1)
        return m
    if key in ('acr_black', 'acr_white'):   # 亚克力板：镜面一样的倒影（产品摄影的黑 / 白反光台）
        col = (0.004, 0.004, 0.004) if key == 'acr_black' else (0.8, 0.8, 0.8)
        b = _bsdf(nt, col, 0.04, 0.0, 0.5)
        if 'Coat Weight' in b.inputs:
            b.inputs['Coat Weight'].default_value = 1.0
            b.inputs['Coat Roughness'].default_value = 0.02
        Lk.new(b.outputs[0], out.inputs[0])
        m.diffuse_color = (0.02, 0.02, 0.02, 1) if key == 'acr_black' else (0.9, 0.9, 0.9, 1)
        return m
    if key == 'cookie':                 # 斑驳光板：涂黑的板上开不规则的洞，光从洞里漏过去
        tc = N.new('ShaderNodeTexCoord')
        nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 5.0
        nz.inputs['Detail'].default_value = 3.0
        nz.inputs['Roughness'].default_value = 0.55
        Lk.new(tc.outputs['Object'], nz.inputs['Vector'])
        th = N.new('ShaderNodeMath')
        th.operation = 'GREATER_THAN'
        th.inputs[1].default_value = 0.56
        Lk.new(nz.outputs['Fac'], th.inputs[0])
        board = _bsdf(nt, (0.02, 0.018, 0.016), 0.8)
        tr = N.new('ShaderNodeBsdfTransparent')
        mix = N.new('ShaderNodeMixShader')
        Lk.new(th.outputs[0], mix.inputs[0])
        Lk.new(board.outputs[0], mix.inputs[1])
        Lk.new(tr.outputs[0], mix.inputs[2])
        Lk.new(mix.outputs[0], out.inputs[0])
        m.diffuse_color = (0.05, 0.045, 0.04, 1)
        return m
    if key in ('diffusion', 'sheer'):  # 柔光布 / 纱帘：漫透射
        tr = N.new('ShaderNodeBsdfTranslucent')
        tr.inputs[0].default_value = (0.92, 0.92, 0.92, 1)
        other = N.new('ShaderNodeBsdfDiffuse' if key == 'diffusion' else 'ShaderNodeBsdfTransparent')
        other.inputs[0].default_value = (0.9, 0.9, 0.9, 1) if key == 'diffusion' else (1, 1, 1, 1)
        mix = N.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = 0.3 if key == 'diffusion' else 0.45
        Lk.new(tr.outputs[0], mix.inputs[1])
        Lk.new(other.outputs[0], mix.inputs[2])
        Lk.new(mix.outputs[0], out.inputs[0])
        m.diffuse_color = (0.9, 0.9, 0.9, 0.6 if key == 'diffusion' else 0.35)
        return m
    if key == 'fabric':  # 手绘油画布：两种色调的大块云纹 + 中间略亮 + 布纹凹凸
        tc = N.new('ShaderNodeTexCoord')
        n1 = N.new('ShaderNodeTexNoise')
        n1.inputs['Scale'].default_value = 0.9
        n1.inputs['Detail'].default_value = 9.0
        n1.inputs['Roughness'].default_value = 0.62
        n1.inputs['Distortion'].default_value = 0.8
        sph = N.new('ShaderNodeTexGradient')
        sph.gradient_type = 'SPHERICAL'
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Location'].default_value = (0, -2.2 / 2.6, -1.45 / 2.6)
        mp.inputs['Scale'].default_value = (1 / 2.6, 1 / 2.6, 1 / 2.6)
        Lk.new(tc.outputs['Object'], n1.inputs['Vector'])
        Lk.new(tc.outputs['Object'], mp.inputs['Vector'])
        Lk.new(mp.outputs[0], sph.inputs[0])
        a1 = N.new('ShaderNodeMath')
        a1.operation = 'MULTIPLY_ADD'
        a1.inputs[1].default_value = 1.5
        a1.inputs[2].default_value = -0.45
        Lk.new(n1.outputs[0], a1.inputs[0])
        a2 = N.new('ShaderNodeMath')
        a2.operation = 'MULTIPLY_ADD'
        a2.inputs[1].default_value = 0.55
        Lk.new(sph.outputs[1], a2.inputs[0])
        Lk.new(a1.outputs[0], a2.inputs[2])
        a2.use_clamp = True
        ca, cb = N.new('ShaderNodeRGB'), N.new('ShaderNodeRGB')
        ca.name, cb.name = 'A', 'B'
        mix = N.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        Lk.new(a2.outputs[0], mix.inputs[0])
        Lk.new(ca.outputs[0], mix.inputs[6])
        Lk.new(cb.outputs[0], mix.inputs[7])
        b = _bsdf(nt, (0.2, 0.2, 0.2), 0.88, 0.0, 0.25)
        Lk.new(mix.outputs[2], b.inputs['Base Color'])
        n2 = N.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = 260.0
        Lk.new(tc.outputs['Object'], n2.inputs['Vector'])
        bump = N.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.12
        Lk.new(n2.outputs[0], bump.inputs['Height'])
        Lk.new(bump.outputs[0], b.inputs['Normal'])
        Lk.new(b.outputs[0], out.inputs[0])
        return m
    if key == 'display':
        b = _bsdf(nt, (0.01, 0.01, 0.012), 0.1)
        b.inputs['Emission Color'].default_value = (0.5, 0.75, 1.0, 1)
        b.inputs['Emission Strength'].default_value = 0.4
        Lk.new(b.outputs[0], out.inputs[0])
        m.diffuse_color = (0.15, 0.3, 0.45, 1)
        return m
    color, rough, metal, sp = SIMPLE_MATS[key]
    b = _bsdf(nt, color, rough, metal, sp)
    if key == 'subject' and 'Subsurface Weight' in b.inputs:
        b.inputs['Subsurface Weight'].default_value = 0.2
        b.inputs['Subsurface Radius'].default_value = (0.012, 0.006, 0.004)
    Lk.new(b.outputs[0], out.inputs[0])
    m.diffuse_color = (*[min(1, c * 2.5 + 0.03) for c in color], 1)
    m.metallic = metal
    m.roughness = rough
    return m


# ───────────────────────── 图案片（聚光灯节点） ─────────────────────────
def build_gobo(L, pattern, half_angle, rot, soft):
    try:
        if L.node_tree is None or not L.use_nodes:
            L.use_nodes = True
    except Exception:
        pass
    nt = L.node_tree
    if nt is None:
        return
    N, Lk = nt.nodes, nt.links
    N.clear()
    out = N.new('ShaderNodeOutputLight')
    em = N.new('ShaderNodeEmission')
    Lk.new(em.outputs[0], out.inputs[0])
    if pattern == 'NONE':
        return
    e = 0.006 + 0.2 * soft

    def math_(op, a, b=None, c=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk.new(v, n.inputs[i])
        return n.outputs[0]

    def thresh(v, t, invert=False, k=1.0):
        n = N.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        Lk.new(v, n.inputs[0])
        n.inputs[1].default_value = t - e * k
        n.inputs[2].default_value = t + e * k
        n.inputs[3].default_value = 1.0 if invert else 0.0
        n.inputs[4].default_value = 0.0 if invert else 1.0
        return n.outputs[0]

    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    Lk.new(tc.outputs['Normal'], sep.inputs[0])
    nz = math_('MULTIPLY', sep.outputs[2], -math.tan(half_angle))
    comb = N.new('ShaderNodeCombineXYZ')
    Lk.new(math_('DIVIDE', sep.outputs[0], nz), comb.inputs[0])
    Lk.new(math_('DIVIDE', sep.outputs[1], nz), comb.inputs[1])
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    Lk.new(comb.outputs[0], mp.inputs[0])
    uv = N.new('ShaderNodeSeparateXYZ')
    Lk.new(mp.outputs[0], uv.inputs[0])
    u, v = uv.outputs[0], uv.outputs[1]
    if pattern == 'BLINDS':
        w = N.new('ShaderNodeTexWave')
        w.wave_type = 'BANDS'
        w.bands_direction = 'Y'
        w.inputs['Scale'].default_value = 2.2
        Lk.new(mp.outputs[0], w.inputs[0])
        fac = math_('MULTIPLY', thresh(w.outputs[1], 0.42, k=1.5),
                    math_('MULTIPLY', thresh(math_('ABSOLUTE', u), 0.62, True),
                          thresh(math_('ABSOLUTE', v), 0.8, True)))
    elif pattern == 'SLIT':
        fac = thresh(math_('ABSOLUTE', v), 0.1, True, 0.5)
    elif pattern == 'LEAVES':
        n = N.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 2.4
        n.inputs['Detail'].default_value = 3.0
        Lk.new(mp.outputs[0], n.inputs['Vector'])
        fac = thresh(n.outputs[0], 0.5, k=0.4)
    elif pattern == 'DOTS':
        n = N.new('ShaderNodeTexVoronoi')
        n.inputs['Scale'].default_value = 4.0
        Lk.new(mp.outputs[0], n.inputs['Vector'])
        fac = thresh(n.outputs[0], 0.3, True)
    else:  # WINDOW：两列三行的窗格
        au, av = math_('ABSOLUTE', u), math_('ABSOLUTE', v)
        f1 = thresh(au, 0.02)
        f2 = thresh(au, 0.5, True)
        f3 = thresh(math_('ABSOLUTE', math_('SUBTRACT', av, 0.25)), 0.02)
        f4 = thresh(av, 0.75, True)
        fac = math_('MULTIPLY', math_('MULTIPLY', f1, f2), math_('MULTIPLY', f3, f4))
    Lk.new(fac, em.inputs[1])


# ───────────────────────── 对象工具 ─────────────────────────
KINDS = ('LIGHT', 'CARD', 'CAMERA', 'STUDIO', 'SUBJECT', 'TARGET', 'HAZE', 'ROOM', 'WINDOW')


def redraw_views():
    """重画所有 3D 视图（手柄的 test_select 里拿不到 context.area，所以按窗口找）。"""
    try:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == 'VIEW_3D':
                    a.tag_redraw()
    except Exception:
        pass


def get_coll(scene):
    for c in scene.collection.children:
        if c.get('ps_coll'):
            return c
    c = bpy.data.collections.new('Catchlight')
    c['ps_coll'] = 1
    scene.collection.children.link(c)
    return c


def new_obj(scene, name, data, parent=None, part=None):
    ob = bpy.data.objects.new(name, data)
    get_coll(scene).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if part:
        ob['ps_part'] = part
    return ob


def set_mesh(ob, geo, mats):
    old = ob.data
    me = geo.to_mesh(ob.name)
    for m in mats:
        me.materials.append(m)
    ob.data = me
    if old is not None and old.users == 0:
        bpy.data.meshes.remove(old)


def part(root, name):
    for c in root.children_recursive:
        if c.get('ps_part') == name:
            return c
    return None


def find_root(ob):
    while ob is not None:
        if getattr(ob, 'ps', None) and ob.ps.kind in KINDS:
            return ob
        ob = ob.parent
    return None


def roots(scene, kind):
    return [o for o in scene.objects if o.ps.kind == kind]


def get_target(scene, create=True):
    for o in scene.objects:
        if o.ps.kind == 'TARGET':
            return o
    if not create:
        return None
    # 主体瞄准点：三个圆环的线框小球。只在布光视图里看得见，渲染里完全不可见。
    g = Geo()
    r, n = 0.07, 32
    for axis in ('Z', 'X', 'Y'):
        M = Matrix.Identity(4) if axis == 'Z' else Matrix.Rotation(math.pi / 2, 4, 'X' if axis == 'X' else 'Y')
        a = g.add_ring(ring(0.0, r, n=n), M)
        g.f.append(tuple(a))
        g.m.append(0)
    t = new_obj(scene, T('Subject Target'), g.to_mesh('target'))
    t.display_type = 'WIRE'
    t.hide_render = True
    for k in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission',
              'visible_volume_scatter', 'visible_shadow'):
        try:
            setattr(t, k, False)
        except Exception:
            pass
    t.lock_rotation = (True, True, True)
    t.lock_scale = (True, True, True)
    t.location = (0, 0, 1.55)
    t.ps.kind = 'TARGET'
    return t


def target_loc_scene(scene):
    t = get_target(scene)
    return t.matrix_world.translation.copy()


def target_loc(root):
    t = root.ps.target
    return t.matrix_world.translation.copy() if t else Vector((0, 0, 1.5))


def set_target(scene, loc, follow=None):
    """把主体瞄准点放到世界坐标 loc。follow = 某个物体时，瞄准点挂到它身上：它被移动、旋转时，
    所有灯、板子、相机会一直盯着它转（除非手动关掉某件器材的“对准主体”）。"""
    t = get_target(scene)
    t.parent = None
    t.matrix_world = Matrix.Translation(Vector(loc))
    if follow is not None and follow != t:
        t.parent = follow
        t.matrix_parent_inverse = follow.matrix_world.inverted()
        t.matrix_world = Matrix.Translation(Vector(loc))
    t['ps_follow'] = follow.name if follow is not None else ''
    return t


def subject_center(ob):
    """物体（含子物体）的包围盒中心；人像类高个子取眼睛高度附近。"""
    bb = world_bbox([ob])
    if bb is None:
        return ob.matrix_world.translation.copy()
    lo, hi = bb
    c = (lo + hi) / 2
    h = hi.z - lo.z
    return Vector((c.x, c.y, lo.z + h * (0.9 if h > 1.2 else 0.55)))


def delete_rig(root):
    obs = list(root.children_recursive) + [root]
    for o in obs:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            if isinstance(d, bpy.types.Mesh):
                bpy.data.meshes.remove(d)
            elif isinstance(d, bpy.types.Light):
                bpy.data.lights.remove(d)
            elif isinstance(d, bpy.types.Camera):
                bpy.data.cameras.remove(d)


def clear(scene, kinds):
    for o in [o for o in scene.objects if o.ps.kind in kinds]:
        delete_rig(o)


def place(root, az_deg, dist):
    t = target_loc(root)
    a = math.radians(az_deg)
    root.location = (t.x + dist * math.sin(a), t.y - dist * math.cos(a), 0.0)


def polar(root):
    t = target_loc(root)
    dx, dy = root.location.x - t.x, root.location.y - t.y
    return t, math.hypot(dx, dy), math.atan2(dx, -dy)


def _aim(pivot, p):
    for c in pivot.constraints:
        if c.type == 'TRACK_TO':
            c.mute = not p.aim
    if not p.aim:
        pivot.rotation_euler = Euler((math.radians(90) + p.tilt, 0, p.pan), 'XYZ')
    else:
        pivot.rotation_euler = (0, 0, 0)


def aim_angles(pivot):
    """从当前朝向反推俯仰和水平角（关掉“对准主体”时不跳变）。"""
    d = -(pivot.matrix_world.col[2].xyz).normalized()
    return math.asin(max(-1, min(1, d.z))), math.atan2(-d.x, d.y)


def _track(ob, target):
    c = ob.constraints.new('TRACK_TO')
    c.target = target
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'


# ───────────────────────── 相机与曝光 ─────────────────────────
def camera_root(scene):
    r = find_root(scene.camera) if scene.camera else None
    if r and r.ps.kind == 'CAMERA':
        return r
    cams = roots(scene, 'CAMERA')
    return cams[0] if cams else None


def shutter_time(scene):
    r = camera_root(scene)
    return 1.0 / (r.ps.shutter if r else 125)


def iso(scene):
    r = camera_root(scene)
    return r.ps.iso if r else 100


def sensor_crop(p):
    """按画幅比例裁出来的传感器有效区域 (长边, 短边)，毫米。"""
    bd = BODIES[p.body]
    sw, sh = bd['sw'], bd['sh']
    a, b = ASPECTS.get(getattr(p, 'aspect', 'A32'), (3, 2))
    r = a / b
    return (sw, sw / r) if r >= sw / sh else (sh * r, sh)


def aspect_label(p):
    a, b = ASPECTS.get(getattr(p, 'aspect', 'A32'), (3, 2))
    return ('%d:%d' % (b, a)) if p.portrait else ('%d:%d' % (a, b))


def apply_camera(scene):
    """把相机的光圈 / ISO / 白平衡 / 画幅写进场景。"""
    r = camera_root(scene)
    if not r:
        return
    p = r.ps
    vs = scene.view_settings
    vs.exposure = math.log2(p.iso / 100.0) - 2 * math.log2(p.fstop / 8.0)
    try:
        vs.use_white_balance = True
        vs.white_balance_temperature = p.wb
        vs.white_balance_tint = 10.0  # Blender 的白平衡以 D65 为“色调 10”；保持中性
    except Exception:
        pass
    cw, ch = sensor_crop(p)
    long_edge = 2400
    short = int(round(long_edge * ch / cw / 2) * 2)
    rd = scene.render
    rd.resolution_x, rd.resolution_y = (short, long_edge) if p.portrait else (long_edge, short)
    rd.resolution_percentage = 100
    for o in roots(scene, 'LIGHT'):
        refresh_light(o, scene, geometry=False)
    if scene.world and scene.world.get('ps_world'):
        apply_world(scene)


def focus_distance(scene, cam, depsgraph=None):
    """自动对焦：沿镜头方向打一条射线，对到主体的表面（脸、产品正面），而不是主体中心。
    射线会穿过相机自己的机身、灯具、旗板等器材；什么都没打到就返回 None。"""
    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world
    origin = mw.translation.copy()
    d = -(mw.col[2].xyz).normalized()
    start = origin
    for _ in range(8):
        hit, loc, _n, _i, ob, _m = scene.ray_cast(dg, start, d)
        if not hit:
            return None
        root = find_root(ob.original) if ob else None
        if root is None or root.ps.kind == 'SUBJECT':
            return (loc - origin).length
        if root.ps.kind == 'STUDIO':
            return None
        start = loc + d * 0.01
    return None


def update_focus(scene, depsgraph=None):
    """把相机的对焦距离设到主体表面；没打到主体就对到瞄准点。返回是否改了数值。"""
    cam = scene.camera
    r = find_root(cam) if cam else None
    if r is None or r.ps.kind != 'CAMERA' or cam.type != 'CAMERA':
        return False
    dist = None
    try:
        dist = focus_distance(scene, cam, depsgraph)
    except Exception:
        dist = None
    if dist is None:
        dist = (target_loc(r) - cam.matrix_world.translation).length
    dist = max(0.05, dist)
    dof = cam.data.dof
    if dof.focus_object is not None:
        dof.focus_object = None
    if abs(dof.focus_distance - dist) > 0.002:
        dof.focus_distance = dist
        return True
    return False


def refresh_camera(root, scene, geometry=True):
    p = root.ps
    cam = part(root, 'camera')
    body = part(root, 'body')
    if cam is None:
        return
    lens = LENSES[p.lens]
    if geometry:
        drop = ball_drop(p.portrait)
        set_mesh(root, geo_stand(p.height, tripod=True, ball=drop), [material('metal'), material('body'), material('brass')])
        cam.location = (0, 0, p.height)
        _camera_head(root, scene, cam, drop)
        if body:
            set_mesh(body, geo_camera(lens, p.portrait), [material('body'), material('accent'), material('glass')])
    cd = cam.data
    bd = BODIES[p.body]
    cw, ch = sensor_crop(p)                # 画幅比例 = 裁传感器
    if p.portrait:
        cd.sensor_fit = 'VERTICAL'
        cd.sensor_height, cd.sensor_width = cw, ch
    else:
        cd.sensor_fit = 'HORIZONTAL'
        cd.sensor_width, cd.sensor_height = cw, ch
    cd.lens = p.focal
    # 构图上下移：用镜头移轴实现（相机仍对准主体的眼睛，只是画面上下挪）。frame_y 以画面高度为单位，−1/6 = 眼睛落在上三分线
    cd.shift_x = 0.0
    cd.shift_y = p.frame_y * (1.0 if p.portrait else ch / cw)
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = p.fstop
    cd.dof.focus_object = None          # 对焦距离由 ui 里的延时任务算（打射线到主体表面）
    _aim(cam, p)
    # 近裁剪面放到镜头前端之外：否则在实体显示的相机视角里，相机自己的镜头模型会挡住整个画面（只看到一个大圆筒）
    front = 0.0
    if body is not None and body.data is not None:
        mb = body.matrix_local
        for v in body.data.vertices:
            front = max(front, -(mb @ v.co).z)
    cd.clip_start = max(0.05, front + 0.01)
    if scene.camera == cam:
        apply_camera(scene)


def _camera_head(root, scene, cam, drop):
    """球形云台：球和球碗在三脚架上不动；快装板、夹座挂在相机下面跟着俯仰；球颈一头在夹座、另一头用约束始终拉到球心。
    这样相机怎么俯仰、怎么摇，云台看着都是连着的，相机自己的位置和朝向一点不受影响。旧文件没有这些零件：这里补上。"""
    p = root.ps
    ball = part(root, 'ball')
    if ball is None:
        ball = new_obj(scene, root.name + '.ball', None, root, 'ball')
        ball.empty_display_size = 0.001
        ball.hide_select = True
        ball.hide_render = True
    ball.location = (0, 0, p.height - drop)
    hd = part(root, 'chead')
    if hd is None:
        hd = new_obj(scene, root.name + '.chead', bpy.data.meshes.new('ch'), cam, 'chead')
    set_mesh(hd, geo_camhead(p.portrait), [material('body')])
    nk = part(root, 'neck')
    if nk is None:
        nk = new_obj(scene, root.name + '.neck', bpy.data.meshes.new('nk'), cam, 'neck')
        c = nk.constraints.new('STRETCH_TO')
        c.target = ball
        c.rest_length = NECK_LEN
        c.volume = 'NO_VOLUME'
        set_mesh(nk, geo_neck(), [material('metal')])
    nk.location = (0, -(cam_bottom(p.portrait) + 0.026), 0)


def use_camera(scene, root):
    """左边 / 取景视图改用这台相机（多台相机时切换“在用”的那一台）。"""
    cam = part(root, 'camera') if root is not None and root.ps.kind == 'CAMERA' else None
    if cam is None:
        return False
    scene.camera = cam
    apply_camera(scene)
    try:
        update_focus(scene)
    except Exception:
        pass
    redraw_views()
    return True


def camera_in_use(scene, root):
    return scene.camera is not None and part(root, 'camera') == scene.camera


def truck(root, right=0.0, forward=0.0):
    """整台相机沿自己的朝向在地面上平移：right 往右（米），forward 往前。高度不变。"""
    cam = part(root, 'camera') or root
    f = -(cam.matrix_world.col[2].xyz)
    f.z = 0.0
    if f.length < 1e-5:
        f = cam.matrix_world.col[1].xyz.copy()        # 垂直俯拍：画面的“上”当前
        f.z = 0.0
    f = f.normalized() if f.length > 1e-5 else Vector((0, 1, 0))
    r = Vector((f.y, -f.x, 0.0))
    root.location = root.location + r * right + f * forward


RIG_PARTS = {'camera', 'body', 'chead', 'neck', 'ball', 'pivot', 'head', 'mod', 'lamp', 'egg', 'arm', 'boom', 'tip', 'card', 'stand'}


def _remove(obs):
    for o in obs:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            if isinstance(d, bpy.types.Mesh):
                bpy.data.meshes.remove(d)
            elif isinstance(d, bpy.types.Light):
                bpy.data.lights.remove(d)
            elif isinstance(d, bpy.types.Camera):
                bpy.data.cameras.remove(d)


def prune(scene):
    """器材是一整套：用 Blender 自己的删除只删掉了其中一件时，把剩下的一起清掉。
    - 相机这一套里相机本体没了（在大纲里单删了相机）→ 机身、云台、三脚架一起删；
    - 支架 / 根物体被删、零件成了没人要的孤儿 → 零件一起删。
    在用的相机被删了，就换成剩下的第一台。返回删了几个物体。"""
    dead = []
    for o in list(scene.objects):
        if o.ps.kind == 'CAMERA' and part(o, 'camera') is None:
            dead += [c for c in o.children_recursive] + [o]
    for o in list(scene.objects):
        if o in dead or o.parent is not None or o.get('ps_part') not in RIG_PARTS:
            continue
        if o.ps.kind in KINDS:
            continue
        dead += [c for c in o.children_recursive if c not in dead] + [o]
    seen, uniq = set(), []
    for o in dead:
        if o.name not in seen:
            seen.add(o.name)
            uniq.append(o)
    _remove(uniq)
    if scene.camera is None:
        cams = roots(scene, 'CAMERA')
        if cams:
            use_camera(scene, cams[0])
    return len(uniq)


def add_camera(scene, az=0.0, dist=2.6, height=1.55, body='A7M5', lens='L85', portrait=False):
    tgt = get_target(scene)
    with Lock():
        root = new_obj(scene, T('Camera'), bpy.data.meshes.new('cam'))
        _lock_to_floor(root)
        p = root.ps
        p.kind = 'CAMERA'
        p.target = tgt
        p.body, p.lens, p.portrait, p.height = body, lens, portrait, height
        p.focal = LENSES[lens]['focal']
        p.fstop = 8.0
        cd = bpy.data.cameras.new(T('Camera'))
        cd.display_size = 0.12
        cd.clip_start = 0.05
        cd.clip_end = 100
        cam = new_obj(scene, root.name + '.cam', cd, root, 'camera')
        _track(cam, tgt)
        b = new_obj(scene, root.name + '.body', bpy.data.meshes.new('b'), cam, 'body')
        b.visible_camera = False
        place(root, az, dist)
    scene.camera = cam
    refresh_camera(root, scene)
    return root


# ───────────────────────── 灯 ─────────────────────────
def _lock_to_floor(root):
    """整件器材只能贴着地面平移；高度、朝向用面板调。"""
    root.lock_location = (False, False, True)
    root.lock_rotation = (True, True, True)
    root.lock_scale = (True, True, True)


STAND_MATS = ('metal', 'body', 'brass')


def refresh_stand(root, scene):
    """灯架（普通 / C 架横臂 / 隐藏）、高度、横臂。
    根 → arm（只水平转向主体）→ tip（横臂末端）；pivot 仍挂在根下，用“复制位置”跟着 tip，
    这样关掉“对准主体”时灯头的朝向不会跟着横臂转。"""
    p = root.ps
    pivot = part(root, 'pivot')
    arm = part(root, 'arm')
    if arm is None:
        arm = new_obj(scene, root.name + '.arm', None, root, 'arm')
        arm.empty_display_size = 0.02
        c = arm.constraints.new('LOCKED_TRACK')
        c.target = p.target
        c.track_axis = 'TRACK_Y'
        c.lock_axis = 'LOCK_Z'
        new_obj(scene, root.name + '.boom', bpy.data.meshes.new('boom'), arm, 'boom')
        tip = new_obj(scene, root.name + '.tip', None, arm, 'tip')
        tip.empty_display_size = 0.02
        c = pivot.constraints.new('COPY_LOCATION')
        c.target = tip
        pivot.constraints.move(len(pivot.constraints) - 1, 0)
    boom, tip = part(root, 'boom'), part(root, 'tip')
    mats = [material(k) for k in STAND_MATS]
    L = p.boom if p.stand == 'CSTAND' else 0.0
    geo = Geo() if p.stand == 'NONE' else geo_cstand(p.height) if p.stand == 'CSTAND' else geo_stand(p.height)
    set_mesh(root, geo, mats)
    arm.location = (0, 0, p.height)
    tip.location = (0, L, 0)
    pivot.location = (0, 0, p.height)
    set_mesh(boom, geo_boom(L), mats)


def pivot_world(root):
    """灯头转轴的世界位置（算上横臂）。"""
    p = root.ps
    base = Vector((root.location.x, root.location.y, root.location.z + p.height))
    L = p.boom if p.stand == 'CSTAND' else 0.0
    if L > 0:
        d = target_loc(root) - base
        d.z = 0
        if d.length > 1e-5:
            base += d.normalized() * L
    return base


def light_beam_gain(p):
    """当前光束角（度）和相对标准罩的轴上增益（档）。"""
    md = MODIFIERS[p.modifier]
    beam, gain = md['beam'], md['gain']
    if md['zoom']:
        b0, b1, g0, g1 = md['zoom']
        beam = max(b0, min(b1, p.beam))
        gain = g0 + (g1 - g0) * (beam - b0) / (b1 - b0)
    if md['optic'] == 'AREA' and GRIDS[p.grid]:
        beam = min(beam, GRIDS[p.grid][0])
        gain += GRIDS[p.grid][1]
    if has_diffusion(md):
        if not p.diff_inner:
            gain += 0.6                       # 少一层柔光布：亮约 2/3 档
        if not p.diff_outer:
            gain += 0.8                       # 去掉外层：中间出现热点，更亮、更硬
            beam = min(beam, 80)
    return beam, gain


def has_diffusion(md):
    return md['body'] in ('softbox',) or md['cat'] in ('Octa', 'Parabolic')


def emitter_scale(p):
    """没有外层柔光布时，看起来亮的只剩中间一块（热点）：发光面缩小。"""
    md = MODIFIERS[p.modifier]
    if has_diffusion(md) and not p.diff_outer:
        return 0.45 if p.diff_inner else 0.22
    return 1.0


def light_gn2(root, scene, full=False):
    """GN²（ISO100，米）。full=True 算满功率。"""
    p = root.ps
    fx = FIXTURES[p.fixture]
    gain = light_beam_gain(p)[1]
    frac = 1.0 if full else 2 ** (p.power - 10.0)
    if fx['kind'] == 'FLASH':
        return K2 * fx['ws'] * frac * 2 ** gain * hss_factor(scene)
    return 0.4 * fx['lux1m'] * frac * shutter_time(scene) * 2 ** gain


SYNC = 1.0 / 250   # 闪光同步速度


def hss_factor(scene):
    """快门快过同步速度时闪光灯走高速同步（HSS）：先损失约 2 档，之后像常亮灯一样随快门变暗。"""
    t = shutter_time(scene)
    return 1.0 if t >= SYNC * 0.999 else 0.25 * t / SYNC


def exposure_value(scene):
    """相机的曝光值 EV（ISO 100 下）。"""
    r = camera_root(scene)
    if not r:
        return 0.0
    p = r.ps
    return math.log2(p.fstop * p.fstop / shutter_time(scene)) - math.log2(p.iso / 100.0)


def lamp_distance(root):
    return max(0.05, (target_loc(root) - pivot_world(root)).length - root.get('ps_front', 0.0))


# 散射部分的数值积分比 Cycles 实测多算约 0.13 档（测试/diffusion_meter.py，丝绸 / 全网格布、离主体 0.45–2.1 米）
SCATTER_CAL = 0.91
# 不是 dif_ 透光材料、但也透光的板：(直透, 散射)
OTHER_TRANSMIT = {'sheer': (0.45, 0.3), 'cookie': (0.42, 0.0)}


def card_rects(cd, p=None):
    """板在自己（card 零件）坐标里的矩形：[(矩阵, 宽, 高)]。一般就一块；V 板是绕中缝折开的两片。测光表挡光用。"""
    if cd['geo'] == 'vflat':
        fold = getattr(p, 'fold', VFLAT_FOLD) if p is not None else VFLAT_FOLD
        th = (math.pi - max(0.0, min(math.pi, fold))) / 2
        return [(Matrix.Rotation(sgn * th, 4, 'Y') @ Matrix.Translation((sgn * cd['w'] / 2, 0, 0)), cd['w'], cd['h']) for sgn in (1, -1)]
    return [(Matrix.Identity(4), cd['w'], cd['h'])]


def card_span(cd, p=None):
    """板连同折角在内的外廓尺寸（宽, 高, 往前伸出多少）：手柄和灯位图摆位用。"""
    if cd['geo'] == 'vflat':
        fold = getattr(p, 'fold', VFLAT_FOLD) if p is not None else VFLAT_FOLD
        half = max(0.0, min(math.pi, fold)) / 2
        return 2 * cd['w'] * math.sin(half), cd['h'], cd['w'] * math.cos(half)
    return cd['w'], cd['h'], 0.0


def card_transmit(cd, p=None):
    """板的 (直透, 散射) 透过率；不透光返回 None。百叶窗、窗框按开口比例直透。"""
    key = cd['mat']
    if key.startswith('dif_') and key[4:] in DIFFUSERS:
        ts, td, _r, _k, _t = diffuser_parts(key[4:])
        return ts, td
    if key in OTHER_TRANSMIT:
        return OTHER_TRANSMIT[key]
    if cd['geo'] == 'blinds':
        # 叶片宽 4.6 厘米、间距 5 厘米：竖直方向被叶片挡掉的比例随角度变（默认 38° 时和以前一样是 0.35）
        a = getattr(p, 'slat', BLINDS_SLAT) if p is not None else BLINDS_SLAT
        return max(0.01, 0.875 * (1.0 - (0.046 * abs(math.sin(a)) + 0.002 * abs(math.cos(a))) / 0.05)), 0.0
    if cd['geo'] == 'window':
        return 0.88, 0.0
    return None


def path_transmission(root, scene):
    """灯到主体这一路上隔着的板，对主体处照度的影响（倍数，≤ 1，最低 1/256）。
    用解析的方法：灯→主体这条线和每块板的矩形求交（不用场景射线：Blender 的 ray_cast 在这里时有时无）。
    · 不透光的板（旗板等）挡在中间：按挡住算；
    · 透光材料：直透部分照常走，散射部分按“板被照亮的那一片 → 朗伯散射 → 到主体”数值积分（scatter_gain），
      所以板离主体越远、越小、灯的光束越窄，到主体的光越少——和实拍一样（厂家的减光档数是贴着材料测的）。
    · 后面再隔一块板就按它的总透过率再乘。"""
    try:
        p0 = pivot_world(root)
        tgt = target_loc(root)
        D = tgt - p0
        dist = D.length
        if dist < 1e-3:
            return 1.0
        hits = []
        for r in roots(scene, 'CARD'):
            card = part(r, 'card')
            if card is None or not r.visible_get():
                continue
            cd = CARDS[r.ps.card]
            for Ml, rw, rh in card_rects(cd, r.ps):          # V 板是两片，各算各的
                Mi = (card.matrix_world @ Ml).inverted()
                o = Mi @ p0
                e = Mi @ tgt
                dz = e.z - o.z
                if abs(dz) < 1e-9:
                    continue
                t = -o.z / dz
                if not (0.0 < t < 1.0):
                    continue
                q = o + (e - o) * t
                if cd['geo'] == 'disk':
                    inside = q.x * q.x + q.y * q.y <= (rw / 2) ** 2
                else:
                    inside = abs(q.x) <= rw / 2 and abs(q.y) <= rh / 2
                if inside:
                    hits.append((t, card, r, cd))
                    break
        if not hits:
            return 1.0
        hits.sort(key=lambda h: h[0])
        _t, card, r, cd = hits[0]
        tr = card_transmit(cd, r.ps)
        if tr is None:
            return 1 / 256
        ts, td = tr
        f = ts + (td * SCATTER_CAL * scatter_gain(root, card, r, p0, tgt) if td > 0 else 0.0)
        for _t1, _c1, r1, cd1 in hits[1:]:
            t1 = card_transmit(cd1, r1.ps)
            f *= (t1[0] + t1[1]) if t1 is not None else 0.0
        return max(1 / 256, min(1.0, f))
    except Exception as e:
        print('photo_studio: path_transmission', e)
        return 1.0


def scatter_gain(root, card_ob, card_root, p0, tgt, n=12):
    """透光板把灯光打散后，到主体处的照度 ÷ 没有板时灯直射主体的照度（按散射比例 1 算）。
    板分成 n×n 小块：每块被灯照多亮（灯的光束按 cosᵏ 衰减，k 由光束角定），再按朗伯散射 + 距离平方 + 两头的角度送到主体。"""
    beam = max(5.0, min(170.0, light_beam_gain(root.ps)[0]))
    k = math.log(0.5) / math.log(math.cos(math.radians(beam / 2)))
    pivot = part(root, 'pivot')
    axis = -(pivot.matrix_world.col[2].xyz).normalized() if pivot else (tgt - p0).normalized()
    cd = CARDS[card_root.ps.card]
    w, h = cd['w'], cd['h']
    M = card_ob.matrix_world
    nrm = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    e_dir = 1.0 / max(1e-6, (tgt - p0).length_squared)
    area = w * h / (n * n)
    tot = 0.0
    for i in range(n):
        for j in range(n):
            P = M @ Vector(((i + 0.5) / n * w - w / 2, (j + 0.5) / n * h - h / 2, 0.0))
            v1 = P - p0
            r1 = v1.length
            u1 = v1 / r1
            ca = u1.dot(axis)
            if ca <= 0:
                continue
            e_cell = (ca ** k) * abs(u1.dot(nrm)) / (r1 * r1)
            v2 = tgt - P
            r2 = v2.length
            if r2 < 1e-4:
                continue
            u2 = v2 / r2
            c_in = max(0.0, (-u2).dot(-axis))             # 测光球朝着灯
            tot += e_cell * abs(u2.dot(nrm)) * c_in * area / (math.pi * r2 * r2)
    return tot / e_dir


def meter(root, scene):
    """主体处的入射测光光圈（按当前 ISO），算上中间隔着的柔光布 / 网 / 玻璃。"""
    return math.sqrt(light_gn2(root, scene) * iso(scene) / 100.0 * path_transmission(root, scene)) / lamp_distance(root)


def power_for_f(root, scene, n):
    full = light_gn2(root, scene, full=True) * iso(scene) / 100.0
    d = lamp_distance(root)
    pw = 10.0 + math.log2(max(1e-9, n * n * d * d / full))
    lo = 10.0 - FIXTURES[root.ps.fixture]['stops']
    return max(lo, min(10.0, pw))


def power_text(root):
    p = root.ps
    fx = FIXTURES[p.fixture]
    v = fx['ws'] * 2 ** (p.power - 10.0)
    unit = 'Ws' if fx['kind'] == 'FLASH' else 'W'
    return ('%.0f %s' if v >= 10 else '%.1f %s') % (v, unit)


def gel_color(p):
    if p.gel == 'CUSTOM':
        return tuple(p.gel_color)
    return GELS[p.gel][1] or (1.0, 1.0, 1.0)


def refresh_light(root, scene, geometry=True):
    p = root.ps
    fx = FIXTURES[p.fixture]
    md = MODIFIERS[p.modifier]
    pivot, head, mod, lamp = (part(root, k) for k in ('pivot', 'head', 'mod', 'lamp'))
    if lamp is None:
        return
    optic = md['optic']
    if geometry:
        refresh_stand(root, scene)
        g, zf = geo_head(fx, flip=md['body'] == 'umbrella')
        set_mesh(head, g, [material('body'), material('accent'), material('frost'), material('display')])
        g, zl, mats = geo_modifier(md, zf, fx['head'][-1], p.horizontal)
        set_mesh(mod, g, [material(k) for k in mats])
        lamp.location = (0, 0, zl)
        root['ps_front'] = -zl
    _aim(pivot, p)
    L = lamp.data
    if L.type != optic:
        L.type = optic
        L = lamp.data
    beam, _ = light_beam_gain(p)
    ed2 = METER_CAL * math.pi * light_gn2(root, scene) / 64.0
    gobo_key = ''
    if optic == 'AREA':
        k = emitter_scale(p)
        if md['shape'] == 'RECT':
            L.shape = 'RECTANGLE'
            L.size, L.size_y = ((md['h'], md['w']) if p.horizontal else (md['w'], md['h']))
            L.size, L.size_y = L.size * k, L.size_y * k
        else:
            L.shape = 'DISK'
            L.size = md['w'] * k
        spread = beam_to_spread(beam)
        L.spread = math.radians(spread)
        L.energy = ed2 / spread_gain(spread)
    refresh_eggcrate(root, scene, lamp, md)
    if optic == 'AREA':
        pass
    elif optic == 'POINT':
        L.shadow_soft_size = md['w'] / 2
        L.energy = ed2 * 4 * math.pi
    else:
        L.spot_size = math.radians(min(170.0, beam * 1.15))
        L.spot_blend = md['blend']
        L.shadow_soft_size = md['radius']
        L.energy = ed2 * 4 * math.pi
        if md['gobo'] and p.gobo != 'NONE':
            gobo_key = '%s|%.4f|%.3f|%.3f' % (p.gobo, L.spot_size, p.gobo_rot, p.gobo_soft)
    if lamp.get('ps_gobo', '') != gobo_key:
        lamp['ps_gobo'] = gobo_key
        if gobo_key:
            build_gobo(L, p.gobo, L.spot_size / 2, p.gobo_rot, p.gobo_soft)
        else:
            try:
                L.use_nodes = False
            except Exception:
                pass
    try:
        L.use_temperature = True
        L.temperature = p.kelvin
    except Exception:
        pass
    L.color = gel_color(p)
    lamp.hide_viewport = lamp.hide_render = not p.enabled


def add_light(scene, fixture='AD600PRO', modifier='OCTA90', grid='NONE', az=-45.0, dist=1.8,
              height=2.0, name=None, f=None, **opt):
    tgt = get_target(scene)
    fx = FIXTURES[fixture]
    md = MODIFIERS[modifier]
    with Lock():
        root = new_obj(scene, name or fx['name'], bpy.data.meshes.new('stand'))
        _lock_to_floor(root)
        p = root.ps
        p.kind = 'LIGHT'
        p.target = tgt
        p.fixture, p.modifier, p.grid = fixture, modifier, grid
        p.kelvin = opt.get('kelvin', fx['kelvin'])
        p.beam = md['beam']
        p.gobo = opt.get('gobo', 'NONE')
        p.horizontal = opt.get('horizontal', False)
        p.stand = opt.get('stand', 'STAND')
        p.boom = opt.get('boom', 1.0)
        p.height = max(0.2, height)
        p.power = 7.0
        if opt.get('aim_back'):
            p.aim, p.tilt, p.pan = False, 0.0, 0.0
        pivot = new_obj(scene, root.name + '.pivot', None, root, 'pivot')
        pivot.empty_display_size = 0.04
        _track(pivot, tgt)
        new_obj(scene, root.name + '.head', bpy.data.meshes.new('h'), pivot, 'head')
        new_obj(scene, root.name + '.mod', bpy.data.meshes.new('m'), pivot, 'mod')
        new_obj(scene, root.name + '.lamp', bpy.data.lights.new(root.name, md['optic']), pivot, 'lamp')
        place(root, az, dist)
    refresh_light(root, scene)
    if f:
        with Lock():
            p.power = power_for_f(root, scene, f)
        refresh_light(root, scene, geometry=False)
    return root


def solo(scene, root):
    """只亮这一盏；再点一次全部恢复。"""
    lights = roots(scene, 'LIGHT')
    others_on = any(o.ps.enabled for o in lights if o != root)
    with Lock():
        for o in lights:
            o.ps.enabled = (o == root) or not others_on
    for o in lights:
        refresh_light(o, scene, geometry=False)


# ───────────────────────── 旗板 / 反光板 / 柔光屏 / 布景 ─────────────────────────
def refresh_card(root, scene, geometry=True):
    p = root.ps
    cd = CARDS[p.card]
    pivot, card = part(root, 'pivot'), part(root, 'card')
    if card is None:
        return
    if geometry:
        refresh_stand(root, scene)
        set_mesh(card, geo_card(cd, getattr(p, 'fold', None), getattr(p, 'slat', None)),
                 [material(cd['mat']), material('metal')] + ([material(cd['mat2'])] if cd.get('mat2') else []))
    _aim(pivot, p)


def add_card(scene, card='WHITE', az=80.0, dist=1.0):
    tgt = get_target(scene)
    cd = CARDS[card]
    with Lock():
        root = new_obj(scene, T(cd['name']), bpy.data.meshes.new('stand'))
        _lock_to_floor(root)
        p = root.ps
        p.kind = 'CARD'
        p.target = tgt
        p.card = card
        p.height = cd['height']
        pivot = new_obj(scene, root.name + '.pivot', None, root, 'pivot')
        pivot.empty_display_size = 0.04
        _track(pivot, tgt)
        new_obj(scene, root.name + '.card', bpy.data.meshes.new('c'), pivot, 'card')
        place(root, az, dist)
    refresh_card(root, scene)
    return root


# ───────────────────────── 就地换型号 ─────────────────────────
def rename_rig(root, new):
    """整件器材改名：零件（.pivot / .card / .lamp…）的名字跟着换。返回实际得到的名字。"""
    old = root.name
    if new != old:
        root.name = new
        new = root.name                   # Blender 遇到重名会自动加 .001
    for c in root.children_recursive:
        if c.name.startswith(old + '.') and old != new:
            c.name = new + c.name[len(old):]
        elif c.get('ps_part') and not c.name.startswith(new + '.'):      # 用户自己在大纲里改过根物体的名字：零件按“名字.零件”补齐
            c.name = '%s.%s' % (new, c['ps_part'])
    lamp = part(root, 'lamp')
    if lamp is not None and lamp.data is not None and lamp.data.name.startswith(old):
        lamp.data.name = new
    return new


def _swap_name(root, old_names, new_name):
    """名字里带着旧型号名的，把那一段换成新型号名；前缀、后缀（“主光 ”“.001”）留着。自己起的名字不动。"""
    nm = root.name
    for o in sorted(set(old_names), key=len, reverse=True):
        if o and o in nm:
            return rename_rig(root, nm.replace(o, new_name, 1))
    return nm


def swap_card(root, scene, card):
    """把这块板原地换成另一种：位置、朝向、高度、对准的目标、灯架、折角都不动，只换板子本身和名字里的型号。"""
    p = root.ps
    if p.kind != 'CARD' or card not in CARDS or card == p.card:
        return root
    old = CARDS[p.card]
    with Lock():
        p.card = card
    _swap_name(root, [old['name'], T(old['name'])], T(CARDS[card]['name']))
    refresh_card(root, scene)
    return root


def swap_light(root, scene, fixture=None, modifier=None, keep_meter=True):
    """原地换灯头型号和 / 或控光附件。位置、朝向、高度、目标、色片、蜂巢都不动。
    keep_meter=True：换完自动调功率，让主体处的测光值和换之前一样（功率到头就停在头上）；
    False：功率旋钮的位置不动（像实际换了附件没重新测光）。色温：原来是旧灯头的出厂色温就跟着换成新灯头的，自己调过的保留。"""
    p = root.ps
    if p.kind != 'LIGHT':
        return root
    fixture = fixture if fixture in FIXTURES else p.fixture
    modifier = modifier if modifier in MODIFIERS else p.modifier
    from .data import modifiers_for
    ok = modifiers_for(fixture)
    if modifier not in ok:                # 灯泡 / 蜡烛 / 环闪只配自己的；从它们换回普通灯头时给一个标准罩
        modifier = ok[0] if len(ok) == 1 else 'STD'
    if fixture == p.fixture and modifier == p.modifier:
        return root
    f0 = meter(root, scene) if p.enabled else 0.0
    old_fx = FIXTURES[p.fixture]
    new_fx = FIXTURES[fixture]
    with Lock():
        if fixture != p.fixture:
            if p.kelvin == old_fx['kelvin']:
                p.kelvin = new_fx['kelvin']
            p.fixture = fixture
        if modifier != p.modifier:
            p.modifier = modifier
            p.beam = MODIFIERS[modifier]['beam']
        lo = 10.0 - new_fx['stops']
        p.power = max(lo, min(10.0, p.power))
    if old_fx is not new_fx:
        _swap_name(root, [old_fx['name']], new_fx['name'])
    refresh_light(root, scene)
    if keep_meter and f0 > 0.0:
        f1 = meter(root, scene)
        if f1 > 0.0:
            with Lock():
                p.power = max(lo, min(10.0, p.power + 2.0 * math.log2(f0 / f1)))
            refresh_light(root, scene, geometry=False)
    return root


# ───────────────────────── 影棚 / 主体 ─────────────────────────
def apply_backdrop_color(scene):
    s = scene.ps
    col = PAPERS[s.paper][1] or tuple(s.paper_color)
    m = material('paper')
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Base Color'].default_value = (*col, 1)
    m.diffuse_color = (*[min(1, c ** 0.45) for c in col], 1)
    _, ca, cb = FABRICS[s.fabric]
    m = material('fabric')
    m.node_tree.nodes['A'].outputs[0].default_value = (*ca, 1)
    m.node_tree.nodes['B'].outputs[0].default_value = (*cb, 1)
    m.diffuse_color = (*[min(1, ((x + y) / 2) ** 0.45) for x, y in zip(ca, cb)], 1)


def apply_world(scene):
    """环境：全黑影棚（只留一点环境光）/ 太阳与天空 / HDRI 图。"""
    s = scene.ps
    w = scene.world
    if w is None or not w.get('ps_world'):
        w = bpy.data.worlds.new(T('Studio World'))
        w['ps_world'] = 1
        scene.world = w
    try:
        if w.node_tree is None:
            w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    N, Lk = nt.nodes, nt.links
    key = s.env + ('|' + s.hdri if s.env == 'HDRI' else '')
    if w.get('ps_env') != key or not any(n.type == 'BACKGROUND' for n in N):
        N.clear()
        out = N.new('ShaderNodeOutputWorld')
        bg = N.new('ShaderNodeBackground')
        Lk.new(bg.outputs[0], out.inputs[0])
        if s.env == 'SKY':
            sky = N.new('ShaderNodeTexSky')
            sky.name = 'SKY'
            Lk.new(sky.outputs[0], bg.inputs[0])
        elif s.env == 'HDRI':
            tc = N.new('ShaderNodeTexCoord')
            mp = N.new('ShaderNodeMapping')
            mp.name = 'MAP'
            env = N.new('ShaderNodeTexEnvironment')
            try:
                env.image = bpy.data.images.load(bpy.path.abspath(s.hdri), check_existing=True)
            except Exception:
                pass
            Lk.new(tc.outputs['Generated'], mp.inputs[0])
            Lk.new(mp.outputs[0], env.inputs[0])
            Lk.new(env.outputs[0], bg.inputs[0])
        w['ps_env'] = key
    bg = next(n for n in N if n.type == 'BACKGROUND')
    if s.env == 'SKY':
        sky = N.get('SKY')
        for k, v in (('sun_elevation', s.sun_elev), ('sun_rotation', s.sun_rot)):
            try:
                setattr(sky, k, v)
            except Exception:
                pass
        # 真实日光约 10 万 lux；换算到本插件的曝光刻度后，亮度跟快门走
        bg.inputs[1].default_value = 1.96 * shutter_time(scene) * 2 ** s.env_gain
    elif s.env == 'HDRI':
        mp = N.get('MAP')
        if mp:
            mp.inputs['Rotation'].default_value = (0, 0, s.sun_rot)
        bg.inputs[1].default_value = 2 ** s.env_gain
    else:
        bg.inputs[0].default_value = (1, 1, 1, 1)
        bg.inputs[1].default_value = s.ambient * shutter_time(scene) * 125.0   # 环境光（造型灯、房间灯）亮度跟快门走


def apply_haze(scene):
    """烟雾 / 雾气：罩住整个棚的体积散射，配投影灯和窗光能看到光柱。"""
    s = scene.ps
    ob = next((o for o in scene.objects if o.ps.kind == 'HAZE'), None)
    if s.haze <= 0:
        if ob:
            delete_rig(ob)
        return
    if ob is None:
        g = Geo()
        g.box((0, 0, 2.2), (14, 14, 4.4))
        ob = new_obj(scene, T('Haze'), g.to_mesh('haze'))
        ob.ps.kind = 'HAZE'
        ob.display_type = 'BOUNDS'
        ob.hide_select = True
        m = bpy.data.materials.get('PS haze')
        if m is None:
            m = bpy.data.materials.new('PS haze')
            nt = _nodes(m)
            out = nt.nodes.new('ShaderNodeOutputMaterial')
            vol = nt.nodes.new('ShaderNodeVolumeScatter')
            vol.name = 'VOL'
            vol.inputs['Anisotropy'].default_value = 0.35
            nt.links.new(vol.outputs[0], out.inputs['Volume'])
        ob.data.materials.append(m)
    bpy.data.materials['PS haze'].node_tree.nodes['VOL'].inputs['Density'].default_value = s.haze * 0.12


def add_studio(scene):
    """背景（无缝纸 / 油画布 / 有质感的背景布 / 无影墙 / 不用 / 全黑）。背景本身是可点选的器材：
    点它就出现设置和手柄（拖宽、高、前后、左右）。重建时保留之前挪过的位置。"""
    s = scene.ps
    old = roots(scene, 'STUDIO')
    loc = old[0].location.copy() if old else None
    rot = old[0].rotation_euler.z if old else 0.0
    clear(scene, ('STUDIO',))
    kind = s.backdrop
    root = new_obj(scene, T(BACKDROP_NAMES[kind]), bpy.data.meshes.new('s'))
    root.ps.kind = 'STUDIO'
    selectable = kind in ('PAPER', 'FABRIC', 'TEXTURE')
    root.hide_select = not selectable
    root.lock_location = (False, False, True)
    root.lock_rotation = (True, True, False)
    root.lock_scale = (True, True, True)
    if loc is not None:
        root.location = loc
        root.rotation_euler.z = rot
    if kind == 'TEXTURE':
        from . import room
        face = room.pbr_material('backdrop', BACKDROP_TEX[s.bd_tex][1])
    else:
        face = material('fabric' if kind == 'FABRIC' else 'paper')
    floor = face if kind == 'CYC' else material('void' if kind == 'VOID' else 'floor')
    folds = kind == 'FABRIC' or (kind == 'TEXTURE' and s.bd_tex in ('MUSLIN', 'LINEN', 'WOVEN'))   # 只有布才有褶皱
    set_mesh(root, geo_backdrop(kind, s.bd_w, no_floor=s.room_on, height=s.bd_h, folds=folds),
             [face, material('metal'), floor])
    # 地面是独立对象：不跟背景纸移动 / 旋转，也点不中（点地面不会选中背景纸）。有房间时用房间自己的地板。
    for o in [o for o in scene.objects if o.get('ps_floor')]:
        delete_rig(o)
    if not s.room_on:
        fl = new_obj(scene, T('Floor'), bpy.data.meshes.new('s'))
        fl['ps_floor'] = 1
        fl.hide_select = True
        set_mesh(fl, geo_floor(), [floor])
    apply_backdrop_color(scene)
    apply_world(scene)
    return root


BACKDROP_NAMES = {'PAPER': 'Seamless Paper', 'FABRIC': 'Painted Canvas', 'CYC': 'Cyclorama', 'TEXTURE': 'Textured Backdrop',
                  'NONE': 'No Backdrop', 'VOID': 'Black Void'}


SUBJECT_FILE = os.path.join(os.path.dirname(__file__), 'assets', 'subjects.blend')
SUBJECTS = {'FEMALE': 'Female Model', 'MALE': 'Male Model', 'HEAD': 'Head'}


# 带服装、头发、骨骼的模特库（工具/生成模特.py 生成，放在 T7）
MODEL_LIB = '/Volumes/T7 Shield/Blender素材库/摄影棚模特/models.blend'


def model_list():
    """模特库里有哪些模特：{'PSM_键': 名字}。库不在（T7 没插）就返回空。"""
    try:
        import json
        with open(os.path.join(os.path.dirname(MODEL_LIB), 'models.json'), encoding='utf-8') as f:
            return {'PSM_' + k: v for k, v in json.load(f).items()} if os.path.exists(MODEL_LIB) else {}
    except Exception:
        return {}


MY_MODELS = os.path.join(os.path.dirname(MODEL_LIB), '我的模特')
MODEL_EXTS = ('.blend', '.fbx', '.obj', '.glb', '.gltf', '.usdz', '.usd', '.usdc')


def my_models():
    """用户自己放进“我的模特”文件夹的模型文件（扫描真人等）：{'FILE:文件名': 显示名}。"""
    out = {}
    try:
        for f in sorted(os.listdir(MY_MODELS)):
            if not f.startswith('.') and f.lower().endswith(MODEL_EXTS):
                out['FILE:' + f] = os.path.splitext(f)[0]
    except Exception:
        pass
    return out


def _rotate_bone(rig, name, q):
    """让姿势骨骼绕自己的根部转 q（骨架空间）。"""
    pb = rig.pose.bones.get(name)
    if pb is None:
        return
    M = pb.matrix.copy()
    h = M.translation.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M
    bpy.context.view_layer.update()


def apply_pose(rig, key):
    """按 data.POSES 里的肢体朝向摆姿势，摆完让脚踩回地面。"""
    spec = POSES[key][1]
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    for c in [c for c in rig.children if c.get('ps_part') == 'stool']:
        d = c.data
        bpy.data.objects.remove(c, do_unlink=True)
        if d and d.users == 0:
            bpy.data.meshes.remove(d)
    bpy.context.view_layer.update()
    feet = [n for n in ('foot.L', 'foot.R', 'toe1-1.L', 'toe1-1.R') if n in rig.pose.bones]
    rest_low = min([rig.data.bones[n].tail_local.z for n in feet] + [rig.data.bones[n].head_local.z for n in feet]) if feet else 0.0
    fwd = Vector((0, -1, 0))
    for name, v in spec.items():
        if name == 'sit':
            continue
        if name == 'head_yaw':
            _rotate_bone(rig, 'head', Quaternion((0, 0, 1), math.radians(v)))
        elif name == 'head_tilt':
            _rotate_bone(rig, 'head', Quaternion(fwd, math.radians(v)))
        elif name == 'spine_lean':
            _rotate_bone(rig, 'spine03', Quaternion(fwd, math.radians(v)))
        elif name == 'spine_twist':
            _rotate_bone(rig, 'spine03', Quaternion((0, 0, 1), math.radians(v)))
        else:
            pb = rig.pose.bones.get(name)
            if pb is None:
                continue
            cur = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
            _rotate_bone(rig, name, cur.rotation_difference(Vector(v).normalized()))
    if feet and 'root' in rig.pose.bones:
        low = min([rig.pose.bones[n].tail.z for n in feet] + [rig.pose.bones[n].head.z for n in feet])
        pb = rig.pose.bones['root']
        pb.matrix = Matrix.Translation((0, 0, rest_low - low)) @ pb.matrix
        bpy.context.view_layer.update()
    if spec.get('sit') and 'upperleg01.L' in rig.pose.bones:
        seat = rig.pose.bones['upperleg01.L'].head.z - 0.1
        y = rig.pose.bones['upperleg01.L'].head.y + 0.06
        g = Geo()
        g.shell([ring(seat, 0.18, n=40), ring(seat - 0.035, 0.18, n=40)])
        for k in range(4):
            a = math.radians(45 + 90 * k)
            g.cyl((0.12 * math.cos(a), 0.12 * math.sin(a), seat - 0.03), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.0), 0.012, n=10, mat=1)
        g.transform(Matrix.Translation((0, y, 0)))
        st = bpy.data.objects.new(rig.name + '.stool', g.to_mesh('stool'))
        for c in rig.users_collection:
            c.objects.link(st)
        st.parent = rig
        st['ps_part'] = 'stool'
        st.data.materials.append(material('body'))
        st.data.materials.append(material('metal'))


def subject_eye_z(root):
    if root.type == 'ARMATURE' and 'head' in root.pose.bones:
        bpy.context.view_layer.update()
        pb = root.pose.bones['head']
        return (root.matrix_world @ ((pb.head + pb.tail) / 2)).z
    return root.matrix_world.translation.z + root.get('ps_eye_z', 1.55) - 0.03


def add_subject(scene, kind='FEMALE'):
    """参考主体：模特库里的带服装模特（MakeHuman，CC0），或 Blender 官方基础人体 / 头像（CC0）。"""
    clear(scene, ('SUBJECT',))
    coll = get_coll(scene)
    if kind.startswith('FILE:'):
        root = import_model(scene, os.path.join(MY_MODELS, kind[5:]))
        if root is None:
            raise RuntimeError('nothing to import: ' + kind[5:])
        root.ps.kind = 'SUBJECT'
        _lock_to_floor(root)
        root.lock_rotation = (True, True, False)
        return root
    if kind.startswith('PSM_'):
        with bpy.data.libraries.load(MODEL_LIB, link=False) as (src, dst):
            dst.collections = [kind] if kind in src.collections else []
        if not dst.collections or dst.collections[0] is None:
            raise RuntimeError('model not found: ' + kind)
        c = dst.collections[0]
        obs = list(c.all_objects)
        for o in obs:
            coll.objects.link(o)
        bpy.data.collections.remove(c)
        root = next(o for o in obs if o.type == 'ARMATURE')
        for o in obs:
            if o is not root:
                o['ps_part'] = 'model'
        root.name = T(model_list().get(kind, kind))
        root.data.display_type = 'WIRE'
        root.ps.kind = 'SUBJECT'
        _lock_to_floor(root)
        root.lock_rotation = (True, True, False)
        bpy.context.view_layer.update()
        root.ps.pose = 'RELAXED'          # 触发摆姿势
        t = get_target(scene)
        set_target(scene, (root.location.x, root.location.y, subject_eye_z(root)))
        return root
    key = 'PS_' + kind
    obs = []
    if os.path.exists(SUBJECT_FILE):
        with bpy.data.libraries.load(SUBJECT_FILE) as (src, dst):
            dst.objects = [n for n in src.objects if n == key or n.startswith(key + '.')]
        obs = [o for o in dst.objects if o is not None]
    root = next((o for o in obs if o.parent is None), None)
    if root is None:  # 素材文件缺失时退回简单的半身台
        root = new_obj(scene, T('Mannequin'), bpy.data.meshes.new('s'))
        set_mesh(root, geo_bust(), [material('subject')])
        root['ps_eye_z'] = 1.5
    for o in obs:
        coll.objects.link(o)
        o.use_fake_user = False
        o.data.materials.clear()
        o.data.materials.append(material(o.get('ps_mat', 'subject')))
    root.name = T(SUBJECTS[kind])
    root.ps.kind = 'SUBJECT'
    _lock_to_floor(root)
    root.lock_rotation = (True, True, False)
    if kind == 'HEAD' and obs:
        g = Geo()
        g.cyl((0, 0, 0.02), (0, 0, 1.36), 0.018, n=16)
        g.shell([ring(0.02, 0.2, n=40), ring(0.0, 0.2, n=40)])
        st = new_obj(scene, root.name + '.stand', g.to_mesh('stand'), root, 'stand')
        st.data.materials.append(material('metal'))
        sub = root.modifiers.new('Subdivision', 'SUBSURF')
        sub.levels = 1
        sub.render_levels = 1
    set_target(scene, (root.location.x, root.location.y, subject_eye_z(root)))
    return root


# ───────────────────────── 外面的模型搬进棚 ─────────────────────────
def world_bbox(objs):
    """一组物体（含子物体）的世界包围盒。"""
    lo, hi = Vector((1e18,) * 3), Vector((-1e18,) * 3)
    seen = set()
    for o in objs:
        for c in [o] + list(o.children_recursive):
            if c.name in seen or c.type not in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META', 'VOLUME', 'POINTCLOUD', 'CURVES'):
                continue
            seen.add(c.name)
            for corner in c.bound_box:
                p = c.matrix_world @ Vector(corner)
                lo = Vector(map(min, lo, p))
                hi = Vector(map(max, hi, p))
    if lo.x > hi.x:
        return None
    return lo, hi


def frame_subject(scene, size):
    """按主体大小摆相机：主体大约占画面 70%。"""
    r = camera_root(scene)
    if not r:
        return
    p = r.ps
    bd = BODIES[p.body]
    short = min(bd['sw'], bd['sh'])
    dist = max(0.3, size / 0.7 * p.focal / short)
    t, _, az = polar(r)
    with Lock():
        p.height = max(0.15, t.z + min(0.25, size * 0.15))
    r.location.x, r.location.y = t.x + dist * math.sin(az), t.y - dist * math.cos(az)
    refresh_camera(r, scene)


def to_stage(scene, objs, move=True):
    """把物体放到台中央、落到地面，让所有灯和相机对准它。返回主体尺寸。"""
    tops = [o for o in objs if o.parent is None or o.parent not in objs]
    bpy.context.view_layer.update()
    bb = world_bbox(tops)
    if bb is None:
        return 0.0
    lo, hi = bb
    if move:
        off = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
        for o in tops:
            o.matrix_world = Matrix.Translation(off) @ o.matrix_world
        lo, hi = lo + off, hi + off
    size = max(hi - lo)
    t = get_target(scene)
    c = (lo + hi) / 2
    t = set_target(scene, (c.x, c.y, lo.z + (hi.z - lo.z) * (0.9 if (hi.z - lo.z) > 1.2 else 0.55)))
    frame_subject(scene, min(size, 1.1) if (hi.z - lo.z) > 1.2 else size)
    return size


def import_model(scene, path):
    """把别的工程文件 / 模型文件搬进棚：.blend / .obj / .fbx / .glb / .gltf / .stl / .ply / .usd*。"""
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    coll = get_coll(scene)
    if ext == '.blend':
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            if o is None:
                continue
            if o.type in ('CAMERA', 'LIGHT'):
                bpy.data.objects.remove(o)
                continue
            scene.collection.objects.link(o)
    else:
        ops = {'.obj': lambda: bpy.ops.wm.obj_import(filepath=path),
               '.fbx': lambda: bpy.ops.import_scene.fbx(filepath=path),
               '.glb': lambda: bpy.ops.import_scene.gltf(filepath=path),
               '.gltf': lambda: bpy.ops.import_scene.gltf(filepath=path),
               '.stl': lambda: bpy.ops.wm.stl_import(filepath=path),
               '.ply': lambda: bpy.ops.wm.ply_import(filepath=path),
               '.usd': lambda: bpy.ops.wm.usd_import(filepath=path),
               '.usdc': lambda: bpy.ops.wm.usd_import(filepath=path),
               '.usda': lambda: bpy.ops.wm.usd_import(filepath=path),
               '.usdz': lambda: bpy.ops.wm.usd_import(filepath=path)}
        if ext not in ops:
            return None
        ops[ext]()
    new = [o for o in bpy.data.objects if o not in before and o.name in scene.objects]
    if not new:
        return None
    holder = bpy.data.objects.new(os.path.splitext(os.path.basename(path))[0], None)
    holder.empty_display_size = 0.1
    scene.collection.objects.link(holder)
    for o in new:
        if o.parent is None:
            o.parent = holder
    bpy.context.view_layer.update()
    bb = world_bbox([holder])
    if bb:
        big = max(bb[1] - bb[0])
        if 90.0 < big <= 260.0 and (bb[1] - bb[0]).z > 90.0:   # 一人高、单位是厘米（常见于扫描人物的 FBX / OBJ）
            holder.scale = (0.01, 0.01, 0.01)
        elif big > 25.0:                                       # 明显是毫米单位建的模
            holder.scale = (0.001, 0.001, 0.001)
    to_stage(scene, [holder])
    return holder


def apply_preset(scene, key):
    ps = PRESETS[key]
    clear(scene, ('LIGHT', 'CARD'))
    t = get_target(scene)
    out = []
    for d in ps['lights']:
        opt = {k: d[k] for k in ('kelvin', 'gobo', 'horizontal', 'aim_back', 'stand', 'boom') if k in d}
        out.append(add_light(scene, d['fixture'], d['modifier'], d.get('grid', 'NONE'), d['az'], d['dist'],
                             target_loc_scene(scene).z + d['rise'], name=T(d['label']), f=d['f'], **opt))
    for d in ps['cards']:
        out.append(add_card(scene, d['card'], d['az'], d['dist']))
    return out


# ───────────────────────── 运镜（相机动画） ─────────────────────────
MOVES = {'ORBIT': 'Orbit', 'DOLLY': 'Dolly', 'TRUCK': 'Truck', 'CRANE': 'Crane'}


def clear_camera_move(scene):
    r = camera_root(scene)
    if not r:
        return
    cam = part(r, 'camera')
    r.animation_data_clear()
    if cam:
        cam.animation_data_clear()
    start = r.get('ps_move0')
    if start:
        r.location.x, r.location.y = start[0], start[1]
        if cam:
            cam.location.z = start[2]
        del r['ps_move0']
    scene.frame_set(scene.frame_start)


def camera_move(scene, kind, amount, seconds):
    """给相机打关键帧：环绕（度）/ 推拉（米，负数 = 推近）/ 横移（米）/ 升降（米）。缓入缓出。"""
    r = camera_root(scene)
    if not r:
        return 0
    clear_camera_move(scene)
    cam = part(r, 'camera')
    fps = 24
    scene.render.fps = fps
    n = max(2, int(round(seconds * fps)))
    scene.frame_start, scene.frame_end = 1, n
    t, dist, az = polar(r)
    h = r.ps.height
    r['ps_move0'] = (r.location.x, r.location.y, h)
    side = Vector((math.cos(az), math.sin(az), 0.0))  # 相机的右手方向
    frames = sorted(set(list(range(1, n + 1, 2)) + [n]))
    for f in frames:
        u = (f - 1) / (n - 1)
        e = u * u * (3 - 2 * u)
        a, d, x, y, z = az, dist, None, None, h
        if kind == 'ORBIT':
            a = az + math.radians(amount) * e
        elif kind == 'DOLLY':
            d = max(0.2, dist + amount * e)
        elif kind == 'CRANE':
            z = max(0.1, h + amount * e)
        x, y = t.x + d * math.sin(a), t.y - d * math.cos(a)
        if kind == 'TRUCK':
            x, y = x + side.x * amount * e, y + side.y * amount * e
        r.location.x, r.location.y = x, y
        r.keyframe_insert('location', frame=f)
        if cam and kind == 'CRANE':
            cam.location.z = z
            cam.keyframe_insert('location', index=2, frame=f)
    scene.frame_set(1)
    return n


def refresh(root, scene, geometry=True):
    k = root.ps.kind
    if k == 'LIGHT':
        refresh_light(root, scene, geometry)
    elif k == 'CARD':
        refresh_card(root, scene, geometry)
    elif k == 'CAMERA':
        refresh_camera(root, scene, geometry)
    elif k == 'WINDOW':
        from . import room
        room.refresh_window(root, scene, geometry)


def setup_render(scene):
    """Cycles + GPU + 视口约 10 秒后降噪 + AgX。"""
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    for k, v in (('device', 'GPU'), ('use_preview_denoising', True), ('preview_denoiser', 'AUTO'),
                 ('preview_denoising_start_sample', 128), ('preview_denoising_input_passes', 'RGB_ALBEDO_NORMAL'),
                 ('preview_samples', 1024), ('use_adaptive_sampling', True), ('adaptive_threshold', 0.01),
                 ('samples', 512), ('use_denoising', True),
                 ('texture_limit', '2048'), ('texture_limit_render', 'OFF')):   # 视口贴图最多 2K，拖动不卡；出图用原图
        try:
            setattr(c, k, v)
        except Exception:
            pass
    rd = scene.render
    rd.use_border = True  # 相机视图里只渲染画框以内
    rd.border_min_x, rd.border_min_y, rd.border_max_x, rd.border_max_y = 0, 0, 1, 1
    rd.use_crop_to_border = False
    vs = scene.view_settings
    try:
        vs.view_transform = 'AgX'
        vs.look = 'AgX - Base Contrast'
    except Exception:
        pass
    try:
        bpy.context.view_layer.update()
        update_focus(scene)          # 出图、试拍、生成场景前都对一次焦
    except Exception:
        pass



# ───────────────────────── 太阳：按地点、日期、时间 ─────────────────────────
def sun_position(lat, lon, tz, month, day, hour):
    """简化的太阳位置（NOAA 公式，误差约 1°）。返回（高度角, 方位角：0 = 正北，顺时针），弧度。"""
    import datetime
    n = datetime.date(2026, int(month), int(day)).timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1 + (hour - 12) / 24)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                   - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    tst = hour * 60 + eq + 4 * lon - 60 * tz
    ha = math.radians(tst / 4 - 180)
    la = math.radians(lat)
    cz = math.sin(la) * math.sin(decl) + math.cos(la) * math.cos(decl) * math.cos(ha)
    zen = math.acos(max(-1.0, min(1.0, cz)))
    az = math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(decl) * math.cos(la)) + math.pi
    return math.pi / 2 - zen, az % (2 * math.pi)


def apply_sun_place(scene):
    from .data import CITIES
    s = scene.ps
    _, lat, lon, tz = CITIES[s.city]
    el, az = sun_position(lat, lon, tz, s.month, s.day, s.hour)
    s['sun_elev'] = max(0.0, el)
    # 场景里 −Y 是相机方向；把“北”放在主体背后（+Y），sky 纹理的 sun_rotation 从 +X 起逆时针
    s['sun_rot'] = math.pi / 2 - az + s.north
    apply_world(scene)
    return el


# ───────────────────────── 光比 ─────────────────────────
def lighting_ratio(scene):
    """最亮的两盏开着的灯在主体处的光比（如 4:1）和档数差。少于两盏返回 None。"""
    vals = sorted((meter(o, scene) for o in roots(scene, 'LIGHT') if o.ps.enabled), reverse=True)
    if len(vals) < 2 or vals[1] <= 0:
        return None
    stops = 2 * math.log2(vals[0] / vals[1])
    return 2 ** stops, stops


# ───────────────────────── 布光方案（A/B 对比） ─────────────────────────
SETUP_KEYS = ('fixture', 'modifier', 'grid', 'horizontal', 'power', 'kelvin', 'gel', 'beam', 'gobo', 'gobo_rot',
              'gobo_soft', 'enabled', 'card', 'height', 'aim', 'tilt', 'pan', 'stand', 'boom', 'diff_inner',
              'diff_outer', 'body', 'lens', 'focal', 'fstop', 'iso', 'shutter', 'wb', 'portrait', 'frame_y', 'aspect',
              'fold', 'slat')


def _snap(o):
    p = o.ps
    d = {'kind': p.kind, 'name': o.name, 'loc': list(o.location)}
    for k in SETUP_KEYS:
        v = getattr(p, k, None)
        if v is not None:
            d[k] = list(v) if hasattr(v, '__len__') and not isinstance(v, str) else v
    gc = getattr(p, 'gel_color', None)
    if gc is not None:
        d['gel_color'] = list(gc)
    return d


def setup_save(scene, name):
    import json
    data = setup_data(scene)
    store = json.loads(scene.get('ps_setups', '{}'))
    store[name] = data
    scene['ps_setups'] = json.dumps(store, ensure_ascii=False)


def setup_data(scene):
    """当前布光（灯、板、相机、背景、房间）打成一个可存 JSON 的 dict。"""
    return {'rigs': [_snap(o) for o in roots(scene, 'LIGHT') + roots(scene, 'CARD') + roots(scene, 'CAMERA')],
            'scene': {k: getattr(scene.ps, k) for k in ('backdrop', 'paper', 'fabric', 'bd_tex', 'bd_w', 'bd_h', 'ambient', 'env', 'haze', 'room_on',
                                                        'room_size', 'room_style', 'room_ceiling', 'room_skylight', 'room_cove', 'room_mouldings', 'room_height')}}


def setup_names(scene):
    import json
    return list(json.loads(scene.get('ps_setups', '{}')).keys())


def setup_delete(scene, name):
    import json
    store = json.loads(scene.get('ps_setups', '{}'))
    store.pop(name, None)
    scene['ps_setups'] = json.dumps(store, ensure_ascii=False)


def setup_load(scene, name):
    import json
    store = json.loads(scene.get('ps_setups', '{}'))
    data = store.get(name)
    if not data:
        return False
    return setup_apply(scene, data)


def setup_apply(scene, data):
    """把 setup_data 的结果摆回场景（换掉现有的灯、板、相机）。"""
    clear(scene, ('LIGHT', 'CARD', 'CAMERA'))
    cam_root = None
    for d in data['rigs']:
        kind = d['kind']
        if kind == 'LIGHT':
            r = add_light(scene, d['fixture'], d['modifier'], d.get('grid', 'NONE'), 0.0, 1.0, d['height'], name=d['name'])
        elif kind == 'CARD':
            r = add_card(scene, d['card'], 0.0, 1.0)
            r.name = d['name']
        else:
            r = add_camera(scene, 0.0, 2.0, d['height'], d['body'], d['lens'], d['portrait'])
            cam_root = r
        with Lock():
            for k, v in d.items():
                if k in SETUP_KEYS or k == 'gel_color':
                    try:
                        setattr(r.ps, k, v)
                    except Exception:
                        pass
        r.location = d['loc']
        refresh(r, scene, True)
    with Lock():
        for k, v in data.get('scene', {}).items():
            try:
                setattr(scene.ps, k, v)
            except Exception:
                pass
    from . import room
    if scene.ps.room_on:
        room.build_room(scene)
    else:
        room.clear_room(scene)
    add_studio(scene)
    apply_haze(scene)
    if cam_root:
        scene.camera = part(cam_root, 'camera')
        refresh_camera(cam_root, scene)
    return True
