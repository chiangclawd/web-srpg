// 表情差分的兩個檢查，主線（faces.test.ts）和外傳（dlc-art.test.ts）共用。這個檔案不是測試，只放工具。
import sharp from 'sharp';

const rgba = (f: string) => sharp(f).ensureAlpha().raw().toBuffer({ resolveWithObject: true });

/** 表情的圖跟平常那一張一樣大、輪廓（透明度）一樣嗎。哪裡不對就回傳一句話；沒問題回傳空字串 */
export async function outlineDiff(base: string, file: string): Promise<string> {
  const [a, b] = await Promise.all([base, file].map((f) => sharp(f).ensureAlpha().extractChannel('alpha').raw().toBuffer({ resolveWithObject: true })));
  if (a.info.width !== b.info.width || a.info.height !== b.info.height) return `${file} 的大小跟原圖不一樣`;
  if (!a.data.equals(b.data)) return `${file} 的輪廓（透明度）跟原圖不一樣`;
  return '';
}

/**
 * 臉真的換了、身體沒有動嗎：臉部範圍是 faces.json 的橢圓（[x0, y0, x1, y1]，佔整張圖的比例）。
 * inFace 是橢圓裡明顯變了的像素數，outRatio 是橢圓外面明顯變了的比例（應該只剩重新壓縮的誤差）。
 */
export async function faceDiff(base: string, file: string, box: readonly number[]): Promise<{ inFace: number; outRatio: number }> {
  const [a, b] = await Promise.all([rgba(base), rgba(file)]);
  const { width: w, height: h } = a.info;
  const [x0, y0, x1, y1] = box;
  let inFace = 0;
  let outFace = 0;
  let outCount = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      if (a.data[i + 3] < 250) continue;
      const d = Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1]) + Math.abs(a.data[i + 2] - b.data[i + 2]);
      const ex = (x / w - (x0 + x1) / 2) / ((x1 - x0) / 2);
      const ey = (y / h - (y0 + y1) / 2) / ((y1 - y0) / 2);
      if (ex * ex + ey * ey <= 1) {
        if (d > 90) inFace++;
      } else {
        outCount++;
        if (d > 90) outFace++;
      }
    }
  }
  return { inFace, outRatio: outCount ? outFace / outCount : 0 };
}
