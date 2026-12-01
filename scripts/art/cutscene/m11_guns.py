# 主線第十一關結尾的過場動畫，兩段影片：
#   cs_m11_a（3.5 秒）：最後一門「雷霆」中彈，護盾投射器的琥珀色光熄掉，砲管垂下去。獵犬和「裁決」背對鏡頭看著。
#                       配「（最後一門砲的砲管垂了下去。冰原第一次安靜下來。）」
#   cs_m11_b（5 秒）：地平線上最大的那艘登陸艦放下艙門，艙裡的光照出來；「審判」從裡面走出來。
#                     配「（地平線上最大的那艘登陸艦放下艙門。走出來的東西，比守門者還高。）」
# 這兩段都沒有插圖，播完停在最後一格。
#
# blender -b --factory-startup -P scripts/art/cutscene/m11_guns.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
kit.volumetrics(far=900.0)
V = Vector
GLOW = (0.16, 1.4)
END = 203
T_HIT = 16  # 砲中彈的那一格
B0 = 84  # 第二段從哪一格開始
T_RAMP = B0 + 8  # 艙門開始放下來
RAMP_N = 52  # 放下來要幾格
SHIP_Y = 520.0  # 登陸艦朝著鏡頭的那一面在哪
DOOR_W, DOOR_H = 17.0, 21.0
T_SCALE = 7.5

# ---------- 佈景：日出前的霜原 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world(horizon=(0.86, 0.40, 0.19), band=(0.24, 0.36, 0.48), zenith=(0.02, 0.05, 0.13), stars=0.6)
lib.planet(SET, direction=(-0.50, 0.82, 0.28), radius=1300, sun=(0.6, 0.5, 0.3))
PRE = dict(tones=((0.035, 0.05, 0.12), (0.11, 0.15, 0.29), (0.36, 0.36, 0.50)), haze=(0.56, 0.32, 0.25))  # 天還沒亮：雪地是暗的藍紫色，遠處染上地平線的橘色
lib.snowfield(SET, size=2600, stage=[(0, y) for y in range(-40, 560, 40)] + [(x, 500) for x in (-60, 60)], flat=46, rough=2.2, seed=14, **PRE)
low = lib.sun(SET, direction=(0.10, 0.95, 0.16), energy=1.5, color=(1.0, 0.60, 0.36))  # 地平線那一頭快要出來的太陽，從正面照過來
low.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
cool = lib.sun(SET, direction=(-0.3, -0.6, 0.7), energy=0.9, color=(0.55, 0.70, 1.0))  # 天頂的冷光，照在背上
cool.data.use_shadow = False
rnd = random.Random(17)
for x, y, size in ((-30, 26, 12), (34, 40, 14), (-58, 90, 18), (70, 120, 16), (-18, 150, 10), (28, 190, 9), (-46, 240, 14)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.6), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.20, 0.24, 0.42))


def lamp(loc, color, energy, col=SET, kind='POINT'):
    data = bpy.data.lights.new('lamp', kind)
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# ---------- 最後一門「雷霆」和它旁邊的護盾投射器 ----------
GUN = V((8.0, 16.0, 0.0))  # 偏右：地平線上那艘登陸艦在它左邊，不要疊在它正後面
GUN_SIZE = 15.0
GUN_YAW = math.radians(float(opt.get('yaw', 205)))  # 砲口朝哪：斜斜地朝著畫面的右後方
# 整台往前栽：繞著後腳轉（前腳陷進雪裡，後腳留在地上）
pivot = bpy.data.objects.new('gun_pivot', None)
SET.objects.link(pivot)
# 這個模型的砲管朝它自己的 -X、往上翹（量過的，不是朝 -Y）：後腳在 +X 那一頭，往前栽是繞著自己的 Y 軸轉
REAR = GUN_SIZE * 0.30
pivot.location = GUN + V((math.cos(GUN_YAW), math.sin(GUN_YAW), 0)) * REAR
pivot.rotation_euler = (0, 0, GUN_YAW)
gun = lib.prop(SET, M.model('thunderer'), size=GUN_SIZE, loc=(0, 0, 0))
gun.parent = pivot
gun.location = (-REAR, 0, 0)
DROOP = math.radians(float(opt.get('droop', 17)))
for f, a in ((0, 0.0), (T_HIT, 0.0), (T_HIT + 3, -0.012), (T_HIT + 16, DROOP * 0.55), (T_HIT + 22, DROOP * 0.48), (T_HIT + 46, DROOP), (T_HIT + 52, DROOP * 0.96), (END, DROOP * 0.96)):
    pivot.rotation_euler = (0, -a, GUN_YAW)  # 負的是砲口往下
    pivot.keyframe_insert('rotation_euler', frame=f)
# 中彈的地方：一下閃光、一直噴的火花、一柱黑煙
hit_at = GUN + V((0.5, -1.0, 6.0))
flash = lamp(hit_at, (1.0, 0.75, 0.45), 0.0)
for f, w in ((0, 0), (T_HIT - 1, 0), (T_HIT, 900000), (T_HIT + 3, 250000), (T_HIT + 8, 0)):
    flash.data.energy = w
    flash.data.keyframe_insert('energy', frame=f)
burst = kit.halo(SET, hit_at, size=5.0, color=(1.0, 0.80, 0.45), alpha=0.95)
for f, s in ((0, 0.01), (T_HIT - 1, 0.01), (T_HIT + 1, 1.0), (T_HIT + 4, 1.3), (T_HIT + 10, 0.01)):
    burst.scale = (s, s, s)
    burst.keyframe_insert('scale', frame=f)
kit.sparks(SET, hit_at, T_HIT, END, count=9, reach=2.6, power=12000, seed=3, size=0.4)
smoke = kit.fog(SET, (hit_at.x, hit_at.y, 3), radius=7.5, height=90, color=(0.13, 0.11, 0.12), glow=0.03, noise_scale=0.9, seed=2, thickness=0.30)
for f, v in ((0, 0.0), (T_HIT, 0.0), (T_HIT + 30, 1.3), (END, 1.6)):
    smoke.outputs[0].default_value = v
    smoke.outputs[0].keyframe_insert('default_value', frame=f)
dust = kit.fog(SET, (GUN.x + 4.5, GUN.y + 2.0, 0), radius=9.0, height=6.5, color=(0.84, 0.90, 1.0), glow=0.30, noise_scale=0.8, seed=5, thickness=0.30)  # 前腳栽進雪裡揚起來的雪
for f, v in ((0, 0.0), (T_HIT + 10, 0.0), (T_HIT + 20, 4.5), (T_HIT + 50, 2.6), (END, 1.0)):
    dust.outputs[0].default_value = v
    dust.outputs[0].keyframe_insert('default_value', frame=f)

PROJ = GUN + V((-10.5, 5.0, 0))  # 在砲的左邊（右邊會被前景的「裁決」擋住）
lib.prop(SET, M.model('projector'), size=8.5, loc=PROJ, rot=(0, 0, math.radians(200)))
amber_mat = kit.emit('shield_amber', (1.0, 0.60, 0.14), 1.0)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, segments=14, ring_count=8, location=PROJ + V((0, 0, 9.4)))
orb = bpy.context.object
lib.move_to([orb], SET)
orb.data.materials.append(amber_mat)
orb.visible_shadow = False
amber = lamp(PROJ + V((-2.5, -3.0, 7.0)), (1.0, 0.58, 0.16), 0.0)
glare = kit.halo(SET, PROJ + V((0, 0, 9.4)), size=2.4, color=(1.0, 0.62, 0.16), alpha=0.6)
dome = kit.halo(SET, GUN + V((4.0, 2.0, 2.0)), size=17.0, color=(1.0, 0.60, 0.14), alpha=0.12)  # 罩著砲的那層護盾
OUTAGE = ((0, 1.0), (T_HIT, 1.0), (T_HIT + 2, 0.25), (T_HIT + 6, 0.9), (T_HIT + 11, 0.15), (T_HIT + 15, 0.6), (T_HIT + 21, 0.0))
kit.strength(amber_mat, [(f, 7.0 * k + 0.05) for f, k in OUTAGE])
for f, k in OUTAGE:
    amber.data.energy = 70000 * k
    amber.data.keyframe_insert('energy', frame=f)
    glare.scale = (max(k, 0.01),) * 3
    glare.keyframe_insert('scale', frame=f)
    orb.scale = (max(k, 0.001),) * 3
    orb.keyframe_insert('scale', frame=f)
    dome.scale = (max(k, 0.001),) * 3
    dome.keyframe_insert('scale', frame=f)

# ---------- 地平線：一排落地的運輸艇，中間是最大的那艘登陸艦 ----------
# 登陸艦：艦身架在起落架上（艦腹離地 SILL 公尺），艦首正面開一道艙門；上面一截往後斜的艦首裝甲、一座艦橋，兩側各一根引擎艙。
# 艙門的下緣是鉸鏈，被兩條纜繩吊著往鏡頭這邊倒下來，放到底是一條斜的跳板
SHIP_W, SHIP_D, SHIP_H = 110.0, 150.0, 44.0
SILL = 4.0  # 艙裡的地板離地多高
hull = kit.flat('ship_hull', (0.010, 0.013, 0.026), (0.035, 0.045, 0.080), (0.12, 0.15, 0.24), noise=0.10, scale=0.02, gain=float(opt.get('hull', 2.2)))
trim = kit.flat('ship_trim', (0.016, 0.018, 0.028), (0.06, 0.068, 0.10), (0.20, 0.22, 0.30), gain=2.2)
seam = kit.flat('ship_seam', (0.004, 0.005, 0.010), (0.012, 0.016, 0.030), (0.04, 0.05, 0.08), gain=1.5)
crimson = kit.flat('ship_crimson', (0.06, 0.008, 0.012), (0.22, 0.03, 0.04), (0.55, 0.08, 0.09), gain=2.2)
gold = kit.flat('ship_gold', (0.10, 0.07, 0.02), (0.38, 0.27, 0.07), (0.85, 0.66, 0.22), gain=2.2)
red = kit.emit('ship_red', (1.0, 0.12, 0.06), 5.0)
warm = kit.emit('ship_warm', (1.0, 0.86, 0.64), float(opt.get('inside', 3.2)))
stripe = kit.emit('ship_stripe', (1.0, 0.62, 0.12), 1.8)
inner = kit.flat('ship_inner', (0.10, 0.07, 0.05), (0.32, 0.24, 0.17), (0.80, 0.62, 0.44), gain=2.0)
TOP = SILL + SHIP_H
MIDY = SHIP_Y + SHIP_D / 2
for side in (-1, 1):
    w = SHIP_W / 2 - DOOR_W / 2
    cx = side * (DOOR_W / 2 + w / 2)
    kit.box(SET, (cx, MIDY, SILL + SHIP_H / 2), (w, SHIP_D, SHIP_H), hull)  # 艙門兩邊的艦身
    for z in (12, 20, 28, 36):  # 艦首正面一道一道的接縫
        kit.box(SET, (cx, SHIP_Y - 0.15, SILL + z), (w - 1.5, 0.3, 0.35), seam)
    for j in range(1, 3):
        kit.box(SET, (side * (DOOR_W / 2 + j * w / 3), SHIP_Y - 0.15, SILL + SHIP_H / 2), (0.4, 0.3, SHIP_H - 2), seam)
    for j in range(5):  # 一排小窗
        kit.box(SET, (side * (16 + j * 8.2), SHIP_Y - 0.25, SILL + 32.0), (3.4, 0.3, 0.9), warm)
    kit.box(SET, (side * (DOOR_W / 2 + 1.0), SHIP_Y - 0.6, SILL + DOOR_H / 2), (2.0, 1.6, DOOR_H + 2), trim)  # 門框
    for j in range(6):  # 門框上一段一段的警示燈
        kit.box(SET, (side * (DOOR_W / 2 + 1.0), SHIP_Y - 1.45, SILL + 1.8 + j * 3.5), (1.5, 0.12, 1.5), stripe)
    # 引擎艙：一根沿著艦身的圓筒，前面的進氣口是一圈橘色的光
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=12.0, depth=SHIP_D - 16, location=(side * (SHIP_W / 2 + 9.0), MIDY + 4, SILL + 20), rotation=(math.pi / 2, 0, 0))
    pod = bpy.context.object
    lib.move_to([pod], SET)
    pod.data.materials.append(hull)
    bpy.ops.mesh.primitive_torus_add(major_radius=9.5, minor_radius=1.1, major_segments=28, minor_segments=8, location=(side * (SHIP_W / 2 + 9.0), SHIP_Y + 11.6, SILL + 20), rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object
    lib.move_to([ring], SET)
    ring.data.materials.append(stripe)
    ring.visible_shadow = False
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=9.0, depth=0.6, location=(side * (SHIP_W / 2 + 9.0), SHIP_Y + 11.8, SILL + 20), rotation=(math.pi / 2, 0, 0))
    cap = bpy.context.object
    lib.move_to([cap], SET)
    cap.data.materials.append(seam)
    kit.box(SET, (side * (SHIP_W / 2 + 12.0), MIDY + 40, TOP + 8), (2.2, 46, 30), hull, rot=(0, side * math.radians(18), 0))  # 尾翼
    kit.box(SET, (side * (SHIP_W / 2 + 21.5), SHIP_Y + 30, SILL + 21), (1.6, 0.6, 1.0), red)  # 翼端的航行燈
    for y in (SHIP_Y + 16, SHIP_Y + SHIP_D - 20):  # 起落架：一根支柱、一塊腳墊
        kit.box(SET, (side * 38, y, SILL / 2 + 0.4), (3.2, 3.2, SILL + 0.8), trim)
        kit.box(SET, (side * 38, y, 0.5), (10, 10, 1.0), seam)
kit.box(SET, (0, MIDY, SILL + DOOR_H + (SHIP_H - DOOR_H) / 2), (DOOR_W + 0.2, SHIP_D, SHIP_H - DOOR_H), hull)  # 門上面的艦身
kit.box(SET, (0, SHIP_Y - 0.6, SILL + DOOR_H + 1.0), (DOOR_W + 4, 1.6, 2.0), trim)
kit.box(SET, (0, SHIP_Y - 0.2, TOP - 4.0), (SHIP_W + 0.4, 0.5, 5.0), crimson)  # 艦首上緣一道深紅的色帶，上下各一條金邊（議會軍的塗裝）
kit.box(SET, (0, SHIP_Y - 0.3, TOP - 1.2), (SHIP_W + 0.4, 0.5, 0.6), gold)
kit.box(SET, (0, SHIP_Y - 0.3, TOP - 6.8), (SHIP_W + 0.4, 0.5, 0.6), gold)
kit.box(SET, (0, SHIP_Y + 9, TOP + 3.2), (SHIP_W * 0.86, 30, 9), hull, rot=(math.radians(24), 0, 0))  # 往後斜的艦首裝甲
kit.box(SET, (0, SHIP_Y + 62, TOP + 10), (40, 36, 20), hull)  # 艦橋
kit.box(SET, (0, SHIP_Y + 43.8, TOP + 13), (30, 0.4, 3.2), kit.emit('ship_bridge', (0.45, 0.85, 1.0), 2.5))
kit.box(SET, (0, SHIP_Y + 43.9, TOP + 6), (40.4, 0.5, 1.0), gold)
kit.box(SET, (10, SHIP_Y + 70, TOP + 30), (0.8, 0.8, 22), trim)  # 桅杆
kit.box(SET, (10, SHIP_Y + 70, TOP + 41.4), (1.4, 1.4, 1.0), red)
# 艙裡：地板、兩面牆上的燈條、艙底一面被照亮的牆和幾根直的燈管（不是一整面白：走出來的機體才有東西襯）
kit.box(SET, (0, SHIP_Y + 28, SILL - 0.5), (DOOR_W, 56, 1.0), trim)
kit.box(SET, (0, SHIP_Y + 54, SILL + DOOR_H / 2), (DOOR_W, 0.5, DOOR_H), inner)
for x in (-6.0, -3.0, 0.0, 3.0, 6.0):
    kit.box(SET, (x, SHIP_Y + 53.6, SILL + DOOR_H * 0.52), (0.7, 0.2, DOOR_H * 0.78), warm)
for side in (-1, 1):
    for j in range(5):
        kit.box(SET, (side * (DOOR_W / 2 - 0.15), SHIP_Y + 6 + j * 10, SILL + DOOR_H * 0.55), (0.3, 1.0, DOOR_H * 0.6), warm)
for y, w in ((SHIP_Y + 14, 5.0e5), (SHIP_Y + 36, 7.0e5)):
    lamp((0, y, SILL + DOOR_H - 2.0), (1.0, 0.84, 0.62), w * float(opt.get('room', 1.0)))
# 艙門／跳板
RAMP_T = 1.0
hinge = bpy.data.objects.new('ramp_hinge', None)
SET.objects.link(hinge)
hinge.location = (0, SHIP_Y - 0.5, SILL - RAMP_T / 2)
ramp = kit.box(SET, (0, 0, 0), (DOOR_W - 0.4, RAMP_T, DOOR_H), trim)
ramp.parent = hinge
ramp.location = (0, 0, DOOR_H / 2)
for j in range(5):  # 跳板上一道一道的防滑條（關著的時候在外面那一面）
    rib = kit.box(SET, (0, 0, 0), (DOOR_W - 2, RAMP_T + 0.3, 0.5), seam)
    rib.parent = hinge
    rib.location = (0, 0, 2 + j * 4.2)
DOWN = 90.0 + math.degrees(math.asin((SILL - RAMP_T) / DOOR_H))  # 放到底：遠的那一頭貼到地上
for fr, a in ((0, 0.0), (T_RAMP, 0.0), (T_RAMP + RAMP_N - 8, DOWN - 5.0), (T_RAMP + RAMP_N - 3, DOWN + 1.0), (T_RAMP + RAMP_N, DOWN)):
    hinge.rotation_euler = (math.radians(a), 0, 0)
    hinge.keyframe_insert('rotation_euler', frame=fr)
rope_mat = kit.flat('ship_rope', (0.01, 0.01, 0.012), (0.04, 0.04, 0.05), (0.14, 0.14, 0.17), gain=2.0)
for side in (-1, 1):  # 吊著艙門的兩條纜繩：一頭在門框上面，一頭在艙門的上角
    top = bpy.data.objects.new('rope_top', None)
    SET.objects.link(top)
    top.location = (side * (DOOR_W / 2 - 0.6), SHIP_Y - 0.9, SILL + DOOR_H + 1.4)
    tip = bpy.data.objects.new('rope_tip', None)
    SET.objects.link(tip)
    tip.parent = hinge
    tip.location = (side * (DOOR_W / 2 - 0.6), -0.6, DOOR_H * 0.42)
    kit.rope(SET, top, tip, rope_mat, width=0.16)
spill = lamp((0, SHIP_Y + 30, SILL + 10), (1.0, 0.88, 0.70), 0.0, kind='SPOT')  # 艙裡照出來的光：把走出來的機體的影子拉在跳板上
spill.data.spot_size = math.radians(50)
spill.data.spot_blend = 1.0
spill.data.use_shadow = True
spill.rotation_euler = (math.radians(-97), 0, 0)
for fr, w in ((0, 0), (T_RAMP + 6, 0), (T_RAMP + RAMP_N, float(opt.get('spill', 8.0e5)))):
    spill.data.energy = w
    spill.data.keyframe_insert('energy', frame=fr)
glow_out = kit.fog(SET, (0, SHIP_Y - 14, 0), radius=24, height=26, color=(1.0, 0.86, 0.66), glow=float(opt.get('mist', 0.035)), noise_scale=0.35, seed=6, thickness=0.05)  # 門口被照亮的冷氣
for fr, v in ((0, 0.0), (T_RAMP + 10, 0.0), (T_RAMP + RAMP_N + 10, float(opt.get('mist_d', 0.12)))):
    glow_out.outputs[0].default_value = v
    glow_out.outputs[0].keyframe_insert('default_value', frame=fr)
for i, x in enumerate((-470, -330, -215, 225, 340, 480)):  # 兩邊已經落地的運輸艇
    at = V((x + rnd.uniform(-15, 15), SHIP_Y + 150 + rnd.uniform(-60, 60), 8.0))
    ship = lib.prop(SET, M.set('dropship'), size=56, loc=at, rot=(0, 0, math.radians(180 + rnd.uniform(-25, 25))))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3.0, segments=10, ring_count=6, location=at + V((0, 0, 1.0)))
    bulb = bpy.context.object
    lib.move_to([bulb], SET)
    bulb.data.materials.append(kit.emit('landing_%d' % i, (1.0, 0.92, 0.80), 6.0))
    bulb.visible_shadow = False
    kit.halo(SET, at + V((0, 0, 1.0)), size=13.0, color=(1.0, 0.9, 0.75), alpha=0.6)
    steam = kit.fog(SET, (at.x, at.y - 8, 0), radius=44, height=110, color=(0.96, 0.88, 0.84), glow=0.9, noise_scale=0.25, seed=i, thickness=0.05)
    steam.outputs[0].default_value = 1.5

bpy.context.view_layer.update()
for o in SET.all_objects:  # 很大的東西不投影（影子的緩衝區會不夠）
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

shots = []

# 1.（cs_m11_a）獵犬和「裁決」背後：最後一門砲中彈，旁邊那座投射器的琥珀色光熄掉，砲管垂下去
s = Shot('silence', 0, 83)
shots.append(s)
Actor(s, M.rig('hound'), glow=GLOW).place((-8.0, -6.0, 0), (0.25, 1, 0)).play(M.idle('hound'), start=0, speed=0.1, blend=0, end=10)
Actor(s, M.rig('arbiter'), glow=GLOW).place((11.2, -7.5, 0), (-0.2, 1, 0)).play(M.idle('arbiter'), start=0, speed=0.1, blend=0, offset=4, end=14)
cam = s.camera([(0, (1.0, -22.0, 6.4), (3.0, 16.0, 6.2)), (84, (1.0, -20.0, 6.2), (3.0, 16.0, 5.6))], lens=26)
kit.shake(cam, T_HIT, T_HIT + 14, amp=0.22, seed=3)

# 2.（cs_m11_b）斜前方的長鏡頭：最大的那艘登陸艦，艙門被兩條纜繩吊著放下來變成跳板，艙裡的光照出來；
#    「審判」站在門口，走上跳板。跳板腳邊站著制式機（比給它看有多高）。鏡頭慢慢推近
s = Shot('tribunal', B0, END)
shots.append(s)
big = Actor(s, M.rig('tribunal'), scale=T_SCALE, glow=GLOW)
for node in big.dim:  # 整台壓暗：背後是亮的艙，它是一個深色的剪影，只有眼睛和胸口的燈亮著
    node.outputs[0].default_value = float(opt.get('dim', 0.5))
t0 = T_RAMP + RAMP_N - 4 - B0
START = V((0, SHIP_Y + 5.0, SILL))
big.place(START, (0, -1, 0))
big.play(M.idle('tribunal'), start=0, speed=0.05, blend=0, end=4)
end_at = big.walk(M.walk('tribunal'), t0, END - B0 + 1, START, (0, -1, 0), slow=float(opt.get('slow', 2.6)))
# 走過門檻之後是下坡：照跳板的斜度把高度補上去（walk 只會排水平的移動）
n = END - B0 + 1 - t0
edge = SHIP_Y - 0.5
cross = t0 + n * (START.y - edge) / (START.y - end_at.y)
drop = math.tan(math.radians(DOWN - 90.0))
big.root.location = (0, edge, SILL)
big.root.keyframe_insert('location', frame=B0 + round(cross))
big.root.location = (0, end_at.y, SILL - (edge - end_at.y) * drop)
big.root.keyframe_insert('location', frame=END + 1)
for fc in lib.fcurves(big.root.animation_data.action):
    if fc.data_path == 'location':
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
print('TRIBUNAL crosses the sill at shot frame %d, ends at y=%.1f z=%.2f (door at %.1f)' % (round(cross), end_at.y, SILL - (edge - end_at.y) * drop, SHIP_Y))
for side in (-1, 1):
    for j in range(2):
        a = Actor(s, M.rig('lancer'), glow=GLOW).place((side * (DOOR_W / 2 + 5.0 + j * 9.5), SHIP_Y - 22.0 - j * 3.0, 0), (-side * 0.5, -1, 0))
        a.play(M.idle('lancer'), start=0, speed=0.08, blend=0, offset=j * 5, end=j * 5 + 12)
s.camera([(0, (-78.0, SHIP_Y - 215.0, 6.0), (2.0, SHIP_Y, 19.0)), (END - B0 + 1, (-50.0, SHIP_Y - 150.0, 5.0), (0.0, SHIP_Y, 14.0))], lens=float(opt.get('lens', 60)))

kit.finish(shots, OUT, opt)
