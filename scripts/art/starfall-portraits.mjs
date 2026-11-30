/**
 * 外傳（DLC）的立繪：照 scripts/art/prompts/starfall-dlc/portraits.json 的清單，請 Gemini 各畫一張 3:4 的半身像。
 * 角色的外觀寫在 pt_<誰>.txt，共用的畫風在主線的 _portrait.txt；每一張附上現有的立繪當參考（畫風和制服），
 * 新角色才跟主線的九張站在一起不突兀。
 *
 * 用法：
 *   node scripts/art/starfall-portraits.mjs <原圖資料夾>                      # 只列出還缺哪些，不生成
 *   node scripts/art/starfall-portraits.mjs <原圖資料夾> --prep               # 把參考圖和整段提示詞寫出來看，不生成
 *   node scripts/art/starfall-portraits.mjs <原圖資料夾> --max=5              # 把缺的生出來，最多 5 張（要花錢）
 *   node scripts/art/starfall-portraits.mjs <原圖資料夾> lin --max=1 --redo   # 重做一張（舊的改名留著）
 *   node scripts/art/starfall-portraits.mjs <原圖資料夾> --ship               # 去背、縮成 public/assets/starfall-dlc/pt_<誰>.webp（不花錢，要有 Python）
 *
 * 沒有加 --max 就不會發出任何請求。已經有的圖不會重做，除非加 --redo。
 * 環境變數：GEMINI_API_KEY（金鑰）、GEMINI_IMAGE_MODEL（預設 gemini-3-pro-image）。花費記在 <原圖資料夾>/ledger.jsonl。
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { CANVAS, placement } from './starfall-faces.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');
const SHARED = path.join(HERE, 'prompts/starfall');
const PROMPTS = path.join(HERE, 'prompts/starfall-dlc');
const ASSETS = path.join(ROOT, 'public/assets/starfall');
const OUT = path.join(ROOT, 'public/assets/starfall-dlc');

/** 遊戲裡立繪的高度（主線的九張都是 720） */
export const SHIP_H = 720;

const read = (dir, f) => fs.readFileSync(path.join(dir, f), 'utf8').replace(/\r\n/g, '\n');

export function loadSpec() {
  return JSON.parse(read(PROMPTS, 'portraits.json'));
}

/** 整段提示詞：角色 + 每張參考圖是拿來參考什麼的 + 共用的畫風 */
export function portraitPrompt(who, spec) {
  return [
    read(PROMPTS, `pt_${who}.txt`).trimEnd(),
    '',
    'Reference images are attached, in this order. Use them for style and costume only, and draw a new character:',
    ...spec[who].refs.map((r, i) => `${i + 1}. ${r.use}.`),
    read(SHARED, '_portrait.txt').trimEnd(),
    '',
  ].join('\n');
}

/** 參考圖：現有的立繪放到 3:4 的洋紅底上（跟表情差分用的畫布一樣），順便示範構圖和底色 */
async function buildRef(img, file) {
  const src = path.join(ASSETS, `${img}.webp`);
  const meta = await sharp(src).metadata();
  const p = placement(meta.width, meta.height);
  const body = await sharp(src).resize(p.w, p.h).png().toBuffer();
  await sharp({ create: { width: CANVAS.w, height: CANVAS.h, channels: 3, background: '#ff00ff' } })
    .composite([{ input: body, left: p.left, top: p.top }])
    .png()
    .toFile(file);
}

/**
 * 去背之後再清一次洋紅（改的是傳進來的 RGBA 陣列）。key.py 只去掉跟邊框相連的底色，剩下兩種：
 * - 被圍住的底色：眼鏡鏡片後面、髮束之間，顏色被鏡片或陰影染過，key.py 不敢去掉。這裡把還是很洋紅的像素變透明；
 * - 輪廓外面一圈偏紫的邊：只在靠近透明處的幾個像素裡，把多出來的紅和藍壓到跟綠一樣，變成中性的暗色，像線稿的一部分。
 * 角色身上沒有洋紅色的東西（提示詞沒有要），所以不會誤傷；輪廓的淡青色邊光綠比紅多，不會被動到。
 */
export function cleanMagenta(data, width, height, band = 3) {
  const n = width * height;
  const spill = (i) => Math.min(data[i * 4], data[i * 4 + 2]) - data[i * 4 + 1];
  // 1. 被圍住的底色
  for (let i = 0; i < n; i++) {
    if (data[i * 4 + 3] && data[i * 4] > 150 && data[i * 4 + 2] > 150 && spill(i) > 90) data[i * 4 + 3] = 0;
  }
  // 2. 離透明處 band 個像素以內的範圍
  let near = new Uint8Array(n);
  for (let i = 0; i < n; i++) near[i] = data[i * 4 + 3] < 128 ? 1 : 0;
  for (let k = 0; k < band; k++) {
    const next = near.slice();
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const i = y * width + x;
        if (near[i]) continue;
        if ((x > 0 && near[i - 1]) || (x < width - 1 && near[i + 1]) || (y > 0 && near[i - width]) || (y < height - 1 && near[i + width])) next[i] = 1;
      }
    }
    near = next;
  }
  for (let i = 0; i < n; i++) {
    if (!near[i] || !data[i * 4 + 3]) continue;
    const s = spill(i);
    if (s <= 8) continue;
    data[i * 4] -= s;
    data[i * 4 + 2] -= s;
  }
  return data;
}

async function ship(dir, names) {
  fs.mkdirSync(OUT, { recursive: true });
  const py = process.platform === 'win32' ? ['py', '-3'] : ['python3'];
  for (const who of names) {
    const src = path.join(dir, `${who}.png`);
    if (!fs.existsSync(src)) {
      console.log(`${who}: no image yet`);
      continue;
    }
    // key.py：去掉洋紅底、裁到人物的範圍、縮到遊戲用的高度
    const keyed = path.join(dir, `${who}.keyed.png`);
    const r = spawnSync(py[0], [...py.slice(1), path.join(HERE, 'key.py'), src, keyed, String(SHIP_H)], { stdio: 'inherit' });
    if (r.status !== 0) process.exit(1);
    const raw = await sharp(keyed).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    cleanMagenta(raw.data, raw.info.width, raw.info.height);
    const info = await sharp(raw.data, { raw: { width: raw.info.width, height: raw.info.height, channels: 4 } })
      .webp({ quality: 90, alphaQuality: 100, effort: 6 })
      .toFile(path.join(OUT, `pt_${who}.webp`));
    console.log(`pt_${who}.webp: ${info.width}x${info.height}, ${(info.size / 1024).toFixed(0)} KB`);
  }
}

async function main() {
  const args = process.argv.slice(2);
  const flags = args.filter((a) => a.startsWith('--'));
  const [dir, ...only] = args.filter((a) => !a.startsWith('--'));
  if (!dir) {
    console.error('usage: starfall-portraits.mjs <raw-dir> [who ...] [--prep | --max=<n> [--redo] | --ship]');
    process.exit(2);
  }
  const spec = loadSpec();
  const unknown = only.filter((n) => !spec[n]);
  if (unknown.length) {
    console.error(`not in portraits.json: ${unknown.join(' ')}`);
    process.exit(2);
  }
  const names = Object.keys(spec).filter((n) => !only.length || only.includes(n));
  fs.mkdirSync(dir, { recursive: true });
  if (flags.includes('--ship')) return ship(dir, names);

  const max = Number(flags.find((f) => f.startsWith('--max='))?.slice(6) ?? 0);
  const redo = flags.includes('--redo');
  const prep = flags.includes('--prep');
  const jobs = names.map((who) => ({ who, out: path.join(dir, `${who}.png`) })).map((j) => ({ ...j, have: fs.existsSync(j.out) }));
  const todo = jobs.filter((j) => !j.have || redo);
  const model = process.env.GEMINI_IMAGE_MODEL ?? 'gemini-3-pro-image';
  console.log(`${todo.length} to generate with ${model} at 1K: ${todo.map((j) => j.who).join(' ') || '(none)'}`);

  // 參考圖和提示詞先寫出來（不花錢），--prep 就停在這裡
  const refPath = (img) => path.join(dir, `ref-${img}.png`);
  for (const j of prep ? jobs : todo.slice(0, max || 0)) {
    for (const r of spec[j.who].refs) if (!fs.existsSync(refPath(r.img))) await buildRef(r.img, refPath(r.img));
    fs.writeFileSync(path.join(dir, `${j.who}.txt`), portraitPrompt(j.who, spec));
  }
  if (prep) {
    console.log(`prompts and reference images written to ${dir}; nothing sent`);
    return;
  }
  if (!max) {
    if (todo.length) console.log('nothing sent: pass --max=<n> to generate');
    return;
  }

  let sent = 0;
  let failed = 0;
  for (const j of todo) {
    if (sent >= max) {
      console.log(`stopped at --max=${max}; ${todo.length - sent} left`);
      break;
    }
    if (j.have) {
      // 重做：舊的留著，方便比較
      let n = 1;
      while (fs.existsSync(path.join(dir, `${j.who}.old${n}.png`))) n++;
      fs.renameSync(j.out, path.join(dir, `${j.who}.old${n}.png`));
    }
    sent++;
    const r = spawnSync(process.execPath, [path.join(HERE, 'gemini-image.mjs'), j.out, path.join(dir, `${j.who}.txt`), ...spec[j.who].refs.map((x) => refPath(x.img))], {
      stdio: 'inherit',
      env: { ...process.env, GEMINI_IMAGE_MODEL: model, GEMINI_ASPECT: '3:4', GEMINI_SIZE: '1K', ART_LEDGER: path.join(dir, 'ledger.jsonl') },
    });
    if (r.status !== 0) {
      failed++;
      console.log(`failed: ${j.who}`);
    }
  }
  console.log(`sent ${sent}, failed ${failed}`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main();
