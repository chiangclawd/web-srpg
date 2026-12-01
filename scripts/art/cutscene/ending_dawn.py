# 主線結局的過場動畫：天亮了。機群排成一路一路走回船上，眼睛是藍的；小隊站在雪坡上看著。
# 沒有人物（人物在後面的插圖裡）。一段影片 cs_ending（7 秒），配「天亮的時候，機群都回到了原位。沒有一台再去抓人。」那一句，
# 第二個鏡頭的構圖跟插圖 cg_ending 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/ending_dawn.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
BLUE = dict(glow=(0.25, 2.2), glow_from='red', glow_color=(0.10, 0.45, 1.0))  # 機群的眼睛已經是藍的了
END = 167

# ---------- 佈景：黎明的冰原。船身橫在左後方的雪坡上，艙口透出暖色的光；太陽從右邊的地平線升起來 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world(horizon=(1.0, 0.60, 0.34), band=(0.55, 0.66, 0.74), zenith=(0.14, 0.24, 0.44), stars=0.08)
lib.planet(SET, direction=(0.30, 0.93, 0.22), radius=1250, sun=(-0.5, -0.5, 0.5))
MORNING = dict(tones=((0.16, 0.19, 0.34), (0.44, 0.47, 0.64), (0.92, 0.84, 0.82)), haze=(0.90, 0.62, 0.48))
SHIP = V((-70, 120, 0))  # 艙口
lib.snowfield(SET, size=2200, stage=[(0, y) for y in range(-40, 80, 20)] + [(SHIP.x + i * 14, SHIP.y - i * 16) for i in range(8)], flat=30, rough=2.6, seed=11, **MORNING)
sun = lib.sun(SET, direction=(0.80, 0.52, 0.22), energy=2.6, color=(1.0, 0.76, 0.54))
sun.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
sky = lib.sun(SET, direction=(-0.4, -0.5, 0.7), energy=1.6, color=(0.66, 0.78, 1.0))
sky.data.use_shadow = False
rnd = random.Random(21)
lib.prop(SET, M.set('hull_long'), size=150, loc=(SHIP.x - 16, SHIP.y + 30, -5.0), rot=(0, 0, math.radians(float(opt.get('hull', 200)))))
warm = bpy.data.lights.new('home', 'POINT')
warm.color = (1.0, 0.72, 0.38)
warm.energy = 400000
warm.use_shadow = False
warm_ob = bpy.data.objects.new('home', warm)
SET.objects.link(warm_ob)
warm_ob.location = (SHIP.x, SHIP.y + 4, 6)
# 艙口：船身側面凸出來的一座門廊。門洞是真的凹進去的（兩面側牆、頂、最裡面一面亮著的牆、幾盞燈），暖光從裡面照出來
porch = kit.flat('porch', (0.02, 0.03, 0.05), (0.07, 0.10, 0.15), (0.22, 0.28, 0.38), gain=1.2)
inner = kit.flat('porch_inner', (0.10, 0.05, 0.02), (0.36, 0.20, 0.08), (0.95, 0.62, 0.28), gain=0.5)
Y0 = SHIP.y + 11.0  # 門洞的口
for dx in (-7.6, 7.6):
    kit.box(SET, (SHIP.x + dx, Y0 + 5.5, 7.0), (1.8, 11, 14), porch)
    kit.box(SET, (SHIP.x + dx * 0.86, Y0 + 5.5, 6.4), (0.3, 10.6, 12.8), inner)
kit.box(SET, (SHIP.x, Y0 + 5.5, 14.2), (17, 11, 2.0), porch)
kit.box(SET, (SHIP.x, Y0 + 5.5, 0.15), (13, 11, 0.3), inner)
kit.box(SET, (SHIP.x, Y0 + 10.6, 6.4), (13.4, 0.5, 12.8), kit.emit('doorway', (1.0, 0.50, 0.16), 0.9))
lamp_mat = kit.emit('porch_lamp', (1.0, 0.80, 0.45), 3.0)
for dx in (-4.5, 0, 4.5):
    kit.box(SET, (SHIP.x + dx, Y0 + 4.0, 12.6), (1.6, 0.6, 0.4), lamp_mat)
warm_ob.location = (SHIP.x, Y0 + 4.0, 9.0)
for x, y, size in ((-30, 30, 9), (46, 44, 12), (70, 110, 16), (-120, 60, 14), (20, 150, 11), (110, 30, 10)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.5), rot=(0, 0, rnd.uniform(0, 6.2)), shade=(0.36, 0.38, 0.56))

# 遠處走回船上的機群：工蜂排成三路，從冰原的各個方向往艙口匯過去（遠遠的，一小點一小點在動）
lines = []
for k, (start, n) in enumerate((((200, 20), 9), ((120, 250), 8), ((-260, 30), 9))):
    a = V((start[0], start[1], 0))
    way = (SHIP - a)
    for j in range(n):
        p = a + way * (0.08 + 0.80 * j / n) + V((rnd.uniform(-3, 3), rnd.uniform(-3, 3), 0))
        lines.append((p, way.normalized()))
roots, _ = kit.crowd(SET, M.model('worker'), [(p.x, p.y, 0, lib.yaw_to(w)) for p, w in lines], size=4.2, **BLUE)
for root, (p, w) in zip(roots, lines):
    for f in (0, END):
        root.location = p + w * 4.5 * f / lib.FPS
        root.keyframe_insert('location', frame=f)

bpy.context.view_layer.update()
for o in SET.all_objects:
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

HUNTER = M.file('hunter_rig', 'rig_result_rigged_character_glb_url.glb')
HWALK = next(iter(lib.clips(M.file('hunter_rig', 'rig_result_basic_animations_walking_glb_url.glb')).values()))
HSCALE = 4.0
HOME = (SHIP - V((40, 4, 0))).normalized()  # 獵手那一路回船的方向


def pack(shot, first, count, gap=9.0):
    """一路走回船上的獵手：從 first 開始，一隻接一隻"""
    for i in range(count):
        at = V(first) - HOME * gap * i + V((-HOME.y, HOME.x, 0)) * (0.8 if i % 2 else -0.8)
        a = Actor(shot, HUNTER, scale=HSCALE, outline=0.014, **BLUE)
        kit.pace(a, HWALK, 0, shot.f1 - shot.f0 + 1, at, HOME, speed=3.4, slow=1.5, phase=(i * 0.37) % 1.0, lift=1.41 / 4 * HSCALE)


shots = []

# 1. 貼著雪地：一路獵手慢慢走過鏡頭前面，眼睛是藍的，早晨的影子拉得很長
s = Shot('file', 0, 83)
shots.append(s)
pack(s, (14, 36, 0), 6)
# 鏡頭在這一路的左手邊、貼著雪地橫著看：獵手一隻接一隻從右往左走過去，背後是日出的方向
s.camera([(0, (15.0, 12.0, 1.8), (30, 24, 2.6)), (84, (12.0, 15.0, 2.0), (26, 28, 2.6))], lens=26)

# 2. 雪坡上：跟插圖 cg_ending 同一個構圖。小隊背對鏡頭站著，看著機群一路一路走回船上；行星、朝霞、快要淡掉的極光
s = Shot('home', 84, 167)
shots.append(s)
pack(s, (-36, 54, 0), 8, gap=7.0)
for unit, x, y in (('anvil', -8.6, -2.0), ('hound', -3.6, 0.8), ('arbiter', 1.2, -1.8), ('vesper', 6.2, 0.9), ('swift', 11.0, -1.6)):
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), (-0.45, 1, 0))  # 都朝著艙口那邊看
    a.play(M.idle(unit), start=0, speed=0.12, blend=0, offset=(26 if unit == 'vesper' else 0), end=(40 if unit == 'vesper' else 14))
s.camera([(0, (1.0, -28.0, 8.4), (-14, 80, 5.4)), (84, (0.9, -27.0, 8.2), (-14, 80, 5.4))], lens=24)

kit.finish(shots, OUT, opt)
