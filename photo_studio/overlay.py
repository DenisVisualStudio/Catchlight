# 相机视图上的叠加层：构图辅助线、裁切比例线、亮度直方图（自己用 gpu 画，不依赖 Blender 的 Overlays 开关）。
import time

import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d
from gpu_extras.batch import batch_for_shader

try:
    import numpy as np
except Exception:  # pragma: no cover
    np = None

_handle = None
_handle_view = None
_hist = {}  # 区域指针 → (时间, 归一化直方图)
CROPS = {'NONE': None, 'R11': 1.0, 'R45': 4 / 5, 'R169': 16 / 9, 'R916': 9 / 16, 'R235': 2.35}


def frame_rect(ctx):
    """相机画框在区域里的像素矩形 (x0, y0, x1, y1)。"""
    sc, r3 = ctx.scene, ctx.region_data
    cam = sc.camera
    if cam is None or r3 is None or r3.view_perspective != 'CAMERA':
        return None
    pts = [location_3d_to_region_2d(ctx.region, r3, cam.matrix_world @ v) for v in cam.data.view_frame(scene=sc)]
    if any(p is None for p in pts):
        return None
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _lines(pts, color, width=1.5):
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    b = batch_for_shader(sh, 'LINES', {'pos': [(x, y, 0) for x, y in pts]})
    sh.bind()
    sh.uniform_float('viewportSize', gpu.state.viewport_get()[2:])
    sh.uniform_float('lineWidth', width)
    sh.uniform_float('color', color)
    b.draw(sh)


def _tris(pts, color):
    sh = gpu.shader.from_builtin('UNIFORM_COLOR')
    b = batch_for_shader(sh, 'TRIS', {'pos': pts})
    sh.bind()
    sh.uniform_float('color', color)
    b.draw(sh)


SHOT = {}  # 最近一次试拍的直方图：{'l': 亮度, 'r','g','b': 各通道, 'clip': 过曝比例}


def test_shot(context):
    """试拍一张小图（长边约 300 像素、少量采样），按最终出图的显示效果算直方图。
    直接读视口画面行不通：绘制回调里读到的是叠加层缓冲，不是渲染画面。"""
    import os
    if np is None:
        return False
    sc = context.scene
    rd, cy, view = sc.render, sc.cycles, context.preferences.view
    keep = (rd.resolution_percentage, cy.samples, cy.use_denoising, cy.use_adaptive_sampling, view.render_display_type,
            rd.image_settings.file_format, rd.image_settings.color_mode)
    tmp = os.path.join(bpy.app.tempdir, 'ps_test_shot.png')
    try:
        rd.resolution_percentage = max(3, int(100 * 300 / max(rd.resolution_x, rd.resolution_y)))
        cy.samples, cy.use_denoising, cy.use_adaptive_sampling = 32, False, False
        view.render_display_type = 'NONE'
        bpy.ops.render.render(write_still=False)
        try:
            rd.image_settings.media_type = 'IMAGE'
        except Exception:
            pass
        rd.image_settings.file_format = 'PNG'
        rd.image_settings.color_mode = 'RGB'
        bpy.data.images['Render Result'].save_render(tmp)
        im = bpy.data.images.load(tmp, check_existing=False)
        im.colorspace_settings.name = 'Non-Color'          # 要的是显示值本身，不要再转回线性
        a = np.array(im.pixels[:], dtype=np.float32).reshape(-1, im.channels)[:, :3]
        bpy.data.images.remove(im)
    finally:
        (rd.resolution_percentage, cy.samples, cy.use_denoising, cy.use_adaptive_sampling, view.render_display_type,
         rd.image_settings.file_format, rd.image_settings.color_mode) = keep
    lum = a[:, 0] * 0.2126 + a[:, 1] * 0.7152 + a[:, 2] * 0.0722

    def hist(v):
        h = np.histogram(v, bins=64, range=(0.0, 1.0))[0].astype(np.float32)
        top = float(np.sort(h)[-3])
        return np.clip(h / max(1.0, top), 0, 1)
    SHOT.clear()
    SHOT.update(l=hist(lum), r=hist(a[:, 0]), g=hist(a[:, 1]), b=hist(a[:, 2]),
                clip=float((a.max(axis=1) > 0.992).mean()), crush=float((lum < 0.008).mean()))
    return True


def draw():
    ctx = bpy.context
    try:
        from . import ui
        ui.note_view(ctx)              # 任何 3D 视图一切到相机视角，画框自动铺满
    except Exception:
        pass
    s = getattr(ctx.scene, 'ps', None)
    if s is None or (s.guides == 'NONE' and s.crop == 'NONE' and not s.histogram):
        return
    rect = frame_rect(ctx)
    if rect is None:
        return
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    hist = SHOT if (s.histogram and SHOT) else None
    gpu.state.blend_set('ALPHA')
    col = (1.0, 1.0, 1.0, 0.45)
    g = s.guides
    pts = []
    if g in ('THIRDS', 'GOLDEN'):
        a, b = (1 / 3, 2 / 3) if g == 'THIRDS' else (0.382, 0.618)
        for t in (a, b):
            pts += [(x0 + w * t, y0), (x0 + w * t, y1), (x0, y0 + h * t), (x1, y0 + h * t)]
    elif g == 'CENTER':
        cx, cy, r = x0 + w / 2, y0 + h / 2, min(w, h) * 0.04
        pts += [(cx, y0), (cx, y1), (x0, cy), (x1, cy), (cx - r, cy - r), (cx + r, cy + r), (cx - r, cy + r), (cx + r, cy - r)]
    elif g == 'DIAGONAL':
        pts += [(x0, y0), (x1, y1), (x0, y1), (x1, y0)]
    elif g == 'GRID':
        for i in range(1, 6):
            pts += [(x0 + w * i / 6, y0), (x0 + w * i / 6, y1)]
        for i in range(1, 4):
            pts += [(x0, y0 + h * i / 4), (x1, y0 + h * i / 4)]
    if pts:
        _lines(pts, col)
    ratio = CROPS.get(s.crop)
    if ratio:
        cw, ch = (w, w / ratio) if w / h < ratio else (h * ratio, h)
        cx0, cy0 = x0 + (w - cw) / 2, y0 + (h - ch) / 2
        cx1, cy1 = cx0 + cw, cy0 + ch
        shade = (0.0, 0.0, 0.0, 0.55)
        for (ax, ay, bx, by) in ((x0, y0, x1, cy0), (x0, cy1, x1, y1), (x0, cy0, cx0, cy1), (cx1, cy0, x1, cy1)):
            if bx - ax > 0.5 and by - ay > 0.5:
                _tris([(ax, ay), (bx, ay), (bx, by), (ax, ay), (bx, by), (ax, by)], shade)
        _lines([(cx0, cy0), (cx1, cy0), (cx1, cy0), (cx1, cy1), (cx1, cy1), (cx0, cy1), (cx0, cy1), (cx0, cy0)],
               (1.0, 0.62, 0.1, 0.9))
    if hist is not None:
        pw, ph, m = min(280.0, w * 0.36), min(120.0, h * 0.17), 14.0
        px, py = x0 + m, y0 + m
        _tris([(px, py), (px + pw, py), (px + pw, py + ph), (px, py), (px + pw, py + ph), (px, py + ph)],
              (0.0, 0.0, 0.0, 0.62))
        for key, colr in (('r', (1.0, 0.25, 0.2, 0.45)), ('g', (0.3, 0.9, 0.35, 0.45)), ('b', (0.3, 0.5, 1.0, 0.45)),
                          ('l', (0.95, 0.95, 0.95, 0.75))):
            hv = hist[key]
            bw = (pw - 8) / len(hv)
            tri = []
            for i, v in enumerate(hv):
                ax = px + 4 + i * bw
                by = py + 4 + float(v) * (ph - 8)
                tri += [(ax, py + 4), (ax + bw, py + 4), (ax + bw, by), (ax, py + 4), (ax + bw, by), (ax, by)]
            _tris(tri, colr)
        for t in (0.25, 0.5, 0.75):
            _lines([(px + 4 + (pw - 8) * t, py + 4), (px + 4 + (pw - 8) * t, py + ph - 4)], (1, 1, 1, 0.18), 1.0)
        if hist['clip'] > 0.002:   # 过曝提醒：右边一条红
            _tris([(px + pw - 5, py), (px + pw, py), (px + pw, py + ph), (px + pw - 5, py), (px + pw, py + ph),
                   (px + pw - 5, py + ph)], (1.0, 0.25, 0.2, 0.95))
        if hist['crush'] > 0.5:    # 大面积死黑：左边一条蓝
            _tris([(px, py), (px + 5, py), (px + 5, py + ph), (px, py), (px + 5, py + ph), (px, py + ph)],
                  (0.3, 0.5, 1.0, 0.95))
    gpu.state.blend_set('NONE')


def register():
    global _handle
    global _handle_view
    if _handle is None:
        _handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_PIXEL')


def unregister():
    global _handle
    global _handle_view
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
    if _handle_view is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle_view, 'WINDOW')
        _handle_view = None
    _hist.clear()
