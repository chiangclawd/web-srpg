# 外傳第十關開頭的過場動畫：C-9 殘段挨砲擊。黃昏的冰原上，一截橫躺的船身和前面三座亮著燈的避難艙；
# 地平線上議會軍的主力已經落地，砲口的閃光一下一下，砲彈一發一發落在避難艙四周。
# 然後退到四號小隊背後：堡壘、兩台槍騎兵和破門者看著砲彈落下，堡壘和破門者往避難艙走過去。
# 一段影片 cs_shelling（6.5 秒；遊戲裡的名字是 dlc_cs_shelling），配「那一夜之後第九天。C-9 殘段。……」那一句；
# 這一段沒有插圖，播完停在最後一格。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_shelling.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
END = 155
B0 = 84  # 第二個鏡頭從哪一格開始

# ---------- 佈景：黃昏的冰原 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world(horizon=(0.90, 0.42, 0.20), band=(0.30, 0.42, 0.52), zenith=(0.03, 0.07, 0.17), stars=0.5)
lib.planet(SET, direction=(0.40, 0.88, 0.26), radius=1400, sun=(-0.5, -0.5, 0.5))
DUSK = dict(tones=((0.04, 0.06, 0.14), (0.13, 0.17, 0.32), (0.42, 0.40, 0.52)), haze=(0.62, 0.36, 0.28))
lib.snowfield(SET, size=2400, stage=[(x, y) for x in (-40, 0, 40) for y in range(-40, 160, 30)], flat=44, rough=2.0, seed=27, **DUSK)
low = lib.sun(SET, direction=(-0.20, 0.92, 0.20), energy=1.6, color=(1.0, 0.62, 0.38))
low.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
cool = lib.sun(SET, direction=(0.3, -0.6, 0.7), energy=0.9, color=(0.55, 0.70, 1.0))
cool.data.use_shadow = False
rnd = random.Random(29)


def lamp(loc, color, energy, col=SET):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# C-9 殘段：一截橫躺的船身，前面三座避難艙（矮矮的艙體，門口亮著暖色的燈）
lib.prop(SET, M.set('hull_long'), size=170, loc=(18.0, 118.0, -3.0), rot=(0, 0, math.radians(float(opt.get('hull', 8)))), shade=(0.16, 0.20, 0.34))
steel = kit.flat('shelter', (0.012, 0.016, 0.03), (0.045, 0.06, 0.10), (0.15, 0.19, 0.29), noise=0.1, scale=0.05, gain=1.8)
dark = kit.flat('shelter_dark', (0.006, 0.008, 0.016), (0.02, 0.028, 0.05), (0.07, 0.09, 0.14), gain=1.6)
warm = kit.emit('shelter_door', (1.0, 0.70, 0.36), 1.3)
SHELTERS = ((-34.0, 74.0), (0.0, 80.0), (34.0, 72.0))
for i, (x, y) in enumerate(SHELTERS):
    kit.box(SET, (x, y, 4.5), (20, 13, 9), steel)
    kit.box(SET, (x, y, 9.4), (21, 14, 0.8), dark)
    kit.box(SET, (x, y - 6.6, 3.2), (7.0, 0.3, 6.4), warm)  # 閘門：還開著，裡面的光透出來
    for sx in (-1, 1):
        kit.box(SET, (x + sx * 4.2, y - 6.8, 3.6), (1.0, 0.7, 7.2), dark)
        kit.box(SET, (x + sx * 7.5, y - 6.56, 6.2), (2.2, 0.12, 0.9), warm)
    lamp((x, y - 10, 5), (1.0, 0.72, 0.42), 30000)
for x, y, size in ((-62, 40, 12), (60, 46, 13), (-80, 100, 16), (84, 110, 14), (-20, 30, 7), (26, 34, 6)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.6), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.20, 0.24, 0.42))

# 地平線：落地的運輸艇，中間夾著幾門砲的閃光（一下一下）
FAR = 780.0
for i, x in enumerate((-520, -380, -250, -120, 150, 290, 430)):
    at = V((x + rnd.uniform(-20, 20), FAR + rnd.uniform(-60, 60), 8.0))
    lib.prop(SET, M.set('dropship'), size=56, loc=at, rot=(0, 0, math.radians(180 + rnd.uniform(-25, 25))))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3.0, segments=10, ring_count=6, location=at + V((0, 0, 1.0)))
    bulb = bpy.context.object
    lib.move_to([bulb], SET)
    bulb.data.materials.append(kit.emit('landing_%d' % i, (1.0, 0.92, 0.80), 6.0))
    bulb.visible_shadow = False
    kit.halo(SET, at + V((0, 0, 1.0)), size=13.0, color=(1.0, 0.9, 0.75), alpha=0.6)
    steam = kit.fog(SET, (at.x, at.y - 8, 0), radius=44, height=110, color=(0.96, 0.88, 0.84), glow=0.9, noise_scale=0.25, seed=i, thickness=0.05)
    steam.outputs[0].default_value = 1.5
for i, x in enumerate((-190, -40, 60, 220)):  # 砲列的閃光
    glare = kit.halo(SET, (x, FAR - 40, 16), size=38.0, color=(1.0, 0.86, 0.60), alpha=0.95)
    keys = [(0, 0.01)]
    for t0 in range(4 + i * 9, END, 38):
        keys += [(t0 - 1, 0.01), (t0, 1.0), (t0 + 2, 0.7), (t0 + 6, 0.01)]
    for f, s in keys:
        glare.scale = (s, s, s)
        glare.keyframe_insert('scale', frame=f)

shell_mat = kit.emit('shell', (1.0, 0.86, 0.60), 14.0)
FALL = V((-0.30, -0.62, -0.72)).normalized()  # 砲彈落下來的方向：從地平線那一頭斜斜地砸下來
impacts = []


fire_mats = (kit.emit('fire_core', (1.0, 0.80, 0.34), 2.2), kit.emit('fire_mid', (1.0, 0.46, 0.10), 2.0), kit.emit('fire_edge', (0.80, 0.18, 0.05), 1.6))  # 不要太亮：過曝會變成一顆白球
chunk_mat = kit.flat('chunk', (0.01, 0.012, 0.02), (0.04, 0.045, 0.06), (0.14, 0.15, 0.19), gain=2.0)
clod_mat = kit.flat('clod', (0.16, 0.22, 0.40), (0.42, 0.52, 0.74), (0.86, 0.92, 1.0), gain=2.6)
crater_mat = kit.flat('crater', (0.015, 0.018, 0.03), (0.05, 0.055, 0.08), (0.13, 0.14, 0.19), noise=0.5, scale=0.4, gain=2.2)
G = 26.0  # 碎塊往下掉的加速度（公尺／秒平方）。機體七公尺高，東西要飛得夠高、掉得夠快才有份量


def impact(at, t0, big=1.0):
    """一發砲彈落在 at：一道亮光從天上斜斜地下來；落地一下閃光，幾團火球往上翻、往外飛的碎塊和雪塊，
    地上留一個焦黑的坑，然後是一股往上噴的雪和一柱黑煙。火球和碎塊是實心的形狀（卡通的畫法），不是半透明的球"""
    at = V(at)
    r = random.Random(t0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=10, ring_count=6, location=at)
    shell = bpy.context.object
    lib.move_to([shell], SET)
    shell.data.materials.append(shell_mat)
    shell.visible_shadow = False
    shell.rotation_euler = FALL.to_track_quat('Z', 'Y').to_euler()
    for f, d, s in ((0, 900, 0.001), (t0 - 11, 900, 0.001), (t0 - 10, 820, 1.0), (t0, 0, 1.0), (t0 + 1, 0, 0.001)):
        shell.location = at - FALL * d
        shell.scale = (s, s, s * 12.0)
        shell.keyframe_insert('location', frame=f)
        shell.keyframe_insert('scale', frame=f)
    for fc in lib.fcurves(shell.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    flash = lamp(at + V((0, 0, 4)), (1.0, 0.72, 0.42), 0.0)
    for f, w in ((0, 0), (t0 - 1, 0), (t0, 140000 * big), (t0 + 4, 60000 * big), (t0 + 14, 12000), (t0 + 40, 3000)):
        flash.data.energy = w
        flash.data.keyframe_insert('energy', frame=f)
    # 火球：幾團大小不一的球，一下子脹開、往上翻，再縮掉
    for k in range(6):
        size = r.uniform(1.4, 2.8) * big * (1.0 if k else 1.4)
        off = V((r.uniform(-2.4, 2.4), r.uniform(-2.4, 2.4), r.uniform(0.6, 2.6))) * big
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=at + off)
        ball = bpy.context.object
        lib.move_to([ball], SET)
        bpy.ops.object.shade_smooth()
        ball.data.materials.append(fire_mats[0 if k == 0 else 1 + k % 2])
        ball.visible_shadow = False
        late = r.randint(0, 3)
        for f, s, up in ((0, 0.001, 0), (t0 + late - 1, 0.001, 0), (t0 + late + 2, size, 0.5), (t0 + late + 7, size * 1.15, 2.5), (t0 + late + 13, size * 0.6, 5.0), (t0 + late + 19, 0.001, 7.0)):
            ball.scale = (s, s, s * 0.9)
            ball.location = at + off + V((0, 0, up * big))
            ball.keyframe_insert('scale', frame=f)
            ball.keyframe_insert('location', frame=f)
    # 往外飛的東西：深色的碎塊和白色的雪塊，照拋物線飛出去、落地
    for k in range(22):
        snow = k % 2 == 0
        vel = V((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized() * r.uniform(5, 15) * big + V((0, 0, r.uniform(13, 27) * (1.1 if snow else 1.0)))
        size = r.uniform(0.35, 0.9) * big * (1.3 if snow else 1.0)
        if snow:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.6, location=at)
            piece = bpy.context.object
            lib.move_to([piece], SET)
            piece.scale = (size, size * r.uniform(0.7, 1.1), size * r.uniform(0.6, 1.0))
            piece.data.materials.append(clod_mat)
        else:
            piece = kit.box(SET, at, (size, size * r.uniform(0.6, 1.2), size * r.uniform(0.5, 1.0)), chunk_mat, rot=(r.uniform(0, 3), r.uniform(0, 3), r.uniform(0, 3)))
        piece.visible_shadow = False
        full = piece.scale.copy()
        piece.scale = (0.001, 0.001, 0.001)
        piece.keyframe_insert('scale', frame=0)
        piece.keyframe_insert('scale', frame=t0 - 1)
        n = 0
        while True:
            tt = n * 2 / lib.FPS
            p = at + V((vel.x * tt, vel.y * tt, vel.z * tt - 0.5 * G * tt * tt + 0.3))
            piece.location = p
            piece.scale = full
            piece.keyframe_insert('location', frame=t0 + n * 2)
            piece.keyframe_insert('scale', frame=t0 + n * 2)
            if p.z < 0.1 and n > 1:
                break
            n += 1
        piece.scale = (0.001, 0.001, 0.001)  # 落地之後就不見（埋進雪裡）
        piece.keyframe_insert('scale', frame=t0 + n * 2 + 8)
    # 彈坑：地上一塊焦黑
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=4.6 * big, depth=0.08, location=at + V((0, 0, 0.05)))
    pit = bpy.context.object
    lib.move_to([pit], SET)
    pit.data.materials.append(crater_mat)
    pit.visible_shadow = False
    for f, s in ((0, 0.001), (t0 - 1, 0.001), (t0 + 2, 1.0)):
        pit.scale = (s, s * r.uniform(0.7, 0.9), 1)
        pit.keyframe_insert('scale', frame=f)
    plume = kit.fog(SET, (at.x, at.y, 0), radius=4.5 * big, height=20.0, color=(0.80, 0.86, 1.0), glow=0.04, noise_scale=1.0, seed=t0 + 1, thickness=0.30)  # 往上噴的雪
    for f, v in ((0, 0.0), (t0, 0.0), (t0 + 5, 2.2), (t0 + 22, 0.9), (t0 + 50, 0.0)):
        plume.outputs[0].default_value = v
        plume.outputs[0].keyframe_insert('default_value', frame=f)
    smoke = kit.fog(SET, (at.x, at.y, 2.0), radius=3.4 * big, height=70, color=(0.11, 0.10, 0.11), glow=0.02, noise_scale=0.8, seed=t0, thickness=0.16)  # 黑煙：細一點、淡一點，看不出邊
    for f, v in ((0, 0.0), (t0 + 6, 0.0), (t0 + 26, 0.6), (END + 40, 0.45)):
        smoke.outputs[0].default_value = v
        smoke.outputs[0].keyframe_insert('default_value', frame=f)
    impacts.append(t0)


impact((-16.0, 46.0, 0), 20)
impact((22.0, 54.0, 0), 46, big=1.2)
impact((-52.0, 60.0, 0), 68)
impact((6.0, 36.0, 0), B0 + 26, big=1.2)
impact((-30.0, 50.0, 0), B0 + 50)

bpy.context.view_layer.update()
for o in SET.all_objects:  # 很大的東西不投影（影子的緩衝區會不夠）
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

shots = []

# 1. 高一點的遠景：C-9 的船身和三座避難艙，地平線上的砲一下一下地閃；砲彈一發一發落在避難艙前面
s = Shot('barrage', 0, 83)
shots.append(s)
cam = s.camera([(0, (4.0, -34.0, 12.0), (0.0, 74.0, 7.0)), (84, (3.0, -29.0, 11.0), (0.0, 74.0, 7.0))], lens=26)
for t0 in impacts:
    if t0 < B0:
        kit.shake(cam, t0, t0 + 12, amp=0.3, seed=t0)

# 2. 四號小隊背後：四台機體看著砲彈落在避難艙四周；堡壘和破門者往避難艙走過去
s = Shot('watch', B0, END)
shots.append(s)
for i, (unit, x, y) in enumerate((('lancer', -12.5, -2.0), ('lancer', 12.5, -1.0))):
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), (-x * 0.02, 1, 0))
    a.play(M.idle(unit), start=0, speed=0.08, blend=0, offset=i * 4, end=i * 4 + 12)
for unit, x, y, start in (('bastion', -5.0, -3.0, 8), ('breacher', 4.5, -4.5, 16)):
    a = Actor(s, M.rig(unit), glow=GLOW)
    a.walk(M.walk(unit), start, END - B0 + 1, (x, y, 0), (0, 1, 0), slow=1.5)
    a.place((x, y, 0), (0, 1, 0), frame=0)
    a.play(M.idle(unit), start=0, speed=0.08, blend=0, end=12)
cam = s.camera([(0, (1.0, -27.0, 11.0), (0.0, 62.0, 3.0)), (72, (1.0, -25.0, 10.6), (0.0, 62.0, 3.0))], lens=28)
for t0 in impacts:
    if t0 >= B0:
        kit.shake(cam, t0 - B0, t0 - B0 + 12, amp=0.35, seed=t0)

kit.finish(shots, OUT, opt)
