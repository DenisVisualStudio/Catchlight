# 后台测试用：--factory-startup 启动的 Blender 没有启用任何 GPU 设备，Cycles 会悄悄退回 CPU 渲染（风扇狂转）。
# 测试脚本在 read_factory_settings 之后调一次 enable() 打开 Metal GPU。只改这一次进程里的设置，不保存。
import bpy


def enable():
    try:
        cp = bpy.context.preferences.addons['cycles'].preferences
        cp.compute_device_type = 'METAL'
        cp.get_devices()
        used = []
        for d in cp.devices:
            d.use = d.type != 'CPU'
            if d.use:
                used.append(d.name)
        print('GPU', used)
        return bool(used)
    except Exception as e:
        print('GPU not available', e)
        return False
