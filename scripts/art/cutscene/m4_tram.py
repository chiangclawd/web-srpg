# 主線第四關開頭的過場動畫：冰下的電車隧道。小隊的電車停在被切斷的軌道前面，
# 雨燕被兩台獵手追著從隧道深處衝過來，在獵犬和鐵砧面前急停。
# 一段影片 cs_m4（10 秒），配「喂 ——！月台上有人嗎？……」那一句，最後一個鏡頭的構圖跟插圖 cg_tram 一樣。
#
# blender -b --factory-startup -P scripts/art/cutscene/m4_tram.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
RED = dict(glow=(0.25, 2.2), glow_from='red')  # 獵手的紅眼
EAST = (1, 0, 0)

# ---------- 佈景：隧道沿著 X 軸，軌道在靠 -Y 的那一側，機體跑的是靠 +Y 的這一側 ----------
# 三個鏡頭都在軌道這一側（-Y），雨燕在畫面上一直是由左往右跑
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.01, 0.02, 0.05), zenith=(0.0, 0.01, 0.02), stars=0)
TRACK = -6.0
CUT = (17.0, 26.0)  # 電車前面被切掉的那一段軌道
kit.tunnel(SET, -260, 80, radius=14.0, rib_gap=11.0, power=float(opt.get('lamp', 1000)), wall_gain=float(opt.get('wall', 0.8)), floor_gain=float(opt.get('floor', 0.6)))
kit.rails(SET, -260, 80, y=TRACK, cut=CUT)
kit.fill(SET, (0.08, -0.22, 0.97), energy=float(opt.get('key', 1.6)), color=(0.62, 0.76, 1.0), shadow=True)  # 幾乎從正上方：影子落在腳邊
kit.fill(SET, (0.7, -0.5, 0.35), energy=float(opt.get('fill', 0.7)), color=(1.0, 0.80, 0.60))

# 小隊的電車：停在切口前面，車頭朝 +X，車窗和車頭燈都亮著
TRAM_LEN = 21.0
TRAM_X = 3.5
tram = lib.prop(SET, M.set('tram_car'), size=TRAM_LEN, loc=(TRAM_X, TRACK, 0.5), glow=(0.45, 1.25), glow_from='red')
nose = V((TRAM_X + TRAM_LEN / 2, TRACK, 0))
head = bpy.data.lights.new('headlamp', 'SPOT')
head.energy = 14000
head.color = (1.0, 0.86, 0.6)
head.spot_size = math.radians(55)
head.spot_blend = 0.5
head.use_shadow = False
head_ob = bpy.data.objects.new('headlamp', head)
SET.objects.link(head_ob)
head_ob.location = nose + V((0.6, 0, 2.6))
head_ob.rotation_euler = (math.radians(78), 0, -math.pi / 2)

RUN = M.run('swift')
STOP = M.motion('motions_c', 'Sprint_and_Sudden_Stop')
HUNTER = M.file('hunter_rig', 'rig_result_rigged_character_glb_url.glb')
HRUN = next(iter(lib.clips(M.file('hunter_rig', 'rig_result_basic_animations_running_glb_url.glb')).values()))
HWALK = next(iter(lib.clips(M.file('hunter_rig', 'rig_result_basic_animations_walking_glb_url.glb')).values()))
SWIFT_V = 3.0 * lib.SCALE / 1.1  # 雨燕跑步的速度（公尺／秒），跟 Actor.walk 算的一樣
HSCALE = 4.0  # 肩高不到三公尺，大約到雨燕的腰（跟插圖一樣）
HLIFT = 1.41 / 4 * HSCALE  # 綁好骨架的獵手原點在身體中間，要抬這麼高腳才會踩在地上
HSLOW = 1.7  # 獵手跑步的循環放慢的倍數


def strip(actor, action, start, end, scale, phase=0.0, blend=0):
    """把一個原地的循環鋪在第 start 到 end 格"""
    ad = actor.arm.animation_data
    a0, a1 = action.frame_range
    st = ad.nla_tracks.new().strips.new(action.name, int(actor.shot.f0 + start), action)
    st.action_slot = action.slots[0]
    st.scale = scale
    st.repeat = (end - start) / ((a1 - a0) * scale) + 2
    st.frame_start = actor.shot.f0 + start - phase * (a1 - a0) * scale
    st.blend_in = blend
    st.extrapolation = 'HOLD_FORWARD' if len(ad.nla_tracks) > 1 else 'HOLD'
    return st


def hunter(shot, start, end, loc, phase=0.0, speed=11.5, prowl=None):
    """一台用四條腿跑的獵手：跑步的循環是原地的，身體照 speed（公尺／秒）往前移。
    prowl=(格數, 速度)：跑到 end 之後慢下來，用走的再往前逼近這麼多格"""
    a = Actor(shot, HUNTER, scale=HSCALE, outline=0.016, shade=(0.42, 0.48, 0.66), **RED)
    for node in a.dim:  # 深灰的機身在暗的隧道裡會糊成一團，整台提亮一點
        node.outputs[0].default_value = 1.3
    strip(a, HRUN, start, end + (8 if prowl else 0), HSLOW, phase)
    loc = V(loc) + V((0, 0, HLIFT))
    a.place(loc, EAST, frame=start)
    at = loc + V(EAST) * speed * (end - start) / lib.FPS
    a.place(at, EAST, frame=end)
    if prowl:
        n, v = prowl
        strip(a, HWALK, end, end + n, 1.6, blend=8)
        mid = at + V(EAST) * (speed + v) / 2 * 8 / lib.FPS
        a.place(mid, EAST, frame=end + 8)
        a.place(mid + V(EAST) * v * (n - 8) / lib.FPS, EAST, frame=end + n)
    return a


def aim(actor, side, at, f0, f1):
    """把一隻手從原本的位置舉到 at（世界座標），鏡頭裡的第 f0 到 f1 格，之後一直舉著。要在走位都排好之後才呼叫"""
    shot = actor.shot
    scene.frame_set(shot.f0 + f0)
    bpy.context.view_layer.update()
    start = actor.arm.matrix_world @ actor.arm.pose.bones[side + 'Hand'].head
    target = shot.empty('aim', start)
    for i in range(f1 - f0 + 1):
        u = i / (f1 - f0)
        target.location = start.lerp(V(at), 1 - (1 - u) ** 2)
        target.keyframe_insert('location', frame=shot.f0 + f0 + i)
    return lib.reach(actor, side, target, shot.f0 + f0, shot.f1)


shots = []
d = SWIFT_V * 3  # 三秒跑多遠

# 1. 隧道深處：雨燕朝鏡頭衝過來，兩台獵手追在後面。鏡頭在斜前方倒退著跟（斜一點才看得到獵手的四條腿）
s = Shot('run', 0, 71)
shots.append(s)
X0 = -150.0
swift = Actor(s, M.rig('swift'), glow=GLOW)
swift.walk(RUN, 0, 72, (X0, 1.5, 0), EAST, slow=1.1, speed=3.0)
hunter(s, 0, 72, (X0 - 11.0, 4.0, 0), phase=0.0, speed=SWIFT_V + 0.5)
hunter(s, 0, 72, (X0 - 16.0, -3.2, 0), phase=0.45, speed=SWIFT_V + 0.7)
look = s.empty('run_look', (0, 1.0, 0.9))  # 雨燕身後一點、胸口的高度
look.parent = swift.root
s.camera([(0, (X0 + 14, -9.0, 2.2), None), (72, (X0 + 13 + d, -8.8, 2.4), None)], lens=26, look=look)

# 2. 從旁邊跟著拍：雨燕在前，兩台獵手在後面越追越近，軌道在前景刷過去
s = Shot('side', 72, 143)
shots.append(s)
X0 = -84.0
swift = Actor(s, M.rig('swift'), glow=GLOW)
swift.walk(RUN, 0, 72, (X0, 1.5, 0), EAST, slow=1.1, speed=3.0, phase=0.3)
hunter(s, 0, 72, (X0 - 9.5, 5.6, 0), phase=0.2, speed=SWIFT_V + 0.4)
hunter(s, 0, 72, (X0 - 14.0, -2.6, 0), phase=0.65, speed=SWIFT_V + 0.6)
look = s.empty('side_look', (0, 0.9, 0.8))  # 雨燕和獵手中間
look.parent = swift.root
s.camera([(0, (X0 + 1.0, -11.0, 2.6), None), (72, (X0 + 0.0 + d, -11.0, 2.6), None)], lens=20, look=look)

# 3. 月台：跟插圖 cg_tram 同一個構圖。電車停在左後方，前面的軌道被切斷；獵犬和鐵砧背對鏡頭站在右前方，
#    雨燕衝過來急停，兩台獵手慢下來、壓低身子逼近，獵犬把左手的槍伸直指向靠近的那一台
s = Shot('stop', 144, 239)
shots.append(s)
# 待機的動作只取第一格（Meshy 的待機會大幅度轉身，兩台站這麼近會撞在一起）
hound = Actor(s, M.rig('hound'), glow=GLOW).place((25.5, 7.1, 0), (-1, -0.3, 0))
hound.play(M.idle('hound'), start=0, blend=0, end=1)
Actor(s, M.rig('anvil'), glow=GLOW).place((33.0, 6.7, 0), (-1, -0.15, 0)).play(M.idle('anvil'), start=0, blend=0, end=1)
# 急停的動作自己會往前衝 16 公尺：臀部從根部前面 6.8 公尺的地方開始，停在 23.1 公尺的地方
swift = Actor(s, M.rig('swift'), glow=GLOW).place((-3.1, 1.0, 0), EAST)
swift.play(STOP, start=0, speed=0.85, blend=0)
print('GROUND swift lowered by up to %.2f m' % kit.ground(swift, s.f0, s.f1))  # 這個動作會越飄越高，壓回地面
hunter(s, 0, 40, (-16.8, -2.0, 0), phase=0.2, speed=SWIFT_V + 0.5, prowl=(56, 1.4))
hunter(s, 0, 46, (-13.4, 8.0, 0), phase=0.6, speed=SWIFT_V + 0.5, prowl=(50, 1.4))
s.camera([(0, (43.0, -4.5, 4.6), (5.4, 9.2, 4.2)), (96, (41.6, -4.2, 4.5), (5.4, 9.2, 4.2))], lens=24)
print('AIM hound worst gap %.2f m' % aim(hound, 'Left', (13.0, 8.0, 2.4), 34, 54))

kit.finish(shots, OUT, opt)
