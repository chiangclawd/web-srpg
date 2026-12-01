// 列出這把 OpenAI 金鑰看得到的圖片模型（不花錢，只是查清單）。金鑰從環境變數讀（openai-key.mjs），不會印出來。
// 用法：node scripts/art/openai-models.mjs
import { keyHeader } from './openai-key.mjs';

const res = await fetch('https://api.openai.com/v1/models', { headers: keyHeader() });
const body = await res.json();
if (!res.ok) {
  console.error('HTTP', res.status, JSON.stringify(body.error ?? body).slice(0, 400));
  process.exit(1);
}
const ids = body.data.map((m) => m.id).sort();
const image = ids.filter((id) => /image|dall/i.test(id));
console.log(`${ids.length} models visible; image models:`);
for (const id of image) console.log('  ' + id);
