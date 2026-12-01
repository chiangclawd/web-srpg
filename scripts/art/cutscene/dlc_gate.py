# 外傳第二關結尾的過場動畫：閘門打開。四號小隊站在閘門前，門往兩邊滑開，後面是一道峽谷，
# 兩側的冬眠艙從腳邊一路排到看不見的地方，大半亮著燈。一段影片 cs_gate（6 秒；遊戲裡的名字是 dlc_cs_gate），
# 第一個鏡頭的構圖跟插圖 dlc_cg_gate 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_gate.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
END = 143
T_OPEN = 12  # 門開始滑開的那一格
SLIDE = 62  # 滑開要幾格

# ---------- 佈景：閘門在 y=0，小隊這一側是 -Y（暖色的燈），門後的峽谷往 +Y 延伸（青色的艙燈） ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.003, 0.008, 0.012), zenith=(0.0, 0.002, 0.004), stars=0)
steel = kit.flat('gate_steel', (0.012, 0.014, 0.02), (0.045, 0.045, 0.055), (0.15, 0.14, 0.15), noise=0.1, scale=0.08, gain=0.45)
dark = kit.flat('gate_dark', (0.006, 0.008, 0.012), (0.02, 0.024, 0.032), (0.07, 0.08, 0.10), gain=0.4)
W, HGT = 30.0, 26.0  # 門洞的寬和高
kit.box(SET, (0, -30, -0.25), (120, 90, 0.5), steel)  # 小隊這一側的地板
kit.box(SET, (0, 440, -0.25), (70, 900, 0.5), dark)  # 峽谷的底
walk = kit.flat('canyon_walk', (0.02, 0.03, 0.045), (0.06, 0.085, 0.12), (0.18, 0.24, 0.32), gain=1.4)
kit.box(SET, (0, 440, 0.2), (11, 900, 0.4), walk)  # 中間一條走道，兩邊一排地燈
floor_lamp = kit.emit('canyon_lamp', (0.35, 0.9, 1.0), 2.0)
for i in range(70):
    for sx in (-1, 1):
        kit.box(SET, (sx * 5.0, 6 + i * 12.0, 0.45), (0.3, 1.6, 0.12), floor_lamp)
for side in (-1, 1):  # 門洞兩邊的牆和上面的橫樑
    kit.box(SET, (side * (W / 2 + 30), 1.5, 30), (60, 5, 60), steel)
kit.box(SET, (0, 1.5, HGT + 17), (W, 5, 34), steel)
doors = []
for side in (-1, 1):  # 兩扇門，往兩邊滑進牆裡
    door = kit.box(SET, (side * W / 4, 0, HGT / 2), (W / 2, 2.4, HGT), dark)
    for j in range(4):
        kit.box(SET, (0, -0.52, -0.38 + j * 0.25), (0.92, 0.06, 0.03), steel).parent = door
    for f, x in ((0, W / 4), (T_OPEN, W / 4), (T_OPEN + 6, W / 4 + 0.6), (T_OPEN + SLIDE, W / 4 + W / 2 + 0.5)):
        door.location = (side * x, 0, HGT / 2)
        door.keyframe_insert('location', frame=f)
    doors.append(door)
amber = kit.emit('gate_lamp', (1.0, 0.55, 0.16), 2.4)
for side in (-1, 1):  # 門框兩邊的警示燈
    for z in (6, 15):
        kit.box(SET, (side * (W / 2 + 4), -1.3, z), (1.6, 0.4, 0.9), amber)
        lamp = bpy.data.lights.new('gate_lamp', 'POINT')
        lamp.color = (1.0, 0.55, 0.2)
        lamp.energy = 9000
        lamp.use_shadow = False
        ob = bpy.data.objects.new('gate_lamp', lamp)
        ob.location = (side * (W / 2 + 4), -4, z)
        SET.objects.link(ob)
kit.fill(SET, (0.1, -0.5, 0.85), energy=0.35, color=(1.0, 0.72, 0.5), shadow=True)

# 峽谷：兩面高牆，牆上一格一格的冬眠艙，大半亮著；越遠越暗，中間一層薄霧
rnd = random.Random(31)
lit = kit.emit('pod_lit', (0.40, 0.92, 1.0), 1.8)
off = kit.emit('pod_off', (0.02, 0.05, 0.07), 1.0)
pod = None
for side in (-1, 1):
    kit.box(SET, (side * 36, 440, 45), (8, 900, 90), dark)
    for row in range(11):
        z = 3.2 + row * 7.0
        kit.box(SET, (side * 31.2, 440, z - 2.6), (2.2, 900, 0.5), steel)  # 每一層的走道
        for i in range(106):
            y = 8 + i * 8.0 + (row % 2) * 4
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
haze = kit.fog(SET, (0, 450, 0), radius=460, height=80, color=(0.45, 0.9, 1.0), glow=0.012, noise_scale=0.3, falloff=False, thickness=0.03)
low = kit.fog(SET, (0, 450, 0), radius=460, height=5.0, color=(0.55, 0.92, 1.0), glow=0.08, noise_scale=0.6, falloff=False, thickness=0.06)  # 貼著地面的一層霧
low.outputs[0].default_value = 1.0
haze.outputs[0].default_value = float(opt.get('haze', 0.045))  # 夠濃，遠處的艙才會慢慢沒進霧裡，看不到牆的盡頭
# 峽谷的盡頭：一大團濃霧加一面霧色的板子，牆是沒進霧裡的，看不到它在哪裡結束（不然遠處是兩道筆直的牆邊和一塊黑）
deep = kit.fog(SET, (0, 470, 0), radius=150, height=95, color=(0.50, 0.92, 1.0), glow=0.10, noise_scale=0.25, seed=3.0, thickness=0.10)
deep.outputs[0].default_value = 1.0
kit.box(SET, (0, 560, 45), (90, 1.0, 100), kit.emit('canyon_end', (0.13, 0.30, 0.34), 1.0))
spill = bpy.data.lights.new('canyon', 'POINT')  # 門開了之後照到小隊身上的青光
spill.color = (0.45, 0.92, 1.0)
spill.use_shadow = False
spill_ob = bpy.data.objects.new('canyon', spill)
spill_ob.location = (0, 6, 12)
SET.objects.link(spill_ob)
for f, w in ((0, 0), (T_OPEN + 4, 0), (T_OPEN + SLIDE, 90000)):
    spill.energy = w
    spill.keyframe_insert('energy', frame=f)

SQUAD = (('vesper', -9.5, -15.0), ('bastion', -3.0, -13.0), ('lancer', 4.0, -14.5), ('lancer', 10.5, -12.5))


INSIDE = ((-2.8, 26.0), (2.7, 30.5), (-2.5, 37.0), (2.9, 42.0))  # 進了門之後：走道只有十一公尺寬，兩台兩台前後錯開


def squad(shot, forward=0.0):
    for i, (unit, x, y) in enumerate(SQUAD):
        at = (INSIDE[i][0], INSIDE[i][1], 0.4) if forward else (x, y, 0.0)
        a = Actor(shot, M.rig(unit), glow=GLOW).place(at, (-x * 0.01, 1, 0))
        a.play(M.idle(unit), start=0, speed=0.1, blend=0, offset=(26 if unit == 'vesper' else i * 4), end=(40 if unit == 'vesper' else i * 4 + 12))


shots = []

# 1. 跟插圖同一個構圖：小隊背對鏡頭站在閘門前，門往兩邊滑開，青色的光照出來
s = Shot('open', 0, 83)
shots.append(s)
squad(s)
s.camera([(0, (1.0, -41.0, 7.4), (0, 0, 6.8)), (84, (0.8, -39.5, 7.2), (0, 0, 7.4))], lens=24)

# 2. 過了門：鏡頭跟在小隊後面往峽谷深處看，兩面牆的艙一層一層、一路排進霧裡
s = Shot('canyon', 84, 143)
shots.append(s)
squad(s, forward=42.0)  # 小隊已經走進門、站在走道上：有它們才看得出這道峽谷有多大
s.camera([(0, (0.6, 3.0, 6.6), (0, 200, 15)), (60, (0.4, 6.0, 7.4), (0, 200, 17))], lens=22)

kit.finish(shots, OUT, opt)
