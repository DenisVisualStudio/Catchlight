# 透光材料实测：点光源 3 米外照灰卡，灰卡前 0.3 米放一块 3×3 米的材料（相机看不见它，但它照样挡光 / 散光），
# 量有材料和没材料时灰卡亮度，换算成减光档数，和厂家公布值对比。
#   Blender -b --factory-startup -P 测试/diffusion.py
import bpy, sys, os, math, tempfile
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '测试'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import psgpu; psgpu.enable()
import numpy as np
import photo_studio; photo_studio.register()
from photo_studio import studio as S
from photo_studio.data import DIFFUSERS
sc = bpy.context.scene
S.setup_render(sc); sc.cycles.samples = int(os.environ.get('PS_SAMPLES', 256)); sc.cycles.use_denoising = False
sc.cycles.use_adaptive_sampling = False
sc.cycles.max_bounces = 12; sc.cycles.diffuse_bounces = 6; sc.cycles.transmission_bounces = 12; sc.cycles.transparent_max_bounces = 32
S.get_target(sc).location = (0, 0, 1.5); sc.ps.ambient = 0.0; S.apply_world(sc)
bpy.ops.mesh.primitive_plane_add(size=0.4, location=(0, 0, 1.5), rotation=(math.radians(90), 0, 0))
card = bpy.context.object
m = bpy.data.materials.new('g'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.18, 0.18, 0.18, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
card.data.materials.append(m)
S.add_light(sc, 'AD600PRO', 'STD', 'NONE', 0.0, 3.0, 1.5, f=8.0)       # 正前方 3 米（−Y 方向）
bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0, -0.3, 1.5), rotation=(math.radians(90), 0, 0))
panel = bpy.context.object
panel.visible_camera = False
c = bpy.data.objects.new('mcam', bpy.data.cameras.new('mcam')); sc.collection.objects.link(c)
c.location = (0.0, -0.25, 1.5); c.rotation_euler = (math.radians(90), 0, 0); c.data.lens = 50
c.location = (0, -0.6, 1.5)
sc.camera = c
sc.render.resolution_x = sc.render.resolution_y = 64; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'OPEN_EXR'
out = os.path.join(tempfile.gettempdir(), 'ps_dif.exr')
def meas():
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(out, check_existing=False); w, h = im.size
    a = np.array(im.pixels[:]).reshape(h, w, 4); v = float(a[h//2-6:h//2+6, w//2-6:w//2+6, 1].mean()); bpy.data.images.remove(im)
    return v
panel.hide_render = True
base = meas()
panel.hide_render = False
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(DIFFUSERS)
rows = []
for k in only:
    panel.data.materials.clear(); panel.data.materials.append(S.material('dif_' + k))
    v = meas()
    got = math.log2(base / max(v, 1e-9))
    want = DIFFUSERS[k][1]
    rows.append((k, want, got))
    print('DIF %-9s %-34s 厂家 %.2f 档   实测 %.2f 档   差 %+.2f' % (k, DIFFUSERS[k][0], want, got, got - want), flush=True)
print('DIFMAX %.2f' % max(abs(g - w) for _, w, g in rows))
