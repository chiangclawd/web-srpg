# 外傳第十一關開頭的過場動畫：第四門「雷霆」。日出前的霜原，一門砲獨自架在一道冰脊後面，旁邊的護盾投射器罩著一層琥珀色的光；
# 它朝遠處開了一砲。然後退到四號小隊背後：堡壘、兩台槍騎兵和破門者躲在近處的冰岩後面看著它，破門者往前走了幾步。
# 一段影片 cs_fourth（6 秒；遊戲裡的名字是 dlc_cs_fourth），配「霜原，日出前。第四門「雷霆」獨自架在一道冰脊後面……」那一句；
# 這一段沒有插圖，播完停在最後一格。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_fourth.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
END = 143
FIRE = (26, 72 + 44)  # 開砲的那兩格（兩個鏡頭各一次）
GUN = V((0.0, 60.0, 0.0))
GUN_SIZE = 15.0
GUN_YAW = math.radians(float(opt.get('yaw', 215)))  # 砲口朝畫面的右後方

# ---------- 佈景：日出前的霜原 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
kit.dawn_world(horizon=(0.86, 0.40, 0.19), band=(0.24, 0.36, 0.48), zenith=(0.02, 0.05, 0.13), stars=0.6)
lib.planet(SET, direction=(-0.50, 0.82, 0.28), radius=1300, sun=(0.6, 0.5, 0.3))
PRE = dict(tones=((0.035, 0.05, 0.12), (0.11, 0.15, 0.29), (0.36, 0.36, 0.50)), haze=(0.56, 0.32, 0.25))
lib.snowfield(SET, size=2600, stage=[(x, y) for x in (-20, 0, 20) for y in range(-40, 140, 30)], flat=40, rough=2.2, seed=19, **PRE)
low = lib.sun(SET, direction=(0.10, 0.95, 0.16), energy=1.5, color=(1.0, 0.60, 0.36))
low.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
cool = lib.sun(SET, direction=(-0.3, -0.6, 0.7), energy=0.9, color=(0.55, 0.70, 1.0))
cool.data.use_shadow = False
rnd = random.Random(23)
ICE = (0.20, 0.24, 0.42)
# 砲後面那道冰脊：一排高高低低的冰崖
for i in range(9):
    x = -66 + i * 16.5 + rnd.uniform(-3, 3)
    lib.prop(SET, M.set('ice_cliff'), size=rnd.uniform(20, 30), loc=(x, GUN.y + 26 + rnd.uniform(-4, 4), -1.0), rot=(0, 0, rnd.uniform(0, 6.2)), shade=ICE)
# 小隊躲的那幾塊冰岩（近處）
COVER = ((-12.5, 3.0, 11.0), (-1.5, 5.5, 9.0), (10.5, 2.5, 12.0))
for x, y, size in COVER:
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.5), rot=(0, 0, rnd.uniform(0, 6.2)), shade=ICE)
for x, y, size in ((-44, 30, 12), (42, 22, 10), (58, 70, 14), (-60, 80, 16)):
    lib.prop(SET, M.set('ice_rocks'), size=size, loc=(x, y, -0.6), rot=(0, 0, rnd.uniform(0, 6.2)), shade=ICE)


def lamp(loc, color, energy, col=SET):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# ---------- 砲和護盾投射器 ----------
# 這個模型的砲管朝它自己的 -X、往上翹大約二十度（量過的：tmp/cutscene/probe_gun.py；不是朝 -Y）。後腳在 +X 那一頭
K = GUN_SIZE / 15.0
REAR = GUN_SIZE * 0.30
CZ, SZ = math.cos(GUN_YAW), math.sin(GUN_YAW)


def world(x, y, z):
    """模型自己的座標（原點在底部中心、長邊十五公尺的時候量的）換成場景裡的位置"""
    return GUN + V(((x * CZ - y * SZ) * K, (x * SZ + y * CZ) * K, z * K))


pivot = bpy.data.objects.new('gun_pivot', None)  # 繞著後腳轉：開砲的時候砲口往上一仰
SET.objects.link(pivot)
pivot.location = world(REAR / K, 0, 0)
pivot.rotation_euler = (0, 0, GUN_YAW)
gun = lib.prop(SET, M.model('thunderer'), size=GUN_SIZE, loc=(0, 0, 0))
gun.parent = pivot
gun.location = (-REAR, 0, 0)
tip = world(-7.3, 0.05, 10.6)
aim = (tip - world(0.2, 0.05, 7.8)).normalized()
print('MUZZLE', [round(c, 2) for c in tip], 'AIM', [round(c, 2) for c in aim])
shell_mat = kit.emit('shell', (1.0, 0.86, 0.60), 14.0)
for n, t0 in enumerate(FIRE):
    for f, a in ((0, 0.0), (t0 - 1, 0.0), (t0 + 2, math.radians(4.5)), (t0 + 14, math.radians(-0.6)), (t0 + 22, 0.0)):  # 後座：砲口往上一仰再回來
        pivot.rotation_euler = (0, a, GUN_YAW)
        pivot.keyframe_insert('rotation_euler', frame=f)
    flash = lamp(tip + aim * 2.0, (1.0, 0.80, 0.50), 0.0)
    burst = kit.halo(SET, tip + aim * 1.4, size=1.9 + n * 1.6, color=(1.0, 0.84, 0.50), alpha=0.9)  # 第二次是遠景：大一點才看得到
    for f, w, s in ((0, 0, 0.01), (t0 - 1, 0, 0.01), (t0, 120000, 1.0), (t0 + 3, 50000, 1.2), (t0 + 7, 0, 0.01)):
        flash.data.energy = w
        flash.data.keyframe_insert('energy', frame=f)
        burst.scale = (s, s, s)
        burst.keyframe_insert('scale', frame=f)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=10, ring_count=6, location=tip)  # 砲彈：一道拉長的亮光，沿著砲管的方向飛出去
    shell = bpy.context.object
    lib.move_to([shell], SET)
    shell.data.materials.append(shell_mat)
    shell.visible_shadow = False
    shell.rotation_euler = aim.to_track_quat('Z', 'Y').to_euler()
    for f, d, s in ((0, 0, 0.001), (t0 - 1, 0, 0.001), (t0, 6, 1.0), (t0 + 4, 70, 1.0), (t0 + 18, 1200, 1.0)):  # 一道拉長的曳光：先看得到它離開砲口，再飛遠
        shell.location = tip + aim * d
        shell.scale = (s * 0.8, s * 0.8, s * 26.0)
        shell.keyframe_insert('location', frame=f)
        shell.keyframe_insert('scale', frame=f)
    smoke = kit.fog(SET, (tip.x + aim.x * 5, tip.y + aim.y * 5, tip.z - 3), radius=6.5, height=9.0, color=(0.74, 0.72, 0.76), glow=0.03, noise_scale=0.9, seed=n, thickness=0.28)  # 砲口的煙
    for f, v in ((0, 0.0), (t0 + 5, 0.0), (t0 + 12, 2.6), (t0 + 44, 1.0), (t0 + 80, 0.0)):
        smoke.outputs[0].default_value = v
        smoke.outputs[0].keyframe_insert('default_value', frame=f)

PROJ = GUN + V((-12.0, -1.0, 0))
lib.prop(SET, M.model('projector'), size=8.5, loc=PROJ, rot=(0, 0, math.radians(200)))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, segments=14, ring_count=8, location=PROJ + V((0, 0, 9.4)))
orb = bpy.context.object
lib.move_to([orb], SET)
orb.data.materials.append(kit.emit('shield_amber', (1.0, 0.60, 0.14), 7.0))
orb.visible_shadow = False
kit.halo(SET, PROJ + V((0, 0, 9.4)), size=1.1, color=(1.0, 0.62, 0.16), alpha=0.6)  # 投射器的燈：小小一顆（太大會像一顆太陽）
kit.bubble(SET, GUN + V((-4.0, 0.0, 0.0)), size=19.0, color=(1.0, 0.62, 0.16), rim=float(opt.get('dome', 0.5)))  # 罩著砲和投射器的護盾：一顆邊緣發亮的泡泡
lamp(PROJ + V((2.5, -3.0, 7.0)), (1.0, 0.58, 0.16), 70000)

bpy.context.view_layer.update()
for o in SET.all_objects:  # 很大的東西不投影（影子的緩衝區會不夠）
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False


def guards(shot):
    """護衛的兩台槍騎兵：站在砲的兩邊，面朝外"""
    for i, (x, y, face) in enumerate(((9.5, 5.0, (0.4, -1, 0)), (-19.0, 7.0, (-0.5, -1, 0)))):
        a = Actor(shot, M.rig('lancer'), glow=GLOW).place(GUN + V((x, y, 0)), face)
        a.play(M.idle('lancer'), start=0, speed=0.08, blend=0, offset=i * 5, end=i * 5 + 12)


shots = []

# 1. 砲的斜前方：它獨自架在冰脊前面，琥珀色的護盾罩著；朝遠處開一砲，砲身往後一頓
s = Shot('gun', 0, 71)
shots.append(s)
guards(s)
cam = s.camera([(0, (-9.0, 22.0, 4.2), (0.5, 60.0, 6.0)), (72, (-8.0, 25.0, 4.0), (0.5, 60.0, 6.0))], lens=26)
kit.shake(cam, FIRE[0], FIRE[0] + 12, amp=0.25, seed=2)

# 2. 退到四號小隊背後：四台機體躲在近處的冰岩後面看著那門砲；它又開了一砲，破門者往前走了幾步
s = Shot('cover', 72, 143)
shots.append(s)
guards(s)
for i, (unit, x, y) in enumerate((('bastion', -5.5, -3.5), ('lancer', -12.0, -1.5), ('lancer', 12.0, -1.0))):
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), (-x * 0.02, 1, 0))
    a.play(M.idle(unit), start=0, speed=0.08, blend=0, offset=i * 4, end=i * 4 + 12)
voss = Actor(s, M.rig('breacher'), glow=GLOW)
kit.walk_to(voss, M.walk('breacher'), M.idle('breacher'), 18, 58, (4.5, -4.0, 0), (0, 1, 0), slow=1.4)
voss.place((4.5, -4.0, 0), (0, 1, 0), frame=0)
cam = s.camera([(0, (1.0, -25.0, 11.0), (0.0, 60.0, 2.6)), (72, (1.0, -23.0, 10.6), (0.0, 60.0, 2.6))], lens=28)
kit.shake(cam, FIRE[1] - 72, FIRE[1] - 72 + 10, amp=0.12, seed=4)

kit.finish(shots, OUT, opt)
