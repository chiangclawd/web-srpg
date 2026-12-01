# 主線第八關結尾的過場動畫：守門者跪下。主反應爐的前廳，看台上一圈一圈的機體看著；
# 守門者單膝跪下去，紅眼一閃一閃地暗掉；艾可飄到它胸口前面，照亮那塊褪色的面板 —— 曙光號出發那天的船徽。
# 一段影片 cs_m8（7 秒），配「（守門者跪下。它胸口那塊褪色的面板上，是曙光號出發那天的船徽。）」那一句；
# 這一段沒有插圖，播完停在最後一格（船徽的特寫）。
#
# blender -b --factory-startup -P scripts/art/cutscene/m8_gatekeeper.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
kit.volumetrics(far=170.0)
V = Vector
GLOW = (0.16, 1.4)
RED = dict(glow=(0.25, 3.0), glow_from='red')
END = 167
KNEEL = M.motion('motions_a', 'Kneel_on_One_Knee_and_Stand')  # 這個動作是從跪著站起來：倒著播就是跪下去
KEEPER = V((0.0, 14.0, 0.0))
K_SCALE = float(opt.get('scale', 6.0))  # 守門者比一般的機體高一截

# ---------- 佈景：圓形的前廳，後面一道大門，門縫裡是貫穿船身的光柱；看台上站滿了機體 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.002, 0.006, 0.010), zenith=(0.0, 0.002, 0.004), stars=0)
R, H = 62.0, 48.0
TIERS, FIRST = 4, 10.0
WALL = float(opt.get('wall', 0.36))
glass, sky = kit.rotunda(SET, radius=R, height=H, tiers=TIERS, per=52, first=FIRST, window=(1.1, 1.0), glow=(0.25, 0.9, 0.85), wall_gain=WALL)
for m in glass:
    kit.strength(m, [(0, 0.3)])
kit.strength(sky, [(0, 0.10)])
kit.fill(SET, (-0.35, -0.55, 0.75), energy=float(opt.get('key', 0.5)), color=(0.60, 0.86, 1.0), shadow=True)
kit.fill(SET, (0.5, -0.6, 0.3), energy=float(opt.get('fill', 0.16)), color=(0.50, 0.80, 1.0))
gap = (H - FIRST - 2.0) / TIERS
ledge = kit.flat('ledge', (0.008, 0.014, 0.026), (0.03, 0.05, 0.08), (0.10, 0.15, 0.23), gain=WALL * 1.4)
for t in range(TIERS):  # 每一層一圈看台，外緣一道欄杆
    z = FIRST + t * gap
    bpy.ops.mesh.primitive_torus_add(major_radius=R - 3.6, minor_radius=3.4, major_segments=72, minor_segments=8, location=(0, 0, z - 0.25))
    ring = bpy.context.object
    lib.move_to([ring], SET)
    ring.scale = (1, 1, 0.07)
    ring.data.materials.append(ledge)
    ring.visible_shadow = False
    bpy.ops.mesh.primitive_torus_add(major_radius=R - 7.0, minor_radius=0.14, major_segments=72, minor_segments=5, location=(0, 0, z + 1.5))
    rail = bpy.context.object
    lib.move_to([rail], SET)
    rail.data.materials.append(ledge)
    rail.visible_shadow = False

# 大門：守門者背後兩扇關著的門板，中間一道縫，縫裡透出爐心的光
door = kit.flat('gate', (0.014, 0.020, 0.034), (0.05, 0.07, 0.11), (0.15, 0.20, 0.29), noise=0.08, scale=0.05, gain=1.5)
seam = kit.emit('gate_seam', (0.25, 0.85, 1.0), 0.9)
GATE_Y = 44.0
for side in (-1, 1):
    kit.box(SET, (side * 9.4, GATE_Y, 18), (17.6, 3.0, 36), door)
    for z in (6, 15, 24, 33):
        kit.box(SET, (side * 9.4, GATE_Y - 1.7, z), (17.0, 0.5, 0.8), ledge)
        kit.box(SET, (side * 10.4, GATE_Y - 1.8, z + 2.2), (11.0, 0.3, 0.22), seam)  # 每一扇門板上幾道細細的燈：看得出是左右兩扇
    kit.box(SET, (side * 2.4, GATE_Y - 1.75, 18), (0.9, 0.5, 36), ledge)  # 門縫兩邊的門邊
    kit.box(SET, (side * 20.5, GATE_Y - 0.5, 19), (4.0, 5.0, 38), ledge)  # 門框
kit.box(SET, (0, GATE_Y - 0.5, 38.5), (45, 5.0, 4.0), ledge)
kit.box(SET, (0, GATE_Y + 0.6, 18), (2.6, 0.6, 36), kit.emit('gate_slit', (0.22, 0.80, 1.0), 2.2))
kit.box(SET, (0, GATE_Y + 0.3, 18), (0.8, 0.6, 36), kit.emit('gate_slit_core', (0.70, 1.0, 1.0), 4.0))
for z, w in ((6, 26000), (18, 30000), (30, 22000)):
    lamp = bpy.data.lights.new('slit', 'POINT')
    lamp.color = (0.35, 0.92, 1.0)
    lamp.energy = w
    lamp.use_shadow = False
    ob = bpy.data.objects.new('slit', lamp)
    ob.location = (0, GATE_Y - 5, z)
    SET.objects.link(ob)
haze = kit.fog(SET, (0, 0, 0), radius=R - 1, height=H - 4, color=(0.45, 0.85, 1.0), glow=0.015, noise_scale=0.35, falloff=False, thickness=0.05)
haze.outputs[0].default_value = float(opt.get('haze', 0.02))
floor = kit.flat('hall_floor', (0.010, 0.015, 0.026), (0.03, 0.045, 0.075), (0.10, 0.14, 0.21), noise=0.06, scale=0.12, gain=1.3)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=22, depth=0.3, location=(0, 12, 0.02))  # 門前一塊圓形的平台
pad = bpy.context.object
lib.move_to([pad], SET)
pad.data.materials.append(floor)

# 打完的殘骸：還在冒火花
rnd = random.Random(21)
for i, (x, y) in enumerate(((-17, 2), (15, -3), (-9, 27), (21, 22))):
    lib.prop(SET, M.set('wreck_debris'), size=7.5, loc=(x, y, -0.2), rot=(0, 0, rnd.uniform(0, 6.2)))
    kit.sparks(SET, (x, y, 1.5), 0, END, count=4, reach=1.5, power=3500, seed=40 + i)

# 看台上的機體：一圈一圈，面朝圓心，紅眼亮著，一動也不動
spots = []
for t in range(TIERS):
    n = 44
    for i in range(n):
        a = (i + rnd.uniform(-0.3, 0.3) + 0.5 * (t % 2)) / n * 2 * math.pi
        if abs(math.cos(a)) < 0.34 and math.sin(a) > 0:
            continue  # 大門上面那一段空著
        spots.append((math.cos(a) * (R - 3.4), math.sin(a) * (R - 3.4), FIRST + t * gap, a))
eye = kit.emit('chorus_eye', (1.0, 0.05, 0.03), float(opt.get('eye', 6.0)))
for k, (unit, size, front, high) in enumerate((('worker', 4.4, 1.8, 1.7), ('hunter', 6.4, 2.8, 2.0))):
    mine = [s for j, s in enumerate(spots) if (j % 4 == 3) == (k == 1)]
    roots, fx = kit.crowd(SET, M.model(unit), [(x, y, z, a + math.pi / 2) for x, y, z, a in mine], size=size, glow=(0.25, 1.5), glow_from='red')
    for node in fx['dim']:
        node.outputs[0].default_value = 0.45
    for root in roots:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, segments=8, ring_count=5)
        dot = bpy.context.object
        lib.move_to([dot], SET)
        dot.parent = root
        dot.location = (0, -front, high)
        dot.scale = (1, 0.5, 1)
        dot.data.materials.append(eye)
        dot.visible_shadow = False


def keeper(shot, start, eye_keys):
    """守門者：從鏡頭裡的第 start 格開始跪下去（start 是負的就是鏡頭一開始已經跪好了）。eye_keys：[(鏡頭裡的第幾格, 紅眼多亮)]"""
    a = Actor(shot, M.rig('gatekeeper'), scale=K_SCALE, **RED).place(KEEPER, (0, -1, 0))
    a.play(KNEEL, start=start, speed=0.7, blend=0, reverse=True, offset=4, end=50)
    print('GROUND keeper moved by up to %.2f m' % kit.ground(a, shot.f0, shot.f1, lift_up=False))
    for node in a.glow:
        for f, v in eye_keys:
            node.outputs[0].default_value = v
            node.outputs[0].keyframe_insert('default_value', frame=shot.f0 + f)
    return a


def echo_at(shot, start, drift):
    e = kit.drone(shot, M.model('echo'), start, drift=drift)
    e.root.rotation_euler = (0, 0, math.pi)
    lamp = bpy.data.lights.new('echo', 'POINT')
    lamp.color = (0.5, 0.95, 1.0)
    lamp.energy = float(opt.get('echo', 5000))
    lamp.use_shadow = False
    ob = bpy.data.objects.new('echo', lamp)
    shot.col.objects.link(ob)
    ob.parent = e.root
    ob.location = (0, 0, 0.3)
    kit.halo(shot.col, (0, 0, 0), size=1.1, color=(0.5, 0.95, 1.0), alpha=0.2).parent = e.root
    return e


shots = []

# 1. 斜前方的低角度：守門者單膝跪下去，紅眼一閃一閃地暗下來；艾可從畫面左邊飄向它
s = Shot('kneel', 0, 83)
shots.append(s)
keeper(s, 2, [(0, 3.2), (40, 3.2), (48, 0.8), (54, 2.6), (62, 0.5), (68, 1.8), (84, 0.9)])
echo_at(s, (-7.5, -1.0, 3.0), (2.5, 7.0, 0.8))
s.camera([(0, (5.5, -7.5, 2.2), (0, 14, 8.6)), (84, (5.0, -6.0, 2.4), (0, 14, 6.4))], lens=26)

# 2. 胸口的特寫：那塊褪色的白色面板和上面的船徽；艾可靠過來，它青色的光照在面板上；上面的紅眼熄了
s = Shot('emblem', 84, 167)
shots.append(s)
big = keeper(s, -80, [(0, 0.9), (14, 0.2), (22, 0.9), (40, 0.25), (58, 0.0)])
bpy.context.view_layer.update()
scene.frame_set(s.f1)
bpy.context.view_layer.update()
chest = big.arm.matrix_world @ big.arm.pose.bones['Spine02'].head
print('CHEST', [round(c, 2) for c in chest])
# 這個鏡頭不放艾可本人：它的模型直徑兩公尺多，跟那塊面板差不多大，放進特寫會把船徽擠到一邊（試過）。
# 只留它的光：一盞青色的燈從畫面左邊靠近，照亮面板
near = bpy.data.lights.new('echo_light', 'POINT')
near.color = (0.5, 0.95, 1.0)
near.use_shadow = False
near_ob = bpy.data.objects.new('echo_light', near)
s.col.objects.link(near_ob)
for f, dx, w in ((0, -7.5, 0), (20, -6.0, 12000), (84, -2.4, float(opt.get('near', 70000)))):
    near_ob.location = (chest.x + dx, chest.y - 3.6, chest.z - 0.3)
    near_ob.keyframe_insert('location', frame=s.f0 + f)
    near.energy = w
    near.keyframe_insert('energy', frame=s.f0 + f)
s.camera([(0, (chest.x + 1.6, chest.y - 9.5, chest.z + 0.2), (chest.x, chest.y, chest.z + 0.3)), (84, (chest.x + 1.2, chest.y - 7.6, chest.z + 0.2), (chest.x, chest.y, chest.z + 0.3))], lens=38)

kit.finish(shots, OUT, opt)
