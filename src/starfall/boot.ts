// 進入點（starfall.html 載入的是這個檔）。
// App 版要先把原生儲存裡的存檔搬回 localStorage，才能載入遊戲本體（main.ts）：遊戲的模組一載入就會讀設定
// （語言、文字大小），讀過就記在記憶體裡。晚一步搬回來的存檔會被當成不存在，下一次存檔時還會被整個蓋掉。
// 所以這裡不能直接 import main：import 會被提到最前面先執行。網頁版 initNativeSaves 什麼都不做，馬上就往下走。
import { initNativeSaves } from './native';

await initNativeSaves();
await import('./main');
