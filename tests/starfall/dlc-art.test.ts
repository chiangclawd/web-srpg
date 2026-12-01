// 外傳（DLC）自己的美術：立繪、插圖、配樂、過場動畫。
// - 放在 public/assets/starfall-dlc/，名字一律 dlc_ 開頭；公開版的離線清單不收那個資料夾；
// - 劇本、任務、角色用到的 dlc_ 素材，檔案都在、大小對；主線不用外傳的素材；
// - 生成用的清單（scripts/art/prompts/starfall-dlc/）跟提示詞、參考圖對得上。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import sharp from 'sharp';
import { DLC_ART, imageUrl, musicUrl, videoSoundUrl, videoUrl } from '../../src/starfall/assets';
import { MISSIONS } from '../../src/starfall/data/missions';
import { CG_FOCUS, FACES, SPEAKERS, STORY, cgAt, cgKeys, closingCg, portraitKey, videoAt, videoKeys } from '../../src/starfall/data/story';
import type { Speaker } from '../../src/starfall/data/story';
import { SIDE_MISSIONS, SIDE_PORTRAITS, SIDE_STORY } from '../../src/starfall/dlc';
import { DLC_DIR, dlcFiles, publicFiles } from '../../scripts/starfall-offline.mjs';
import { SHIP, loadSpec as cgSpec } from '../../scripts/art/starfall-cg.mjs';
import { loadSpec as faceSpec } from '../../scripts/art/starfall-faces.mjs';
import { DLC_TRACKS } from '../../scripts/art/starfall-music.mjs';
import { SHIP_H, loadSpec as portraitSpec } from '../../scripts/art/starfall-portraits.mjs';
import { faceDiff, outlineDiff } from './face-checks';

const PROMPTS = 'scripts/art/prompts/starfall-dlc';
const sideLines = Object.values(SIDE_STORY).flat();
const mainLines = Object.values(STORY).flat();
const isDlc = (k: string | undefined): k is string => !!k && k.startsWith(DLC_ART);

/** 外傳用到的圖：角色的立繪（含表情）、開機載入的那幾張、劇本上標的插圖 */
const images = [
  ...new Set([
    ...Object.values(SPEAKERS).map((s) => s.portrait),
    ...SIDE_PORTRAITS,
    ...sideLines.map((l) => portraitKey(l)),
    ...cgKeys(sideLines),
  ]),
].filter(isDlc);
/** 外傳用到的曲子：任務指定的戰鬥曲、劇本上換的配樂 */
const tracks = [...new Set([...SIDE_MISSIONS.map((m) => m.music), ...sideLines.map((l) => l.music)])].filter(isDlc);

test('外傳美術：dlc_ 開頭的名字對到另一個資料夾，其餘照舊', () => {
  assert.equal(imageUrl('pt_kai'), 'assets/starfall/pt_kai.webp');
  assert.equal(imageUrl('cg_ending'), 'assets/starfall/cg_ending.webp');
  assert.equal(imageUrl('dlc_pt_lin'), `${DLC_DIR}/pt_lin.webp`);
  assert.equal(imageUrl('dlc_cg_gate'), `${DLC_DIR}/cg_gate.webp`);
  assert.equal(musicUrl('ch2'), 'assets/starfall/music/ch2.mp3');
  assert.equal(musicUrl('dlc_squad'), `${DLC_DIR}/music/squad.mp3`);
});

test('外傳美術：公開版的離線清單不收外傳的資料夾；帶 DLC 的才另外列', () => {
  assert.ok(publicFiles('public').every((f: [string, string, number]) => !f[0].startsWith(DLC_DIR)));
  const extra = dlcFiles('public');
  assert.ok(extra.every((f: [string, string, number]) => f[0].startsWith(`${DLC_DIR}/`) && f[2] === fs.statSync(`public/${f[0]}`).size));
  // 還沒有外傳美術的時候資料夾不存在：要回空的，不能丟錯
  assert.deepEqual(dlcFiles('tests'), []);
});

test('外傳美術：用到的圖和曲子檔案都在，立繪和插圖的大小跟主線的一致', async () => {
  for (const key of images) {
    const file = `public/${imageUrl(key)}`;
    assert.ok(fs.existsSync(file), `${key} 沒有檔案（${file}）`);
    const meta = await sharp(file).metadata();
    if (key.startsWith('dlc_cg_')) assert.deepEqual([meta.width, meta.height], [SHIP.w, SHIP.h], `${key} 的大小`);
    else {
      assert.equal(meta.height, SHIP_H, `${key} 的高度`);
      assert.ok(meta.hasAlpha, `${key} 要去背`);
    }
  }
  for (const name of tracks) assert.ok(fs.existsSync(`public/${musicUrl(name)}`), `${name} 沒有檔案`);
  // 開機載入的那幾張，就是有立繪的外傳角色
  const speakers = Object.values(SPEAKERS).map((s) => s.portrait).filter(isDlc);
  assert.deepEqual([...SIDE_PORTRAITS].sort(), [...new Set(speakers)].sort());
});

test('外傳美術：資料夾裡沒有用不到的檔案（多放的會白白佔 DLC 的下載量）', () => {
  // 過場動畫：外傳劇本標的每一段，影片和它的聲音各一個檔（檔案在不在、格式對不對由 cutscene.test.ts 驗）
  const clips = Object.values(SIDE_STORY).flatMap((lines) => videoKeys(lines));
  for (const k of clips) assert.ok(k.startsWith(DLC_ART), `外傳用了主線的過場動畫 ${k}`);
  const want = new Set([...images.map(imageUrl), ...tracks.map(musicUrl), ...clips.flatMap((k) => [videoUrl(k), videoSoundUrl(k)])]);
  for (const f of dlcFiles('public')) assert.ok(want.has(f[0]), `${f[0]} 沒有人用`);
});

test('外傳美術：主線不用外傳的素材', () => {
  for (const l of mainLines) assert.ok(!isDlc(l.cg) && !isDlc(l.music) && !isDlc(portraitKey(l)));
  for (const m of MISSIONS) assert.ok(!isDlc(m.music), `${m.id} 用了外傳的曲子`);
});

test('外傳美術：插圖只蓋幾句話就收掉，只有每一段的結尾可以留到最後', () => {
  for (const [id, lines] of Object.entries(SIDE_STORY)) {
    lines.forEach((l, i) => {
      // 空字串是把畫面收掉：前一句要有插圖，或是有過場動畫（沒有插圖墊底的動畫也是這樣收）
      if (l.cg === '') assert.ok(i > 0 && (cgAt(lines, i - 1) || videoAt(lines, i - 1)), `${id} 第 ${i + 1} 句收掉插圖，但那時候畫面上沒有插圖也沒有過場動畫`);
      if (l.cg) assert.ok(isDlc(l.cg), `${id} 第 ${i + 1} 句用的是主線的插圖`);
    });
    // 留到最後的只能出現在過關後的那一段
    if (closingCg(lines, -1) >= 0) assert.ok(id.endsWith('_outro'), `${id} 的插圖沒有收掉`);
  }
  // 每一張只用在一個地方；寬螢幕上要留哪一段有寫的話，那一張真的有用到
  const used = cgKeys(sideLines);
  for (const key of used) assert.equal(Object.values(SIDE_STORY).filter((lines) => lines.some((l) => l.cg === key)).length, 1, `${key} 用在不只一段`);
  for (const key of Object.keys(CG_FOCUS).filter(isDlc)) assert.ok(used.includes(key), `CG_FOCUS 的 ${key} 沒有人用`);
});

test('外傳美術：生成用的清單都有提示詞，參考圖都找得到', () => {
  const codex = JSON.parse(fs.readFileSync('public/assets/starfall/codex.json', 'utf8')).frames;
  const portraits = portraitSpec();
  for (const [who, s] of Object.entries(portraits) as [string, { refs: { img: string; use: string }[] }][]) {
    assert.ok(fs.existsSync(`${PROMPTS}/pt_${who}.txt`), `${who} 沒有角色設定`);
    assert.ok(who in SPEAKERS, `${who} 不是劇本裡的角色`);
    // 立繪的參考圖只能是主線現有的立繪
    for (const r of s.refs) assert.ok(fs.existsSync(`public/assets/starfall/${r.img}.webp`), `${who} 的參考圖 ${r.img} 不存在`);
  }
  const cgs = cgSpec(true);
  for (const [name, s] of Object.entries(cgs) as [string, { refs: { img: string; use: string }[] }][]) {
    assert.ok(fs.existsSync(`${PROMPTS}/cg_${name}.txt`), `${name} 沒有場面`);
    for (const r of s.refs) {
      if (r.img.startsWith('unit:')) assert.ok(codex[r.img.slice(5)], `${name} 的參考圖 ${r.img} 不在圖鑑裡`);
      // 外傳自己的立繪（要先生成）、主線現有的圖，或外傳已經做好的插圖（後來補的那幾張拿它來對小隊的人和機體）
      else
        assert.ok(
          r.img.replace(/^pt_/, '') in portraits || fs.existsSync(`public/assets/starfall/${r.img}.webp`) || fs.existsSync(`public/assets/starfall-dlc/${r.img}.webp`),
          `${name} 的參考圖 ${r.img} 不存在`,
        );
    }
  }
  for (const t of DLC_TRACKS) assert.ok(fs.existsSync(`${PROMPTS}/music_${t}.txt`), `${t} 沒有提示詞`);
  // 劇本用到的，就是清單上有的（還沒生成的時候劇本先不標，所以只查這個方向）
  for (const key of images.filter((k) => k.startsWith('dlc_cg_'))) assert.ok(key.slice(7) in cgs, `${key} 不在生成清單裡`);
  for (const key of images.filter((k) => /^dlc_pt_[a-z]+$/.test(k))) assert.ok(key.slice(7) in portraits, `${key} 不在生成清單裡`);
  for (const name of tracks) assert.ok(DLC_TRACKS.includes(name.slice(DLC_ART.length)), `${name} 不在生成清單裡`);
});

test('外傳美術：表情差分跟平常那張一樣大、輪廓一樣、只有臉不同，每一張都有用到', async () => {
  const spec = faceSpec(true) as Record<string, { face: number[]; faces: Record<string, string> }>;
  const mine = (Object.entries(FACES) as [Speaker, readonly string[]][]).filter(([who]) => isDlc(SPEAKERS[who].portrait));
  // 遊戲的清單和生成用的清單一致
  assert.deepEqual(Object.fromEntries(mine.map(([who, f]) => [who, [...f]])), Object.fromEntries(Object.entries(spec).map(([who, s]) => [who, Object.keys(s.faces)])));
  const used = new Set(sideLines.filter((l) => l.face).map((l) => `${l.who}:${l.face}`));
  for (const [who, faces] of mine) {
    assert.ok(fs.existsSync(`${PROMPTS}/pt_${who}.txt`), `${who} 沒有角色設定`);
    const key = SPEAKERS[who].portrait as string;
    const base = `public/${imageUrl(key)}`;
    for (const face of faces) {
      assert.ok(used.has(`${who}:${face}`), `${who}:${face} 沒有任何一句用到`);
      const file = `public/${imageUrl(`${key}_${face}`)}`;
      assert.ok(fs.existsSync(file), `缺 ${file}`);
      assert.equal(await outlineDiff(base, file), '');
      const d = await faceDiff(base, file, spec[who].face);
      assert.ok(d.inFace > 150, `${who}:${face} 的臉幾乎沒變（${d.inFace} 個像素）`);
      assert.ok(d.outRatio < 0.002, `${who}:${face} 臉以外的地方也變了（${(d.outRatio * 100).toFixed(2)}%）`);
      assert.ok(fs.statSync(file).size < 120_000, `${file} 太大`);
    }
  }
  // 標了表情的那一句，畫面上要看得到立繪：插圖蓋著的時候看不到，標了只是白載一張圖
  for (const [id, lines] of Object.entries(SIDE_STORY)) {
    lines.forEach((l, i) => {
      if (l.face && isDlc(SPEAKERS[l.who].portrait)) assert.ok(!cgAt(lines, i), `${id} 第 ${i + 1} 句標了表情，但那時候插圖蓋著`);
    });
  }
});
