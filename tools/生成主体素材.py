# 从 Blender 官方 Human Base Meshes（CC0）里取出真人头像、女性、男性人体，整理成插件自带的参考主体。
#   Blender -b --factory-startup -P 工具/生成主体素材.py -- <human_base_meshes_bundle.blend>
# 输出：photo_studio/assets/subjects.blend。物体原点都在脚下（地面），眼睛等零件是子物体。
import bpy, sys, os
from mathutils import Matrix, Vector
src_path = sys.argv[-1]
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(here, 'photo_studio', 'assets', 'subjects.blend')
SETS = {
    'PS_HEAD': ('GEO-head_sculpting_realistic', ['GEO-head_sculpting_realistic.sclera.R', 'GEO-head_sculpting_realistic.sclera.L',
                                                'GEO-head_sculpting_realistic.iris.R', 'GEO-head_sculpting_realistic.iris.L']),
    'PS_FEMALE': ('GEO-body_female_realistic', ['GEO-body_female_realistic.eye.R', 'GEO-body_female_realistic.eye.L']),
    'PS_MALE': ('GEO-body_male_realistic', ['GEO-body_male_realistic.eye.R', 'GEO-body_male_realistic.eye.L']),
}
bpy.ops.wm.read_factory_settings(use_empty=True)
names = [n for main, kids in SETS.values() for n in [main] + kids]
with bpy.data.libraries.load(src_path) as (src, dst):
    dst.objects = names
sc = bpy.context.scene
for o in dst.objects:
    sc.collection.objects.link(o)
    for m in o.modifiers:
        if m.type == 'MULTIRES':
            m.levels = min(1, m.total_levels)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
keep = []
for key, (main, kids) in SETS.items():
    mo = bpy.data.objects[main]
    eyes = [bpy.data.objects[k] for k in kids if 'iris' not in k]
    eye_z = sum((e.matrix_world.translation.z for e in eyes), 0.0) / len(eyes)
    c = mo.matrix_world.translation
    if key == 'PS_HEAD':
        off = Vector((-(sum(e.matrix_world.translation.x for e in eyes) / len(eyes)), 0, 1.58 - eye_z))
        off.y = -c.y
    else:
        off = Vector((-c.x, -c.y, -c.z))
    root = None
    for name in [main] + kids:
        o = bpy.data.objects[name]
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(Matrix.Translation(off) @ o.matrix_world)
        me.materials.clear()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        n = bpy.data.objects.new(key if name == main else key + '.' + name.split('.', 1)[1], me)
        n['ps_mat'] = 'subject' if name == main else ('iris' if 'iris' in name else 'eye')
        n['ps_eye_z'] = eye_z + off.z
        if name == main:
            root = n
        else:
            n.parent = root
            n['ps_part'] = 'eye'
        keep.append(n)
        print('SUBJECT', n.name, len(me.vertices), [round(x, 3) for x in n.dimensions], round(eye_z + off.z, 3))
for o in list(sc.collection.objects):
    sc.collection.objects.unlink(o)
for o in list(bpy.data.objects):
    if o not in keep:
        bpy.data.objects.remove(o)
for o in keep:
    sc.collection.objects.link(o)
    o.use_fake_user = True
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('SAVED', out, os.path.getsize(out))
