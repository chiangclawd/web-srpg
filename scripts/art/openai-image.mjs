// OpenAI 圖片生成：讀參考圖 + 提示詞 → 存原圖。金鑰從環境變數 OPENAI_API_KEY 讀（openai-key.mjs），程式裡不放金鑰。
// 用法：node scripts/art/openai-image.mjs <out.png> <prompt-file> [ref1.png ref2.png ...]
// 有參考圖走 POST /v1/images/edits（multipart，image[] 最多 16 張），沒有就走 POST /v1/images/generations。
// 環境變數：
//   OPENAI_IMAGE_MODEL  預設 gpt-image-2.6-sunburst
//   OPENAI_SIZE         預設 2048x1152（16:9；寬高都要是 16 的倍數）
//   OPENAI_QUALITY      low / medium / high / xhigh / max，預設 xhigh
//   ART_LEDGER          花費紀錄檔（每送一次記一行，含照用量算出來的美元）
//   ART_CAP_USD         紀錄檔裡累計的金額加上這一張的預估會超過這個數字，就不送（預設不設限）
// 價錢（2026-12-01 查的，每百萬 Token）：文字輸入 5、圖片輸入 8、圖片輸出 30 美元。
// 一張圖可能要算兩分鐘以上，所以不用內建的 fetch（它等五分鐘沒有回應就斷線，錢照算、圖拿不到），改用 node:https，不設逾時。
import fs from 'node:fs';
import path from 'node:path';
import https from 'node:https';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { keyHeader } from './openai-key.mjs';

export const RATE = { text: 5, image: 8, out: 30 };
/** 送出前不知道這一張要多少：用這個數字預估（2048x1152、max 品質的輸出加上十幾張參考圖，寧可高估） */
const GUESS_USD = 0.45;

export function usd(u = {}) {
  const d = u.input_tokens_details ?? {};
  const image = d.image_tokens ?? 0;
  const text = d.text_tokens ?? Math.max(0, (u.input_tokens ?? 0) - image);
  return (text * RATE.text + image * RATE.image + (u.output_tokens ?? 0) * RATE.out) / 1e6;
}

/** 紀錄檔裡到目前為止花了多少（美元） */
export function spent(ledger) {
  if (!ledger || !fs.existsSync(ledger)) return 0;
  return fs
    .readFileSync(ledger, 'utf8')
    .split('\n')
    .filter(Boolean)
    .reduce((s, l) => s + (JSON.parse(l).usd ?? 0), 0);
}

function post(pathname, headers, body) {
  return new Promise((resolve, reject) => {
    const req = https.request({ host: 'api.openai.com', path: pathname, method: 'POST', headers: { ...headers, 'content-length': body.length } }, (res) => {
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => resolve({ status: res.statusCode, id: res.headers['x-request-id'], text: Buffer.concat(chunks).toString('utf8') }));
    });
    req.on('error', reject);
    req.end(body);
  });
}

function multipart(fields, files) {
  const boundary = '----art' + crypto.randomBytes(12).toString('hex');
  const parts = [];
  for (const [k, v] of Object.entries(fields)) parts.push(Buffer.from(`--${boundary}\r\nContent-Disposition: form-data; name="${k}"\r\n\r\n${v}\r\n`));
  for (const f of files) {
    parts.push(Buffer.from(`--${boundary}\r\nContent-Disposition: form-data; name="image[]"; filename="${path.basename(f)}"\r\nContent-Type: image/png\r\n\r\n`));
    parts.push(fs.readFileSync(f));
    parts.push(Buffer.from('\r\n'));
  }
  parts.push(Buffer.from(`--${boundary}--\r\n`));
  return { type: `multipart/form-data; boundary=${boundary}`, body: Buffer.concat(parts) };
}

async function main() {
  const [out, promptFile, ...refs] = process.argv.slice(2);
  if (!out || !promptFile) {
    console.error('usage: openai-image.mjs <out.png> <prompt-file> [refs...]');
    process.exit(2);
  }
  const model = process.env.OPENAI_IMAGE_MODEL ?? 'gpt-image-2.6-sunburst';
  const size = process.env.OPENAI_SIZE ?? '2048x1152';
  const quality = process.env.OPENAI_QUALITY ?? 'xhigh';
  const ledger = process.env.ART_LEDGER;
  const cap = Number(process.env.ART_CAP_USD ?? 0);
  if (cap > 0) {
    const so = spent(ledger);
    if (so + GUESS_USD > cap) {
      console.error(`not sent: US$${so.toFixed(3)} spent so far, one more image could pass the cap of US$${cap.toFixed(2)}`);
      process.exit(3);
    }
  }
  if (refs.length > 16) {
    console.error(`too many reference images (${refs.length}); the API takes 16`);
    process.exit(2);
  }
  const prompt = fs.readFileSync(promptFile, 'utf8');
  const fields = { model, prompt, size, quality, output_format: 'png', n: 1 };
  const started = Date.now();
  let res;
  if (refs.length) {
    const m = multipart(fields, refs);
    res = await post('/v1/images/edits', { ...keyHeader(), 'content-type': m.type }, m.body);
  } else {
    res = await post('/v1/images/generations', { ...keyHeader(), 'content-type': 'application/json' }, Buffer.from(JSON.stringify(fields)));
  }
  let body;
  try {
    body = JSON.parse(res.text);
  } catch {
    body = { error: res.text.slice(0, 400) };
  }
  if (res.status !== 200) {
    console.error('HTTP', res.status, 'request', res.id, JSON.stringify(body.error ?? body).slice(0, 700));
    process.exit(1);
  }
  const data = body.data?.[0]?.b64_json;
  const u = body.usage ?? {};
  const line = {
    t: new Date().toISOString(),
    model,
    size: body.size ?? size,
    quality: body.quality ?? quality,
    out: path.basename(out),
    refs: refs.length,
    input: u.input_tokens,
    input_image: u.input_tokens_details?.image_tokens,
    input_text: u.input_tokens_details?.text_tokens,
    output: u.output_tokens,
    usd: Number(usd(u).toFixed(5)),
    seconds: Math.round((Date.now() - started) / 1000),
    request: res.id,
  };
  // 錢已經花了：先記帳，再看有沒有圖
  if (ledger) fs.appendFileSync(ledger, JSON.stringify(line) + '\n');
  console.log(JSON.stringify(line));
  if (!data) {
    console.error('no image in response', JSON.stringify(body).slice(0, 600));
    process.exit(1);
  }
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, Buffer.from(data, 'base64'));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main();
