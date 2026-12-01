# 主線第一關開頭的過場動畫：獵犬和鐵砧走過霜原，鐵砧撬開冰封的維修艙，艾可亮起來。
# 分成兩段影片：
#   cs_m1_a（第 0 到 167 格，7 秒）：配第一句旁白「冰衛星霜眠・C-7 殘段外緣」
#   cs_m1_b（第 168 到 455 格，12 秒；撬門兩個角度、艙口特寫、收尾）：配「鐵砧的裝載臂撬開一個冰封的維修艙。裡面有東西亮了起來。」
#
# blender -b --factory-startup -P scripts/art/cutscene/m1_wake.py -- <模型資料夾> <輸出資料夾> [--only=wide,feet] [--step=24] [--res=1280x720] [--engine=eevee|cycles] [--samples=24]
# 模型資料夾（不在這個版本庫裡）要有：
#   units/anvil/、units/hound/、units/echo/   kingdom-bastion-art 的 starfall/meshy/<機體>/
#   hound_rig/               重綁的獵犬（附走路）：kingdom-bastion-art 的 starfall/cutscene/hound_rig/，下面的場景也在那個資料夾
#   hull_long/、hull_hatch/、hatch_door_plain/、wreck_ribs/、ice_rocks/   Meshy 文字轉 3D 的場景
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
from lib import Actor, Shot  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
pos = [a for a in args if not a.startswith('--')]
opt = dict((a[2:].split('=', 1) + ['1'])[:2] for a in args if a.startswith('--'))
SRC, OUT = os.path.abspath(pos[0]), pos[1]
res = tuple(int(x) for x in opt.get('res', '1280x720').split('x'))


def src(*p):
    return os.path.join(SRC, *p)


scene = lib.reset(res)
V = Vector

HOUND = src('hound_rig', 'rig_result_rigged_character_glb_url.glb')
ANVIL = src('units', 'anvil', 'rig_result_rigged_character_glb_url.glb')
ECHO = src('units', 'echo', 'image_model_urls_glb.glb')
WALK = lib.clips(src('hound_rig', 'rig_result_basic_animations_walking_glb_url.glb'))['Armature|walking_man|baselayer']
# 鐵砧用它自己那一份走路：動作裡臀部的高度是照那台機體的腿長算的，借獵犬的來用，腳會離地
WALK_A = next(iter(lib.clips(src('units', 'anvil', 'rig_result_basic_animations_walking_glb_url.glb')).values()))
IDLE = lib.clips(src('units', 'anvil', 'anim_result_animation_glb_url.glb'))['Idle']
# 獵犬自己的待機（第二個匯入的同名動作，Blender 會在名字後面加編號）
IDLE_H = next(a for k, a in lib.clips(src('units', 'hound', 'anim_result_animation_glb_url.glb')).items() if k.startswith('Idle'))
GLOW = (0.16, 1.4)  # 機體上青色的燈在夜裡自己亮

# ---------- 佈景（每個鏡頭都在）----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)

DOOR = V((0, 0, 4.3))  # 艙口的中心。船殼沿著 X 軸，正面朝 -Y
PATH = [(x, -8.5) for x in range(-10, 75, 6)] + [(4, -4), (9, -6), (0, -3)]

lib.night_world()
lib.planet(SET, direction=(0.672, 0.649, 0.358), radius=1150)
lib.snowfield(SET, stage=PATH, flat=10)
lib.snowfall(SET, center=(12, -14, 0), box=(110, 90, 45), count=6500)
lib.sun(SET, direction=(-0.35, -0.55, 0.62), energy=2.4)  # 行星的反光：從鏡頭這一側的斜上方照過來
lib.sun(SET, direction=(0.7, 0.6, 0.25), energy=0.9, color=(0.35, 0.75, 0.9))  # 極光那一側的邊緣光

# 船身：橫躺在冰原上的一長段（跟插圖 cg_wake 一樣是橫的），艙口開在它側面靠近地面的地方。
# 模型是一整根圓筒（一頭是實心的筒身、中間一段只剩骨架、另一頭收成尖的），放大到直徑二十公尺上下、底下埋進雪裡幾公尺。
# 轉 180 度、擺在這個位置，艙口剛好落在實心筒身上沒有凸出物的一段，骨架從艙口右邊幾公尺開始（跟插圖一樣：左邊是船身，右邊看得到天空）。
# 再多轉 12 度：右邊那一頭往後退，收尾的鏡頭裡船身才不會把行星整個擋住。
# 筒身表面有幾個凸出的東西，左右挪幾公尺就可能卡進艙口裡，改位置之後要看一眼艙口的特寫
HULL = [float(x) for x in opt.get('hull', '108,-3.3,8.75,-2.8,192').split(',')]  # 長度、x、y、z、轉幾度
lib.prop(SET, src('hull_long', 'text_model_urls_glb.glb'), size=HULL[0], loc=(HULL[1], HULL[2], HULL[3]), rot=(0, 0, math.radians(HULL[4])))
ring = lib.prop(SET, src('hull_hatch', 'text_model_urls_glb.glb'), size=7.4, loc=(DOOR.x, 1.6, DOOR.z - 3.7))
ribs = lib.prop(SET, src('wreck_ribs', 'text_model_urls_glb.glb'), size=170, loc=(120, 150, -5), rot=(0, 0, math.radians(-25)))
ribs2 = lib.prop(SET, src('wreck_ribs', 'text_model_urls_glb.glb'), size=110, loc=(-110, 130, -6), rot=(0, 0, math.radians(60)))
for i, (x, y, s, r) in enumerate(((-16, -13, 9, 0.4), (30, -26, 7, 2.1), (72, 8, 12, 1.2), (-30, 3, 14, 3.0), (-12, -52, 6, 4.4), (90, -24, 10, 5.2), (-40, -60, 8, 0.9))):
    lib.prop(SET, src('ice_rocks', 'text_model_urls_glb.glb'), size=s, loc=(x, y, -0.4), rot=(0, 0, r), shade=(0.16, 0.30, 0.55))

# 艙門：關著的時候蓋在艙口前面，絞鍊在右邊，往外（-Y）甩開。
# 鐵砧的右手一直抓在門沒有絞鍊的那一邊：先扳（門只晃動），門鬆開之後它倒退著把門拖開，身體的位置是從門的角度算出來的
T_GRIP = 168  # 撬門那個鏡頭的第一格（整段的格數）
T_OPEN = T_GRIP + 36  # 門鬆開的那一格
SWING = 60  # 門從鬆開到全開要幾格
OPEN_DEG = 104.0  # 開過九十度：收尾的鏡頭在左前方，門要轉過來一點才看得到它是開著的（八十幾度的時候幾乎只剩一條線）
T_EYES = T_OPEN + SWING + 6  # 切進艙口特寫的那一格：門剛開到底
T_WAKE = T_EYES + 32  # 艾可的眼睛亮起來的那一格
R_DOOR = 2.35
GRIP_Z = DOOR.z + 0.2  # 手抓在門邊的高度：比肩膀低一點，手臂是往前、稍微往下伸的
HINGE = V((DOOR.x + R_DOOR, -0.55, 0))
STRAIN = ((T_GRIP, 0.0), (T_GRIP + 6, 0.0), (T_GRIP + 10, 3.4), (T_GRIP + 14, 1.0), (T_GRIP + 22, 1.4), (T_GRIP + 26, 5.2), (T_GRIP + 30, 2.4), (T_OPEN, 6.0))


def door_angle(f):
    """艙門在第 f 格（整段的格數）開了幾度"""
    if f <= T_GRIP:
        return 0.0
    if f <= T_OPEN:
        for (f0, a0), (f1, a1) in zip(STRAIN, STRAIN[1:]):
            if f <= f1:
                return a0 + (a1 - a0) * (f - f0) / (f1 - f0)
    if f > T_OPEN + SWING:  # 甩過頭一點再彈回來
        v = min(1.0, (f - T_OPEN - SWING) / 12)
        return OPEN_DEG + 4 - 4 * v * v * (3 - 2 * v)
    u = (f - T_OPEN) / SWING
    return 6.0 + (OPEN_DEG + 4 - 6.0) * u * u * u * (u * (6 * u - 15) + 10)


hinge = bpy.data.objects.new('hinge', None)
SET.objects.link(hinge)
hinge.location = HINGE
door = lib.prop(SET, src('hatch_door_plain', 'text_model_urls_glb.glb'), size=2 * R_DOOR, outline=0.004)
door.parent = hinge
door.location = (-R_DOOR, 0, DOOR.z - R_DOOR)
for f in [0] + list(range(T_GRIP, T_OPEN + SWING + 14)) + [456]:
    hinge.rotation_euler = (0, 0, math.radians(door_angle(f)))
    hinge.keyframe_insert('rotation_euler', frame=f)
# 手抓的那一點：在門邊上、稍微靠門的正面，跟著門轉
RIM = R_DOOR + math.sqrt(R_DOOR ** 2 - (GRIP_Z - DOOR.z) ** 2) - 0.2
grip = bpy.data.objects.new('grip', None)
SET.objects.link(grip)
grip.parent = hinge
grip.location = (-RIM, -0.25, GRIP_Z)


def hold_door(actor, f0, f1, lean=(), ref=None):
    """讓 actor 在第 f0 到 f1 格（整段的格數）用右手抓著門邊、跟著門走：站在門邊的斜前方，肩膀到門邊剛好是手臂伸出去的長度。
    lean：[(格, 往後仰幾度)]，用力扳的時候身體往後仰。ref：量肩膀位置的那一格（要是站著不動的姿勢；兩個鏡頭接著拍同一個動作時要用同一格，
    不然切過去的時候站的位置會差一點）。回傳手搆不到門邊的最大落差（公尺）"""
    scene.frame_set(f0 if ref is None else ref)
    actor.root.location = (0, 0, 0)
    actor.root.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    bones = actor.arm.pose.bones
    world = actor.arm.matrix_world
    sh = world @ bones['RightArm'].head  # 身體放在原點、不轉的時候，右肩在哪裡（公尺）
    elbow, wrist = world @ bones['RightForeArm'].head, world @ bones['RightHand'].head
    length = (elbow - sh).length + (wrist - elbow).length
    print('HOLD shoulder (%.2f, %.2f, %.2f) arm %.2f m' % (sh.x, sh.y, sh.z, length))
    for f in range(f0, f1 + 1):
        th = math.radians(door_angle(f))
        back = 0.0
        for (a, x), (b, y) in zip(lean, lean[1:]):
            if a <= f <= b:
                back = x + (y - x) * (f - a) / max(1, b - a)
        tilt = math.radians(back)
        # 往後仰之後的肩膀（模型面朝 -Y，往後仰是肩膀往 +Y 移）
        s = V((sh.x, sh.y * math.cos(tilt) + sh.z * math.sin(tilt), -sh.y * math.sin(tilt) + sh.z * math.cos(tilt)))
        r_hat = V((-math.cos(th), -math.sin(th), 0))
        n_hat = V((math.sin(th), -math.cos(th), 0))
        u = (r_hat + n_hat).normalized()
        yaw = lib.yaw_to(-u)
        g = HINGE + r_hat * RIM + n_hat * 0.25
        flat = math.sqrt(max((0.84 * length) ** 2 - (s.z - GRIP_Z) ** 2, 0.2))
        off = lib.Matrix.Rotation(yaw, 3, 'Z') @ V((s.x, s.y, 0))
        actor.root.location = (g.x + u.x * flat - off.x, g.y + u.y * flat - off.y, 0)
        actor.root.rotation_euler = (-tilt, 0, yaw)
        actor.root.keyframe_insert('location', frame=f)
        actor.root.keyframe_insert('rotation_euler', frame=f)
    gap = lib.reach(actor, 'Right', grip, f0, f1)
    print('HOLD frames %d-%d worst gap %.3f m' % (f0, f1, gap))
    return gap

# 艙口裡面：盡頭一片黑，門開了之後亮起青色的光
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=3.6, fill_type='NGON', location=(DOOR.x, 3.3, DOOR.z), rotation=(math.radians(90), 0, 0))
back = bpy.context.object
lib.move_to([back], SET)
bm = bpy.data.materials.new('void')
bm.use_nodes = True
bm.node_tree.nodes.clear()
e = bm.node_tree.nodes.new('ShaderNodeEmission')
e.inputs['Color'].default_value = (0.0, 0.01, 0.02, 1)
bm.node_tree.links.new(e.outputs[0], bm.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
back.data.materials.append(bm)
glow_data = bpy.data.lights.new('wake', 'POINT')
glow_data.color = (0.25, 0.9, 1.0)
glow_data.shadow_soft_size = 1.2
glow_ob = bpy.data.objects.new('wake', glow_data)
SET.objects.link(glow_ob)
glow_ob.location = (DOOR.x, 1.4, DOOR.z + 0.3)
for f, w in ((0, 0), (T_OPEN + 8, 0), (T_OPEN + SWING, 12000), (T_WAKE, 12000), (T_WAKE + 26, 30000), (456, 30000)):
    glow_data.energy = w
    glow_data.keyframe_insert('energy', frame=f)
spill = bpy.data.lights.new('spill', 'SPOT')  # 從艙口照到雪地和機體上的光
spill.color = (0.3, 0.9, 1.0)
spill.spot_size = math.radians(95)
spill.spot_blend = 0.6
spill_ob = bpy.data.objects.new('spill', spill)
SET.objects.link(spill_ob)
spill_ob.location = (DOOR.x, 1.0, DOOR.z)
spill_ob.rotation_euler = (math.radians(98), 0, 0)
for f, w in ((0, 0), (T_OPEN + 8, 0), (T_OPEN + SWING, 90000), (T_WAKE, 90000), (T_WAKE + 26, 260000), (456, 260000)):
    spill.energy = w
    spill.keyframe_insert('energy', frame=f)


def echo(shot, loc, wake_at=None, bob=0.12, drift=None, dim=()):
    """艾可：沒有骨架，自己上下飄。wake_at：這個鏡頭的第幾格眼睛亮起來（None 是一直亮著）。
    dim：[(第幾格, 亮度)]，還沒醒的時候整台是暗的"""
    a = Actor(shot, ECHO, scale=1.25, outline=0.01, glow=(0.16, 0.0 if wake_at is not None else 3.0))
    a.root.rotation_euler = (0, 0, 0)
    n = shot.f1 - shot.f0
    for f in range(0, n + 1, 4):
        t = f / max(1, n)
        p = V(loc) + (V(drift) * t if drift else V((0, 0, 0)))
        a.root.location = p + V((0, 0, bob * math.sin(f / lib.FPS * 2 * math.pi * 0.45)))
        a.root.keyframe_insert('location', frame=shot.f0 + f)
    if wake_at is not None:
        for val in a.glow:
            for f, s in ((0, 0), (wake_at, 0), (wake_at + 3, 4), (wake_at + 6, 0.3), (wake_at + 10, 4.5), (wake_at + 13, 1.0), (wake_at + 22, 3.2)):
                val.outputs[0].default_value = s
                val.outputs[0].keyframe_insert('default_value', frame=shot.f0 + f)
    for node in a.dim:
        for f, s in dim:
            node.outputs[0].default_value = s
            node.outputs[0].keyframe_insert('default_value', frame=shot.f0 + f)
    return a


shots = []
LEFT = (-1, 0, 0)

# 1. 霜原的大遠景：兩台機體沿著船殼走過來
s = Shot('wide', 0, 95)
shots.append(s)
Actor(s, HOUND, glow=GLOW).walk(WALK, 0, 96, (52, -9, 0), LEFT, slow=1.5)
Actor(s, ANVIL, glow=GLOW).walk(WALK_A, 0, 96, (64, -6.5, 0), LEFT, slow=1.62, phase=0.35)
s.camera([(0, (-34, -84, 3.0), (26, 0, 13)), (96, (-28, -74, 2.8), (24, 0, 12.5))], lens=30)

# 2. 貼著地面的鏡頭：獵犬迎面走來，鐵砧跟在後面
s = Shot('feet', 96, 167)
shots.append(s)
h = Actor(s, HOUND, glow=GLOW)
h.walk(WALK, 0, 72, (34, -8.5, 0), LEFT, slow=1.5)
Actor(s, ANVIL, glow=GLOW).walk(WALK_A, 0, 72, (47, -5.5, 0), LEFT, slow=1.62, phase=0.4)
look = s.empty('feet_look', (0, 0, 1.05))
look.parent = h.root
s.camera([(0, (22.5, -15, 1.4), None), (72, (9.5, -16.5, 1.6), None)], lens=27, look=look)

# 3. 撬門，兩個角度拍同一個動作（獵犬在畫面外）。鐵砧先扳一秒半（身體一下一下往後仰、門跟著晃），門鬆開之後倒退兩步把門拖開。
# 它抓的是門沒有絞鍊的那一邊，所以是從艙口的左邊開始、沿著門掃過的弧線退到右邊。兩個角度都在艙口的右前方（同一側，切過去左右不會反過來）：
#   pry   在地面：鐵砧在門的左邊，伸出去抓門的右手臂橫在畫面上，看得到它往後仰、門開始鬆動
#   swing 門一鬆開就切到高處往下看：門從上面看像柵門一樣轉開，鐵砧抓著門的一端倒退，後面露出黑的艙口；從這麼高看，誰也擋不到誰
# 試過而且被 Sonnet 裁判退回的拍法（每一輪的畫面在 STARFALL_CUTSCENES.md 有記）：
#   從左前方或左前方的高處一個鏡頭拍完：鐵砧中途整個擋在艙口前，像門自己開了、機體瞬間換位
#   右前方的地面一個鏡頭拍完：門是朝鏡頭轉過來的，看起來一直沒開，只看到機體走開
#   右前方的地面切到左前方：兩個角度在動作的兩側，切過去的時候鐵砧像是從門的左邊跳到右邊
LEAN = [(T_GRIP, 1), (T_GRIP + 6, 2), (T_GRIP + 10, 11), (T_GRIP + 14, 4), (T_GRIP + 22, 5), (T_GRIP + 26, 14), (T_GRIP + 30, 7), (T_OPEN, 15), (T_OPEN + 16, 7), (T_OPEN + SWING, 0), (288, 0)]
T_CUT = T_OPEN + 20  # 切到高處的那一格：門剛鬆開、轉了二十幾度


def puller(shot):
    """抓著門的鐵砧。兩個角度各匯入一台，動作都排在整段的同一格上，所以切過去的時候姿勢和位置是接著的"""
    a = Actor(shot, ANVIL, glow=GLOW)
    a.play(IDLE, start=T_GRIP - shot.f0, blend=0, end=1)  # 待機只取第一格：站著不動（Meshy 的待機會轉身，手就離開門了）
    a.play(WALK_A, start=T_OPEN - shot.f0, speed=(WALK_A.frame_range[1] - WALK_A.frame_range[0]) / SWING, blend=6, reverse=True)
    a.play(IDLE, start=T_OPEN + SWING - shot.f0, blend=10, end=1)
    hold_door(a, shot.f0, shot.f1, lean=LEAN, ref=T_GRIP)
    return a


s = Shot('pry', T_GRIP, T_CUT - 1)
shots.append(s)
puller(s)
echo(s, (DOOR.x, 0.6, DOOR.z - 0.2), wake_at=10000, dim=[(0, 0.12)])
s.camera([(0, (13, -14, 3.4), (-1.2, -2.6, 4.6)), (T_CUT - T_GRIP, (13.8, -15.2, 3.4), (-0.8, -3.0, 4.6))], lens=35)

s = Shot('swing', T_CUT, T_EYES - 1)
shots.append(s)
puller(s)
echo(s, (DOOR.x, 0.6, DOOR.z - 0.2), wake_at=10000, dim=[(0, 0.12)])
# 看的點放在鐵砧退到的位置再往外一點：整個動作落在畫面的上面三分之二（遊戲裡下面三分之一會被對話框蓋住）
s.camera([(0, (11, -20, 18.5), (0.8, -6.0, 1.5)), (T_EYES - T_CUT, (10.4, -19.4, 18), (1.0, -6.2, 1.5))], lens=30)

# 4. 艙口的特寫：先是黑的，一秒多之後兩個眼睛亮起來，整台跟著亮
s = Shot('eyes', T_EYES, 359)
shots.append(s)
echo(s, (DOOR.x, 1.9, DOOR.z - 0.2), wake_at=T_WAKE - T_EYES, bob=0.05, drift=(0, -0.9, 0.1), dim=[(0, 0.12), (T_WAKE - T_EYES + 2, 0.12), (T_WAKE - T_EYES + 28, 1.0)])
s.camera([(0, (-1.6, -9.8, 4.0), (0, 1, 4.3)), (360 - T_EYES, (-1.0, -7.4, 4.1), (0, 1, 4.3))], lens=42)

# 5. 跟插圖同一個構圖：艾可在艙口，鐵砧站在門的右邊、左手扶著打開的門，獵犬站在它右後方
s = Shot('wake', 360, 455)
shots.append(s)
anvil = Actor(s, ANVIL, glow=GLOW).place((6.4, -5.5, 0), (-0.85, 0.5, 0))
anvil.play(IDLE, start=0, blend=0, end=1)
print('HOLD wake worst gap %.3f m' % lib.reach(anvil, 'Left', grip, s.f0, s.f1))
Actor(s, HOUND, glow=GLOW).place((10.6, -7.8, 0), (-0.8, 0.6, 0)).play(IDLE_H, start=0, blend=0, end=1)  # 站定、面向艙口（待機的動作會轉身）
echo(s, (DOOR.x, 0.6, DOOR.z - 0.2), bob=0.14, drift=(0.1, -1.3, 0.15))
s.camera([(0, (-7, -23, 2.4), (5.0, -2.5, 6.6)), (96, (-6, -21.6, 2.4), (4.8, -2.5, 6.6))], lens=32)

lib.render(shots, OUT, engine=opt.get('engine', 'eevee'), samples=int(opt.get('samples', 24)), only=opt['only'].split(',') if 'only' in opt else None, step=int(opt.get('step', 1)))
