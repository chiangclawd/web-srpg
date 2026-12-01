# 主線第十二關結尾的過場動畫：天亮了。「審判」在冰原上單膝跪下，胸口的艙蓋亮起來；兩邊的議會軍站著不動。
# 沒有人物（元帥走出來是後面的插圖和對話）。一段影片 cs_m12（6 秒），配「（「審判」單膝跪了下去。……）」那一句，
# 第二個鏡頭的構圖跟插圖 cg_tribunal 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/m12_tribunal.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
kit.volumetrics(far=500.0)
V = Vector
GLOW = (0.16, 1.4)
END = 143
KNEEL = M.motion('motions_a', 'Kneel_on_One_Knee_and_Stand')  # 這個動作是從跪著站起來：倒著播就是跪下去

# ---------- 佈景：黎明的冰原，「審判」站在中間，面朝 -Y（小隊這邊） ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world()
lib.planet(SET, direction=(-0.30, 0.93, 0.20), radius=1150, sun=(0.6, -0.3, 0.5))
DAWN = dict(tones=((0.10, 0.12, 0.25), (0.30, 0.33, 0.52), (0.72, 0.64, 0.70)), haze=(0.82, 0.52, 0.40))  # 天剛亮：雪地還是藍紫色的，只有迎光的地方染上粉色
lib.snowfield(SET, size=2000, stage=[(0, y) for y in range(-30, 90, 20)] + [(-32, 50), (32, 50)], flat=34, rough=2.4, seed=8, **DAWN)
sun = lib.sun(SET, direction=(0.55, 0.75, 0.28), energy=1.9, color=(1.0, 0.70, 0.48))  # 剛升起來的太陽，從右後方照過來
sun.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
sky = lib.sun(SET, direction=(-0.3, -0.6, 0.7), energy=1.2, color=(0.62, 0.74, 1.0))  # 天空的冷光，照在朝鏡頭的這一面
sky.data.use_shadow = False
rnd = random.Random(12)
for x, y, size in ((-30, 14, 9), (36, 22, 11), (-58, 60, 15), (64, 76, 14), (-16, 78, 8)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.5), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.30, 0.32, 0.50))
# 打完仗留下的殘骸，還在冒煙
for i, (x, y) in enumerate(((-44, 34), (48, 46), (-10, 96), (20, 70))):
    lib.prop(SET, M.set('wreck_debris'), size=9, loc=(x, y, -0.4), rot=(0, 0, rnd.uniform(0, 6.2)))
    smoke = kit.fog(SET, (x, y, 2), radius=8.5, height=70, color=(0.16, 0.14, 0.15), glow=0.04, noise_scale=0.9, seed=i, thickness=0.28)
    smoke.outputs[0].default_value = 1.4
    kit.sparks(SET, (x, y, 1.6), 0, END, count=4, reach=1.6, power=4000, seed=20 + i)

TRIBUNAL = V((0, 12, 0))
T_SCALE = 7.5
bpy.context.view_layer.update()
for o in SET.all_objects:
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False


def tribunal(shot, start):
    """「審判」：從鏡頭裡的第 start 格開始跪下去（start 是負的就是鏡頭一開始已經跪好了）"""
    a = Actor(shot, M.rig('tribunal'), scale=T_SCALE, glow=GLOW).place(TRIBUNAL, (0, -1, 0))
    a.play(KNEEL, start=start, speed=0.75, blend=0, reverse=True, offset=4, end=50)
    # 跪到底之後上身往前低下去、左拳撐在雪地上：光是單膝跪，這台機體穿著裙甲，從正面看像蹲馬步
    done = start + 61
    yaw = lib.yaw_to(V((0, -1, 0)))
    for f, bow in ((start + 34, 0.0), (done + 6, 9.0)):
        a.root.rotation_euler = (math.radians(bow), 0, yaw)
        a.root.keyframe_insert('rotation_euler', frame=shot.f0 + f)
    print('GROUND tribunal moved by up to %.2f m' % kit.ground(a, shot.f0, shot.f1, lift_up=False))  # 膝蓋陷進雪裡，不要把整台抬起來（前腳會離地）
    fist = shot.empty('fist', TRIBUNAL + V((4.2, -5.6, 0.7)))
    f0 = max(shot.f0, shot.f0 + start + 30)
    scene.frame_set(f0)
    bpy.context.view_layer.update()
    hand = a.arm.matrix_world @ a.arm.pose.bones['LeftHand'].head
    for i in range(21):
        u = i / 20
        fist.location = hand.lerp(TRIBUNAL + V((4.2, -5.6, 0.7)), 1 - (1 - u) ** 2) if f0 > shot.f0 else TRIBUNAL + V((4.2, -5.6, 0.7))
        fist.keyframe_insert('location', frame=f0 + i)
    print('FIST gap %.2f m' % lib.reach(a, 'Left', fist, f0, shot.f1, pole=(1, 0, 0.3)))
    return a


def troopers(shot):
    """兩邊的議會軍制式機：站著不動"""
    for i in range(12):
        side = -1 if i < 6 else 1
        j = i % 6
        x = side * (24 + (j % 3) * 9.5 + (j // 3) * 3)
        y = 34 + (j // 3) * 12 + (j % 3) * 2
        a = Actor(shot, M.rig('lancer'), glow=GLOW).place((x, y, 0), (-side * 0.25, -1, 0))
        a.play(M.idle('lancer'), start=0, speed=0.1, blend=0, offset=j * 3, end=j * 3 + 12)


shots = []

# 1. 斜前方的低角度：「審判」慢慢單膝跪下去
s = Shot('kneel', 0, 83)
shots.append(s)
tribunal(s, 4)
troopers(s)
s.camera([(0, (17.0, -11.0, 3.0), (0, 12, 9.6)), (84, (15.5, -9.5, 3.2), (0, 12, 6.6))], lens=28)

# 2. 跟插圖 cg_tribunal 同一個構圖：獵犬和雨燕背對鏡頭站在前面，「審判」跪在中間，胸口的艙蓋亮起來；兩邊是議會軍，後面是行星和朝霞
s = Shot('yield', 84, 143)
shots.append(s)
big = tribunal(s, -70)
troopers(s)
Actor(s, M.rig('hound'), glow=GLOW).place((-7.0, 1.5, 0), (0.2, 1, 0)).play(M.idle('hound'), start=0, speed=0.1, blend=0, end=10)
Actor(s, M.rig('swift'), glow=GLOW).place((8.0, 0.5, 0), (-0.2, 1, 0)).play(M.idle('swift'), start=0, speed=0.1, blend=0, end=10)
kit.drone(s, M.model('echo'), (-3.2, 1.5, 1.9), drift=(0.0, 0.8, 0.2)).root.rotation_euler = (0, 0, math.pi)
bpy.context.view_layer.update()
scene.frame_set(s.f1)
chest = big.arm.matrix_world @ big.arm.pose.bones['Hips'].head + V((0, -3.4, 1.6))  # 腰上面一點、身體正前方：再高的話（它低著頭）會蓋到臉
hatch = bpy.data.lights.new('hatch', 'POINT')
hatch.color = (1.0, 0.62, 0.30)
hatch.use_shadow = False
hatch_ob = bpy.data.objects.new('hatch', hatch)
s.col.objects.link(hatch_ob)
hatch_ob.location = chest
glare = kit.halo(s.col, chest, size=0.6, color=(1.0, 0.60, 0.24), alpha=0.9)
for f, w, k in ((0, 0, 0.02), (18, 0, 0.02), (30, 26000, 1.0), (60, 18000, 0.8)):
    hatch.energy = w
    hatch.keyframe_insert('energy', frame=s.f0 + f)
    glare.scale = (k, k, k)
    glare.keyframe_insert('scale', frame=s.f0 + f)
s.camera([(0, (0.5, -13.5, 5.0), (0, 12, 6.0)), (60, (0.3, -12.5, 4.8), (0, 12, 5.8))], lens=20)

kit.finish(shots, OUT, opt)
