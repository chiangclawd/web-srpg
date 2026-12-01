# 看一個模型長什麼樣：從幾個角度各算一張，印出它的大小。
# blender -b --factory-startup -P scripts/art/cutscene/view.py -- <model.glb> <out-prefix> [yaw 角度...]
import math
import os
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
glb, out = os.path.abspath(args[0]), os.path.abspath(args[1])
yaws = [float(a) for a in args[2:]] or [20, 110, 200, 290]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
lo = Vector((1e9, 1e9, 1e9))
hi = -lo
tris = 0
for o in meshes:
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w))
        hi = Vector(map(max, hi, w))
size = hi - lo
mid = (lo + hi) / 2
print('MODEL tris %d size x %.2f y %.2f z %.2f min (%.2f, %.2f, %.2f)' % (tris, size.x, size.y, size.z, lo.x, lo.y, lo.z))

world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.5, 0.55, 0.62, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
scene.collection.objects.link(sun)
sun.data.energy = 3
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 50
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 560, 420
r = max(size) * 1.9
for i, yaw in enumerate(yaws):
    a = math.radians(yaw)
    cam.location = mid + Vector((math.sin(a) * r, -math.cos(a) * r, r * 0.32))
    cam.rotation_euler = (mid - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sun.rotation_euler = (math.radians(50), 0, a + math.radians(30))
    scene.render.filepath = '%s_%d.png' % (out, i)
    bpy.ops.render.render(write_still=True)
print('DONE')
