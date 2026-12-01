// 過場動畫（劇情裡的影片）：
// - videoAt 看最近一次標了 video 或 cg 的那一句；cgLeaves 說翻到下一句會不會把插圖收掉（影片要先交給插圖）；
// - 劇本用到的每一段都有影片和聲音兩個檔，影片的資料夾裡沒有多的；
// - 影片是 H.264、可以邊下載邊播、沒有聲音軌（手機才肯自動播），長度跟鏡頭表對得上，大小在預算內；
// - 離線清單有列進去，排在音效後面、音樂前面；
// - 設定預設是開的。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { videoSoundUrl, videoUrl } from '../../src/starfall/assets';
import { STORY, cgAt, cgLeaves, videoAt, videoKeys } from '../../src/starfall/data/story';
import type { Line } from '../../src/starfall/data/story';
import { SIDE_STORY } from '../../src/starfall/dlc';
import { save } from '../../src/starfall/save';
import { offlineList, publicFiles } from '../../scripts/starfall-offline.mjs';

const FPS = 24;
/** 一段影片最多多大；整個遊戲的影片加起來最多多大（都算進第一次的離線下載） */
const MAX_ONE = 3.5 * 1024 * 1024;
const MAX_ALL = 30 * 1024 * 1024;
const VIDEO_DIR = 'public/assets/starfall/video';

const say = (extra: Partial<Line> = {}): Line => ({ who: 'sys', zh: '。', en: '.', ...extra });
const all = { ...STORY, ...SIDE_STORY };
const used = [...new Set(Object.values(all).flatMap((lines) => videoKeys(lines)))];

interface Box {
  type: string;
  at: number;
  body: number;
  end: number;
}

/** MP4 檔裡某一段的盒子（box）：四個位元組的大小、四個字的種類，一個接一個 */
function boxes(buf: Buffer, from = 0, to = buf.length): Box[] {
  const out: Box[] = [];
  let at = from;
  while (at + 8 <= to) {
    let size = buf.readUInt32BE(at);
    let head = 8;
    if (size === 1) {
      size = Number(buf.readBigUInt64BE(at + 8));
      head = 16;
    } else if (size === 0) size = to - at;
    if (size < head) break;
    out.push({ type: buf.toString('latin1', at + 4, at + 8), at, body: at + head, end: at + size });
    at += size;
  }
  return out;
}

/** 影片檔的概要：頂層盒子的順序、幾秒、每一軌是影像還是聲音、畫面多大 */
function probe(file: string): { order: string[]; seconds: number; tracks: string[]; width: number; height: number; avc: boolean } {
  const buf = fs.readFileSync(file);
  const top = boxes(buf);
  const moov = top.find((b) => b.type === 'moov');
  assert.ok(moov, `${file} 沒有 moov`);
  const inside = boxes(buf, moov.body, moov.end);
  const mvhd = inside.find((b) => b.type === 'mvhd');
  assert.ok(mvhd, `${file} 沒有 mvhd`);
  const v1 = buf[mvhd.body] === 1;
  const scale = buf.readUInt32BE(mvhd.body + (v1 ? 20 : 12));
  const dur = v1 ? Number(buf.readBigUInt64BE(mvhd.body + 24)) : buf.readUInt32BE(mvhd.body + 16);
  const tracks: string[] = [];
  let width = 0;
  let height = 0;
  for (const trak of inside.filter((b) => b.type === 'trak')) {
    const parts = boxes(buf, trak.body, trak.end);
    const mdia = parts.find((b) => b.type === 'mdia');
    const hdlr = mdia && boxes(buf, mdia.body, mdia.end).find((b) => b.type === 'hdlr');
    const kind = hdlr ? buf.toString('latin1', hdlr.body + 8, hdlr.body + 12) : '?';
    tracks.push(kind);
    const tkhd = parts.find((b) => b.type === 'tkhd');
    if (kind === 'vide' && tkhd) {
      // 寬和高在 tkhd 的最後八個位元組，16.16 的定點數
      width = buf.readUInt32BE(tkhd.end - 8) / 65536;
      height = buf.readUInt32BE(tkhd.end - 4) / 65536;
    }
  }
  return { order: top.map((b) => b.type), seconds: dur / scale, tracks, width, height, avc: buf.includes(Buffer.from('avc1')) };
}

/** 鏡頭表（scripts/art/cutscene/*.cuts.json）裡要放進遊戲的每一段有幾秒 */
function planned(): Record<string, number> {
  const out: Record<string, number> = {};
  const dir = 'scripts/art/cutscene';
  for (const f of fs.readdirSync(dir).filter((n) => n.endsWith('.cuts.json'))) {
    const spec = JSON.parse(fs.readFileSync(`${dir}/${f}`, 'utf8')) as Record<string, { frames: [number, number]; split?: boolean }>;
    for (const [name, cut] of Object.entries(spec)) if (cut.split) out[name] = (cut.frames[1] - cut.frames[0] + 1) / FPS;
  }
  return out;
}

test('過場動畫：videoAt 看最近一次標了 video 或 cg 的那一句', () => {
  const lines = [say({ video: 'a' }), say(), say({ cg: '' }), say({ cg: 'x', video: 'b' }), say(), say({ cg: 'y' }), say({ video: 'c' }), say({ cg: '' })];
  assert.deepEqual(
    lines.map((_, i) => videoAt(lines, i)),
    ['a', 'a', '', 'b', 'b', '', 'c', ''],
  );
  // 影片底下的插圖照 cgAt 算，兩個互不干擾：影片播不了的時候，畫面就是這一張
  assert.deepEqual(
    lines.map((_, i) => cgAt(lines, i)),
    ['', '', '', 'x', 'x', 'y', 'y', ''],
  );
  assert.equal(videoAt(lines, 99), '');
  assert.equal(videoAt([], 0), '');
  assert.deepEqual(videoKeys(lines), ['a', 'b', 'c']);
});

test('過場動畫：翻到下一句會不會把底下的插圖收掉或換掉（影片還在播的話要先交給插圖）', () => {
  const lines = [say({ video: 'a' }), say({ cg: '' }), say({ cg: 'x', video: 'b' }), say(), say({ cg: 'x' }), say({ cg: 'y' }), say()];
  assert.deepEqual(
    lines.map((_, i) => cgLeaves(lines, i)),
    // 沒有插圖；沒有插圖；下一句沿用；下一句重寫同一張（只是把影片收掉）；下一句換成別張；下一句沿用；對話到此結束
    [false, false, false, false, true, false, true],
  );
  assert.equal(cgLeaves([], 0), false);
});

test('過場動畫：劇本用到的每一段都有影片和聲音，每一段只用在一個地方，資料夾裡沒有多的', () => {
  assert.ok(used.length > 0, '劇本裡沒有任何過場動畫');
  for (const key of used) {
    assert.ok(fs.existsSync(`public/${videoUrl(key)}`), `缺 ${videoUrl(key)}`);
    assert.ok(fs.existsSync(`public/${videoSoundUrl(key)}`), `缺 ${videoSoundUrl(key)}`);
    const where = Object.entries(all).filter(([, lines]) => lines.some((l) => l.video === key));
    assert.equal(where.length, 1, `${key} 用在 ${where.map(([id]) => id).join('、')}`);
  }
  const main = used.filter((k) => !k.startsWith('dlc_'));
  assert.deepEqual(fs.readdirSync(VIDEO_DIR).sort(), main.flatMap((k) => [`${k}.m4a`, `${k}.mp4`]).sort());
  // 主線的劇本不會用到外傳的影片（公開版沒有那個資料夾）
  for (const [id, lines] of Object.entries(STORY)) for (const k of videoKeys(lines)) assert.ok(!k.startsWith('dlc_'), `${id} 用了外傳的影片 ${k}`);
});

test('過場動畫：收掉的寫法對，影片不會一路蓋到對話結束', () => {
  for (const [id, lines] of Object.entries(all)) {
    if (!videoKeys(lines).length) continue;
    assert.equal(videoAt(lines, lines.length - 1), '', `${id} 的過場動畫沒有收掉，最後一格會一路留到這段對話結束`);
    lines.forEach((l, i) => {
      if (l.video === '') assert.fail(`${id} 第 ${i + 1} 句：收掉影片要寫 cg: ''，不是 video: ''`);
    });
  }
});

test('過場動畫：影片是 H.264、可以邊下載邊播、沒有聲音軌，長度跟鏡頭表對得上，大小在預算內', () => {
  const plan = planned();
  let total = 0;
  for (const key of used) {
    const file = `public/${videoUrl(key)}`;
    const size = fs.statSync(file).size;
    total += size + fs.statSync(`public/${videoSoundUrl(key)}`).size;
    assert.ok(size <= MAX_ONE, `${file} 有 ${(size / 1048576).toFixed(1)} MB，超過一段的上限`);
    const v = probe(file);
    assert.ok(v.avc, `${file} 不是 H.264`);
    assert.deepEqual(v.tracks, ['vide'], `${file} 只能有一條影像軌（有聲音軌的話，手機不會讓它自動播）`);
    assert.ok(v.order.indexOf('moov') >= 0 && v.order.indexOf('moov') < v.order.indexOf('mdat'), `${file} 的 moov 要在 mdat 前面（壓的時候加 -movflags +faststart）`);
    assert.deepEqual([v.width, v.height], [1280, 720], `${file} 的大小`);
    const name = key.replace(/^dlc_/, '');
    assert.ok(plan[name] !== undefined, `${key} 不在任何一份鏡頭表裡`);
    assert.ok(Math.abs(v.seconds - plan[name]) < 0.1, `${file} 長 ${v.seconds.toFixed(2)} 秒，鏡頭表寫 ${plan[name]} 秒`);
    // 聲音：只有一條聲音軌，跟影片一樣長
    const a = probe(`public/${videoSoundUrl(key)}`);
    assert.deepEqual(a.tracks, ['soun'], `${videoSoundUrl(key)} 只能有一條聲音軌`);
    assert.ok(Math.abs(a.seconds - v.seconds) < 0.15, `${videoSoundUrl(key)} 長 ${a.seconds.toFixed(2)} 秒，影片是 ${v.seconds.toFixed(2)} 秒`);
  }
  assert.ok(total <= MAX_ALL, `過場動畫一共 ${(total / 1048576).toFixed(1)} MB，超過上限`);
});

test('過場動畫：離線清單有列進去，排在音效後面、音樂前面', () => {
  const assets = publicFiles('public');
  const { files } = offlineList(['starfall.html', 'x', 1], [], assets);
  const urls = files.map((f: [string, string, number]) => f[0]);
  const at = (part: string): number[] => urls.map((u: string, i: number) => (u.includes(part) ? i : -1)).filter((i: number) => i >= 0);
  const video = at('/video/');
  assert.equal(video.length, used.filter((k) => !k.startsWith('dlc_')).length * 2);
  assert.ok(Math.max(...at('/sfx/')) < Math.min(...video), '過場動畫要排在音效後面');
  assert.ok(Math.max(...video) < Math.min(...at('/music/')), '過場動畫要排在音樂前面');
});

test('過場動畫：設定預設是開的', () => {
  assert.equal(save().cutscenes, true);
});
