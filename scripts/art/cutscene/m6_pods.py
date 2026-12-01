# 主線第六關結尾的過場動畫：冬眠艙。領唱者的紅眼熄了、沉到地上；一圈冬眠艙的艙蓋一個接一個掀開，
# 白霧湧出來，牆上一層一層的小窗亮起來。沒有人物（人物留給後面的立繪和插圖）。
# 一段影片 cs_m6（8 秒），配「（合唱停了。一個接一個，冬眠艙的艙蓋鬆開，白霧湧了出來。）」那一句。
#
# blender -b --factory-startup -P scripts/art/cutscene/m6_pods.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import lib  # noqa: E402
from lib import Shot  # noqa: E402

SRC, OUT, opt, res = kit.args()
M = kit.Models(SRC)
scene = lib.reset(res)
kit.volumetrics(far=90.0)
V = Vector
END = 191

# ---------- 佈景：圓形的大廳，中心在原點。地上一圈冬眠艙，開口都朝圓心 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.004, 0.008, 0.016), zenith=(0.0, 0.002, 0.006), stars=0)
R, H = 30.0, 28.0
glass, sky = kit.rotunda(SET, radius=R, height=H, tiers=5, per=46, first=7.0, window=(0.8, 2.5), wall_gain=float(opt.get('wall', 2.6)))
key = kit.fill(SET, (0.10, -0.25, 0.96), energy=1.3, color=(0.72, 0.90, 1.0), shadow=True)
side = kit.fill(SET, (-0.5, -0.6, 0.4), energy=0.5, color=(0.6, 0.75, 1.0))

T_STOP = 26  # 合唱停下來：領唱者的紅眼熄掉的那一格
T_OPEN = 66  # 第一個艙蓋鬆開的那一格
T_WAKE = 132  # 牆上的窗開始一層一層亮起來

# 合唱還在的時候大廳是暗的、只有領唱者的紅光；它停了之後冷色的燈才亮起來
for lamp, low, high in ((key, 0.10, 1.3), (side, 0.04, 0.5)):
    for f, e in ((0, low), (T_STOP + 4, low), (T_STOP + 22, high)):
        lamp.data.energy = e
        lamp.data.keyframe_insert('energy', frame=f)

# 小窗一開始是暗的，最後一層一層亮起來；天窗跟著亮
for i, m in enumerate(glass):
    kit.strength(m, [(0, 0.08), (T_WAKE + i * 7, 0.08), (T_WAKE + i * 7 + 9, 1.5), (END, 1.5)])
kit.strength(sky, [(0, 0.05), (T_WAKE + 20, 0.05), (T_WAKE + 44, 1.2), (END, 1.2)])

# 領唱者：一開始飄在大廳後半、紅眼亮著；合唱停了之後眼睛熄掉，直直沉到地上歪著（在後兩個鏡頭的背後）
HANG = V((0, 9.0, 6.8))
choir = lib.prop(SET, M.model('choir'), size=9.0, loc=HANG, glow=(0.25, 2.6), glow_from='red')
for f, z, tilt in ((0, HANG.z, 0.0), (T_STOP + 6, HANG.z, 0.0), (T_STOP + 14, HANG.z - 1.2, 0.05), (T_STOP + 32, 1.0, 0.22), (T_STOP + 36, 0.6, 0.30), (END, 0.6, 0.30)):
    choir.location = (HANG.x, HANG.y, z)
    choir.rotation_euler = (tilt, tilt * 0.4, 0.0)
    choir.keyframe_insert('location', frame=f)
    choir.keyframe_insert('rotation_euler', frame=f)
for node in lib.PROP_FX[choir.name]['glow']:
    for f, v in ((0, 2.6), (T_STOP, 2.6), (T_STOP + 3, 0.4), (T_STOP + 6, 1.8), (T_STOP + 12, 0.0)):
        node.outputs[0].default_value = v
        node.outputs[0].keyframe_insert('default_value', frame=f)
red = bpy.data.lights.new('song', 'POINT')
red.color = (1.0, 0.10, 0.06)
red.use_shadow = False
red_ob = bpy.data.objects.new('song', red)
SET.objects.link(red_ob)
red_ob.location = (0, 5.0, 6.0)
for f, w in ((0, 150000), (T_STOP, 150000), (T_STOP + 3, 20000), (T_STOP + 6, 90000), (T_STOP + 12, 0)):
    red.energy = w
    red.keyframe_insert('energy', frame=f)

# 冬眠艙：模型是開著的空艙，另外做一片有框的艙蓋蓋在開口上。鉸鍊在開口的上緣，掀到斜斜往上撐著（兩根撐桿拉著）
N = 14
RING = 13.0
POD = 4.4  # 艙有多高
K = POD / 1.9
lid_mat = kit.flat('pod_lid', (0.10, 0.16, 0.26), (0.34, 0.46, 0.62), (0.74, 0.86, 0.96), gain=2.6)
rim_mat = kit.flat('pod_rim', (0.02, 0.03, 0.05), (0.07, 0.10, 0.15), (0.22, 0.28, 0.38), gain=2.6)
start = -math.pi / 2  # 從正對第二個鏡頭的那一個開始，往兩邊一個一個開
for i in range(N):
    a = start + (i - N // 2) * 2 * math.pi / N
    step = abs(i - N // 2)
    t0 = T_OPEN + step * 8 + (3 if i > N // 2 else 0)
    at = V((math.cos(a) * RING, math.sin(a) * RING, 0))
    pod = lib.prop(SET, M.set('cryo_pod'), size=POD, loc=at, rot=(0, 0, a - math.pi / 2), glow=(0.10, 0.0))
    for node in lib.PROP_FX[pod.name]['glow']:  # 艙裡藍色的襯墊：蓋子掀開之後亮起來
        for f, v in ((0, 0.0), (t0 + 4, 0.0), (t0 + 16, 1.5)):
            node.outputs[0].default_value = v
            node.outputs[0].keyframe_insert('default_value', frame=f)
    hinge = bpy.data.objects.new('hinge', None)
    SET.objects.link(hinge)
    hinge.parent = pod
    hinge.location = (0, -0.40 * K, 1.64 * K)
    for name, mat, size, back in (('rim', rim_mat, (0.74, 0.20, 1.42), 0.0), ('lid', lid_mat, (0.62, 0.24, 1.28), -0.035)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=18, ring_count=10)
        part = bpy.context.object
        lib.move_to([part], SET)
        bpy.ops.object.shade_smooth()
        part.parent = hinge
        part.location = (0, (-0.04 + back) * K, -0.66 * K)
        part.scale = (size[0] * K, size[1] * K, size[2] * K)
        part.data.materials.append(mat)
    for sx in (-1, 1):  # 兩根撐桿：一頭在艙身開口的兩側，一頭在艙蓋的邊上，跟著蓋子伸長
        foot = bpy.data.objects.new('strut_foot', None)
        SET.objects.link(foot)
        foot.parent = pod
        foot.location = (sx * 0.34 * K, -0.36 * K, 1.25 * K)
        tip = bpy.data.objects.new('strut_tip', None)
        SET.objects.link(tip)
        tip.parent = hinge
        tip.location = (sx * 0.33 * K, -0.06 * K, -0.62 * K)
        kit.rope(SET, foot, tip, rim_mat, width=0.06)
    for f, deg in ((0, 0), (t0, 0), (t0 + 3, -6), (t0 + 6, -3), (t0 + 20, -66), (t0 + 26, -60)):
        hinge.rotation_euler = (math.radians(deg), 0, 0)
        hinge.keyframe_insert('rotation_euler', frame=f)
    inward = -at.normalized()
    lamp = bpy.data.lights.new('pod', 'POINT')
    lamp.color = (0.45, 0.92, 1.0)
    lamp.use_shadow = False
    ob = bpy.data.objects.new('pod', lamp)
    SET.objects.link(ob)
    ob.location = at + inward * 1.6 + V((0, 0, 2.4))
    for f, w in ((0, 0), (t0 + 2, 0), (t0 + 18, 2600)):
        lamp.energy = w
        lamp.keyframe_insert('energy', frame=f)
    # 從艙口湧出來的白霧：艙前面的一小團，蓋子一鬆開就冒出來，之後跟整個大廳的霧連成一片
    spill = kit.fog(SET, at + inward * 2.4, radius=4.6, height=2.6, glow=0.55, seed=i)
    for f, v in ((0, 0.0), (t0 + 3, 0.0), (t0 + 22, 1.5), (t0 + 70, 0.9)):
        spill.outputs[0].default_value = v
        spill.outputs[0].keyframe_insert('default_value', frame=f)

# 整個大廳貼著地板的一層霧，艙蓋都開了之後慢慢漫開
floor = kit.fog(SET, (0, 0, 0), radius=R - 0.5, height=2.0, glow=0.45, noise_scale=0.8, falloff=False)
for f, v in ((0, 0.0), (T_OPEN + 14, 0.0), (T_OPEN + 80, 0.55), (END, 0.75)):
    floor.outputs[0].default_value = v
    floor.outputs[0].keyframe_insert('default_value', frame=f)

shots = []

# 1. 大廳的全景：領唱者飄在一圈關著的冬眠艙上方，紅光照著整個大廳；它的眼睛熄掉，直直沉下去，冷色的燈亮起來
s = Shot('still', 0, 59)
shots.append(s)
s.camera([(0, (2.0, -27.0, 2.4), (0, 2.0, 6.8)), (60, (1.6, -24.5, 2.6), (0, 2.0, 5.2))], lens=24)

# 2. 一排冬眠艙：艙蓋從中間往兩邊一個一個掀開，裡面的光亮起來，白霧湧出來
s = Shot('unseal', 60, 131)
shots.append(s)
s.camera([(0, (4.5, 4.0, 2.8), (0.0, -13.0, 2.6)), (72, (3.5, 2.0, 3.0), (0.0, -13.0, 2.6))], lens=26)

# 3. 從大廳中央往外看：所有的艙都開了，霧漫開來，牆上的窗一層一層亮起來；艾可飄在前面看著那一圈艙，再回過頭來
s = Shot('bay', 132, 191)
shots.append(s)
echo = kit.drone(s, M.model('echo'), (3.2, -1.5, 4.0), drift=(-0.4, -1.4, 0.3), scale=0.85)
for f, yaw in ((0, 1.1), (18, 1.1), (44, 2.75), (60, 2.75)):  # 先側著身子看冬眠艙，再回過頭來
    echo.root.rotation_euler = (0, 0, yaw)
    echo.root.keyframe_insert('rotation_euler', frame=s.f0 + f)
s.camera([(0, (0.0, 6.5, 6.4), (0, -10.0, 3.8)), (60, (0.0, 5.0, 7.0), (0, -10.0, 4.2))], lens=22)

kit.finish(shots, OUT, opt)
