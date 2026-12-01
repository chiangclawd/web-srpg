// Meshy API 小工具：建立任務 → 輪詢到完成 → 下載結果檔。
// 金鑰：環境變數 MESHY_API_KEY（只放進 Authorization 標頭，不印出來）。沒有設的話不帶標頭：
// 雲端的工作環境由網路密鑰自動附加，那邊要加 NODE_USE_ENV_PROXY=1。
// 用法：
//   node scripts/art/meshy.mjs image <out-dir> <image.png>            圖轉 3D（A 字姿勢、含材質）
//   node scripts/art/meshy.mjs text <out-dir> <prompt.txt>            文字轉 3D：先出模型（20 點）再上材質（10 點）。場景和道具用
//   node scripts/art/meshy.mjs retex <out-dir> <文字轉 3D 預覽的任務 id> <材質的提示詞.txt>  同一個模型重新上材質（10 點）
//   node scripts/art/meshy.mjs remesh <out-dir> <image-to-3d task id>  減面（綁骨架上限 38 萬個三角面）
//   node scripts/art/meshy.mjs rig <out-dir> <task id 或 .glb 檔>      自動綁骨架（5 點）。給檔案就直接上傳；四足加 MESHY_RIG=quadruped
//   node scripts/art/meshy.mjs anim <out-dir> <rig task id> <action_id>...  套用動作庫的動作（每個 3 點，一次最多 10 個）
//   node scripts/art/meshy.mjs motion <out-dir> <rig task id> <秒數> <英文描述>  用文字描述做一段動作（10 點，MESHY_MOTION=swift 是 3 點），再套到骨架上（3 點）
//   node scripts/art/meshy.mjs fetch <out-dir> <image|text|remesh|rig|anim>  重新下載已完成任務的 GLB
//   node scripts/art/meshy.mjs balance - -                             剩餘點數（免費）
// 每個任務的回應存成 <out-dir>/<kind>.json，GLB 下載到同一個資料夾。
// 花掉的點數（Meshy 回報的 consumed_credits）一筆一行記在 MESHY_LEDGER 指的檔案，沒設就是 <out-dir>/../meshy-ledger.jsonl。
// 用 API 生成的檔案三天後會從 Meshy 那邊刪掉，骨架的任務也會過期：下載回來的檔案要自己留好。
import fs from 'node:fs';
import path from 'node:path';

const API = 'https://api.meshy.ai/openapi/v1';
const API2 = 'https://api.meshy.ai/openapi/v2';
const [kind, outDir, arg, ...rest] = process.argv.slice(2);
if (!kind || !outDir || !arg) {
  console.error('usage: meshy.mjs image|text|retex|remesh|rig|anim|motion|fetch|balance <out-dir> <input> [...]');
  process.exit(2);
}
const KEY = process.env.MESHY_API_KEY;
const LEDGER = process.env.MESHY_LEDGER ?? path.join(outDir, '..', 'meshy-ledger.jsonl');

async function call(method, url, body) {
  const headers = { 'content-type': 'application/json', ...(KEY ? { authorization: `Bearer ${KEY}` } : {}) };
  const res = await fetch(url, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const text = await res.text();
  if (!res.ok) throw new Error(`HTTP ${res.status} ${url}: ${text.slice(0, 500)}`);
  return JSON.parse(text);
}

if (kind !== 'balance') fs.mkdirSync(outDir, { recursive: true });

/** 建立任務、等它做完。what 是寫進帳本的名字 */
async function run(endpoint, body, what = endpoint, api = API) {
  const created = await call('POST', `${api}/${endpoint}`, body);
  const id = created.result;
  console.log(`${what} task ${id}`);
  const until = Date.now() + 30 * 60000;
  for (;;) {
    await new Promise((r) => setTimeout(r, 8000));
    const t = await call('GET', `${api}/${endpoint}/${id}`);
    if (process.stdout.isTTY) process.stdout.write(`\r${t.status} ${t.progress ?? ''}%   `);
    if (t.status === 'SUCCEEDED') {
      console.log(`${what} done, ${t.consumed_credits ?? '?'} credits`);
      fs.appendFileSync(LEDGER, `${JSON.stringify({ time: new Date().toISOString(), what, dir: path.basename(path.resolve(outDir)), id, credits: t.consumed_credits ?? null })}\n`);
      return t;
    }
    if (t.status === 'FAILED' || t.status === 'CANCELED') throw new Error(`${what} ${t.status}: ${JSON.stringify(t.task_error ?? t).slice(0, 400)}`);
    if (Date.now() > until) throw new Error(`${what} ${id} still ${t.status} after 30 minutes`);
  }
}

/** 把結果裡所有 .glb 網址下載下來 */
async function downloadAll(obj, prefix) {
  const urls = [];
  const walk = (o, keyPath) => {
    if (typeof o === 'string' && /^https?:\/\/.*\.glb(\?|$)/.test(o)) urls.push([keyPath, o]);
    else if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) walk(v, keyPath ? `${keyPath}.${k}` : k);
  };
  walk(obj, '');
  for (const [k, u] of urls) {
    // 結果檔放在 assets.meshy.ai；網路政策沒開放時只留 JSON，之後用 fetch 子指令補下載
    const res = await fetch(u).catch((e) => ({ ok: false, status: e.cause?.code ?? e.message }));
    if (!res.ok) {
      console.warn(`download ${k} failed: ${res.status}`);
      continue;
    }
    const f = path.join(outDir, `${prefix}_${k.replace(/[^a-z0-9]+/gi, '_')}.glb`);
    fs.writeFileSync(f, Buffer.from(await res.arrayBuffer()));
    console.log(`saved ${f}`);
  }
}

const save = (name, task) => fs.writeFileSync(path.join(outDir, `${name}.json`), JSON.stringify(task, null, 2));

// 不用 process.exit 收尾：Windows 上連線還在關的時候硬結束，node 會丟一個 libuv 的斷言錯誤
let task;
if (kind === 'balance') {
  const b = await call('GET', `${API}/balance`);
  console.log(`balance ${b.balance} (monthly ${b.monthly_credits ?? '?'}, permanent ${b.permanent_credits ?? '?'})`);
} else if (kind === 'image') {
  const b64 = fs.readFileSync(arg).toString('base64');
  task = await run('image-to-3d', {
    image_url: `data:image/png;base64,${b64}`,
    ai_model: process.env.MESHY_MODEL ?? 'latest',
    should_texture: true,
    // MESHY_REMESH=1：直接回傳減面後的模型（省掉另外一次 remesh 任務）
    ...(process.env.MESHY_REMESH ? { should_remesh: true } : {}),
    enable_pbr: false,
    // 人形用 A 字姿勢方便綁骨架；動物等非人形設 MESHY_POSE=none（照原圖姿勢）
    pose_mode: process.env.MESHY_POSE === 'none' ? '' : (process.env.MESHY_POSE ?? 'a-pose'),
    topology: 'triangle',
    target_polycount: Number(process.env.MESHY_POLY ?? 20000),
    target_formats: ['glb'],
  });
} else if (kind === 'text') {
  // 提示詞檔：第一段是形狀（給預覽），空一行之後的第二段是材質（給上材質那一步；沒有就沿用第一段）
  const [shape, texture] = fs.readFileSync(arg, 'utf8').replace(/\r\n/g, '\n').trim().split(/\n\s*\n/).map((s) => s.replace(/\s+/g, ' ').trim());
  if (shape.length > 800 || (texture ?? '').length > 800) throw new Error('prompt over 800 characters');
  const preview = await run(
    'text-to-3d',
    { mode: 'preview', prompt: shape, ai_model: process.env.MESHY_MODEL ?? 'latest', should_remesh: true, topology: 'triangle', target_polycount: Number(process.env.MESHY_POLY ?? 40000), target_formats: ['glb'] },
    'text-to-3d preview',
    API2,
  );
  save('text-preview', preview);
  task = await run('text-to-3d', { mode: 'refine', preview_task_id: preview.id, enable_pbr: false, ...(texture ? { texture_prompt: texture } : {}), target_formats: ['glb'] }, 'text-to-3d refine', API2);
} else if (kind === 'retex') {
  // 同一個模型重新上一次材質（10 點）：arg 是文字轉 3D 預覽那一步的任務 id（<資料夾>/text-preview.json 的 id，三天內有效），後面接材質的提示詞檔
  const texture = fs.readFileSync(rest[0], 'utf8').replace(/\s+/g, ' ').trim();
  if (texture.length > 800) throw new Error('prompt over 800 characters');
  task = await run('text-to-3d', { mode: 'refine', preview_task_id: arg, enable_pbr: false, texture_prompt: texture, target_formats: ['glb'] }, 'text-to-3d refine', API2);
} else if (kind === 'remesh') {
  // 圖轉 3D 的原始模型面數太多（上百萬面），綁骨架前要先減面
  task = await run('remesh', { input_task_id: arg, target_polycount: Number(process.env.MESHY_POLY ?? 20000), topology: 'triangle', target_formats: ['glb'] });
} else if (kind === 'rig') {
  const src = arg.toLowerCase().endsWith('.glb') ? { model_url: `data:application/octet-stream;base64,${fs.readFileSync(arg).toString('base64')}` } : { input_task_id: arg };
  const quad = process.env.MESHY_RIG === 'quadruped';
  task = await run('rigging', { ...src, ...(quad ? { animation_type: 'quadruped' } : { height_meters: Number(process.env.MESHY_HEIGHT ?? 1.7) }) });
} else if (kind === 'anim') {
  task = await run('animations', { rig_task_id: arg, action_ids: rest.map(Number) });
} else if (kind === 'motion') {
  const [seconds, ...words] = rest;
  const motion = await run('text-to-motion', { prompt: words.join(' '), mode: process.env.MESHY_MOTION ?? 'prime', duration: Number(seconds) }, 'text-to-motion');
  save('motion', motion);
  task = await run('animations', { rig_task_id: arg, motion_task_id: motion.id }, 'animations (motion)');
} else if (kind === 'fetch') {
  // 重新下載某個已存的任務結果：fetch <out-dir> <kind>
  await downloadAll(JSON.parse(fs.readFileSync(path.join(outDir, `${arg}.json`), 'utf8')), arg);
} else {
  throw new Error(`unknown kind ${kind}`);
}
if (task) {
  save(kind, task);
  // 圖轉 3D 和減面的模型很大（數十 MB）又用不到，只下載綁好骨架、套好動作和文字轉 3D 的檔
  if (['rig', 'anim', 'motion', 'text', 'retex'].includes(kind) || (kind === 'image' && process.env.MESHY_DOWNLOAD)) await downloadAll(task, kind);
}
