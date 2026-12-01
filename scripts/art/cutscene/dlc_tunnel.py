# 外傳第八關開頭的過場動畫：升降機前的隧道。海爾的「裁決」和四號小隊背對升降機站成一排，
# 隧道另一頭是黑的；黑暗裡一雙一雙紅眼亮起來，獵手成群衝過來。
# 一段影片 cs_tunnel（6 秒；遊戲裡的名字是 dlc_cs_tunnel），配「主龍骨・升降機前的隧道。……」那一句；
# 這一段沒有插圖，播完停在最後一格。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_tunnel.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import lib  # noqa: E402
from lib import Actor, Shot  # noqa: E402

SRC, OUT, opt, res = kit.args()
M = kit.Models(SRC)
scene = lib.reset(res)
V = Vector
GLOW = (0.16, 1.4)
RED = dict(glow=(0.25, 3.0), glow_from='red')
END = 143
EAST = (1, 0, 0)  # 隧道沿著 X 軸：升降機在 -X 那一頭，機群從 +X 來
LIT = 70.0  # 有燈的那一段到哪裡為止；再過去是黑的

# ---------- 佈景：冰下的圓隧道。小隊這一段有燈，遠的那一段燈全滅了 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.01, 0.02, 0.05), zenith=(0.0, 0.01, 0.02), stars=0)
R = 14.0
kit.tunnel(SET, -70, LIT, radius=R, rib_gap=11.0, power=1100, wall_gain=0.8, floor_gain=0.6)
kit.tunnel(SET, LIT, 330, radius=R, rib_gap=11.0, lamps=False, wall_gain=0.22, floor_gain=0.18)
kit.fill(SET, (0.08, -0.22, 0.97), energy=float(opt.get('key', 1.3)), color=(0.62, 0.76, 1.0), shadow=True)
kit.fill(SET, (-0.8, -0.3, 0.4), energy=0.5, color=(1.0, 0.80, 0.60))
kit.box(SET, (334, 0, R * 0.42), (1, 60, 60), kit.emit('tunnel_end', (0.0, 0.0, 0.0), 0.0))  # 隧道的盡頭是黑的
lift = bpy.data.lights.new('lift', 'SPOT')  # 升降機那一頭照過來的暖光，打在小隊背上
lift.color = (1.0, 0.82, 0.60)
lift.energy = float(opt.get('lift', 600000))
lift.spot_size = math.radians(70)
lift.spot_blend = 0.7
lift.use_shadow = True
lift_ob = bpy.data.objects.new('lift', lift)
SET.objects.link(lift_ob)
lift_ob.location = (-58, 0, 10)
lift_ob.rotation_euler = (0, math.radians(-83), 0)

# 黑暗裡的機群：一雙一雙紅眼由遠而近亮起來
rnd = random.Random(41)
eye = kit.emit('swarm_eye', (1.0, 0.06, 0.03), 9.0)
spots = []
for i in range(46):
    x = rnd.uniform(LIT + 30, 310) if i % 2 else rnd.uniform(LIT + 30, 190)
    spots.append((x, rnd.uniform(-10.5, 10.5), 0.0))
T_EYES = (6, 62)
for k, (unit, size, front, high) in enumerate((('worker', 4.4, 1.8, 1.7), ('hunter', 6.4, 2.8, 2.0))):
    mine = [s for j, s in enumerate(spots) if (j % 3 == 2) == (k == 1)]
    roots, fx = kit.crowd(SET, M.model(unit), [(x, y, z, lib.yaw_to(V((-1, 0, 0)))) for x, y, z in mine], size=size, **RED)
    for node in fx['dim']:
        node.outputs[0].default_value = 0.6
    for root, (x, y, z) in zip(roots, mine):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, segments=8, ring_count=5)
        dot = bpy.context.object
        lib.move_to([dot], SET)
        dot.parent = root
        dot.location = (0, -front, high)
        dot.data.materials.append(eye)
        dot.visible_shadow = False
        blur = kit.halo(SET, (0, 0, 0), size=0.8, color=(1.0, 0.10, 0.05), alpha=0.3)
        blur.parent = root
        blur.location = (0, -front, high)
        on = T_EYES[0] + (300 - x) / (300 - LIT) * (T_EYES[1] - T_EYES[0]) + rnd.uniform(-4, 4)  # 遠的先亮，一路亮到近的
        for f, s in ((0, 0.0), (on, 0.0), (on + 4, 1.3), (on + 10, 1.0)):
            dot.scale = (s, s * 0.5, s)
            dot.keyframe_insert('scale', frame=int(f))
            blur.scale = (s, s, s)
            blur.keyframe_insert('scale', frame=int(f))

HUNTER = M.file('hunter_rig', 'rig_result_rigged_character_glb_url.glb')
HRUN = next(iter(lib.clips(M.file('hunter_rig', 'rig_result_basic_animations_running_glb_url.glb')).values()))
HSCALE = 4.0
HLIFT = 1.41 / 4 * HSCALE  # 綁好骨架的獵手原點在身體中間，要抬這麼高腳才會踩在地上
WEST = (-1, 0, 0)

LINE = (('arbiter', 0.0, 0.0), ('bastion', 3.0, -5.6), ('breacher', 2.6, 5.6), ('lancer', -1.2, -10.4), ('lancer', -1.2, 10.4))


def runners(shot, x0, speed, n=5, gap=13.0):
    """從黑暗裡衝過來的獵手：x0 是領頭那一台在鏡頭開始的位置，gap 是前後兩台隔多遠"""
    frames = shot.f1 - shot.f0 + 1
    for i in range(n):
        a = Actor(shot, HUNTER, scale=HSCALE, outline=0.016, **RED)
        y = (-8.5, 5.0, -2.0, 9.5, -5.5, 1.5, 7.0, -10.0, 3.5)[i % 9]
        kit.pace(a, HRUN, 0, frames, (x0 + i * gap + (i % 2) * 4, y, 0), WEST, speed=speed, slow=1.7, phase=(i * 0.37) % 1.0, lift=HLIFT)
        # 眼睛：模型上的紅眼太小，遠看看不到；在頭的位置放一顆發光的小球和一圈紅暈（座標是模型自己的，要除以放大的倍數）
        for size, mat in ((0.42, eye),):  # 只放一顆實心的眼睛，不加光暈（光暈看起來是一個圈，整台也被它染得像半透明）
            if mat:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=size / HSCALE, segments=8, ring_count=5)
                dot = bpy.context.object
                lib.move_to([dot], shot.col)
                dot.data.materials.append(mat)
                dot.visible_shadow = False
            else:
                dot = kit.halo(shot.col, (0, 0, 0), size=1.0 / HSCALE, color=(1.0, 0.10, 0.05), alpha=0.45)
            dot.parent = a.root
            dot.location = (0, -2.8 / HSCALE, (2.0 - HLIFT) / HSCALE)
            dot.scale = (1, 0.5, 1) if mat else (1, 1, 1)


shots = []

# 1. 升降機這一頭：「裁決」和四號小隊背對鏡頭站成一排，前面那一段隧道是黑的；黑暗裡紅眼一雙一雙亮起來
s = Shot('line', 0, 71)
shots.append(s)
for i, (unit, x, y) in enumerate(LINE):
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), EAST)
    a.play(M.idle(unit), start=0, speed=0.1, blend=0, offset=i * 3, end=i * 3 + 12)
runners(s, 200.0, 17.0, n=5, gap=10.0)
s.camera([(0, (-27.0, 1.5, 9.5), (60.0, 0.0, 5.5)), (72, (-23.0, 1.2, 8.8), (60.0, 0.0, 5.2))], lens=24)

# 2. 越過「裁決」的肩膀往前看：獵手成群從黑暗裡衝進有燈的這一段，領頭的已經衝到面前
s = Shot('surge', 72, 143)
shots.append(s)
for i, (unit, x, y) in enumerate(LINE[:1]):  # 只放「裁決」：旁邊的堡壘在這個角度只露出一小塊，像一個殘影
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), EAST)
    a.play(M.idle(unit), start=0, speed=0.1, blend=0, offset=i * 3, end=i * 3 + 12)
runners(s, 67.0, 20.5, n=9, gap=7.5)
cam = s.camera([(0, (-10.5, 4.5, 6.4), (70.0, -1.0, 3.2)), (72, (-9.0, 4.2, 6.0), (70.0, -1.0, 3.0))], lens=28)
kit.shake(cam, 30, 72, amp=0.12, seed=5)

kit.finish(shots, OUT, opt)
