# 主線第三關開頭的過場動畫：斷橋。曙光號的龍骨橫在裂谷上，對岸是電車控制站、牧者和一整群紅眼的機群，
# 小隊走到這一岸的橋頭停下來。一段影片 cs_m3（9 秒），配第一句旁白，最後一個鏡頭的構圖跟插圖 cg_span 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/m3_span.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
RED = dict(glow=(0.25, 2.4), glow_from='red')

# ---------- 佈景：裂谷沿著 X 軸，龍骨沿著 Y 軸橫過去。小隊在 -Y 這一岸，機群在 +Y 那一岸 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
EDGE = 45.0  # 兩岸的崖邊離中線各多遠
lib.night_world()
# 行星貼著地平線、在對岸的正後方偏左（跟插圖一樣很大一顆），所以對岸後面要有一路鋪到地平線的雪地把它的下半截擋住
lib.planet(SET, direction=(-0.24, 0.97, 0.05), radius=1900)
kit.aurora(SET, direction=(-0.75, 1.0, 0.0), color=(0.10, 0.95, 0.70), strength=0.7, seed=2.0)
kit.aurora(SET, direction=(0.55, 1.0, 0.0), dist=5600, color=(0.12, 0.80, 0.90), strength=0.6, seed=5.0)
kit.bank(SET, -EDGE, -1, x0=-900, x1=900, straight=(0, 44), seed=1.0)
kit.bank(SET, EDGE, 1, x0=-900, x1=900, straight=(6, 70), seed=2.0)
far = kit.box(SET, (0, EDGE + 400 + 6000, -1.5), (24000, 12000, 1.0), kit.flat('far_snow', (0.05, 0.09, 0.19), (0.15, 0.24, 0.43), (0.40, 0.52, 0.73), gain=1.1))
for at, size in (((0, -EDGE - 400 - 6000, -1.5), (24000, 12000, 1.0)), ((-880 - 6000, 0, -1.5), (12000, 24000, 1.0)), ((880 + 6000, 0, -1.5), (12000, 24000, 1.0))):
    kit.box(SET, at, size, far.data.materials[0])  # 四面都鋪到地平線，鏡頭往哪邊看都不會看到世界的邊
kit.mist(SET, -62, size=3000, color=(0.015, 0.03, 0.07), alpha=1.0, noise_scale=0.0)  # 谷底：一片黑
kit.mist(SET, -46, size=3000, color=(0.16, 0.27, 0.42), alpha=0.95, noise_scale=0.011)  # 一團一團的霧，縫裡看得到底下的黑
kit.mist(SET, -36, size=3000, color=(0.30, 0.44, 0.60), alpha=0.5, noise_scale=0.02)
kit.span(SET, -EDGE - 9, EDGE + 9)
key = lib.sun(SET, direction=(-0.40, -0.60, 0.65), energy=2.2)  # 行星的反光：從小隊這一岸的斜上方照過來
key.data.shadow_maximum_resolution = 0.05  # 場景很大，影子不用細到公釐（不然影子的緩衝區會不夠）
scene.eevee.shadow_pool_size = '1024'
if 'noshadow' in opt:  # 試驗用：關掉影子看畫面上哪些暗塊是影子
    key.data.use_shadow = False
if 'texel' in opt:
    key.data.shadow_maximum_resolution = float(opt['texel'])
rim = lib.sun(SET, direction=(0.6, 0.7, 0.3), energy=0.9, color=(0.35, 0.75, 0.9))  # 極光那一側的邊緣光
rim.data.use_shadow = False
lib.prop(SET, M.set('control_station'), size=20, loc=(17, EDGE + 22, 0), rot=(0, 0, math.radians(float(opt.get('station', 200)))), glow=(0.16, 2.2))
for x, y, size, turn in ((-30, -EDGE - 12, 11, 0.4), (36, -EDGE - 18, 10, 2.0), (-70, -EDGE - 30, 16, 4.1), (52, EDGE + 44, 15, 1.1), (-44, EDGE + 30, 12, 3.3), (-24, -EDGE - 36, 8, 1.3), (30, -EDGE - 40, 7, 5.2)):
    lib.prop(SET, M.set('ice_cliff'), size=size, loc=(x, y, -0.6), rot=(0, 0, turn), shade=(0.16, 0.30, 0.55))

# 對岸的機群：工蜂散在控制站四周，織網者守在橋頭旁邊。紅眼在第二個鏡頭裡一起亮起來
rnd = random.Random(7)
spots = [(12, EDGE + 5, 0, 3.3), (-11, EDGE + 9, 0, 2.9), (-25, EDGE + 7, 0, 3.0), (31, EDGE + 8, 0, 3.4), (-37, EDGE + 15, 0, 2.8), (40, EDGE + 17, 0, 3.5)]
while len(spots) < 22:
    x, y = rnd.uniform(-58, 62), EDGE + rnd.uniform(9, 52)
    if abs(x) < 9 and y < EDGE + 20:
        continue  # 橋頭留給牧者
    if 4 < x < 31 and EDGE + 10 < y < EDGE + 34:
        continue  # 控制站
    if all((x - a) ** 2 + (y - b) ** 2 > 40 for a, b, *_ in spots):
        spots.append((x, y, 0, math.radians(180 + rnd.uniform(-25, 25))))
_, swarm = kit.crowd(SET, M.model('worker'), spots, size=3.6, **RED)
weaver = lib.prop(SET, M.model('weaver'), size=10, loc=(-26, EDGE + 13, 0), rot=(0, 0, math.radians(200)), **RED)
T_EYES = 72 + 26  # 紅眼亮起來的那一格（整段的格數）
FLARE = ((0, 0.0), (T_EYES, 0.0), (T_EYES + 4, 1.0), (T_EYES + 12, 0.45), (T_EYES + 24, 0.7), (216, 0.7))  # 0 是還沒亮、1 是最亮的那一下
for node in swarm['glow'] + lib.PROP_FX[weaver.name]['glow']:
    for f, v in FLARE:
        node.outputs[0].default_value = 0.25 + v * 3.6
        node.outputs[0].keyframe_insert('default_value', frame=f)
# 每一台工蜂眼睛前面一小團紅光（遠遠的只看得到這個），跟著一起亮
blink = kit.emit('swarm_eye', (1.0, 0.08, 0.05), 1.0)
kit.strength(blink, [(f, 0.05 + v * 4.0) for f, v in FLARE])
for x, y, _, yaw in spots:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.34, segments=8, ring_count=5, location=(x + math.sin(yaw) * 1.5, y - math.cos(yaw) * 1.5, 1.9))
    dot = bpy.context.object
    lib.move_to([dot], SET)
    dot.data.materials.append(blink)
    dot.visible_shadow = False

# 很大的東西（行星、遠處的雪地、霧、兩岸）都不投影：算進去的話影子的緩衝區會爆掉，整個場景的影子都會出錯
bpy.context.view_layer.update()
for o in SET.all_objects:
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

SHEPHERD = (0.0, EDGE + 7.0, 0.0)
SH_SCALE = 7.4  # 牧者比小隊的機體高一個頭


def shepherd(shot):
    """站在對岸橋頭的牧者。紅眼跟機群一起亮起來：只有眼睛前面一小團紅光（打燈的話整台都會被染紅）"""
    a = Actor(shot, M.rig('shepherd'), scale=SH_SCALE, **RED).place(SHEPHERD, (0, -1, 0))
    a.play(M.idle('shepherd'), start=0, blend=0, end=1)
    bpy.context.view_layer.update()
    bone = a.arm.pose.bones['Head']
    eye = a.arm.matrix_world @ ((bone.head + bone.tail) / 2) + V((0, -1.5, 0))  # 臉的正前方
    orb = kit.halo(shot.col, eye, size=1.0, color=(1.0, 0.10, 0.06), alpha=0.9)
    for f, v in FLARE:
        for node in a.glow:
            node.outputs[0].default_value = 0.6 + v * 1.4
            node.outputs[0].keyframe_insert('default_value', frame=f)
        k = 0.02 + v * 0.9
        orb.scale = (k, k, k)
        orb.keyframe_insert('scale', frame=f)
    return a


shots = []

# 1. 這一岸的遠景，從橋的右邊斜著看過去：龍骨的側面橫在裂谷上，谷裡是霧，對岸是控制站，後面是行星。鏡頭慢慢橫移
s = Shot('gorge', 0, 71)
shots.append(s)
shepherd(s)
s.camera([(0, (104, -60, 24), (-20, 28, -16)), (72, (92, -57, 22), (-20, 28, -16))], lens=24)

# 2. 橋面上往對岸看：橋的盡頭站著牧者，後面是控制站和一整群機群，紅眼一起亮起來
s = Shot('far', 72, 143)
shots.append(s)
shepherd(s)
s.camera([(0, (1.8, -6, 2.2), (0.0, 52, 7.5)), (72, (1.4, 10, 2.6), (0.0, 52, 7.5))], lens=30)

# 3. 這一岸：跟插圖 cg_span 同一個構圖，鏡頭在小隊後面的高處，看得到谷裡的霧和對面的崖壁。
#    獵犬、鐵砧、薇的狙擊機（vesper；lancer 是議會軍的制式機，不是小隊的）並排往崖邊走（整個鏡頭都在走：Meshy 的待機姿勢從背後看是駝著的，停下來反而怪），狙擊機走向橋頭，艾可飄在旁邊，橋通到對岸
s = Shot('near', 144, 215)
shots.append(s)
shepherd(s)
WAY = V((0, 1, 0))
for unit, end, slow in (('hound', (-9.0, -58.0), 1.5), ('anvil', (9.5, -58.5), 1.62), ('vesper', (0.0, -57.0), 1.5)):
    a = Actor(s, M.rig(unit), glow=GLOW)
    end = V((end[0], end[1], 0))
    slow *= 1.25  # 走慢一點：快到崖邊了
    start = end - WAY * (lib.WALK_SPEED * lib.SCALE / slow * 72 / lib.FPS)
    a.walk(M.walk(unit), 0, 72, start, WAY, slow=slow, phase=(0.0 if unit == 'hound' else 0.4 if unit == 'anvil' else 0.7))
kit.drone(s, M.model('echo'), (4.6, -64.0, 1.6), drift=(0.1, 7.0, 0.2))
s.camera([(0, (12.5, -97, 23.5), (-5, 7, -14.0)), (72, (12, -94, 22.5), (-5, 7, -14.0))], lens=24)

kit.finish(shots, OUT, opt)
