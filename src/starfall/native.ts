// App 版（Capacitor 包成的 iOS / Android App）才有的事。網頁版什麼都不做，Capacitor 的套件也不會被下載：
// 在不在 App 裡，看的是原生外殼放進頁面的 window.Capacitor；套件用到才動態載入。
//
// 1. 存檔另存一份到原生儲存。iOS 在空間不足時可能清掉 WebView 的 localStorage，存檔會整個不見：
//    每次寫入也同步一份到原生儲存，開遊戲時 localStorage 沒有的就從那裡搬回來。
// 2. Android 的返回鍵。預設會直接關掉 App（戰鬥打到一半也一樣），改成跟鍵盤的 Esc 同一件事；
//    已經在標題畫面就把 App 縮到背景。
// 3. 說明頁（隱私權、授權）開公開網站上的那一份：App 裡的頁面沒有網址列和返回鍵，開在裡面會關不掉。
import type Phaser from 'phaser';
import { onStoreWrite } from './store';

/** 公開的網頁版。App 裡要開「遊戲外面的頁面」時用這裡的網址，手機會交給瀏覽器開 */
export const PUBLIC_SITE = 'https://chiangclawd.github.io/web-srpg/';

export const isNativeApp = (): boolean => !!(globalThis as { Capacitor?: { isNativePlatform?: () => boolean } }).Capacitor?.isNativePlatform?.();

/** 這個遊戲在 localStorage 用的名字都是這個開頭（存檔、設定、打到一半的戰鬥） */
const PREFIX = 'starfall_';
/** 不用備份的：程式錯誤的紀錄（回報問題用）、頁面重新載入過沒有的記號 */
const SKIP = new Set(['starfall_errors_v1', 'starfall_sw_reloaded']);

/** 這一筆要不要同步到原生儲存 */
export const mirrored = (key: string): boolean => key.startsWith(PREFIX) && !SKIP.has(key);

/**
 * 原生儲存裡有、localStorage 裡沒有的：要搬回來的那幾筆。
 * 只補缺的，不覆蓋：localStorage 裡有的一定比較新（原生那一份是跟著它寫的）。
 */
export function missingKeys(nativeKeys: readonly string[], has: (key: string) => boolean): string[] {
  return nativeKeys.filter((k) => mirrored(k) && !has(k));
}

/**
 * 開遊戲前呼叫（要等它做完再讀存檔）。App 版：把缺的存檔從原生儲存搬回來，之後的每次寫入也同步過去。
 * 原生儲存讀不到就照常用 localStorage，不擋遊戲。
 */
export async function initNativeSaves(): Promise<void> {
  if (!isNativeApp()) return;
  try {
    const { Preferences } = await import('@capacitor/preferences');
    const { keys } = await Preferences.keys();
    for (const key of missingKeys(keys, (k) => localStorage.getItem(k) !== null)) {
      const { value } = await Preferences.get({ key });
      if (value != null) localStorage.setItem(key, value);
    }
    // localStorage 裡有、原生儲存還沒有的（裝了新版 App 之前留下的）：補一份過去
    const known = new Set(keys);
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      const value = key === null ? null : localStorage.getItem(key);
      if (key !== null && value !== null && mirrored(key) && !known.has(key)) void Preferences.set({ key, value }).catch(() => undefined);
    }
    onStoreWrite((key, value) => {
      if (!mirrored(key)) return;
      void (value === null ? Preferences.remove({ key }) : Preferences.set({ key, value })).catch(() => undefined);
    });
  } catch {
    // 原生儲存不能用：存檔只在 localStorage，跟網頁版一樣
  }
}

/**
 * 按了 Android 的返回鍵要做什麼（active：現在開著的畫面）：
 * - none：劇情對話中不反應。鍵盤的 Esc 在對話裡是「跳過」，返回鍵很容易誤觸，不該因此跳過劇情。
 * - minimize：只剩標題畫面（或還在開機），沒有上一頁了，把 App 縮到背景。
 * - back：其餘的畫面，跟按 Esc 一樣（關選單、取消瞄準、回上一頁、戰鬥中打開選單）。
 */
export function backAction(active: readonly string[]): 'none' | 'minimize' | 'back' {
  if (active.includes('SfDialogue')) return 'none';
  if (active.every((k) => k === 'SfTitle' || k === 'SfBoot')) return 'minimize';
  return 'back';
}

/** back：要「回上一頁」的時候叫它（main.ts 給的是送出一次 Esc）。連按只算一次，換畫面的淡出還沒結束時不重複觸發 */
export async function initBackButton(game: Phaser.Game, back: () => void): Promise<void> {
  if (!isNativeApp()) return;
  try {
    const { App } = await import('@capacitor/app');
    let last = 0;
    await App.addListener('backButton', () => {
      const now = Date.now();
      if (now - last < 350) return;
      last = now;
      const what = backAction(game.scene.getScenes(true).map((s) => s.scene.key));
      if (what === 'back') back();
      else if (what === 'minimize') void App.minimizeApp().catch(() => undefined);
    });
  } catch {
    // 接不到返回鍵：維持系統預設的行為
  }
}
