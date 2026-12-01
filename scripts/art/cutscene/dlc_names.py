# 外傳第十二關結尾的過場動畫：報名字。黎明的冰原上，四號小隊的四台機體站成一排，艾可飄到它們面前，
# 一台一台看過去；它們胸口的燈一台接一台亮起來（一個一個報上全名）。沒有人物。
# 一段影片 cs_names（6 秒；遊戲裡的名字是 dlc_cs_names），第二個鏡頭的構圖跟插圖 dlc_cg_names 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_names.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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

# ---------- 佈景：黎明的冰原（跟主線結局同一個早晨），打完仗的殘骸還在冒煙 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world()
lib.planet(SET, direction=(0.34, 0.92, 0.22), radius=1150, sun=(-0.5, -0.5, 0.5))
DAWN = dict(tones=((0.10, 0.12, 0.25), (0.30, 0.33, 0.52), (0.72, 0.64, 0.70)), haze=(0.82, 0.52, 0.40))
lib.snowfield(SET, size=2000, stage=[(x, 14) for x in range(-30, 40, 12)] + [(0, y) for y in range(-30, 30, 15)], flat=30, rough=2.4, seed=14, **DAWN)
sun = lib.sun(SET, direction=(0.55, 0.75, 0.28), energy=1.9, color=(1.0, 0.70, 0.48))
sun.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
sky = lib.sun(SET, direction=(-0.3, -0.6, 0.7), energy=1.2, color=(0.62, 0.74, 1.0))
sky.data.use_shadow = False
rnd = random.Random(17)
for x, y, size in ((-34, 30, 10), (40, 34, 12), (-60, 70, 15), (62, 80, 14)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.5), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.30, 0.32, 0.50))
for i, (x, y) in enumerate(((-46, 50), (50, 58), (8, 90))):
    lib.prop(SET, M.set('wreck_debris'), size=9, loc=(x, y, -0.4), rot=(0, 0, rnd.uniform(0, 6.2)))
    smoke = kit.fog(SET, (x, y, 2), radius=8.5, height=70, color=(0.16, 0.14, 0.15), glow=0.04, noise_scale=0.9, seed=i, thickness=0.28)
    smoke.outputs[0].default_value = 1.4
bpy.context.view_layer.update()
for o in SET.all_objects:
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

ROW = (('bastion', -13.5, 15.0), ('lancer', -4.5, 16.5), ('lancer', 4.5, 16.0), ('breacher', 13.5, 14.5))
T_FIRST = 72 + 10  # 第一台胸口的燈亮起來的那一格
EACH = 13  # 一台接一台隔幾格


def squad(shot):
    """四台機體面朝鏡頭這一邊站成一排。第二個鏡頭裡，它們身上的燈一台接一台亮一下（報上名字）"""
    for i, (unit, x, y) in enumerate(ROW):
        a = Actor(shot, M.rig(unit), glow=GLOW).place((x, y, 0), (-x * 0.015, -1, 0))
        a.play(M.idle(unit), start=0, speed=0.1, blend=0, offset=i * 5, end=i * 5 + 12)
        t = T_FIRST + i * EACH
        for node in a.glow:
            for f, v in ((0, 1.4), (t, 1.4), (t + 4, 6.0), (t + 12, 2.4), (END, 2.4)):
                node.outputs[0].default_value = v
                node.outputs[0].keyframe_insert('default_value', frame=f)
        # 亮的那一下：胸口前面一團青白色的光閃一下，之後留著一小點（打燈的話雪地會整片變白、影子不見）
        flare = kit.halo(shot.col, (x, y - 2.6, 4.9), size=1.0, color=(0.55, 0.95, 1.0), alpha=0.95)
        for f, k in ((0, 0.01), (t, 0.01), (t + 4, 2.4), (t + 12, 0.9), (END, 0.9)):
            flare.scale = (k, k, k)
            flare.keyframe_insert('scale', frame=f)


shots = []

# 1. 艾可沿著那一排機體飄過去，一台一台抬頭看
s = Shot('ask', 0, 71)
shots.append(s)
squad(s)
echo = kit.drone(s, M.model('echo'), (-11.0, 7.5, 3.0), drift=(20.0, 0.6, 0.4))
echo.root.rotation_euler = (0, 0, math.pi)  # 臉朝那一排機體
s.camera([(0, (-17.0, -7.0, 3.4), (-6, 15, 5.2)), (72, (3.0, -8.0, 3.6), (9, 15, 5.2))], lens=26)

# 2. 艾可在中間、背對鏡頭，四台機體一台接一台亮起胸口的燈（原本前景有薇的機體，會擋住第一台的燈，拿掉了）
s = Shot('answer', 72, 143)
shots.append(s)
squad(s)
echo = kit.drone(s, M.model('echo'), (1.5, 4.0, 3.0), drift=(0.0, 0.8, 0.3))
echo.root.rotation_euler = (0, 0, math.pi)
s.camera([(0, (2.0, -15.5, 5.6), (0, 15, 5.2)), (72, (1.6, -14.0, 5.4), (0, 15, 5.2))], lens=24)

kit.finish(shots, OUT, opt)
