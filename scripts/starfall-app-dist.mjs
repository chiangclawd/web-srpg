// npm run build:starfall-app 的最後一步：把 dist-starfall-app 整理成 Capacitor App 用的網頁資料夾。
// public 底下的東西 Vite 會整個複製進來（另外兩款遊戲的素材、介紹頁、各種圖示），App 只留這個遊戲用得到的：
// 建置時列好的離線清單（starfall-sw.js 裡的 FILES）就是「整個遊戲的檔案」，照它留，其餘全部拿掉。
// - Capacitor 從 index.html 開啟 App：寫一個轉到 starfall.html 的入口。
// - service worker、安裝設定、說明頁都不放：App 的檔案本來就在手機裡；說明頁開的是公開網站上的那一份（src/starfall/native.ts）。
// keepList / prune 分開寫是為了能測（tests/starfall/app.test.ts）。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const PAGE = 'starfall.html';
export const ENTRY = 'index.html';
export const ENTRY_HTML =
  '<!DOCTYPE html><html lang="zh-TW"><head><meta charset="UTF-8"><meta http-equiv="refresh" content="0; url=starfall.html">' +
  '<style>html{background:#070d18}</style><script>location.replace("starfall.html")</script></head><body></body></html>\n';

/** 從 starfall-sw.js 讀出離線清單，加上入口頁：App 要留的檔案（相對路徑，用 / 分隔） */
export function keepList(swSource) {
  const m = /const FILES = (\[.*?\]);\n/s.exec(swSource);
  if (!m) throw new Error('starfall-sw.js has no FILES list');
  const files = JSON.parse(m[1]).map((f) => f[0]);
  if (!files.includes(PAGE)) throw new Error(`the offline list does not contain ${PAGE}`);
  return new Set([ENTRY, ...files]);
}

/** 把 dir 底下不在清單裡的檔案刪掉，空的資料夾也拿掉。回傳留下和刪掉的數量、大小 */
export function prune(dir, keep) {
  const out = { kept: 0, keptBytes: 0, removed: 0, removedBytes: 0 };
  const walk = (d) => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) {
        walk(p);
        if (!fs.readdirSync(p).length) fs.rmdirSync(p);
        continue;
      }
      const size = fs.statSync(p).size;
      if (keep.has(path.relative(dir, p).split(path.sep).join('/'))) {
        out.kept++;
        out.keptBytes += size;
      } else {
        fs.rmSync(p);
        out.removed++;
        out.removedBytes += size;
      }
    }
  };
  walk(dir);
  return out;
}

function main() {
  // fileURLToPath：Windows 上、或路徑裡有空白時，直接拿網址的 pathname 會是錯的路徑
  const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../dist-starfall-app');
  const sw = path.join(dir, 'starfall-sw.js');
  if (!fs.existsSync(path.join(dir, PAGE)) || !fs.existsSync(sw)) {
    console.error('dist-starfall-app is not built: run vite build --mode starfall-app first');
    process.exit(1);
  }
  const keep = keepList(fs.readFileSync(sw, 'utf8'));
  fs.writeFileSync(path.join(dir, ENTRY), ENTRY_HTML);
  const r = prune(dir, keep);
  const missing = [...keep].filter((f) => !fs.existsSync(path.join(dir, f)));
  if (missing.length) {
    console.error(`files on the offline list are missing from the build: ${missing.slice(0, 5).join(', ')}${missing.length > 5 ? ' …' : ''}`);
    process.exit(1);
  }
  const mb = (n) => (n / 1048576).toFixed(1);
  console.log(`dist-starfall-app ready: ${r.kept} files, ${mb(r.keptBytes)} MB (removed ${r.removed} files, ${mb(r.removedBytes)} MB the app does not use)`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
