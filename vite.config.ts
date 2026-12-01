import { defineConfig } from 'vite';
import { execSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { starfallOffline } from './scripts/starfall-offline.mjs';

// 把 package.json 版本 + 當前 git short SHA + build 日期注入成全域常數，
// TitleScene 右下角顯示，使用者可確認部署是否真的拿到最新 commit。
const pkg = JSON.parse(
  readFileSync(new URL('./package.json', import.meta.url), 'utf8')
) as { version: string };

let gitSha = 'dev';
try {
  gitSha = execSync('git rev-parse --short HEAD').toString().trim();
} catch {
  // 沒 git 或不在 repo 裡：保留 'dev'，讓 build 不會炸
}
const buildDate = new Date().toISOString().slice(0, 16).replace('T', ' ');

// 給 Capacitor 包成 iOS / Android App 的建置，一次只打包一款遊戲：
// npm run build:app（--mode app）是塔防，npm run build:starfall-app（--mode starfall-app）是《星墜殘響》
const APP_BUILDS: Record<string, { outDir: string; page: string } | undefined> = {
  app: { outDir: 'dist-app', page: 'td' },
  'starfall-app': { outDir: 'dist-starfall-app', page: 'starfall' },
};
const page = (name: string): string => fileURLToPath(new URL(`./${name}.html`, import.meta.url));

export default defineConfig(({ mode }) => ({
  base: './',
  // 《星墜殘響》離線遊玩：建置時列出整個遊戲的檔案，產生 starfall-sw.js
  plugins: [starfallOffline()],
  define: {
    __APP_VERSION__: JSON.stringify(pkg.version),
    __GIT_SHA__: JSON.stringify(gitSha),
    __BUILD_DATE__: JSON.stringify(buildDate),
    // 《星墜殘響》的收費 DLC：SF_DLC=1 才打包進去。公開的網頁版不帶（src/starfall/dlc/index.ts）
    __SF_DLC__: JSON.stringify(process.env.SF_DLC === '1'),
  },
  server: {
    port: 5173,
    open: true,
  },
  build: {
    target: 'es2022',
    outDir: APP_BUILDS[mode]?.outDir ?? 'dist',
    sourcemap: !APP_BUILDS[mode],
    rollupOptions: {
      // 多頁面：index.html = 戰術 SRPG、td.html = 塔防《王國防線》、starfall.html = 科幻戰棋《星墜殘響》
      input: APP_BUILDS[mode] ? { [APP_BUILDS[mode].page]: page(APP_BUILDS[mode].page) } : { main: page('index'), td: page('td'), starfall: page('starfall') },
    },
  },
}));
