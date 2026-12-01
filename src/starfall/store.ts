// 存檔寫進 localStorage 的地方都走這裡。網頁版就是 localStorage；
// App 版（native.ts）會來登記一個函式，每次寫入或刪除時也同步一份到手機的原生儲存。

type Mirror = (key: string, value: string | null) => void;
let mirror: Mirror | null = null;

/** App 版開機時登記：之後每一次寫入（value 是字串）或刪除（value 是 null）都會通知 */
export function onStoreWrite(fn: Mirror | null): void {
  mirror = fn;
}

/** 寫不進去（無痕模式、空間滿了）會丟出例外，跟 localStorage.setItem 一樣，由呼叫的地方決定怎麼辦 */
export function setItem(key: string, value: string): void {
  localStorage.setItem(key, value);
  mirror?.(key, value);
}

export function removeItem(key: string): void {
  localStorage.removeItem(key);
  mirror?.(key, null);
}
