# 外傳第七關開頭的過場動畫：C-7 艙段中央。白色的「裁決」單膝跪在兩根綁著炸藥的柱子中間；合唱開始了 ——
# 牆腳的機群眼睛一台接一台亮成紅色，兩面牆的艙跟著一明一暗。然後四號小隊（堡壘、兩台槍騎兵、破門者）沿著走道走過來接它。
# 一段影片 cs_chorus（6 秒；遊戲裡的名字是 dlc_cs_chorus），配「C-7 艙段中央。「裁決」跪在地上，駕駛艙是空的。合唱開始了。」那一句；
# 這一段沒有插圖，播完停在最後一格。峽谷是 kit.canyon()（跟主線第五關、外傳第二關同一個地方）。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_chorus.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
RED = dict(glow=(0.25, 2.2), glow_from='red')
END = 143
FLOOR = 0.4  # 走道的頂面
HALE = V((0.0, 128.0, FLOOR))
T_SING = 14  # 合唱開始的那一格
KNEEL = M.motion('motions_a', 'Kneel_on_One_Knee_and_Stand')  # 從跪著站起來的動作：只取開頭跪著的那幾格

# ---------- 佈景 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.003, 0.008, 0.012), zenith=(0.0, 0.002, 0.004), stars=0)
mats = kit.canyon(SET, haze=float(opt.get('haze', 0.03)), low=float(opt.get('low', 0.3)))
kit.fill(SET, (0.1, -0.5, 0.85), energy=float(opt.get('key', 0.42)), color=(0.62, 0.86, 1.0), shadow=True)
kit.fill(SET, (0.0, 0.7, 0.4), energy=0.14, color=(0.45, 0.9, 1.0))
# 合唱：兩面牆的艙一明一暗（像在跟著唱）
beat = [(0, 1.8), (T_SING, 1.8)]
for k in range(9):
    beat += [(T_SING + 6 + k * 16, 3.6), (T_SING + 14 + k * 16, 1.5)]
kit.strength(mats['lit'], beat)


def lamp(loc, color, energy, col=SET):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# 兩根承重柱和綁在上面的炸藥（燈已經滅了：爆破沒有引爆）
charge = kit.flat('charge', (0.03, 0.03, 0.035), (0.10, 0.10, 0.11), (0.30, 0.29, 0.28), gain=1.6)
strap = kit.flat('charge_strap', (0.015, 0.012, 0.01), (0.05, 0.04, 0.03), (0.16, 0.13, 0.10), gain=1.6)
hazard = kit.flat('charge_hazard', (0.12, 0.08, 0.01), (0.46, 0.33, 0.04), (0.95, 0.72, 0.12), gain=1.8)
PILLAR = 15.5
for side in (-1, 1):
    px, py = side * PILLAR, HALE.y + 9.0
    kit.box(SET, (px, py, 45), (3.6, 3.6, 90), mats['steel'])
    for z in (10, 24, 38):
        kit.box(SET, (px, py, z), (4.2, 4.2, 0.8), mats['dark'])
    for z in (2.6, 5.4, 8.2):
        kit.box(SET, (px, py - 2.4, z), (3.0, 1.2, 2.2), charge)
        kit.box(SET, (px, py - 2.4, z - 1.0), (3.9, 1.5, 0.25), strap)
        kit.box(SET, (px, py - 2.4, z + 1.0), (3.9, 1.5, 0.25), strap)
        kit.box(SET, (px, py - 3.02, z), (3.02, 0.06, 0.5), hazard)  # 每一包上面一道黃色的警示帶
    kit.cable(SET, V((px - side * 1.2, py - 3.1, 1.6)), V((px - side * 4.5, py - 7.0, 0.5)), strap, width=0.14)  # 引線拉到地上的起爆器
    kit.box(SET, (px - side * 4.9, py - 7.4, 0.9), (1.5, 1.1, 1.0), charge)
lamp((0, HALE.y - 9, 14), (1.0, 0.90, 0.78), float(opt.get('top', 15000)))  # 打在「裁決」身上的一點暖光
red_wash = lamp((0, HALE.y + 30, 20), (1.0, 0.16, 0.08), 0.0)  # 合唱開始之後，整條峽谷染上一層紅
for f, w in ((0, 0), (T_SING, 0), (T_SING + 40, float(opt.get('wash', 120000)))):
    red_wash.data.energy = w
    red_wash.data.keyframe_insert('energy', frame=f)

# 機群：牆腳兩排。眼睛原本只有一點點紅，合唱開始之後從「裁決」附近往兩頭一台接一台亮起來
rnd = random.Random(31)
spots = []
for side in (-1, 1):
    for i in range(34):
        y = 40 + i * 9.0 + rnd.uniform(-2, 2)
        if abs(y - HALE.y - 9) < 9:
            continue  # 柱子那裡
        spots.append((side * rnd.uniform(18.5, 25.5), y, 0.0, lib.yaw_to(V((-side, rnd.uniform(-0.25, 0.25), 0)))))
eye = kit.emit('chorus_eye', (1.0, 0.06, 0.03), float(opt.get('eye', 5.0)))
for k, (unit, size, front, high) in enumerate((('worker', 4.4, 1.8, 1.7), ('hunter', 6.4, 2.8, 2.0))):
    mine = [s for j, s in enumerate(spots) if (j % 3 == 2) == (k == 1)]
    roots, fx = kit.crowd(SET, M.model(unit), mine, size=size, **RED)
    for node in fx['dim']:
        node.outputs[0].default_value = 0.6
    for root, (x, y, z, a) in zip(roots, mine):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=8, ring_count=5)
        dot = bpy.context.object
        lib.move_to([dot], SET)
        dot.parent = root
        dot.location = (0, -front, high)
        dot.data.materials.append(eye)
        dot.visible_shadow = False
        on = T_SING + abs(y - HALE.y) / 170.0 * 44 + rnd.uniform(-3, 3)
        for f, s in ((0, 0.28), (on, 0.28), (on + 4, 1.5), (on + 12, 1.0)):
            dot.scale = (s, s * 0.5, s)
            dot.keyframe_insert('scale', frame=int(f))


def arbiter(shot):
    """「裁決」單膝跪著，面朝入口（-Y）。跪姿的膝蓋會比腳底低：量出來，抬一半（膝蓋和前腳各差一點點）"""
    a = Actor(shot, M.rig('arbiter'), glow=GLOW).place(HALE, (0, -1, 0))
    a.play(KNEEL, start=0, speed=0.02, blend=0, offset=4, end=6)
    sink = FLOOR - kit.lowest(a, shot.f0)
    a.root.location.z += sink * 0.5
    print('KNEEL %s sink %.2f' % (shot.name, sink))
    return a


shots = []

# 1. 入口這一側、貼著地面：「裁決」跪在兩根柱子中間，背後的峽谷裡紅眼一台接一台亮起來，兩面牆的艙一明一暗
s = Shot('chorus', 0, 71)
shots.append(s)
arbiter(s)
s.camera([(0, (3.2, 111.0, 2.8), (0, 128, 5.4)), (72, (2.8, 113.5, 3.0), (0, 128, 5.2))], lens=25)

# 2. 退到四號小隊背後：堡壘、兩台槍騎兵和破門者沿著走道走向跪著的「裁決」，在它前面停下
s = Shot('pickup', 72, 143)
shots.append(s)
arbiter(s)
for i, (unit, x, y) in enumerate((('bastion', -5.0, 106.0), ('lancer', -11.0, 100.0), ('lancer', 11.0, 99.0), ('breacher', 4.2, 104.0))):  # 分站兩邊，中間看得到跪著的「裁決」
    a = Actor(s, M.rig(unit), glow=GLOW)
    kit.walk_to(a, M.walk(unit), M.idle(unit), 0, 40 + i * 5, (x, y, FLOOR), (0, 1, 0))
s.camera([(0, (1.0, 80.0, 13.5), (0, 128, 3.0)), (72, (0.8, 84.0, 12.6), (0, 128, 3.0))], lens=26)

kit.finish(shots, OUT, opt)
