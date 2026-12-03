# 拍摄队列：按快门 = 拍一张，排进后台出片，不打断布光（参考 Capture One / Lightroom 联机拍摄的 Session）。
#   1. 按下：取景画面闪一下、张数 +1；把这一刻的场景另存一份快照（.jobs/DSC_0001.blend）和参数（DSC_0001.json）。
#   2. 后台：另起一个 Blender 进程（-b --factory-startup），一次只渲一张，渲完写 DSC_0001.jpg（或 16 位 TIFF）+ 缩略图。
#   3. 出片时实时预览按设置降低采样 / 暂停 / 不变，队列空了自动恢复。
#   4. 胶片条（capture.py 画）和侧栏「拍摄」面板：看大图、恢复这张的布光、标星、在 Finder 里显示、删除（挪进 .deleted，可找回）。
# 拍摄记录存在场景属性 scene['ps_shots']（JSON 列表），跟着 .blend 走；关掉 Blender 时正在渲的那张照样渲完，下次打开会认出来。
import datetime
import json
import os
import re
import shutil
import subprocess
import threading
import time

import bpy
from bpy.props import StringProperty

from . import studio as S
from .data import BODIES, LENSES
from .i18n import T

JOB_SCRIPT = os.path.join(os.path.dirname(__file__), 'bin', 'render_job.py')
T7 = '/Volumes/T7 Shield'
FLASH = 0.22                 # 快门闪白持续秒数

_queue = []                  # 等着渲的照片名（DSC_0001 …），按顺序
_job = {}                    # 正在渲的：name, proc, progress(0..1), started
_flash = [0.0]
_viewport = {}               # 出片期间改过的预览设置，队列空了还原


# ───────────── 拍摄记录 ─────────────
def shots(scene):
    try:
        return json.loads(scene.get('ps_shots', '[]'))
    except Exception:
        return []


def _store(scene, lst):
    scene['ps_shots'] = json.dumps(lst, ensure_ascii=False)


def _update(scene, name, **kw):
    lst = shots(scene)
    for s in lst:
        if s['name'] == name:
            s.update(kw)
    _store(scene, lst)


def find(scene, name):
    return next((s for s in shots(scene) if s['name'] == name), None)


def session_dir(scene):
    """这次拍摄的文件夹：面板里指定的，或默认 T7「Blender摄影棚拍摄/日期」（作者自己的盘；别人电脑上是「图片/Catchlight/日期」）。"""
    d = bpy.path.abspath(scene.ps.session_dir) if scene.ps.session_dir else ''
    if not d:
        root = os.path.join(T7, 'Blender摄影棚拍摄') if os.path.isdir(T7) else os.path.expanduser('~/Pictures/Catchlight')
        d = os.path.join(root, datetime.date.today().isoformat())
    os.makedirs(os.path.join(d, '.jobs'), exist_ok=True)
    return d


def _next_number(scene, folder):
    n = scene.get('ps_shot_n', 0)
    try:
        for f in os.listdir(folder):                       # 同一个文件夹里已有的编号不覆盖
            m = re.match(r'DSC_(\d+)\.', f)
            if m:
                n = max(n, int(m.group(1)))
        for f in os.listdir(os.path.join(folder, '.jobs')):
            m = re.match(r'DSC_(\d+)\.', f)
            if m:
                n = max(n, int(m.group(1)))
    except Exception:
        pass
    return n + 1


def _meta(scene):
    """像 EXIF 一样记下这张照片的拍摄参数，另附完整布光（恢复用）。"""
    r = S.camera_root(scene)
    cam = {}
    if r:
        p = r.ps
        cam = dict(body=BODIES[p.body]['name'], lens=LENSES[p.lens]['name'], focal=round(p.focal, 1),
                   aperture=round(p.fstop, 1), shutter='1/%d' % p.shutter if p.shutter > 1 else '1"', iso=p.iso, wb=p.wb)
    lights = []
    for o in S.roots(scene, 'LIGHT'):
        p = o.ps
        lights.append(dict(name=o.name, fixture=p.fixture, modifier=p.modifier, power=round(p.power, 2),
                           kelvin=getattr(p, 'kelvin', 0), on=p.enabled))
    return dict(time=datetime.datetime.now().isoformat(timespec='seconds'), camera=cam, lights=lights,
                setup=S.setup_data(scene))


# ───────────── 按快门 ─────────────
def capture(scene):
    """拍一张：存快照、记参数、排进队列。返回照片名。"""
    folder = session_dir(scene)
    n = _next_number(scene, folder)
    scene['ps_shot_n'] = n
    name = 'DSC_%04d' % n
    ext = '.tif' if scene.ps.shot_format == 'TIFF' else '.jpg'
    jobs = os.path.join(folder, '.jobs')
    shot = dict(name=name, n=n, file=os.path.join(folder, name + ext), thumb=os.path.join(jobs, name + '_thumb.png'),
                blend=os.path.join(jobs, name + '.blend'), meta=os.path.join(folder, name + '.json'),
                fmt=scene.ps.shot_format, quality=scene.ps.shot_quality, status='QUEUED', star=0)
    S.setup_render(scene)                                   # 对焦、成片采样、降噪都按成片设置
    with open(shot['meta'], 'w', encoding='utf-8') as f:
        json.dump(_meta(scene), f, ensure_ascii=False, indent=1)
    lst = shots(scene)
    lst.append(shot)
    _store(scene, lst)
    lowered = (scene.cycles.preview_samples, scene.cycles.preview_denoising_start_sample)
    _restore_viewport_settings_for_copy(scene)
    bpy.ops.wm.save_as_mainfile(filepath=shot['blend'], copy=True, compress=False, relative_remap=True, check_existing=False)
    scene.cycles.preview_samples, scene.cycles.preview_denoising_start_sample = lowered    # 出片中降过的预览设置放回去
    _queue.append(name)
    _flash[0] = time.time()
    _ensure_timer()
    return name


def _restore_viewport_settings_for_copy(scene):
    # 快照里存原始的预览设置（出片期间降过的不要带进去）
    if 'preview_samples' in _viewport:
        scene.cycles.preview_samples = _viewport['preview_samples']
    if 'denoise_start' in _viewport:
        scene.cycles.preview_denoising_start_sample = _viewport['denoise_start']


# ───────────── 后台出片 ─────────────
def _start(scene, name):
    s = find(scene, name)
    if s is None or not os.path.exists(s['blend']):
        _update(scene, name, status='FAILED')
        return False
    cmd = [bpy.app.binary_path, '-b', '--factory-startup', s['blend'], '-P', JOB_SCRIPT, '--',
           s['file'], s['fmt'], s['quality'], s['thumb']]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                            errors='replace')
    _job.clear()
    _job.update(name=name, proc=proc, progress=0.0, started=time.time(), log=[])
    threading.Thread(target=_reader, args=(proc, _job), daemon=True).start()
    _update(scene, name, status='RENDERING')
    _lower_viewport(scene)
    return True


def _reader(proc, job):
    """后台线程：读出片进程的输出，解析 Cycles 的“Sample 64/512”算进度。"""
    pat = re.compile(r'Sample (\d+)/(\d+)')
    for line in proc.stdout:
        m = pat.search(line)
        if m:
            job['progress'] = min(0.99, int(m.group(1)) / max(1, int(m.group(2))))
        if 'PSJOB' in line or 'Error' in line:
            job['log'].append(line.strip())


def _lower_viewport(scene):
    mode = scene.ps.shot_viewport
    if mode == 'KEEP' or _viewport:
        return
    _viewport['preview_samples'] = scene.cycles.preview_samples
    _viewport['denoise_start'] = scene.cycles.preview_denoising_start_sample
    if mode == 'LOWER':
        # 少采样但马上降噪：画面干净、占显卡少（只降采样不降噪的话满屏噪点）
        scene.cycles.preview_samples = min(scene.cycles.preview_samples, 48)
        scene.cycles.preview_denoising_start_sample = 1
    else:                                                   # PAUSE：右边实时预览先换成实体显示
        paused = []
        for win in bpy.context.window_manager.windows:
            for a in win.screen.areas:
                if a.type == 'VIEW_3D' and a.spaces.active.shading.type == 'RENDERED':
                    a.spaces.active.shading.type = 'SOLID'
                    paused.append(a.spaces.active)
        _viewport['paused'] = paused


def _restore_viewport(scene):
    if not _viewport:
        return
    if 'preview_samples' in _viewport:
        scene.cycles.preview_samples = _viewport['preview_samples']
    if 'denoise_start' in _viewport:
        scene.cycles.preview_denoising_start_sample = _viewport['denoise_start']
    for sp in _viewport.get('paused', []):
        try:
            sp.shading.type = 'RENDERED'
        except Exception:
            pass
    _viewport.clear()


def busy():
    return bool(_job) or bool(_queue)


def status_text(scene):
    lst = shots(scene)
    done = len([s for s in lst if s['status'] == 'DONE'])
    waiting = len(_queue) + (1 if _job else 0)
    return done, waiting


def progress(name):
    return _job.get('progress', 0.0) if _job.get('name') == name else 0.0


def flash_alpha():
    t = time.time() - _flash[0]
    return max(0.0, 1.0 - t / FLASH) if t < FLASH else 0.0


def _redraw():
    try:
        for win in bpy.context.window_manager.windows:
            for a in win.screen.areas:
                if a.type in ('VIEW_3D', 'PROPERTIES'):
                    a.tag_redraw()
    except Exception:
        pass


def _tick():
    scene = bpy.context.scene
    if scene is None or getattr(scene, 'ps', None) is None:
        return 0.5
    if _job:
        proc = _job['proc']
        if proc.poll() is not None:
            name = _job['name']
            s = find(scene, name)
            ok = s is not None and os.path.exists(s['file'])
            _update(scene, name, status='DONE' if ok else 'FAILED')
            if ok:
                try:
                    os.remove(s['blend'])                   # 快照只在出片前用，渲完就删（布光参数在 .json 里）
                except Exception:
                    pass
            else:
                print('photo_studio: 出片失败', name, '\n'.join(_job.get('log', [])[-8:]))
            _job.clear()
            _thumb_cache.pop(s['thumb'] if s else '', None)
    if not _job and _queue:
        _start(scene, _queue.pop(0))
    if not busy():
        _restore_viewport(scene)
    _redraw()
    if flash_alpha() > 0:
        return 0.02
    return 0.3 if busy() else None


def _ensure_timer():
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=0.01)


def cancel(scene, name=None):
    """取消排队 / 正在渲的照片（name 为空 = 全部）。"""
    for nm in list(_queue):
        if name is None or nm == name:
            _queue.remove(nm)
            _update(scene, nm, status='CANCELLED')
    if _job and (name is None or _job['name'] == name):
        try:
            _job['proc'].terminate()
        except Exception:
            pass
        _update(scene, _job['name'], status='CANCELLED')
        _job.clear()
    if not busy():
        _restore_viewport(scene)


def resume(scene):
    """打开文件时：关 Blender 前渲完的标成完成，没渲完的重新排队。"""
    lst = shots(scene)
    for s in lst:
        if s['status'] in ('QUEUED', 'RENDERING'):
            if os.path.exists(s['file']):
                s['status'] = 'DONE'
            elif os.path.exists(s['blend']):
                s['status'] = 'QUEUED'
                if s['name'] not in _queue and _job.get('name') != s['name']:
                    _queue.append(s['name'])
            else:
                s['status'] = 'FAILED'
    _store(scene, lst)
    if _queue:
        _ensure_timer()


# ───────────── 缩略图（胶片条） ─────────────
_thumb_cache = {}


def thumb_texture(path):
    """缩略图 → GPU 纹理（按文件修改时间缓存）。"""
    import gpu
    try:
        mt = os.path.getmtime(path)
    except Exception:
        return None
    c = _thumb_cache.get(path)
    if c and c[0] == mt:
        return c[1]
    try:
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = 'Non-Color'      # 原样的 sRGB 值直接上屏（按 sRGB 解码会变暗）
        img.reload()
        tex = gpu.texture.from_image(img)
        _thumb_cache[path] = (mt, tex, img.size[:])
        return tex
    except Exception:
        return None


def thumb_size(path):
    c = _thumb_cache.get(path)
    return c[2] if c else (3, 2)


# ───────────── 操作 ─────────────
class PS_OT_shoot(bpy.types.Operator):
    bl_idname = 'ps.shoot'
    bl_label = T('Take Photo')
    bl_description = T('Shoot: the frame is queued and rendered in the background at full quality, so you can keep lighting')

    @classmethod
    def poll(cls, ctx):
        return ctx.scene.camera is not None

    def execute(self, ctx):
        try:
            name = capture(ctx.scene)
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        done, waiting = status_text(ctx.scene)
        self.report({'INFO'}, '%s · %s %d' % (name, T('In queue'), waiting))
        return {'FINISHED'}


def _open_image(ctx, path):
    img = bpy.data.images.load(path, check_existing=True)
    img.reload()
    for win in ctx.window_manager.windows:                  # 已有看图区就直接换图
        for a in win.screen.areas:
            if a.type == 'IMAGE_EDITOR':
                a.spaces.active.image = img
                return
    # 没有看图区：开一个新窗口，换成图像编辑器
    before = set(ctx.window_manager.windows[:])
    area = next((a for a in ctx.window.screen.areas if a.type == 'VIEW_3D'), ctx.area)
    with ctx.temp_override(area=area):
        bpy.ops.wm.window_new()
    new = [w for w in ctx.window_manager.windows if w not in before]
    if new:
        a = new[0].screen.areas[0]
        a.ui_type = 'IMAGE_EDITOR'
        a.spaces.active.image = img
        try:
            with ctx.temp_override(window=new[0], area=a, region=next(r for r in a.regions if r.type == 'WINDOW')):
                bpy.ops.image.view_all(fit_view=True)
        except Exception:
            pass


class _ShotOp(bpy.types.Operator):
    name: StringProperty()

    def shot(self, ctx):
        s = find(ctx.scene, self.name)
        if s is None:
            self.report({'WARNING'}, T('Photo not found'))
        return s


class PS_OT_shot_open(_ShotOp):
    bl_idname = 'ps.shot_open'
    bl_label = T('View Photo')
    bl_description = T('Open the photo in an image window')

    def execute(self, ctx):
        s = self.shot(ctx)
        if s is None:
            return {'CANCELLED'}
        if not os.path.exists(s['file']):
            self.report({'INFO'}, T('Still rendering'))
            return {'CANCELLED'}
        _open_image(ctx, s['file'])
        return {'FINISHED'}


class PS_OT_shot_restore(_ShotOp):
    bl_idname = 'ps.shot_restore'
    bl_label = T('Restore Lighting')
    bl_description = T('Put the lights, boards, camera and set back exactly as they were for this photo')
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        s = self.shot(ctx)
        if s is None:
            return {'CANCELLED'}
        try:
            with open(s['meta'], encoding='utf-8') as f:
                data = json.load(f)['setup']
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        S.setup_apply(ctx.scene, data)
        return {'FINISHED'}


class PS_OT_shot_star(_ShotOp):
    bl_idname = 'ps.shot_star'
    bl_label = T('Pick')
    bl_description = T('Mark this photo as a pick')

    def execute(self, ctx):
        s = self.shot(ctx)
        if s:
            _update(ctx.scene, s['name'], star=0 if s.get('star') else 1)
            _redraw()
        return {'FINISHED'}


class PS_OT_shot_reveal(_ShotOp):
    bl_idname = 'ps.shot_reveal'
    bl_label = T('Show in Finder')

    def execute(self, ctx):
        s = self.shot(ctx)
        if s is None:
            return {'CANCELLED'}
        p = s['file'] if os.path.exists(s['file']) else os.path.dirname(s['file'])
        subprocess.Popen(['open', '-R', p])
        return {'FINISHED'}


class PS_OT_shot_delete(_ShotOp):
    bl_idname = 'ps.shot_delete'
    bl_label = T('Delete Photo')
    bl_description = T('Move the photo into the .deleted folder of this session (can be recovered)')

    def execute(self, ctx):
        s = self.shot(ctx)
        if s is None:
            return {'CANCELLED'}
        cancel(ctx.scene, s['name'])
        trash = os.path.join(os.path.dirname(s['file']), '.deleted')
        os.makedirs(trash, exist_ok=True)
        for k in ('file', 'meta', 'thumb', 'blend'):
            p = s.get(k)
            if p and os.path.exists(p):
                try:
                    shutil.move(p, os.path.join(trash, os.path.basename(p)))
                except Exception:
                    pass
        _store(ctx.scene, [x for x in shots(ctx.scene) if x['name'] != s['name']])
        _redraw()
        return {'FINISHED'}


class PS_OT_shot_cancel(bpy.types.Operator):
    bl_idname = 'ps.shot_cancel'
    bl_label = T('Cancel Queue')
    bl_description = T('Stop rendering the queued photos')

    def execute(self, ctx):
        cancel(ctx.scene)
        return {'FINISHED'}


class PS_OT_session_open(bpy.types.Operator):
    bl_idname = 'ps.session_open'
    bl_label = T('Open Shoot Folder')

    def execute(self, ctx):
        subprocess.Popen(['open', session_dir(ctx.scene)])
        return {'FINISHED'}


ICON = {'QUEUED': 'SORTTIME', 'RENDERING': 'RENDER_STILL', 'DONE': 'IMAGE_DATA', 'FAILED': 'ERROR', 'CANCELLED': 'CANCEL'}


class PS_PT_shots(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Catchlight'        # 产品名，各语言都不翻译
    bl_idname = 'PS_PT_shots'
    bl_label = T('Shots')
    bl_parent_id = 'PS_PT_studio'
    bl_order = 0

    def draw_header(self, ctx):
        done, waiting = status_text(ctx.scene)
        if waiting:
            self.layout.label(text='%d · %s %d' % (done, T('In queue'), waiting))
        elif done:
            self.layout.label(text='%d' % done)

    def draw(self, ctx):
        lay = self.layout
        sc = ctx.scene
        row = lay.row(align=True)
        row.prop(sc.ps, 'shot_quality', expand=True)
        row = lay.row(align=True)
        row.prop(sc.ps, 'shot_format', text='')
        row.prop(sc.ps, 'shot_viewport', text='')
        lst = shots(sc)
        if not lst:
            lay.label(text=T('Press the shutter to shoot'), icon='INFO')
        col = lay.column(align=True)
        for s in reversed(lst[-12:]):
            row = col.row(align=True)
            st = s['status']
            txt = s['name']
            if st == 'RENDERING':
                txt += '  %d%%' % round(progress(s['name']) * 100)
            elif st == 'QUEUED':
                txt += '  ' + T('Queued')
            elif st in ('FAILED', 'CANCELLED'):
                txt += '  ' + T('Failed' if st == 'FAILED' else 'Cancelled')
            row.operator('ps.shot_open', text=txt, icon=ICON.get(st, 'IMAGE_DATA')).name = s['name']
            row.operator('ps.shot_star', text='', icon='SOLO_ON' if s.get('star') else 'SOLO_OFF', depress=bool(s.get('star'))).name = s['name']
            row.operator('ps.shot_restore', text='', icon='LIGHT').name = s['name']
            row.operator('ps.shot_reveal', text='', icon='FILE_FOLDER').name = s['name']
            row.operator('ps.shot_delete', text='', icon='X').name = s['name']
        row = lay.row(align=True)
        row.operator('ps.session_open', icon='FILE_FOLDER')
        if busy():
            row.operator('ps.shot_cancel', text='', icon='CANCEL')
        sub = lay.column()
        sub.use_property_split = True
        sub.prop(sc.ps, 'session_dir', text=T('Folder'))


CLASSES = (PS_OT_shoot, PS_OT_shot_open, PS_OT_shot_restore, PS_OT_shot_star, PS_OT_shot_reveal, PS_OT_shot_delete,
           PS_OT_shot_cancel, PS_OT_session_open, PS_PT_shots)
