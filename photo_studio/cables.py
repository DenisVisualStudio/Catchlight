import math
# 自动走线（2026-12-06 用户：把声卡从增高架下面挪到上面，线不跟着走；希望放好后自动重新走线、走得合理）
#   · 接口 = 设备里的空物体，带 ["ps_port"] = True，本地 +Z = 线从设备里出来的方向；接口跟着设备一起动，插头挂在接口上
#   · 线 = 曲线物体，带 ["ps_cable"] = True、["ps_a"] / ["ps_b"] = 两头接口的名字（"FLOOR" = 垂到地上，比如电源线）、["ps_r"] 线半径
#   · 设备动了 → 连着它的线重新算路线：
#       接口 → 顺着出线方向出来一小段 → 落到下面的台面 → 往“后”（相机看过去的方向）贴着台面走到台面后沿 →
#       从后沿垂下去落到下一层（增高架 → 书桌 → 地面）→ 两头到了同一层就沿着后面并排走过去 → 另一头反过来上到接口
#     控制点用 4 阶 NURBS，转角自然是顺滑的大弯
#   · adopt()：把已有的普通曲线线材收编（两端自动找到所属设备、建接口、插头挂上去）
import bpy
from mathutils import Matrix, Vector

FLOOR = 'FLOOR'


def _skip_names(sc):
    """射线要跳过的：所有线、插头。"""
    return {o.name for o in sc.objects if o.get('ps_cable') or o.get('ps_plug')}


def _set_root(ob):
    from .placement import set_root
    return set_root(ob)


def _own(ob):
    r = _set_root(ob) or ob
    return {o.name for o in [r] + list(r.children_recursive)}


def _down(sc, dg, skip, p, z_from, below=None):
    from .placement import _down_hits
    return _down_hits(sc, dg, skip, p.x, p.y, z_from, below=below)


def back_dir(sc):
    """“后面” = 相机看过去的水平方向（线藏在设备后面、台面后沿）；没相机就用 +Y。"""
    cam = sc.camera
    if cam is not None:
        f = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
        f.z = 0
        if f.length > 1e-3:
            f.normalize()
            # 对齐到最近的轴：房间、桌子都是方的，线沿着桌沿走才规矩
            return Vector((round(f.x), 0, 0)) if abs(f.x) > abs(f.y) else Vector((0, 1 if f.y > 0 else -1, 0))
    return Vector((0, 1, 0))


def _edge(sc, dg, skip, S, z, back, rc):
    """从台面上的点 S 沿 back 走到台面后沿；返回 (后沿点, 下面一层的高度或 None)"""
    q = S.copy()
    step = 0.005
    for _ in range(600):
        n = q + back * step
        h = _down(sc, dg, skip, n, z + 0.03)
        if h is None or h < z - 0.008:
            low = _down(sc, dg, skip, q + back * 0.03, z - 0.003, below=z - 0.008)
            return q, low
        q = n
    return q, None


def _hray(sc, dg, skip, o, d, dist):
    """水平射线：路上有没有挡着的东西（跳过线、插头）；返回距离或 None"""
    o = o.copy(); gone = 0.0
    for _ in range(24):
        hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, o, d, distance=max(dist - gone, 1e-4))
        if not hit:
            return None
        src = getattr(ob, 'original', ob)
        step = (loc - o).length
        if src.name in skip or src.get('ps_part') == 'cutter':
            gone += step + 1e-4; o = loc + d * 1e-4
            continue
        return gone + step
    return None


def _lane(sc, dg, skip, S, z, back, rc):
    """往后到台面后沿的路上被挡住（比如增高架的腿）→ 横着挪到最近的空档；返回要加的点"""
    perp = Vector((-back.y, back.x, 0))
    lift = Vector((0, 0, rc + 0.002))
    for k in range(0, 31):
        for sgn in ((1,) if k == 0 else (1, -1)):
            o = sgn * k * 0.02
            P = S + perp * o
            if k and _hray(sc, dg, skip, S + lift, perp * sgn, abs(o) + 0.01) is not None:
                continue                      # 横挪的路上也被挡
            E, _ = _edge(sc, dg, skip, P, z, back, rc)
            L = (E - P).dot(back)
            if L < 0.01 or _hray(sc, dg, skip, P + lift, back, L) is None:
                return [P] if k else []
    return []


def _descend(sc, dg, skip, S, z, back, rc):
    """从台面后沿垂到下一层；返回 (控制点, 新的着地点, 新高度)"""
    E, low = _edge(sc, dg, skip, S, z, back, rc)
    z2 = low if low is not None else 0.0
    E = Vector((E.x, E.y, z + rc))
    hang = E + back * 0.012 + Vector((0, 0, -0.03))
    L = E + back * 0.02
    L.z = z2 + rc
    mid = E + back * 0.016
    mid.z = z2 + min(0.04, (z - z2) * 0.3) + rc
    return [E, hang, mid, L], L, z2


def _side(sc, dg, port, back, rc, skip_all):
    """接口出来一段，落到下面的台面；返回 (点列, 着地点, 台面高度)"""
    M = port.matrix_world
    P0 = M.translation.copy()
    d = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    dh = Vector((d.x, d.y, 0))
    dh = dh.normalized() if dh.length > 0.2 else back
    P1 = P0 + d * 0.018
    skip = skip_all | _own(port)
    P2 = P0 + dh * 0.05
    z = _down(sc, dg, skip, P2, P0.z + 0.004)
    if z is None:
        z = 0.0
    S = Vector((P2.x, P2.y, z + rc))
    mid = P1.lerp(S, 0.5)
    mid.z = max(S.z, P1.z - 0.6 * (P1.z - S.z))
    return [P0, P1, mid, S], S, z


def _wiggle(pts, seed):
    """线不要直得像尺子：长的平段中间加一点点横向起伏（确定性，同一根线每次一样）"""
    out = [pts[0]]
    k = (sum(map(ord, seed)) % 7) + 1
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        L = (q - p).length
        if L > 0.22 and abs(q.z - p.z) < 0.01:
            d = (q - p).normalized()
            side = Vector((-d.y, d.x, 0))
            n = int(L / 0.25)
            for j in range(1, n + 1):
                t = j / (n + 1)
                amp = min(0.018, L * 0.025) * (1 if (i + j + k) % 2 else -1) * (0.6 + 0.4 * ((j * k) % 3) / 2)
                out.append(p.lerp(q, t) + side * amp)
        out.append(q)
    return out


def _to_socket(sc, dg, skip, A, SA, za, sock, back, rc):
    """走到桌子底下的插线板：一层层往下，直到下面那层就是插线板所在的桌面 → 绕过桌面后沿 → 自然垂一个弧 → 从下面插进插座"""
    hz = sock.matrix_world.translation.z
    pts = list(A); S, z = SA, za
    for _ in range(6):
        E, low = _edge(sc, dg, skip, S, z, back, rc)
        if low is not None and low > hz + 0.005:
            seg, S, z = _descend(sc, dg, skip, S, z, back, rc); pts += seg
            continue
        break
    E, _ = _edge(sc, dg, skip, S, z, back, rc)
    E = Vector((E.x, E.y, z + rc))
    Q = sock.matrix_world.translation.copy()
    d = (sock.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    Qa = Q + d * 0.035
    over = E + back * 0.012 + Vector((0, 0, -0.015))
    down = E + back * 0.014 + Vector((0, 0, -0.07))
    low_z = min(down.z, Qa.z) - 0.02          # 只垂一点点：桌下看得到的线要整齐
    sag = down.lerp(Qa, 0.5); sag.z = low_z
    pts += [E, over, down, sag, Qa, Q]
    return pts


def _to_wall(sc, a, outlet, back, rc, name):
    """插线板 → 墙上插座：垂到地上，沿地面松松地走过去，再贴墙上到插座"""
    M = a.matrix_world
    P0 = M.translation.copy(); d = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    P1 = P0 + d * 0.03
    drop = P1 + d * 0.06 + Vector((0, 0, -0.18))
    F0 = Vector((drop.x + d.x * 0.12, drop.y + d.y * 0.12, rc))
    F0m = Vector((drop.x + d.x * 0.05, drop.y + d.y * 0.05, rc + 0.03))
    O = outlet.matrix_world.translation.copy()
    n = (outlet.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    Fo = O + n * 0.07; Fo.z = rc
    up0 = O + n * 0.05; up0.z = rc + 0.03
    pts = [P0, P1, drop, F0m, F0] + _wiggle([F0, Fo], name)[1:-1] + [Fo, up0, O + n * 0.03, O]
    return pts


def _to_floor_outlet(sc, a, outlet, back, rc, name):
    """插线板 → 地插（2026-12-07 用户：插座不一定在墙上，地上放一个地插，藏在右后方主机位看不到的地方；插头要真的插进去）：
    从插线板端头出线 → 垂到地上靠墙那条线 → 沿地面走到地插 → 竖着进插头尾部"""
    M = a.matrix_world
    P0 = M.translation.copy(); d = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    O = outlet.matrix_world.translation.copy()           # 插头尾部（线从这里竖直出来）
    yw = O.y                                             # 地插靠墙，沿这条线走
    P1 = P0 + d * 0.03
    s = 1.0 if O.x > P0.x else -1.0
    # 先贴着桌面底下（线卡固定）横着走到离地插 20 cm 的地方再垂下去：垂下来的那段藏在远处，不在桌子中间晃
    xr = O.x - s * 0.20
    run = []
    if (xr - P1.x) * s > 0.08:
        run = [Vector((P1.x + s * 0.05, P1.y, P1.z + 0.004)), Vector((xr, P1.y, P1.z + 0.004))]
    H = run[-1] if run else P1
    # 从桌下垂下来，一条顺滑的弧落到墙脚（不在地上兜圈）→ 沿墙脚到盒边 → 翻过 22 mm 盒沿 → 从侧面进插头尾部
    Q1 = Vector((H.x + s * 0.04, H.y + (yw - H.y) * 0.25, H.z - 0.18))
    Fo = Vector((O.x - s * 0.10, yw, rc))
    Q2 = Vector((Fo.x - s * 0.06, H.y + (yw - H.y) * 0.85, rc + 0.06))
    if (Fo.x - Q1.x) * s > 0.35:          # 离得远：中间沿墙脚走一段
        mid = _wiggle([Vector((Q1.x + s * 0.12, yw, rc)), Vector((Fo.x - s * 0.12, yw, rc))], name)
        Q2 = None
    else:
        mid = []
    over = Vector((O.x - s * 0.066, yw, 0.030))
    side = Vector((O.x - s * 0.030, O.y, O.z + 0.004))
    pts = [P0, P1] + run + [Q1] + mid + ([Q2] if Q2 else []) + [Fo, over, side, O]
    out = [pts[0]]
    for p in pts[1:]:
        if (p - out[-1]).length > 0.004:
            out.append(p)
    out[-1] = O
    return out


def floor_outlet(col, O, back, name='地插'):
    """明装翻盖式地插盒（120 × 120 × 22 mm 拉丝不锈钢，放在地面上；地面不开洞），盖子翻开竖着，里面插着一个白色插头。
    返回（根，接口）：接口在插头尾部，+Z 朝上。"""
    old = bpy.data.objects.get(name)
    if old:
        for o in [old] + list(old.children_recursive):
            bpy.data.objects.remove(o, do_unlink=True)
    steel = bpy.data.materials.get('地插_拉丝不锈钢') or bpy.data.materials.new('地插_拉丝不锈钢')
    steel.use_nodes = True
    b = steel.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.62, 0.62, 0.60, 1); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.28
    try:
        b.inputs['Anisotropic'].default_value = 0.6
    except Exception:
        pass
    root = bpy.data.objects.new(name, None); col.objects.link(root); root['整套'] = True
    root.empty_display_size = 0.03
    yaw = math.atan2(-back.x, back.y)                      # 盖子铰链在靠墙那边
    root.matrix_world = Matrix.Translation((O.x, O.y, 0.0)) @ Matrix.Rotation(yaw, 4, 'Z')
    def part(nm, me, m, M):
        o = bpy.data.objects.new(nm, me); col.objects.link(o); o.parent = root; o.matrix_basis = M
        o.data.materials.append(m); return o
    # 盒体：四面围框（中间是开口），高 22 mm
    for i, (sx, sy, x, y) in enumerate(((0.12, 0.016, 0, 0.052), (0.12, 0.016, 0, -0.052), (0.016, 0.088, 0.052, 0), (0.016, 0.088, -0.052, 0))):
        part('地插_面板边框', _boxmesh('地插边框', sx, sy, 0.022, 0.0015), steel, Matrix.Translation((x, y, 0.011)))
    # 开口里：深灰内腔底 + 白色插座面
    part('地插_内腔', _boxmesh('地插内腔', 0.088, 0.088, 0.003, 0.0005), _plastic('地插_内腔深灰', (0.06, 0.06, 0.06), 0.6), Matrix.Translation((0, 0, 0.0015)))
    part('地插_插座面', _boxmesh('地插插座面', 0.07, 0.07, 0.004, 0.002), _plastic('地插_插座白', (0.85, 0.85, 0.83), 0.35), Matrix.Translation((0, 0, 0.005)))
    # 盖子：铰链在靠墙边，翻开 100°（竖着略往后仰），盖面嵌一块和地面同色的面板
    hinge = Matrix.Translation((0, 0.044, 0.022)) @ Matrix.Rotation(math.radians(-100), 4, 'X')
    part('地插_盖子', _boxmesh('地插盖', 0.086, 0.086, 0.006, 0.0015), steel, hinge @ Matrix.Translation((0, -0.043, 0.003)))
    # 插头：插在插座面上，线从尾部竖着出来
    plug = part('地插_插头', _boxmesh('地插插头', 0.036, 0.042, 0.037, 0.005), _plastic('插头_白', (0.82, 0.82, 0.8)), Matrix.Translation((0, -0.01, 0.0255)))
    plug['ps_plug'] = True
    tail = part('地插_插头尾套', _boxmesh('插头尾套', 0.012, 0.014, 0.012, 0.004), _plastic('插头_白', (0.82, 0.82, 0.8)), Matrix.Translation((0, -0.01, 0.047)))
    port = bpy.data.objects.new(name + '_插头尾部', None); port.empty_display_size = 0.01
    col.objects.link(port); port.parent = root
    port.matrix_basis = Matrix.Translation((0, -0.01, 0.047))
    port['ps_port'] = True; port['ps_floor_outlet'] = True
    return root, port


def route(sc, cab):
    ports = [bpy.data.objects.get(cab.get('ps_a', '')), cab.get('ps_b', '')]
    a = ports[0]
    b = bpy.data.objects.get(ports[1]) if ports[1] != FLOOR else FLOOR
    if a is None or b is None:
        return False
    rc = float(cab.get('ps_r', 0.003))
    back = back_dir(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    skip = _skip_names(sc)
    if b != FLOOR and b.get('ps_floor_outlet'):
        _write(cab, _to_floor_outlet(sc, a, b, back, rc, cab.name)); return True
    if b != FLOOR and b.get('ps_outlet'):
        _write(cab, _wiggle(_to_wall(sc, a, b, back, rc, cab.name), cab.name)); return True
    A, SA, za = _side(sc, dg, a, back, rc, skip)
    la = _lane(sc, dg, skip, SA, za, back, rc)
    if la:
        A += la; SA = la[-1]
    if b != FLOOR and b.get('ps_socket'):
        pts = _to_socket(sc, dg, skip, A, SA, za, b, back, rc)
    elif b != FLOOR and b.get('ps_outlet'):
        pts = _to_wall(sc, a, b, back, rc, cab.name)
    elif b == FLOOR:
        pts = list(A); S, z = SA, za
        for _ in range(6):
            if z <= 0.02:
                break
            seg, S, z = _descend(sc, dg, skip, S, z, back, rc)
            pts += seg
        pts.append(S + back * 0.25)
    else:
        B, SB, zb = _side(sc, dg, b, back, rc, skip)
        if abs(za - zb) > 0.01:              # 要换层的那头才需要找空档去后沿
            lb = _lane(sc, dg, skip, SB, zb, back, rc)
            if lb:
                B += lb; SB = lb[-1]
        else:
            A = A[:len(A) - len(la)] if la else A; SA = A[-1]
        a_pts, b_pts = list(A), list(B)
        for _ in range(6):                    # 高的那头先垂到同一层
            if za > zb + 0.01:
                seg, SA, za = _descend(sc, dg, skip, SA, za, back, rc); a_pts += seg
            elif zb > za + 0.01:
                seg, SB, zb = _descend(sc, dg, skip, SB, zb, back, rc); b_pts += seg
            else:
                break
        run = []
        if (SA - SB).length > 0.15:
            # 同一层：沿后面并排走（离后沿 1 cm 以内，不超出台面）
            t = max(SA.dot(back), SB.dot(back)) + 0.03
            ea, _ = _edge(sc, dg, skip, SA, za, back, rc)
            eb, _ = _edge(sc, dg, skip, SB, zb, back, rc)
            t = min(t, ea.dot(back) - 0.008, eb.dot(back) - 0.008)
            t = max(t, SA.dot(back), SB.dot(back))
            run = [SA + back * (t - SA.dot(back)), SB + back * (t - SB.dot(back))]
        pts = a_pts + run + b_pts[::-1]
    pts = _wiggle(pts, cab.name)
    # 去掉挤在一起的点
    out = [pts[0]]
    for p in pts[1:]:
        if (p - out[-1]).length > 0.004:
            out.append(p)
    if (out[-1] - pts[-1]).length > 1e-6:
        out[-1] = pts[-1]
    _write(cab, out)
    return True


def _write(cab, pts):
    cu = cab.data
    Mi = cab.matrix_world.inverted()
    while cu.splines:
        cu.splines.remove(cu.splines[0])
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*(Mi @ q), 1.0)
    sp.order_u = 4
    sp.use_endpoint_u = True
    sp.use_smooth = True


def cables_of(r):
    names = {o.name for o in [r] + list(r.children_recursive) if o.get('ps_port')}
    if not names:
        return []
    return [o for o in bpy.data.objects if o.get('ps_cable') and (o.get('ps_a') in names or o.get('ps_b') in names)]


def reroute_for(sc, r):
    n = 0
    for c in cables_of(r):
        try:
            n += bool(route(sc, c))
        except Exception as e:
            print('photo_studio: cable route', c.name, e)
    return n


# ───────── 收编已有的线 ─────────
def _owner_at(sc, p):
    """点 p 在哪一整套产品里（盒子放大 1.5 cm）；线、插头、房间不算"""
    from .placement import _parts, _box
    best = None
    for o in sc.objects:
        if not (o.get('整套') or o.get('ps_set')):
            continue
        parts = _parts(o)
        if not parts:
            continue
        lo, hi = _box(parts)
        e = 0.015
        if all(lo[i] - e <= p[i] <= hi[i] + e for i in range(3)):
            vol = (hi - lo).x * (hi - lo).y * (hi - lo).z
            if best is None or vol < best[0]:
                best = (vol, o)
    return best[1] if best else None


def make_port(sc, owner, P0, d, name):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.006
    (owner.users_collection[0] if owner.users_collection else sc.collection).objects.link(e)
    e['ps_port'] = True
    M = Matrix.Translation(P0) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    e.parent = owner
    e.matrix_world = M
    return e


def adopt(sc, cab, a_owner=None, b_owner=None, plugs=()):
    """普通曲线线材 → 自动走线。两端所属设备不给就按位置找；末端在 30 cm 以下又不在任何设备里 = 垂到地上。
    plugs：(插头物体, 'a'|'b') 挂到对应接口上。"""
    sp = cab.data.splines[0]
    Mw = cab.matrix_world
    pts = [Mw @ Vector(p.co[:3]) for p in sp.points] if sp.type == 'NURBS' or sp.type == 'POLY' else [Mw @ p.co for p in sp.bezier_points]
    names = []
    for end, P0, P1, own in (('a', pts[0], pts[1], a_owner), ('b', pts[-1], pts[-2], b_owner)):
        own = own or _owner_at(sc, P0)
        if own is None:
            if end == 'b' and P0.z < 0.3:
                names.append(FLOOR); continue
            return False
        port = make_port(sc, own, P0, P1 - P0, '%s_接口%s' % (cab.name, 'A' if end == 'a' else 'B'))
        names.append(port.name)
        for pl, e in plugs:
            if e == end and pl:
                mw = pl.matrix_world.copy(); pl.parent = port; pl.matrix_world = mw
                pl['ps_plug'] = True
    cab['ps_cable'] = True
    cab['ps_a'], cab['ps_b'] = names
    cab['ps_r'] = cab.data.bevel_depth or 0.003
    cab.hide_select = True
    return True


# ───────── 桌下插线板（2026-12-06 用户：桌上所有线都走到桌子后面同一个地方——藏在桌子下面的插线板；
#            地上只有一根线，从旁边引到墙上的插座；不要多根线拖在地上）─────────
def _plastic(name, rgb, rough=0.45):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return m


def _boxmesh(name, sx, sy, sz, bevel=0.002):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.transform(Matrix.Diagonal((sx, sy, sz, 1)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=0.6)
    return me


def install_strip(sc, desk, n=6, side=-1.0):
    """在书桌（整套）台面下、靠后沿装一个插线板（插孔朝下），墙上加一个插座，插线板 → 插座一根线。
    所有“垂到地上”的线改为插到插线板。返回插线板。"""
    from .placement import _box, _parts
    old = bpy.data.objects.get('桌下插线板')
    if old:
        for o in [old] + list(old.children_recursive):
            bpy.data.objects.remove(o, do_unlink=True)
    lo, hi = _box(_parts(desk))
    back = back_dir(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    skip = _skip_names(sc)
    cx = (lo.x + hi.x) / 2
    yb = hi.y if back.y > 0 else lo.y
    P = Vector((cx + side * 0.25, yb - back.y * 0.09, 0.05))
    hit = sc.ray_cast(dg, P, Vector((0, 0, 1)))
    under = hit[1].z if hit[0] else hi.z - 0.03
    col = desk.users_collection[0]
    W, D, H = 0.33, 0.055, 0.04
    strip = bpy.data.objects.new('桌下插线板', _boxmesh('插线板', W, D, H, 0.004)); col.objects.link(strip)
    strip['整套'] = True; strip['ps_hub'] = True
    strip.data.materials.append(_plastic('插线板_白色哑光', (0.78, 0.78, 0.76)))
    strip.matrix_world = Matrix.Translation((P.x, P.y, under - H / 2 - 0.001))
    socks = []
    for i in range(n):
        x = -W / 2 + 0.03 + i * (W - 0.06) / (n - 1)
        face = bpy.data.objects.new('插线板_插孔%d' % (i + 1), _boxmesh('插孔', 0.036, 0.036, 0.003, 0.003))
        col.objects.link(face); face.parent = strip
        face.matrix_basis = Matrix.Translation((x, 0, -H / 2 - 0.0012))
        face.data.materials.append(_plastic('插线板_插孔灰', (0.55, 0.55, 0.54)))
        port = bpy.data.objects.new('插线板_插座%d' % (i + 1), None); port.empty_display_size = 0.01
        col.objects.link(port); port.parent = strip
        port.matrix_basis = Matrix.Translation((x, 0, -H / 2 - 0.003)) @ Matrix.Rotation(3.14159265, 4, 'X')   # +Z 朝下
        port['ps_port'] = True; port['ps_socket'] = True
        socks.append(port)
    outp = bpy.data.objects.new('插线板_电源线口', None); outp.empty_display_size = 0.01
    col.objects.link(outp); outp.parent = strip
    outp.matrix_basis = Matrix.Translation((side * W / 2, 0, 0)) @ Matrix.Rotation(side * 1.5707963, 4, 'Y')
    outp['ps_port'] = True
    # 地插：插线板那一侧再往外 18 cm、靠墙的地面上（插线板装在右边时，主机位被椅子 / 桌面挡住）
    wh = sc.ray_cast(dg, Vector((P.x, P.y, 0.05)), back)
    wy = wh[1].y if wh[0] else yb + back.y * 0.3
    O = Vector((P.x + side * (W / 2 + 0.18), wy - back.y * 0.09, 0.0))
    for nm in ('墙插座', '地插'):
        old = bpy.data.objects.get(nm)
        if old:
            for o in [old] + list(old.children_recursive):
                bpy.data.objects.remove(o, do_unlink=True)
    plate, op = floor_outlet(col, O, back)
    strip['ps_outlet_plate'] = plate.name
    # 插线板 → 地插的那根线
    cu = bpy.data.curves.new('线_插线板电源', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.0035; cu.bevel_resolution = 6; cu.resolution_u = 24; cu.use_fill_caps = True
    cab = bpy.data.objects.new('线_插线板电源', cu); col.objects.link(cab)
    cu.materials.append(_plastic('线材_白色PVC_插线板', (0.80, 0.80, 0.78), 0.42))
    cab['ps_cable'] = True; cab['ps_a'] = outp.name; cab['ps_b'] = op.name; cab['ps_r'] = 0.0035; cab.hide_select = True
    bpy.context.view_layer.update()
    # 原来垂到地上的线 → 插线板（按左右顺序分插孔）
    floor = [c for c in sc.objects if c.get('ps_cable') and c.get('ps_b') == FLOOR]
    def _ax(c):
        a = bpy.data.objects.get(c.get('ps_a', ''))
        return a.matrix_world.translation.x if a else 0
    floor.sort(key=_ax)
    for c, s in zip(floor, socks):
        plug_into(sc, c, s, route_now=False)
    for c in [cab] + floor:
        route(sc, c)
    return strip


def plug_into(sc, cab, sock, route_now=True):
    """把线的 B 端插进插线板的一个插孔（插孔下面挂一个插头）"""
    cab['ps_b'] = sock.name
    nm = cab.name + '_插头_插线板'
    if bpy.data.objects.get(nm) is None:
        pl = bpy.data.objects.new(nm, _boxmesh('电源插头', 0.034, 0.034, 0.03, 0.004))
        sock.users_collection[0].objects.link(pl)
        pl.data.materials.append(_plastic('插头_白', (0.82, 0.82, 0.8)))
        pl.parent = sock; pl.matrix_basis = Matrix.Translation((0, 0, 0.015)); pl['ps_plug'] = True
    if route_now:
        route(sc, cab)
