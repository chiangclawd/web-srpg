// 《星墜殘響》App 的圖示和啟動畫面：從主視覺（title.webp）裁出凱的機體，寫進兩個原生專案。
//   node scripts/starfall-app-icons.mjs
// 跟網頁版的主畫面圖示（scripts/art/starfall-icons.mjs）同一個來源、同樣的裁法；這是先頂著用的，
// 之後另外畫一張圖示的話，換掉這裡的來源再跑一次就好。產生的圖都放進版本庫（原生專案要它們才建得起來）。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = path.join(root, 'public/assets/starfall/title.webp');
const BG = '#070d18';
// 來源是 1600×893：白色機體大約在 x 947–1220、y 413–816（跟 starfall-icons.mjs 一樣）
const CROPS = {
  /** 整張都會顯示的 */
  any: { left: 827, top: 333, size: 507 },
  /** 會被裁成圓形或圓角方形的：裁寬一點，機體留在中間八成 */
  maskable: { left: 776, top: 273, size: 613 },
};

const vignette = (size, strength) =>
  Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}"><defs><radialGradient id="g" cx="50%" cy="50%" r="72%">` +
      `<stop offset="55%" stop-color="#040a14" stop-opacity="0"/><stop offset="100%" stop-color="#040a14" stop-opacity="${strength}"/>` +
      `</radialGradient></defs><rect width="100%" height="100%" fill="url(#g)"/></svg>`,
  );

/** 裁出來的方圖（不透明） */
async function art(kind, size) {
  const c = CROPS[kind];
  const buf = await sharp(src)
    .extract({ left: c.left, top: c.top, width: c.size, height: c.size })
    .resize(size, size, { kernel: 'lanczos3' })
    .composite([{ input: vignette(size, kind === 'any' ? 0.7 : 0.4) }])
    .png()
    .toBuffer();
  // 疊完暗角之後再拿掉透明色版（同一條指令裡拿不掉）：App Store 不收帶透明的圖示
  return sharp(buf).removeAlpha().png().toBuffer();
}

async function write(file, buf, opts = { compressionLevel: 9 }) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const info = await sharp(buf).png(opts).toFile(file);
  return info.size;
}

/** 啟動畫面：整片深藍，中間放一張邊緣淡掉的機體圖。w、h 是要的大小 */
async function splash(w, h) {
  const side = Math.round(Math.min(w, h) * 0.46);
  const fade = Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${side}" height="${side}"><defs><radialGradient id="g" cx="50%" cy="50%" r="50%">` +
      `<stop offset="62%" stop-color="#fff" stop-opacity="1"/><stop offset="100%" stop-color="#fff" stop-opacity="0"/>` +
      `</radialGradient></defs><rect width="100%" height="100%" fill="url(#g)"/></svg>`,
  );
  const pic = await sharp(await art('any', side)).ensureAlpha().composite([{ input: fade, blend: 'dest-in' }]).png().toBuffer();
  return sharp({ create: { width: w, height: h, channels: 3, background: BG } })
    .composite([{ input: pic, left: Math.round((w - side) / 2), top: Math.round((h - side) / 2) }])
    .png()
    .toBuffer();
}

const rel = (f) => path.relative(root, f).split(path.sep).join('/');
let total = 0;
let count = 0;
const done = (file, size) => {
  total += size;
  count++;
  return rel(file);
};

// ── Android ──
const RES = path.join(root, 'android-starfall/app/src/main/res');
const DENSITY = { mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 };
for (const [name, k] of Object.entries(DENSITY)) {
  const dir = path.join(RES, `mipmap-${name}`);
  const s = Math.round(48 * k);
  // 舊版 Android 用的方形和圓形圖示
  done(path.join(dir, 'ic_launcher.png'), await write(path.join(dir, 'ic_launcher.png'), await art('any', s)));
  const circle = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${s}" height="${s}"><circle cx="${s / 2}" cy="${s / 2}" r="${s / 2}" fill="#fff"/></svg>`);
  const round = await sharp(await art('maskable', s)).ensureAlpha().composite([{ input: circle, blend: 'dest-in' }]).png().toBuffer();
  done(path.join(dir, 'ic_launcher_round.png'), await write(path.join(dir, 'ic_launcher_round.png'), round));
  // Android 8 以後的圖示前景（108dp；mipmap-anydpi-v26 把它縮在中間三分之二，手機再套上自己的形狀）
  const f = Math.round(108 * k);
  done(path.join(dir, 'ic_launcher_foreground.png'), await write(path.join(dir, 'ic_launcher_foreground.png'), await art('maskable', f)));
}
// 啟動畫面：範本裡有的每一張（直的、橫的、各種密度）照原本的大小重畫
for (const d of fs.readdirSync(RES).filter((n) => n.startsWith('drawable'))) {
  const file = path.join(RES, d, 'splash.png');
  if (!fs.existsSync(file)) continue;
  const m = await sharp(file).metadata();
  done(file, await write(file, await splash(m.width, m.height), { palette: true, colours: 256, effort: 10 }));
}

// ── iOS ──
const XC = path.join(root, 'ios-starfall/App/App/Assets.xcassets');
const icon = path.join(XC, 'AppIcon.appiconset/AppIcon-512@2x.png');
// App Store 的圖示要 1024×1024、不能有透明。來源只有五百多像素寬，放大兩倍會有點糊（在手機桌面上是縮小顯示，看不出來）
done(icon, await write(icon, await art('any', 1024)));
const sp = await splash(2732, 2732);
for (const f of fs.readdirSync(path.join(XC, 'Splash.imageset')).filter((n) => n.endsWith('.png'))) {
  const file = path.join(XC, 'Splash.imageset', f);
  done(file, await write(file, sp, { palette: true, colours: 256, effort: 10 }));
}

console.log(`${count} images written, ${(total / 1024).toFixed(0)} KB in total`);
