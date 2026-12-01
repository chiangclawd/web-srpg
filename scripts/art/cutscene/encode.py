# 把算好的一格一格的圖壓成影片，配上音效。要有 ffmpeg。
#   py -3 scripts/art/cutscene/encode.py scripts/art/cutscene/m1_wake.cuts.json <算圖的資料夾> <輸出資料夾> [只做哪幾段...]
# cuts.json 每一段：
#   frames  [第一格, 最後一格]
#   split   true：影片和聲音分成兩個檔（<名字>.mp4 沒有聲音、<名字>.m4a 只有聲音）。遊戲用的要這樣：
#           沒有聲音的影片手機才肯自動播，聲音另外走遊戲自己的音量設定。沒寫就是合在一起的一個 mp4（給人預覽用）
#   beds    [[檔案, 音量, 幾秒開始]]        一直循環到結束的底噪（風聲、配樂）
#   cues    [[第幾秒, 檔案, 音量]]          響一次的音效
#   every   [[檔案, 音量, 從幾秒, 到幾秒, 每隔幾秒]]   固定間隔的音效（腳步）
# 聲音檔的路徑相對於 public/assets/starfall/。
# 影片是 H.264、yuv420p、24 fps，moov 放在前面（邊下載邊播）；聲音是 AAC。
import json
import os
import subprocess
import sys

FPS = 24
ASSETS = 'public/assets/starfall'
spec_path, frames_dir, out_dir = sys.argv[1:4]
only = sys.argv[4:]
spec = json.load(open(spec_path, encoding='utf-8'))
os.makedirs(out_dir, exist_ok=True)

for name, cut in spec.items():
    if only and name not in only:
        continue
    f0, f1 = cut['frames']
    dur = (f1 - f0 + 1) / FPS
    picture = ['-framerate', str(FPS), '-start_number', str(f0), '-i', os.path.join(frames_dir, '%04d.png')]
    video = ['-frames:v', str(f1 - f0 + 1), '-c:v', 'libx264', '-preset', 'slow', '-crf', str(cut.get('crf', 23)), '-pix_fmt', 'yuv420p', '-movflags', '+faststart']
    sound, parts, labels = [], [], []
    n = 0
    for file, gain, start in cut.get('beds', []):
        sound += ['-stream_loop', '-1', '-i', os.path.join(ASSETS, file)]
        parts.append('[%d:a]volume=%s,adelay=%d:all=1[a%d]' % (n, gain, round(start * 1000), n))
        labels.append('[a%d]' % n)
        n += 1
    cues = [(t, file, gain) for t, file, gain in cut.get('cues', [])]
    for file, gain, t0, t1, step in cut.get('every', []):
        t = t0
        while t < t1:
            cues.append((round(t, 3), file, gain))
            t += step
    for t, file, gain in cues:
        sound += ['-i', os.path.join(ASSETS, file)]
        parts.append('[%d:a]volume=%s,adelay=%d:all=1[a%d]' % (n, gain, round(t * 1000), n))
        labels.append('[a%d]' % n)
        n += 1
    mix = '%samix=inputs=%d:normalize=0:duration=longest,atrim=0:%.3f,afade=t=in:d=0.15,afade=t=out:st=%.3f:d=0.35,alimiter=limit=0.9[out]' % (''.join(labels), max(1, len(labels)), dur, dur - 0.35)
    base = ['ffmpeg', '-y', '-loglevel', 'error']
    out = os.path.join(out_dir, name + '.mp4')
    made = [out]
    if cut.get('split') or not labels:
        subprocess.run(base + picture + video + ['-an', out], check=True)
        if labels:
            m4a = os.path.join(out_dir, name + '.m4a')
            subprocess.run(base + sound + ['-filter_complex', ';'.join(parts + [mix]), '-map', '[out]', '-c:a', 'aac', '-b:a', '96k', '-t', '%.3f' % dur, '-movflags', '+faststart', m4a], check=True)
            made.append(m4a)
    else:
        # 合在一起：聲音的輸入排在圖片後面，濾鏡裡的編號要往後挪一個
        shifted = [p.replace('[%d:a]' % i, '[%d:a]' % (i + 1)) for i, p in enumerate(parts)]
        subprocess.run(base + picture + sound + ['-filter_complex', ';'.join(shifted + [mix]), '-map', '0:v', '-map', '[out]'] + video + ['-c:a', 'aac', '-b:a', '96k', '-t', '%.3f' % dur, out], check=True)
    print('%s  %.1f s  %s  %d cues' % (name, dur, ', '.join('%s %d KB' % (os.path.basename(p), os.path.getsize(p) // 1024) for p in made), len(cues)))
