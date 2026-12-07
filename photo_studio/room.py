# 写实影棚房间：大小（小 / 中 / 大 / 超大）、风格（白墙棚 / 工业 loft / 黑棚 / 自然光棚）、四面墙可开窗。
# 墙、地、顶用 ambientCG 的 CC0 写实材质（4K，放在 T7 的「Blender素材库/影棚材质」），盒式投影，不需要展 UV。
# 窗户是独立器材（kind = WINDOW）：窗框 + 玻璃 + 窗台；墙上用布尔真的挖洞，日光能照进来。
# 布局：主体在原点，相机在 −Y 方向；后墙在 +Y。从外面俯看时墙背面透明（背面剔除），方便布灯；渲染时墙是实的。
import math
import os

import bpy
from mathutils import Matrix, Vector

from . import studio as S
from .i18n import T

TEX_DIR = '/Volumes/T7 Shield/Blender素材库/影棚材质'

# 宽（X）、深（Y）、高（Z），米；front = 主体到前墙（相机身后那面）的距离
ROOM_SIZES = {
    'S': ('Small', 5.0, 6.0, 3.6, 3.6),            # 默认层高按好的租赁棚：小棚也要 3.6 米，大棚 5.5–7 米
    'M': ('Medium', 7.0, 8.0, 4.5, 4.8),
    'L': ('Large', 10.0, 12.0, 5.5, 7.0),
    'XL': ('Extra Large', 14.0, 16.0, 7.0, 9.0),
}

# 每种风格：墙、地、顶的材质（ambientCG 编号、平铺尺寸米、颜色乘数、粗糙度乘数）+ 窗框颜色 + 踢脚线颜色
# 墙 / 地 / 顶：(ambientCG 编号, 平铺米, 颜色乘数, 粗糙度乘数[, 去饱和[, 斑驳]])。
# 编号写 'PAINT' = 平滑哑光乳胶漆（高级棚的墙都是平整的漆面，不要粗糙抹灰）：('PAINT', 0, 颜色, 粗糙度, 0, 云状深浅)。
# 其他键：tall 层高倍数；win 窗型（ARCH 拱窗 / STEEL 细钢格子窗 / FRENCH 法式落地窗）；beams（TIMBER 木桁架 / 其他黑钢梁）；
# skylight / cove / curtain / mouldings = 选这个风格时默认打开天窗 / 后墙无影弧 / 纱帘 / 护墙板线条（之后可单独开关）。
ROOM_STYLES = {
    'WHITE': dict(name='White Studio', wall=('PAINT', 0, (0.8, 0.8, 0.79), 0.9),
                  floor=('Concrete034', 2.5, (0.75, 0.75, 0.75), 0.6), ceil=('PAINT', 0, (0.82, 0.82, 0.81), 0.95),
                  frame=(0.02, 0.02, 0.02), skirt=(0.8, 0.8, 0.79)),
    'LOFT': dict(name='Industrial Loft', wall=('Bricks105', 2.4, (1.0, 1.0, 1.0), 1.0),
                 floor=('WoodFloor051', 2.0, (1.0, 1.0, 1.0), 0.8), ceil=('Concrete034', 2.5, (0.7, 0.7, 0.7), 1.0),
                 frame=(0.015, 0.015, 0.015), skirt=(0.03, 0.03, 0.03), beams=True),
    'DARK': dict(name='Black Studio', wall=('PAINT', 0, (0.025, 0.025, 0.025), 0.95),
                 floor=('Rubber004', 1.2, (0.25, 0.25, 0.25), 1.0), ceil=('PAINT', 0, (0.02, 0.02, 0.02), 0.95),
                 frame=(0.02, 0.02, 0.02), skirt=(0.02, 0.02, 0.02)),
    'DAYLIGHT': dict(name='Daylight Studio', wall=('PaintedBricks004', 2.0, (1.0, 0.99, 0.97), 1.0, 0.9),
                     floor=('WoodFloor064', 2.0, (1.0, 1.0, 1.0), 0.8), ceil=('PAINT', 0, (0.82, 0.82, 0.81), 0.95),
                     frame=(0.9, 0.9, 0.88), skirt=(0.9, 0.9, 0.88)),
    'MARBLE': dict(name='Marble Hall', wall=('Marble021', 2.4, (1.0, 1.0, 1.0), 0.9),
                   floor=('Marble016', 2.4, (1.0, 1.0, 1.0), 0.9), ceil=('PAINT', 0, (0.8, 0.8, 0.79), 0.95),
                   frame=(0.75, 0.62, 0.4), skirt=(0.05, 0.05, 0.05)),
    'STONE': dict(name='Stone Wall', wall=('Rock051', 2.8, (1.0, 1.0, 1.0), 1.0),
                  floor=('Concrete034', 2.5, (0.6, 0.6, 0.6), 0.7), ceil=('Concrete034', 2.5, (0.7, 0.7, 0.7), 1.0),
                  frame=(0.02, 0.02, 0.02), skirt=(0.03, 0.03, 0.03), beams=True),
    'TRAVERTINE': dict(name='Travertine', wall=('Travertine009', 2.4, (1.0, 1.0, 1.0), 1.0),
                       floor=('WoodFloor064', 2.0, (1.0, 1.0, 1.0), 0.8), ceil=('PAINT', 0, (0.82, 0.8, 0.77), 0.95),
                       frame=(0.85, 0.82, 0.76), skirt=(0.85, 0.82, 0.76)),
    # ── 高端设计型影棚（参考巴黎 / 伦敦 / 芝加哥 / 蒙特利尔的自然光租赁棚）──
    'HAUSSMANN': dict(name='Parisian Salon', wall=('PAINT', 0, (0.74, 0.72, 0.68), 0.9, 0, 0.03),
                      floor=('WoodFloor036', 2.0, (0.78, 0.66, 0.52), 0.7), ceil=('PAINT', 0, (0.8, 0.79, 0.76), 0.95),
                      frame=(0.78, 0.77, 0.74), skirt=(0.74, 0.72, 0.68), win='FRENCH', curtain=True, mouldings=True),
    'LIMEWASH': dict(name='Limewash Atelier', wall=('PAINT', 0, (0.78, 0.68, 0.56), 0.95, 0, 0.24),
                     floor=('WoodFloor036', 2.0, (0.86, 0.76, 0.64), 0.75), ceil=('PAINT', 0, (0.8, 0.77, 0.72), 0.95),
                     frame=(0.035, 0.032, 0.028), skirt=(0.78, 0.68, 0.56), tall=1.1, win='ARCH', curtain=True),
    'GALLERY': dict(name='Gallery Loft', wall=('PAINT', 0, (0.8, 0.8, 0.78), 0.9),
                    floor=('Concrete034', 3.0, (0.78, 0.77, 0.75), 0.35), ceil=('PAINT', 0, (0.82, 0.82, 0.8), 0.95),
                    frame=(0.02, 0.02, 0.02), skirt=(0.8, 0.8, 0.78), tall=1.2, win='STEEL', beams='TIMBER',
                    skylight=True, cove=True),
    'TERRAZZO': dict(name='Terrazzo Studio', wall=('PAINT', 0, (0.76, 0.73, 0.69), 0.9, 0, 0.04),
                     floor=('Terrazzo013', 1.8, (0.97, 0.95, 0.92), 0.35), ceil=('PAINT', 0, (0.8, 0.79, 0.77), 0.95),
                     frame=(0.025, 0.025, 0.025), skirt=(0.76, 0.73, 0.69), win='STEEL', curtain=True),
    'HERITAGE': dict(name='Heritage Loft', wall=('PAINT', 0, (0.62, 0.53, 0.43), 0.95, 0, 0.2),
                     floor=('WoodFloor034', 2.4, (0.85, 0.78, 0.7), 0.8), ceil=('PAINT', 0, (0.76, 0.72, 0.66), 0.95),
                     frame=(0.03, 0.028, 0.025), skirt=(0.25, 0.2, 0.16), tall=1.1, win='ARCH', beams='TIMBER'),
}

BEAM_WOOD = ('Wood049', 1.5, (0.82, 0.72, 0.6), 0.9)

WALLS = {'N': 'Back Wall', 'S': 'Front Wall', 'E': 'Right Wall', 'W': 'Left Wall'}
T_WALL = 0.2


def default_height(scene, size=None, style=None):
    """这个大小 + 风格的默认层高（米）。用户可以在面板里随便改（scene.ps.room_height）。"""
    h = ROOM_SIZES[size or scene.ps.room_size][3]
    return round(h * ROOM_STYLES[style or scene.ps.room_style].get('tall', 1.0), 1)


def room_box(scene):
    """四面墙内面的位置（米）：x0 西墙、x1 东墙、y0 前墙（相机身后）、y1 后墙。主体在原点。
    2026-12-06 用户：“整个房子前后左右的墙应该可以移动，跟窗户一样”——拖过的墙记在 room_wall_e/w/n/s（离原点的距离），
    0 = 没拖过，按大小预设。换大小时四个值清零。"""
    _, w, d, h, front = ROOM_SIZES[scene.ps.room_size]
    s = scene.ps
    e = s.room_wall_e if s.room_wall_e > 0 else w / 2
    wst = s.room_wall_w if s.room_wall_w > 0 else w / 2
    n = s.room_wall_n if s.room_wall_n > 0 else d - front
    so = s.room_wall_s if s.room_wall_s > 0 else front
    return -wst, e, -so, n


def room_dims(scene):
    x0, x1, y0, y1 = room_box(scene)
    h = scene.ps.room_height if scene.ps.room_height > 0 else default_height(scene)
    return x1 - x0, y1 - y0, h, -y0, y1


def window_world(scene, box=None):
    """记下每扇窗在世界里的位置（挪墙前调用），挪完墙后用 keep_windows 还原：别的墙上的窗户不跟着跑。"""
    out = []
    for wnd in S.roots(scene, 'WINDOW'):
        o, ax, n, L = _wall_frame(scene, wnd.ps.wall, box)
        out.append((wnd.name, (o + ax * wnd.ps.along).copy()))
    return out


def keep_windows(scene, saved):
    with S.Lock():
        for name, P in saved:
            wnd = bpy.data.objects.get(name)
            if wnd is None:
                continue
            o, ax, n, L = _wall_frame(scene, wnd.ps.wall)
            wnd.ps.along = (P - o).dot(ax)


# ───────────── 材质 ─────────────
def _find(folder, key):
    try:
        for f in sorted(os.listdir(folder)):
            if not f.startswith('.') and key.lower() in f.lower() and f.lower().endswith(('.jpg', '.png')):
                return os.path.join(folder, f)
    except Exception:
        pass
    return None


def pbr_material(name, spec):
    """ambientCG 材质 → 盒式投影 PBR。贴图缺失（T7 没插）时退回纯色。"""
    tex_id, tile, tint, rough_k = spec[:4]
    desat = spec[4] if len(spec) > 4 else 0.0            # 去饱和（0..1），用来把偏色的漆面拉回中性
    mottle = spec[5] if len(spec) > 5 else 0.0           # 石灰墙的大块深浅（0..1）
    key = 'PS room %s %s %.2f-%.2f-%.2f %.2f %.2f' % (name, tex_id, *tint, desat, mottle)
    m = bpy.data.materials.get(key)
    if m:
        return m
    m = bpy.data.materials.new(key)
    nt = S._nodes(m)
    N, L = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial')
    b = N.new('ShaderNodeBsdfPrincipled')
    L.new(b.outputs[0], out.inputs[0])
    m.use_backface_culling = True               # 从外面看穿墙（实体视图），渲染不受影响
    if tex_id == 'PAINT':
        return _paint(m, b, nt, tint, rough_k, mottle)
    folder = os.path.join(TEX_DIR, tex_id)
    col_p = _find(folder, '_Color')
    if col_p is None:
        b.inputs['Base Color'].default_value = (*[0.5 * t for t in tint], 1)
        b.inputs['Roughness'].default_value = 0.8
        m.diffuse_color = (*[min(1, 0.5 * t + 0.05) for t in tint], 1)
        return m
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile)
    L.new(tc.outputs['Object'], mp.inputs[0])

    def img(path, noncolor):
        n = N.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(path, check_existing=True)
        if noncolor:
            n.image.colorspace_settings.name = 'Non-Color'
        n.projection = 'BOX'
        n.projection_blend = 0.2
        L.new(mp.outputs[0], n.inputs[0])
        return n
    c = img(col_p, False)
    src = c.outputs[0]
    if desat > 0:
        hs = N.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value = 1.0 - desat
        hs.inputs['Value'].default_value = 1.0 + desat * 0.35
        L.new(c.outputs[0], hs.inputs['Color'])
        src = hs.outputs[0]
    if mottle > 0:
        # 石灰水刷墙：刷子留下的半米到两米的云状深浅，叠在细纹理上
        nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 0.55
        nz.inputs['Detail'].default_value = 6.0
        nz.inputs['Roughness'].default_value = 0.62
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = N.new('ShaderNodeMapRange')
        ramp.inputs['From Min'].default_value = 0.3
        ramp.inputs['From Max'].default_value = 0.7
        ramp.inputs['To Min'].default_value = 1.0 - mottle
        ramp.inputs['To Max'].default_value = 1.0 + mottle * 0.25
        L.new(nz.outputs['Fac'], ramp.inputs['Value'])
        mo = N.new('ShaderNodeMix')
        mo.data_type = 'RGBA'
        mo.blend_type = 'MULTIPLY'
        mo.inputs[0].default_value = 1.0
        L.new(src, mo.inputs[6])
        L.new(ramp.outputs[0], mo.inputs[7])
        src = mo.outputs[2]
    tintn = N.new('ShaderNodeMix')
    tintn.data_type = 'RGBA'
    tintn.blend_type = 'MULTIPLY'
    tintn.inputs[0].default_value = 1.0
    tintn.inputs[7].default_value = (*tint, 1)
    L.new(src, tintn.inputs[6])
    L.new(tintn.outputs[2], b.inputs['Base Color'])
    r_p = _find(folder, '_Roughness')
    if r_p:
        r = img(r_p, True)
        mul = N.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = rough_k
        mul.use_clamp = True
        L.new(r.outputs[0], mul.inputs[0])
        L.new(mul.outputs[0], b.inputs['Roughness'])
    d_p = _find(folder, '_Displacement')
    if d_p:
        d = img(d_p, True)
        bump = N.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.12 if mottle > 0 else 0.35     # 石灰墙是刷出来的，纹理要软
        bump.inputs['Distance'].default_value = 0.01
        L.new(d.outputs[0], bump.inputs['Height'])
        L.new(bump.outputs[0], b.inputs['Normal'])
    avg = [0.55 * t for t in tint]
    m.diffuse_color = (*[min(1, v ** 0.6) for v in avg], 1)
    return m


def _paint(m, b, nt, color, rough, mottle):
    """平滑哑光乳胶漆：几乎无纹理，只有辊涂留下的极细颗粒和很淡的大块深浅（石灰水刷墙时 mottle 大一些）。"""
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.45
    nz.inputs['Detail'].default_value = 5.0
    nz.inputs['Roughness'].default_value = 0.6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    k = 0.015 + mottle
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.3
    mr.inputs['From Max'].default_value = 0.7
    mr.inputs['To Min'].default_value = 1.0 - k
    mr.inputs['To Max'].default_value = 1.0 + k * 0.4
    L.new(nz.outputs['Fac'], mr.inputs['Value'])
    mul = N.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    mul.inputs[6].default_value = (*color, 1)
    L.new(mr.outputs[0], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    fine = N.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 260.0
    fine.inputs['Detail'].default_value = 2.0
    L.new(tc.outputs['Object'], fine.inputs['Vector'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.025
    bump.inputs['Distance'].default_value = 0.002
    L.new(fine.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs[0], b.inputs['Normal'])
    m.diffuse_color = (*[min(1, c ** 0.6) for c in color], 1)
    return m


def flat_material(key, color, rough=0.5, metal=0.0):
    name = 'PS room ' + key
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        S._nodes(m)
        out = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
        b = S._bsdf(m.node_tree, color, rough, metal)
        m.node_tree.links.new(b.outputs[0], out.inputs[0])
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    m.diffuse_color = (*[min(1, c ** 0.6) for c in color], 1)
    return m


GLASS_VER = 2


def glass_material():
    """窗玻璃：薄玻璃（平板玻璃两面平行，光线穿过后方向不变，所以不用折射 BSDF，也就不需要焦散）。
    每个面 = 菲涅尔反光 + 其余透过（带一点浮法玻璃的淡绿吸收）。
    菲涅尔用 Schlick 公式按 |cos| 算，正反两面一样：不能用 Fresnel 节点——它在背面按“从玻璃里往外射”算，
    入射角超过约 42° 就全反射，斜射进来的日光会在出射面被整块挡回去、从屋里斜看窗户像镜子（2026-12-06 修）。
    8 mm 厚的两个面合起来：正入射反射约 8%、透过约 90%，斜射时反光按菲涅尔增强，和真实单层玻璃一致。"""
    m = bpy.data.materials.get('PS room glass')
    if m and m.get('ps_glass_ver') == GLASS_VER:
        return m
    if m is None:
        m = bpy.data.materials.new('PS room glass')
    nt = S._nodes(m)
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputMaterial')
    tr = N.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = (0.988, 0.996, 0.992, 1.0)   # 每面约 0.5–1% 吸收，偏一点点绿（浮法玻璃）
    gl = N.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.004
    geo = N.new('ShaderNodeNewGeometry')
    dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    L.new(geo.outputs['Normal'], dot.inputs[0]); L.new(geo.outputs['Incoming'], dot.inputs[1])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(dot.outputs['Value'], ab.inputs[0])
    om = N.new('ShaderNodeMath'); om.operation = 'SUBTRACT'; om.inputs[0].default_value = 1.0
    L.new(ab.outputs[0], om.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0
    L.new(om.outputs[0], pw.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'MULTIPLY_ADD'      # F = F0 + (1 − F0)·(1 − |cos|)^5，F0 = 0.04（n = 1.52）
    fr.inputs[1].default_value = 0.96; fr.inputs[2].default_value = 0.04
    L.new(pw.outputs[0], fr.inputs[0])
    mix = N.new('ShaderNodeMixShader')
    L.new(fr.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(gl.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    m.diffuse_color = (0.6, 0.75, 0.85, 0.25)
    m['ps_glass_ver'] = GLASS_VER
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    return m


# ───────────── 房间 ─────────────
def cutters_collection(scene):
    c = bpy.data.collections.get('PS Window Cutters')
    if c is None:
        c = bpy.data.collections.new('PS Window Cutters')
        S.get_coll(scene).children.link(c)
        c.hide_render = True
    try:
        lc = bpy.context.view_layer.layer_collection
        stack = [lc]
        while stack:
            x = stack.pop()
            if x.collection == c:
                x.hide_viewport = True
            stack.extend(x.children)
    except Exception:
        pass
    return c


def _box(g, lo, hi, mat=0):
    c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)
    g.box(c, (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]), mat=mat)


def build_room(scene):
    """按大小 / 风格建房间（墙、地、顶、踢脚线、loft 的梁），并把已有窗户重新挖洞。"""
    clear_room(scene)
    s = scene.ps
    st = ROOM_STYLES[s.room_style]
    w, d, h, front, back = room_dims(scene)
    x0, x1, y0, y1 = room_box(scene)
    cx = (x0 + x1) / 2
    scene['ps_room_box'] = [x0, x1, y0, y1]
    t = T_WALL
    mats_wall = pbr_material('wall', st['wall'])
    cut = cutters_collection(scene)
    # 墙 = 朝屋里的单面（从外面看背面剔除 → 俯看能看进屋；从屋里看是实的）。窗洞用布尔从墙上挖掉。
    walls = {
        'N': ((x1, y1, 0), (x0, y1, 0), (0, -1, 0)),
        'S': ((x0, y0, 0), (x1, y0, 0), (0, 1, 0)),
        'E': ((x1, y0, 0), (x1, y1, 0), (-1, 0, 0)),
        'W': ((x0, y1, 0), (x0, y0, 0), (1, 0, 0)),
    }
    root = S.new_obj(scene, T('Studio Room'), bpy.data.meshes.new('room'))
    root.ps.kind = 'ROOM'
    root.hide_select = True
    for key, (a, b, nrm) in walls.items():
        quad = [Vector(a), Vector(b), Vector(b) + Vector((0, 0, h)), Vector(a) + Vector((0, 0, h))]
        if (quad[1] - quad[0]).cross(quad[2] - quad[0]).dot(Vector(nrm)) < 0:
            quad.reverse()
        me = bpy.data.meshes.new('wall_' + key)
        me.from_pydata([tuple(v) for v in quad], [], [(0, 1, 2, 3)])
        ob = S.new_obj(scene, root.name + '.' + key, me, root, 'wall_' + key)
        ob.hide_select = False                          # 墙可以点：点中后出现挪墙手柄（gizmos.PS_GGT_room）
        ob.lock_location = ob.lock_rotation = ob.lock_scale = (True, True, True)
        ob.data.materials.append(mats_wall)
        md = ob.modifiers.new('Windows', 'BOOLEAN')
        md.operation = 'DIFFERENCE'
        md.operand_type = 'COLLECTION'
        md.collection = cut
        md.solver = 'EXACT'
    g = S.Geo()
    _box(g, (x0 - t, y0 - t, -0.05), (x1 + t, y1 + t, 0.0))
    fl = S.new_obj(scene, root.name + '.floor', g.to_mesh('floor'), root, 'floor')
    fl.hide_select = True
    fl.data.materials.append(pbr_material('floor', st['floor']))
    if s.room_ceiling:
        me = bpy.data.meshes.new('ceiling')
        me.from_pydata([(x0, y0, h), (x0, y1, h), (x1, y1, h), (x1, y0, h)], [], [(0, 1, 2, 3)])   # 法线朝下
        ce = S.new_obj(scene, root.name + '.ceiling', me, root, 'ceiling')
        ce.hide_select = True
        ce.data.materials.append(pbr_material('ceil', st['ceil']))
        sky = s.room_skylight
        beams = st.get('beams')
        if beams:
            g = S.Geo()
            n = max(2, int(d / 2.5))
            ys = [y0 + (y1 - y0) * i / n for i in range(1, n)]
            if beams == 'TIMBER':
                # 木桁架：横跨房间的主梁 + 两侧墙上的托木 + 一根纵向脊檩，老仓库 / 画廊改造棚的样子
                bw, bd = 0.24, 0.42
                for y in ys:
                    _box(g, (x0, y - bw / 2, h - bd), (x1, y + bw / 2, h))
                    for xs in (x0, x1 - 0.5):
                        _box(g, (xs, y - bw / 2 + 0.02, h - bd - 0.5), (xs + 0.5, y + bw / 2 - 0.02, h - bd))
                xr = (cx,) if not sky else (cx - w * 0.22, cx + w * 0.22)
                for x in xr:
                    _box(g, (x - 0.1, y0, h - 0.26), (x + 0.1, y1, h))
                mat = pbr_material('beam', BEAM_WOOD)
            else:
                for y in ys:
                    _box(g, (x0, y - 0.12, h - 0.35), (x1, y + 0.12, h))
                mat = flat_material('beam', (0.03, 0.03, 0.03), 0.6, 0.8)
            bm = S.new_obj(scene, root.name + '.beams', g.to_mesh('beams'), root, 'beams')
            bm.hide_select = True
            bm.data.materials.append(mat)
        if sky:
            _skylights(scene, root, ce, st, (x0, x1, y0, y1, h), cut, [y for y in (ys if beams else [])])
    if s.room_cove:
        _cove(scene, root, (x0, x1, y0, y1, h), cut)
    # 踢脚线
    g = S.Geo()
    k, hh = 0.015, 0.1
    if not s.room_mouldings:                             # 有护墙板线条时用它自己的高踢脚线
        if not s.room_cove:
            _box(g, (x0, y1 - k, 0), (x1, y1, hh))
        _box(g, (x0, y0, 0), (x1, y0 + k, hh))
        _box(g, (x1 - k, y0, 0), (x1, y1, hh))
        _box(g, (x0, y0, 0), (x0 + k, y1, hh))
    sk = S.new_obj(scene, root.name + '.skirting', g.to_mesh('skirting'), root, 'skirting')
    sk.hide_select = True
    sk.data.materials.append(flat_material('skirt', st['skirt'], 0.4))
    for wnd in S.roots(scene, 'WINDOW'):
        refresh_window(wnd, scene, mouldings=False)
    refresh_mouldings(scene)
    hide_top(scene)
    return root


TOP_PARTS = ('ceiling', 'beams', 'skylights', 'skycut')


def hide_top(scene):
    """天花板默认不出现（用户 2026-12-06：不管 Blender 设置还是插件设置，天花板都不需要出现，要能从上往下看）：
    天花板 / 吊顶横梁 / 天窗对相机不可见，视图里只留轮廓线、点不中；仍参与反光挡光，渲染出来的光不变。
    关掉 room_ceiling_hidden 才恢复成普通实体。每次重建房间都会再套一次。"""
    s = getattr(scene, 'ps', None)
    on = getattr(s, 'room_ceiling_hidden', True) if s else True
    for o in scene.objects:
        if o.get('ps_part') in TOP_PARTS or o.name.endswith(tuple('.' + p for p in TOP_PARTS)):
            if o.get('ps_part') == 'skycut' or o.name.endswith('.skycut'):
                continue
            o.visible_camera = not on
            o.display_type = 'WIRE' if on else 'TEXTURED'
            o.hide_select = on


def _skylights(scene, root, ceiling, st, box, cut, beam_ys):
    """顶上一排天窗：天花板上布尔挖洞 + 一圈采光井 + 黑钢框 + 玻璃。天光从正上方下来，是画廊棚最典型的光。"""
    x0, x1, y0, y1, h = box
    w, d = x1 - x0, y1 - y0
    md = ceiling.modifiers.new('Skylights', 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.operand_type = 'COLLECTION'
    md.collection = cut
    md.solver = 'EXACT'
    sw = max(1.0, min(2.2, w * 0.2))
    # 放在梁和梁之间
    edges = [y0] + sorted(beam_ys) + [y1]
    bays = [(a, b) for a, b in zip(edges, edges[1:]) if b - a > 1.2]
    if not beam_ys:
        n = max(1, int(d / 4))
        bays = [(y0 + d * i / n, y0 + d * (i + 1) / n) for i in range(n)]
    bays = bays[1:-1] if len(bays) > 3 else bays
    g = S.Geo()
    gc = S.Geo()
    well, fw = 0.45, 0.05
    for a, b in bays:
        m = 0.35 if beam_ys else 0.6
        ya, yb = a + m, b - m
        xa, xb = (x0 + x1) / 2 - sw / 2, (x0 + x1) / 2 + sw / 2
        _box(gc, (xa, ya, h - 0.3), (xb, yb, h + 0.3))
        # 采光井四壁（朝里）
        for (p, q) in (((xa, ya), (xb, ya)), ((xb, ya), (xb, yb)), ((xb, yb), (xa, yb)), ((xa, yb), (xa, ya))):
            o = len(g.v)
            g.v += [(p[0], p[1], h), (q[0], q[1], h), (q[0], q[1], h + well), (p[0], p[1], h + well)]
            g.f.append((o + 3, o + 2, o + 1, o))
            g.m.append(0)
        # 钢框和分格
        z = h + well
        _box(g, (xa, ya, z - 0.06), (xb, ya + fw, z), 1)
        _box(g, (xa, yb - fw, z - 0.06), (xb, yb, z), 1)
        _box(g, (xa, ya, z - 0.06), (xa + fw, yb, z), 1)
        _box(g, (xb - fw, ya, z - 0.06), (xb, yb, z), 1)
        k = max(1, int((yb - ya) / 0.9))
        for i in range(1, k + 1):
            yy = ya + (yb - ya) * i / (k + 1)
            _box(g, (xa, yy - 0.015, z - 0.05), (xb, yy + 0.015, z), 1)
        _box(g, (-0.015, ya, z - 0.05), (0.015, yb, z), 1)
        _box(g, (xa, ya, z - 0.035), (xb, yb, z - 0.027), 2)
    ob = S.new_obj(scene, root.name + '.skylights', g.to_mesh('skylights'), root, 'skylights')
    ob.hide_select = True
    for mm in (pbr_material('ceil', st['ceil']), flat_material('frame_steel', (0.02, 0.02, 0.02), 0.35, 0.3), glass_material()):
        ob.data.materials.append(mm)
    c = S.new_obj(scene, root.name + '.skycut', gc.to_mesh('skycut'), root, 'skycut')
    for col in list(c.users_collection):
        col.objects.unlink(c)
    cut.objects.link(c)
    c.display_type = 'BOUNDS'
    c.hide_render = True
    c.hide_select = True


def _cove(scene, root, box, cut):
    """内置无影墙（cyc）：后墙整面刷白，墙脚是一道圆弧过渡到刷白的地面，看不到墙角线。"""
    x0, x1, y0, y1, h = box
    r = max(0.6, min(1.2, (x1 - x0) * 0.09))
    floor_d = min(3.5, (y1 - y0) * 0.35)
    g = S.Geo()
    n = 12
    rows = []
    for i in range(n + 1):
        t = math.pi / 2 * i / n
        rows.append((y1 - r + r * math.sin(t), r - r * math.cos(t)))
    pts = [(y1 - r - floor_d, 0.002)] + [(y, max(z, 0.002)) for y, z in rows] + [(y1 - 0.004, h - 0.002)]
    pts[-2] = (y1 - 0.004, pts[-2][1])
    for (ya, za), (yb, zb) in zip(pts, pts[1:]):
        o = len(g.v)
        g.v += [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]
        g.f.append((o, o + 1, o + 2, o + 3))
        g.m.append(0)
    ob = S.new_obj(scene, root.name + '.cove', g.to_mesh('cove'), root, 'cove')
    ob.hide_select = True
    ob.data.materials.append(cyc_material())
    md = ob.modifiers.new('Windows', 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.operand_type = 'COLLECTION'
    md.collection = cut
    md.solver = 'EXACT'
    sm = ob.modifiers.new('Smooth', 'WEIGHTED_NORMAL')
    sm.keep_sharp = False


def cyc_material():
    """无影墙的白漆：哑光、略带一点辊涂的细颗粒。"""
    m = bpy.data.materials.get('PS room cyc')
    if m:
        return m
    m = bpy.data.materials.new('PS room cyc')
    nt = S._nodes(m)
    N, L = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial')
    b = S._bsdf(nt, (0.86, 0.86, 0.85), 0.75)
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 400.0
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.04
    L.new(nz.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs[0], b.inputs['Normal'])
    L.new(b.outputs[0], out.inputs[0])
    m.use_backface_culling = True
    m.diffuse_color = (0.93, 0.93, 0.92, 1)
    return m


def sheer_material():
    """纱帘：亚麻白，一部分直接透过去、一部分漫透射（把直射日光变柔），屋里一侧有一点布面漫反射。"""
    m = bpy.data.materials.get('PS room sheer')
    if m:
        return m
    m = bpy.data.materials.new('PS room sheer')
    nt = S._nodes(m)
    N, L = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial')
    col = (0.93, 0.9, 0.84, 1)
    tl = N.new('ShaderNodeBsdfTranslucent')
    tl.inputs['Color'].default_value = col
    df = N.new('ShaderNodeBsdfDiffuse')
    df.inputs['Color'].default_value = col
    tr = N.new('ShaderNodeBsdfTransparent')
    m1 = N.new('ShaderNodeMixShader')
    m1.inputs[0].default_value = 0.35
    L.new(tl.outputs[0], m1.inputs[1])
    L.new(df.outputs[0], m1.inputs[2])
    m2 = N.new('ShaderNodeMixShader')
    m2.inputs[0].default_value = 0.6
    L.new(tr.outputs[0], m2.inputs[1])
    L.new(m1.outputs[0], m2.inputs[2])
    L.new(m2.outputs[0], out.inputs[0])
    m.diffuse_color = (0.93, 0.9, 0.84, 0.55)
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    return m


def clear_room(scene):
    S.clear(scene, ('ROOM',))


# ───────────── 护墙板线条（巴黎奥斯曼公寓那种） ─────────────
# 截面 (离墙, 高度)：从墙脚贴墙处往外、往上、再回到墙面，逆时针，面朝屋里
P_BASE = [(0, 0), (0.02, 0), (0.02, 0.15), (0.016, 0.16), (0.016, 0.175), (0.01, 0.19), (0.006, 0.2), (0, 0.2)]
P_RAIL = [(0, -0.03), (0.008, -0.026), (0.014, -0.016), (0.022, -0.008), (0.024, 0.0), (0.02, 0.008), (0.012, 0.014),
          (0.012, 0.022), (0, 0.028)]
P_CORN = [(0, -0.24), (0.012, -0.235), (0.014, -0.215), (0.03, -0.2), (0.032, -0.185), (0.05, -0.17), (0.075, -0.14),
          (0.1, -0.1), (0.12, -0.075), (0.135, -0.06), (0.15, -0.055), (0.15, -0.03), (0.17, -0.025), (0.17, 0.0), (0, 0.0)]
# 画框线条截面 (从外沿往里缩, 离墙)
P_FRAME = [(0, 0), (0.004, 0.008), (0.01, 0.014), (0.018, 0.016), (0.026, 0.012), (0.032, 0.006), (0.038, 0.004), (0.044, 0)]


def _run(g, prof, xa, xb, z0, mat=0):
    """直线线条：截面沿墙从 xa 拉到 xb（墙面本地坐标：x 沿墙，y 离墙朝屋里，z 上）。"""
    A = g.add_ring([(xa, d, z0 + z) for d, z in prof])
    B = g.add_ring([(xb, d, z0 + z) for d, z in prof])
    for i in range(len(prof) - 1):
        g.f.append((A[i], A[i + 1], B[i + 1], B[i]))
        g.m.append(mat)


def _frame(g, x0, z0, x1, z1, mat=0):
    """一圈 45° 斜接的画框线条（护墙板的方框）。"""
    rings = []
    for cx, cz, sx, sz in ((x0, z0, 1, 1), (x1, z0, -1, 1), (x1, z1, -1, -1), (x0, z1, 1, -1)):
        rings.append(g.add_ring([(cx + sx * u, d, cz + sz * u) for u, d in P_FRAME]))
    for k in range(4):
        a, b = rings[k], rings[(k + 1) % 4]
        for i in range(len(P_FRAME) - 1):
            g.f.append((a[i], a[i + 1], b[i + 1], b[i]))
            g.m.append(mat)


def refresh_mouldings(scene):
    """按当前房间和窗户重建护墙板线条：踢脚线、腰线、顶角线、每面墙一排上下两层的方框。窗户占到的方框自动让开。"""
    rooms = S.roots(scene, 'ROOM')
    if not rooms:
        return
    root = rooms[0]
    old = S.part(root, 'mouldings')
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    s = scene.ps
    if not s.room_mouldings:
        return
    st = ROOM_STYLES[s.room_style]
    w, d, h, front, back = room_dims(scene)
    wins = {}
    for wnd in S.roots(scene, 'WINDOW'):
        p = wnd.ps
        wins.setdefault(p.wall, []).append((p.along - p.win_w / 2 - 0.08, p.along + p.win_w / 2 + 0.08, p.sill - 0.08, p.sill + p.win_h + 0.08))
    g_all = S.Geo()
    rail = 0.95
    for key in WALLS:
        if key == 'N' and s.room_cove:
            continue                                   # 无影墙那面不要线条
        o, ax, n, L = _wall_frame(scene, key)
        g = S.Geo()
        xa, xb = -L / 2, L / 2
        _run(g, P_BASE, xa, xb, 0.0)
        _run(g, P_RAIL, xa, xb, rail)
        if s.room_ceiling:
            _run(g, P_CORN, xa, xb, h)
        # 方框：宽约 1.3 米一格，上层到顶角线下 0.35 米，下层在踢脚线和腰线之间
        nb = max(1, round(L / 1.4))
        gap = 0.16
        pw = (L - gap * (nb + 1)) / nb
        top = h - (0.24 if s.room_ceiling else 0) - 0.35
        for i in range(nb):
            x0 = xa + gap + i * (pw + gap)
            x1 = x0 + pw
            for z0, z1 in ((rail + 0.16, top), (0.2 + 0.14, rail - 0.03 - 0.14)):
                if z1 - z0 < 0.3:
                    continue
                if any(x0 < b_ and x1 > a_ and z0 < t_ and z1 > s_ for a_, b_, s_, t_ in wins.get(key, ())):
                    continue
                _frame(g, x0, z0, x1, z1)
        M = Matrix((ax, n, Vector((0, 0, 1)))).transposed().to_4x4()
        M.translation = o
        g.transform(M)
        off = len(g_all.v)
        g_all.v += g.v
        g_all.f += [tuple(i + off for i in f) for f in g.f]
        g_all.m += g.m
    ob = S.new_obj(scene, root.name + '.mouldings', g_all.to_mesh('mouldings'), root, 'mouldings')
    ob.hide_select = True
    ob.data.materials.append(pbr_material('wall', st['wall']))
    md = ob.modifiers.new('Windows', 'BOOLEAN')         # 腰线、踢脚线碰到落地窗的地方挖掉
    md.operation = 'DIFFERENCE'
    md.operand_type = 'COLLECTION'
    md.collection = cutters_collection(scene)
    md.solver = 'EXACT'


# ───────────── 窗户 ─────────────
def _wall_frame(scene, wall, box=None):
    """墙内侧面的坐标系：原点 = 墙内面中线着地点，x = 沿墙（从屋里看向右），z = 上，n = 朝屋里的法线。"""
    x0, x1, y0, y1 = box or room_box(scene)
    w, d = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if wall == 'N':
        return Vector((cx, y1, 0)), Vector((-1, 0, 0)), Vector((0, -1, 0)), w
    if wall == 'S':
        return Vector((cx, y0, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), w
    if wall == 'E':
        return Vector((x1, cy, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0)), d
    return Vector((x0, cy, 0)), Vector((0, -1, 0)), Vector((1, 0, 0)), d


def _prism(g, pts, ya, yb, mat=0):
    """把墙面坐标（x 沿墙、z 向上，逆时针）的多边形沿 y（朝屋里）从 ya 挤到 yb。"""
    a = g.add_ring([(x, ya, z) for x, z in pts])
    b = g.add_ring([(x, yb, z) for x, z in pts])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        g.f.append((a[i], b[i], b[j], a[j]))
        g.m.append(mat)
    g.f.append(tuple(a))
    g.m.append(mat)
    g.f.append(tuple(reversed(b)))
    g.m.append(mat)


def window_outline(p, inset=0.0, n=28):
    """窗洞轮廓（逆时针），inset = 往里缩多少。拱窗 = 下面矩形 + 上面半圆。"""
    W, H = p.win_w, p.win_h
    if p.win_shape != 'ARCH':
        return [(-W / 2 + inset, inset), (W / 2 - inset, inset), (W / 2 - inset, H - inset), (-W / 2 + inset, H - inset)]
    R = W / 2
    spring = H - R
    r = R - inset
    pts = [(-r, inset), (r, inset)]
    for i in range(n + 1):
        t = math.pi * i / n
        pts.append((r * math.cos(t), spring + r * math.sin(t)))
    return pts


def window_geo(p, st, room_h):
    """窗户网格，本地坐标：x 沿墙、z 向上（窗洞下沿为 0）、y 朝屋里。
    槽 0 窗框，1 玻璃，2 窗台，3 窗套（墙厚），4 纱帘。
    STEEL = 细黑钢格子窗（Crittall 那种），ARCH = 拱窗（竖棂一直通进半圆里）。"""
    g = S.Geo()
    W, H = p.win_w, p.win_h
    steel = st.get('win') in ('STEEL', 'ARCH')
    fw = 0.045 if steel else 0.06
    mw = 0.022 if steel else 0.036
    dep = 0.07 if steel else 0.08
    arch = p.win_shape == 'ARCH'
    R = W / 2
    spring = H - R if arch else H
    cols, rows = max(1, p.win_cols), max(1, p.win_rows)
    # 外框
    g.box((0, 0, fw / 2), (W, dep, fw))
    for x in (-W / 2 + fw / 2, W / 2 - fw / 2):
        g.box((x, 0, spring / 2), (fw, dep, spring))
    if arch:
        n = 28
        for i in range(n):
            t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
            pts = [(R * math.cos(t0), spring + R * math.sin(t0)), (R * math.cos(t1), spring + R * math.sin(t1)),
                   ((R - fw) * math.cos(t1), spring + (R - fw) * math.sin(t1)), ((R - fw) * math.cos(t0), spring + (R - fw) * math.sin(t0))]
            _prism(g, pts, -dep / 2, dep / 2)
        g.box((0, 0, spring), (W, dep * 0.85, mw))                 # 起拱线上的横档
    else:
        g.box((0, 0, H - fw / 2), (W, dep, fw))
    # 竖棂、横档
    for i in range(1, cols):
        x = -W / 2 + W * i / cols
        top = spring + math.sqrt(max(0.0, (R - fw) ** 2 - x * x)) if arch else H - fw
        g.box((x, 0, (fw + top) / 2), (mw, dep * 0.8, top - fw))
    for j in range(1, rows):
        g.box((0, 0, spring * j / rows), (W, dep * 0.8, mw))
    if arch and cols >= 2:                                          # 半圆里再加一圈小弧，像巴黎老窗的扇形顶
        r2 = (R - fw) * 0.5
        n = 16
        for i in range(n):
            t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
            pts = [((r2 + mw / 2) * math.cos(t0), spring + (r2 + mw / 2) * math.sin(t0)),
                   ((r2 + mw / 2) * math.cos(t1), spring + (r2 + mw / 2) * math.sin(t1)),
                   ((r2 - mw / 2) * math.cos(t1), spring + (r2 - mw / 2) * math.sin(t1)),
                   ((r2 - mw / 2) * math.cos(t0), spring + (r2 - mw / 2) * math.sin(t0))]
            _prism(g, pts, -dep * 0.4, dep * 0.4)
    # 玻璃
    _prism(g, window_outline(p, fw * 0.5), -0.004, 0.004, 1)
    # 窗台（屋里一侧）
    g.box((0, T_WALL / 2 + 0.05, -0.02), (W + 0.12, T_WALL + 0.1, 0.04), mat=2)
    # 窗套：洞口一圈露出的墙厚（墙本身是单面）
    k = 0.012
    out = window_outline(p)
    for i in range(len(out)):
        (x0, z0), (x1, z1) = out[i], out[(i + 1) % len(out)]
        ex, ez = x1 - x0, z1 - z0
        ln = math.hypot(ex, ez) or 1.0
        nx, nz = ez / ln * k, -ex / ln * k
        _prism(g, [(x0, z0), (x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1, z1)], -T_WALL, 0.0, 3)
    # 纱帘：窗前一整幅打褶的亚麻纱，挂在窗洞上方的细杆上，垂到地
    if p.win_curtain:
        top = min(H + 0.25, room_h - p.sill - 0.08)
        bot = -p.sill + 0.015
        yc = T_WALL + 0.16
        xa, xb = -W / 2 - 0.35, W / 2 + 0.35
        n = max(8, int((xb - xa) / 0.035))
        prev = None
        for i in range(n + 1):
            x = xa + (xb - xa) * i / n
            ph = 2 * math.pi * (x - xa) / 0.14
            col = g.add_ring([(x, yc + a * math.sin(ph + s), z) for z, a, s in
                              ((top, 0.028, 0.0), ((top + bot) / 2, 0.036, 0.2), (bot, 0.045, 0.4))])
            if prev:
                for r in range(2):
                    g.f.append((prev[r], col[r], col[r + 1], prev[r + 1]))
                    g.m.append(4)
            prev = col
        g.cyl((xa - 0.1, yc, top + 0.03), (xb + 0.1, yc, top + 0.03), 0.012, n=10, mat=0)
    return g


def free_along(scene, wall, width, exclude=None, prefer=0.0, gap=0.3):
    """这面墙上离 prefer 最近、不和别的窗户重叠的位置（窗中心离墙中线的距离）。找不到就返回 prefer。"""
    length = _wall_frame(scene, wall)[3]
    lim = (length - width) / 2 - 0.1
    others = [(w.ps.along, w.ps.win_w) for w in S.roots(scene, 'WINDOW') if w.ps.wall == wall and w != exclude]
    best = None
    k = 0
    while k <= int(2 * lim / 0.05) + 1:
        for sgn in ((1,) if k == 0 else (1, -1)):
            a = prefer + sgn * k * 0.05
            if abs(a) > lim:
                continue
            if all(abs(a - oa) >= (width + ow) / 2 + gap for oa, ow in others):
                return a
        k += 1
    return prefer if best is None else best


def refresh_window(root, scene, geometry=True, mouldings=True):
    p = root.ps
    if root.get('ps_wall_prev') != p.wall:
        # 刚加的窗户或换了墙：自动挪到这面墙上空着的地方，不和已有的窗户叠在一起
        with S.Lock():
            p.along = free_along(scene, p.wall, p.win_w, exclude=root, prefer=p.along)
        root['ps_wall_prev'] = p.wall
    o, ax, n, length = _wall_frame(scene, p.wall)
    _, _, h, _, _ = room_dims(scene)
    with S.Lock():
        p.win_w = max(0.3, min(length - 0.3, p.win_w))
        p.win_h = max(0.3, min(h - 0.2, p.win_h))
        if p.win_shape == 'ARCH':                       # 拱窗至少要有半圆那么高
            p.win_w = min(p.win_w, 2 * (h - 0.35))
            p.win_h = max(p.win_h, p.win_w / 2 + 0.15)
        p.sill = max(0.0, min(h - p.win_h - 0.05, p.sill))
        lim = (length - p.win_w) / 2 - 0.1
        p.along = max(-lim, min(lim, p.along))
    up = Vector((0, 0, 1))
    M = Matrix((ax, n, up)).transposed().to_4x4()
    M.translation = o + ax * p.along + up * p.sill
    root.matrix_world = M
    st = ROOM_STYLES[scene.ps.room_style]
    if geometry:
        S.set_mesh(root, window_geo(p, st, h), [flat_material('frame_' + scene.ps.room_style, st['frame'], 0.35, 0.3),
                                                glass_material(), flat_material('sill', st['skirt'], 0.4),
                                                pbr_material('wall', st['wall']), sheer_material()])
    cutter = S.part(root, 'cutter')
    if cutter is None:
        cutter = S.new_obj(scene, root.name + '.cutter', bpy.data.meshes.new('cut'), root, 'cutter')
        for c in list(cutter.users_collection):
            c.objects.unlink(cutter)
        cutters_collection(scene).objects.link(cutter)
        cutter.display_type = 'BOUNDS'
        cutter.hide_render = True
        cutter.hide_select = True
    g = S.Geo()
    _prism(g, window_outline(p), -0.6, 0.6)
    S.set_mesh(cutter, g, [])
    # 光门（light portal）：告诉 Cycles 天光只从这扇窗进来，室内日光的噪点少一个数量级
    portal = S.part(root, 'portal')
    if portal is None:
        lt = bpy.data.lights.new(root.name + '.portal', 'AREA')
        portal = S.new_obj(scene, root.name + '.portal', lt, root, 'portal')
        portal.hide_select = True
        portal.rotation_euler = (math.pi / 2, 0, 0)       # 面光源朝本地 −Z 发光 → 朝屋里
        try:
            lt.cycles.is_portal = True
        except Exception:
            pass
        try:
            lt.is_portal = True
        except Exception:
            pass
    lt = portal.data
    lt.shape = 'RECTANGLE'
    lt.size, lt.size_y = p.win_w, p.win_h
    portal.location = (0, -0.02, p.win_h / 2)
    if geometry and mouldings and scene.ps.room_mouldings:
        refresh_mouldings(scene)


def add_window(scene, wall='E', along=0.0, sill=0.9, w=1.6, h=1.8, cols=2, rows=3, shape=None, curtain=None):
    """窗型、纱帘、分格默认跟房间风格走：拱窗更高更窄，钢格窗格子更密。"""
    st = ROOM_STYLES[scene.ps.room_style]
    if shape is None:
        shape = 'ARCH' if st.get('win') == 'ARCH' else 'RECT'
        if shape == 'ARCH' and (w, h, cols, rows) == (1.6, 1.8, 2, 3):
            hh = room_dims(scene)[2]
            sill, w, h, cols, rows = 0.45, 1.5, min(3.2, hh - 0.9), 3, 4
        elif st.get('win') == 'FRENCH' and (w, h, cols, rows) == (1.6, 1.8, 2, 3):
            hh = room_dims(scene)[2]                    # 奥斯曼式落地窗：窄高、两扇、每扇四格
            sill, w, h, cols, rows = 0.1, 1.4, min(3.4, hh - 1.1), 2, 4
        elif st.get('win') == 'STEEL' and (w, h, cols, rows) == (1.6, 1.8, 2, 3):
            hh = room_dims(scene)[2]
            sill, w, h, cols, rows = 0.6, 2.4, min(3.0, hh - 1.0), 4, 5
    if curtain is None:
        curtain = bool(st.get('curtain'))
    with S.Lock():
        root = S.new_obj(scene, T('Window'), bpy.data.meshes.new('win'))
        p = root.ps
        p.kind = 'WINDOW'
        p.wall, p.along, p.sill, p.win_w, p.win_h, p.win_cols, p.win_rows = wall, along, sill, w, h, cols, rows
        p.win_shape, p.win_curtain = shape, curtain
        root.lock_location = (True, True, True)
        root.lock_rotation = (True, True, True)
        root.lock_scale = (True, True, True)
    refresh_window(root, scene)
    return root


def window_handles(root, scene):
    """手柄用：窗户的中心、沿墙方向、朝屋里方向（世界坐标）。"""
    o, ax, n, _ = _wall_frame(scene, root.ps.wall)
    p = root.ps
    base = o + ax * p.along + Vector((0, 0, p.sill))
    return base, ax, n
