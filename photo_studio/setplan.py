# 灯位图：俯视布光图 + 相机参数 + 器材清单，导出成一页 HTML（浏览器里可直接打印成 PDF）。
import html
import math
import os

import bpy

from . import studio as S
from .data import BODIES, CARDS, FIXTURES, GELS, GRID_NAMES, LENSES, MODIFIERS
from .i18n import T

CSS = """
*{box-sizing:border-box}body{font:14px/1.5 -apple-system,'PingFang SC','Helvetica Neue',sans-serif;color:#1c1c1e;
margin:0;background:#f5f5f7}main{max-width:1080px;margin:0 auto;padding:36px 32px 60px}
h1{font-size:26px;font-weight:650;letter-spacing:-.01em;margin:0 0 2px}.sub{color:#6e6e73;margin-bottom:22px}
.grid{display:grid;grid-template-columns:1.25fr 1fr;gap:20px;align-items:start}
.card{background:#fff;border-radius:16px;padding:18px 20px;box-shadow:0 1px 2px rgba(0,0,0,.06)}
h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#6e6e73;margin:0 0 10px;font-weight:600}
table{width:100%;border-collapse:collapse}td,th{padding:7px 6px;text-align:left;border-top:1px solid #ececef;vertical-align:top}
th{font-weight:600;color:#6e6e73;font-size:12px;border-top:0}td.n{width:26px}
.b{display:inline-block;width:22px;height:22px;border-radius:11px;background:#1c1c1e;color:#fff;text-align:center;
font-size:12px;line-height:22px;font-weight:600}.k{color:#6e6e73}.cam dt{color:#6e6e73;float:left;width:42%}
.cam dd{margin:0 0 4px 42%}img{max-width:100%;border-radius:10px;display:block}svg{width:100%;height:auto;display:block}
.stack{display:grid;gap:20px}@media print{body{background:#fff}.card{box-shadow:none;border:1px solid #e5e5ea}}
"""


def _e(v):
    return html.escape(str(v))


def build(scene, path):
    t = S.get_target(scene, create=False)
    tl = t.location if t else None
    tx, ty = (tl.x, tl.y) if tl else (0.0, 0.0)
    lights = S.roots(scene, 'LIGHT')
    cards = S.roots(scene, 'CARD')
    cam = S.camera_root(scene)
    pts = [(0.0, 0.0)]
    for o in lights + cards + ([cam] if cam else []):
        pts.append((o.location.x - tx, o.location.y - ty))
    studio = S.roots(scene, 'STUDIO')
    if studio and scene.ps.backdrop in ('PAPER', 'FABRIC'):
        pts.append((0.0, 2.3 - ty))
    ext = max(1.2, max(max(abs(x), abs(y)) for x, y in pts) + 0.7)
    W = 620.0
    k = W / 2 / ext

    def P(x, y):
        return W / 2 + (x - tx) * k, W / 2 - (y - ty) * k

    sv = ['<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">' % (W, W),
          '<rect width="100%%" height="100%%" rx="12" fill="#fafafa"/>']
    step = 0.5 if ext < 3 else 1.0
    n = int(ext / step) + 1
    for i in range(-n, n + 1):
        a = W / 2 + i * step * k
        sv.append('<path d="M%.1f 0V%d M0 %.1fH%d" stroke="#e9e9ec" stroke-width="1"/>' % (a, W, a, W))
    sv.append('<text x="12" y="%d" font-size="11" fill="#8e8e93">%s %g m</text>' % (W - 10, _e(T('Grid')), step))
    if studio and scene.ps.backdrop in ('PAPER', 'FABRIC'):
        hw = S.WIDTHS[scene.ps.width][1] / 2
        x0, y0 = P(-hw, 2.2)
        x1, _ = P(hw, 2.2)
        sv.append('<path d="M%.1f %.1fH%.1f" stroke="#8e8e93" stroke-width="6" stroke-linecap="round"/>' % (x0, y0, x1))
    cx, cy = W / 2, W / 2
    sv.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#d9c2b0" stroke="#1c1c1e" stroke-width="1.5"/>' % (cx, cy, max(9, 0.16 * k)))
    if cam:
        p = cam.ps
        x, y = P(cam.location.x, cam.location.y)
        bd = BODIES[p.body]
        sw = bd['sh'] if p.portrait else bd['sw']
        half = math.atan(sw / 2 / p.focal)
        base = math.atan2(cy - y, cx - x)
        r = math.hypot(cx - x, cy - y) * 1.25
        a0, a1 = base - half, base + half
        sv.append('<path d="M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" fill="rgba(10,132,255,.10)" stroke="#0a84ff" stroke-width="1"/>' % (
            x, y, x + r * math.cos(a0), y + r * math.sin(a0), x + r * math.cos(a1), y + r * math.sin(a1)))
        sv.append('<g transform="translate(%.1f %.1f) rotate(%.1f)"><rect x="-13" y="-9" width="20" height="18" rx="3" fill="#0a84ff"/>'
                  '<rect x="7" y="-5" width="9" height="10" rx="2" fill="#0a84ff"/></g>' % (x, y, math.degrees(base)))
    rows = []
    for i, o in enumerate(lights, 1):
        p = o.ps
        md = MODIFIERS[p.modifier]
        pv = S.pivot_world(o)
        x, y = P(pv.x, pv.y)
        ang = math.atan2(cy - y, cx - x) if p.aim else -(p.pan + math.pi / 2) + math.pi
        size = max(16.0, (md['w'] if md['shape'] != 'RECT' or p.horizontal else md['w']) * k)
        col = '#ff9f0a' if p.enabled else '#c7c7cc'
        sv.append('<path d="M%.1f %.1fL%.1f %.1f" stroke="%s" stroke-width="1" stroke-dasharray="4 4"/>' % (x, y, cx, cy, col))
        if (o.location.x, o.location.y) != (pv.x, pv.y):
            bx, by = P(o.location.x, o.location.y)
            sv.append('<path d="M%.1f %.1fL%.1f %.1f" stroke="#1c1c1e" stroke-width="2"/><circle cx="%.1f" cy="%.1f" r="4" fill="#1c1c1e"/>' % (bx, by, x, y, bx, by))
        shape = ('<rect x="0" y="%.1f" width="9" height="%.1f" rx="3" fill="%s"/>' % (-size / 2, size, col)
                 if md['optic'] == 'AREA' else '<circle cx="4" cy="0" r="8" fill="%s"/>' % col)
        sv.append('<g transform="translate(%.1f %.1f) rotate(%.1f)"><rect x="-18" y="-7" width="18" height="14" rx="3" fill="#1c1c1e"/>%s</g>' % (
            x, y, math.degrees(ang), shape))
        bx, by = x - 20 * math.cos(ang), y - 20 * math.sin(ang)
        sv.append('<circle cx="%.1f" cy="%.1f" r="10" fill="#1c1c1e"/><text x="%.1f" y="%.1f" font-size="11" font-weight="600" fill="#fff" text-anchor="middle">%d</text>' % (
            bx, by, bx, by + 4, i))
        extra = []
        if md['optic'] == 'AREA' and p.grid != 'NONE':
            extra.append(T('Grid') + ' ' + GRID_NAMES[p.grid])
        if p.gel != 'NONE':
            extra.append(T(GELS[p.gel][0]))
        _, dist, az = S.polar(o)
        rows.append('<tr><td class="n"><span class="b">%d</span></td><td><b>%s</b><br><span class="k">%s</span></td>'
                    '<td>%s<br><span class="k">%s</span></td><td>%s · %s<br><span class="k">%d K</span></td>'
                    '<td>%.2f m · %+d°<br><span class="k">↑ %.2f m</span></td></tr>' % (
                        i, _e(o.name), _e(FIXTURES[p.fixture]['name']), _e(T(md['name'])), _e(' · '.join(extra)),
                        _e(S.power_text(o)), _e(S.fstop_text(S.meter(o, scene)) if p.enabled else '–'), p.kelvin,
                        dist, round(math.degrees(az)), p.height))
    crow = []
    for o in cards:
        cd = CARDS[o.ps.card]
        x, y = P(o.location.x, o.location.y)
        ang = math.atan2(cy - y, cx - x)
        size = max(14.0, cd['w'] * k)
        fill = {'black': '#1c1c1e', 'white': '#fff', 'silver': '#d1d1d6', 'gold': '#e6c36a', 'mirror': '#bfe3ff'}.get(cd['mat'], '#fff')
        if cd['geo'] == 'vflat':            # V 板：按折角画成朝主体张开的 V 形
            half = o.ps.fold / 2
            dx, dy = size * math.cos(half), size * math.sin(half)
            for wd, col in ((5.0, '#1c1c1e'), (2.6, fill)):
                sv.append('<g transform="translate(%.1f %.1f) rotate(%.1f)"><polyline points="%.1f,%.1f 0,0 %.1f,%.1f" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" stroke-linecap="round"/></g>' % (
                    x, y, math.degrees(ang), dx, -dy, dx, dy, col, wd))
        else:
            sv.append('<g transform="translate(%.1f %.1f) rotate(%.1f)"><rect x="-2.5" y="%.1f" width="5" height="%.1f" fill="%s" stroke="#1c1c1e" stroke-width="1.2"/></g>' % (
                x, y, math.degrees(ang), -size / 2, size, fill))
        _, dist, az = S.polar(o)
        crow.append('<tr><td>%s</td><td>%.2f m · %+d°</td><td>↑ %.2f m</td></tr>' % (_e(T(cd['name'])), dist, round(math.degrees(az)), o.ps.height))
    sv.append('</svg>')
    title = os.path.splitext(os.path.basename(bpy.data.filepath))[0] if bpy.data.filepath else T('Set Plan')
    shot = ''
    try:
        img = bpy.data.images.get('Render Result')
        png = os.path.splitext(path)[0] + '.png'
        img.save_render(png)
        if os.path.getsize(png) > 2000:
            shot = '<div class="card"><h2>%s</h2><img src="%s"></div>' % (_e(T('Photo')), _e(os.path.basename(png)))
    except Exception:
        pass
    camhtml = ''
    if cam:
        p = cam.ps
        _, dist, _ = S.polar(cam)
        camhtml = ('<div class="card"><h2>%s</h2><dl class="cam"><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s · %g mm</dd>'
                   '<dt>%s</dt><dd>f/%g · 1/%d · ISO %d</dd><dt>%s</dt><dd>%d K</dd><dt>%s</dt><dd>%.2f m · ↑ %.2f m</dd></dl></div>') % (
            _e(T('Camera')), _e(T('Body')), _e(BODIES[p.body]['name']), _e(T('Lens')), _e(LENSES[p.lens]['name']), p.focal,
            _e(T('Exposure')), round(p.fstop, 1), p.shutter, p.iso, _e(T('White Balance')), p.wb, _e(T('Distance')), dist, p.height)
    gear = {}
    for o in lights:
        for name in (FIXTURES[o.ps.fixture]['name'], T(MODIFIERS[o.ps.modifier]['name'])):
            gear[name] = gear.get(name, 0) + 1
    for o in cards:
        name = T(CARDS[o.ps.card]['name'])
        gear[name] = gear.get(name, 0) + 1
    gearhtml = ''.join('<tr><td>%d ×</td><td>%s</td></tr>' % (n_, _e(k_)) for k_, n_ in gear.items())
    doc = ('<!doctype html><html><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body><main>'
           '<h1>%s</h1><div class="sub">%s</div><div class="grid"><div class="stack"><div class="card"><h2>%s</h2>%s</div>'
           '<div class="card"><h2>%s</h2><table><tr><th></th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>%s</table></div></div>'
           '<div class="stack">%s%s%s<div class="card"><h2>%s</h2><table>%s</table></div></div></div></main></body></html>') % (
        _e(title), CSS, _e(title), _e(T('Set Plan')), _e(T('Top View')), ''.join(sv), _e(T('Lights')), _e(T('Light')),
        _e(T('Modifier')), _e(T('Power')), _e(T('Position')), ''.join(rows), shot, camhtml,
        ('<div class="card"><h2>%s</h2><table>%s</table></div>' % (_e(T('Shaper')), ''.join(crow))) if crow else '',
        _e(T('Gear List')), gearhtml)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)
    return path


def to_pdf(html_path):
    """把灯位图 HTML 转成 PDF：先用插件自带的小工具（系统 WebKit），不行再试 Chrome。失败返回 None。"""
    import shutil
    import stat
    import subprocess
    pdf = os.path.splitext(html_path)[0] + '.pdf'
    tool = os.path.join(os.path.dirname(__file__), 'bin', 'html2pdf')
    cmds = []
    if os.path.exists(tool):
        try:
            os.chmod(tool, os.stat(tool).st_mode | stat.S_IXUSR)
        except Exception:
            pass
        cmds.append([tool, html_path, pdf])
    for chrome in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                   '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', shutil.which('chromium') or ''):
        if chrome and os.path.exists(chrome):
            cmds.append([chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                         '--print-to-pdf=' + pdf, 'file://' + html_path])
    for c in cmds:
        try:
            if os.path.exists(pdf):
                os.remove(pdf)
            subprocess.run(c, timeout=40, capture_output=True)
            if os.path.exists(pdf) and os.path.getsize(pdf) > 1000:
                return pdf
        except Exception:
            continue
    return None
