# 主線第二關開頭的過場動畫：燈塔站。夜裡的前哨，外牆破了一個大洞；燈塔的光柱掃過缺口，
# 外面的雪地上一雙一雙紅眼亮起來。獵犬和鐵砧走到維生發電機前面站定，面對缺口。
# 一段影片 cs_m2（7 秒），配「燈塔站・拾荒隊的前哨。……」那一句；這一段沒有插圖，播完停在最後一格。
#
# blender -b --factory-startup -P scripts/art/cutscene/m2_station.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
RED = dict(glow=(0.25, 2.6), glow_from='red')
END = 167
WALL_Y = 44.0  # 外牆在哪（牆裡面是 -Y，外面的雪地是 +Y）
GAP = 15.0  # 缺口的半寬
WALL_H = 17.0
TOWER = V((-46.0, 20.0, 0.0))
TOP = 47.0  # 燈塔的燈有多高

# ---------- 佈景：夜裡的雪地，一道外牆（破了一個洞）、燈塔、三座維生發電機、幾間屋子 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world()
lib.planet(SET, direction=(0.42, 0.86, 0.30), radius=1300, sun=(-0.6, -0.3, 0.5))
NIGHT = dict(tones=((0.020, 0.035, 0.085), (0.065, 0.11, 0.23), (0.20, 0.29, 0.47)), haze=(0.012, 0.022, 0.055))  # 夜裡的雪地：遠處沉進黑裡，牆外的紅眼才跳得出來
lib.snowfield(SET, size=1400, stage=[(x, y) for x in (-30, 0, 30) for y in range(-40, 180, 30)], flat=44, rough=1.8, seed=11, **NIGHT)
moon = lib.sun(SET, direction=(-0.45, -0.50, 0.74), energy=float(opt.get('moon', 1.3)), color=(0.60, 0.72, 1.0))
moon.data.shadow_maximum_resolution = 0.05
scene.eevee.shadow_pool_size = '1024'
back = lib.sun(SET, direction=(0.3, 0.8, 0.35), energy=0.35, color=(0.55, 0.66, 1.0))  # 從牆外照回來的一點光：缺口的邊才有輪廓
back.data.use_shadow = False
lib.snowfall(SET, center=(0, 20, 0), box=(170, 170, 50), count=7000)

steel = kit.flat('wall_steel', (0.008, 0.011, 0.022), (0.026, 0.034, 0.060), (0.085, 0.105, 0.165), noise=0.12, scale=0.06, gain=float(opt.get('wall', 1.1)))
dark = kit.flat('wall_dark', (0.004, 0.006, 0.012), (0.014, 0.018, 0.032), (0.05, 0.062, 0.10), gain=1.0)
amber = kit.emit('station_amber', (1.0, 0.52, 0.14), 2.6)
cyan = kit.emit('station_cyan', (0.30, 0.92, 1.0), 2.2)
warm = kit.emit('station_window', (1.0, 0.70, 0.36), 1.8)
snow = kit.flat('wall_snow', (0.05, 0.08, 0.17), (0.16, 0.24, 0.42), (0.42, 0.52, 0.72), gain=2.0)
rnd = random.Random(7)


def lamp(loc, color, energy, col=SET):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color = color
    data.energy = energy
    data.use_shadow = False
    ob = bpy.data.objects.new('lamp', data)
    ob.location = loc
    col.objects.link(ob)
    return ob


# 外牆：一片一片的鋼板，上緣高高低低；缺口兩邊的板子歪掉了
for side in (-1, 1):
    x = GAP
    i = 0
    while x < 150:
        w = rnd.uniform(11, 15)
        h = WALL_H + rnd.uniform(-1.5, 1.5)
        near = i == 0
        tilt = side * math.radians(rnd.uniform(9, 14)) if near else 0.0  # 缺口旁邊那一片往外倒
        kit.box(SET, (side * (x + w / 2), WALL_Y + (1.2 if near else 0), h / 2 - (0.8 if near else 0)), (w - 0.5, 3.0, h), steel, rot=(math.radians(-7) if near else 0, tilt, 0))
        kit.box(SET, (side * (x + w / 2), WALL_Y - 1.7, h * 0.36), (w - 0.5, 0.5, 0.7), dark)  # 板子上的橫樑
        kit.box(SET, (side * (x + w / 2), WALL_Y - 1.7, h * 0.72), (w - 0.5, 0.5, 0.7), dark)
        if not near:
            for j in range(1, int(w // 3.2)):  # 直的肋
                kit.box(SET, (side * (x + j * 3.2), WALL_Y - 1.6, h / 2), (0.45, 0.4, h), dark)
            kit.box(SET, (side * (x + w / 2), WALL_Y, h + 0.25), (w - 0.3, 3.4, 0.5), snow)  # 牆頭的積雪
            if i % 2 == 0:
                kit.box(SET, (side * (x + w / 2), WALL_Y - 1.62, h * 0.54), (w * 0.5, 0.2, 0.22), cyan)
        if i % 2 == 1:  # 牆頭一盞警示燈
            kit.box(SET, (side * (x + w / 2), WALL_Y - 1.2, h + 0.5), (1.4, 0.8, 0.9), amber)
            lamp((side * (x + w / 2), WALL_Y - 5, h + 1), (1.0, 0.55, 0.2), 16000)
        x += w
        i += 1
# 缺口：倒在地上的板子、扯斷的樑、殘骸
for x, y, rz, tilt in ((-12.0, WALL_Y - 7.0, 0.5, 86), (10.5, WALL_Y + 7.5, -0.3, 87), (13.0, WALL_Y - 5.0, 1.1, 82)):
    kit.box(SET, (x, y, 0.5), (9.5, 2.6, 12.0), steel, rot=(math.radians(tilt), 0.06, rz))
for x, y, s in ((-12.5, WALL_Y - 2.5, 7.0), (13.5, WALL_Y + 2.0, 6.0)):
    lib.prop(SET, M.set('wreck_debris'), size=s, loc=(x, y, -0.3), rot=(0, 0, rnd.uniform(0, 6.2)))
kit.sparks(SET, (-14.2, WALL_Y - 0.6, 9.5), 0, END, count=5, reach=1.8, power=6000, seed=4)  # 扯斷的電纜還在噴火花

# 燈塔：一座高塔，塔頂的燈一圈一圈地掃
lib.prop(SET, M.set('keel_tower'), size=TOP + 3, loc=TOWER, shade=(0.20, 0.26, 0.42))
kit.halo(SET, (TOWER.x, TOWER.y, TOP), size=6.5, color=(1.0, 0.93, 0.74), alpha=0.8)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, segments=12, ring_count=8, location=(TOWER.x, TOWER.y, TOP))
bulb = bpy.context.object
lib.move_to([bulb], SET)
bulb.data.materials.append(kit.emit('beacon', (1.0, 0.95, 0.80), 9.0))
bulb.visible_shadow = False
pivot = bpy.data.objects.new('beam_pivot', None)
SET.objects.link(pivot)
pivot.location = (TOWER.x, TOWER.y, TOP)
for j, (r2, alpha) in enumerate(((8.0, 0.022), (4.2, 0.035), (1.7, 0.07))):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=1.4 - j * 0.4, radius2=r2, depth=330, location=(0, 0, 0))
    cone = bpy.context.object
    lib.move_to([cone], SET)
    cone.parent = pivot
    cone.location = (0, 0, 165)
    cone.data.materials.append(kit.see_through('beacon_beam_%d' % j, (1.0, 0.95, 0.82), alpha * float(opt.get('beam', 1.0))))
    cone.visible_shadow = False
spot = bpy.data.lights.new('beacon_spot', 'SPOT')  # 光柱真的照得到東西：掃到哪裡，哪裡的雪地和機群就亮一下
spot.color = (1.0, 0.94, 0.80)
spot.energy = float(opt.get('spot', 9.0e6))
spot.spot_size = math.radians(7.0)
spot.spot_blend = 0.5
spot.use_shadow = False
spot_ob = bpy.data.objects.new('beacon_spot', spot)
SET.objects.link(spot_ob)
spot_ob.parent = pivot
spot_ob.rotation_euler = (math.pi, 0, 0)  # 聚光燈照的是自己的 -Z，光錐畫的是 +Z
# 掃的角度：0 是朝 -Y，轉 114 度剛好對著缺口。兩個鏡頭一路掃過去
A0, A1 = float(opt.get('a0', 93)), float(opt.get('a1', 166))
for f, deg in ((0, A0), (END + 1, A1)):
    pivot.rotation_euler = (math.radians(float(opt.get('dip', 101.5))), 0, math.radians(deg))
    pivot.keyframe_insert('rotation_euler', frame=f)
for fc in lib.fcurves(pivot.animation_data.action):
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'


gen_steel = kit.flat('gen_steel', (0.020, 0.028, 0.050), (0.07, 0.095, 0.15), (0.22, 0.28, 0.40), gain=2.2)


def generator(at, k=1.5):
    """維生發電機：鋼的底座、中間一根發青光的芯、兩根支柱、上面一個蓋子和一顆橘色的燈（跟戰場上那個圖示同一個樣子）"""
    x, y = at

    def cyl(r, h, z, mat):
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=r * k, depth=h * k, location=(x, y, (z + h / 2) * k))
        o = bpy.context.object
        lib.move_to([o], SET)
        o.data.materials.append(mat)
        return o

    cyl(3.6, 1.1, 0.0, gen_steel)
    core = cyl(1.5, 4.6, 1.1, cyan)
    core.visible_shadow = False
    cyl(3.2, 0.9, 5.7, gen_steel)
    for sx in (-1, 1):
        kit.box(SET, (x + sx * 2.7 * k, y, 3.4 * k), (0.6 * k, 0.6 * k, 4.8 * k), dark)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0 * k, segments=14, ring_count=8, location=(x, y, 6.6 * k))
    dome = bpy.context.object
    lib.move_to([dome], SET)
    dome.scale = (1, 1, 0.55)
    dome.data.materials.append(amber)
    dome.visible_shadow = False
    kit.halo(SET, (x, y, 3.4 * k), size=3.6 * k, color=(0.35, 0.92, 1.0), alpha=0.32)
    lamp((x, y - 4.5 * k, 3.4 * k), (0.35, 0.92, 1.0), 26000)
    lamp((x, y + 4.5 * k, 3.4 * k), (0.35, 0.92, 1.0), 26000)


GENS = ((-18.0, 8.0), (17.5, 6.0), (-6.0, -40.0))  # 第三座在鏡頭後面：第二個鏡頭的攝影機不能泡在它的光暈裡
for g in GENS:
    generator(g)

# 屋子：幾間矮的艙房，窗是暖色的
for x, y, w, d, h, rz in ((-74, -8, 18, 12, 8.0, 0.3), (62, -36, 14, 10, 6.5, -0.1)):  # 都在鏡頭外面，只有窗的暖光會帶到
    hut = kit.box(SET, (x, y, h / 2), (w, d, h), steel, rot=(0, 0, rz))
    for j in range(3):
        win = kit.box(SET, ((j - 1) * 0.28, -0.505, 0.12), (0.14, 0.02, 0.22), warm)
        win.parent = hut
    lamp((x - math.sin(rz) * -8, y - 8, 4), (1.0, 0.66, 0.34), 9000)

# 牆外的機群：工蜂和獵手，面朝缺口。身體是暗的，看得到的是眼睛；燈塔的光掃過去的時候才看得到整台
spots = []
for i in range(54):
    x = rnd.uniform(-88, 88)
    y = WALL_Y + rnd.uniform(16, 105) + abs(x) * 0.2
    spots.append((x, y, 0.0))
spots.sort(key=lambda s: s[1])
eye = kit.emit('swarm_eye', (1.0, 0.06, 0.03), 9.0)
SWEEP = (8, 62)  # 光柱在第一個鏡頭裡掃過機群的那一段：掃到誰，誰的眼睛就亮
for k, (unit, size, front, high) in enumerate((('worker', 4.4, 1.8, 1.7), ('hunter', 6.4, 2.8, 2.0))):
    mine = [s for j, s in enumerate(spots) if (j % 3 == 2) == (k == 1)]
    roots, fx = kit.crowd(SET, M.model(unit), [(x, y, z, lib.yaw_to(V((-x * 0.4, WALL_Y - y, 0)))) for x, y, z in mine], size=size, **RED)
    for node in fx['dim']:
        node.outputs[0].default_value = 1.0
    for root, (x, y, z) in zip(roots, mine):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, segments=8, ring_count=5)
        dot = bpy.context.object
        lib.move_to([dot], SET)
        dot.parent = root
        dot.location = (0, -front, high)
        dot.data.materials.append(eye)
        dot.visible_shadow = False
        blur = kit.halo(SET, (0, 0, 0), size=0.95, color=(1.0, 0.10, 0.05), alpha=0.4)
        blur.parent = root
        blur.location = (0, -front, high)
        on = SWEEP[0] + (x + 88) / 176 * (SWEEP[1] - SWEEP[0]) + rnd.uniform(-5, 5)
        for f, s in ((0, 0.0), (on, 0.0), (on + 5, 1.25), (on + 12, 1.0)):
            dot.scale = (s, s * 0.5, s)
            dot.keyframe_insert('scale', frame=int(f))
            blur.scale = (s, s, s)
            blur.keyframe_insert('scale', frame=int(f))

bpy.context.view_layer.update()
for o in SET.all_objects:  # 很大的東西不投影（影子的緩衝區會不夠）
    if o.type == 'MESH' and max(o.dimensions) > 250:
        o.visible_shadow = False

HUNTER = M.file('hunter_rig', 'rig_result_rigged_character_glb_url.glb')
HWALK = next(iter(lib.clips(M.file('hunter_rig', 'rig_result_basic_animations_walking_glb_url.glb')).values()))
HSCALE = 4.0
HLIFT = 1.41 / 4 * HSCALE  # 綁好骨架的獵手原點在身體中間，要抬這麼高腳才會踩在地上

shots = []

# 1. 站裡的高處往缺口看：燈塔的光柱掃過缺口，牆外的雪地上一雙一雙紅眼亮起來
s = Shot('siege', 0, 83)
shots.append(s)
Actor(s, M.rig('hound'), glow=GLOW).walk(M.walk('hound'), 0, 84, (-8.0, -5.4, 0), (0, 1, 0), slow=1.7)
Actor(s, M.rig('anvil'), glow=GLOW).walk(M.walk('anvil'), 0, 84, (8.0, -7.4, 0), (0, 1, 0), phase=0.4, slow=1.7)
kit.drone(s, M.model('echo'), (-2.0, -5.0, 2.2), drift=(0.0, 13.0, 0.0)).root.rotation_euler = (0, 0, math.pi)
s.camera([(0, (19.0, -42.0, 14.5), (-3.0, 52.0, 6.5)), (84, (17.0, -36.0, 13.0), (-3.0, 54.0, 6.5))], lens=26)

# 2. 貼著地面、從小隊背後看：獵犬和鐵砧走到發電機前面站定，缺口外面的獵手一步一步逼近
s = Shot('stand', 84, 167)
shots.append(s)
hound = Actor(s, M.rig('hound'), glow=GLOW)
kit.walk_to(hound, M.walk('hound'), M.idle('hound'), 0, 46, (-8.0, 7.6, 0), (0, 1, 0), slow=1.7)
anvil = Actor(s, M.rig('anvil'), glow=GLOW)
kit.walk_to(anvil, M.walk('anvil'), M.idle('anvil'), 0, 58, (8.0, 5.6, 0), (0, 1, 0), slow=1.7)
kit.drone(s, M.model('echo'), (-2.0, 8.0, 2.2), drift=(0.0, 7.0, 0.2)).root.rotation_euler = (0, 0, math.pi)
lamp((0, -14, 9), (1.0, 0.70, 0.42), 30000, s.col)  # 站裡的燈照在小隊背上
for i, (x, y) in enumerate(((-7.0, 78.0), (5.0, 66.0), (10.0, 88.0), (-2.0, 98.0))):
    a = Actor(s, HUNTER, scale=HSCALE, outline=0.016, shade=(0.42, 0.48, 0.66), **RED)
    kit.pace(a, HWALK, 0, 84, (x, y, 0), (-x * 0.02, -1, 0), speed=3.2, slow=1.5, phase=(i * 0.31) % 1.0, lift=HLIFT)
s.camera([(0, (0.6, -14.5, 8.6), (0.0, 48.0, 3.6)), (84, (0.4, -11.5, 8.2), (0.0, 48.0, 3.8))], lens=26)

kit.finish(shots, OUT, opt)
