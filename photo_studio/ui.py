# 属性、操作、侧边栏面板。
import math
import os
import urllib.parse

import bpy
from bpy.props import (BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty,
                       PointerProperty, StringProperty)
from mathutils import Euler, Vector

from . import icons
from . import studio as S
from . import capture, gizmos, overlay, room, setplan, shoot
from .data import (ASPECTS, ASPECT_ORDER, BACKDROP_TEX, CITIES, F_STOPS, ISO_STOPS, SHUTTER_STOPS, BACKDROPS, BODIES, CARDS, CARD_CATS, ENVS, FABRICS, FIXTURES, GELS, GOBOS, GRID_NAMES, LENSES, MODIFIERS,
                   PAPERS, POSES, PRESETS, STANDS, WIDTHS)
from .i18n import T, save_lang


def _items(d, prefix=None, name=lambda v: v['name'], tr=True):
    out = []
    for i, (k, v) in enumerate(d.items()):
        n = name(v)
        out.append((k, T(n) if tr else n, '', icons.icon(prefix + k) if prefix else 0, i))
    return out


FIX_ITEMS = _items(FIXTURES, 'fx_')
MOD_ITEMS = _items(MODIFIERS, 'md_')
CARD_ITEMS = _items(CARDS, 'cd_')
GRID_ITEMS = [(k, T(v), '') for k, v in GRID_NAMES.items()]
GOBO_ITEMS = [(k, T(v), '') for k, v in GOBOS.items()]
GEL_ITEMS = _items(GELS, 'gel_', name=lambda v: v[0])
BODY_ITEMS = [(k, v['name'], '') for k, v in BODIES.items()]
LENS_ITEMS = [(k, v['name'], '') for k, v in LENSES.items()]
PAPER_ITEMS = _items(PAPERS, 'pp_', name=lambda v: v[0])
FABRIC_ITEMS = _items(FABRICS, 'fb_', name=lambda v: v[0])
BDTEX_ITEMS = _items(BACKDROP_TEX, 'tex_', name=lambda v: v[0])
BACKDROP_ITEMS = [(k, T(v[0]), T(v[1])) for k, v in BACKDROPS.items()]
WIDTH_ITEMS = [(k, v[0], '') for k, v in WIDTHS.items()]
PRESET_ITEMS = [(k, T(v['name']), '') for k, v in PRESETS.items()]
STAND_ITEMS = [(k, T(v), '') for k, v in STANDS.items()]
POSE_ITEMS = [(k, T(v[0]), '') for k, v in POSES.items()]
SUBJECT_ITEMS = ([(k, v, '') for k, v in S.my_models().items()] + [(k, T(v), '') for k, v in S.model_list().items()]
                 + [(k, T(v), '') for k, v in S.SUBJECTS.items()])
MOVE_ITEMS = [(k, T(v), '') for k, v in S.MOVES.items()]
GUIDE_ITEMS = [(k, T(v), '') for k, v in (('NONE', 'None'), ('THIRDS', 'Thirds'), ('GOLDEN', 'Golden Ratio'),
                                           ('CENTER', 'Center'), ('DIAGONAL', 'Diagonals'), ('GRID', 'Grid'))]
CROP_ITEMS = [('NONE', T('None'), ''), ('R11', '1:1', ''), ('R45', '4:5', ''), ('R169', '16:9', ''),
              ('R916', '9:16', ''), ('R235', '2.35:1', '')]
ENV_ITEMS = [(k, T(v[0]), T(v[1])) for k, v in ENVS.items()]


# ───────────── 属性回调 ─────────────
def _scene(ctx=None):
    return ctx.scene if ctx and getattr(ctx, 'scene', None) else bpy.context.scene


def up_geo(self, ctx):
    if not S.locked():
        S.refresh(self.id_data, _scene(ctx), True)


def up_param(self, ctx):
    if not S.locked():
        S.refresh(self.id_data, _scene(ctx), False)


def up_modifier(self, ctx):
    if S.locked():
        return
    with S.Lock():
        self.beam = MODIFIERS[self.modifier]['beam']
    S.refresh(self.id_data, _scene(ctx), True)


def up_power(self, ctx):
    if S.locked():
        return
    lo = 10.0 - FIXTURES[self.fixture]['stops']
    if self.power < lo - 1e-4:
        self.power = lo
        return
    S.refresh(self.id_data, _scene(ctx), False)


def up_fixture(self, ctx):
    if S.locked():
        return
    lo = 10.0 - FIXTURES[self.fixture]['stops']
    with S.Lock():
        self.power = max(lo, self.power)
    S.refresh(self.id_data, _scene(ctx), True)


def up_lens(self, ctx):
    if S.locked():
        return
    ln = LENSES[self.lens]
    with S.Lock():
        self.focal = ln['focal']
        self.fstop = max(self.fstop, ln['fmax'])
    S.refresh(self.id_data, _scene(ctx), True)


def up_fstop(self, ctx):
    if S.locked():
        return
    fmax = LENSES[self.lens]['fmax']
    if self.fstop < fmax - 1e-4:
        self.fstop = fmax
        return
    S.refresh(self.id_data, _scene(ctx), False)


def up_aim(self, ctx):
    if S.locked():
        return
    ob = self.id_data
    pv = S.part(ob, 'pivot') or S.part(ob, 'camera')
    if pv is not None and not self.aim:
        with S.Lock():
            self.tilt, self.pan = S.aim_angles(pv)
    S.refresh(ob, _scene(ctx), False)


def up_pose(self, ctx):
    ob = self.id_data
    if ob.type != 'ARMATURE':
        return
    S.apply_pose(ob, self.pose)
    sc = _scene(ctx)
    t = S.get_target(sc, create=False)
    if t and not S.locked():
        c = t.matrix_world.translation
        S.set_target(sc, (c.x, c.y, S.subject_eye_z(ob)), follow=bpy.data.objects.get(t.get('ps_follow', '')))


def _near(lst, v):
    return min(range(len(lst)), key=lambda i: abs(math.log(lst[i] / max(1e-6, v))))


F_ITEMS = [(str(i), ('f/%g' % v), '') for i, v in enumerate(F_STOPS)]
ISO_ITEMS = [(str(i), 'ISO %d' % v, '') for i, v in enumerate(ISO_STOPS)]
SS_ITEMS = [(str(i), ('1/%d' % v) if v > 1 else '1"', '') for i, v in enumerate(SHUTTER_STOPS)]


def _get_f(self):
    return _near(F_STOPS, self.fstop)


def _set_f(self, i):
    self.fstop = max(F_STOPS[i], LENSES[self.lens]['fmax'])


def _get_iso(self):
    return _near(ISO_STOPS, self.iso)


def _set_iso(self, i):
    self.iso = ISO_STOPS[i]


def _get_ss(self):
    return _near(SHUTTER_STOPS, self.shutter)


def _set_ss(self, i):
    self.shutter = SHUTTER_STOPS[i]


def get_az(self):
    return S.polar(self.id_data)[2]


def set_az(self, v):
    ob = self.id_data
    t, d, _ = S.polar(ob)
    ob.location.x, ob.location.y = t.x + d * math.sin(v), t.y - d * math.cos(v)


def get_dist(self):
    return S.polar(self.id_data)[1]


def set_dist(self, v):
    ob = self.id_data
    t, _, a = S.polar(ob)
    ob.location.x, ob.location.y = t.x + v * math.sin(a), t.y - v * math.cos(a)


def get_meter(self):
    return S.meter(self.id_data, _scene())


def set_meter(self, v):
    self.power = S.power_for_f(self.id_data, _scene(), max(0.5, v))


class PSObject(bpy.types.PropertyGroup):
    kind: StringProperty()
    target: PointerProperty(type=bpy.types.Object)
    # 灯
    fixture: EnumProperty(name=T('Light'), items=FIX_ITEMS, default='AD600PRO', update=up_fixture)
    modifier: EnumProperty(name=T('Modifier'), items=MOD_ITEMS, default='OCTA90', update=up_modifier)
    grid: EnumProperty(name=T('Grid'), description=T('Honeycomb grid: narrows the beam'), items=GRID_ITEMS,
                       default='NONE', update=up_param)
    horizontal: BoolProperty(name=T('Horizontal'), default=False, update=up_geo)
    diff_inner: BoolProperty(name=T('Inner Diffuser'), default=True, update=up_param)
    diff_outer: BoolProperty(name=T('Outer Diffuser'), description=T('Without the front diffuser the softbox has a bright hot spot in the middle: brighter and harder'),
                             default=True, update=up_param)
    power: FloatProperty(name=T('Power'), description=T('10 = full power, each 1.0 is one stop'),
                         min=-1.0, max=10.0, default=7.0, step=10, precision=1, update=up_power)
    meter_f: FloatProperty(name=T('Meter f/'), description=T('Flash meter reading at the subject. Type an aperture to set the power'),
                           min=0.5, max=128, precision=1, step=10, get=get_meter, set=set_meter)
    kelvin: IntProperty(name=T('Kelvin'), min=1800, max=12000, default=5600, step=100, update=up_param)
    gel: EnumProperty(name=T('Gel'), items=GEL_ITEMS, default='NONE', update=up_param)
    gel_color: FloatVectorProperty(name=T('Gel Color'), subtype='COLOR', size=3, min=0, max=1,
                                   default=(1.0, 0.3, 0.1), update=up_param)
    beam: FloatProperty(name=T('Beam Angle'), min=5, max=120, default=40, step=100, precision=0,
                        update=up_param)
    gobo: EnumProperty(name=T('Gobo'), items=GOBO_ITEMS, default='NONE', update=up_param)
    gobo_rot: FloatProperty(name=T('Rotate'), subtype='ANGLE', soft_min=-math.pi, soft_max=math.pi,
                            step=100, update=up_param)
    gobo_soft: FloatProperty(name=T('Defocus'), min=0, max=1, default=0.1, update=up_param)
    enabled: BoolProperty(name=T('On'), default=True, update=up_param)
    # 窗户
    wall: EnumProperty(name=T('Wall'), items=[(k, T(v), '') for k, v in room.WALLS.items()], default='E', update=up_geo)
    along: FloatProperty(name=T('Position'), description=T('Along the wall, from its middle'), step=10, precision=2, update=up_geo)
    sill: FloatProperty(name=T('Sill Height'), min=0.0, max=6.0, default=0.9, step=5, precision=2, update=up_geo)
    win_w: FloatProperty(name=T('Width'), min=0.3, max=14.0, default=1.6, step=5, precision=2, update=up_geo)
    win_h: FloatProperty(name=T('Height'), min=0.3, max=6.0, default=1.8, step=5, precision=2, update=up_geo)
    win_cols: IntProperty(name=T('Panes Across'), min=1, max=8, default=2, update=up_geo)
    win_rows: IntProperty(name=T('Panes Down'), min=1, max=8, default=3, update=up_geo)
    win_shape: EnumProperty(name=T('Shape'), items=[('RECT', T('Square'), '', 'MESH_PLANE', 0), ('ARCH', T('Arched'), '', 'SPHERECURVE', 1)],
                            default='RECT', update=up_geo)
    win_curtain: BoolProperty(name=T('Sheer Curtain'), description=T('Linen sheer in front of the window: softens the daylight'),
                              default=False, update=up_geo)
    # 模特
    pose: EnumProperty(name=T('Pose'), items=POSE_ITEMS, default='A', update=up_pose)
    # 板
    card: EnumProperty(name=T('Type'), items=CARD_ITEMS, default='WHITE', update=up_geo)
    # 摆位
    height: FloatProperty(name=T('Height'), min=0.1, max=6.0, default=1.8, step=5, precision=2,
                          update=up_geo)
    stand: EnumProperty(name=T('Stand'), items=STAND_ITEMS, default='STAND', update=up_geo)
    boom: FloatProperty(name=T('Boom Arm'), description=T('Reach of the boom arm toward the subject'),
                        min=0.2, max=2.5, default=1.0, step=5, precision=2, update=up_geo)
    azimuth: FloatProperty(name=T('Angle'), description=T('Around the subject. 0° = camera side, negative = camera left'),
                           subtype='ANGLE', soft_min=-math.pi, soft_max=math.pi, step=100, get=get_az, set=set_az)
    distance: FloatProperty(name=T('Distance'), min=0.05, soft_max=10.0, step=5, precision=2,
                            get=get_dist, set=set_dist)
    aim: BoolProperty(name=T('Aim at Subject'), default=True, update=up_aim)
    tilt: FloatProperty(name=T('Tilt'), subtype='ANGLE', min=-math.pi / 2, max=math.pi / 2, step=100,
                        update=up_param)
    pan: FloatProperty(name=T('Pan'), subtype='ANGLE', soft_min=-math.pi, soft_max=math.pi, step=100,
                       update=up_param)
    # 相机
    body: EnumProperty(name=T('Body'), items=BODY_ITEMS, default='A7M5', update=up_param)
    lens: EnumProperty(name=T('Lens'), items=LENS_ITEMS, default='L85', update=up_lens)
    focal: FloatProperty(name=T('Focal Length'), min=8, max=600, default=85, step=100, precision=0,
                         update=up_param)
    fstop: FloatProperty(name=T('Aperture f/'), min=0.95, max=64, default=8.0, step=10, precision=1,
                         update=up_fstop)
    iso: IntProperty(name='ISO', min=25, max=102400, default=100, step=100, update=up_param)
    f_sel: EnumProperty(name=T('Aperture'), items=F_ITEMS, get=_get_f, set=_set_f)
    iso_sel: EnumProperty(name='ISO', items=ISO_ITEMS, get=_get_iso, set=_set_iso)
    ss_sel: EnumProperty(name=T('Shutter'), description=T('Flash exposure does not change with shutter speed up to the sync speed 1/250. Faster = high-speed sync (HSS), about 2 stops weaker. Continuous lights and ambient follow the shutter'),
                         items=SS_ITEMS, get=_get_ss, set=_set_ss)
    shutter: IntProperty(name=T('Shutter 1/'), description=T('Only affects continuous lights'),
                         min=1, max=8000, default=125, update=up_param)
    wb: IntProperty(name=T('White Balance'), min=1800, max=12000, default=5600, step=100, update=up_param)
    portrait: BoolProperty(name=T('Vertical'), default=False, update=up_geo)
    aspect: EnumProperty(name=T('Aspect'), description=T('Picture shape. The sensor is cropped, like the aspect setting in a camera'),
                         items=[(k, '%d:%d' % ASPECTS[k], '') for k in ASPECT_ORDER], default='A32', update=up_geo)
    frame_y: FloatProperty(name=T('Frame Up/Down'), description=T('Move the framing up or down while the camera keeps aiming at the subject. −0.17 puts the eyes on the upper third line'),
                           min=-0.45, max=0.45, default=0.0, step=1, precision=2, update=up_param)


def up_backdrop(self, ctx):
    if not S.locked():
        S.add_studio(self.id_data)


def up_width(self, ctx):
    if not S.locked():
        self.bd_w = WIDTHS[self.width][1]


def up_color(self, ctx):
    sc = self.id_data
    if S.locked():
        return
    if not S.roots(sc, 'STUDIO'):
        S.add_studio(sc)
    S.apply_backdrop_color(sc)


def up_ambient(self, ctx):
    S.apply_world(self.id_data)


def _redraw(self, ctx):
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()


def up_hist(self, ctx):
    if self.histogram and not bpy.app.background:
        bpy.app.timers.register(_hist_later, first_interval=0.05)
    _redraw(self, ctx)


def _hist_later():
    try:
        bpy.ops.ps.test_shot()
    except Exception as e:
        print('photo_studio: test shot', e)
    return None


def up_room(self, ctx):
    if S.locked():
        return
    sc = self.id_data
    if self.room_on:
        room.build_room(sc)
    else:
        room.clear_room(sc)
    if S.roots(sc, 'STUDIO'):
        S.add_studio(sc)          # 有房间时背景纸不再铺 12 米的地面
    if self.room_on and not bpy.app.background:
        bpy.app.timers.register(_fit_overview, first_interval=0.05)


def _fit_overview():
    """开房间 / 换大小后，左边总览视点如果跑到墙外或天花板上面，就往里拉。"""
    try:
        win = bpy.context.window_manager.windows[0]
        views = _view_areas(win.screen)
        if len(views) < 2:
            return None
        r3 = views[0].spaces.active.region_3d
        if r3.view_perspective == 'CAMERA':
            return None
        d = overview_distance(win.scene, Vector(r3.view_location), r3.view_rotation, far=r3.view_distance)
        if d < r3.view_distance - 1e-3:
            r3.view_distance = d
    except Exception as e:
        print('photo_studio: fit overview', e)
    return None


def up_room_size(self, ctx):
    """换大小时层高回到这个大小的默认（之后可以随便拖）。"""
    if S.locked():
        return
    with S.Lock():
        self.room_height = room.default_height(self.id_data)
    up_room(self, ctx)


def up_room_style(self, ctx):
    """换风格 = 换一整套：天窗、无影墙、窗型、纱帘都跟着这个风格的默认走（之后还能单独改）。"""
    if S.locked():
        return
    sc = self.id_data
    st = room.ROOM_STYLES[self.room_style]
    with S.Lock():
        self.room_skylight = bool(st.get('skylight'))
        self.room_cove = bool(st.get('cove'))
        self.room_mouldings = bool(st.get('mouldings'))
        self.room_height = room.default_height(sc)
        for w in S.roots(sc, 'WINDOW'):
            w.ps.win_shape = 'ARCH' if st.get('win') == 'ARCH' else 'RECT'
            w.ps.win_curtain = bool(st.get('curtain'))
    up_room(self, ctx)


def up_sun(self, ctx):
    if self.sun_place and not S.locked():
        S.apply_sun_place(self.id_data)


def up_haze(self, ctx):
    S.apply_haze(self.id_data)


def up_false(self, ctx):
    vs = self.id_data.view_settings
    try:
        vs.view_transform = 'False Color' if self.false_color else 'AgX'
        if not self.false_color:
            vs.look = 'AgX - Base Contrast'
    except Exception:
        pass


class PSScene(bpy.types.PropertyGroup):
    backdrop: EnumProperty(name=T('Backdrop'), items=BACKDROP_ITEMS, default='PAPER', update=up_backdrop)
    width: EnumProperty(name=T('Width'), items=WIDTH_ITEMS, default='W272', update=up_width)
    bd_w: FloatProperty(name=T('Width'), min=0.8, max=12.0, default=2.72, step=10, precision=2, update=up_backdrop)
    bd_h: FloatProperty(name=T('Height'), min=1.2, max=8.0, default=2.75, step=10, precision=2, update=up_backdrop)
    bd_tex: EnumProperty(name=T('Texture'), items=BDTEX_ITEMS, default='MUSLIN', update=up_backdrop)
    paper: EnumProperty(name=T('Color'), items=PAPER_ITEMS, default='GREY', update=up_color)
    fabric: EnumProperty(name=T('Canvas'), items=FABRIC_ITEMS, default='MASTER', update=up_color)
    paper_color: FloatVectorProperty(name=T('Color'), subtype='COLOR', size=3, min=0, max=1,
                                     default=(0.3, 0.1, 0.1), update=up_color)
    ambient: FloatProperty(name=T('Ambient'), description=T('0 = blacked-out studio: only your lights'),
                           min=0.0, max=5.0, default=0.0, step=1, precision=2, update=up_ambient)
    env: EnumProperty(name=T('Environment'), items=ENV_ITEMS, default='STUDIO', update=up_ambient)
    sun_elev: FloatProperty(name=T('Sun Height'), subtype='ANGLE', min=0.0, max=math.pi / 2,
                            default=math.radians(35), step=100, update=up_ambient)
    sun_rot: FloatProperty(name=T('Rotate'), subtype='ANGLE', soft_min=-math.pi, soft_max=math.pi,
                           default=math.radians(-90), step=100, update=up_ambient)
    env_gain: FloatProperty(name=T('Brightness'), description=T('In stops'), min=-10, max=10, default=0.0,
                            step=10, precision=1, update=up_ambient)
    hdri: StringProperty(name='HDRI', subtype='FILE_PATH', update=up_ambient)
    sun_place: BoolProperty(name=T('Real Sun'), description=T('Sun position from city, date and time'), default=False, update=up_sun)
    city: EnumProperty(name=T('City'), items=[(k, v[0], '') for k, v in CITIES.items()], default='TORONTO', update=up_sun)
    month: IntProperty(name=T('Month'), min=1, max=12, default=6, update=up_sun)
    day: IntProperty(name=T('Day'), min=1, max=28, default=21, update=up_sun)
    hour: FloatProperty(name=T('Time'), min=0, max=24, default=16.0, step=25, precision=2, update=up_sun)
    north: FloatProperty(name=T('North'), description=T('Which way the studio faces'), subtype='ANGLE', default=0.0, step=100, update=up_sun)
    setup_name: StringProperty(name=T('Name'), default='A')
    capture_bar: BoolProperty(name=T('Capture Bar'), description=T('Floating shooting controls over the camera view, like tethered capture'),
                              default=True, update=_redraw)
    session_dir: StringProperty(name=T('Shoot Folder'), description=T('Where photos are saved. Empty = Pictures / Catchlight / today'),
                                subtype='DIR_PATH', default='')
    shot_quality: EnumProperty(name=T('Quality'), items=[('FINAL', T('Full Quality'), T('Full resolution, full samples')),
                                                         ('DRAFT', T('Quick Proof'), T('Half size, few samples: seconds per frame, for picking'))],
                               default='FINAL')
    shot_format: EnumProperty(name=T('Format'), items=[('JPEG', 'JPEG', T('8-bit JPEG, quality 95')),
                                                       ('TIFF', 'TIFF 16-bit', T('16-bit TIFF for retouching'))], default='JPEG')
    shot_viewport: EnumProperty(name=T('Live Preview While Rendering'),
                                items=[('LOWER', T('Preview: lower samples'), T('Keep the live preview, but lighter so the photo renders faster')),
                                       ('PAUSE', T('Preview: pause'), T('Switch the live preview to solid until the queue is done: fastest')),
                                       ('KEEP', T('Preview: unchanged'), T('Both share the GPU: slower'))], default='LOWER')
    room_on: BoolProperty(name=T('Studio Room'), description=T('Real walls, floor and ceiling around the set'), default=False, update=up_room)
    room_size: EnumProperty(name=T('Size'), items=[(k, T(v[0]), '%.0f × %.0f × %.1f m' % v[1:4]) for k, v in room.ROOM_SIZES.items()],
                            default='M', update=up_room_size)
    room_height: FloatProperty(name=T('Ceiling Height'), description=T('Floor to ceiling, in metres. Good daylight studios are 4–6 m'),
                               min=2.6, max=12.0, default=4.5, step=10, precision=2, update=up_room)
    room_style: EnumProperty(name=T('Style'), items=[(k, T(v['name']), '', icons.icon('room_' + k), i) for i, (k, v) in enumerate(room.ROOM_STYLES.items())],
                             default='WHITE', update=up_room_style)
    room_ceiling: BoolProperty(name=T('Ceiling'), default=True, update=up_room)
    room_skylight: BoolProperty(name=T('Skylights'), description=T('Steel-framed roof lights: soft daylight from straight above'),
                                default=False, update=up_room)
    room_mouldings: BoolProperty(name=T('Wall Mouldings'), description=T('Parisian panelling: picture-frame mouldings, chair rail, tall baseboard and crown cornice'),
                                 default=False, update=up_room)
    room_cove: BoolProperty(name=T('Cyc Wall'), description=T('Built-in white infinity cove along the back wall'),
                            default=False, update=up_room)
    haze: FloatProperty(name=T('Haze'), description=T('Fog in the air: shows light beams. Slower to render'),
                        min=0.0, max=1.0, default=0.0, step=1, precision=2, update=up_haze)
    guides: EnumProperty(name=T('Guides'), items=GUIDE_ITEMS, default='NONE', update=_redraw)
    crop: EnumProperty(name=T('Crop'), description=T('Framing guide for another delivery format'),
                       items=CROP_ITEMS, default='NONE', update=_redraw)
    histogram: BoolProperty(name=T('Histogram'), description=T('Takes a quick test shot and shows its histogram over the camera view'),
                            default=False, update=up_hist)
    move: EnumProperty(name=T('Camera Move'), items=MOVE_ITEMS, default='ORBIT')
    move_amount: FloatProperty(name=T('Amount'), description=T('Orbit in degrees; dolly, truck and crane in metres. Negative dolly = push in'),
                               default=30.0, soft_min=-180, soft_max=180, step=100, precision=1)
    move_seconds: FloatProperty(name=T('Seconds'), min=0.5, max=60, default=4.0, step=50, precision=1)
    false_color: BoolProperty(name=T('False Color'), description=T('Exposure check: grey = mid tone, red = clipped'),
                              default=False, update=up_false)


# ───────────── 操作 ─────────────
def select_only(ctx, ob):
    for o in ctx.selected_objects:
        o.select_set(False)
    try:
        ob.select_set(True)
        if ob.ps.kind in ('LIGHT', 'CARD', 'CAMERA', 'SUBJECT'):   # 零件一起选上：有描边，整件一起动
            for c in ob.children_recursive:
                if c.type == 'MESH' and not c.hide_select:
                    c.select_set(True)
        ctx.view_layer.objects.active = ob
    except Exception:
        pass


def active_root(ctx):
    return S.find_root(ctx.view_layer.objects.active)


class Op(bpy.types.Operator):
    bl_options = {'REGISTER', 'UNDO'}


class PS_OT_add_light(Op):
    bl_idname = 'ps.add_light'
    bl_label = T('Add Light')
    bl_description = T('Add a light on a stand, aimed at the subject')
    fixture: EnumProperty(items=FIX_ITEMS)

    def execute(self, ctx):
        sc = ctx.scene
        n = len(S.roots(sc, 'LIGHT'))
        az = (-45, 45, 150, -150, 0, 90, -90)[n % 7]
        st = FIXTURES[self.fixture]['style']
        tz = S.target_loc_scene(sc).z
        if st == 'ring':                    # 环形闪光：装在相机镜头上
            cam = S.camera_root(sc)
            r = S.add_light(sc, self.fixture, 'RING', 'NONE', 0.0, 2.0, tz, f=8.0, stand='NONE')
            if cam:
                r.location = cam.location.copy()
                r.ps.height = cam.ps.height
        elif st == 'socket':                # 灯泡：吊在主体斜上方，朝下
            r = S.add_light(sc, self.fixture, 'BULB', 'NONE', az, 1.0, tz + 0.6, stand='CSTAND', boom=0.6)
            r.ps.aim, r.ps.tilt, r.ps.pan = False, -math.pi / 2, 0.0
        elif st == 'candle':                # 蜡烛：放在主体前方的矮台上，火苗朝上
            r = S.add_light(sc, self.fixture, 'FLAME', 'NONE', az, 0.6, 0.75, stand='STAND')
            r.ps.aim, r.ps.tilt, r.ps.pan = False, math.pi / 2, 0.0
            r.ps.power = 10.0
        else:
            r = S.add_light(sc, self.fixture, 'OCTA90', 'NONE', az, 1.8, tz + 0.45, f=8.0)
        select_only(ctx, r)
        return {'FINISHED'}


class PS_OT_add_card(Op):
    bl_idname = 'ps.add_card'
    bl_label = T('Add Shaper')
    bl_description = T('Flags, reflectors, scrims, curtains and blinds')
    card: EnumProperty(items=CARD_ITEMS)

    def execute(self, ctx):
        n = len(S.roots(ctx.scene, 'CARD'))
        r = S.add_card(ctx.scene, self.card, (80, -80, 120, -120)[n % 4], 1.0)
        select_only(ctx, r)
        return {'FINISHED'}


class PS_OT_add_camera(Op):
    bl_idname = 'ps.add_camera'
    bl_label = T('Add Camera')

    def execute(self, ctx):
        S.clear(ctx.scene, ('CAMERA',))
        r = S.add_camera(ctx.scene)
        select_only(ctx, r)
        return {'FINISHED'}


class PS_OT_add_studio(Op):
    bl_idname = 'ps.add_studio'
    bl_label = T('Add Backdrop')

    def execute(self, ctx):
        S.add_studio(ctx.scene)
        return {'FINISHED'}


class PS_OT_add_subject(Op):
    bl_idname = 'ps.add_subject'
    bl_label = T('Mannequin')
    bl_description = T('Add a stand-in model to light')
    kind: EnumProperty(items=SUBJECT_ITEMS)

    def execute(self, ctx):
        r = S.add_subject(ctx.scene, self.kind)
        select_only(ctx, r)
        return {'FINISHED'}


class PS_OT_preset(Op):
    bl_idname = 'ps.preset'
    bl_label = T('Lighting Preset')
    bl_description = T('Replace the lights with a classic setup')
    preset: EnumProperty(items=PRESET_ITEMS)

    def execute(self, ctx):
        out = S.apply_preset(ctx.scene, self.preset)
        if out:
            select_only(ctx, out[0])
        return {'FINISHED'}


class PS_OT_target(Op):
    bl_idname = 'ps.target'
    bl_label = T('Selection to Stage')
    bl_description = T('Put the selected objects on the stage floor and aim every light and the camera at them')
    move: BoolProperty(name=T('Move to Center'), default=True)

    def execute(self, ctx):
        objs = [o for o in ctx.selected_objects if S.find_root(o) is None]
        if not objs:
            self.report({'INFO'}, T('Select your product or model first'))
            return {'CANCELLED'}
        S.to_stage(ctx.scene, objs, self.move)
        top = [o for o in objs if o.parent is None or o.parent not in objs]
        S.set_target(ctx.scene, S.subject_center(top[0]), follow=top[0])
        return {'FINISHED'}


class PS_OT_import(Op):
    bl_idname = 'ps.import_model'
    bl_label = T('Import Model')
    bl_description = T('Bring a model from another .blend, OBJ, FBX, glTF, STL or USD file onto the stage')
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default='*.blend;*.obj;*.fbx;*.glb;*.gltf;*.stl;*.ply;*.usd;*.usdc;*.usda;*.usdz',
                                options={'HIDDEN'})

    def invoke(self, ctx, event):
        ctx.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, ctx):
        try:
            h = S.import_model(ctx.scene, self.filepath)
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        if h is None:
            self.report({'WARNING'}, T('Nothing to import from this file'))
            return {'CANCELLED'}
        select_only(ctx, h)
        return {'FINISHED'}


class PS_OT_assets(bpy.types.Operator):
    bl_idname = 'ps.assets'
    bl_label = T('Asset Library')
    bl_description = T('Open the Asset Browser below: drag models from your libraries into the studio')

    def execute(self, ctx):
        win, screen = ctx.window, ctx.window.screen
        if any(a.type == 'FILE_BROWSER' and a.ui_type == 'ASSETS' for a in screen.areas):
            return {'FINISHED'}
        views = _view_areas(screen)
        if not views:
            return {'CANCELLED'}
        a = views[0]
        try:
            with ctx.temp_override(window=win, screen=screen, area=a, region=_win_region(a)):
                bpy.ops.screen.area_split(direction='HORIZONTAL', factor=0.34)
        except Exception as e:
            self.report({'WARNING'}, str(e))
            return {'CANCELLED'}
        bpy.app.timers.register(_make_asset_area, first_interval=0.15)
        return {'FINISHED'}


def _make_asset_area():
    wm = bpy.context.window_manager
    if not wm.windows:
        return None
    views = [a for a in wm.windows[0].screen.areas if a.type == 'VIEW_3D']
    if not views:
        return None
    low = min(views, key=lambda a: (a.y, a.x))  # 拆出来的下半块
    try:
        low.ui_type = 'ASSETS'
    except Exception as e:
        print('photo_studio: asset area', e)
    return None


class PS_OT_select(bpy.types.Operator):
    bl_idname = 'ps.select'
    bl_label = T('Select')
    name: StringProperty()

    def execute(self, ctx):
        ob = ctx.scene.objects.get(self.name)
        if ob:
            select_only(ctx, ob)
        return {'FINISHED'}


class PS_OT_delete(Op):
    bl_idname = 'ps.delete'
    bl_label = T('Remove')
    name: StringProperty()

    def execute(self, ctx):
        ob = ctx.scene.objects.get(self.name)
        if ob:
            S.delete_rig(ob)
        return {'FINISHED'}


class PS_OT_solo(Op):
    bl_idname = 'ps.solo'
    bl_label = T('Solo')
    bl_description = T('Only this light on. Click again to turn all back on')
    name: StringProperty()

    def execute(self, ctx):
        ob = ctx.scene.objects.get(self.name)
        if ob:
            S.solo(ctx.scene, ob)
        return {'FINISHED'}


class PS_OT_nudge(Op):
    bl_idname = 'ps.nudge'
    bl_label = T('Adjust')
    name: StringProperty()
    prop: StringProperty()
    delta: FloatProperty()

    def execute(self, ctx):
        ob = ctx.scene.objects.get(self.name)
        if ob:
            setattr(ob.ps, self.prop, getattr(ob.ps, self.prop) + self.delta)
        return {'FINISHED'}


class PS_OT_render(bpy.types.Operator):
    bl_idname = 'ps.render'
    bl_label = T('Render in Window')
    bl_description = T('Classic final render in Blender\'s render window (blocks until done). The shutter queues photos instead')

    def execute(self, ctx):
        S.setup_render(ctx.scene)
        bpy.ops.render.render('INVOKE_DEFAULT')
        return {'FINISHED'}


class PS_OT_backdrop_remove(Op):
    bl_idname = 'ps.backdrop_remove'
    bl_label = T('Remove Backdrop')
    bl_description = T('Take the backdrop away and shoot against the room')

    def execute(self, ctx):
        ctx.scene.ps.backdrop = 'NONE'
        return {'FINISHED'}


class PS_OT_add_window(Op):
    bl_idname = 'ps.add_window'
    bl_label = T('Add Window')
    bl_description = T('Cut a window into a wall. Click it to drag its size and position')
    wall: EnumProperty(items=[(k, T(v), '') for k, v in room.WALLS.items()])

    def execute(self, ctx):
        sc = ctx.scene
        if not sc.ps.room_on:
            sc.ps.room_on = True
        r = room.add_window(sc, self.wall, along=0.0)     # 已有窗户时自动找空位（room.free_along）
        if sc.ps.env == 'STUDIO':
            sc.ps.env = 'SKY'           # 开了窗才看得到外面的日光
            self.report({'INFO'}, T('Environment switched to daylight'))
        select_only(ctx, r)
        return {'FINISHED'}


class PS_OT_preview_mode(bpy.types.Operator):
    bl_idname = 'ps.preview_mode'
    bl_label = T('Preview View')
    bl_description = T('Camera: see through the studio camera. Free: orbit freely with mouse or 3D mouse, still rendering live')
    mode: EnumProperty(items=[('CAMERA', T('Camera'), ''), ('FREE', T('Free'), '')])

    def execute(self, ctx):
        win = ctx.window
        views = _view_areas(win.screen)
        if not views:
            return {'CANCELLED'}
        area = views[-1]
        r3 = area.spaces.active.region_3d
        sc = ctx.scene
        if self.mode == 'FREE':
            if r3.view_perspective == 'CAMERA' and sc.camera:
                cam = sc.camera.matrix_world
                tgt = S.target_loc_scene(sc)
                r3.view_perspective = 'PERSP'
                r3.view_rotation = cam.to_quaternion()
                r3.view_distance = max(0.3, (tgt - cam.translation).length)
                r3.view_location = cam.translation + (-(cam.col[2].xyz).normalized()) * r3.view_distance
            else:
                r3.view_perspective = 'PERSP'
        else:
            r3.view_perspective = 'CAMERA'
            try:
                with ctx.temp_override(window=win, screen=win.screen, area=area, region=_win_region(area)):
                    bpy.ops.view3d.view_center_camera()
            except Exception:
                pass
        area.tag_redraw()
        return {'FINISHED'}


def preview_is_camera(ctx):
    try:
        views = _view_areas(ctx.window.screen)
        return views[-1].spaces.active.region_3d.view_perspective == 'CAMERA'
    except Exception:
        return True


class PS_OT_setup_save(Op):
    bl_idname = 'ps.setup_save'
    bl_label = T('Save Setup')
    bl_description = T('Save every light, board and the camera as a named setup, to compare or come back to')

    def execute(self, ctx):
        sc = ctx.scene
        name = sc.ps.setup_name.strip() or 'A'
        S.setup_save(sc, name)
        names = S.setup_names(sc)
        nxt = chr(ord(name[0]) + 1) if len(name) == 1 and name.isalpha() and name.upper() < 'Z' else name + '+'
        sc.ps.setup_name = nxt if nxt not in names else name
        return {'FINISHED'}


class PS_OT_setup_load(Op):
    bl_idname = 'ps.setup_load'
    bl_label = T('Load Setup')
    name: StringProperty()

    def execute(self, ctx):
        if not S.setup_load(ctx.scene, self.name):
            return {'CANCELLED'}
        ctx.scene['ps_setup_current'] = self.name
        return {'FINISHED'}


class PS_OT_setup_delete(Op):
    bl_idname = 'ps.setup_delete'
    bl_label = T('Delete Setup')
    name: StringProperty()

    def execute(self, ctx):
        S.setup_delete(ctx.scene, self.name)
        return {'FINISHED'}


class PS_OT_duplicate(Op):
    bl_idname = 'ps.duplicate'
    bl_label = T('Duplicate')
    bl_description = T('Another one of the same, placed a little to the side')
    name: StringProperty()

    def execute(self, ctx):
        sc = ctx.scene
        src = sc.objects.get(self.name)
        if src is None:
            return {'CANCELLED'}
        S.setup_save(sc, '__dup__')
        import json
        d = next(x for x in json.loads(sc['ps_setups'])['__dup__']['rigs'] if x['name'] == src.name)
        S.setup_delete(sc, '__dup__')
        _, dist, az = S.polar(src)
        if d['kind'] == 'LIGHT':
            r = S.add_light(sc, d['fixture'], d['modifier'], d.get('grid', 'NONE'), math.degrees(az) + 30, dist, d['height'])
        elif d['kind'] == 'CARD':
            r = S.add_card(sc, d['card'], math.degrees(az) + 30, dist)
        else:
            return {'CANCELLED'}
        with S.Lock():
            for k, v in d.items():
                if k in S.SETUP_KEYS or k == 'gel_color':
                    try:
                        setattr(r.ps, k, v)
                    except Exception:
                        pass
        S.refresh(r, sc, True)
        select_only(ctx, r)
        return {'FINISHED'}


class PS_OT_aim_toggle(Op):
    bl_idname = 'ps.aim_toggle'
    bl_label = T('Aim at Subject')
    bl_description = T('Keep this light, board or camera pointed at the subject')
    name: StringProperty()

    def execute(self, ctx):
        ob = ctx.scene.objects.get(self.name)
        if ob:
            ob.ps.aim = not ob.ps.aim
        return {'FINISHED'}


class PS_OT_context_menu(bpy.types.Operator):
    """右键：先选中鼠标下的东西（整套器材 / 模特 / 任何模型），再弹右键菜单——右键模特就能直接“设为主体”。
    点在空白处时保留原来的选择，和 Blender 默认一样。只在“左键选择”的键位下启用。"""
    bl_idname = 'ps.context_menu'
    bl_label = T('Context Menu')
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, ctx):
        return ctx.area is not None and ctx.area.type == 'VIEW_3D' and ctx.mode == 'OBJECT'

    def invoke(self, ctx, event):
        ob = pick_object(ctx, event.mouse_region_x, event.mouse_region_y)
        if ob is not None:
            r = S.find_root(ob) or ob
            for o in ctx.view_layer.objects.selected:
                o.select_set(False)
            try:
                r.select_set(True)
            except Exception:
                pass
            ctx.view_layer.objects.active = r
        bpy.ops.wm.call_menu(name='VIEW3D_MT_object_context_menu')
        return {'FINISHED'}


def pick_object(ctx, x, y):
    """鼠标下面第一个能选的东西（射线）。跳过当前相机自己的器材（相机视角里射线从相机里面出发）、
    墙地顶这些不能选的、隐藏的。什么都没打到返回 None。"""
    from bpy_extras import view3d_utils
    region, rv = ctx.region, ctx.region_data
    if region is None or rv is None:
        return None
    org = view3d_utils.region_2d_to_origin_3d(region, rv, (x, y))
    d = view3d_utils.region_2d_to_vector_3d(region, rv, (x, y))
    dg = ctx.evaluated_depsgraph_get()
    cam_root = S.find_root(ctx.scene.camera) if (ctx.scene.camera and rv.view_perspective == 'CAMERA') else None
    start = org
    for _ in range(24):
        hit, loc, _n, _i, ob, _m = ctx.scene.ray_cast(dg, start, d)
        if not hit:
            return None
        ob = ob.original
        r = S.find_root(ob)
        skip = (cam_root is not None and r == cam_root) or ob.hide_select or (r is not None and r.hide_select) \
            or not ob.visible_get()
        if not skip:
            return ob
        start = loc + d * 0.002
    return None


_keymaps = []


def _register_keymap():
    try:
        wm = bpy.context.window_manager
        kc = wm.keyconfigs.addon
        if kc is None:
            return
        # 相机视角里的导航键改成移动相机（poll 不通过时原样交还给 Blender，所以别的视角不受影响）
        km = kc.keymaps.new(name='3D View', space_type='VIEW_3D')
        for typ, val, mode in (('MIDDLEMOUSE', 'PRESS', 'DRAG'), ('WHEELINMOUSE', 'PRESS', 'IN'), ('WHEELOUTMOUSE', 'PRESS', 'OUT'),
                               ('TRACKPADPAN', 'ANY', 'PAN'), ('TRACKPADZOOM', 'ANY', 'ZOOM')):
            try:
                kmi = km.keymap_items.new('ps.cam_nav', typ, val, any=True)
                kmi.properties.mode = mode
                _keymaps.append((km, kmi))
            except Exception as e:
                print('photo_studio: keymap', typ, e)
        act = wm.keyconfigs.active
        if act and getattr(getattr(act, 'preferences', None), 'select_mouse', 'LEFT') != 'LEFT':
            return                                  # 右键选择的用户：右键本来就是选择，不改
        km = kc.keymaps.new(name='Object Mode', space_type='EMPTY')
        kmi = km.keymap_items.new('ps.context_menu', 'RIGHTMOUSE', 'PRESS')
        _keymaps.append((km, kmi))
    except Exception as e:
        print('photo_studio: keymap', e)


def _unregister_keymap():
    for km, kmi in _keymaps:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    _keymaps.clear()


class PS_OT_set_subject(Op):
    bl_idname = 'ps.set_subject'
    bl_label = T('Set as Subject')
    bl_description = T('Every light, board and camera keeps pointing at this object, even when it moves')

    @classmethod
    def poll(cls, ctx):
        ob = ctx.view_layer.objects.active
        if ob is None:
            return False
        r = S.find_root(ob)
        return r is None or r.ps.kind == 'SUBJECT'

    def execute(self, ctx):
        ob = ctx.view_layer.objects.active
        r = S.find_root(ob)
        ob = r if r is not None else ob
        while ob.parent is not None and S.find_root(ob.parent) is None and ob.parent.ps.kind == '':
            ob = ob.parent
        loc = S.subject_center(ob)
        if ob.ps.kind == 'SUBJECT':
            loc.z = S.subject_eye_z(ob)         # 人像：对准眼睛（和加模特时一样），不是身体中间
        S.set_target(ctx.scene, loc, follow=ob)
        for o in S.roots(ctx.scene, 'LIGHT') + S.roots(ctx.scene, 'CARD') + S.roots(ctx.scene, 'CAMERA'):
            if not o.ps.aim:
                o.ps.aim = True
        self.report({'INFO'}, T('Subject') + ': ' + ob.name)
        return {'FINISHED'}


def _context_menu(self, ctx):
    lay = self.layout
    lay.separator()
    r = S.find_root(ctx.view_layer.objects.active)
    if r is not None and r.ps.kind in ('LIGHT', 'CARD', 'CAMERA'):
        lay.operator('ps.aim_toggle', text=T('Aim at Subject'), icon='CHECKBOX_HLT' if r.ps.aim else 'CHECKBOX_DEHLT').name = r.name
        if r.ps.kind == 'LIGHT':
            lay.operator('ps.toggle', text=T('On / Off'), icon='OUTLINER_OB_LIGHT' if r.ps.enabled else 'LIGHT').name = r.name
            lay.operator('ps.solo', icon='SOLO_ON').name = r.name
        if r.ps.kind != 'CAMERA':
            lay.operator('ps.duplicate', icon='DUPLICATE').name = r.name
            lay.operator('ps.delete', icon='X').name = r.name
    else:
        lay.operator(PS_OT_set_subject.bl_idname, icon='TRACKER')


class PS_OT_stop(Op):
    bl_idname = 'ps.stop'
    bl_label = T('1/3 Stop')
    bl_description = T('One third of a stop, like one click of the camera dial')
    prop: StringProperty()
    delta: IntProperty()

    def execute(self, ctx):
        r = S.camera_root(ctx.scene)
        if r is None:
            return {'CANCELLED'}
        lst = {'f_sel': F_ITEMS, 'iso_sel': ISO_ITEMS, 'ss_sel': SS_ITEMS}[self.prop]
        i = int(getattr(r.ps, self.prop)) + self.delta
        setattr(r.ps, self.prop, str(max(0, min(len(lst) - 1, i))))
        return {'FINISHED'}


class PS_OT_aspect(Op):
    bl_idname = 'ps.aspect'
    bl_label = T('Aspect')
    bl_description = T('Change the picture shape, or turn the camera between horizontal and vertical')
    delta: IntProperty()            # ±1 = 上一个 / 下一个比例；0 = 横拍 ↔ 竖拍

    def execute(self, ctx):
        r = S.camera_root(ctx.scene)
        if r is None:
            return {'CANCELLED'}
        if self.delta == 0:
            r.ps.portrait = not r.ps.portrait
        else:
            i = ASPECT_ORDER.index(r.ps.aspect) + self.delta
            r.ps.aspect = ASPECT_ORDER[i % len(ASPECT_ORDER)]
        for a in ctx.screen.areas:
            if a.type == 'VIEW_3D':
                a.tag_redraw()
        return {'FINISHED'}


class PS_OT_test_shot(bpy.types.Operator):
    bl_idname = 'ps.test_shot'
    bl_label = T('Test Shot')
    bl_description = T('Take a quick small test shot and refresh the histogram')

    def execute(self, ctx):
        if not ctx.scene.camera:
            return {'CANCELLED'}
        S.setup_render(ctx.scene)
        overlay.test_shot(ctx)
        _redraw(None, ctx)
        return {'FINISHED'}


class PS_OT_toggle(Op):
    bl_idname = 'ps.toggle'
    bl_label = T('On / Off')
    name: StringProperty()

    def execute(self, ctx):
        ob = ctx.scene.objects.get(self.name)
        if ob:
            ob.ps.enabled = not ob.ps.enabled
        return {'FINISHED'}


class PS_OT_move(Op):
    bl_idname = 'ps.camera_move'
    bl_label = T('Create Move')
    bl_description = T('Animate the camera: orbit, dolly, truck or crane, with ease in and out')

    def execute(self, ctx):
        s = ctx.scene.ps
        S.camera_move(ctx.scene, s.move, s.move_amount, s.move_seconds)
        return {'FINISHED'}


class PS_OT_move_clear(Op):
    bl_idname = 'ps.camera_move_clear'
    bl_label = T('Clear Move')

    def execute(self, ctx):
        S.clear_camera_move(ctx.scene)
        return {'FINISHED'}


class PS_OT_render_video(bpy.types.Operator):
    bl_idname = 'ps.render_video'
    bl_label = T('Render Video')
    bl_description = T('Render the camera move as an MP4 next to the .blend file')

    def execute(self, ctx):
        sc = ctx.scene
        S.setup_render(sc)
        rd = sc.render
        try:
            rd.image_settings.media_type = 'VIDEO'
        except Exception:
            pass
        try:
            rd.image_settings.file_format = 'FFMPEG'
            rd.ffmpeg.format = 'MPEG4'
            rd.ffmpeg.codec = 'H264'
            rd.ffmpeg.constant_rate_factor = 'HIGH'
        except Exception as e:
            self.report({'WARNING'}, str(e))
        rd.filepath = '//' + (os.path.splitext(os.path.basename(bpy.data.filepath))[0] if bpy.data.filepath else 'studio') + '_move.mp4'
        bpy.ops.render.render('INVOKE_DEFAULT', animation=True)
        return {'FINISHED'}


class PS_OT_setplan(bpy.types.Operator):
    bl_idname = 'ps.setplan'
    bl_label = T('Set Plan')
    bl_description = T('Export a PDF lighting diagram with camera settings and gear list, and open it')

    def execute(self, ctx):
        if bpy.data.filepath:
            path = os.path.splitext(bpy.data.filepath)[0] + '_setplan.html'
        else:
            path = os.path.join(bpy.app.tempdir, 'setplan.html')
        try:
            setplan.build(ctx.scene, path)
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        pdf = setplan.to_pdf(path)
        final = pdf or path
        if not bpy.app.background:
            bpy.ops.wm.url_open(url='file://' + urllib.parse.quote(final))
        self.report({'INFO'}, final)
        return {'FINISHED'}


def _view_areas(screen):
    return sorted([a for a in screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.x)


def _win_region(area):
    return next((r for r in area.regions if r.type == 'WINDOW'), None)


# ───────────── 相机视角：画框自动铺满 + 拖动 / 缩放直接移动相机 ─────────────
_view_state = {}       # region_3d 指针 → (是不是相机视角, 区域宽, 区域高)
_fit_queue = []


def note_view(ctx):
    """在每个 3D 视图的绘制回调里调用。视图刚切到相机视角、或区域大小变了：把画框铺满这个视图。
    （Blender 默认新开的视图按 0 以后画框只占中间一小块。）"""
    r3, reg, area = ctx.region_data, ctx.region, ctx.area
    if r3 is None or reg is None or area is None:
        return
    key = r3.as_pointer()
    now = (r3.view_perspective == 'CAMERA', reg.width, reg.height)
    if _view_state.get(key) != now:
        _view_state[key] = now
        if len(_view_state) > 64:
            _view_state.clear()
        if now[0] and ctx.scene.camera is not None:
            _fit_queue.append((ctx.window, area))
            if not bpy.app.timers.is_registered(_fit_views):
                bpy.app.timers.register(_fit_views, first_interval=0.05)


def _fit_views():
    todo = _fit_queue[:]
    del _fit_queue[:]
    for win, area in todo:
        try:
            if area.type != 'VIEW_3D' or area.spaces.active.region_3d.view_perspective != 'CAMERA':
                continue
            area.spaces.active.lock_camera = False       # 相机由下面的 ps.cam_nav 移动；Blender 自带的“锁定相机到视图”会和机位冲突
            with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=_win_region(area)):
                bpy.ops.view3d.view_center_camera()
        except Exception as e:
            print('photo_studio: fit view', e)
    return None


def _nav_cam(ctx):
    try:
        if ctx.area is None or ctx.area.type != 'VIEW_3D':
            return None
        rv = ctx.region_data
        if rv is None or rv.view_perspective != 'CAMERA' or ctx.scene.camera is None:
            return None
        r = S.find_root(ctx.scene.camera)
        return r if r is not None and r.ps.kind == 'CAMERA' else None
    except Exception:
        return None


class PS_OT_cam_nav(bpy.types.Operator):
    """相机视角里的导航 = 移动相机本身：拖动绕主体转 / 升降，滚轮或捏合推近拉远。画框始终铺满，不会缩成一小块"""
    bl_idname = 'ps.cam_nav'
    bl_label = T('Move Camera')
    bl_description = T('In the camera view, drag to move the camera around the subject and scroll to move it closer or farther')
    bl_options = {'INTERNAL', 'GRAB_CURSOR', 'BLOCKING'}
    mode: EnumProperty(items=[(k, k, '') for k in ('DRAG', 'IN', 'OUT', 'PAN', 'ZOOM')])

    @classmethod
    def poll(cls, ctx):
        return _nav_cam(ctx) is not None

    @staticmethod
    def orbit(r, dx, dy, fine):
        k = 0.3 if fine else 1.0
        p = r.ps
        p.azimuth = p.azimuth - dx * 0.006 * k                       # 往右拖：画面里的主体往右转（相机往左绕）
        p.height = min(6.0, max(0.1, p.height - dy * 0.0035 * k * max(0.5, p.distance / 3.0)))

    @staticmethod
    def dolly(r, f):
        r.ps.distance = min(30.0, max(0.25, r.ps.distance * f))

    def invoke(self, ctx, event):
        r = _nav_cam(ctx)
        if r is None:
            return {'PASS_THROUGH'}
        dx, dy = event.mouse_x - event.mouse_prev_x, event.mouse_y - event.mouse_prev_y
        if self.mode == 'IN':
            self.dolly(r, 1 / 1.08)
        elif self.mode == 'OUT':
            self.dolly(r, 1.08)
        elif self.mode == 'ZOOM' or (self.mode == 'PAN' and event.ctrl):
            self.dolly(r, math.exp(-(dx + dy) * 0.006))
        elif self.mode == 'PAN':
            self.orbit(r, dx, dy, event.shift)
        else:
            self.button = event.type
            self.zoom = event.ctrl
            self.last = (event.mouse_x, event.mouse_y)
            self.start = (r.ps.azimuth, r.ps.height, r.ps.distance)
            ctx.window_manager.modal_handler_add(self)
            ctx.workspace.status_text_set(T('Drag: move the camera around the subject') + '      ⇧ ' + T('Fine') + '      Ctrl: ' + T('Closer / farther') + '      ' + T('Right-click: Cancel'))
            return {'RUNNING_MODAL'}
        ctx.area.tag_redraw()
        return {'FINISHED'}

    def modal(self, ctx, event):
        r = S.find_root(ctx.scene.camera) if ctx.scene.camera else None
        done = r is None
        if not done and event.type == 'MOUSEMOVE':
            dx, dy = event.mouse_x - self.last[0], event.mouse_y - self.last[1]
            self.last = (event.mouse_x, event.mouse_y)
            if self.zoom:
                self.dolly(r, math.exp(-dy * 0.006))
            else:
                self.orbit(r, dx, dy, event.shift)
        elif not done and event.type in ('RIGHTMOUSE', 'ESC') and event.value == 'PRESS':
            r.ps.azimuth, r.ps.height, r.ps.distance = self.start
            done = True
        elif event.type == self.button and event.value == 'RELEASE':
            done = True
        if done:
            _hint_kind[0] = None
            ctx.workspace.status_text_set(None)
            _hint_on[0] = False
            refresh_hint()
            return {'FINISHED'}
        return {'RUNNING_MODAL'}


class PS_OT_view(bpy.types.Operator):
    bl_idname = 'ps.view'
    bl_label = T('Studio View')
    bl_description = T('Left: studio overview. Right: live camera preview (Cycles)')

    def execute(self, ctx):
        sc = ctx.scene
        S.setup_render(sc)
        win, screen = ctx.window, ctx.window.screen
        for area in list(screen.areas):
            if area.type == 'DOPESHEET_EDITOR':
                try:
                    with ctx.temp_override(window=win, screen=screen, area=area):
                        bpy.ops.screen.area_close()
                except Exception:
                    pass
        views = _view_areas(screen)
        if len(views) == 1:
            a = views[0]
            try:
                with ctx.temp_override(window=win, screen=screen, area=a, region=_win_region(a)):
                    bpy.ops.screen.area_split(direction='VERTICAL', factor=0.5)
            except Exception as e:
                print('photo_studio: split failed', e)
        # 新拆出来的区域要等界面刷新一次之后才能改侧栏等设置（当场改会崩溃）
        bpy.app.timers.register(_configure_views, first_interval=0.15)
        return {'FINISHED'}


def overview_distance(sc, center, rot, far=9.0):
    """左边总览视角离中心多远。有房间时视点要留在屋里、天花板以下（像站在棚角的梯子上往下看），
    否则会跑到墙外或天花板上面，看到的全是墙和线条的背面。"""
    if not (sc.ps.room_on and S.roots(sc, 'ROOM')):
        return far
    w, d, h, front, back = room.room_dims(sc)
    lo, hi = Vector((-w / 2 + 0.4, -front + 0.4, 0.3)), Vector((w / 2 - 0.4, back - 0.4, h - 0.35))
    dirv = rot @ Vector((0, 0, 1))
    dist = far
    for i in range(3):
        if abs(dirv[i]) > 1e-6:
            for bound in (lo[i], hi[i]):
                t = (bound - center[i]) / dirv[i]
                if t > 0:
                    dist = min(dist, t)
    return max(2.5, dist)


def _configure_views():
    ctx = bpy.context
    wm = ctx.window_manager
    if not wm.windows:
        return None
    win = wm.windows[0]
    screen = win.screen
    sc = win.scene
    views = _view_areas(screen)
    if not views:
        return None
    right = views[-1]
    left = views[0] if len(views) > 1 else None
    t = S.get_target(sc, create=False)
    if left:
        sp = left.spaces.active
        sp.shading.type = 'SOLID'
        sp.overlay.show_overlays = True
        sp.show_gizmo = True                      # 只留本插件的高度 / 距离手柄
        for k in ('show_gizmo_navigate', 'show_gizmo_tool', 'show_gizmo_object_translate',
                  'show_gizmo_object_rotate', 'show_gizmo_object_scale', 'show_gizmo_empty_image',
                  'show_gizmo_empty_force_field', 'show_gizmo_light_size', 'show_gizmo_light_look_at',
                  'show_gizmo_camera_lens', 'show_gizmo_camera_dof_distance'):
            try:
                setattr(sp, k, False)
            except Exception:
                pass
        try:
            sp.show_gizmo_context = True
        except Exception:
            pass
        for k, v in (('show_shadows', True), ('show_cavity', True), ('light', 'STUDIO'),
                     ('color_type', 'MATERIAL')):
            try:
                setattr(sp.shading, k, v)
            except Exception:
                pass
        for k in ('show_relationship_lines', 'show_cursor', 'show_object_origins', 'show_axis_x',
                  'show_axis_y', 'show_floor', 'show_text', 'show_extras', 'show_bones'):
            try:
                setattr(sp.overlay, k, False)
            except Exception:
                pass
        r3 = sp.region_3d
        r3.view_perspective = 'PERSP'
        r3.view_location = (0, 0, 1.0) if t is None else (t.matrix_world.translation.x, t.matrix_world.translation.y, 1.0)
        r3.view_rotation = Euler((math.radians(58), 0, math.radians(-32))).to_quaternion()
        r3.view_distance = overview_distance(sc, Vector(r3.view_location), r3.view_rotation)
    sp = right.spaces.active
    sp.shading.type = 'RENDERED'
    sp.overlay.show_overlays = False
    sp.show_gizmo = True                 # 只为拍摄控制条的按钮；导航、变换等手柄全关，器材手柄在相机视角下不画
    for k in ('show_gizmo_navigate', 'show_gizmo_tool', 'show_gizmo_object_translate', 'show_gizmo_object_rotate',
              'show_gizmo_object_scale', 'show_gizmo_empty_image', 'show_gizmo_empty_force_field', 'show_gizmo_light_size',
              'show_gizmo_light_look_at', 'show_gizmo_camera_lens', 'show_gizmo_camera_dof_distance'):
        try:
            setattr(sp, k, False)
        except Exception:
            pass
    if sc.camera:
        sp.region_3d.view_perspective = 'CAMERA'
    try:
        main = left or right
        with ctx.temp_override(window=win, screen=screen, area=main):
            main.spaces.active.show_region_ui = True
            main.spaces.active.show_region_toolbar = False
        if left:
            with ctx.temp_override(window=win, screen=screen, area=right):
                sp.show_region_ui = False
                sp.show_region_toolbar = False
        for r in main.regions:
            if r.type == 'UI':
                try:
                    r.active_panel_category = Panel.bl_category
                except Exception:
                    pass
    except Exception as e:
        print('photo_studio: view setup', e)
    for a in views:
        a.tag_redraw()
    bpy.app.timers.register(_fit_camera, first_interval=0.25)
    bpy.app.timers.register(_fit_camera, first_interval=2.0)   # 重场景再补一次
    return None


def _fit_camera():
    """相机画框铺满右边的视图（要等侧栏收起、界面重排之后再算）。"""
    ctx = bpy.context
    wm = ctx.window_manager
    if not wm.windows:
        return None
    win = wm.windows[0]
    views = _view_areas(win.screen)
    if not views or not win.scene.camera:
        return None
    right = views[-1]
    try:
        r3 = right.spaces.active.region_3d
        if r3.view_perspective != 'CAMERA':      # 场景大、加载慢时前一步可能没切成功，这里再确认一次
            r3.view_perspective = 'CAMERA'
        with ctx.temp_override(window=win, screen=win.screen, area=right, region=_win_region(right)):
            bpy.ops.view3d.view_center_camera()
    except Exception as e:
        print('photo_studio: fit camera', e)
    for r in views[0].regions:
        if r.type == 'UI':
            try:
                r.active_panel_category = Panel.bl_category
            except Exception:
                pass
    views[0].tag_redraw()
    right.tag_redraw()
    return None


class PS_OT_demo(Op):
    bl_idname = 'ps.demo'
    bl_label = T('Demo Studio')
    bl_description = T('Build a complete studio: backdrop, mannequin, camera and three-point lighting')

    def execute(self, ctx):
        sc = ctx.scene
        if not bpy.data.filepath:  # 新建文件里的默认方块、灯、相机
            for n, tp in (('Cube', 'MESH'), ('Light', 'LIGHT'), ('Camera', 'CAMERA')):
                o = sc.objects.get(n)
                if o and o.type == tp and S.find_root(o) is None:
                    bpy.data.objects.remove(o, do_unlink=True)
        S.clear(sc, ('LIGHT', 'CARD', 'CAMERA', 'STUDIO', 'SUBJECT'))
        S.add_studio(sc)
        S.add_subject(sc, next((k for k, _, _ in SUBJECT_ITEMS if not k.startswith('FILE:')), 'FEMALE'))
        cam = S.add_camera(sc, 0.0, 2.4, 1.45, 'A7M5', 'L85', True)
        cam.ps.frame_y = -1 / 6                 # 眼睛落在上三分线（半身人像的常规构图）
        out = S.apply_preset(sc, 'THREE')
        S.setup_render(sc)
        if out:
            select_only(ctx, out[0])
        if ctx.area and ctx.area.type == 'VIEW_3D':
            bpy.ops.ps.view()
        return {'FINISHED'}


# ───────────── 面板 ─────────────
class Panel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Catchlight'        # 产品名，各语言都不翻译


def _stepper(layout, ob, prop, delta, **kw):
    """ [−] 数值 [+] """
    row = layout.row(align=True)
    op = row.operator('ps.nudge', text='', icon='REMOVE')
    op.name, op.prop, op.delta = ob.name, prop, -delta
    row.prop(ob.ps, prop, **kw)
    op = row.operator('ps.nudge', text='', icon='ADD')
    op.name, op.prop, op.delta = ob.name, prop, delta


def _section(layout, idname, text, icon='NONE', closed=False):
    header, body = layout.panel(idname, default_closed=closed)
    header.label(text=text, icon=icon)
    return body


def _placement(layout, ob, idname):
    body = _section(layout, idname, T('Position'), 'ORIENTATION_GIMBAL')
    if body is None:
        return
    p = ob.ps
    col = body.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    col.prop(p, 'azimuth')
    col.prop(p, 'distance')
    _stepper(col, ob, 'height', 0.1)
    if p.kind != 'CAMERA':
        col.prop(p, 'stand')
        if p.stand == 'CSTAND':
            col.prop(p, 'boom')
    col = body.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    col.prop(p, 'aim')
    if not p.aim:
        col.prop(p, 'tilt')
        col.prop(p, 'pan')


def _meter_text(o, sc):
    """测光值 + 相对相机光圈差几档。"""
    f = S.meter(o, sc)
    cam = S.camera_root(sc)
    txt = S.fstop_text(f)
    if cam and f > 0:
        d = 2 * math.log2(f / cam.ps.fstop)
        txt += '  %+.1f' % d if abs(d) >= 0.05 else '  ±0'
    return txt


def _swatches(layout, data, prop, keys, prefix, columns=10):
    grid = layout.grid_flow(row_major=True, columns=columns, even_columns=True, even_rows=True, align=True)
    for k in keys:
        grid.prop_enum(data, prop, k, text='')


def _rig_kind(ctx):
    r = active_root(ctx)
    return r, (r.ps.kind if r is not None else '')


def _placement_body(lay, ob):
    p = ob.ps
    col = lay.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    col.prop(p, 'azimuth')
    col.prop(p, 'distance')
    _stepper(col, ob, 'height', 0.1)
    if p.kind != 'CAMERA':
        col.prop(p, 'stand')
        if p.stand == 'CSTAND':
            col.prop(p, 'boom')
    col = lay.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    col.prop(p, 'aim')
    if not p.aim:
        col.prop(p, 'tilt')
        col.prop(p, 'pan')


class PS_MT_shapers(bpy.types.Menu):
    """控光工具库：按类别分栏（旗板、黑网、反光板、泡沫板 / KT 板、柔光、玻璃 / 亚克力、布景），带缩略图。"""
    bl_idname = 'PS_MT_shapers'
    bl_label = T('Shaper')

    def draw(self, ctx):
        row = self.layout.row()
        for cat in CARD_CATS:
            col = row.column()
            col.label(text=T(CARD_CAT_NAMES.get(cat, cat)))
            for k, cd in CARDS.items():
                if cd['cat'] == cat:
                    col.operator('ps.add_card', text=T(cd['name']), icon_value=icons.icon('cd_' + k)).card = k


CARD_CAT_NAMES = {'Flag': 'Flags', 'Net': 'Nets', 'Reflector': 'Reflectors', 'Board': 'Boards',
                  'Diffusion': 'Diffusion', 'Glass': 'Glass & Acrylic', 'Set': 'Set'}


class PS_MT_more(bpy.types.Menu):
    bl_idname = 'PS_MT_more'
    bl_label = T('More')

    def draw(self, ctx):
        lay = self.layout
        lay.operator('ps.demo', icon='SCENE')
        lay.operator('ps.view', icon='WINDOW')
        lay.separator()
        lay.operator('ps.render', icon='RENDER_STILL')
        lay.operator('ps.setplan', icon='DOCUMENTS')
        lay.operator('ps.render_video', icon='RENDER_ANIMATION')
        lay.separator()
        lay.operator('ps.assets', icon='ASSET_MANAGER')
        lay.operator('ps.import_model', icon='IMPORT')


# 1 ─ 摄影棚：取景方式 + 拍摄，其余收进「更多」
class PS_PT_studio(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_studio'
    bl_label = T('Studio')
    bl_order = 0

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        if not S.roots(sc, 'LIGHT') and not S.roots(sc, 'CAMERA'):
            row = lay.row()
            row.scale_y = 1.5
            row.operator('ps.demo', icon='SCENE')
        col = lay.column(align=True)
        row = col.row(align=True)
        row.scale_y = 1.25
        cam_on = preview_is_camera(ctx)
        op = row.operator('ps.preview_mode', text=T('Camera'), icon='CAMERA_DATA', depress=cam_on)
        op.mode = 'CAMERA'
        op = row.operator('ps.preview_mode', text=T('Free'), icon='VIEW3D', depress=not cam_on)
        op.mode = 'FREE'
        row = col.row(align=True)
        row.scale_y = 1.25
        row.operator('ps.shoot', icon='RESTRICT_RENDER_OFF')
        row.prop(sc.ps, 'capture_bar', text='', icon='CAMERA_STEREO')
        row.menu('PS_MT_more', text='', icon='DOWNARROW_HLT')


class PS_PT_setups(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_setups'
    bl_label = T('Setups')
    bl_parent_id = 'PS_PT_studio'
    bl_order = 1
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        row = lay.row(align=True)
        row.prop(sc.ps, 'setup_name', text='')
        row.operator('ps.setup_save', text='', icon='ADD')
        cur = sc.get('ps_setup_current', '')
        for nm in S.setup_names(sc):
            row = lay.row(align=True)
            row.operator('ps.setup_load', text=nm, depress=(nm == cur), icon='BOOKMARKS').name = nm
            row.operator('ps.setup_delete', text='', icon='X').name = nm


# 2 ─ 添加（器材库）
class PS_PT_add(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_add'
    bl_label = T('Add')
    bl_order = 1

    def draw(self, ctx):
        lay = self.layout
        grid = lay.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
        grid.operator_menu_enum('ps.add_light', 'fixture', text=T('Light'), icon='LIGHT_AREA')
        grid.menu('PS_MT_shapers', text=T('Shaper'), icon='MESH_PLANE')
        grid.operator_menu_enum('ps.preset', 'preset', text=T('Preset'), icon='PRESET')
        grid.operator_menu_enum('ps.add_subject', 'kind', text=T('Model'), icon='OUTLINER_OB_ARMATURE')
        grid.operator('ps.import_model', text=T('Import'), icon='IMPORT')
        grid.operator('ps.target', text=T('To Stage'), icon='PIVOT_CURSOR')


# 3 ─ 灯光列表
class PS_PT_lights(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_lights'
    bl_label = T('Lights')
    bl_order = 2

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        act = active_root(ctx)
        rigs = S.roots(sc, 'LIGHT') + S.roots(sc, 'CARD')
        if not rigs:
            lay.label(text=T('Add a light or pick a preset'), icon='INFO')
            return
        col = lay.column(align=True)
        for o in rigs:
            row = col.row(align=True)
            is_light = o.ps.kind == 'LIGHT'
            row.operator('ps.select', text=o.name, depress=(o == act),
                         icon='LIGHT_AREA' if is_light else 'MESH_PLANE').name = o.name
            if is_light:
                sub = row.row(align=True)
                sub.alignment = 'RIGHT'
                sub.ui_units_x = 4.2
                sub.label(text=_meter_text(o, sc) if o.ps.enabled else '–')
                row.operator('ps.solo', text='', icon='SOLO_ON').name = o.name
                row.prop(o.ps, 'enabled', text='', icon='OUTLINER_OB_LIGHT' if o.ps.enabled else 'LIGHT')
        lr = S.lighting_ratio(sc)
        if lr:
            fmt = '%s %.0f:1  ·  %.1f %s' if lr[0] >= 1.95 else '%s %.1f:1  ·  %.1f %s'
            lay.label(text=fmt % (T('Ratio'), lr[0], lr[1], T('stops')), icon='LIGHT_HEMI')


# 4 ─ 选中的器材：只放常用参数，其余在下面的子面板（默认收起）
class PS_PT_selected(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_selected'
    bl_label = T('Selected')
    bl_order = 3

    @classmethod
    def poll(cls, ctx):
        return _rig_kind(ctx)[1] in ('LIGHT', 'CARD', 'SUBJECT', 'WINDOW', 'STUDIO')

    def draw_header(self, ctx):
        r, _ = _rig_kind(ctx)
        self.layout.label(text=r.name if r else '')

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        act, kind = _rig_kind(ctx)
        p = act.ps
        if kind == 'STUDIO':
            _backdrop_ui(lay, sc, compact=False)
            col = lay.column(align=True)
            col.use_property_split = True
            col.use_property_decorate = False
            col.prop(sc.ps, 'bd_w')
            col.prop(sc.ps, 'bd_h')
            col.prop(act, 'location', index=1, text=T('Front / Back'))
            col.prop(act, 'location', index=0, text=T('Left / Right'))
            col.prop(act, 'rotation_euler', index=2, text=T('Turn'))
            lay.operator('ps.backdrop_remove', icon='X')
            return
        if kind == 'WINDOW':
            lay.row(align=True).prop(p, 'wall', expand=True)
            col = lay.column(align=True)
            col.use_property_split = True
            col.use_property_decorate = False
            col.prop(p, 'win_w')
            col.prop(p, 'win_h')
            col.prop(p, 'sill')
            col.prop(p, 'along')
            col = lay.column(align=True)
            col.use_property_split = True
            col.use_property_decorate = False
            col.prop(p, 'win_cols')
            col.prop(p, 'win_rows')
            row = lay.row(align=True)
            row.prop(p, 'win_shape', expand=True)
            lay.prop(p, 'win_curtain', toggle=True, icon='MOD_CLOTH')
            lay.operator('ps.delete', icon='X').name = act.name
            return
        if kind == 'SUBJECT':
            col = lay.column(align=True)
            col.use_property_split = True
            col.use_property_decorate = False
            if act.type == 'ARMATURE':
                col.prop(p, 'pose')
            col.prop(act, 'rotation_euler', index=2, text=T('Turn'))
            return
        if kind == 'CARD':
            row = lay.row()
            row.template_icon_view(p, 'card', show_labels=True, scale=4.5, scale_popup=5.0)
            row.label(text=T(CARDS[p.card]['name']))
            return
        md = MODIFIERS[p.modifier]
        split = lay.split(factor=0.42)
        split.template_icon_view(p, 'modifier', show_labels=True, scale=5.2, scale_popup=5.0)
        col = split.column(align=True)
        col.prop(p, 'fixture', text='')
        col.label(text=T(md['name']))
        col.separator()
        col.label(text=S.power_text(act), icon='LIGHT_SUN')
        col = lay.column(align=True)
        sub = col.row(align=True)
        sub.scale_y = 1.3
        _stepper(sub, act, 'power', 0.1, slider=True)
        col.prop(p, 'meter_f')
        col = lay.column(align=True)
        col.prop(p, 'kelvin', slider=True)
        row = col.row(align=True)
        row.prop(p, 'gel', text='')
        if p.gel == 'CUSTOM':
            row.prop(p, 'gel_color', text='')


class PS_PT_sel_shaping(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_sel_shaping'
    bl_label = T('Shaping')
    bl_parent_id = 'PS_PT_selected'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, ctx):
        r, k = _rig_kind(ctx)
        if k != 'LIGHT':
            return False
        md = MODIFIERS[r.ps.modifier]
        return md['optic'] == 'AREA' or md['zoom'] or md['gobo']

    def draw(self, ctx):
        lay = self.layout
        r, _ = _rig_kind(ctx)
        p = r.ps
        md = MODIFIERS[p.modifier]
        col = lay.column(align=True)
        col.use_property_split = True
        col.use_property_decorate = False
        if md['optic'] == 'AREA':
            col.prop(p, 'grid')
        if md['zoom']:
            col.prop(p, 'beam', slider=True)
        if S.has_diffusion(md) or md['body'] == 'softbox':
            row = lay.row(align=True)
            if S.has_diffusion(md):
                row.prop(p, 'diff_inner', toggle=True)
                row.prop(p, 'diff_outer', toggle=True)
            if md['body'] == 'softbox':
                row.prop(p, 'horizontal', toggle=True)
        if md['gobo']:
            col = lay.column(align=True)
            col.use_property_split = True
            col.use_property_decorate = False
            col.prop(p, 'gobo')
            if p.gobo != 'NONE':
                col.prop(p, 'gobo_rot')
                col.prop(p, 'gobo_soft', slider=True)


class PS_PT_sel_position(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_sel_position'
    bl_label = T('Position')
    bl_parent_id = 'PS_PT_selected'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, ctx):
        return _rig_kind(ctx)[1] in ('LIGHT', 'CARD')

    def draw(self, ctx):
        _placement_body(self.layout, _rig_kind(ctx)[0])


# 5 ─ 相机：曝光三要素常驻，其余收起
class PS_PT_camera(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_camera'
    bl_label = T('Camera')
    bl_order = 4

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        r = S.camera_root(sc)
        if r is None:
            lay.operator('ps.add_camera', icon='ADD')
            return
        p = r.ps
        col = lay.column(align=True)
        row = col.row(align=True)
        row.prop(p, 'body', text='')
        row.operator('ps.select', text='', icon='RESTRICT_SELECT_OFF', depress=(active_root(ctx) == r)).name = r.name
        row = col.row(align=True)
        row.prop(p, 'lens', text='')
        row.prop(p, 'portrait', text='', icon='ORIENTATION_VIEW' if p.portrait else 'ARROW_LEFTRIGHT', toggle=True)
        row = col.row(align=True)
        row.prop(p, 'aspect', expand=True)
        col.prop(p, 'focal')
        col = lay.column(align=True)
        for prop in ('f_sel', 'ss_sel', 'iso_sel'):
            row = col.row(align=True)
            row.scale_y = 1.15
            op = row.operator('ps.stop', text='', icon='TRIA_LEFT')
            op.prop, op.delta = prop, -1
            row.prop(p, prop, text='')
            op = row.operator('ps.stop', text='', icon='TRIA_RIGHT')
            op.prop, op.delta = prop, 1
        row = lay.row()
        row.label(text='EV %.1f' % S.exposure_value(sc), icon='LIGHT_SUN')
        hss = S.hss_factor(sc)
        if hss < 0.999:
            row.label(text='HSS %.1f' % math.log2(hss), icon='ERROR')


def _cam_poll(ctx):
    return S.camera_root(ctx.scene) is not None


class PS_PT_cam_more(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_cam_more'
    bl_label = T('White Balance & Position')
    bl_parent_id = 'PS_PT_camera'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, ctx):
        return _cam_poll(ctx)

    def draw(self, ctx):
        r = S.camera_root(ctx.scene)
        self.layout.prop(r.ps, 'wb', slider=True)
        _placement_body(self.layout, r)


class PS_PT_cam_framing(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_cam_framing'
    bl_label = T('Framing')
    bl_parent_id = 'PS_PT_camera'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, ctx):
        return _cam_poll(ctx)

    def draw(self, ctx):
        lay = self.layout
        s = ctx.scene.ps
        col = lay.column(align=True)
        col.use_property_split = True
        col.use_property_decorate = False
        col.prop(s, 'guides')
        col.prop(s, 'crop')
        r = S.camera_root(ctx.scene)
        if r:
            row = lay.row(align=True)
            row.prop(r.ps, 'frame_y', slider=True)
            op = row.operator('ps.nudge', text='', icon='EVENT_T')
            op.name, op.prop, op.delta = r.name, 'frame_y', -1 / 6 - r.ps.frame_y
        row = lay.row(align=True)
        row.prop(s, 'histogram', toggle=True, icon='SEQ_HISTOGRAM')
        if s.histogram:
            row.operator('ps.test_shot', text='', icon='FILE_REFRESH')
        row.prop(s, 'false_color', toggle=True, icon='COLOR')


class PS_PT_cam_move(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_cam_move'
    bl_label = T('Camera Move')
    bl_parent_id = 'PS_PT_camera'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, ctx):
        return _cam_poll(ctx)

    def draw(self, ctx):
        lay = self.layout
        s = ctx.scene.ps
        col = lay.column(align=True)
        col.row(align=True).prop(s, 'move', expand=True)
        row = col.row(align=True)
        row.prop(s, 'move_amount')
        row.prop(s, 'move_seconds')
        row = lay.row(align=True)
        row.operator('ps.camera_move', icon='KEYFRAME_HLT')
        row.operator('screen.animation_play', text='', icon='PAUSE' if ctx.screen.is_animation_playing else 'PLAY')
        row.operator('ps.camera_move_clear', text='', icon='X')
        lay.operator('ps.render_video', icon='RENDER_ANIMATION')


# 6 ─ 背景与环境：整块默认收起
def _backdrop_ui(lay, sc, compact=True):
    s = sc.ps
    row = lay.row(align=True)
    row.prop(s, 'backdrop', expand=True)
    if not S.roots(sc, 'STUDIO'):
        lay.operator('ps.add_studio', icon='ADD')
    if s.backdrop in ('PAPER', 'CYC'):
        _swatches(lay, s, 'paper', PAPERS.keys(), 'pp_')
        row = lay.row(align=True)
        row.label(text=T(PAPERS[s.paper][0]))
        if s.paper == 'CUSTOM':
            row.prop(s, 'paper_color', text='')
    elif s.backdrop == 'FABRIC':
        _swatches(lay, s, 'fabric', FABRICS.keys(), 'fb_')
        lay.label(text=T(FABRICS[s.fabric][0]))
    elif s.backdrop == 'TEXTURE':
        row = lay.row()
        row.template_icon_view(s, 'bd_tex', show_labels=True, scale=4.0, scale_popup=4.0)
        row.label(text=T(BACKDROP_TEX[s.bd_tex][0]))
    if compact and s.backdrop in ('PAPER', 'FABRIC', 'TEXTURE'):
        lay.row(align=True).prop(s, 'width', expand=True)


class PS_PT_set(Panel, bpy.types.Panel):
    bl_idname = 'PS_PT_set'
    bl_label = T('Backdrop & Environment')
    bl_order = 5
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        s = sc.ps
        row = lay.row(align=True)
        row.scale_y = 1.15
        row.prop(s, 'room_on', toggle=True, icon='HOME')
        if s.room_on:
            lay.row(align=True).prop(s, 'room_size', expand=True)
            lay.prop(s, 'room_height', slider=False)
            row = lay.row(align=True)
            row.template_icon_view(s, 'room_style', show_labels=True, scale=3.0, scale_popup=4.0)
            col = row.column(align=True)
            col.label(text=T(room.ROOM_STYLES[s.room_style]['name']))
            col.prop(s, 'room_ceiling', toggle=True)
            sub = col.column(align=True)
            sub.active = s.room_ceiling
            sub.prop(s, 'room_skylight', toggle=True)
            col.prop(s, 'room_cove', toggle=True)
            col.prop(s, 'room_mouldings', toggle=True)
            row = lay.row(align=True)
            row.operator_menu_enum('ps.add_window', 'wall', text=T('Add Window'), icon='ADD')
            wins = S.roots(sc, 'WINDOW')
            if wins:
                col = lay.column(align=True)
                act = active_root(ctx)
                for wnd in wins:
                    row = col.row(align=True)
                    row.operator('ps.select', text='%s · %s' % (wnd.name, T(room.WALLS[wnd.ps.wall])), depress=(wnd == act),
                                 icon='MOD_LATTICE').name = wnd.name
                    row.operator('ps.delete', text='', icon='X').name = wnd.name
            lay.separator()
        _backdrop_ui(lay, sc)
        lay.separator()
        lay.row(align=True).prop(s, 'env', expand=True)
        col = lay.column(align=True)
        if s.env == 'STUDIO':
            col.prop(s, 'ambient', slider=True)
        else:
            if s.env == 'HDRI':
                col.prop(s, 'hdri', text='')
            else:
                col.prop(s, 'sun_place', toggle=True, icon='WORLD')
                if s.sun_place:
                    col.prop(s, 'city', text='')
                    row = col.row(align=True)
                    row.prop(s, 'month')
                    row.prop(s, 'day')
                    col.prop(s, 'hour', slider=True)
                    col.prop(s, 'north')
                else:
                    col.prop(s, 'sun_elev', slider=True)
            if not (s.env == 'SKY' and s.sun_place):
                col.prop(s, 'sun_rot')
            col.prop(s, 'env_gain')
        col.prop(s, 'haze', slider=True)


class PSPrefs(bpy.types.AddonPreferences):
    bl_idname = __package__
    lang: EnumProperty(name=T('Language'), items=[
        ('AUTO', T('Follow System'), ''), ('en', 'English', ''), ('zh_HANS', '简体中文', ''),
        ('zh_HANT', '繁體中文', ''), ('ja', '日本語', ''), ('ko', '한국어', ''), ('de', 'Deutsch', ''),
        ('fr', 'Français', ''), ('es', 'Español', '')], default='AUTO',
        update=lambda self, ctx: save_lang(self.lang))

    def draw(self, ctx):
        row = self.layout.row()
        row.prop(self, 'lang')
        row.label(text=T('Restart Blender to apply'))


# ───────────── 点到灯的任何零件都选中整盏灯 ─────────────
_owner = object()


def _on_active():
    bpy.app.timers.register(refresh_hint, first_interval=0.01)
    try:
        ctx = bpy.context
        ob = ctx.view_layer.objects.active
        if ob is None or not ob.get('ps_part'):
            return
        root = S.find_root(ob)
        if root is None or root == ob:
            return
        root.select_set(True)
        ctx.view_layer.objects.active = root
    except Exception:
        pass


HINTS = {
    'LIGHT': [('MOUSE_LMB_DRAG', 'Teal arrows: orbit / distance'), ('MOUSE_LMB_DRAG', 'White arrows: pan / tilt'),
              ('MOUSE_LMB_DRAG', 'Yellow wedge: power, drag up / down'), ('MOUSE_LMB_DRAG', 'Purple arrow: height'),
              ('EVENT_SHIFT', 'Fine'), ('EVENT_G', 'Move'), ('MOUSE_RMB', 'More')],
    'CARD': [('MOUSE_LMB_DRAG', 'Teal arrows: orbit / distance'), ('MOUSE_LMB_DRAG', 'White arrows: pan / tilt'),
             ('MOUSE_LMB_DRAG', 'Purple arrow: height'), ('EVENT_SHIFT', 'Fine'), ('EVENT_G', 'Move'), ('MOUSE_RMB', 'More')],
    'CAMERA': [('MOUSE_LMB_DRAG', 'Teal arrows: orbit / distance'), ('MOUSE_LMB_DRAG', 'White arrows: pan / tilt'),
               ('MOUSE_LMB_DRAG', 'Purple arrow: height'), ('EVENT_NDOF_BUTTON_MENU', 'Numpad 0: camera view')],
    'WINDOW': [('MOUSE_LMB_DRAG', 'White arrows: width / height'), ('MOUSE_LMB_DRAG', 'Purple arrow: sill height'),
               ('MOUSE_LMB_DRAG', 'Teal arrow: slide along the wall'), ('EVENT_X', 'Delete')],
    'STUDIO': [('MOUSE_LMB_DRAG', 'White arrows: width / height'), ('MOUSE_LMB_DRAG', 'Teal arrows: front-back / left-right'),
               ('EVENT_G', 'Move'), ('EVENT_R', 'Turn')],
    'SUBJECT': [('EVENT_G', 'Move'), ('EVENT_R', 'Turn'), ('MOUSE_RMB', 'Set as Subject')],
}
_hint_on = [False]


def _draw_hint(kind):
    def draw(header, context):
        row = header.layout.row(align=True)
        for icon, text in HINTS[kind]:
            try:
                row.label(text=T(text), icon=icon)
            except Exception:
                row.label(text=T(text))
            row.separator(factor=1.6)
    return draw


_hint_fns = {}          # 每种器材一个固定的绘制函数（必须正好 (header, context) 两个参数，多一个带默认值的参数 Blender 就崩）
_hint_kind = [None]     # 当前状态栏显示的是哪种；None = 需要重设（比如拖完手柄状态栏还是拖动时的文字）


def _hint_later():
    refresh_hint()
    return None


def refresh_hint():
    """状态栏（左下角）提示：选中什么器材，就告诉你能拖哪个箭头做什么。"""
    try:
        ctx = bpy.context
        ws = ctx.workspace
        r = S.find_root(ctx.view_layer.objects.active)
        kind = r.ps.kind if r is not None else ''
        if kind in HINTS:
            if _hint_kind[0] != kind:
                fn = _hint_fns.get(kind)
                if fn is None:
                    fn = _hint_fns[kind] = _draw_hint(kind)
                ws.status_text_set(fn)
                _hint_kind[0] = kind
            _hint_on[0] = True
        elif _hint_on[0]:
            ws.status_text_set(None)
            _hint_on[0] = False
            _hint_kind[0] = ''
    except Exception:
        pass


def subscribe():
    bpy.msgbus.clear_by_owner(_owner)
    bpy.msgbus.subscribe_rna(key=(bpy.types.LayerObjects, 'active'), owner=_owner, args=(),
                             notify=_on_active)


_focus_due = [0.0]


def _focus_timer():
    """拖动停下 0.25 秒后才对焦：打射线、改对焦距离都不在拖动的每一帧里做，预览不会被反复打断。"""
    import time
    wait = _focus_due[0] - time.time()
    if wait > 0:
        return wait
    _focus_due[0] = 0.0
    try:
        sc = bpy.context.scene
        if sc:
            S.update_focus(sc)
    except Exception:
        pass
    return None


@bpy.app.handlers.persistent
def _on_depsgraph(scene, depsgraph=None):
    """相机、主体或灯动了：0.25 秒后重新对焦到主体表面。"""
    import time
    if depsgraph is not None:
        hit = False
        for u in depsgraph.updates:
            idd = u.id
            if isinstance(idd, bpy.types.Object) and u.is_updated_transform:
                hit = True
                break
            if isinstance(idd, bpy.types.Camera):
                return          # 只是对焦距离 / 镜头参数变了，不用重新对焦（也避免自己触发自己）
        if not hit:
            return
    first = _focus_due[0] == 0.0
    _focus_due[0] = time.time() + 0.25
    if first and not bpy.app.timers.is_registered(_focus_timer):
        bpy.app.timers.register(_focus_timer, first_interval=0.25)


ASSET_ROOT = '/Volumes/T7 Shield/'
ASSET_DIRS = ('Blender素材库',)


@bpy.app.handlers.persistent
def fix_asset_paths(*_):
    """素材库（T7）里的贴图一律用绝对路径：.blend 挪到别处、拍摄快照存到别的文件夹时贴图不会丢（丢了就是粉红色）。
    打开文件时把已经坏掉的相对路径也修回来。"""
    n = 0
    for img in bpy.data.images:
        fp = img.filepath
        if not fp or img.packed_file:
            continue
        for key in ASSET_DIRS:
            if key in fp:
                good = ASSET_ROOT + fp[fp.index(key):]
                if fp != good and os.path.exists(good):
                    img.filepath = good
                    n += 1
                break
    return n


def _auto_layout():
    """打开带摄影棚的文件时自动摆成两个视图：左边布光总览，右边相机取景（用户要求：一打开就是这样，不用自己点）。
    已经有两个以上 3D 视图就不动（尊重用户自己摆的布局）。"""
    try:
        wm = bpy.context.window_manager
        if not wm.windows:
            return None
        win = wm.windows[0]
        sc = win.scene
        if S.camera_root(sc) is None or len(_view_areas(win.screen)) != 1:
            return None
        a = _view_areas(win.screen)[0]
        with bpy.context.temp_override(window=win, screen=win.screen, area=a, region=_win_region(a)):
            bpy.ops.ps.view()
    except Exception as e:
        print('photo_studio: auto layout', e)
    return None


def _fix_clip():
    """旧文件：把相机的近裁剪面放到镜头前端之外（见 studio.refresh_camera）。"""
    try:
        for sc in bpy.data.scenes:
            for r in S.roots(sc, 'CAMERA'):
                S.refresh_camera(r, sc, geometry=False)
    except Exception as e:
        print('photo_studio: clip', e)
    return None


def _split_floor():
    """旧文件里地面和背景纸是同一个对象（拖背景纸地面跟着动）：打开时重建成两个对象。"""
    try:
        for sc in bpy.data.scenes:
            st = S.roots(sc, 'STUDIO')
            if st and not sc.ps.room_on and not any(o.get('ps_floor') for o in sc.objects):
                vl = sc.view_layers[0]
                was_active = vl.objects.active in st
                root = S.add_studio(sc)
                if was_active and not root.hide_select:
                    vl.objects.active = root
                    root.select_set(True, view_layer=vl)
    except Exception as e:
        print('photo_studio: split floor', e)
    return None


@bpy.app.handlers.persistent
def _on_load(*_):
    fix_asset_paths()
    bpy.app.timers.register(_split_floor, first_interval=0.3)
    bpy.app.timers.register(_fix_clip, first_interval=0.35)
    bpy.app.timers.register(_auto_layout, first_interval=0.6)
    subscribe()
    _hint_kind[0] = None                         # 打开文件时已经选中的器材，也要在状态栏显示它的手柄提示
    bpy.app.timers.register(_hint_later, first_interval=0.8)
    try:
        shoot.resume(bpy.context.scene)          # 上次没渲完的照片接着渲
    except Exception as e:
        print('photo_studio: resume shots', e)
    import time
    _focus_due[0] = time.time() + 0.5        # 打开文件后对一次焦
    if not bpy.app.timers.is_registered(_focus_timer):
        bpy.app.timers.register(_focus_timer, first_interval=0.6)


CLASSES = (PSPrefs, PSObject, PSScene, PS_OT_add_light, PS_OT_add_card, PS_OT_add_camera, PS_OT_add_studio,
           PS_OT_add_subject, PS_OT_preset, PS_OT_target, PS_OT_import, PS_OT_assets, PS_OT_select, PS_OT_delete, PS_OT_solo,
           PS_OT_nudge, PS_OT_render, PS_OT_toggle, PS_OT_backdrop_remove, PS_OT_add_window, PS_OT_preview_mode, PS_OT_setup_save, PS_OT_setup_load, PS_OT_setup_delete, PS_OT_duplicate, PS_OT_aim_toggle, PS_OT_context_menu, PS_OT_set_subject, PS_OT_stop, PS_OT_aspect, PS_OT_test_shot, PS_OT_move, PS_OT_move_clear, PS_OT_render_video, PS_OT_setplan, PS_OT_cam_nav, PS_OT_view, gizmos.PS_GT_arc, gizmos.PS_GT_level, gizmos.PS_GT_rbtn, gizmos.PS_GGT_rig, gizmos.PS_GGT_rigbtn, gizmos.PS_GGT_window, gizmos.PS_GGT_backdrop, capture.PS_GT_hit, capture.PS_GGT_capture, PS_OT_demo, PS_MT_shapers, PS_MT_more, PS_PT_studio, PS_PT_setups, PS_PT_add, PS_PT_lights,
           PS_PT_selected, PS_PT_sel_shaping, PS_PT_sel_position, PS_PT_camera, PS_PT_cam_more, PS_PT_cam_framing,
           PS_PT_cam_move, PS_PT_set)


def register():
    icons.load()
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Object.ps = PointerProperty(type=PSObject)
    bpy.types.Scene.ps = PointerProperty(type=PSScene)
    bpy.app.handlers.load_post.append(_on_load)
    bpy.app.handlers.save_pre.append(fix_asset_paths)
    bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph)
    subscribe()
    overlay.register()
    gizmos.register()
    capture.register()
    for c in shoot.CLASSES:
        bpy.utils.register_class(c)
    bpy.types.VIEW3D_MT_object_context_menu.append(_context_menu)
    _register_keymap()


def unregister():
    _unregister_keymap()
    bpy.types.VIEW3D_MT_object_context_menu.remove(_context_menu)
    for c in reversed(shoot.CLASSES):
        bpy.utils.unregister_class(c)
    overlay.unregister()
    gizmos.unregister()
    capture.unregister()
    bpy.msgbus.clear_by_owner(_owner)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    if fix_asset_paths in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(fix_asset_paths)
    if _on_depsgraph in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph)
    del bpy.types.Scene.ps
    del bpy.types.Object.ps
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    icons.unload()
