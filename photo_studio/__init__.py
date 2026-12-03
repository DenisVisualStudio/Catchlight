# Catchlight（原名 Photo Studio，包名仍是 photo_studio）—— 把 Blender 变成拟真摄影棚（灯具、附件、背景纸、相机，Cycles 实时预览）。
from . import ui


def register():
    ui.register()


def unregister():
    ui.unregister()
