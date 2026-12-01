# 主線第十關開頭的過場動畫：議會軍登陸。黃昏的冰原上，地平線亮起一整排降落燈、運輸艇一艘一艘落下來；
# 裂口這邊，兩台哨兵和一台織網者轉過身來，眼睛是藍色的（艾可借用了它們）。
# 一段影片 cs_m10（6.5 秒），配「（兩台哨兵和一台織網者轉過身來。它們的眼睛是藍色的。）」那一句，
# 第一個鏡頭的構圖跟插圖 cg_landing 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/m10_landing.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
kit.volumetrics(far=700.0)
V = Vector
GLOW = (0.16, 1.4)
BLUE = dict(glow=(0.25, 0.0), glow_from='red', glow_color=(0.08, 0.42, 1.0))  # 機群紅色的眼睛換成藍的；一開始是暗的
END = 155
T_TURN = 72 + 2  # 三台開始轉身的那一格

# ---------- 佈景：裂口朝 +Y 開，外面是黃昏的冰原；議會軍的運輸艇落在遠處的地平線上 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world(horizon=(0.90, 0.42, 0.20), band=(0.30, 0.42, 0.52), zenith=(0.03, 0.07, 0.17), stars=0.5)
lib.planet(SET, direction=(-0.16, 0.96, 0.24), radius=1500, sun=(-0.5, -0.5, 0.5))
DUSK = dict(tones=((0.04, 0.06, 0.14), (0.13, 0.17, 0.32), (0.42, 0.40, 0.52)), haze=(0.62, 0.36, 0.28))  # 黃昏：雪地是暗的藍紫色，遠處染上地平線的橘色
lib.snowfield(SET, size=2400, stage=[(0, y) for y in range(-40, 200, 30)], flat=40, rough=2.2, seed=6, **DUSK)
low = lib.sun(SET, direction=(0.15, 0.92, 0.20), energy=1.7, color=(1.0, 0.62, 0.38))  # 地平線那一頭的餘暉，從正面照過來
low.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
cool = lib.sun(SET, direction=(-0.3, -0.6, 0.7), energy=0.8, color=(0.55, 0.70, 1.0))  # 天頂的冷光，照在背上
cool.data.use_shadow = False

# 裂口：左右兩片弧形的殼板，上面一道一道的燈；腳下是船艙的鋼板，一路鋪到雪地邊
rnd = random.Random(5)
cyan = kit.emit('breach_cyan', (0.25, 0.9, 1.0), 1.1)
amber = kit.emit('breach_amber', (1.0, 0.50, 0.12), 1.0)
rib = kit.flat('breach_rib', (0.008, 0.012, 0.022), (0.03, 0.04, 0.07), (0.10, 0.13, 0.20), gain=1.2)
for side in (-1, 1):
    lib.prop(SET, M.set('hull_wall'), size=58, loc=(side * 27, 2, -4), rot=(0, side * 0.10, math.radians(90 + side * 62)), shade=(0.14, 0.18, 0.30))
# 裂口的一圈船肋：鏡頭是從這一圈裡面看出去的，肋上一段一段的燈（青的還亮著、橘的是壞掉在閃的）
for k, (y, radius) in enumerate(((2.0, 15.5),)):  # 只留一圈、貼在畫面兩側：太多圈、燈太亮會像一個裝了燈泡的舷窗
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=1.1, major_segments=48, minor_segments=8, location=(0, y, 8.0), rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.object
    lib.move_to([ring], SET)
    ring.data.materials.append(rib)
    ring.visible_shadow = False
    for j in range(12):
        ang = j / 12 * 2 * math.pi + 0.14
        if -2.2 < math.sin(ang) * radius + 8.0 < 0.5:
            continue  # 埋在雪裡的那一段
        kit.box(SET, (math.cos(ang) * (radius - 1.5), y - 0.3, 8.0 + math.sin(ang) * (radius - 1.5)), (0.3, 0.3, 1.5), amber if j % 4 == 1 else cyan, rot=(0, -ang + math.pi / 2, 0))
for x, y, size in ((-34, 30, 14), (40, 52, 12), (-60, 90, 18), (70, 110, 16), (-20, 150, 10), (34, 170, 9)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.6), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.20, 0.24, 0.42))

# 運輸艇：遠處的地平線上已經落了一整排，機腹的燈亮著、腳下冒著白氣、探照燈的光柱在掃；還有兩艘正貼著地平線降下來
FAR = 760.0
beam = kit.see_through('searchlight', (1.0, 0.95, 0.82), 0.07)
for i, x in enumerate((-430, -300, -170, -40, 90, 220, 350, -235, 155)):
    landing = i >= 7  # 最後兩艘還在降
    t0 = (10 if i == 7 else 44) if landing else -200
    at = V((x + rnd.uniform(-20, 20), FAR + rnd.uniform(-70, 70), 8.0))
    ship = lib.prop(SET, M.set('dropship'), size=56, loc=at, rot=(0, 0, math.radians(180 + rnd.uniform(-25, 25))))
    if landing:
        for f, z in ((0, 54), (t0, 54), (t0 + 60, 14), (t0 + 76, 8.0)):
            ship.location = (at.x, at.y, z)
            ship.keyframe_insert('location', frame=f)
    lamp_mat = kit.emit('landing_%d' % i, (1.0, 0.92, 0.80), 6.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3.0, segments=10, ring_count=6)
    bulb = bpy.context.object
    lib.move_to([bulb], SET)
    bulb.parent = ship
    bulb.location = (0, 0, 1.0)
    bulb.data.materials.append(lamp_mat)
    bulb.visible_shadow = False
    glare = kit.halo(SET, (0, 0, 0), size=13.0, color=(1.0, 0.9, 0.75), alpha=0.6)
    glare.parent = ship
    glare.location = (0, 0, 1.0)
    steam = kit.fog(SET, (at.x, at.y - 8, 0), radius=44, height=120, color=(0.96, 0.88, 0.84), glow=0.9, noise_scale=0.25, seed=i, thickness=0.05)
    for f, v in ((0, 0.0 if landing else 1.6), (t0 + 58, 0.0 if landing else 1.6), (t0 + 84, 1.8), (400, 1.5)) if landing else ((0, 1.6),):
        steam.outputs[0].default_value = v
        steam.outputs[0].keyframe_insert('default_value', frame=f)
    if not landing:  # 落地的才開探照燈：一道細長的光柱慢慢掃
        pivot = bpy.data.objects.new('beam_pivot', None)
        SET.objects.link(pivot)
        pivot.location = (at.x, at.y - 10, 12)
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.5, radius2=2.6, depth=420, location=(0, 0, 0))
        cone = bpy.context.object
        lib.move_to([cone], SET)
        cone.parent = pivot
        cone.location = (0, 0, 210)
        cone.data.materials.append(beam)
        cone.visible_shadow = False
        lean = rnd.uniform(0.9, 1.25) * (1 if i % 2 else -1)
        for f, sweep in ((0, lean), (156, lean - 0.5 * (1 if i % 2 else -1))):
            pivot.rotation_euler = (math.radians(58), sweep, 0)
            pivot.keyframe_insert('rotation_euler', frame=f)

bpy.context.view_layer.update()
for o in SET.all_objects:  # 很大的東西不投影（影子的緩衝區會不夠）
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

# 站在裂口的人：小隊的三台，加上艾可借用的兩台哨兵和一台織網者
# 小隊靠左，借來的三台站在右前方（從裂口裡看出去每一台都看得到）
LINE = (('hound', -10.0, 12.0), ('anvil', -3.0, 11.0), ('vesper', 4.0, 12.5), ('sentry', 13.0, 30.0), ('sentry', 27.5, 31.0))
WEAVER = V((20.5, 36.0, 0))


def cast(shot, turning):
    """turning=True：哨兵和織網者從面朝地平線轉過身來，眼睛亮起藍光；False：全部面朝地平線站著"""
    for unit, x, y in LINE:
        borrowed = unit == 'sentry'
        a = Actor(shot, M.rig(unit), **(BLUE if borrowed else dict(glow=GLOW)))
        a.place((x, y, 0), (0, 1, 0))
        a.play(M.idle(unit), start=0, speed=0.12, blend=0, end=14)
        if borrowed:
            yaw0 = lib.yaw_to(V((0, 1, 0)))
            if turning:
                late = 0 if x < 20 else 9
                kit.turn(a.root, T_TURN + late, T_TURN + 30 + late, yaw0, yaw0 + math.pi * (1 if x < 20 else -1))
            for node in a.glow:
                for f, v in ((0, 0.0), (T_TURN + 22, 0.0), (T_TURN + 34, 3.0), (T_TURN + 44, 1.4), (T_TURN + 56, 2.4), (END, 2.0)) if turning else ((0, 0.0),):
                    node.outputs[0].default_value = v
                    node.outputs[0].keyframe_insert('default_value', frame=f)
    weaver = lib.prop(shot, M.model('weaver'), size=9.5, loc=WEAVER, rot=(0, 0, math.pi), **BLUE)  # 轉 180 度是面朝 +Y（地平線）
    if turning:
        kit.turn(weaver, T_TURN + 4, T_TURN + 38, math.pi, 0.0)
        for node in lib.PROP_FX[weaver.name]['glow']:
            for f, v in ((0, 0.0), (T_TURN + 26, 0.0), (T_TURN + 38, 3.0), (T_TURN + 50, 1.4), (END, 2.0)):
                node.outputs[0].default_value = v
                node.outputs[0].keyframe_insert('default_value', frame=f)


shots = []

# 1. 從裂口裡面往外看：跟插圖 cg_landing 同一個構圖。小隊背對鏡頭站在裂口，地平線上的運輸艇一艘一艘降下來
s = Shot('lights', 0, 71)
shots.append(s)
cast(s, False)
s.camera([(0, (0, -22, 7.5), (4, 200, 14)), (72, (0, -18, 7.2), (4, 200, 14))], lens=24)

# 2. 小隊這一頭往外看：站在前面的兩台哨兵和織網者原本面朝地平線，轉過身來面對鏡頭，眼睛亮起藍光；遠處的運輸艇還在降
s = Shot('blue', 72, 155)
shots.append(s)
cast(s, True)
s.camera([(0, (15.0, 9.0, 3.6), (20.5, 34.0, 4.6)), (84, (15.6, 11.5, 3.8), (20.5, 34.0, 4.8))], lens=26)

kit.finish(shots, OUT, opt)
