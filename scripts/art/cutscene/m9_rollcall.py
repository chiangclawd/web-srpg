# 主線第九關開頭的過場動畫：爐心。艾可沿著走道飄向控制台，一層一層看台上的整個合唱同時轉過頭來、紅眼一起亮。
# 一段影片 cs_m9（7 秒），配「爐心。艾可飄向控制台，整個合唱同時轉過頭來。」那一句，第二個鏡頭的構圖跟插圖 cg_rollcall 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/m9_rollcall.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
kit.volumetrics(far=150.0)
V = Vector
GLOW = (0.16, 1.4)
RED = dict(glow=(0.25, 0.0), glow_from='red')
END = 167
T_TURN = 72 + 30  # 整個合唱轉過頭來的那一格

# ---------- 佈景：圓形的爐心大廳，中央是發光的爐心；一條走道從入口（-Y）通到爐心前面的控制台 ----------
# 整個大廳是暗的：光只來自爐心和控制台；合唱一開始只是一圈一圈的黑影，轉過頭來的時候才看到滿場的紅眼
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.002, 0.006, 0.010), zenith=(0.0, 0.002, 0.004), stars=0)
R, H = 60.0, 46.0
TIERS = 4
FIRST = 9.0
WALL = float(opt.get('wall', 0.42))
glass, sky = kit.rotunda(SET, radius=R, height=H, tiers=TIERS, per=52, first=FIRST, window=(1.1, 1.0), glow=(0.25, 0.9, 0.85), wall_gain=WALL)
for m in glass:
    kit.strength(m, [(0, 0.35)])
kit.strength(sky, [(0, 0.12)])
kit.fill(SET, (0.05, -0.30, 0.95), energy=float(opt.get('key', 0.4)), color=(0.55, 0.90, 1.0), shadow=True)
kit.fill(SET, (0.0, -0.8, 0.3), energy=float(opt.get('fill', 0.12)), color=(0.50, 0.80, 1.0))
gap = (H - FIRST - 2.0) / TIERS
ledge = kit.flat('ledge', (0.008, 0.014, 0.026), (0.03, 0.05, 0.08), (0.10, 0.15, 0.23), gain=WALL * 1.4)
for t in range(TIERS):  # 每一層一圈站得了機體的看台，外緣一道欄杆
    z = FIRST + t * gap
    bpy.ops.mesh.primitive_torus_add(major_radius=R - 3.6, minor_radius=3.4, major_segments=72, minor_segments=8, location=(0, 0, z - 0.25))
    ring = bpy.context.object
    lib.move_to([ring], SET)
    ring.scale = (1, 1, 0.07)
    ring.data.materials.append(ledge)
    ring.visible_shadow = False
    bpy.ops.mesh.primitive_torus_add(major_radius=R - 7.0, minor_radius=0.14, major_segments=72, minor_segments=5, location=(0, 0, z + 1.5))
    rail = bpy.context.object
    lib.move_to([rail], SET)
    rail.data.materials.append(ledge)
    rail.visible_shadow = False

# 爐心：一根頂到圓頂的光柱，四周一圈薄霧被它照亮
CORE = V((0, 10, 0))
lib.prop(SET, M.set('reactor_core'), size=H + 6, loc=CORE, glow=(0.10, 3.2))
for z, w in ((6, 45000), (20, 55000), (34, 40000)):
    lamp = bpy.data.lights.new('core', 'POINT')
    lamp.color = (0.30, 0.92, 1.0)
    lamp.energy = w
    lamp.use_shadow = False
    ob = bpy.data.objects.new('core', lamp)
    ob.location = (CORE.x, CORE.y - 6, z)
    SET.objects.link(ob)
haze = kit.fog(SET, (0, 0, 0), radius=R - 1, height=H - 4, color=(0.45, 0.85, 1.0), glow=0.015, noise_scale=0.35, falloff=False, thickness=0.05)
haze.outputs[0].default_value = float(opt.get('haze', 0.05))

# 走道和控制台
deck = kit.flat('walk', (0.02, 0.03, 0.05), (0.07, 0.10, 0.15), (0.20, 0.27, 0.38), noise=0.06, scale=0.2, gain=1.6)
kit.box(SET, (0, -27, 0.2), (7.5, 46, 0.4), deck)
for i in range(13):
    kit.box(SET, (0, -49 + i * 3.8, 0.41), (7.3, 0.14, 0.02), ledge)
for sx in (-1, 1):
    kit.box(SET, (sx * 3.6, -27, 1.5), (0.12, 46, 0.12), ledge)
    for i in range(13):
        kit.box(SET, (sx * 3.6, -49 + i * 3.8, 0.95), (0.16, 0.16, 1.2), ledge)
CONSOLE = V((0, -2.5, 0.4))
lib.prop(SET, M.set('core_console'), size=4.6, loc=CONSOLE, glow=(0.10, 2.6))

# 合唱：地面一圈、每一層看台一圈。一開始背對著爐心、整台是暗的；到 T_TURN 一起轉過來，紅眼一起亮
rnd = random.Random(9)
spots = []
for i in range(40):  # 地面：走道兩邊留空
    a = math.radians(-90 + 22 + i * (316 / 39))
    r = rnd.uniform(30, 52)
    spots.append((math.cos(a) * r, math.sin(a) * r, 0.0, a))
for t in range(TIERS):
    n = 46
    for i in range(n):
        a = (i + rnd.uniform(-0.3, 0.3) + 0.5 * (t % 2)) / n * 2 * math.pi
        spots.append((math.cos(a) * (R - 3.4), math.sin(a) * (R - 3.4), FIRST + t * gap, a))
eye = kit.emit('chorus_eye', (1.0, 0.05, 0.03), 1.0)
kit.strength(eye, [(0, 0.0), (T_TURN + 4, 0.0), (T_TURN + 14, 12.0), (T_TURN + 24, 5.0), (T_TURN + 36, 8.0), (T_TURN + 48, 5.5), (END, 7.5)])
packs = (('worker', 4.4, 1.8, 1.7), ('hunter', 6.4, 2.8, 2.0))
for k, (unit, size, front, high) in enumerate(packs):
    mine = [s for j, s in enumerate(spots) if (j % 4 == 3) == (k == 1)]
    # crowd 的第四個數字是整台的朝向（模型面朝 -Y）：背對圓心 = 朝外
    roots, fx = kit.crowd(SET, M.model(unit), [(x, y, z, a - math.pi / 2) for x, y, z, a in mine], size=size, **RED)
    for node in fx['dim']:  # 整台壓暗：轉過來之前只是一個黑影，身上紅色的地方也看不出來
        node.outputs[0].default_value = 0.38
    for node in fx['glow']:
        for f, v in ((0, 0.0), (T_TURN + 4, 0.0), (T_TURN + 12, 4.0), (END, 3.0)):
            node.outputs[0].default_value = v
            node.outputs[0].keyframe_insert('default_value', frame=f)
    for root, (x, y, z, a) in zip(roots, mine):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.9, segments=8, ring_count=5)
        dot = bpy.context.object
        lib.move_to([dot], SET)
        dot.parent = root
        dot.location = (0, -front, high)
        dot.data.materials.append(eye)
        dot.visible_shadow = False
        late = rnd.randint(0, 3)
        for f, k in ((0, 0.0), (T_TURN + 3 + late, 0.0), (T_TURN + 12 + late, 1.0)):  # 還沒亮的時候縮到看不見（不然是一顆黑球）
            dot.scale = (k, k * 0.5, k)
            dot.keyframe_insert('scale', frame=f)
        kit.turn(root, T_TURN + late, T_TURN + 13 + late, a - math.pi / 2, a + math.pi / 2)

shots = []


def echo_at(shot, start, drift):
    """艾可：臉朝爐心，身邊一圈自己的青光（在暗的大廳裡才找得到它）"""
    e = kit.drone(shot, M.model('echo'), start, drift=drift)
    e.root.rotation_euler = (0, 0, math.pi)
    lamp = bpy.data.lights.new('echo', 'POINT')
    lamp.color = (0.5, 0.95, 1.0)
    lamp.energy = 9000
    kit.halo(shot.col, (0, 0, 0), size=2.0, color=(0.5, 0.95, 1.0), alpha=0.35).parent = e.root
    lamp.use_shadow = False
    ob = bpy.data.objects.new('echo', lamp)
    shot.col.objects.link(ob)
    ob.parent = e.root
    ob.location = (0, 0, 0.3)
    return e


# 1. 走道旁邊跟著拍：艾可沿著走道飄向爐心前面的控制台，背後一層一層都是背對著的黑影
s = Shot('drift', 0, 71)
shots.append(s)
echo = echo_at(s, (0.0, -31.0, 3.2), (0.0, 19.0, 0.5))
echo.root.rotation_euler = (0, 0, 3.785)  # 往前飄，臉稍微偏向鏡頭這一側（看著兩邊的黑影）
look = s.empty('drift_look', (0, 0, 0))
look.parent = echo.root
look.matrix_parent_inverse.identity()
look.location = (1.2, -2.0, 0.3)  # 艾可前面一點（用它自己的座標：它轉過身了）
s.camera([(0, (-15.0, -33.0, 2.6), None), (72, (-13.5, -15.0, 3.0), None)], lens=24, look=look)

# 2. 入口這一頭：跟插圖 cg_rollcall 同一個構圖。小隊背對鏡頭站成一排，艾可停在控制台上方；整個合唱同時轉過頭來
s = Shot('turn', 72, 167)
shots.append(s)
for unit, x, y in (('vesper', -11.5, -31.0), ('hound', -6.4, -28.5), ('swift', -2.4, -26.5), ('anvil', 6.2, -28.5), ('arbiter', 11.5, -31.0)):
    a = Actor(s, M.rig(unit), glow=GLOW).place((x, y, 0), (-x * 0.02, 1, 0))
    a.play(M.idle(unit), start=0, speed=0.14, blend=0, offset=(26 if unit == 'vesper' else 0), end=(44 if unit == 'vesper' else 16))  # 待機放得很慢：只有一點點起伏，不會轉身撞到旁邊
back = bpy.data.lights.new('entrance', 'SPOT')  # 入口照進來的一點光，只打在小隊的背上
back.color = (0.75, 0.88, 1.0)
back.energy = float(opt.get('back', 60000))
back.spot_size = math.radians(64)
back.spot_blend = 0.6
back.use_shadow = False
back_ob = bpy.data.objects.new('entrance', back)
s.col.objects.link(back_ob)
back_ob.location = (0, -56, 14)
back_ob.rotation_euler = (math.radians(66), 0, 0)
echo_at(s, (0.0, -9.5, 3.8), (0.0, 5.5, 1.4))
s.camera([(0, (0.5, -52.5, 7.6), (0, 0, 9.4)), (96, (0.3, -51.0, 7.4), (0, 0, 9.8))], lens=22)

kit.finish(shots, OUT, opt)
