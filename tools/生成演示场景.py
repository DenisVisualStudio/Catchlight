# 生成 演示场景.blend（背景纸 + 模特 + 相机 + 三点布光）。之后用 工具/打开演示.py 在界面里整理成布光视图。
#   Blender -b -P 工具/生成演示场景.py
import bpy, os
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module='bl_ext.user_default.photo_studio')
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0; sc.unit_settings.length_unit = 'METERS'
bpy.ops.ps.demo()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, '演示场景.blend'))
print('SAVED DEMO')
