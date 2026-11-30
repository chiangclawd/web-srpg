// 收費 DLC 的內容：主線以外的任務、機體和劇本。
//
// 公開的網頁版不帶這些：建置時設了 SF_DLC=1 才會打包進去（vite.config.ts 把它寫成 __SF_DLC__）。
// 沒帶的時候下面幾個清單都是空的，遊戲其他地方不用另外判斷：任務列表不會多出外傳的分頁，
// 用編號也找不到外傳的任務。測試和工具（不經過 Vite，沒有 __SF_DLC__）一律當作有帶。
//
// 之後接上商店的內購時，「有沒有買」的檢查加在 sideOpen 裡；現在是這一份建置有帶就能玩。
import type { MissionDef, UnitDef } from '../sim/types';
import type { Line } from '../data/story';
import { SIDE1 } from './side1';

/** 這一份建置有沒有帶 DLC */
export const DLC_BUILD: boolean = typeof __SF_DLC__ === 'undefined' ? true : __SF_DLC__;

/** 外傳在任務列表裡的章節編號：四幕，接在主線（1–3）和後日談（4）後面 */
export const SIDE_CHAPTERS: readonly number[] = [5, 6, 7, 8];

/** 這個章節編號是不是外傳的 */
export function isSideChapter(chapter: number | undefined): boolean {
  return SIDE_CHAPTERS.includes(chapter ?? 1);
}

export const SIDE_MISSIONS: readonly MissionDef[] = DLC_BUILD ? SIDE1.missions : [];
export const SIDE_UNITS: Readonly<Record<string, UnitDef>> = DLC_BUILD ? SIDE1.units : {};
export const SIDE_STORY: Readonly<Record<string, Line[]>> = DLC_BUILD ? SIDE1.story : {};
/** 外傳自己的立繪（紋理的名字，dlc_ 開頭）：開機時跟主線的立繪一起載入 */
export const SIDE_PORTRAITS: readonly string[] = DLC_BUILD ? SIDE1.portraits : [];

/** 機體定義加上外傳的那幾台（外傳的機體不能在機庫改造，所以不在 FRAMES 裡） */
export function withSideUnits(defs: Record<string, UnitDef>): Record<string, UnitDef> {
  return { ...defs, ...SIDE_UNITS };
}

/** 外傳開放了沒：這一份建置有帶，而且主線第一章打完了（外傳第一幕的事發生在主線第二關之前） */
export function sideOpen(stars: Record<string, number>): boolean {
  return SIDE_MISSIONS.length > 0 && (stars.m3 ?? 0) > 0;
}

/** 外傳的第幾關（從 0 算）開放了沒：第一關看 sideOpen，其餘要前一關拿過星 */
export function sideMissionOpen(index: number, stars: Record<string, number>): boolean {
  if (index <= 0) return sideOpen(stars);
  return index < SIDE_MISSIONS.length && (stars[SIDE_MISSIONS[index - 1].id] ?? 0) > 0;
}
