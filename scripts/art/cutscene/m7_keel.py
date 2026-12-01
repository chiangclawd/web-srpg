# 主線第七關開頭的過場動畫：主龍骨。散落在冰原上的船身殘段被纜繩一塊一塊拖回龍骨旁邊，整艘船都在震；
# 小隊沿著龍骨的甲板往入口走。一段影片 cs_m7（7.5 秒），配第一句旁白，第二個鏡頭的構圖跟插圖 cg_keel 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/m7_keel.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
kit.volumetrics(far=420.0)
V = Vector
GLOW = (0.16, 1.4)
RED = dict(glow=(0.25, 2.4), glow_from='red')
END = 179

# ---------- 佈景：甲板沿著 +Y 通到龍骨的入口；兩塊船身殘段在左右兩邊，被纜繩往龍骨拖 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world()
kit.aurora(SET, direction=(-0.6, 1.0, 0.0), color=(0.10, 0.95, 0.70), strength=0.7, seed=2.0)
kit.aurora(SET, direction=(0.9, 0.6, 0.0), dist=5600, color=(0.12, 0.80, 0.90), strength=0.6, seed=5.0)
KEEL = V((0, 150, 0))  # 龍骨的入口
LEFT = V((-124, 58, 0))  # 左邊那一塊殘段一開始的位置
RIGHT = V((128, 74, 0))
lib.snowfield(SET, size=1400, stage=[(0, y) for y in range(-80, 160, 20)] + [(LEFT.x + i * 14, LEFT.y + i * 8) for i in range(6)] + [(RIGHT.x - i * 14, RIGHT.y + i * 6) for i in range(6)], flat=24, rough=3.4)
key = lib.sun(SET, direction=(-0.45, -0.55, 0.70), energy=2.3)  # 行星的反光
key.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
rim = lib.sun(SET, direction=(0.6, 0.7, 0.3), energy=0.9, color=(0.35, 0.75, 0.9))
rim.data.use_shadow = False
rnd = random.Random(3)
for x, y, size in ((-52, 18, 10), (-70, -30, 14), (48, 6, 9), (74, -22, 13), (-40, 96, 8), (44, 104, 9), (-150, -8, 12), (-96, 120, 11), (150, 20, 12)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.5), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.16, 0.30, 0.55))

# 甲板：一條很寬的鋼板路，上面四道青色的燈帶
steel = kit.flat('keel_deck', (0.02, 0.03, 0.055), (0.07, 0.10, 0.16), (0.21, 0.28, 0.40), noise=0.08, scale=0.1, gain=2.4)
seam = kit.flat('keel_seam', (0.008, 0.012, 0.02), (0.03, 0.04, 0.07), (0.10, 0.13, 0.20), gain=2.4)
kit.box(SET, (0, 30, 0.1), (34, 260, 1.0), steel)
for i in range(27):
    kit.box(SET, (0, -96 + i * 9.6, 0.62), (33, 0.22, 0.04), seam)
strip = kit.emit('deck_light', (0.20, 0.95, 1.0), 2.2)
for x in (-12.5, -4.5, 4.5, 12.5):
    kit.box(SET, (x, 30, 0.63), (0.55, 256, 0.06), strip)
for x in (-17.5, 17.5):  # 甲板兩邊的護緣
    kit.box(SET, (x, 30, 0.9), (1.0, 260, 1.4), seam)

# 龍骨：一座往上收的高塔，入口朝著甲板，裡面透出青色的光
lib.prop(SET, M.set('keel_tower'), size=150, loc=(0, KEEL.y + 26, -3), glow=(0.16, 1.6))
door = bpy.data.lights.new('door', 'POINT')
door.color = (0.3, 0.95, 1.0)
door.energy = 160000
door.use_shadow = False
door_ob = bpy.data.objects.new('door', door)
SET.objects.link(door_ob)
door_ob.location = (0, KEEL.y - 6, 7)

# 兩塊殘段：歪著躺在雪地上，整段影片裡一頓一頓地往龍骨滑過去。
# 纜繩一頭釘在殘段朝龍骨的那一面，一頭絞在龍骨底座上（中間垂下來一點）；火花在龍骨那一頭；殘段前面刮起一陣雪霧
wire = kit.flat('cable', (0.004, 0.005, 0.008), (0.015, 0.018, 0.026), (0.05, 0.06, 0.08), gain=2.0)
plate = kit.flat('anchor', (0.01, 0.014, 0.022), (0.035, 0.045, 0.07), (0.10, 0.13, 0.19), gain=1.4)
chunks = []
for name, at, yaw, tilt, size in (('left', LEFT, 62, 0.20, 84), ('right', RIGHT, -52, -0.16, 78)):
    side = -1 if name == 'left' else 1
    holder = bpy.data.objects.new('drag_' + name, None)
    SET.objects.link(holder)
    hull = lib.prop(SET, M.set('hull_chunk'), size=size, loc=(0, 0, -5), rot=(tilt, 0.06, math.radians(yaw)), glow=(0.16, 1.5))
    hull.parent = holder
    way = (KEEL + V((0, -30, 0)) - at).normalized()
    spray = kit.fog(SET, (0, 0, 0), radius=30, height=9, color=(0.62, 0.74, 0.95), glow=0.22, noise_scale=0.5, seed=side)
    fog_ob = kit.FOG_OF[spray.id_data.as_pointer()]
    fog_ob.parent = holder
    fog_ob.location = (way.x * 26, way.y * 26, 4.5)
    pos = at.copy()
    f = 0
    while f <= END:  # 拖一下、停一下；拖的時候雪霧變濃
        pull = rnd.randint(9, 14)
        for frame, p, dust in ((f, pos, 0.5), (min(END, f + pull), pos + way * rnd.uniform(4.0, 6.5), 1.6)):
            holder.location = p
            holder.keyframe_insert('location', frame=frame)
            spray.outputs[0].default_value = dust
            spray.outputs[0].keyframe_insert('default_value', frame=frame)
        pos = holder.location.copy()
        f += pull + rnd.randint(3, 7)
    chunks.append((holder, at, way))
    for j in range(6):
        on_hull = bpy.data.objects.new('hook', None)
        SET.objects.link(on_hull)
        on_hull.parent = holder
        on_hull.location = V((-side * 20 + rnd.uniform(-6, 6), rnd.uniform(-16, 16), 6 + j * 4.5))
        kit.box(SET, (0, 0, 0), (2.2, 2.2, 2.2), plate).parent = on_hull  # 釘在船身上的錨座
        on_keel = bpy.data.objects.new('winch', None)
        SET.objects.link(on_keel)
        on_keel.location = (side * (9 + j * 1.2), KEEL.y - 2 - j * 1.5, 5 + j * 2.6)
        kit.sag_rope(SET, on_keel, on_hull, wire, width=0.34, sag=5.0 + j * 0.8)
    kit.sparks(SET, (side * 13, KEEL.y - 6, 9), 0, END, count=14, reach=7.0, power=140000, seed=5 + side)

# 雪地上的工蜂：站在殘段和龍骨之間，每一隻拉著一條繫在殘段上的纜繩
spots = []
owners = []
for holder, at, way in chunks:
    for j in range(7):
        p = at + way * (44 + j * 7) + V((-way.y, way.x, 0)) * rnd.uniform(-24, 24)
        spots.append((p.x, p.y, 0, lib.yaw_to(way)))
        owners.append(holder)
roots, _ = kit.crowd(SET, M.model('worker'), spots, size=4.2, **RED)
for root, holder in zip(roots, owners):
    grip = bpy.data.objects.new('grip', None)
    SET.objects.link(grip)
    grip.parent = root
    grip.location = (0, 0.6, 2.2)
    tied = bpy.data.objects.new('tied', None)
    SET.objects.link(tied)
    tied.parent = holder
    tied.location = (rnd.uniform(-10, 10), rnd.uniform(-10, 10), rnd.uniform(4, 12))
    kit.sag_rope(SET, grip, tied, wire, width=0.16, sag=1.6, parts=4)

bpy.context.view_layer.update()
for o in SET.all_objects:  # 很大的東西不投影（影子的緩衝區會不夠）
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

shots = []

# 1. 從甲板這邊看左邊那一塊殘段：它一頓一頓地被拖過雪地，垂著的纜繩一路拉到右邊龍骨的底座，火花在那一頭噴；地面在震
#    （行星在這個方向只會露出一小截環，看起來像一片灰色的橢圓，所以行星只放在第二個鏡頭裡）
s = Shot('drag', 0, 71)
shots.append(s)
cam = s.camera([(0, (-10, -30, 4.0), (-70, 90, 18)), (72, (-8, -26, 4.4), (-66, 92, 19))], lens=22)
kit.shake(cam, s.f0, s.f1, amp=0.3, seed=2)

# 2. 甲板上：跟插圖 cg_keel 同一個構圖。小隊背對鏡頭往龍骨的入口走，兩邊的殘段被纜繩拖向龍骨，火花一直在噴
s = Shot('keel', 72, 179)
shots.append(s)
lib.planet(s.col, direction=(0.42, 0.88, 0.22), radius=1700)
for o in s.col.all_objects:
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False
WAY = V((0, 1, 0))
for unit, x, y, slow, phase in (('vesper', -11.0, -8.0, 1.9, 0.0), ('anvil', -4.0, -3.0, 2.0, 0.35), ('hound', 4.5, -6.0, 1.9, 0.6), ('swift', 11.5, -1.0, 1.8, 0.2)):
    a = Actor(s, M.rig(unit), glow=GLOW)
    a.walk(M.walk(unit), 0, 108, (x, y, 0.62), WAY, slow=slow, phase=phase)
kit.drone(s, M.model('echo'), (8.0, -2.0, 2.2), drift=(0.0, 9.0, 0.2))
cam = s.camera([(0, (0, -42, 9.5), (0, 90, 20)), (108, (0, -37, 9.0), (0, 90, 21))], lens=22)
kit.shake(cam, s.f0, s.f1, amp=0.16, seed=4)

kit.finish(shots, OUT, opt)
