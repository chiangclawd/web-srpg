# 主線第五關開頭的過場動畫：C-7 冬眠艙段。小隊走進兩面排滿冬眠艙的峽谷，機群站在兩邊一動也不動（在聽）；
# 峽谷中間，議會軍的爆破班在牆腳裝炸藥，白色的「裁決」背對著小隊，轉過身來。
# 一段影片 cs_m5（8 秒），配「C-7 冬眠艙段。三千個冬眠艙排成一道峽谷，大半還亮著燈。」那一句，
# 一路蓋到海爾少校開口；這一段沒有插圖，播完停在最後一格。峽谷的做法跟外傳的 dlc_gate.py 一樣（同一個地方）。
#
# blender -b --factory-startup -P scripts/art/cutscene/m5_canyon.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
RED = dict(glow=(0.25, 0.9), glow_from='red')
END = 191
HALE = V((0.0, 128.0, 0.4))  # 「裁決」站的地方
T_TURN = 96 + 20  # 它開始轉身的那一格

# ---------- 佈景：峽谷沿著 +Y，兩面牆上一格一格的冬眠艙，中間一條走道 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.003, 0.008, 0.012), zenith=(0.0, 0.002, 0.004), stars=0)
steel = kit.flat('bay_steel', (0.012, 0.014, 0.02), (0.045, 0.045, 0.055), (0.15, 0.14, 0.15), noise=0.1, scale=0.08, gain=0.45)
dark = kit.flat('bay_dark', (0.006, 0.008, 0.012), (0.02, 0.024, 0.032), (0.07, 0.08, 0.10), gain=0.4)
walk = kit.flat('bay_walk', (0.02, 0.03, 0.045), (0.06, 0.085, 0.12), (0.18, 0.24, 0.32), gain=1.4)
Y0, LEN = -60.0, 960.0
MID = Y0 + LEN / 2
kit.box(SET, (0, MID, -0.25), (70, LEN, 0.5), dark)  # 峽谷的底
kit.box(SET, (0, MID, 0.2), (24, LEN, 0.4), walk)  # 中間的走道，兩邊一排地燈
floor_lamp = kit.emit('bay_floor_lamp', (0.35, 0.9, 1.0), 2.0)
for i in range(78):
    for sx in (-1, 1):
        kit.box(SET, (sx * 11.4, Y0 + 6 + i * 12.0, 0.45), (0.3, 1.6, 0.12), floor_lamp)
kit.fill(SET, (0.1, -0.5, 0.85), energy=float(opt.get('key', 0.4)), color=(0.62, 0.86, 1.0), shadow=True)
kit.fill(SET, (0.0, 0.7, 0.4), energy=0.14, color=(0.45, 0.9, 1.0))

rnd = random.Random(31)
lit = kit.emit('pod_lit', (0.40, 0.92, 1.0), 1.8)
off = kit.emit('pod_off', (0.02, 0.05, 0.07), 1.0)
pod = None
for side in (-1, 1):
    kit.box(SET, (side * 36, MID, 45), (8, LEN, 90), dark)
    for row in range(11):
        z = 3.2 + row * 7.0
        kit.box(SET, (side * 31.2, MID, z - 2.6), (2.2, LEN, 0.5), steel)  # 每一層的走道
        for i in range(112):
            y = Y0 + 8 + i * 8.0 + (row % 2) * 4
            at = (side * 30.9, y, z)  # 要凸出牆面一點：斜著看過去才看得到一顆一顆亮著的艙
            if pod is None:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=10, ring_count=6, location=at)
                pod = bpy.context.object
                lib.move_to([pod], SET)
                pod.data.materials.append(lit)
                on_mesh = pod.data
                off_mesh = pod.data.copy()  # 沒亮的艙：同一顆球、另一份材質
                off_mesh.materials[0] = off
                rim_mesh = pod.data.copy()
                rim_mesh.materials[0] = steel
                ob = pod
            else:
                ob = pod.copy()
                SET.objects.link(ob)
                ob.location = at
            ob.scale = (1.6, 2.6, 4.6)
            ob.visible_shadow = False
            ob.data = off_mesh if rnd.random() < 0.2 else on_mesh  # 兩成沒亮
            rim = pod.copy()  # 每一顆艙後面一圈深色的框
            SET.objects.link(rim)
            rim.data = rim_mesh
            rim.location = (side * 31.5, y, z)
            rim.scale = (1.0, 3.5, 5.6)
            rim.visible_shadow = False
haze = kit.fog(SET, (0, MID, 0), radius=LEN / 2, height=80, color=(0.45, 0.9, 1.0), glow=0.012, noise_scale=0.3, falloff=False, thickness=0.03)
low = kit.fog(SET, (0, MID, 0), radius=LEN / 2, height=5.0, color=(0.55, 0.92, 1.0), glow=0.08, noise_scale=0.6, falloff=False, thickness=0.06)  # 貼著地面的一層霧
low.outputs[0].default_value = float(opt.get('low', 0.35))
haze.outputs[0].default_value = float(opt.get('haze', 0.032))
deep = kit.fog(SET, (0, 500, 0), radius=150, height=95, color=(0.50, 0.92, 1.0), glow=0.10, noise_scale=0.25, seed=3.0, thickness=0.10)  # 峽谷的盡頭沒進霧裡
deep.outputs[0].default_value = 1.0
kit.box(SET, (0, 590, 45), (90, 1.0, 100), kit.emit('canyon_end', (0.13, 0.30, 0.34), 1.0))


def lamp(loc, color, energy, col=SET, kind='POINT'):
    data = bpy.data.lights.new('lamp', kind)
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# 機群：沿著兩面牆腳站成兩排，面朝走道，一動也不動。眼睛只有一點點紅（沒有在唱歌，在聽）
spots = []
for side in (-1, 1):
    for i in range(30):
        y = -30 + i * 9.5 + rnd.uniform(-2, 2)
        if abs(y - HALE.y) < 26:
            continue  # 爆破班工作的那一段清空了
        spots.append((side * rnd.uniform(18.5, 25.5), y, 0.0, lib.yaw_to(V((-side, rnd.uniform(-0.25, 0.25), 0)))))
eye = kit.emit('listen_eye', (1.0, 0.07, 0.04), float(opt.get('eye', 3.5)))
for k, (unit, size, front, high) in enumerate((('worker', 4.4, 1.8, 1.7), ('hunter', 6.4, 2.8, 2.0))):
    mine = [s for j, s in enumerate(spots) if (j % 3 == 2) == (k == 1)]
    roots, fx = kit.crowd(SET, M.model(unit), mine, size=size, **RED)
    for node in fx['dim']:
        node.outputs[0].default_value = 0.55
    for root in roots:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, segments=8, ring_count=5)
        dot = bpy.context.object
        lib.move_to([dot], SET)
        dot.parent = root
        dot.location = (0, -front, high)
        dot.scale = (1, 0.5, 1)
        dot.data.materials.append(eye)
        dot.visible_shadow = False

# 爆破班：牆腳一包一包的炸藥（橘燈在閃）、兩盞工作燈、兩台槍騎兵對著牆、兩台堡壘站在「裁決」兩邊
charge = kit.flat('charge', (0.03, 0.03, 0.035), (0.10, 0.10, 0.11), (0.30, 0.29, 0.28), gain=1.6)
strap = kit.flat('charge_strap', (0.015, 0.012, 0.01), (0.05, 0.04, 0.03), (0.16, 0.13, 0.10), gain=1.6)
blink = kit.emit('charge_blink', (1.0, 0.45, 0.10), 1.0)
blink2 = kit.emit('charge_blink2', (1.0, 0.45, 0.10), 1.0)  # 跟另一顆錯開閃
kit.strength(blink, [(f, 9.0 if (f // 9) % 2 == 0 else 1.2) for f in range(0, END + 10, 9)])
kit.strength(blink2, [(f, 9.0 if (f // 9) % 2 == 1 else 1.2) for f in range(0, END + 10, 9)])
PILLAR = 15.5  # 兩根承重柱離走道中線多遠
for side in (-1, 1):
    px, py = side * PILLAR, HALE.y + 9.0
    kit.box(SET, (px, py, 45), (3.6, 3.6, 90), steel)  # 承重柱
    for z in (10, 24, 38):
        kit.box(SET, (px, py, z), (4.2, 4.2, 0.8), dark)
    for k, z in enumerate((2.6, 5.4, 8.2)):  # 柱子朝鏡頭的那一面，由下往上綁了三包炸藥，每一包上面一顆在閃的燈
        kit.box(SET, (px, py - 2.4, z), (3.0, 1.2, 2.2), charge)
        kit.box(SET, (px, py - 2.4, z - 1.0), (3.9, 1.5, 0.25), strap)
        kit.box(SET, (px, py - 2.4, z + 1.0), (3.9, 1.5, 0.25), strap)
        kit.box(SET, (px - side * 0.7, py - 3.06, z + 0.2), (0.7, 0.12, 0.7), blink if k % 2 == 0 else blink2)
        kit.halo(SET, (px - side * 0.7, py - 3.2, z + 0.2), size=0.9, color=(1.0, 0.5, 0.12), alpha=0.45)
    kit.cable(SET, V((px - side * 1.2, py - 3.1, 1.6)), V((px - side * 4.5, py - 7.0, 0.5)), strap, width=0.14)  # 引線拉到地上的起爆器
    kit.box(SET, (px - side * 4.9, py - 7.4, 0.9), (1.5, 1.1, 1.0), charge)
    kit.box(SET, (px - side * 4.9, py - 7.98, 1.1), (0.5, 0.06, 0.3), blink)
    lamp((px - side * 2.5, py - 5.0, 4.5), (1.0, 0.5, 0.15), 5000)
    kit.box(SET, (side * 20.0, HALE.y - 3, 4.0), (0.35, 0.35, 8.0), charge)  # 工作燈的架子：一根桿子、上面一顆燈
    kit.box(SET, (side * 20.0, HALE.y - 3, 8.2), (0.9, 0.5, 0.6), kit.emit('work_lamp_%d' % side, (1.0, 0.84, 0.60), 4.0))
    kit.halo(SET, (side * 20.0, HALE.y - 3.4, 8.2), size=1.6, color=(1.0, 0.82, 0.56), alpha=0.5)
    lamp((side * 16.0, HALE.y - 5, 8.0), (1.0, 0.84, 0.62), float(opt.get('work', 6000)))
lamp((0, HALE.y - 10, 15), (1.0, 0.90, 0.78), float(opt.get('top', 16000)))  # 從上面打在「裁決」身上：整條峽谷裡只有它是暖色的

SQUAD = (('hound', -3.2, 0.0), ('anvil', 4.2, -2.5), ('vesper', -7.6, -7.0), ('swift', 8.6, -9.0))


def squad(shot, y0, start, stop):
    """小隊沿著走道往 +Y 走。y0 是領頭的獵犬在這個鏡頭開始的位置；stop 是停下來的那一格（None 就一路走）"""
    n = shot.f1 - shot.f0 + 1
    for i, (unit, x, dy) in enumerate(SQUAD):
        a = Actor(shot, M.rig(unit), glow=GLOW)
        if stop is None:
            a.walk(M.walk(unit), start, n, (x, y0 + dy, 0.4), (0, 1, 0), phase=i * 0.23)
        else:
            kit.walk_to(a, M.walk(unit), M.idle(unit), start, stop + i * 5, (x, y0 + dy, 0.4), (0, 1, 0))


shots = []

# 1. 小隊背後的高處：四台機體和艾可走進峽谷，兩面牆的艙一層一層排進霧裡，牆腳站著兩排不動的機群
s = Shot('canyon', 0, 95)
shots.append(s)
squad(s, 14.0, 0, None)
kit.drone(s, M.model('echo'), (0.6, 17.0, 2.8), drift=(0.0, 16.0, 0.0)).root.rotation_euler = (0, 0, math.pi)
s.camera([(0, (1.5, -34.0, 15.0), (0, 150, 9.5)), (96, (1.0, -24.0, 13.0), (0, 150, 10.5))], lens=22)

# 2. 小隊眼裡看到的：爆破班在兩根承重柱的柱腳裝炸藥，白色的「裁決」背對著這邊，轉過身來
s = Shot('arbiter', 96, 191)
shots.append(s)
arb = Actor(s, M.rig('arbiter'), glow=GLOW).place(HALE, (0, 1, 0))
arb.play(M.idle('arbiter'), start=0, speed=0.1, blend=0, end=10)
yaw = lib.yaw_to(V((0, 1, 0)))
kit.turn(arb.root, T_TURN, T_TURN + 30, yaw, yaw + math.pi)
for side in (-1, 1):
    b = Actor(s, M.rig('bastion'), glow=GLOW).place((side * 7.2, HALE.y + 7.5, 0.4), (-side * 0.15, -1, 0))  # 堡壘站在它後面兩側
    b.play(M.idle('bastion'), start=0, speed=0.1, blend=0, offset=side + 3, end=side + 14)
    # 槍騎兵側身對著柱子（從鏡頭看是側面），靠鏡頭這一邊的手伸到中間那包炸藥上：看得出是在裝
    ln = Actor(s, M.rig('lancer'), glow=GLOW).place((side * (PILLAR - 4.4), HALE.y + 9.0 - 3.2, 0.0), (side, 0.12, 0))
    ln.play(M.idle('lancer'), start=0, speed=0.02, blend=0, end=2)
    hand = s.empty('charge_hand', (side * (PILLAR - 1.7), HALE.y + 9.0 - 3.3, 5.2))
    for f, dz in ((0, 0.0), (40, 0.5), (70, -0.2), (96, 0.3)):  # 手在炸藥上上下摸
        hand.location.z = 5.2 + dz
        hand.keyframe_insert('location', frame=s.f0 + f)
    print('REACH %s gap %.2f m' % ('R' if side > 0 else 'L', lib.reach(ln, 'Right' if side > 0 else 'Left', hand, s.f0, s.f1, pole=(0, -1, -0.3))))
s.camera([(0, (2.5, 96.0, 4.8), (0, 128, 5.8)), (96, (2.0, 100.0, 4.6), (0, 128, 5.6))], lens=30)

kit.finish(shots, OUT, opt)
