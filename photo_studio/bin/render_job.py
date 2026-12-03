# 出片任务：在单独的后台 Blender 进程里渲染一张“拍下的”照片。由 shoot.py 启动，不要手动调用。
#   Blender -b --factory-startup <快照.blend> -P render_job.py -- <输出路径> <JPEG|TIFF> <FINAL|DRAFT> <缩略图路径>
# --factory-startup：不加载用户的插件（启动快、省内存）；所以这里自己打开 Metal GPU，否则 Cycles 会悄悄用 CPU。
import os
import sys

import bpy

out, fmt, quality, thumb = sys.argv[sys.argv.index('--') + 1:][:4]


def enable_gpu():
    try:
        cp = bpy.context.preferences.addons['cycles'].preferences
        cp.compute_device_type = 'METAL'
        cp.get_devices()
        used = []
        for d in cp.devices:
            d.use = d.type != 'CPU'
            if d.use:
                used.append(d.name)
        print('PSJOB GPU', used, flush=True)
        return bool(used)
    except Exception as e:
        print('PSJOB GPU not available', e, flush=True)
        return False


sc = bpy.context.scene
gpu = enable_gpu()
sc.render.engine = 'CYCLES'
sc.cycles.device = 'GPU' if gpu else 'CPU'
rd = sc.render
if quality == 'DRAFT':                      # 小样：一半尺寸、低采样，几秒出一张，挑片用
    rd.resolution_percentage = 50
    sc.cycles.samples = 96
else:
    rd.resolution_percentage = 100
rd.use_border = False
rd.use_compositing = True
im = rd.image_settings
if fmt == 'TIFF':
    im.file_format = 'TIFF'
    im.color_depth = '16'
    im.tiff_codec = 'DEFLATE'
else:
    im.file_format = 'JPEG'
    im.quality = 95
im.color_mode = 'RGB'
rd.filepath = out
rd.use_file_extension = False
print('PSJOB START', out, flush=True)
bpy.ops.render.render(write_still=True)
print('PSJOB WROTE', out, os.path.exists(out), flush=True)

# 缩略图（胶片条和侧栏用）：宽 360 像素的 PNG
try:
    img = bpy.data.images.load(out)
    w, h = img.size
    if w > 0:
        img.scale(360, max(1, round(360 * h / w)))
        img.filepath_raw = thumb
        img.file_format = 'PNG'
        img.save()
    print('PSJOB THUMB', thumb, flush=True)
except Exception as e:
    print('PSJOB THUMB FAILED', e, flush=True)
print('PSJOB DONE', flush=True)
