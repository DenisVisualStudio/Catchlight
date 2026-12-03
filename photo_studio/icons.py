# 图标：器材缩略图（thumbs/*.png，由 工具/生成缩略图.py 渲染）+ 程序生成的色块（背景纸、油画布、色片）。
import math
import os

import bpy
import bpy.utils.previews

from .data import BACKDROP_TEX, FABRICS, GELS, PAPERS

TEX_DIR = '/Volumes/T7 Shield/Blender素材库/影棚材质'

DIR = os.path.join(os.path.dirname(__file__), 'thumbs')
_pc = None


def _srgb(c):
    c = max(0.0, min(1.0, c))
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _swatch(key, ca, cb=None, empty=False):
    n = 32
    px = []
    a_s = [_srgb(c) for c in ca]
    b_s = [_srgb(c) for c in cb] if cb else a_s
    for y in range(n):
        for x in range(n):
            qx, qy = abs(x - 15.5) - 8.0, abs(y - 15.5) - 8.0
            sdf = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - 6.5
            alpha = max(0.0, min(1.0, 0.5 - sdf))
            t = (x + (n - 1 - y)) / (2 * n - 2)
            col = [a_s[i] + (b_s[i] - a_s[i]) * t for i in range(3)]
            edge = max(0.0, min(1.0, sdf + 2.0))  # 外圈描一道灰边，深色色块在深色界面上也看得见
            col = [c + (0.55 - c) * 0.55 * edge for c in col]
            if empty:
                alpha *= max(edge, 1.0 if abs((x - 15.5) + (y - 15.5)) < 1.2 else 0.0)
                col = [0.6, 0.6, 0.6]
            px += [col[0], col[1], col[2], alpha]
    p = _pc.new(key)
    p.icon_size = (n, n)
    p.icon_pixels_float = px
    p.image_size = (n, n)
    p.image_pixels_float = px


def load():
    global _pc
    if _pc is not None:
        return
    _pc = bpy.utils.previews.new()
    if os.path.isdir(DIR):
        for f in sorted(os.listdir(DIR)):
            if f.endswith('.png') and not f.startswith('.'):
                _pc.load(f[:-4], os.path.join(DIR, f), 'IMAGE')
    for k, (_, col) in PAPERS.items():
        if col:
            _swatch('pp_' + k, col)
        else:
            _swatch('pp_' + k, (1, 0.15, 0.1), (0.1, 0.25, 1))
    # 有质感的背景布、房间风格：用 ambientCG 自带的材质球预览图
    for k, (_, spec) in BACKDROP_TEX.items():
        p = os.path.join(TEX_DIR, spec[0], spec[0] + '.png')
        if os.path.exists(p):
            _pc.load('tex_' + k, p, 'IMAGE')
    try:
        from .room import ROOM_STYLES
        for k, st in ROOM_STYLES.items():
            p = os.path.join(os.path.dirname(__file__), 'thumbs', 'room_%s.png' % k)       # 渲染好的房间小图
            if not os.path.exists(p):
                p = os.path.join(TEX_DIR, st['wall'][0], st['wall'][0] + '.png')
            if os.path.exists(p):
                _pc.load('room_' + k, p, 'IMAGE')
    except Exception:
        pass
    for k, (_, a, b) in FABRICS.items():
        _swatch('fb_' + k, a, b)
    for k, (_, col) in GELS.items():
        if k == 'NONE':
            _swatch('gel_' + k, (0.5, 0.5, 0.5), empty=True)
        elif col:
            _swatch('gel_' + k, col)
        else:
            _swatch('gel_' + k, (1, 0.15, 0.1), (0.1, 0.25, 1))


def unload():
    global _pc
    if _pc is not None:
        bpy.utils.previews.remove(_pc)
        _pc = None


def icon(key):
    if _pc is None:
        load()
    p = _pc.get(key)
    return p.icon_id if p else 0


load()
