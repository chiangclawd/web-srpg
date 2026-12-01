# 動作檔裡的每個動作套到某一台機體上各算一排圖：要用之前先看一眼姿勢對不對。
# blender -b --factory-startup -P scripts/art/cutscene/motions.py -- <綁好骨架的.glb> <動作.glb> <out-dir> [每個動作幾張=8]
# 每個動作存成 <out-dir>/<動作名稱>_<n>.png，並印出動作的長度和臀部的位移（有沒有往前走）。
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
rig, anim, out = args[0], args[1], os.path.abspath(args[2])
per = int(args[3]) if len(args) > 3 else 8
scene = lib.reset((300, 300))
found = lib.clips(anim)
new = lib.import_glb(rig)
arm = next(o for o in new if o.type == 'ARMATURE')
ad = arm.animation_data or arm.animation_data_create()
# 人形的骨架量臀部；四足的骨架沒有叫 Hips 的骨頭，量最上層的那一根
ROOT = 'Hips' if 'Hips' in arm.pose.bones else next(b.name for b in arm.pose.bones if b.parent is None)
# 綁好骨架的檔案自己帶的動作（走路、跑步）也一起看
for a in bpy.data.actions:
    found.setdefault(a.name, a)
for t in list(ad.nla_tracks):
    ad.nla_tracks.remove(t)

world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.68, 1)
bpy.ops.mesh.primitive_plane_add(size=60)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
scene.collection.objects.link(sun)
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(55), 0, math.radians(35))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 35
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8

for name, act in found.items():
    ad.action = act
    ad.action_slot = act.slots[0]
    a0, a1 = act.frame_range
    scene.frame_set(int(a0))
    bpy.context.view_layer.update()
    h0 = arm.matrix_world @ arm.pose.bones[ROOT].head
    scene.frame_set(int(a1))
    bpy.context.view_layer.update()
    h1 = arm.matrix_world @ arm.pose.bones[ROOT].head
    print('CLIP %s frames %.0f seconds %.1f hips_move (%.2f, %.2f, %.2f)' % (name, a1 - a0, (a1 - a0) / lib.FPS, h1.x - h0.x, h1.y - h0.y, h1.z - h0.z))
    safe = ''.join(c if c.isalnum() else '_' for c in name)
    for i in range(per):
        f = a0 + (a1 - a0) * i / (per - 1)
        scene.frame_set(int(round(f)))
        bpy.context.view_layer.update()
        hips = arm.matrix_world @ arm.pose.bones[ROOT].head
        cam.location = Vector((hips.x + 2.6, hips.y - 3.4, 1.5))
        cam.rotation_euler = (Vector((hips.x, hips.y, 0.9)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = '%s/%s_%d.png' % (out, safe, i)
        bpy.ops.render.render(write_still=True)
print('DONE')
