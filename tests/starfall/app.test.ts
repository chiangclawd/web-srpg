// 《星墜殘響》的 App（Capacitor 包成的 iOS / Android App）：
// - App 用的網頁資料夾只留這個遊戲的檔案（scripts/starfall-app-dist.mjs）；
// - 存檔寫入都經過 store.ts，App 版才同步得到原生儲存；哪些要同步、哪些要搬回來（native.ts）；
// - Android 返回鍵在各個畫面要做什麼（native.ts 的 backAction）；
// - 兩個 App 的設定和原生專案對得上（App ID、資料夾、CI 流程）。
// 原生外殼接起來之後的行為（存檔搬回、返回鍵、說明頁連結）在瀏覽器裡用假的外殼檢查：scripts/starfall-check.cjs 的 app 那一段。
// 真的手機上的行為這裡和那裡都測不到。
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { ENTRY, ENTRY_HTML, keepList, prune } from '../../scripts/starfall-app-dist.mjs';
import { swSource } from '../../scripts/starfall-offline.mjs';
import { PACKAGES } from '../../scripts/starfall-legal.mjs';
import { backAction, mirrored, missingKeys } from '../../src/starfall/native';
import { onStoreWrite, removeItem, setItem } from '../../src/starfall/store';
import { SAVE_KEY } from '../../src/starfall/save';
import { SUSPEND_KEY } from '../../src/starfall/suspend';

const read = (f: string): string => fs.readFileSync(f, 'utf8');

// ───────── App 用的網頁資料夾 ─────────

test('App 的網頁資料夾：照離線清單留檔案，加上入口頁', () => {
  const sw = swSource('self.x = 1;\n', 'abc', [
    ['starfall.html', 'h1', 10],
    ['assets/main-1.js', '', 20],
    ['assets/starfall/title.webp', 'h2', 30],
  ]);
  assert.deepEqual([...keepList(sw)].sort(), ['assets/main-1.js', 'assets/starfall/title.webp', 'index.html', 'starfall.html']);
  assert.throws(() => keepList('const BUILD = "x";\n'), /no FILES list/);
  assert.throws(() => keepList(swSource('', 'abc', [['assets/a.js', '', 1]])), /does not contain starfall\.html/);
  // 入口頁轉到遊戲的那一頁
  assert.equal(ENTRY, 'index.html');
  assert.match(ENTRY_HTML, /location\.replace\("starfall\.html"\)/);
});

test('App 的網頁資料夾：清單以外的檔案和空的資料夾都拿掉', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sf-app-'));
  const put = (rel: string, body = 'x'): void => {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.writeFileSync(path.join(dir, rel), body);
  };
  try {
    for (const f of ['starfall.html', 'index.html', 'assets/main-1.js', 'assets/starfall/title.webp']) put(f, '1234');
    // 別的遊戲的、網站用的、外傳的、service worker：都不該留在 App 裡
    for (const f of ['td.html', 'starfall-sw.js', 'starfall-manifest.json', 'assets/audio/bgm.mp3', 'assets/cg/a/b.webp', 'assets/starfall-dlc/cg_gate.webp', 'echo/index.html', 'legal/starfall-privacy.html']) put(f, '12345678');
    const r = prune(dir, new Set(['index.html', 'starfall.html', 'assets/main-1.js', 'assets/starfall/title.webp']));
    assert.deepEqual(r, { kept: 4, keptBytes: 16, removed: 8, removedBytes: 64 });
    const left: string[] = [];
    const walk = (d: string): void => {
      for (const e of fs.readdirSync(d, { withFileTypes: true })) {
        if (e.isDirectory()) walk(path.join(d, e.name));
        left.push(path.relative(dir, path.join(d, e.name)).split(path.sep).join('/'));
      }
    };
    walk(dir);
    assert.deepEqual(left.sort(), ['assets', 'assets/main-1.js', 'assets/starfall', 'assets/starfall/title.webp', 'index.html', 'starfall.html']);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

// ───────── 存檔同步到原生儲存 ─────────

test('存檔的寫入都經過 store.ts（App 版才同步得到原生儲存）', () => {
  // 直接寫 localStorage 的話，那一筆在 App 裡就只存在 WebView，被系統清掉就沒了
  for (const f of ['src/starfall/save.ts', 'src/starfall/suspend.ts']) {
    assert.doesNotMatch(read(f), /localStorage\.(setItem|removeItem)\(/, `${f} 直接寫了 localStorage`);
  }
  const mem = new Map<string, string>();
  (globalThis as { localStorage?: unknown }).localStorage = {
    getItem: (k: string) => mem.get(k) ?? null,
    setItem: (k: string, v: string) => void mem.set(k, v),
    removeItem: (k: string) => void mem.delete(k),
  };
  const seen: [string, string | null][] = [];
  try {
    // 還沒登記（網頁版）：就是 localStorage
    setItem('starfall_save_v1', 'a');
    assert.equal(mem.get('starfall_save_v1'), 'a');
    onStoreWrite((k, v) => seen.push([k, v]));
    setItem('starfall_save_v1', 'b');
    removeItem('starfall_battle_v1');
    assert.equal(mem.get('starfall_save_v1'), 'b');
    assert.deepEqual(seen, [
      ['starfall_save_v1', 'b'],
      ['starfall_battle_v1', null],
    ]);
  } finally {
    onStoreWrite(null);
    delete (globalThis as { localStorage?: unknown }).localStorage;
  }
});

test('哪些要同步到原生儲存、哪些要搬回來', () => {
  // 存檔、存檔欄位、打到一半的戰鬥：要；錯誤紀錄和別人的名字：不要
  for (const k of [SAVE_KEY, `${SAVE_KEY}_2`, 'starfall_slot', SUSPEND_KEY, `${SUSPEND_KEY}_3`, 'starfall_battle_at']) assert.ok(mirrored(k), k);
  for (const k of ['starfall_errors_v1', 'starfall_sw_reloaded', 'kb_save', 'CapacitorStorage.x', '']) assert.ok(!mirrored(k), k);
  // 只補 localStorage 裡沒有的：有的那幾筆比較新，不能被原生那一份蓋掉
  const local = new Set([SAVE_KEY]);
  assert.deepEqual(
    missingKeys([SAVE_KEY, `${SAVE_KEY}_2`, 'starfall_slot', 'starfall_errors_v1', 'other'], (k) => local.has(k)),
    [`${SAVE_KEY}_2`, 'starfall_slot'],
  );
  assert.deepEqual(missingKeys([], () => false), []);
});

// ───────── Android 的返回鍵 ─────────

test('返回鍵：對話中不反應，標題畫面縮到背景，其餘跟 Esc 一樣', () => {
  assert.equal(backAction(['SfTitle']), 'minimize');
  assert.equal(backAction(['SfBoot']), 'minimize');
  assert.equal(backAction([]), 'minimize');
  // 設定頁疊在標題上面：關設定頁，不是縮到背景
  assert.equal(backAction(['SfTitle', 'SfSettings']), 'back');
  assert.equal(backAction(['SfMissions']), 'back');
  assert.equal(backAction(['SfBattle', 'SfHud']), 'back');
  assert.equal(backAction(['SfBattle', 'SfHud', 'SfSettings']), 'back');
  // 劇情對話：鍵盤的 Esc 是「跳過」，返回鍵不能做同一件事
  assert.equal(backAction(['SfBattle', 'SfHud', 'SfDialogue']), 'none');
  assert.equal(backAction(['SfDialogue']), 'none');
  assert.match(read('src/starfall/scenes/DialogueScene.ts'), /keydown-ESC', \(\) => this\.skip\(\)/, '對話的 Esc 不再是跳過的話，backAction 的 none 要重新想');
});

// ───────── 進入點、設定、原生專案 ─────────

test('進入點先搬存檔再載入遊戲本體', () => {
  assert.match(read('starfall.html'), /src="\/src\/starfall\/boot\.ts"/);
  const boot = read('src/starfall/boot.ts');
  // 不能靜態 import main：import 會被提到最前面，遊戲的模組就在搬存檔之前讀過設定了
  assert.doesNotMatch(boot, /^import .*['"]\.\/main['"]/m);
  assert.ok(boot.indexOf('await initNativeSaves()') >= 0 && boot.indexOf('await initNativeSaves()') < boot.indexOf("await import('./main')"));
  // 網頁版不下載 Capacitor：native.ts 只能動態載入
  assert.doesNotMatch(read('src/starfall/native.ts'), /^import (?!type).*@capacitor/m);
  // 動態載入的套件也會被打包，授權頁要列
  const listed = PACKAGES.flatMap((p: { names: string[] }) => p.names);
  for (const p of ['@capacitor/core', '@capacitor/app', '@capacitor/preferences']) assert.ok(listed.includes(p), `${p} 沒有列在授權頁`);
});

test('兩個 App 的設定：各自的 App ID、網頁資料夾和原生專案', () => {
  const cfg = read('capacitor.config.ts');
  assert.ok(!fs.existsSync('capacitor.config.json'), 'capacitor.config.json 和 .ts 並存的話，不確定工具讀哪一個');
  assert.match(cfg, /process\.env\.CAP_APP === 'starfall' \? starfallEcho : kingdomBastion/);
  // 塔防的沒有被動到
  assert.match(cfg, /appId: 'com\.chiangclawd\.kingdombastion'[\s\S]*?webDir: 'dist-app'/);
  assert.match(read('android/app/build.gradle'), /applicationId "com\.chiangclawd\.kingdombastion"/);
  // 星墜殘響：設定檔、Android、iOS 三個地方的 App ID 要一樣（上架之後不能改）
  const id = /appId: '(com\.chiangclawd\.starfall[a-z]*)'/.exec(cfg)?.[1];
  assert.ok(id, '找不到星墜殘響的 App ID');
  assert.match(cfg, /webDir: 'dist-starfall-app'/);
  assert.match(cfg, /path: 'android-starfall'/);
  assert.match(cfg, /path: 'ios-starfall'/);
  const gradle = read('android-starfall/app/build.gradle');
  assert.ok(gradle.includes(`applicationId "${id}"`) && gradle.includes(`namespace = "${id}"`));
  assert.ok(read('android-starfall/app/src/main/res/values/strings.xml').includes(`<string name="package_name">${id}</string>`));
  assert.ok(fs.existsSync(`android-starfall/app/src/main/java/${id.split('.').join('/')}/MainActivity.java`));
  assert.equal(read('ios-starfall/App/App.xcodeproj/project.pbxproj').split(`PRODUCT_BUNDLE_IDENTIFIER = ${id};`).length - 1, 2);
  assert.match(read('.gitignore'), /^dist-starfall-app\/$/m);
});

test('原生專案的設定：鎖橫向、螢幕常亮、測試用簽章、圖示', async () => {
  const manifest = read('android-starfall/app/src/main/AndroidManifest.xml');
  assert.match(manifest, /android:screenOrientation="sensorLandscape"/);
  const act = read('android-starfall/app/src/main/java/com/chiangclawd/starfallecho/MainActivity.java');
  assert.match(act, /FLAG_KEEP_SCREEN_ON/);
  assert.match(act, /hide\(WindowInsetsCompat\.Type\.systemBars\(\)\)/);
  const gradle = read('android-starfall/app/build.gradle');
  assert.match(gradle, /System\.getenv\("APP_VERSION_CODE"\)/);
  assert.match(gradle, /storeFile file\(System\.getenv\("SF_KEYSTORE"\) \?: "sf-test\.keystore"\)/);
  assert.match(gradle, /signingConfig signingConfigs\.release/);
  assert.ok(fs.statSync('android-starfall/app/sf-test.keystore').size > 1000);
  const plist = read('ios-starfall/App/App/Info.plist');
  assert.ok(!plist.includes('UIInterfaceOrientationPortrait'), 'iOS 只給橫向');
  assert.equal(plist.split('UIInterfaceOrientationLandscapeLeft').length - 1, 2);
  assert.match(plist, /<key>UIStatusBarHidden<\/key>\s*<true\/>/);
  assert.match(read('ios-starfall/App/App/AppDelegate.swift'), /isIdleTimerDisabled = true/);
  // 圖示和啟動畫面是這個遊戲的（scripts/starfall-app-icons.mjs），不是範本的
  const sharp = (await import('sharp')).default;
  const icon = await sharp('ios-starfall/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png').metadata();
  assert.deepEqual([icon.width, icon.height, icon.hasAlpha], [1024, 1024, false]);
  const fg = await sharp('android-starfall/app/src/main/res/mipmap-xxxhdpi/ic_launcher_foreground.png').metadata();
  assert.deepEqual([fg.width, fg.height], [432, 432]);
  assert.match(read('android-starfall/app/src/main/res/values/ic_launcher_background.xml'), /#070D18/);
});

test('CI：兩個 App 各有自己的流程，星墜殘響的設了 CAP_APP', () => {
  const android = read('.github/workflows/starfall-android.yml');
  const ios = read('.github/workflows/starfall-ios.yml');
  for (const w of [android, ios]) {
    assert.match(w, /CAP_APP: starfall/);
    assert.match(w, /npm run build:starfall-app/);
  }
  assert.match(android, /working-directory: android-starfall/);
  assert.match(android, /gh release create starfall-android-test StarfallEcho\.apk/);
  assert.match(ios, /-project ios-starfall\/App\/App\.xcodeproj/);
  // 塔防的流程不設 CAP_APP（讀到的是預設的那一個），設定檔改名之後觸發條件也跟著改了
  for (const f of ['android.yml', 'ios.yml']) {
    const w = read(`.github/workflows/${f}`);
    assert.doesNotMatch(w, /CAP_APP/);
    assert.match(w, /'capacitor\.config\.ts'/);
    assert.doesNotMatch(w, /capacitor\.config\.json/);
  }
  const pkg = JSON.parse(read('package.json')) as { scripts: Record<string, string> };
  assert.equal(pkg.scripts['build:starfall-app'], 'tsc --noEmit && vite build --mode starfall-app && node scripts/starfall-app-dist.mjs');
  assert.equal(pkg.scripts['build:app'], 'tsc --noEmit && vite build --mode app && node scripts/app-dist.mjs');
});
