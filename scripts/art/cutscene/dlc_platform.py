# 外傳第四關結尾的過場動畫：月台道別。冰下隧道裡，電車拖著平板車開走，薇的機體在平板車上；
# 林的槍騎兵留在月台邊，槍口朝下，沒有上車，舉起手。一段影片 cs_platform（6 秒；遊戲裡的名字是 dlc_cs_platform）。
#
# blender -b --factory-startup -P scripts/art/cutscene/dlc_platform.py -- <模型資料夾> <輸出資料夾> [--only=…] [--step=N] [--res=1280x720]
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
END = 143
T_GO = 30  # 電車開動的那一格

# ---------- 佈景：跟主線第四關同一條隧道。軌道在 -Y 這一側，林站在 +Y 這一側的月台邊 ----------
SET = bpy.data.collections.new('set')
scene.collection.children.link(SET)
lib.night_world(horizon=(0.01, 0.02, 0.05), zenith=(0.0, 0.01, 0.02), stars=0)
TRACK = -6.0
kit.tunnel(SET, -160, 200, radius=14.0, rib_gap=11.0, power=1000, wall_gain=0.8, floor_gain=0.6)
kit.rails(SET, -160, 200, y=TRACK)
kit.fill(SET, (0.08, -0.22, 0.97), energy=1.6, color=(0.62, 0.76, 1.0), shadow=True)
kit.fill(SET, (0.7, -0.5, 0.35), energy=0.7, color=(1.0, 0.80, 0.60))

# 電車和後面拖的平板車：整段影片是同一條加速的曲線，兩個鏡頭共用
train = bpy.data.objects.new('train', None)
SET.objects.link(train)
TRAM = 21.0
lib.prop(SET, M.set('tram_car'), size=TRAM, loc=(TRAM / 2 + 9.5, TRACK, 0.5), glow=(0.45, 1.25), glow_from='red').parent = train
CAR = float(opt.get('car', 20.0))  # 平板車多長
CAR_X = 8.5 - CAR / 2  # 車頭頂著電車的車尾
flat_car = lib.prop(SET, M.set('flatcar'), size=CAR, loc=(CAR_X, TRACK, 0.4))
flat_car.parent = train
VEY_X = CAR_X - 3.5  # 站在車尾那一頭，離月台上的林近一點；再往後會跟車尾的欄柱疊在一起，像穿過去
DECK = kit.surface(flat_car, VEY_X, TRACK)  # 檯面有多高要量：模型的高度包含兩頭的欄柱和輪子，猜的話腳會埋進車裡
print('DECK', round(DECK, 2))


def train_x(f):
    t = max(0.0, (f - T_GO) / lib.FPS)
    return 1.3 * t * t  # 慢慢加速


for f in range(0, END + 1):
    train.location = (train_x(f), 0, 0)
    train.keyframe_insert('location', frame=f)
LIN = V((2.0, 4.0, 0))
KNEEL = M.motion('motions_a', 'Kneel_on_One_Knee_and_Stand')  # 這個動作是從跪著站起來：只取開頭跪著的那幾格
# 揮手只留右手：整段動作套上去，身體會歪過去、腳會換位置，像要跌倒。舉到最高是動作的第 24 格，之後慢慢揮
WAVE = kit.only_bones(M.motion('motions_c', 'Big_Wave_Hello'), ('Spine', 'Spine01', 'Spine02', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand'))


def cast(shot):
    """薇的機體站在平板車上、回頭看；林的槍騎兵站在月台邊，電車開動之後舉起手"""
    vey = Actor(shot, M.rig('vesper'), glow=GLOW)
    vey.root.parent = train
    vey.place((VEY_X, TRACK, DECK), (-1, 0.35, 0))
    if 'kneel' not in opt:  # 站著：裁判比過兩版，站著的腳踩在檯面上看得最清楚（使用者看影片時以為舊版是陷進車裡）
        vey.play(M.idle('vesper'), start=0, speed=0.1, blend=0, offset=26, end=40)
    else:  # --kneel：跟插圖一樣單膝跪在車上（縮成一團、跟欄柱疊在一起，遠看還是像被車子切掉，所以沒用）。這個動作的膝蓋會比腳底低：量出來，抬一半（膝蓋和前腳各差一點點，都看不出來）
        vey.play(KNEEL, start=0, speed=0.02, blend=0, offset=4, end=6)
        sink = DECK - kit.lowest(vey, shot.f0)
        vey.root.location.z += sink * 0.5
        print('KNEEL sink %.2f' % sink)
    lin = Actor(shot, M.rig('lancer'), glow=GLOW).place(LIN, (1, -0.45, 0))
    lin.play(M.idle('lancer'), start=0, speed=0.02, blend=0, end=2)
    lin.play(WAVE, start=T_GO + 26 - shot.f0, speed=0.8, blend=12)
    return vey, lin


shots = []

# 1. 月台邊：林的槍騎兵站著沒有上車，電車的車窗亮著，薇的機體在平板車上回頭；電車開動
s = Shot('stay', 0, 71)
shots.append(s)
cast(s)
s.camera([(0, (-15.0, 13.0, 5.0), (0, -5.0, 5.8)), (72, (-14.0, 12.5, 5.2), (4, -5.5, 5.8))], lens=24)

# 2. 從平板車上往回看：月台邊的槍騎兵舉起手，越來越小，隧道的燈一盞一盞往後退
s = Shot('leave', 72, 143)
shots.append(s)
cast(s)
cam = s.camera([(0, (7.5, TRACK + 1.5, DECK + 3.8), (-20, 3.0, 4.2)), (72, (7.5, TRACK + 1.5, DECK + 3.8), (-20, 3.0, 4.2))], lens=22)
cam.parent = train  # 鏡頭跟著車走
look = cam.constraints[0].target
look.animation_data_clear()
look.location = LIN + V((0, -5.0, 6.0))  # 看林和薇中間偏林的地方：鏡頭一開始薇的背影就整個在畫面左邊，林在右邊

kit.finish(shots, OUT, opt)
