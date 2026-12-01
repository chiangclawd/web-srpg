// 圖和配樂放在哪。主線的在 assets/starfall/，外傳（DLC）自己的美術在 assets/starfall-dlc/：
// 公開的網頁版建置時會把那個資料夾拿掉（scripts/starfall-offline.mjs），所以它不佔公開版的下載量和離線清單。
// 外傳的素材一律用 dlc_ 開頭的名字，光看名字就知道去哪裡拿，共用的程式不用認得外傳有哪些圖。

export const DLC_ART = 'dlc_';

/** 圖的網址：`pt_kai` → assets/starfall/pt_kai.webp；`dlc_pt_lin` → assets/starfall-dlc/pt_lin.webp */
export function imageUrl(key: string): string {
  return key.startsWith(DLC_ART) ? `assets/starfall-dlc/${key.slice(DLC_ART.length)}.webp` : `assets/starfall/${key}.webp`;
}

/** 配樂的網址：`ch2` → assets/starfall/music/ch2.mp3；`dlc_squad` → assets/starfall-dlc/music/squad.mp3 */
export function musicUrl(name: string): string {
  return name.startsWith(DLC_ART) ? `assets/starfall-dlc/music/${name.slice(DLC_ART.length)}.mp3` : `assets/starfall/music/${name}.mp3`;
}

/**
 * 過場動畫的影片：`cs_m1_a` → assets/starfall/video/cs_m1_a.mp4；外傳的（`dlc_cs_…`）放在 assets/starfall-dlc/video/。
 * 影片本身沒有聲音，聲音是同名的另一個檔（videoSoundUrl），走遊戲自己的音量。
 */
export function videoUrl(key: string): string {
  return key.startsWith(DLC_ART) ? `assets/starfall-dlc/video/${key.slice(DLC_ART.length)}.mp4` : `assets/starfall/video/${key}.mp4`;
}

/** 過場動畫的聲音（音效和環境音，不含配樂） */
export function videoSoundUrl(key: string): string {
  return videoUrl(key).replace(/\.mp4$/, '.m4a');
}
