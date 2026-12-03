# 在 Blender 界面里打开演示场景后执行：切成“左布光总览 + 右相机实时预览”，并存回文件。
#   Blender 演示场景.blend --python 工具/打开演示.py
import bpy
def go():
    win = bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), None)
    if area is None:
        return None
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        bpy.ops.ps.view()
    bpy.app.timers.register(save, first_interval=1.5)
    return None
def save():
    if bpy.data.filepath:
        bpy.ops.wm.save_mainfile()
    return None
bpy.app.timers.register(go, first_interval=1.0)
