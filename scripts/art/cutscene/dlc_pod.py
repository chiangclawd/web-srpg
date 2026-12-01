# 外傳第一關結尾的過場動畫：工蜂拖的東西。夜裡的霜原，一台翻倒的工蜂身後拖著一具冬眠艙，艙蓋上結著霜、透著青光；
# 林的槍騎兵走過去，在艙旁邊單膝跪下。艙裡的光慢慢地一明一暗（裡面的人還有心跳）。
# 一段影片 cs_pod（6 秒；遊戲裡的名字是 dlc_cs_pod），配「（一具冬眠艙，艙蓋上結著新的霜。……）」那一句，蓋到士官長說完；
# 這一段沒有插圖，播完停在最後一格。人不進鏡頭（艙蓋是結霜的），只看得到光。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_pod.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
END = 143
POD = V((2.0, 14.0, 0.0))
KNEEL = M.motion('motions_a', 'Kneel_on_One_Knee_and_Stand')  # 從跪著站起來的動作：倒著播就是跪下去

# ---------- 佈景：夜裡的霜原 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world()
lib.planet(SET, direction=(0.55, 0.78, 0.30), radius=1250)
lib.snowfield(SET, size=1200, stage=[(x, y) for x in (-20, 0, 20) for y in range(-30, 70, 20)], flat=30, rough=1.8, seed=33)
lib.snowfall(SET, center=(0, 12, 0), box=(120, 110, 45), count=6500)
key = lib.sun(SET, direction=(-0.35, -0.55, 0.62), energy=float(opt.get('moon', 2.2)))
key.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
rim = lib.sun(SET, direction=(0.7, 0.6, 0.25), energy=0.9, color=(0.35, 0.75, 0.9))
rim.data.use_shadow = False
rnd = random.Random(35)
for x, y, size in ((-26, 34, 12), (30, 40, 14), (-40, 10, 9), (38, 8, 8), (4, 52, 16)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.5), rot=(0, 0, rnd.uniform(0, 6.2)))
for x, y in ((-16, 26), (20, 24)):  # 清掉的巢：打壞的殘骸
    lib.prop(SET, M.set('wreck_debris'), size=7.0, loc=(x, y, -0.3), rot=(0, 0, rnd.uniform(0, 6.2)))

# 翻倒的工蜂：側躺在雪地上，眼睛是暗的
worker = lib.prop(SET, M.model('worker'), size=4.6, loc=(9.6, 16.4, 1.9), rot=(math.radians(105), math.radians(12), math.radians(-40)), glow=(0.25, 0.0), glow_from='red')  # 翻過去、腳朝上
kit.sparks(SET, (9.0, 15.6, 1.6), 0, END, count=4, reach=1.2, power=2500, seed=9, size=0.4)

# 冬眠艙：橫躺在一副雪橇上。深色的艙身，上半是一片結霜的艙蓋，裡面透出青色的光
steel = kit.flat('pod_body', (0.02, 0.03, 0.05), (0.07, 0.10, 0.15), (0.22, 0.28, 0.38), gain=2.4)
dark = kit.flat('pod_dark', (0.008, 0.012, 0.02), (0.03, 0.04, 0.06), (0.10, 0.12, 0.17), gain=2.2)
frost = kit.emit('pod_frost', (0.22, 0.80, 1.0), 1.0)  # 夠青：太淡的話分不出是光還是積雪
L, W, H = 3.4, 1.5, 1.2  # 長、寬、高
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=28, ring_count=14, location=POD + V((0, 0, 0.55 + H / 2)))
body = bpy.context.object
lib.move_to([body], SET)
bpy.ops.object.shade_smooth()
body.scale = (L, W, H)
body.data.materials.append(steel)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=28, ring_count=14, location=POD + V((0.1, 0, 0.55 + H / 2 + 0.16)))
lid = bpy.context.object
lib.move_to([lid], SET)
bpy.ops.object.shade_smooth()
lid.scale = (L * 0.78, W * 0.80, H * 0.86)
lid.data.materials.append(frost)
lid.visible_shadow = False
for sx in (-1, 1):  # 艙身兩頭的箍
    kit.box(SET, POD + V((sx * L * 0.36, 0, 0.55 + H / 2)), (0.16, W * 0.9, H * 0.84), dark)
for sy in (-1, 1):  # 雪橇的滑板
    kit.box(SET, POD + V((0, sy * 0.55, 0.18)), (L * 1.05, 0.18, 0.2), dark)
    for sx in (-1, 1):
        kit.box(SET, POD + V((sx * L * 0.3, sy * 0.55, 0.42)), (0.14, 0.14, 0.5), dark)
hook = bpy.data.objects.new('pod_hook', None)  # 拖著它的纜繩：一頭扣在艙尾的環上，一頭在工蜂身上，中間垂到雪地
SET.objects.link(hook)
hook.location = POD + V((L * 0.5 - 0.05, 0, 0.55 + H / 2))
tow = bpy.data.objects.new('worker_tow', None)
SET.objects.link(tow)
tow.location = (8.6, 15.8, 1.5)
kit.sag_rope(SET, hook, tow, dark, width=0.08, sag=0.9, parts=6)
kit.box(SET, POD + V((L * 0.5, 0, 0.55 + H / 2)), (0.3, 0.5, 0.5), dark)
# 心跳：艙裡的光慢慢地一明一暗
pulse = [(0, 0.45)]
for k in range(6):
    t0 = 8 + k * 26
    pulse += [(t0, 0.45), (t0 + 4, 3.2), (t0 + 9, 0.9), (t0 + 13, 2.4), (t0 + 20, 0.45)]
kit.strength(frost, pulse)
heart = bpy.data.lights.new('heart', 'POINT')
heart.color = (0.55, 0.92, 1.0)
heart.use_shadow = False
heart_ob = bpy.data.objects.new('heart', heart)
SET.objects.link(heart_ob)
heart_ob.location = POD + V((0, -1.2, 2.2))
aura = kit.halo(SET, POD + V((0.1, 0, 1.5)), size=1.5, color=(0.35, 0.88, 1.0), alpha=0.4)  # 跟著心跳一脹一縮的一圈青光
for f, v in pulse:
    heart.energy = v * float(opt.get('heart', 9000))
    heart.keyframe_insert('energy', frame=f)
    aura.scale = (0.4 + v * 0.3,) * 3
    aura.keyframe_insert('scale', frame=f)

LIN = V((-3.4, 11.6, 0))  # 林跪下來的地方：艙的左前方
FACE = V((1.0, 0.45, 0))


def others(shot):
    """站在後面的三台：堡壘（士官長）、另一台槍騎兵、薇的座機"""
    for i, (unit, x, y, face) in enumerate((('bastion', -11.5, 21.0, (1, -0.4, 0)), ('lancer', 13.5, 9.0, (-1, 0.5, 0)), ('vesper', -3.0, 30.0, (0.3, -1, 0)))):
        a = Actor(shot, M.rig(unit), glow=GLOW).place((x, y, 0), face)
        a.play(M.idle(unit), start=0, speed=0.08, blend=0, offset=(26 if unit == 'vesper' else i * 4), end=(40 if unit == 'vesper' else i * 4 + 12))


shots = []

# 1. 貼著地面的遠景：翻倒的工蜂拖著一具發著青光的艙；林的槍騎兵走過去，其他人站在後面看著
s = Shot('find', 0, 71)
shots.append(s)
others(s)
lin = Actor(s, M.rig('lancer'), glow=GLOW)
kit.walk_to(lin, M.walk('lancer'), M.idle('lancer'), 0, 52, LIN - FACE.normalized() * 9.1, FACE)
s.camera([(0, (-1.0, -13.0, 2.4), (3.0, 14.0, 2.6)), (72, (-0.5, -10.5, 2.2), (3.0, 14.0, 2.4))], lens=26)

# 2. 艙的近景：艙蓋上的霜、裡面一明一暗的光；林的槍騎兵在旁邊單膝跪下去
s = Shot('pod', 72, 143)
shots.append(s)
others(s)
lin = Actor(s, M.rig('lancer'), glow=GLOW).place(LIN, FACE)
lin.play(KNEEL, start=2, speed=0.75, blend=0, reverse=True, offset=4, end=50)
print('GROUND lin moved by up to %.2f m' % kit.ground(lin, s.f0, s.f1, lift_up=False))
print('LOWEST', [round(kit.lowest(lin, s.f0 + k), 2) for k in (0, 12, 24, 40, 60, 71)])
s.camera([(0, (8.0, 1.5, 2.0), (-0.4, 13.0, 3.2)), (72, (7.2, 3.0, 2.0), (-0.4, 13.0, 2.9))], lens=28)

kit.finish(shots, OUT, opt)
