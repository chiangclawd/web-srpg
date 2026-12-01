# 把綁好骨架的 GLB 還原成沒有骨架的模型（靜止姿勢、貼圖留著），拿去重新綁骨架用。
# blender -b --factory-startup -P strip_rig.py -- <rigged.glb> <out.glb>
import os
import sys

import bpy

src, dst = (os.path.abspath(p) for p in sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = []
for o in list(bpy.data.objects):
    if o.type == 'MESH' and not o.name.startswith('Icosphere'):
        world = o.matrix_world.copy()
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        o.vertex_groups.clear()
        o.parent = None
        o.matrix_world = world
        meshes.append(o)
for o in list(bpy.data.objects):
    if o not in meshes:
        bpy.data.objects.remove(o)
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_skins=False, export_animations=False, export_yup=True)
tris = sum(len(o.data.polygons) for o in meshes)
print('STRIPPED meshes %d faces %d size %d bytes' % (len(meshes), tris, os.path.getsize(dst)))
