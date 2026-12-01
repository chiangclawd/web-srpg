# 外傳第五關開頭的過場動畫：九號轉轍站。隧道裡兩條軌道，工兵的切割機架在其中一條上面，火花一直噴；
# 四號小隊（堡壘和兩台槍騎兵）守在旁邊。然後沃斯少尉的破門者從後面走過來、站定，小隊轉過頭看它。
# 一段影片 cs_cutter（6.5 秒；遊戲裡的名字是 dlc_cs_cutter），配「九號轉轍站。……」那一句，一路蓋到海爾說「你們多了一個人」；
# 這一段沒有插圖，播完停在最後一格。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_cutter.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
import math
import os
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
END = 155
EAST = (1, 0, 0)
TRACK = -5.0  # 要切的那一條軌道
SIDE = 5.0  # 旁邊的另一條
CUT_X = 14.0  # 切割機架在哪

# ---------- 佈景：冰下的圓隧道，兩條軌道，一座號誌、一間控制站 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.01, 0.02, 0.05), zenith=(0.0, 0.01, 0.02), stars=0)
kit.tunnel(SET, -90, 240, radius=14.0, rib_gap=11.0, power=1000, wall_gain=0.8, floor_gain=0.6)
kit.rails(SET, -90, 240, y=TRACK)
kit.rails(SET, 44, 240, y=SIDE)  # 另一條是從切割機再過去才岔出來的：小隊站的這一段只有一條軌道，才有地方站成一排
kit.fill(SET, (0.08, -0.22, 0.97), energy=1.5, color=(0.62, 0.76, 1.0), shadow=True)
kit.fill(SET, (-0.7, -0.5, 0.35), energy=0.6, color=(1.0, 0.80, 0.60))
steel = kit.flat('cutter_steel', (0.03, 0.035, 0.05), (0.11, 0.12, 0.16), (0.34, 0.36, 0.44), gain=1.8)
yellow = kit.flat('cutter_yellow', (0.10, 0.07, 0.01), (0.42, 0.30, 0.04), (0.92, 0.70, 0.14), gain=1.8)
dark = kit.flat('cutter_dark', (0.008, 0.01, 0.016), (0.03, 0.035, 0.05), (0.10, 0.11, 0.15), gain=1.6)
red = kit.emit('signal_red', (1.0, 0.10, 0.05), 6.0)
amber = kit.emit('cutter_amber', (1.0, 0.55, 0.12), 4.0)
hot = kit.emit('cutter_hot', (1.0, 0.86, 0.60), 14.0)


def lamp(loc, color, energy, col=SET):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# 切割機：跨在軌道上的一座門形架，橫樑上吊著切割頭，壓在靠隧道中間的那一根鋼軌上
for sy in (-1, 1):
    for sx in (-1, 1):
        kit.box(SET, (CUT_X + sx * 1.6, TRACK + sy * 3.4, 3.2), (0.6, 0.6, 6.4), yellow)
    kit.box(SET, (CUT_X, TRACK + sy * 3.4, 0.35), (4.6, 1.2, 0.7), dark)  # 腳座
kit.box(SET, (CUT_X, TRACK, 6.6), (4.0, 8.0, 0.9), yellow)
for k in range(4):  # 橫樑上的黑黃警示條
    kit.box(SET, (CUT_X - 2.02, TRACK - 3.0 + k * 2.0, 6.6), (0.06, 0.9, 0.9), dark)
RAIL = TRACK + 1.7
kit.box(SET, (CUT_X, RAIL, 3.9), (1.5, 1.5, 4.6), steel)  # 切割頭的機身
kit.box(SET, (CUT_X, RAIL - 0.55, 2.0), (0.5, 0.4, 1.6), dark)  # 吊著圓鋸的臂
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.35, depth=0.14, location=(CUT_X, RAIL - 0.12, 1.72), rotation=(math.pi / 2, 0, 0))
blade = bpy.context.object
lib.move_to([blade], SET)
blade.data.materials.append(steel)
for k in range(8):  # 鋸片上的齒（看得出它在轉）
    tooth = kit.box(SET, (0, 0, 0), (0.28, 0.28, 0.2), dark)
    tooth.parent = blade
    tooth.location = (math.cos(k * math.pi / 4) * 1.32, math.sin(k * math.pi / 4) * 1.32, 0)
for f, a in ((0, 0.0), (END + 1, math.radians(360 * 9))):
    blade.rotation_euler = (math.pi / 2, a, 0)
    blade.keyframe_insert('rotation_euler', frame=f)
for fc in lib.fcurves(blade.animation_data.action):
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'
kit.box(SET, (CUT_X, RAIL, 0.56), (1.3, 0.42, 0.34), hot)  # 切口：燒到發白的一段鋼軌
kit.halo(SET, (CUT_X, RAIL, 0.7), size=2.2, color=(1.0, 0.80, 0.50), alpha=0.85)
kit.sparks(SET, (CUT_X - 0.9, RAIL, 0.8), 0, END, count=22, reach=3.4, power=60000, seed=7, size=0.28)
kit.box(SET, (CUT_X + 1.9, TRACK - 2.6, 7.4), (0.5, 0.5, 0.7), amber)  # 架子上的警示燈
lamp((CUT_X + 1.9, TRACK - 3.4, 7.4), (1.0, 0.55, 0.15), 5000)
# 電源車和電纜
kit.box(SET, (CUT_X + 6.5, TRACK - 4.6, 1.5), (4.4, 2.6, 3.0), steel)
kit.box(SET, (CUT_X + 6.5, TRACK - 4.6, 3.3), (4.0, 2.2, 0.6), yellow)
kit.box(SET, (CUT_X + 4.29, TRACK - 4.6, 2.2), (0.06, 1.4, 0.6), amber)
kit.cable(SET, V((CUT_X + 4.4, TRACK - 4.2, 2.6)), V((CUT_X + 0.8, TRACK - 1.0, 6.2)), dark, width=0.14)
# 號誌：軌道旁邊一根桿子，上面亮著紅燈
for x in (2.0, 62.0):
    kit.box(SET, (x, TRACK - 4.4, 3.4), (0.3, 0.3, 6.8), dark)
    kit.box(SET, (x, TRACK - 4.4, 7.2), (0.9, 0.9, 2.0), dark)
    kit.box(SET, (x - 0.47, TRACK - 4.4, 7.6), (0.06, 0.55, 0.55), red)
    kit.halo(SET, (x - 0.6, TRACK - 4.4, 7.6), size=0.9, color=(1.0, 0.12, 0.06), alpha=0.5)
lib.prop(SET, M.set('control_station'), size=9.0, loc=(44.0, 9.6, 0.0), rot=(0, 0, math.radians(-90)), shade=(0.24, 0.30, 0.46))  # 轉轍站的控制站

SQUAD = (('bastion', -4.0, 5.8, 0.0), ('lancer', -4.6, -10.6, 0.06), ('lancer', -4.4, 10.6, -0.06))  # 守在切割機前面（鏡頭這一側），橫排成一列、面朝隧道深處；中間留一個空位


def engineer(shot):
    """守著切割機的工兵：站在架子旁邊，面朝鋸片"""
    eng = Actor(shot, M.rig('lancer'), glow=GLOW).place((CUT_X + 3.6, TRACK + 7.2, 0), (-0.5, -1, 0))
    eng.play(M.idle('lancer'), start=0, speed=0.06, blend=0, offset=8, end=18)


shots = []

# 1. 貼近切割機：圓鋸壓在鋼軌上，切口燒到發白，火花一直噴；旁邊站著一台工兵的槍騎兵
s = Shot('station', 0, 71)
shots.append(s)
engineer(s)
s.camera([(0, (2.0, 1.5, 2.6), (14.0, -3.3, 2.0)), (72, (3.5, 1.0, 2.4), (14.0, -3.3, 1.9))], lens=26)

# 2. 退後、同一個方向：四號小隊（堡壘和兩台槍騎兵）背對鏡頭守在切割機前面；沃斯少尉的破門者從鏡頭這邊走進來，
#    沿著兩條軌道中間走到堡壘旁邊站定，跟他們排成一排
s = Shot('newcomer', 72, 155)
shots.append(s)
engineer(s)
for i, (unit, x, y, lean) in enumerate(SQUAD):
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), (1, lean, 0))
    a.play(M.idle(unit), start=0, speed=0.08, blend=0, offset=i * 4, end=i * 4 + 12)
voss = Actor(s, M.rig('breacher'), glow=GLOW)
kit.walk_to(voss, M.walk('breacher'), M.idle('breacher'), 0, 50, (-15.6, 0.6, 0), EAST, slow=1.15)  # 走到那個空位站定，之後還站一秒多
s.camera([(0, (-31.0, -1.0, 7.6), (14.0, 0.0, 3.4)), (84, (-29.5, -0.9, 7.2), (14.0, 0.0, 3.2))], lens=26)

kit.finish(shots, OUT, opt)
