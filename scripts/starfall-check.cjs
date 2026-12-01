// 《星墜殘響》瀏覽器檢查：
//   1. 用手機尺寸 + 觸控實際點一遍第一關（選取、移動、退回、攻擊預估與確認、警戒、結束回合、選單）
//   2. 機庫：用零件買強化和專屬改造，確認存檔、餘額和開戰時的數值
//   3. 大地圖（後日談）：小地圖點了鏡頭會移過去，「下一台」會輪流選還沒行動的機體
//   4. 被機體擋住的落點和敵人：穿過前面那台點得到，連點兩下算前面那台
//   5. 圖鑑・成就：標題進得去、方塊和分頁點得到；戰鬥裡遇到的機體會記下來，成就會跳提示、結算畫面會列出來
//   6. 挑戰模式：主線打完才有入口；從挑戰的列表出擊敵人比較強，過關拿到徽章，回到的還是挑戰的列表
//   7. 離線遊玩：第一次開把整個遊戲存進裝置；把伺服器關掉之後重新開得起來、四套地形主題的關卡和圖鑑都載得到、音樂放得出來；
//      同一個網站上的塔防不受影響；瀏覽器說可以安裝時標題畫面多一顆「安裝」（這一段自己把 dist 端出來，不用 GAME_URL）
//   8. 回報問題：設定頁左下角進得去，列得出版本和裝置的資訊、複製得了；程式出的錯會記下來，重新整理之後還在；
//      表單設定好的時候，按鈕會帶著這些資訊開表單
//   9. 表情差分：對話照劇本標的表情換立繪，用到才載入；同一個人接著說話時原地換臉
//  10. 製作名單和隱私權說明：設定頁進得去、說明頁開得到；刪除雲端資料要先確認帳號，刪完這台的存檔還在，
//      別的裝置刪掉之後這台不會再傳上去（雲端用假的）
//  11. 劇情插圖：用到才載入，只在劇本標的那幾句出現，收掉之後立繪回來；按「跳過」只在結局圖停
//  12. 過場動畫：第一關開場的兩段影片照劇本播、收掉；設定關掉或影片抓不到時退回插圖，對話照常。
//      Playwright 自帶的 Chromium 播不了 H.264（CI 就是），那裡只檢查退回插圖的那一半；用系統的 Chrome 跑才會檢查播放。
//      在自己的電腦上要走 CI 的那一半：NO_H264=1 ONLY=video
//  13. 外傳（收費 DLC）：公開的建置看不到；帶 DLC 的建置（EXPECT_DLC=1）外傳的分頁、第一關、過關後的紀錄都對
//  14. 每個任務各用自動對戰打完一次（我方也交給 AI），確認演出、敵方回合、結算都沒有程式錯誤；
//      順便確認每一關播的是那一章的戰鬥曲，有首領的關卡打起來之後換成首領曲
// 用法：先 npx vite build && npx vite preview --port 4173，再 node scripts/starfall-check.cjs [截圖資料夾]
// （Playwright 用全域安裝的版本時設 PLAYWRIGHT=/path/to/playwright；GAME_URL 可改網址；ONLY=click,hangar,big,pick,codex,challenge,offline,report,faces,privacy,cg,video,dlc,app,m10 只跑其中幾段；
//   SLOW=4 把網頁的 CPU 放慢四倍，用來重現 CI 上慢的機器。CI 把這份檢查拆成幾個平行的工作，見 .github/workflows/phone-check.yml）
const path = require('node:path');
const fs = require('node:fs');
const { chromium } = require(process.env.PLAYWRIGHT ?? 'playwright');

const OUT = process.argv[2] ?? 'starfall-check';
const URL = process.env.GAME_URL ?? 'http://localhost:4173/starfall.html';
const TIPS = ['tip_move', 'tip_flank', 'tip_cover', 'tip_overwatch', 'tip_forecast'];
const ALL_TIPS = [...TIPS, 'tip_leap', 'tip_shield', 'tip_mender', 'tip_rally', 'tip_hold', 'tip_drones', 'tip_thunderer', 'tip_projector'];
const ALL_STARS = Object.fromEntries(['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10', 'm11', 'm12'].map((m) => [m, 3]));
// 六台機體全部改滿（後日談的自動對戰用）
const MAXED = {
  kai: { plating: 3, firepower: 3, mods: ['kai_link', 'kai_burst'] },
  bruno: { plating: 3, firepower: 3, mods: ['bruno_reactive', 'bruno_longshock'] },
  vey: { plating: 3, firepower: 3, mods: ['vey_scope', 'vey_core'] },
  echo: { plating: 3, firepower: 3, mods: ['echo_nano', 'echo_relay'] },
  sparrow: { plating: 3, firepower: 3, mods: ['sparrow_thrust', 'sparrow_barrel'] },
  hale_ally: { plating: 3, firepower: 3, mods: ['hale_net', 'hale_phalanx'] },
};
// CI 把這份檢查拆成幾個平行的工作，一個工作跑一份（PART=ui）。每一段都要放進其中一份，漏掉的話這支程式一開始就會報錯；
// 多加一份的時候 .github/workflows/phone-check.yml 的 matrix 也要加（tests/starfall/ci.test.ts 會對）。
const PARTS = {
  ui: ['click', 'hangar', 'big', 'pick', 'codex', 'challenge', 'offline', 'report', 'faces', 'privacy', 'cg', 'video', 'dlc', 'app'],
  'ch1-2': ['m1', 'm2', 'm3', 'm4', 'm5', 'm6'],
  ch3: ['m7', 'm8', 'm9'],
  epilogue: ['m10', 'm11', 'm12'],
};
let failed = 0;

const ok = (cond, msg, extra) => {
  if (cond) {
    console.log(`ok   ${msg}`);
  } else {
    failed++;
    console.log(`FAIL ${msg}${extra ? ` ${JSON.stringify(extra)}` : ''}`);
  }
};

// 離線快取（service worker）平常擋掉：每一段都是全新的瀏覽器環境，不擋的話每一段都會在背景把整個遊戲下載一次，白白拖慢檢查。只有 offline 那一段打開
async function open(browser, view, save, { sw = false, url = URL, init = null } = {}) {
  const ctx = await browser.newContext({ viewport: { width: view.w, height: view.h }, deviceScaleFactor: view.dpr, isMobile: !!view.touch, hasTouch: !!view.touch, serviceWorkers: sw ? 'allow' : 'block' });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => ok(false, `程式錯誤：${e.message}`));
  // SLOW=4：把網頁的 CPU 放慢四倍，在自己的電腦上重現 CI 上比較慢的機器
  if (process.env.SLOW) await (await ctx.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: Number(process.env.SLOW) });
  await page.addInitScript((s) => localStorage.setItem('starfall_save_v1', JSON.stringify(s)), { lang: 'zh', sfx: 0, music: 0, stars: {}, tips: [], fast: true, ...save });
  // init：遊戲開機前要先放好的東西（假的雲端後端）
  if (init) await page.addInitScript(init);
  await page.goto(url);
  await page.waitForFunction(() => window.__sf && window.__sf.scene.isActive('SfTitle'), null, { timeout: 120000 });
  return { ctx, page };
}

const idle = (page, timeout = 60000) => page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode !== 'busy', null, { timeout });

/**
 * 連點兩下。兩下的時間直接寫在觸控事件裡（相隔 0.12 秒），遊戲是照事件的時間判斷連點的，
 * 所以機器再慢結果也一樣。分兩次 tap 送的話，慢的機器上兩下會隔超過 0.35 秒，被當成點了兩次。
 */
async function doubleTap(page, p) {
  const cdp = await page.context().newCDPSession(page);
  const t = Date.now() / 1000;
  const send = (type, at) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: p[0], y: p[1] }], timestamp: at });
  await send('touchStart', t);
  await send('touchEnd', t + 0.03);
  await send('touchStart', t + 0.12);
  await send('touchEnd', t + 0.15);
  await cdp.detach();
}

/** 觸控點擊與「用按鈕上的文字找按鈕」 */
function ui(page) {
  const tap = async (p) => {
    await page.touchscreen.tap(p[0], p[1]);
    await page.waitForTimeout(350);
  };
  // 介面按鈕（用上面的文字找）→ 網頁座標
  const button = (scene, label) =>
    page.evaluate(
      ([scene, label]) => {
        const g = window.__sf;
        let hit = null;
        const walk = (o) => {
          if (hit || !o.list) return;
          const match = (t) => (label.endsWith('*') ? t.startsWith(label.slice(0, -1)) : t === label);
          if (o.list.some((c) => c.type === 'Text' && match(c.text)) && o.list.some((c) => c.type === 'Rectangle')) {
            const m = o.getWorldTransformMatrix();
            hit = [m.tx, m.ty];
            return;
          }
          o.list.forEach(walk);
        };
        g.scene.getScene(scene).children.list.forEach(walk);
        if (!hit) return null;
        const c = g.canvas.getBoundingClientRect();
        const k = c.height / 720;
        return [c.left + hit[0] * k, c.top + hit[1] * k];
      },
      [scene, label],
    );
  const press = async (scene, label) => {
    const p = await button(scene, label);
    ok(!!p, `找得到「${label}」按鈕`);
    if (p) await tap(p);
  };
  return { tap, button, press };
}

/** 實際點擊：標題 → 任務列表 → 第一關的第 1 回合 */
async function clickThrough(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const { ctx, page } = await open(browser, view, {});
  const { tap, press } = ui(page);
  // 地圖格子 → 網頁座標
  const tile = (x, y, up = 0) =>
    page.evaluate(
      ([x, y, up]) => {
        const g = window.__sf;
        const s = g.scene.getScene('SfBattle');
        const cam = s.cameras.main;
        const wx = (x - y) * 48;
        const wy = (x + y) * 24 - s.battle.heightAt(x, y) * 24 - up;
        const c = g.canvas.getBoundingClientRect();
        return [c.left + (((wx - cam.midPoint.x) * cam.zoom + cam.width / 2) * c.width) / g.canvas.width, c.top + (((wy - cam.midPoint.y) * cam.zoom + cam.height / 2) * c.height) / g.canvas.height];
      },
      [x, y, up],
    );
  const state = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfBattle');
      const b = s.battle;
      const u = (id) => b.units.find((v) => v.def.id === id);
      return { mode: s.mode, sel: s.sel?.def.id ?? null, turn: b.turn, phase: b.phase, kai: [u('kai').x, u('kai').y, u('kai').acted], bruno: [u('bruno').x, u('bruno').y, u('bruno').acted, u('bruno').overwatch], aim: s.aim, pending: s.pending?.kind ?? null };
    });
  const shot = (n) => page.screenshot({ path: path.join(OUT, `click-${n}.png`) });

  await shot('01-title');
  await press('SfTitle', '開始作戰');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'));
  await page.waitForTimeout(400);
  await shot('02-missions');
  await press('SfMissions', '出擊');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 30000 });
  await page.waitForTimeout(600);
  // 點兩下對話：第一下顯示整句，第二下換下一句
  await tap([view.w / 2, view.h * 0.4]);
  await tap([view.w / 2, view.h * 0.4]);
  ok((await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').i)) === 1, '點對話會前進到下一句');
  await shot('03-dialogue');
  await press('SfDialogue', '跳過');
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 30000 });
  await page.waitForTimeout(1300);

  await tap(await tile(1, 4, 30));
  let s = await state();
  ok(s.sel === 'kai' && s.mode === 'unit', '點機體選到凱', s);
  await shot('04-select');
  await tap(await tile(4, 4));
  await idle(page);
  s = await state();
  ok(s.kai[0] === 4 && s.kai[1] === 4 && s.sel === 'kai', '點藍色格子移動過去', s);
  await press('SfHud', '退回');
  s = await state();
  ok(s.kai[0] === 1 && s.kai[1] === 4, '退回移動', s);
  await tap(await tile(4, 3));
  await idle(page);
  await press('SfHud', '攻擊');
  s = await state();
  ok(s.mode === 'target' && s.aim && s.aim.x === 6 && s.aim.y === 3, '按攻擊：只有一個目標時自動瞄準並顯示預估', s);
  await shot('05-forecast');
  await press('SfHud', '確定');
  await idle(page);
  s = await state();
  ok(s.kai[2] === true, '確定後凱已行動', s);
  await tap(await tile(1, 5, 30));
  s = await state();
  ok(s.sel === 'bruno', '選到布魯諾', s);
  await tap(await tile(3, 5));
  await idle(page);
  await press('SfHud', '警戒');
  await idle(page);
  s = await state();
  ok(s.bruno[2] === true && s.bruno[3] === true && s.sel === null, '布魯諾進入警戒', s);
  // 還有艾可沒動：結束回合要按兩次
  await press('SfHud', '結束回合');
  s = await state();
  ok(s.phase === 'player' && s.turn === 1, '第一次按結束回合只提醒', s);
  await press('SfHud', '結束回合');
  await page.waitForFunction(
    () => {
      const b = window.__sf.scene.getScene('SfBattle');
      return b.battle.turn === 2 && b.mode === 'idle';
    },
    null,
    { timeout: 90000 },
  );
  ok(true, '敵方行動完進入第 2 回合');
  await page.waitForTimeout(1200);
  await shot('06-turn2');
  // 點敵人：顯示資訊和威脅範圍
  const foe = await page.evaluate(() => {
    const e = window.__sf.scene.getScene('SfBattle').battle.units.find((u) => u.alive && u.side === 'enemy');
    return [e.x, e.y, e.def.id];
  });
  await tap(await tile(foe[0], foe[1], 14));
  s = await state();
  ok(s.sel === foe[2], '點敵人顯示資訊', s);
  await shot('07-enemy');
  await ctx.close();
}

/** 機庫：手機尺寸實際點一遍 —— 進機庫、買一級裝甲、零件扣掉、回任務列表、開戰時數值真的變了 */
async function hangarCheck(browser) {
  const view = { w: 667, h: 375, dpr: 2, touch: true };
  const { ctx, page } = await open(browser, view, { stars: { m1: 3 }, tips: TIPS });
  const { tap, press } = ui(page);
  const saved = () => page.evaluate(() => JSON.parse(localStorage.getItem('starfall_save_v1')).upgrades ?? {});
  // 第 n 顆「購買」按鈕的網頁座標（按鈕上只有價格，用名字找比較穩）
  const buy = async (n) => {
    const pos = await page.evaluate((n) => {
      const g = window.__sf;
      const b = g.scene.getScene('SfHangar').root.list.filter((o) => o.name === 'buy')[n];
      if (!b) return null;
      const m = b.getWorldTransformMatrix();
      const c = g.canvas.getBoundingClientRect();
      const k = c.height / 720;
      return [c.left + m.tx * k, c.top + m.ty * k];
    }, n);
    ok(!!pos, `找得到第 ${n + 1} 顆購買按鈕`);
    if (pos) await tap(pos);
  };
  await press('SfTitle', '開始作戰');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'));
  await page.waitForTimeout(400);
  await press('SfMissions', '機庫*');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfHangar'));
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT, 'hangar-1.png') });
  // 六台機體都看一次，還沒加入的也畫出來檢查排版：每顆按鈕都要完整留在畫面裡（手機上整個畫面會放大，最容易超出去）
  const out = await page.evaluate(() => {
    const g = window.__sf;
    const s = g.scene.getScene('SfHangar');
    const w = g.scale.width / s.cameras.main.zoom;
    const bad = [];
    const walk = (o, f) => {
      if (o.type === 'Rectangle' && o.input?.enabled) {
        const m = o.getWorldTransformMatrix();
        const hw = (o.width * m.scaleX) / 2;
        const hh = (o.height * m.scaleY) / 2;
        if (m.tx - hw < -1 || m.ty - hh < -1 || m.tx + hw > w + 1 || m.ty + hh > 721) bad.push([f, Math.round(m.tx), Math.round(m.ty), Math.round(hw * 2), Math.round(hh * 2)]);
      }
      o.list?.forEach((c) => walk(c, f));
    };
    const first = s.frame;
    for (const f of ['kai', 'bruno', 'vey', 'echo', 'sparrow', 'hale_ally']) {
      s.frame = f;
      s.draw();
      s.children.list.forEach((c) => walk(c, f));
    }
    s.frame = first;
    s.draw();
    return bad;
  });
  ok(out.length === 0, '機庫的按鈕都在畫面裡（六台機體都看過）', out);
  await buy(0);
  let up = await saved();
  ok(up.kai?.plating === 1, '買了一級複合裝甲', up);
  await page.screenshot({ path: path.join(OUT, 'hangar-2.png') });
  // 換一台機體，裝專屬改造（剩 90，剛好一個）
  const tab = await page.evaluate(() => {
    const g = window.__sf;
    const s = g.scene.getScene('SfHangar');
    const t = s.root.list.find((o) => o.type === 'Text' && o.text === '鐵砧');
    const m = t.getWorldTransformMatrix();
    const c = g.canvas.getBoundingClientRect();
    const k = c.height / 720;
    return [c.left + m.tx * k, c.top + m.ty * k];
  });
  await tap(tab);
  ok((await page.evaluate(() => window.__sf.scene.getScene('SfHangar').frame)) === 'bruno', '點列表換到鐵砧');
  await buy(2);
  up = await saved();
  ok(up.bruno?.mods?.length === 1, '裝了一個專屬改造', up);
  ok((await page.evaluate(() => window.__sf.scene.getScene('SfHangar').root.list.filter((o) => o.name === 'buy' && o.enabled).length)) === 0, '零件用完，剩下的都買不起');
  await page.screenshot({ path: path.join(OUT, 'hangar-3.png') });
  // 拆掉鐵砧的改造：90 零件全額退還，存檔裡也拿掉
  await press('SfHangar', '拆除全部*');
  up = await saved();
  const left = await page.evaluate(() => window.__sf.scene.getScene('SfHangar').root.list.filter((o) => o.name === 'buy' && o.enabled).length);
  ok(!up.bruno && left > 0, '拆除全部：改造拿掉、零件退回來又買得起了', { up, left });
  await press('SfHangar', '返回');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'));
  await page.waitForTimeout(400);
  await press('SfMissions', '機庫*');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfHangar'));
  await page.waitForTimeout(400);
  // 開戰：凱的耐久 100 → 110（改造後的數值真的帶進戰鬥）
  await page.evaluate(() => {
    const g = window.__sf;
    g.scene.stop('SfHangar');
    g.scene.start('SfBattle', { missionId: 'm1' });
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 30000 });
  const hp = await page.evaluate(() => window.__sf.scene.getScene('SfBattle').battle.units.find((u) => u.def.id === 'kai').maxHp);
  ok(hp === 110, '開戰時凱的耐久是改造後的 110', { hp });
  await ctx.close();
}

/** 大地圖：手機尺寸進第十關，點小地圖、按「下一台」 */
async function bigMapCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const { ctx, page } = await open(browser, view, { stars: ALL_STARS, tips: ALL_TIPS });
  const { tap, press } = ui(page);
  await page.evaluate(() => {
    const g = window.__sf;
    g.scene.stop('SfTitle');
    g.scene.start('SfBattle', { missionId: 'm10' });
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 30000 });
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').skip());
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 60000 });
  await page.waitForTimeout(600);
  const st = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfBattle');
      const v = s.cameras.main.worldView;
      return { big: s.big, sel: s.sel?.uid ?? null, cx: Math.round(v.centerX), cy: Math.round(v.centerY), mini: !!window.__sf.scene.getScene('SfHud').miniDyn };
    });
  let a = await st();
  ok(a.big && a.mini, '第十關是大地圖，介面上有小地圖', a);
  await page.screenshot({ path: path.join(OUT, 'big-1.png') });
  // 小地圖的網頁座標：點它的右半邊，鏡頭應該往右移
  const mini = await page.evaluate(() => {
    const g = window.__sf;
    const h = g.scene.getScene('SfHud');
    const m = h.ml.getWorldTransformMatrix();
    const c = g.canvas.getBoundingClientRect();
    const k = c.height / 720;
    return { x: c.left + m.tx * k, y: c.top + m.ty * k, w: 176 * m.scaleX * k, h: 92 * m.scaleY * k };
  });
  await tap([mini.x + mini.w * 0.8, mini.y + mini.h * 0.6]);
  let b = await st();
  ok(b.cx > a.cx + 200, '點小地圖右邊，鏡頭往右移', { before: a, after: b });
  ok((await page.evaluate(() => window.__sf.scene.getScene('SfBattle').mode)) === 'idle', '點小地圖不會被當成點地圖（沒有選到東西）');
  await tap([mini.x + mini.w * 0.25, mini.y + mini.h * 0.35]);
  // 下一台：按兩次選到兩台不同的機體，鏡頭跟過去
  await press('SfHud', '下一台*');
  a = await st();
  ok(a.sel !== null, '按「下一台」選到一台還沒行動的機體', a);
  await press('SfHud', '下一台*');
  b = await st();
  ok(b.sel !== null && b.sel !== a.sel, '再按一次換下一台', { first: a.sel, second: b.sel });
  await page.screenshot({ path: path.join(OUT, 'big-2.png') });
  // 鏡頭自動移動到一半被小地圖打斷：等鏡頭的演出要照樣往下走，不能卡住
  const freed = await page.evaluate(async () => {
    const s = window.__sf.scene.getScene('SfBattle');
    s.toIdle();
    const p = s.focus(21, 13);
    s.lookAt(100, 100);
    return Promise.race([p.then(() => 'resolved'), new Promise((r) => setTimeout(() => r('pending'), 1500))]);
  });
  ok(freed === 'resolved', '鏡頭移動被小地圖打斷後，等它的演出會繼續', { freed });
  // 實際情境：敵方回合一邊演出一邊狂點小地圖，最後要回到我方回合
  await page.evaluate(() => void window.__sf.scene.getScene('SfBattle').endTurn(true));
  for (let i = 0; i < 30; i++) {
    await page.touchscreen.tap(mini.x + mini.w * (0.2 + 0.6 * ((i * 7) % 10) / 10), mini.y + mini.h * (0.3 + 0.4 * ((i * 3) % 10) / 10));
    await page.waitForTimeout(120);
  }
  const back = await page
    .waitForFunction(
      () => {
        const s = window.__sf.scene.getScene('SfBattle');
        return s.mode === 'idle' && s.battle.phase === 'player' && s.battle.turn === 2;
      },
      null,
      { timeout: 90000 },
    )
    .then(() => true)
    .catch(() => false);
  ok(back, '敵方回合中狂點小地圖，戰鬥不會卡住（回到第 2 回合）', await st());
  await ctx.close();
}

/** 自動對戰：整關照正常流程演出一次。後日談的關卡預期玩家已經有改造，用全部改滿的存檔打 */
/**
 * 被機體擋住的格子和敵人：手機尺寸實際點。機體比格子高，會蓋住身後那一格；
 * 走得到的落點、打得到的敵人要能穿過前面那台點到，連點兩下則一律算前面那台。
 */
async function pickCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const { ctx, page } = await open(browser, view, { tips: ALL_TIPS });
  await page.evaluate(() => {
    const g = window.__sf;
    g.scene.stop('SfTitle');
    g.scene.start('SfBattle', { missionId: 'm1' });
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 30000 });
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').skip());
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 60000 });
  await page.waitForTimeout(600);
  // 把單位擺到指定的格子（沒提到的停到角落）、回合狀態歸零、取消選取
  const setup = (spec) =>
    page.evaluate((spec) => {
      const s = window.__sf.scene.getScene('SfBattle');
      const b = s.battle;
      s.toIdle();
      const used = new Set();
      let park = 0;
      for (const u of b.units) {
        if (!u.alive) continue;
        const want = spec.find((q) => q.id === u.def.id && !used.has(q));
        if (want) {
          used.add(want);
          u.x = want.x;
          u.y = want.y;
        } else {
          u.x = 11 - (park % 2);
          u.y = 9 - Math.floor(park / 2);
          park++;
        }
        Object.assign(u, { moved: false, acted: false, overwatch: false, stun: 0, hp: u.maxHp });
        const v = s.view(u.uid);
        v.place(u.x, u.y);
        v.refresh();
      }
      s.lookAt(6, 216);
    }, spec);
  // (3,6) 的正中央：站在 (4,7) 的機體胸口的位置
  const behind = () =>
    page.evaluate(() => {
      const g = window.__sf;
      const cam = g.scene.getScene('SfBattle').cameras.main;
      const c = g.canvas.getBoundingClientRect();
      return [c.left + (((-144 - cam.midPoint.x) * cam.zoom + cam.width / 2) * c.width) / g.canvas.width, c.top + (((216 - cam.midPoint.y) * cam.zoom + cam.height / 2) * c.height) / g.canvas.height];
    });
  const tap = async (p, wait) => {
    await page.touchscreen.tap(p[0], p[1]);
    await page.waitForTimeout(wait);
  };
  const select = (id) => page.evaluate((id) => window.__sf.scene.getScene('SfBattle').select(window.__sf.scene.getScene('SfBattle').battle.units.find((u) => u.def.id === id)), id);
  const state = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfBattle');
      const b = s.battle;
      const u = (id) => b.units.find((v) => v.def.id === id);
      return { mode: s.mode, sel: s.sel?.def.id ?? null, peek: s.peek ? [s.peek.x, s.peek.y] : null, aim: s.aim ? [s.aim.x, s.aim.y] : null, kai: [u('kai').x, u('kai').y], ghost: s.view(u('bruno').uid).ghost, foes: b.units.filter((v) => v.def.id === 'worker').reduce((n, v) => n + (v.alive ? v.hp : 0), 0) };
    });
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  // 走得到的落點在友軍身後
  const move = [{ id: 'kai', x: 2, y: 9 }, { id: 'bruno', x: 4, y: 7 }, { id: 'echo', x: 0, y: 9 }];
  await setup(move);
  await select('kai');
  await page.waitForTimeout(700);
  const p = await behind();
  await tap(p, 900);
  let s = await state();
  ok(same(s.peek, [3, 6]) && same(s.kai, [2, 9]) && s.sel === 'kai' && s.ghost, '點被友軍擋住的落點：先標出來，友軍變半透明，還沒移動', s);
  await page.screenshot({ path: path.join(OUT, 'pick-01-peek.png') });
  await tap(p, 300);
  await idle(page);
  s = await state();
  ok(same(s.kai, [3, 6]) && s.peek === null, '再點一次：走到那一格', s);
  await setup(move);
  await select('kai');
  await page.waitForTimeout(700);
  await doubleTap(page, p);
  await page.waitForTimeout(700);
  s = await state();
  ok(s.sel === 'bruno' && same(s.kai, [2, 9]) && s.peek === null, '在友軍身上連點兩下：改選友軍，沒有移動', s);

  // 打得到的小型敵人躲在友軍身後
  const foe = [{ id: 'kai', x: 1, y: 6 }, { id: 'bruno', x: 4, y: 7 }, { id: 'worker', x: 3, y: 6 }, { id: 'worker', x: 1, y: 4 }, { id: 'echo', x: 0, y: 9 }];
  await setup(foe);
  await select('kai');
  await page.waitForTimeout(700);
  const full = (await state()).foes;
  await doubleTap(page, p);
  await page.waitForTimeout(700);
  s = await state();
  ok(s.sel === 'bruno' && s.mode === 'unit' && s.foes === full, '敵人躲在友軍身後、在那裡連點兩下：改選友軍，沒有開火', s);
  await setup(foe);
  await select('kai');
  await page.waitForTimeout(700);
  s = await state();
  ok(s.ghost, '選了打得到它的機體：擋住敵人的友軍變半透明', s);
  await tap(p, 900);
  s = await state();
  ok(s.mode === 'target' && same(s.aim, [3, 6]) && s.sel === 'kai', '點被擋住的敵人：瞄準它', s);
  await page.screenshot({ path: path.join(OUT, 'pick-02-aim.png') });
  await tap(p, 300);
  await idle(page);
  s = await state();
  ok(s.foes < full, '再點一次：開火', s);
  await ctx.close();
}

/**
 * 圖鑑・成就：手機尺寸實際點。前半是畫面本身（標題進得去、方塊和分頁點得到、沒遇過的不露內容），
 * 後半是戰鬥：遇到的機體記進存檔、把敵人轟進裂谷當下就算成就並跳提示、過關後結算畫面列出這一場達成的。
 */
async function codexCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const { ctx, page } = await open(browser, view, { stars: { m1: 1, m2: 1 }, tips: ALL_TIPS });
  const { tap, press } = ui(page);
  const saved = () => page.evaluate(() => JSON.parse(localStorage.getItem('starfall_save_v1')));
  // 畫面上的字（不換行空白換回一般空白）；at = 某一行字的中心在網頁上的位置
  const texts = (scene) =>
    page.evaluate((scene) => {
      const out = [];
      const walk = (l) => {
        for (const o of l) {
          if (o.type === 'Text' && o.visible && o.alpha > 0.2) out.push(o.text.replace(/\u00a0/g, ' '));
          if (o.list) walk(o.list);
        }
      };
      walk(window.__sf.scene.getScene(scene).children.list);
      return out;
    }, scene);
  const at = (scene, label) =>
    page.evaluate(
      ([scene, label]) => {
        const g = window.__sf;
        let t = null;
        const walk = (l) => {
          for (const o of l) {
            if (!t && o.type === 'Text' && o.text === label) t = o;
            if (o.list) walk(o.list);
          }
        };
        walk(g.scene.getScene(scene).children.list);
        if (!t) return null;
        const m = t.getWorldTransformMatrix();
        const c = g.canvas.getBoundingClientRect();
        const k = c.height / 720;
        return [c.left + (m.tx + (0.5 - t.originX) * t.width * m.scaleX) * k, c.top + (m.ty + (0.5 - t.originY) * t.height * m.scaleY) * k];
      },
      [scene, label],
    );
  const codex = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfCodex');
      return { tab: s.tab, unit: s.unit, feat: s.feat };
    });

  await press('SfTitle', '圖鑑・成就');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfCodex'), null, { timeout: 30000 }).catch(() => undefined);
  await page.waitForTimeout(600);
  let t = await texts('SfCodex');
  // 前兩關過了：凱、布魯諾、艾可、薇、發電機、工蜂、哨兵、織網者 = 8 種
  ok(t.includes('機體圖鑑 8/27') && t.includes('成就 0/23'), '圖鑑：打完前兩關是 8/27、0/23', t.filter((x) => /\d\/\d/.test(x)));
  ok(t.filter((x) => x === '？？？').length === 19, '沒遇過的 19 格是問號', t.filter((x) => x === '？？？').length);
  let p = await at('SfCodex', '織網者');
  if (p) await tap(p);
  t = await texts('SfCodex');
  ok((await codex()).unit === 'weaver' && t.some((x) => x.startsWith('曲射：')) && t.some((x) => x.startsWith('首次出現：任務 2')), '點「織網者」：右邊是它的被動和第一次出現的任務', t.slice(-4));
  await page.screenshot({ path: path.join(OUT, 'codex-01-unit.png') });
  await press('SfCodex', '成就 0/23');
  t = await texts('SfCodex');
  ok((await codex()).tab === 'feats' && t.includes('尚未達成') && t.includes('完成第一章') && t.includes('2 / 3'), '成就分頁：沒達成的看得到條件和進度（第一章 2 / 3）', t.slice(-5));
  await page.screenshot({ path: path.join(OUT, 'codex-02-feats.png') });
  const before = JSON.stringify(await saved());
  await press('SfCodex', '返回');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfTitle'), null, { timeout: 10000 }).catch(() => undefined);
  ok(JSON.stringify(await saved()) === before, '只是看圖鑑不會改動存檔');

  // 第三關：牧者第一次出現；把哨兵擺在裂谷邊，鐵砧用震盪砲轟下去
  await page.evaluate(() => {
    const g = window.__sf;
    g.scene.stop('SfTitle');
    g.scene.start('SfBattle', { missionId: 'm3' });
  });
  const skip = async (until) => {
    for (let i = 0; i < 120; i++) {
      const done = await page.evaluate((until) => {
        const g = window.__sf;
        if (g.scene.isActive('SfDialogue')) g.scene.getScene('SfDialogue').skip();
        const b = g.scene.getScene('SfBattle');
        return until === 'result' ? !!b.hud && b.hud.modalOpen : g.scene.isActive('SfBattle') && !!b.hud && b.mode === 'idle' && !g.scene.isActive('SfDialogue');
      }, until);
      if (done) return true;
      await page.waitForTimeout(250);
    }
    return false;
  };
  ok(await skip('idle'), '第三關開場');
  await page.waitForTimeout(400);
  let sv = await saved();
  ok(sv.tips.includes('seen_shepherd') && !sv.tips.includes('seen_kai'), '進第三關：牧者記進圖鑑；過關的任務裡就有的不重複記', sv.tips.filter((x) => x.startsWith('seen_')));
  const spot = await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfBattle');
    const b = s.battle;
    const bruno = b.units.find((u) => u.def.id === 'bruno');
    const foe = b.units.find((u) => u.side === 'enemy' && u.def.id === 'sentry');
    const free = (x, y) => b.inMap(x, y) && b.terrainAt(x, y) !== 'chasm' && b.terrainAt(x, y) !== 'wall' && !b.unitAt(x, y);
    for (let y = 0; y < b.h; y++) {
      for (let x = 0; x < b.w; x++) {
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          if (!free(x, y) || !free(x - dx, y - dy) || !b.inMap(x + dx, y + dy) || b.terrainAt(x + dx, y + dy) !== 'chasm') continue;
          if (b.heightAt(x, y) !== b.heightAt(x - dx, y - dy)) continue;
          bruno.x = x - dx;
          bruno.y = y - dy;
          foe.x = x;
          foe.y = y;
          s.view(bruno.uid).place(bruno.x, bruno.y);
          s.view(foe.uid).place(foe.x, foe.y);
          return { x, y };
        }
      }
    }
    return null;
  });
  ok(!!spot, '第三關：裂谷邊找得到位置擺哨兵和鐵砧', spot);
  if (spot) {
    await page.evaluate((spot) => {
      const s = window.__sf.scene.getScene('SfBattle');
      const b = s.battle;
      void s.play(b.useSkill(b.units.find((u) => u.def.id === 'bruno'), 'shock', spot));
    }, spot);
    await page.waitForTimeout(200);
    sv = await saved();
    ok(sv.tips.includes('ach_fall'), '震盪砲把哨兵轟進裂谷：當下就記進存檔', sv.tips.filter((x) => x.startsWith('ach_')));
    await idle(page);
    await page.waitForTimeout(900);
    t = await texts('SfHud');
    ok(t.includes('成就達成') && t.includes('下去吧'), '演出播完，畫面上方跳出「成就達成　下去吧」', t.slice(-5));
    await page.screenshot({ path: path.join(OUT, 'codex-03-award.png') });
  }
  // 牧者剩 1 點耐久，凱補一槍：過關，第一章完成
  const shot = await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfBattle');
    const b = s.battle;
    const boss = b.byTag('boss');
    const kai = b.units.find((u) => u.def.id === 'kai');
    boss.hp = 1;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [2, 0], [-2, 0], [0, 2], [0, -2]]) {
      const x = boss.x + dx;
      const y = boss.y + dy;
      if (!b.inMap(x, y) || !b.canStop(kai, x, y) || !b.canHit(kai, { x, y }, boss.x, boss.y)) continue;
      kai.x = x;
      kai.y = y;
      s.view(kai.uid).place(x, y);
      s.mode = 'idle';
      void s.play(b.attack(kai, boss));
      return b.result;
    }
    return null;
  });
  ok(shot === 'win', '第三關：擊破牧者', shot);
  ok(await skip('result'), '結算畫面出來了');
  await page.waitForTimeout(1200);
  t = await texts('SfHud');
  const line = t.find((x) => x.startsWith('成就達成') && x.length > 5) ?? '';
  ok(line.includes('冰原上的訊號') && line.includes('下去吧'), '結算畫面列出這一場達成的成就（第一章完成、下去吧）', line);
  sv = await saved();
  ok(sv.stars.m3 > 0 && !sv.tips.includes('ach_ch1'), '章節的成就從星數算，不另外寫進存檔', sv.tips.filter((x) => x.startsWith('ach_')));
  await page.screenshot({ path: path.join(OUT, 'codex-04-result.png') });
  await ctx.close();
}

/**
 * 挑戰模式：手機尺寸實際點。主線沒打完看不到入口；打完之後任務列表多一顆「挑戰」，
 * 按下去換成挑戰的列表，從那裡出擊的戰鬥敵人比較強，過關拿到徽章和成就，回到的還是挑戰的列表。
 */
async function challengeCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const main = Object.fromEntries(['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9'].map((m) => [m, 2]));
  const texts = (page, scene) =>
    page.evaluate((scene) => {
      const out = [];
      const walk = (l) => {
        for (const o of l) {
          if (o.type === 'Text' && o.visible && o.alpha > 0.2) out.push(o.text.replace(/\u00a0/g, ' '));
          if (o.list) walk(o.list);
        }
      };
      walk(window.__sf.scene.getScene(scene).children.list);
      return out;
    }, scene);

  // 還差最後一關：沒有入口
  {
    const { ctx, page } = await open(browser, view, { stars: { ...main, m9: 0 }, tips: ALL_TIPS });
    const { press, button } = ui(page);
    await press('SfTitle', '開始作戰');
    await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'), null, { timeout: 30000 }).catch(() => undefined);
    await page.waitForTimeout(500);
    ok(!(await button('SfMissions', '挑戰')), '主線還沒打完：任務列表沒有「挑戰」');
    await ctx.close();
  }

  const { ctx, page } = await open(browser, view, { stars: main, tips: ALL_TIPS });
  const { tap, press, button } = ui(page);
  const saved = () => page.evaluate(() => JSON.parse(localStorage.getItem('starfall_save_v1')));
  await press('SfTitle', '開始作戰');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'), null, { timeout: 30000 }).catch(() => undefined);
  await page.waitForTimeout(500);
  await press('SfMissions', '第 1 章');
  let t = await texts(page, 'SfMissions');
  ok(t.filter((x) => x === '出擊').length === 3 && !t.some((x) => x.includes('挑戰模式')), '主線打完：從標題進來是平常的列表', t);
  await press('SfMissions', '挑戰');
  t = await texts(page, 'SfMissions');
  ok(t.some((x) => x.includes('挑戰模式')) && t.filter((x) => x === '挑戰出擊').length === 3 && t.some((x) => x.includes('+30%') && x.includes('+20%')), '按「挑戰」：三張卡都是「挑戰出擊」，寫著敵方加強多少', t);
  await page.screenshot({ path: path.join(OUT, 'challenge-01-list.png') });

  // 第三張卡（第三關）的「挑戰出擊」
  const third = await page.evaluate(() => {
    const g = window.__sf;
    const hits = [];
    const walk = (o) => {
      if (!o.list) return;
      if (o.list.some((c) => c.type === 'Text' && c.text === '挑戰出擊') && o.list.some((c) => c.type === 'Rectangle')) {
        const m = o.getWorldTransformMatrix();
        hits.push([m.tx, m.ty]);
      }
      o.list.forEach(walk);
    };
    g.scene.getScene('SfMissions').children.list.forEach(walk);
    hits.sort((a, b) => a[0] - b[0]);
    const c = g.canvas.getBoundingClientRect();
    const k = c.height / 720;
    return hits[2] ? [c.left + hits[2][0] * k, c.top + hits[2][1] * k] : null;
  });
  ok(!!third, '找得到第三關的「挑戰出擊」');
  if (third) await tap(third);
  await page.waitForFunction(() => window.__sf.scene.isActive('SfBattle') && !!window.__sf.scene.getScene('SfBattle').hud, null, { timeout: 60000 }).catch(() => undefined);
  await page.waitForTimeout(500);
  ok(!(await page.evaluate(() => window.__sf.scene.isActive('SfDialogue'))), '挑戰模式不再播開場劇情');
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 60000 }).catch(() => undefined);
  const st = await page.evaluate(() => {
    const b = window.__sf.scene.getScene('SfBattle').battle;
    return { mission: b.mission.id, hard: b.hard, foes: b.units.filter((u) => u.side === 'enemy').map((u) => [u.def.id, u.maxHp, u.def.hp, u.power]), kai: b.units.find((u) => u.def.id === 'kai').maxHp };
  });
  ok(st.mission === 'm3' && st.hard, '進到第三關，是挑戰模式', st);
  ok(st.foes.length > 0 && st.foes.every(([, hp, base, power]) => hp === Math.round(base * 1.3) && power === 1.2) && st.kai === 100, '敵方耐久 ×1.3、傷害 ×1.2，我方不變', st);
  t = await texts(page, 'SfHud');
  ok(t.some((x) => x.includes('挑戰模式')), '左上角標著「挑戰模式」', t.slice(0, 6));
  await page.screenshot({ path: path.join(OUT, 'challenge-02-battle.png') });

  // 牧者剩 1 點耐久，凱補一槍：過關
  const shot = await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfBattle');
    const b = s.battle;
    const boss = b.byTag('boss');
    const kai = b.units.find((u) => u.def.id === 'kai');
    boss.hp = 1;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1], [2, 0], [-2, 0], [0, 2], [0, -2]]) {
      const x = boss.x + dx;
      const y = boss.y + dy;
      if (!b.inMap(x, y) || !b.canStop(kai, x, y) || !b.canHit(kai, { x, y }, boss.x, boss.y)) continue;
      kai.x = x;
      kai.y = y;
      s.view(kai.uid).place(x, y);
      s.mode = 'idle';
      void s.play(b.attack(kai, boss));
      return b.result;
    }
    return null;
  });
  ok(shot === 'win', '第三關的挑戰：擊破牧者', shot);
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').hud.modalOpen, null, { timeout: 60000 }).catch(() => undefined);
  await page.waitForTimeout(1800);
  t = await texts(page, 'SfHud');
  const line = t.find((x) => x.startsWith('成就達成') && x.length > 5) ?? '';
  ok(t.includes('挑戰完成') && line.includes('硬碰硬'), '結算畫面：挑戰完成，成就列出「硬碰硬」', t);
  const sv = await saved();
  ok(sv.tips.includes('chal_m3') && !sv.tips.some((x) => x.startsWith('ach_chal')), '存檔記下這一關的徽章；挑戰的成就不另外寫記號', sv.tips.filter((x) => x.startsWith('chal_') || x.startsWith('ach_')));
  await page.screenshot({ path: path.join(OUT, 'challenge-03-result.png') });

  await press('SfHud', '回任務列表');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'), null, { timeout: 30000 }).catch(() => undefined);
  await page.waitForTimeout(500);
  t = await texts(page, 'SfMissions');
  ok(t.some((x) => x.includes('挑戰模式')) && t.filter((x) => x === '挑戰完成').length === 1, '回到的是挑戰的列表，第三關顯示完成', t);
  await page.screenshot({ path: path.join(OUT, 'challenge-04-back.png') });
  await press('SfMissions', '挑戰');
  t = await texts(page, 'SfMissions');
  ok(t.filter((x) => x === '出擊').length === 3 && !t.some((x) => x.includes('挑戰模式')), '再按一次「挑戰」：回到平常的列表', t);
  await ctx.close();
}

/**
 * 把建置好的資料夾用一個臨時的伺服器端出來。把它關掉就是真的斷網：
 * 瀏覽器的離線模擬只管頁面發的請求，service worker 自己發的請求不一定管得到，那樣測不出快取有沒有漏。
 */
function serveDist(dir) {
  const http = require('node:http');
  const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8' };
  const root = path.resolve(dir);
  const server = http.createServer((req, res) => {
    const file = path.resolve(root, decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, ''));
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      res.writeHead(404);
      res.end('not found');
      return;
    }
    res.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-cache' });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => {
      const base = 'http://127.0.0.1:' + server.address().port + '/';
      const stop = () =>
        new Promise((done) => {
          server.closeAllConnections();
          server.close(done);
        });
      resolve({ base, stop });
    });
  });
}

/** 離線遊玩：第一次開把整個遊戲存進裝置，伺服器關掉之後照樣開得起來、玩得下去 */
async function offlineCheck(browser) {
  if (!fs.existsSync('dist/starfall-sw.js')) {
    ok(false, 'dist 裡沒有 starfall-sw.js（先 npx vite build，而且要在專案的根目錄執行）');
    return;
  }
  const site = await serveDist('dist');
  const { ctx, page } = await open(browser, { w: 844, h: 390, dpr: 2, touch: true }, { stars: ALL_STARS, tips: ALL_TIPS, upgrades: MAXED }, { sw: true, url: site.base + 'starfall.html' });
  const { button, tap } = ui(page);
  const titleSays = (word) => page.waitForFunction((word) => window.__sf.scene.isActive('SfTitle') && window.__sf.scene.getScene('SfTitle').children.list.some((o) => o.type === 'Text' && o.text.includes(word)), word, { timeout: 15000 }).then(() => true, () => false);

  // 1. 第一次開：背景把清單上的檔案全部存進裝置，存完才接手這個頁面
  await page.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 180000 });
  const stored = await page.evaluate(async () => {
    const names = (await caches.keys()).filter((k) => k.startsWith('starfall-'));
    const cache = await caches.open(names[0]);
    const meta = await (await cache.match(new URL('__files__.json', location.href).href)).json();
    const have = new Set((await cache.keys()).map((r) => r.url));
    const listed = Object.keys(meta);
    return { caches: names.length, listed: listed.length, missing: listed.filter((u) => !have.has(new URL(u, location.href).href)) };
  });
  ok(stored.caches === 1 && stored.listed > 90 && stored.missing.length === 0, '第一次開：整個遊戲存進了裝置（' + stored.listed + ' 個檔案）', stored);
  ok(await titleSays('可離線遊玩'), '存完之後標題畫面右下角寫著「可離線遊玩」');
  await page.screenshot({ path: path.join(OUT, 'offline-ready.png') });

  // 2. 範圍只有這個遊戲：同一個網站上的塔防頁面不歸它管
  const other = await ctx.newPage();
  await other.goto(site.base + 'td.html', { waitUntil: 'domcontentloaded' });
  const boss = await other.evaluate(() => (navigator.serviceWorker.controller ? navigator.serviceWorker.controller.scriptURL : null));
  ok(!boss || !boss.includes('starfall-sw'), '塔防的頁面不受這個快取控制', boss);
  await other.close();

  // 3. 瀏覽器說可以安裝（自動化的瀏覽器不會真的發這個事件，這裡自己發一個）：標題多一顆「安裝」，按了就叫出瀏覽器的安裝視窗
  await page.evaluate(() => {
    const e = new Event('beforeinstallprompt', { cancelable: true });
    e.prompt = () => {
      window.__installAsked = true;
      return Promise.resolve();
    };
    window.dispatchEvent(e);
  });
  await page.waitForTimeout(600);
  const install = await button('SfTitle', '安裝');
  ok(!!install, '可以安裝時標題畫面出現「安裝」按鈕');
  await page.screenshot({ path: path.join(OUT, 'offline-install.png') });
  if (install) await tap(install);
  await page.waitForTimeout(400);
  ok(await page.evaluate(() => window.__installAsked === true), '按「安裝」會叫出瀏覽器的安裝視窗');
  ok(!(await button('SfTitle', '安裝')), '叫出來之後按鈕收起來（同一個邀請只能用一次）');

  // 4. 真的斷網：把伺服器關掉，重新開
  await site.stop();
  const lost = [];
  page.on('requestfailed', (r) => {
    if (r.url().startsWith(site.base)) lost.push(r.url().slice(site.base.length));
  });
  await page.reload();
  const up = await page.waitForFunction(() => window.__sf && window.__sf.scene.isActive('SfTitle'), null, { timeout: 60000 }).then(() => true, () => false);
  ok(up, '伺服器關掉之後重新開得起來');
  if (!up) {
    await ctx.close();
    return;
  }
  ok(await titleSays('可離線遊玩'), '斷網時開起來，右下角一樣寫著「可離線遊玩」');

  // 5. 四套地形主題各開一關（機體圖表和地塊是進關卡才載入的），再開圖鑑
  for (const m of ['m1', 'm4', 'm7', 'm10']) {
    await page.evaluate((m) => {
      const g = window.__sf;
      for (const s of g.scene.getScenes(true)) if (s.scene.key !== 'SfBattle') g.scene.stop(s.scene.key);
      g.scene.start('SfBattle', { missionId: m });
    }, m);
    let state = 'wait';
    for (let i = 0; i < 100 && state !== 'idle'; i++) {
      await page.waitForTimeout(300);
      state = await page.evaluate(() => {
        const g = window.__sf;
        if (g.scene.isActive('SfDialogue')) {
          g.scene.getScene('SfDialogue').finish();
          return 'talk';
        }
        const b = g.scene.getScene('SfBattle');
        return g.scene.isActive('SfBattle') && b.hud && b.mode === 'idle' ? 'idle' : 'wait';
      });
    }
    const failedLoads = await page.evaluate(() => window.__sf.scene.getScene('SfBattle').load.totalFailed);
    ok(state === 'idle' && failedLoads === 0, '斷網時 ' + m + ' 進得去，素材都載得到', { state, failedLoads });
    if (m === 'm7') await page.screenshot({ path: path.join(OUT, 'offline-m7.png') });
  }
  await page.evaluate(() => {
    const g = window.__sf;
    for (const s of g.scene.getScenes(true)) g.scene.stop(s.scene.key);
    g.scene.start('SfCodex');
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfCodex'), null, { timeout: 30000 }).catch(() => undefined);
  await page.waitForTimeout(800);
  ok(await page.evaluate(() => window.__sf.scene.isActive('SfCodex') && window.__sf.scene.getScene('SfCodex').load.totalFailed === 0), '斷網時圖鑑開得起來');
  await page.screenshot({ path: path.join(OUT, 'offline-codex.png') });

  // 6. 音樂是 <audio> 播的，瀏覽器會用 Range 要檔案的一段：快取要回 206 和正確的那一段，播放器才收
  const music = await page.evaluate(async () => {
    const r = await fetch('assets/starfall/music/battle.mp3', { headers: { Range: 'bytes=100-299' } });
    const bytes = (await r.arrayBuffer()).byteLength;
    const seconds = await new Promise((done) => {
      const a = new Audio('assets/starfall/music/boss.mp3');
      a.preload = 'auto';
      a.addEventListener('canplaythrough', () => done(a.duration), { once: true });
      a.addEventListener('error', () => done(0), { once: true });
      setTimeout(() => done(-1), 15000);
      a.load();
    });
    return { status: r.status, bytes, range: r.headers.get('content-range'), seconds };
  });
  ok(music.status === 206 && music.bytes === 200 && /^bytes 100-299\/\d+$/.test(music.range ?? ''), '斷網時要音樂的一段，拿到的是 206 和那一段', music);
  ok(music.seconds > 30, '斷網時播放器載得到整首音樂（' + Math.round(music.seconds) + ' 秒）', music);
  ok(lost.length === 0, '斷網的這段時間沒有任何檔案要不到', lost.slice(0, 8));
  await ctx.close();
}

/** 回報問題：診斷資訊列得出來、複製得了；出過的錯記得住；表單設定好之後帶著資訊開表單 */
async function reportCheck(browser) {
  const { ctx, page } = await open(browser, { w: 844, h: 390, dpr: 2, touch: true }, { stars: { m1: 3, m2: 2 }, tips: TIPS });
  const { button, press } = ui(page);
  // 複製和開新分頁都換成記下來就好：無頭瀏覽器的剪貼簿不一定能用，也不要真的開一個分頁出去。
  // 表單的設定先蓋成「還沒設定」（專案裡實際填的那一份由 tests/starfall/report.test.ts 檢查），第 3 步再換成一組假的
  const stub = () =>
    page.evaluate(() => {
      window.__copied = null;
      window.__opened = null;
      window.__sfFeedback = { form: '', entry: '' };
      navigator.clipboard.writeText = async (t) => void (window.__copied = t);
      window.open = (u) => ((window.__opened = u), null);
    });
  const active = (key) => page.waitForFunction((key) => window.__sf.scene.isActive(key), key, { timeout: 15000 }).then(() => true, () => false);
  /** 回報頁上那段診斷資訊 */
  const shown = () =>
    page.evaluate(() => {
      const out = [];
      const walk = (o) => {
        if (o.type === 'Text') out.push(o.text);
        if (o.list) o.list.forEach(walk);
      };
      window.__sf.scene.getScene('SfReport').children.list.forEach(walk);
      return out.find((t) => t.startsWith('Starfall Echo')) ?? null;
    });
  const openReport = async () => {
    await press('SfTitle', '設定');
    ok(await active('SfSettings'), '設定頁開了');
    await page.screenshot({ path: path.join(OUT, 'report-settings.png') });
    await press('SfSettings', '回報問題');
    ok(await active('SfReport'), '設定頁左下角的「回報問題」開得起來');
  };
  const closeReport = async () => {
    await press('SfReport', '關閉');
    await press('SfSettings', '關閉');
    await page.waitForTimeout(400);
  };

  // 1. 表單還沒設定：列出診斷資訊，只有「複製」
  await stub();
  await openReport();
  const text = (await shown()) ?? '';
  ok(/^Starfall Echo \d+\.\d+\.\d+ \w+ \(built /.test(text), '第一行是版本和建置時間', text.split('\n')[0]);
  ok(text.includes('\nscene: SfTitle\n'), '寫了現在在哪個畫面', /scene: .*/.exec(text)?.[0]);
  ok(text.includes('window 844x390@2'), '寫了視窗大小和像素倍率', /view: .*/.exec(text)?.[0]);
  ok(text.includes('\nprogress: 2/12 cleared, 5 stars, slot 1\n'), '寫了過幾關、幾顆星', /progress: .*/.exec(text)?.[0]);
  ok(/\ngpu: (webgl|canvas)/.test(text) && /\ndevice: Mozilla/.test(text), '寫了瀏覽器和繪圖裝置');
  ok(text.endsWith('errors: none'), '沒出過錯的時候寫 none', text.split('\n').slice(-2));
  ok(/^[\x20-\x7e\n]+$/.test(text), '整段只有英文和數字');
  await page.screenshot({ path: path.join(OUT, 'report.png') });
  ok(!(await button('SfReport', '打開回報表單')), '表單還沒設定的時候沒有「打開回報表單」');
  await press('SfReport', '複製');
  await page.waitForTimeout(300);
  ok((await page.evaluate(() => window.__copied)) === text, '按「複製」複製的就是畫面上那一段');
  ok(!!(await button('SfReport', '已複製')), '複製之後按鈕上寫「已複製」');
  await closeReport();
  ok(await page.evaluate(() => window.__sf.scene.isActive('SfTitle') && !window.__sf.scene.isActive('SfSettings') && !window.__sf.scene.isActive('SfReport')), '關掉之後回到標題畫面');

  // 2. 程式出錯會記下來；重新整理之後還在（當掉的時候玩家多半會重新整理）
  await page.evaluate(() => {
    window.dispatchEvent(new ErrorEvent('error', { message: 'TypeError: boom from the check', filename: location.origin + '/assets/starfall-test.js', lineno: 12, colno: 34 }));
    window.dispatchEvent(new PromiseRejectionEvent('unhandledrejection', { promise: Promise.resolve(), reason: new Error('late failure') }));
  });
  await page.reload();
  await page.waitForFunction(() => window.__sf && window.__sf.scene.isActive('SfTitle'), null, { timeout: 60000 });
  await stub();
  // 3. 表單設定好的時候：多一顆「打開回報表單」，網址裡帶著同一段資訊
  await page.evaluate(() => (window.__sfFeedback = { form: 'https://docs.google.com/forms/d/e/CHECK/viewform', entry: '4242' }));
  await openReport();
  const after = (await shown()) ?? '';
  ok(/\n- \S+ \[\w+\] TypeError: boom from the check @ assets\/starfall-test\.js:12:34\n/.test(after + '\n'), '重新整理之後，報告裡還有剛才的錯誤（網址的前半段拿掉了）', after.split('\n').slice(-3));
  ok(after.includes('unhandled: Error: late failure'), '沒人接的失敗也記下來了');
  await press('SfReport', '打開回報表單');
  const opened = await page.evaluate(() => window.__opened);
  ok(typeof opened === 'string' && opened.startsWith('https://docs.google.com/forms/d/e/CHECK/viewform?usp=pp_url&entry.4242='), '按了會開表單，網址指向設定的那一題', String(opened).slice(0, 90));
  const filled = typeof opened === 'string' ? decodeURIComponent(opened.split('entry.4242=')[1] ?? '') : '';
  ok(filled.split('\n')[0] === after.split('\n')[0] && filled.includes('boom from the check'), '表單裡預先填好的就是這份報告');
  await closeReport();

  // 4. 戰鬥中開：報告帶著任務和回合
  await page.evaluate(() => {
    const g = window.__sf;
    g.scene.stop('SfTitle');
    g.scene.start('SfBattle', { missionId: 'm1' });
  });
  for (let i = 0, state = ''; i < 100 && state !== 'idle'; i++) {
    await page.waitForTimeout(300);
    state = await page.evaluate(() => {
      const g = window.__sf;
      if (g.scene.isActive('SfDialogue')) {
        g.scene.getScene('SfDialogue').finish();
        return 'talk';
      }
      const b = g.scene.getScene('SfBattle');
      return g.scene.isActive('SfBattle') && b.hud && b.mode === 'idle' ? 'idle' : 'wait';
    });
  }
  await page.evaluate(() => window.__sf.scene.getScene('SfBattle').scene.launch('SfReport'));
  ok(await active('SfReport'), '戰鬥中開得起來');
  const inBattle = (await shown()) ?? '';
  ok(/\nscene: SfBattle\+SfHud m1 turn 1\n/.test(inBattle), '戰鬥中的報告寫了任務和回合', /scene: .*/.exec(inBattle)?.[0]);
  ok(/\nfps: \d+ \(lowest \d+ in the last \d+ s\)\n/.test(inBattle), '寫了畫面更新率', /fps: .*/.exec(inBattle)?.[0]);
  await page.screenshot({ path: path.join(OUT, 'report-battle.png') });
  await ctx.close();
}

/** 表情差分：對話照劇本標的表情換立繪；同一個人接著說話時原地換臉，身體不動 */
async function facesCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const { ctx, page } = await open(browser, view, {});
  const { press } = ui(page);
  const now = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfDialogue');
      const l = s.lines[s.i];
      return { i: s.i, who: l.who, face: l.face ?? null, cg: s.cgKey, tex: s.portrait ? s.portrait.texture.key : null, w: s.portrait ? Math.round(s.portrait.displayWidth) : 0, h: s.portrait ? Math.round(s.portrait.displayHeight) : 0 };
    });
  const loaded = (keys) => page.waitForFunction((keys) => keys.every((k) => window.__sf.textures.exists(k)), keys, { timeout: 20000 }).then(() => true, () => false);
  // 點到換句為止：字還在出的時候，第一下只是把整句顯示出來；過場動畫還在播、下一句要收掉插圖的時候，還要多一下（影片先交給插圖）
  const next = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfDialogue');
      const from = s.i;
      for (let n = 0; n < 4 && s.i === from; n++) s.advance();
    });

  // 1. 第一關的開場：開機時沒有載表情的圖，對話開始才載
  ok(!(await page.evaluate(() => window.__sf.textures.exists('pt_bruno_shock'))), '開機時還沒載入表情的圖');
  await press('SfTitle', '開始作戰');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'));
  await page.waitForTimeout(400);
  await press('SfMissions', '出擊');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 30000 });
  ok(await loaded(['pt_echo_calm', 'pt_bruno_shock', 'pt_echo_alert', 'pt_kai_shout']), '這段對話用到的表情載進來了');
  ok(!(await page.evaluate(() => window.__sf.textures.exists('pt_vey_smile'))), '這段對話沒用到的表情沒有載');
  const total = await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').lines.length);
  const seen = [];
  for (let n = 0; n < total; n++) {
    await page.waitForTimeout(260);
    const l = await now();
    // 有全螢幕插圖的那幾句不放立繪
    const want = l.cg || l.who === 'sys' || l.who === 'radio' ? null : 'pt_' + l.who + (l.face ? '_' + l.face : '');
    if (l.tex !== want) ok(false, '第 ' + (l.i + 1) + ' 句的立繪不對', { ...l, want });
    if (l.face) seen.push(l.who + ':' + l.face);
    if (l.who === 'bruno' && l.face === 'shock') await page.screenshot({ path: path.join(OUT, 'faces-shock.png') });
    if (n < total - 1) await next();
  }
  ok(seen.join(' ') === 'echo:calm bruno:shock echo:calm echo:alert kai:shout', '開場的五句照劇本換了表情', seen);
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 30000 });

  // 2. 同一個人接著說：立繪還是同一個物件，只有圖換了，大小不變；沒有的表情退回平常那一張
  await page.evaluate(() => {
    const say = (who, face) => ({ who, face, zh: '測試。', en: 'Test.' });
    window.__sf.scene.getScene('SfBattle').scene.launch('SfDialogue', { lines: [say('kai'), say('kai', 'smile'), say('kai', 'nope'), say('vey', 'guilt'), say('cantor', 'smile')], onDone: () => undefined });
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue') && !!window.__sf.scene.getScene('SfDialogue').portrait, null, { timeout: 15000 });
  ok(await loaded(['pt_kai_smile', 'pt_vey_guilt']), '自訂的對話也會載入用到的表情');
  await page.evaluate(() => (window.__sf.scene.getScene('SfDialogue').portrait.__same = true));
  const a = await now();
  await next();
  await page.waitForTimeout(260);
  const b = await now();
  const same = await page.evaluate(() => !!window.__sf.scene.getScene('SfDialogue').portrait.__same);
  ok(a.tex === 'pt_kai' && b.tex === 'pt_kai_smile', '同一個人換了表情', { a: a.tex, b: b.tex });
  ok(same && a.w === b.w && a.h === b.h && a.w > 0, '是原地換圖：立繪沒有重新進場，大小也沒變', { same, a: [a.w, a.h], b: [b.w, b.h] });
  await page.screenshot({ path: path.join(OUT, 'faces-smile.png') });
  await next();
  await page.waitForTimeout(260);
  ok((await now()).tex === 'pt_kai', '沒有的表情退回平常那一張');
  await next();
  await page.waitForTimeout(260);
  const v = await now();
  ok(v.tex === 'pt_vey_guilt' && !(await page.evaluate(() => !!window.__sf.scene.getScene('SfDialogue').portrait.__same)), '換人說話時換成那個人的立繪', v);
  await next();
  await page.waitForTimeout(260);
  ok((await now()).tex === 'pt_cantor', '沒有表情差分的角色照常顯示');
  await ctx.close();
}

/**
 * 製作名單、隱私權說明、刪除雲端資料。雲端用假的後端（window.__sfCloudBackend），在遊戲開機前就放好：
 * 沒通過帳號確認不能刪；刪了之後雲端那一份和登入紀錄都沒了，這台裝置的存檔還在；
 * 別的裝置刪掉之後，這台不會把進度再傳上去。
 */
async function privacyCheck(browser) {
  const fakeCloud = () => {
    const cloud = (window.__cloud = { docs: {}, user: null, cb: () => undefined, log: [], fail: {} });
    window.__sfCloudBackend = {
      onUser(cb) {
        cloud.cb = cb;
      },
      async signIn() {
        cloud.user = { uid: 'u1', name: 'Tester' };
        cloud.cb(cloud.user);
      },
      async signOut() {
        cloud.log.push('signOut');
        cloud.user = null;
        cloud.cb(null);
      },
      async load(uid) {
        return cloud.docs[uid] ?? null;
      },
      async store(uid, doc) {
        cloud.log.push('store');
        cloud.docs[uid] = doc;
      },
      async reauth() {
        cloud.log.push('reauth');
        if (cloud.fail.reauth) throw new Error('popup closed');
      },
      async remove(uid) {
        cloud.log.push('remove');
        delete cloud.docs[uid];
      },
      async removeUser() {
        cloud.log.push('removeUser');
        cloud.user = null;
        cloud.cb(null);
      },
    };
  };
  const { ctx, page } = await open(browser, { w: 844, h: 390, dpr: 2, touch: true }, { stars: { m1: 3, m2: 2 }, tips: TIPS }, { init: fakeCloud });
  const { button, press } = ui(page);
  await page.evaluate(() => {
    window.__opened = [];
    window.open = (u) => (window.__opened.push(u), null);
  });
  const active = (key, on = true) => page.waitForFunction(([key, on]) => window.__sf.scene.isActive(key) === on, [key, on], { timeout: 15000 }).then(() => true, () => false);
  /** 那一頁上所有的字 */
  const texts = (scene) =>
    page.evaluate((scene) => {
      const out = [];
      const walk = (o) => {
        if (o.type === 'Text') out.push(o.text.replace(/\u00a0/g, ' '));
        if (o.list) o.list.forEach(walk);
      };
      window.__sf.scene.getScene(scene).children.list.forEach(walk);
      return out;
    }, scene);
  const has = async (scene, part) => (await texts(scene)).some((t) => t.includes(part));
  const cloud = () => page.evaluate(() => ({ doc: !!window.__cloud.docs.u1, user: window.__cloud.user && window.__cloud.user.uid, log: window.__cloud.log.slice(), stars: JSON.parse(localStorage.getItem('starfall_save_v1')).stars }));
  const synced = () => page.waitForFunction(() => !!window.__cloud.docs.u1, null, { timeout: 15000 }).then(() => true, () => false);
  /** 頁面重畫（scene.restart）要一兩格才完成 */
  const settle = () => page.waitForTimeout(450);

  // 1. 設定頁右下角進得去製作名單，授權全文開的是遊戲外面的那一頁
  await press('SfTitle', '設定');
  ok(await active('SfSettings'), '設定頁開了');
  await settle();
  await press('SfSettings', '製作名單');
  ok(await active('SfCredits'), '製作名單開了');
  await settle();
  ok((await has('SfCredits', 'chiangclawd')) && (await has('SfCredits', 'Phaser 3')) && (await has('SfCredits', 'Meshy')), '列出製作者、引擎和生成工具');
  await page.screenshot({ path: path.join(OUT, 'privacy-credits.png') });
  await press('SfCredits', '授權全文');
  const lic = await page.evaluate(async () => {
    const url = window.__opened.pop();
    const res = await fetch(url);
    return { url, status: res.status, text: await res.text() };
  });
  ok(lic.url === 'legal/starfall-licenses.html' && lic.status === 200 && lic.text.includes('Apache License') && lic.text.includes('SIL OPEN FONT LICENSE'), '「授權全文」開的那一頁在，裡面有授權文字', { url: lic.url, status: lic.status });
  await press('SfCredits', '關閉');
  ok(await active('SfCredits', false), '製作名單關得掉');

  // 2. 隱私權說明：沒登入時只有說明，沒有刪除的按鈕
  await press('SfSettings', '隱私權');
  ok(await active('SfPrivacy'), '隱私權說明開了');
  await settle();
  ok((await has('SfPrivacy', 'Firebase')) && (await has('SfPrivacy', 'GitHub Pages')) && (await has('SfPrivacy', '回報問題')), '說明提到雲端、網站和回報');
  ok((await has('SfPrivacy', '請先回設定頁登入')) && !(await button('SfPrivacy', '刪除雲端資料')), '沒登入時沒有刪除的按鈕，寫明要先登入');
  await page.screenshot({ path: path.join(OUT, 'privacy-signed-out.png') });
  await press('SfPrivacy', '完整說明');
  const pol = await page.evaluate(async () => {
    const url = window.__opened.pop();
    const res = await fetch(url);
    return { url, status: res.status, text: await res.text() };
  });
  ok(pol.url === 'legal/starfall-privacy.html' && pol.status === 200 && pol.text.includes('隱私權說明') && pol.text.includes('id="en"'), '「完整說明」開的那一頁在，中英文都有', { url: pol.url, status: pol.status });
  await press('SfPrivacy', '關閉');
  ok(await active('SfPrivacy', false), '隱私權說明關得掉');

  // 3. 登入、同步之後：有刪除的按鈕；先問一次，按取消什麼都不做
  await page.evaluate(() => window.__sfCloudBackend.signIn());
  ok(await synced(), '登入後這台的進度同步到雲端');
  await settle();
  await press('SfSettings', '隱私權');
  ok(await active('SfPrivacy'), '登入後再開隱私權說明');
  await settle();
  ok(await has('SfPrivacy', '已登入：Tester'), '顯示登入的是誰');
  await press('SfPrivacy', '刪除雲端資料');
  await settle();
  ok((await has('SfPrivacy', '無法復原')) && (await has('SfPrivacy', '這台裝置上的存檔不會動')) && !!(await button('SfPrivacy', '確定刪除')), '先說清楚會刪什麼，再讓人按確定');
  await page.screenshot({ path: path.join(OUT, 'privacy-ask.png') });
  await press('SfPrivacy', '取消');
  await settle();
  let c = await cloud();
  ok(c.doc && c.user === 'u1' && !c.log.includes('reauth'), '按取消什麼都沒發生', c.log);

  // 4. 帳號確認沒過（視窗被關掉）：不刪
  await page.evaluate(() => (window.__cloud.fail.reauth = true));
  await press('SfPrivacy', '刪除雲端資料');
  await settle();
  await press('SfPrivacy', '確定刪除');
  await settle();
  c = await cloud();
  ok(c.doc && c.user === 'u1' && !c.log.includes('remove') && (await has('SfPrivacy', '沒有刪除')), '帳號確認沒過就不刪，並且說明原因', c.log);

  // 5. 確認過了：雲端存檔和登入紀錄都刪掉，這台的存檔還在
  await page.evaluate(() => {
    window.__cloud.fail.reauth = false;
    window.__cloud.log.length = 0;
  });
  await press('SfPrivacy', '刪除雲端資料');
  await settle();
  await press('SfPrivacy', '確定刪除');
  await settle();
  c = await cloud();
  ok(!c.doc && c.user === null && c.log.join() === 'reauth,remove,removeUser', '雲端存檔和登入紀錄都刪了（先確認帳號、再刪存檔、最後刪登入紀錄）', c.log);
  ok(c.stars.m1 === 3 && c.stars.m2 === 2, '這台裝置上的存檔還在', c.stars);
  ok((await has('SfPrivacy', '都刪除了')) && !(await button('SfPrivacy', '刪除雲端資料')), '顯示結果，刪除的按鈕收起來');
  await page.screenshot({ path: path.join(OUT, 'privacy-done.png') });
  await page.waitForTimeout(3500);
  ok(!(await cloud()).doc, '過了同步的延遲，進度也沒有再傳上去');
  await press('SfPrivacy', '關閉');
  await settle();
  ok(!!(await button('SfSettings', '用 Google 登入')), '回到設定頁是登出的狀態');

  // 6. 在別的裝置刪掉了：這台下次同步時發現雲端那一份不見，登出，不再上傳
  await page.evaluate(() => window.__sfCloudBackend.signIn());
  ok(await synced(), '重新登入後又同步了一份上去');
  await settle();
  await page.evaluate(() => {
    delete window.__cloud.docs.u1;
    window.__cloud.log.length = 0;
  });
  await press('SfSettings', '立即同步');
  await page.waitForTimeout(700);
  c = await cloud();
  ok(!c.doc && c.user === null && !c.log.includes('store') && c.stars.m1 === 3, '別處刪掉之後這台不會把進度再傳上去，存檔留著', c.log);
  ok(await has('SfSettings', '已經在別的裝置刪除'), '設定頁說明為什麼登出了');
  await page.screenshot({ path: path.join(OUT, 'privacy-elsewhere.png') });
  await ctx.close();
}

/**
 * 劇情插圖：用到才載入，只在劇本標的那幾句鋪滿畫面，收掉之後立繪回來；視窗比例變了插圖還在；
 * 按「跳過」不會被中途的插圖攔下來，只在留到最後的那一張（結局）停一次。各章的戰鬥曲在自動對戰那幾段檢查。
 */
async function cgCheck(browser) {
  const { ctx, page } = await open(browser, { w: 844, h: 390, dpr: 2, touch: true }, { stars: ALL_STARS, tips: ALL_TIPS });
  const now = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfDialogue');
      return { i: s.i, want: s.cgKey, cg: s.cg ? s.cg.texture.key : null, alpha: s.cg ? Math.round(s.cg.alpha * 100) / 100 : 0, tex: s.portrait ? s.portrait.texture.key : null };
    });
  const next = () =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfDialogue');
      s.advance();
      s.advance();
    });
  /** 走到第 i 句（從 0 算），等插圖淡入做完。不能只等固定的時間：CI 的機器慢，淡入要的時間比本機長得多 */
  const goto = async (i) => {
    while ((await now()).i < i) await next();
    await page
      .waitForFunction(() => {
        const s = window.__sf.scene.getScene('SfDialogue');
        return s.cgKey ? !!s.cg && s.cg.texture.key === s.cgKey && s.cg.alpha >= 0.999 : !s.cg;
      }, null, { timeout: 20000 })
      .catch(() => undefined);
    await page.waitForTimeout(300);
    return now();
  };
  const start = async (m) => {
    await page.evaluate((m) => {
      const g = window.__sf;
      for (const k of ['SfTitle', 'SfDialogue', 'SfHud']) g.scene.stop(k);
      g.scene.start('SfBattle', { missionId: m });
    }, m);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 60000 });
    await page.waitForTimeout(300);
  };
  const has = (key) => page.evaluate((key) => window.__sf.textures.exists(key), key);
  const loaded = (key) => page.waitForFunction((key) => window.__sf.textures.exists(key), key, { timeout: 20000 }).then(() => true, () => false);

  // 1. 第一關開場：插圖用到才載入，出現在撬開維修艙那一句，艾可說完第一句就收掉
  ok(!(await has('cg_wake')), '開機時還沒載入劇情插圖');
  await start('m1');
  ok(await loaded('cg_wake'), '這段對話用到的插圖載進來了');
  ok(!(await has('cg_tram')), '別段對話的插圖沒有載');
  let l = await goto(3);
  ok(l.cg === null && l.want === '' && l.tex === 'pt_bruno', '插圖出現之前照常放立繪', l);
  l = await goto(4);
  ok(l.cg === 'cg_wake' && l.alpha === 1 && l.tex === null, '劇本標的那一句換成全螢幕插圖，立繪收起來', l);
  const cover = await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfDialogue');
    return { w: Math.round(s.cg.displayWidth), h: Math.round(s.cg.displayHeight), vw: Math.round(s.w), vh: 720 };
  });
  ok(cover.w >= cover.vw && cover.h >= cover.vh, '插圖鋪滿整個畫面', cover);
  await page.screenshot({ path: path.join(OUT, 'cg-wake.png') });
  l = await goto(5);
  ok(l.cg === 'cg_wake' && l.tex === null, '下一句沿用同一張插圖', l);
  // 視窗比例變了會整個重排：插圖直接鋪回去，停在同一句
  await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfDialogue');
    s.cg.__old = true;
    s.resized();
  });
  // 等場景真的重開（畫面上的插圖換成新的那一個）
  await page.waitForFunction(() => { const s = window.__sf.scene.getScene('SfDialogue'); return window.__sf.scene.isActive('SfDialogue') && !!s.cg && !s.cg.__old; }, null, { timeout: 20000 }).catch(() => undefined);
  l = await now();
  ok(l.i === 5 && l.cg === 'cg_wake' && l.alpha === 1 && l.tex === null, '重排之後插圖還在、停在同一句', l);
  l = await goto(6);
  ok(l.cg === null && l.want === '' && l.tex === 'pt_bruno_shock', '劇本標了收掉的那一句：插圖收掉，立繪回來', l);
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 30000 });

  // 2. 跳過：中途出現又收掉的插圖不攔；留到最後的那一張（結局圖）要停一次
  const play = async (cgs) => {
    await page.evaluate((cgs) => {
      window.__cgDone = false;
      const lines = cgs.map((cg) => ({ who: cg === undefined || cg === null ? 'kai' : 'sys', zh: '測試。', en: 'Test.', ...(cg === null ? {} : { cg }) }));
      window.__sf.scene.getScene('SfBattle').scene.launch('SfDialogue', { lines, onDone: () => (window.__cgDone = true) });
    }, cgs);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue') && window.__sf.scene.getScene('SfDialogue').lines.length < 10, null, { timeout: 15000 });
    await page.waitForTimeout(300);
  };
  const skip = async () => {
    await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').skip());
    await page.waitForTimeout(1200);
    return page.evaluate(() => ({ done: window.__cgDone, active: window.__sf.scene.isActive('SfDialogue') }));
  };
  await play([null, 'cg_wake', '', null]);
  let r = await skip();
  ok(r.done && !r.active, '中途的插圖不會攔住「跳過」，按一次就結束', r);
  await play([null, 'cg_wake', '', null, 'cg_ending', null]);
  r = await skip();
  l = await now();
  ok(!r.done && r.active && l.i === 4 && l.cg === 'cg_ending', '後面有留到最後的插圖：先跳到那一句', { ...r, ...l });
  r = await skip();
  ok(r.done && !r.active, '再按一次才結束', r);

  // 3. 第四關：無線電那一句換成電車站的插圖，紗羅自我介紹時收掉
  await start('m4');
  ok(await loaded('cg_tram'), '換一關，那一關的插圖載進來了');
  l = await goto(3);
  ok(l.cg === 'cg_tram' && l.alpha === 1 && l.tex === null, '第四關開場的插圖', l);
  await page.screenshot({ path: path.join(OUT, 'cg-tram.png') });
  l = await goto(7);
  ok(l.cg === null && l.tex === 'pt_sparrow_panic', '收掉之後換成說話的人的立繪', l);
  await ctx.close();
}

/**
 * 外傳（收費 DLC）。公開的建置不帶：任務列表不能出現外傳的分頁（CI 跑的就是這個）。
 * 帶 DLC 的建置（SF_DLC=1 npx vite build）用 EXPECT_DLC=1 跑：分頁在、進去之後換成四幕的分頁、第一幕三關都列出來、只有第一關開著；
 * 第一關開得起來，隊長是薇的長庚，部下說話有名牌和外傳自己的立繪；打完記下星數、不給零件，下一關是外傳的第二關；
 * 十二關每一關都開得起來，隊長和配樂都對；外傳自己的插圖出現在劇本標的那一句；全部打完之後四幕都進得去。
 * 外傳自己的美術（立繪、插圖、配樂）在 public/assets/starfall-dlc/：公開的建置拿不到，帶 DLC 的建置都在、也都在離線清單裡。
 */
/** 外傳自己的美術（public/assets/starfall-dlc/ 底下的每一個檔案）在這一份建置裡拿不拿得到、在不在離線清單裡 */
async function dlcArt(page) {
  const root = path.resolve(__dirname, '../public/assets/starfall-dlc');
  const files = [];
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      if (e.isDirectory()) walk(path.join(dir, e.name));
      else files.push('assets/starfall-dlc/' + path.relative(root, path.join(dir, e.name)).split(path.sep).join('/'));
    }
  };
  if (fs.existsSync(root)) walk(root);
  return page.evaluate(async (files) => {
    const served = [];
    for (const f of files) {
      const r = await fetch(f, { cache: 'no-store' });
      // 找不到的網址，預覽伺服器可能回一頁 HTML：看型別才知道是不是真的拿到了
      if (r.ok && /^(image|audio|video)\//.test(r.headers.get('content-type') ?? '')) served.push(f);
    }
    const sw = await fetch('starfall-sw.js', { cache: 'no-store' }).then((r) => (r.ok ? r.text() : ''));
    return { files: files.length, served: served.length, listed: files.filter((f) => sw.includes(JSON.stringify(f))).length, mentioned: sw.includes('starfall-dlc'), sw: sw.length };
  }, files);
}

async function dlcCheck(browser) {
  const want = !!process.env.EXPECT_DLC;
  const { ctx, page } = await open(browser, { w: 1280, h: 720, dpr: 1, touch: true }, { stars: ALL_STARS, tips: ALL_TIPS, upgrades: MAXED });
  const { button, press } = ui(page);
  const list = async (data) => {
    await page.evaluate((data) => {
      const g = window.__sf;
      for (const k of ['SfTitle', 'SfDialogue', 'SfHud', 'SfBattle']) if (g.scene.isActive(k)) g.scene.stop(k);
      g.scene.start('SfMissions', data);
    }, data);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfMissions'), null, { timeout: 30000 });
    await page.waitForTimeout(500);
  };
  await list({});
  const tab = await button('SfMissions', '外傳');
  if (!want) {
    ok(!tab, '公開的建置：任務列表沒有外傳的分頁');
    // 程式和原始碼對照表（.js.map）裡也不能有外傳的內容：對照表會帶著原始檔的全文，
    // 資料檔最上層只要有一個函式呼叫，打包工具就不會把它丟掉
    const leak = await page.evaluate(async () => {
      const urls = [...new Set(performance.getEntriesByType('resource').map((r) => r.name.split('?')[0]).filter((u) => u.endsWith('.js')))];
      const marks = ['s1_intro', 's12_outro', 'lancer_s', 'breacher_s', '清剿任務', '艾德蒙'];
      const hits = [];
      let files = 0;
      for (const u of urls) {
        for (const f of [u, u + '.map']) {
          const r = await fetch(f, { cache: 'no-store' });
          if (!r.ok) continue;
          files++;
          const text = await r.text();
          for (const m of marks) if (text.includes(m)) hits.push(f.split('/').pop() + ': ' + m);
        }
      }
      return { files, hits };
    });
    ok(leak.files >= 2 && leak.hits.length === 0, '公開的建置：程式和原始碼對照表裡沒有外傳的內容', leak);
    const art = await dlcArt(page);
    ok(art.sw > 0 && art.served === 0 && !art.mentioned, '公開的建置：拿不到外傳的美術，離線清單裡也沒有', art);
    await ctx.close();
    return;
  }
  ok(!!tab, '帶 DLC 的建置：任務列表有外傳的分頁');
  const art = await dlcArt(page);
  ok(art.sw > 0 && art.served === art.files && art.listed === art.files, '帶 DLC 的建置：外傳的美術都拿得到，也都在離線清單裡', art);
  await press('SfMissions', '外傳');
  await page.waitForFunction(() => window.__sf.scene.getScene('SfMissions').chapter === 5, null, { timeout: 15000 }).catch(() => undefined);
  await page.waitForTimeout(500);
  const texts = (scene) =>
    page.evaluate((scene) => {
      const out = [];
      const walk = (o) => {
        if (o.type === 'Text') out.push(o.text.replace(/\u00a0/g, ' '));
        if (o.list) o.list.forEach(walk);
      };
      window.__sf.scene.getScene(scene).children.list.forEach(walk);
      return out;
    }, scene);
  let t = await texts('SfMissions');
  ok(t.some((x) => x.includes('四號小隊') && x.includes('第一幕')), '外傳第一幕的標題');
  ok(['清剿任務', '護送爆破班', '三千盞燈'].every((n) => t.includes(n)) && !t.includes('逃兵'), '第一幕的三關都列出來', t.filter((x) => x.length < 12));
  ok(['主線', '第 1 幕', '第 2 幕', '第 3 幕', '第 4 幕'].every((n) => t.includes(n)) && !t.includes('第 1 章') && !t.includes('挑戰'), '看外傳時分頁換成「主線」加四幕，沒有挑戰', t.filter((x) => x.length < 8));
  ok(t.filter((x) => x === '出擊').length === 1, '只有第一關開著，其餘要一關一關打');
  ok(t.includes('外傳 1') && !t.some((x) => x.startsWith('任務 ')), '卡片上寫的是外傳第幾關');
  await page.screenshot({ path: path.join(OUT, 'dlc-list.png') });

  // 第一關：開場對話、隊長、配樂
  const before = await page.evaluate(() => JSON.parse(localStorage.getItem('starfall_save_v1')));
  await press('SfMissions', '出擊');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 60000 });
  await page.waitForTimeout(600);
  const talk = await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').lines.map((l) => l.who));
  ok(talk[1] === 'hale' && ['okoro', 'dietz', 'lin'].every((w) => talk.includes(w)), '開場是外傳的劇本，薇的部下都有台詞', talk);
  await page.evaluate(() => {
    const d = window.__sf.scene.getScene('SfDialogue');
    for (let i = 0; i < 7; i++) d.advance();
  });
  await page.waitForTimeout(500);
  const plate = await page.evaluate(() => {
    const d = window.__sf.scene.getScene('SfDialogue');
    return { who: d.lines[d.i].who, name: d.nameText.text, portrait: d.portrait ? d.portrait.texture.key : null, h: d.portrait ? Math.round(d.portrait.displayHeight) : 0 };
  });
  ok(plate.who === 'dietz' && plate.name === '迪茨下士' && plate.portrait === 'dlc_pt_dietz' && plate.h > 300, '薇的部下說話時有名牌，立繪是外傳自己的', plate);
  await page.screenshot({ path: path.join(OUT, 'dlc-talk.png') });
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 60000 });
  await page.waitForTimeout(800);
  const st = await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfBattle');
    const lead = s.battle.leader();
    return { leader: lead && lead.def.id, track: s.track, mine: s.battle.alive('player').map((u) => u.def.id).sort() };
  });
  ok(st.leader === 'vey_lt' && st.track === 'dlc_squad', '隊長是薇的長庚，播的是外傳的戰鬥曲', st);
  ok(st.mine.join() === 'bastion_s,lancer_s,lancer_s,vey_lt', '上場的是四號小隊', st.mine);
  // 戰鬥裡的駕駛：兩台槍騎兵各有其人；資訊卡和技能特寫用的是外傳的立繪
  const crew = await page.evaluate(() => window.__sf.scene.getScene('SfBattle').battle.alive('player').map((u) => u.def.id + ':' + (u.pilot || '')).sort());
  ok(crew.join() === 'bastion_s:okoro,lancer_s:dietz,lancer_s:lin,vey_lt:vey', '小隊的每一台都有駕駛，兩台槍騎兵是迪茨和林', crew);
  const cards = [];
  for (const who of ['okoro', 'dietz', 'lin']) {
    cards.push(
      await page.evaluate((who) => {
        const s = window.__sf.scene.getScene('SfBattle');
        const hud = window.__sf.scene.getScene('SfHud');
        s.select(s.battle.units.find((u) => u.pilot === who));
        const im = hud.bl.list.find((o) => o.type === 'Image');
        // 精簡版面的資訊卡不放圖
        return hud.compact ? 'dlc_pt_' + who : im ? im.texture.key : null;
      }, who),
    );
  }
  ok(cards.join() === 'dlc_pt_okoro,dlc_pt_dietz,dlc_pt_lin', '資訊卡上是那一台的駕駛', cards);
  await page.screenshot({ path: path.join(OUT, 'dlc-card.png') });
  const cut = await page.evaluate(() => {
    const s = window.__sf.scene.getScene('SfBattle');
    const hud = window.__sf.scene.getScene('SfHud');
    // 先選別人，資訊卡上才不會也有林的立繪
    s.select(s.battle.units.find((u) => u.pilot === 'vey'));
    void hud.cutIn(s.battle.units.find((u) => u.pilot === 'lin'), '干擾器');
    const out = { tex: [], texts: [] };
    const walk = (l) => {
      for (const o of l) {
        if (o.type === 'Image' && o.texture.key.startsWith('dlc_pt_')) out.tex.push(o.texture.key);
        if (o.type === 'Text') out.texts.push(o.text);
        if (o.list) walk(o.list);
      }
    };
    walk(hud.children.list);
    return out;
  });
  ok(cut.tex.join() === 'dlc_pt_lin' && cut.texts.some((x) => x.includes('林一等兵') && x.includes('槍騎兵')), '技能特寫有駕駛的立繪和名字', { tex: cut.tex, who: cut.texts.filter((x) => x.includes('槍騎兵')) });
  await page.waitForTimeout(420);
  await page.screenshot({ path: path.join(OUT, 'dlc-cutin.png') });
  await page.waitForTimeout(900);
  t = await texts('SfHud');
  ok(t.some((x) => x.includes('隊長機「長庚」')), '失敗條件寫的是長庚', t.filter((x) => x.includes('隊長')));
  await page.screenshot({ path: path.join(OUT, 'dlc-s1.png') });

  // 打完：記星、不給零件、下一關是外傳的第二關
  const skipper = setInterval(() => {
    page
      .evaluate(() => {
        if (window.__sf.scene.isActive('SfDialogue')) window.__sf.scene.getScene('SfDialogue').finish();
      })
      .catch(() => undefined);
  }, 400);
  const result = await page.evaluate(() => window.__sf.scene.getScene('SfBattle').autoBattle());
  await page.waitForTimeout(3000);
  clearInterval(skipper);
  await page.waitForTimeout(800);
  ok(result === 'win', '第一關自動對戰打得過（結果 ' + result + '）');
  const after = await page.evaluate(() => ({ save: JSON.parse(localStorage.getItem('starfall_save_v1')), next: window.__sf.scene.getScene('SfBattle').nextMission() }));
  ok((after.save.stars.s1 ?? 0) > 0 && after.next === 's2', '星數記在 s1，下一關是 s2', { s1: after.save.stars.s1, next: after.next });
  t = await texts('SfHud');
  ok(!t.some((x) => x.includes('零件')), '外傳過關不給零件，結算畫面也不提零件', t.filter((x) => x.includes('零件')));
  ok(JSON.stringify(after.save.upgrades) === JSON.stringify(before.upgrades), '機庫的改造沒有被動到');
  await page.screenshot({ path: path.join(OUT, 'dlc-result.png') });
  await list({ chapter: 5 });
  t = await texts('SfMissions');
  ok(t.filter((x) => x === '出擊').length === 2, '第一關過了，第二關跟著開');

  // 其餘十一關：開得起來，隊長和配樂都對，各拍一張
  const LEAD = (i) => (i < 4 ? 'vey_lt' : 'bastion_s');
  // 前兩幕 dlc_squad、後兩幕 dlc_stand；逃兵和撤出 C-7 用首領曲，點名那一關用主線最後一關的
  const TRACK = { s2: 'dlc_squad', s3: 'dlc_squad', s4: 'boss', s5: 'dlc_squad', s6: 'dlc_squad', s7: 'boss', s8: 'dlc_stand', s9: 'rollcall', s10: 'dlc_stand', s11: 'dlc_stand', s12: 'dlc_stand' };
  for (const m of Object.keys(TRACK)) {
    await page.evaluate((m) => {
      const g = window.__sf;
      for (const k of ['SfMissions', 'SfDialogue', 'SfHud']) if (g.scene.isActive(k)) g.scene.stop(k);
      g.scene.start('SfBattle', { missionId: m });
    }, m);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 60000 });
    await page.waitForTimeout(400);
    await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
    const idle = await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 60000 }).then(() => true, () => false);
    await page.waitForTimeout(700);
    const info = await page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfBattle');
      return { leader: s.battle.leader() && s.battle.leader().def.id, track: s.track, crew: s.battle.alive('player').filter((u) => u.pilot).map((u) => u.pilot).sort().join() };
    });
    ok(idle && info.leader === LEAD(Number(m.slice(1)) - 1) && info.track === TRACK[m], m + ' 開得起來，隊長和配樂都對', info);
    // 前四關是薇帶隊，之後沃斯加入；第八關少校也在
    const n = Number(m.slice(1));
    ok(info.crew === (n <= 4 ? 'dietz,lin,okoro,vey' : n === 8 ? 'dietz,hale,lin,okoro,voss' : 'dietz,lin,okoro,voss'), m + ' 的駕駛都對得上', info.crew);
    await page.screenshot({ path: path.join(OUT, 'dlc-' + m + '.png') });
  }
  // 外傳自己的立繪和插圖：立繪開機時就載好；插圖出現在劇本標的那一句，中途的收掉之後立繪回來，結尾的留到最後
  const pts = await page.evaluate(() => ['okoro', 'dietz', 'lin', 'voss', 'mira'].filter((who) => window.__sf.textures.exists('dlc_pt_' + who)));
  ok(pts.length === 5, '外傳的五張立繪開機時就載入了', pts);
  const cgNow = () =>
    page.evaluate(() => {
      const d = window.__sf.scene.getScene('SfDialogue');
      return { i: d.i, n: d.lines.length, want: d.cgKey, cg: d.cg ? d.cg.texture.key : null, alpha: d.cg ? Math.round(d.cg.alpha * 100) / 100 : 0, tex: d.portrait ? d.portrait.texture.key : null };
    });
  const cgGoto = async (i) => {
    while ((await cgNow()).i < i) {
      await page.evaluate(() => {
        const d = window.__sf.scene.getScene('SfDialogue');
        d.advance();
        d.advance();
      });
    }
    await page
      .waitForFunction(() => {
        const d = window.__sf.scene.getScene('SfDialogue');
        return d.cgKey ? !!d.cg && d.cg.texture.key === d.cgKey && d.cg.alpha >= 0.999 : !d.cg;
      }, null, { timeout: 20000 })
      .catch(() => undefined);
    await page.waitForTimeout(300);
    return cgNow();
  };
  // [哪一段, 插圖出現在第幾句, 哪一張, 第幾句收掉（-1 是留到最後）, 收掉之後的立繪]
  const CGS = [
    ['s2_outro', 0, 'dlc_cg_gate', 3, 'pt_vey_guilt'],
    ['s3_outro', 4, 'dlc_cg_core', 7, 'pt_hale'],
    ['s4_outro', 0, 'dlc_cg_platform', 4, null],
    ['s6_outro', 0, 'dlc_cg_terminal', 3, 'dlc_pt_voss_shaken'],
    ['s9_outro', 5, 'dlc_cg_2209', -1, null],
    ['s12_outro', 8, 'dlc_cg_names', -1, null],
    // 2026-12-01 補的（OpenAI 畫的）：動畫播完接這一張；外傳 10、11 是動畫之後隔一句才換成插圖
    ['s1_outro', 1, 'dlc_cg_frost', 4, 'pt_vey'],
    ['s5_intro', 0, 'dlc_cg_ensign', 4, 'dlc_pt_okoro_smile'],
    ['s7_intro', 0, 'dlc_cg_pickup', 5, 'dlc_pt_voss'],
    ['s8_intro', 0, 'dlc_cg_lift', 4, 'dlc_pt_okoro'],
    ['s10_intro', 2, 'dlc_cg_soup', 5, 'dlc_pt_voss_resolve'],
    ['s11_intro', 2, 'dlc_cg_ridge', 4, 'dlc_pt_okoro'],
  ];
  for (const [id, at, key, off, tex] of CGS) {
    await page.evaluate((id) => {
      const g = window.__sf;
      if (g.scene.isActive('SfDialogue')) g.scene.stop('SfDialogue');
      void g.scene.getScene('SfBattle').say(id);
    }, id);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue') && window.__sf.scene.getScene('SfDialogue').i === 0, null, { timeout: 15000 }).catch(() => undefined);
    await page.waitForTimeout(300);
    let l = await cgGoto(at);
    ok(l.cg === key && l.alpha === 1 && l.tex === null, id + ' 的插圖出現在劇本標的那一句', l);
    // 這一句有過場動畫的（播得了 H.264 的瀏覽器才看得到）：播得起來，播完淡出、接到底下這張插圖，還停在同一句
    const clip = await page.evaluate(() => {
      const d = window.__sf.scene.getScene('SfDialogue');
      return document.createElement('video').canPlayType('video/mp4; codecs="avc1.640028"') !== '' ? d.videoKey : '';
    });
    if (clip) {
      const played = await page
        .waitForFunction(() => { const v = window.__sf.scene.getScene('SfDialogue').video; return !!v && v.alpha >= 0.99 && v.getCurrentTime() > 0.3; }, null, { timeout: 20000 })
        .then(() => true, () => false);
      ok(played, id + ' 的過場動畫 ' + clip + ' 播得起來');
      await page.waitForTimeout(1200);
      await page.screenshot({ path: path.join(OUT, 'dlc-' + key.slice(4).replace('_', '-') + '-video.png') });
      const over = await page
        .waitForFunction(() => { const d = window.__sf.scene.getScene('SfDialogue'); return !d.video && !!d.cg && d.cg.alpha >= 0.99; }, null, { timeout: 40000 })
        .then(() => true, () => false);
      l = await cgNow();
      ok(over && l.i === at && l.cg === key, id + ' 的過場動畫播完，接到插圖', l);
      await page.waitForTimeout(1100);
    }
    await page.screenshot({ path: path.join(OUT, 'dlc-' + key.slice(4).replace('_', '-') + '.png') });
    if (off >= 0) {
      l = await cgGoto(off);
      ok(l.cg === null && l.tex === tex, id + ' 的插圖收掉之後立繪回來', l);
    } else {
      l = await cgGoto((await cgNow()).n - 1);
      ok(l.i === l.n - 1 && l.cg === key, id + ' 的插圖留到這一段結束', l);
    }
  }
  // 後來補的那幾段過場動畫：標在劇本的哪一句、播得起來（播不了 H.264 的瀏覽器：放棄，對話照常）。
  // 除了外傳 10、11 那兩段，底下都墊著插圖（上面那一輪查過播完會接上）
  const h264 = await page.evaluate(() => document.createElement('video').canPlayType('video/mp4; codecs="avc1.640028"') !== '');
  for (const [id, at, key] of [['s1_outro', 1, 'dlc_cs_pod'], ['s5_intro', 0, 'dlc_cs_cutter'], ['s7_intro', 0, 'dlc_cs_chorus'], ['s8_intro', 0, 'dlc_cs_tunnel'], ['s10_intro', 0, 'dlc_cs_shelling'], ['s11_intro', 0, 'dlc_cs_fourth']]) {
    await page.evaluate((id) => {
      const g = window.__sf;
      if (g.scene.isActive('SfDialogue')) g.scene.stop('SfDialogue');
      void g.scene.getScene('SfBattle').say(id);
    }, id);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue') && window.__sf.scene.getScene('SfDialogue').i === 0, null, { timeout: 15000 }).catch(() => undefined);
    await page.waitForTimeout(300);
    const l = await cgGoto(at);
    const want = await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').videoKey);
    ok(l.i === at && want === key, id + ' 第 ' + (at + 1) + ' 句標的是 ' + key, { ...l, want });
    const done = h264
      ? await page.waitForFunction(() => { const v = window.__sf.scene.getScene('SfDialogue').video; return !!v && v.alpha >= 0.99 && v.getCurrentTime() > 0.3; }, null, { timeout: 20000 }).then(() => true, () => false)
      : await page.waitForFunction(() => !window.__sf.scene.getScene('SfDialogue').video, null, { timeout: 20000 }).then(() => true, () => false);
    ok(done, h264 ? key + ' 播得起來' : key + '：播不了的瀏覽器放棄了');
    if (h264) await page.screenshot({ path: path.join(OUT, 'dlc-' + key.slice(7) + '-video.png') });
  }
  await page.evaluate(() => window.__sf.scene.stop('SfDialogue'));

  // 全部打完之後：四幕都進得去，最後一幕列出最後三關
  // （存檔是每次載入頁面時由檢查腳本放進去的，所以另開一個環境，帶著外傳全破的存檔）
  await ctx.close();
  const sideStars = Object.fromEntries(Array.from({ length: 12 }, (_, i) => ['s' + (i + 1), 2]));
  const done = await open(browser, { w: 1280, h: 720, dpr: 1, touch: true }, { stars: { ...ALL_STARS, ...sideStars }, tips: ALL_TIPS, upgrades: MAXED });
  const page2 = done.page;
  const ui2 = ui(page2);
  const texts2 = (scene) =>
    page2.evaluate((scene) => {
      const out = [];
      const walk = (o) => {
        if (o.type === 'Text') out.push(o.text.replace(/ /g, ' '));
        if (o.list) o.list.forEach(walk);
      };
      window.__sf.scene.getScene(scene).children.list.forEach(walk);
      return out;
    }, scene);
  await page2.evaluate(() => {
    const g = window.__sf;
    g.scene.stop('SfTitle');
    g.scene.start('SfMissions', { chapter: 5 });
  });
  await page2.waitForFunction(() => window.__sf.scene.isActive('SfMissions'), null, { timeout: 30000 });
  await page2.waitForTimeout(500);
  await ui2.press('SfMissions', '第 4 幕');
  await page2.waitForFunction(() => window.__sf.scene.getScene('SfMissions').chapter === 8, null, { timeout: 15000 }).catch(() => undefined);
  await page2.waitForTimeout(500);
  t = await texts2('SfMissions');
  ok(['C-9', '砲列的另一邊', '槍口朝下'].every((n) => t.includes(n)) && t.includes('外傳 12') && t.filter((x) => x === '出擊').length === 3, '第四幕列出最後三關，都開著', t.filter((x) => x.length < 12));
  await page2.screenshot({ path: path.join(OUT, 'dlc-act4.png') });
  await ui2.press('SfMissions', '主線');
  await page2.waitForTimeout(600);
  t = await texts2('SfMissions');
  ok(t.includes('第 1 章') && t.includes('外傳') && !t.includes('第 4 幕'), '按「主線」回到主線的分頁', t.filter((x) => x.length < 8));
  await done.ctx.close();
}

// 每一關平常播的戰鬥曲；有首領的那幾關，首領出手或挨打之後換成首領曲
const BATTLE_TRACK = { m1: 'battle', m2: 'battle', m3: 'battle', m4: 'ch2', m5: 'ch2', m6: 'ch2', m7: 'ch3', m8: 'ch3', m9: 'rollcall', m10: 'ch4', m11: 'ch4', m12: 'ch4' };
const BOSS_MISSIONS = ['m3', 'm5', 'm6', 'm8', 'm12'];

async function autoPlay(browser, mission) {
  const epilogue = ['m10', 'm11', 'm12'].includes(mission);
  const { ctx, page } = await open(browser, { w: 1280, h: 720, dpr: 1 }, epilogue ? { stars: ALL_STARS, tips: ALL_TIPS, upgrades: MAXED } : { stars: { m1: 1, m2: 1 }, tips: TIPS });
  await page.evaluate((m) => {
    const g = window.__sf;
    g.scene.stop('SfTitle');
    g.scene.start('SfBattle', { missionId: m });
  }, mission);
  // 對話一出現就跳過
  const skipper = setInterval(() => {
    page
      .evaluate(() => {
        if (window.__sf.scene.isActive('SfDialogue')) window.__sf.scene.getScene('SfDialogue').finish();
      })
      .catch(() => undefined);
  }, 400);
  await page.waitForFunction(() => window.__sf.scene.getScene('SfBattle').mode === 'idle', null, { timeout: 60000 });
  await page.screenshot({ path: path.join(OUT, `auto-${mission}-start.png`) });
  const track = () => page.evaluate(() => window.__sf.scene.getScene('SfBattle').track);
  const opening = await track();
  ok(opening === BATTLE_TRACK[mission], `${mission} 開場播的是 ${BATTLE_TRACK[mission]}`, opening);
  const result = await page.evaluate(() => window.__sf.scene.getScene('SfBattle').autoBattle());
  await page.waitForTimeout(3000);
  clearInterval(skipper);
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(OUT, `auto-${mission}-end.png`) });
  const turn = await page.evaluate(() => window.__sf.scene.getScene('SfBattle').battle.turn);
  ok(result === 'win', `${mission} 自動對戰打得過（第 ${turn} 回合，結果 ${result}）`);
  const closing = await track();
  const wantClosing = BOSS_MISSIONS.includes(mission) ? 'boss' : BATTLE_TRACK[mission];
  ok(closing === wantClosing, `${mission} 打完時播的是 ${wantClosing}`, closing);
  await ctx.close();
}

// 過場動畫：第一關開場的兩段影片（第一句旁白、撬開維修艙那一句）。
// 影片是 H.264。這台機器的瀏覽器播得了才檢查播放；播不了的（Playwright 自帶的 Chromium 沒有這個解碼器，CI 就是）
// 檢查另一半：影片放棄之後畫面退回底下的插圖，對話照常走
async function videoCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const state = (page) =>
    page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfDialogue');
      const v = s.video;
      return {
        i: s.i,
        want: s.videoKey,
        on: !!v,
        alpha: v ? Math.round(v.alpha * 100) / 100 : 0,
        t: v ? Math.round(v.getCurrentTime() * 100) / 100 : 0,
        muted: v && v.video ? v.video.muted : null,
        cover: v ? [Math.round(v.displayWidth), Math.round(v.displayHeight), Math.round(s.w), 720] : null,
        cg: s.cg ? s.cg.texture.key : null,
        cgAlpha: s.cg ? Math.round(s.cg.alpha * 100) / 100 : 0,
        tex: s.portrait ? s.portrait.texture.key : null,
        strip: s.strip,
        boxH: Math.round(s.box.h),
      };
    });
  const start = async (page, m) => {
    await page.evaluate((m) => {
      const g = window.__sf;
      for (const k of ['SfTitle', 'SfDialogue', 'SfHud']) g.scene.stop(k);
      g.scene.start('SfBattle', { missionId: m });
    }, m);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 60000 });
    await page.waitForTimeout(300);
  };
  const goto = async (page, i) => {
    while ((await state(page)).i < i) {
      await page.evaluate(() => {
        const s = window.__sf.scene.getScene('SfDialogue');
        s.advance();
        s.advance();
      });
    }
    await page.waitForTimeout(700);
    return state(page);
  };
  /** 影片真的在播：淡入做完了，而且時間在走 */
  const playing = (page) =>
    page
      .waitForFunction(() => { const v = window.__sf.scene.getScene('SfDialogue').video; return !!v && v.alpha >= 0.99 && v.getCurrentTime() > 0.3; }, null, { timeout: 20000 })
      .then(() => true, () => false);
  const dropped = (page) => page.waitForFunction(() => !window.__sf.scene.getScene('SfDialogue').video, null, { timeout: 20000 }).then(() => true, () => false);

  // NO_H264=1：讓頁面以為這個瀏覽器播不了 H.264，在自己的電腦上也走得到 CI 走的那一半
  const extra = process.env.NO_H264 ? { init: () => { HTMLVideoElement.prototype.canPlayType = () => ''; } } : {};
  // 1. 照劇本播：第一句是影片，第二句收掉；撬開維修艙那一句是影片蓋在插圖上，下一句沿用；
  //    影片還在播就要翻到收掉插圖的那一句：先交給底下的插圖，再點一下才翻
  let { ctx, page } = await open(browser, view, { stars: ALL_STARS, tips: ALL_TIPS }, extra);
  const h264 = await page.evaluate(() => document.createElement('video').canPlayType('video/mp4; codecs="avc1.640028"') !== '');
  console.log(`     這個瀏覽器${h264 ? '播得了' : '播不了'} H.264`);
  await start(page, 'm1');
  let l = await state(page);
  ok(l.i === 0 && l.want === 'cs_m1_a', '第一關開場的第一句標了過場動畫', l);
  if (h264) {
    ok(await playing(page), '第一段影片開始播了');
    l = await state(page);
    ok(l.cover && l.cover[0] >= l.cover[2] && l.cover[1] >= l.cover[3], '影片鋪滿整個畫面', l);
    ok(l.muted === true, '影片本身是靜音的（聲音另外走遊戲的音量）', l);
    ok(l.strip && l.boxH < 100, '影片在播的時候對話框縮成一條字幕，不擋畫面', l);
    await page.screenshot({ path: path.join(OUT, 'video-a.png') });
  } else {
    ok(await dropped(page), '播不了的瀏覽器：影片放棄了');
    l = await state(page);
    ok(!l.strip && l.boxH > 150, '播不了的瀏覽器：對話框換回平常的大框', l);
  }
  l = await goto(page, 1);
  ok(!l.on && l.want === '' && l.tex === 'pt_bruno' && !l.strip && l.boxH > 150, '下一句收掉影片，立繪和平常的對話框回來', l);
  l = await goto(page, 4);
  ok(l.want === 'cs_m1_b' && l.cg === 'cg_wake', '撬開維修艙那一句：過場動畫，底下是原本的插圖', l);
  if (h264) {
    ok(await playing(page), '第二段影片開始播了');
    await page.screenshot({ path: path.join(OUT, 'video-b.png') });
    l = await goto(page, 5);
    ok(l.on && l.want === 'cs_m1_b' && l.tex === null, '下一句沿用同一段影片，不放立繪', l);
    // 字出完之後再點一下（字還在出的時候，點一下只是把整句顯示出來）。下一句要收掉插圖，所以影片先淡出、露出底下的插圖，還停在這一句
    await page.evaluate(() => {
      const s = window.__sf.scene.getScene('SfDialogue');
      if (s.shown < s.full.length) s.advance();
      s.advance();
    });
    await page.waitForTimeout(1300);
    l = await state(page);
    ok(l.i === 5 && !l.on && l.want === 'cs_m1_b' && l.cg === 'cg_wake' && l.cgAlpha >= 0.99, '影片還在播就要翻到收掉插圖的那一句：先交給底下的插圖，停在同一句', l);
    await page.screenshot({ path: path.join(OUT, 'video-b-cg.png') });
  } else {
    ok(await dropped(page), '播不了的瀏覽器：影片放棄了');
    l = await goto(page, 5);
    ok(!l.on && l.cg === 'cg_wake' && l.tex === null, '畫面是底下的插圖，對話照常', l);
  }
  l = await goto(page, 6);
  ok(!l.on && l.want === '' && l.tex === 'pt_bruno_shock', '劇本收掉的那一句：影片收掉，立繪回來', l);
  // 影片還在的時候按「跳過」：對話直接結束，影片跟著收掉
  await start(page, 'm1');
  if (h264) await playing(page);
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').skip());
  await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
  ok(await page.evaluate(() => !window.__sf.scene.isActive('SfDialogue') && !window.__sf.scene.getScene('SfDialogue').video), '影片播到一半按「跳過」：對話結束，影片收掉');
  // 其他關卡開場的過場動畫：走到標了影片的那一句，確認標的是哪一段、播得起來（播不了的瀏覽器：會放棄、對話照常）
  for (const [m, at, key] of [['m2', 0, 'cs_m2'], ['m3', 0, 'cs_m3'], ['m4', 3, 'cs_m4'], ['m5', 0, 'cs_m5'], ['m7', 0, 'cs_m7'], ['m9', 0, 'cs_m9'], ['m10', 5, 'cs_m10']]) {
    await start(page, m);
    l = await goto(page, at);
    ok(l.i === at && l.want === key, `${m} 開場第 ${at + 1} 句標的是 ${key}`, l);
    ok(h264 ? await playing(page) : await dropped(page), h264 ? `${key} 播得起來` : `${key}：播不了的瀏覽器放棄了`);
    await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').skip());
    await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
  }
  // 過關之後那一段的過場動畫（要打完才看得到）：進那一關、跳過開場，直接把結尾的對話叫出來，走到標了影片的那一句
  for (const [m, id, at, key] of [['m6', 'm6_outro', 0, 'cs_m6'], ['m8', 'm8_outro', 0, 'cs_m8'], ['m11', 'm11_outro', 0, 'cs_m11_a'], ['m11', 'm11_outro', 2, 'cs_m11_b'], ['m12', 'm12_outro', 0, 'cs_m12']]) {
    await start(page, m);
    await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
    await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
    await page.evaluate((id) => void window.__sf.scene.getScene('SfBattle').say(id), id);
    await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue') && window.__sf.scene.getScene('SfDialogue').i === 0, null, { timeout: 15000 }).catch(() => undefined);
    await page.waitForTimeout(300);
    l = await goto(page, at);
    ok(l.i === at && l.want === key, `${id} 第 ${at + 1} 句標的是 ${key}`, l);
    ok(h264 ? await playing(page) : await dropped(page), h264 ? `${key} 播得起來` : `${key}：播不了的瀏覽器放棄了`);
    await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
    await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
  }
  // 第 11 關結尾是動畫和插圖交錯：砲垂下去（動畫）→ 元帥在座艙裡（插圖）→「審判」走出來（動畫）→ 海爾的立繪
  await start(page, 'm11');
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
  await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
  await page.evaluate(() => void window.__sf.scene.getScene('SfBattle').say('m11_outro'));
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue') && window.__sf.scene.getScene('SfDialogue').i === 0, null, { timeout: 15000 }).catch(() => undefined);
  await page.waitForTimeout(300);
  await goto(page, 1);
  await page.waitForFunction(() => { const s = window.__sf.scene.getScene('SfDialogue'); return !s.video && !!s.cg && s.cg.alpha >= 0.99; }, null, { timeout: 20000 }).catch(() => undefined);
  l = await state(page);
  ok(l.i === 1 && !l.on && l.want === '' && l.cg === 'cg_marshal' && l.cgAlpha >= 0.99 && l.tex === null, '第 11 關結尾第二句：第一段動畫收掉，換成元帥那張插圖', l);
  await page.screenshot({ path: path.join(OUT, 'video-m11-cg.png') });
  l = await goto(page, 2);
  if (h264) ok(await playing(page), '第三句：第二段動畫播得起來');
  await page.waitForTimeout(700);
  l = await state(page);
  ok(l.i === 2 && l.want === 'cs_m11_b' && l.cg === null && l.on === h264, '第三句：插圖收掉，畫面是第二段動畫（播不了的瀏覽器：只收掉插圖）', l);
  if (h264) await page.screenshot({ path: path.join(OUT, 'video-m11-b.png') });
  l = await goto(page, 3);
  ok(!l.on && l.want === '' && l.cg === null && l.tex === 'pt_hale_shaken', '最後一句：動畫收掉，海爾的立繪回來', l);
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
  await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
  if (h264) {
    // 影片播完：自己淡出、接到底下的插圖；同一段不會再播一次，下一句是平常有插圖的樣子，再下一句劇本把插圖收掉
    await start(page, 'm10');
    await goto(page, 5);
    ok(await playing(page), 'cs_m10 開始播了（等它播完）');
    const over = await page
      .waitForFunction(() => { const s = window.__sf.scene.getScene('SfDialogue'); return !s.video && !!s.cg && s.cg.alpha >= 0.99; }, null, { timeout: 40000 })
      .then(() => true, () => false);
    l = await state(page);
    ok(over && l.i === 5 && l.want === 'cs_m10' && l.cg === 'cg_landing', '影片播完：淡出，接到底下的插圖，停在同一句', l);
    await page.waitForTimeout(1100);
    await page.screenshot({ path: path.join(OUT, 'video-handover.png') });
    l = await goto(page, 6);
    ok(l.i === 6 && !l.on && l.want === 'cs_m10' && l.cg === 'cg_landing' && l.tex === null && !l.strip && l.boxH > 150, '下一句：插圖留著，同一段影片不會再播，對話框是平常的大框', l);
    l = await goto(page, 7);
    ok(l.i === 7 && l.want === '' && l.cg === null && l.tex !== null, '劇本收掉的那一句：插圖收掉，立繪回來', l);
    await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').skip());
    await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue'), null, { timeout: 15000 }).catch(() => undefined);
  }
  await ctx.close();

  // 2. 設定裡關掉過場動畫：不放影片，那一句照舊是插圖
  ({ ctx, page } = await open(browser, view, { stars: ALL_STARS, tips: ALL_TIPS, cutscenes: false }, extra));
  await start(page, 'm1');
  l = await state(page);
  ok(l.i === 0 && !l.on && l.want === '', '設定關掉：第一句不放影片', l);
  l = await goto(page, 4);
  await page.waitForFunction(() => { const s = window.__sf.scene.getScene('SfDialogue'); return !!s.cg && s.cg.alpha >= 0.999; }, null, { timeout: 20000 }).catch(() => undefined);
  l = await state(page);
  ok(!l.on && l.want === '' && l.cg === 'cg_wake' && !l.strip, '設定關掉：撬開維修艙那一句只有插圖，對話框是平常的大框', l);
  await ctx.close();

  // 3. 影片抓不到（檔案沒了、網路斷了）：放棄影片，畫面退回插圖，對話照常
  ({ ctx, page } = await open(browser, view, { stars: ALL_STARS, tips: ALL_TIPS }, extra));
  await page.route('**/assets/starfall/video/*.mp4', (r) => r.abort());
  await start(page, 'm1');
  ok(await dropped(page), '影片抓不到：第一段放棄了');
  l = await state(page);
  ok(!l.strip && l.boxH > 150, '影片抓不到：對話框當場換回平常的大框', l);
  l = await goto(page, 4);
  ok(await dropped(page), '影片抓不到：第二段也放棄了');
  await page.waitForFunction(() => { const s = window.__sf.scene.getScene('SfDialogue'); return !!s.cg && s.cg.alpha >= 0.999; }, null, { timeout: 20000 }).catch(() => undefined);
  l = await state(page);
  ok(!l.on && l.cg === 'cg_wake', '影片抓不到：畫面是底下的插圖', l);
  l = await goto(page, 6);
  ok(l.i === 6 && l.tex === 'pt_bruno_shock', '影片抓不到：對話照常往下走', l);
  await ctx.close();
}

/**
 * App 版（Capacitor 包成的 iOS / Android App）：原生的外殼用假的代替，在瀏覽器裡把只有 App 裡才會跑的程式走一遍。
 * 假的外殼照 @capacitor/android 的 native-bridge.js 做：window.Capacitor.isNativePlatform() 是 true，
 * 有外掛的清單（PluginHeaders）和呼叫原生的兩個入口。原生儲存用一個物件代替，返回鍵由這裡觸發。
 * 檢查不到的：真的 WebView、真的原生儲存、系統的返回鍵、鎖橫向、螢幕常亮，那些要裝到手機上看。
 */
async function appCheck(browser) {
  const view = { w: 844, h: 390, dpr: 2, touch: true };
  const fakeNative = (seed) => {
    const listeners = {};
    const native = (window.__native = {
      store: seed,
      minimized: 0,
      calls: [],
      back: () => (listeners['App.backButton'] || []).forEach((cb) => cb({ canGoBack: false })),
    });
    window.__opened = [];
    window.open = (u) => (window.__opened.push(u), null);
    window.androidBridge = { postMessage() {} };
    const promise = (names) => names.map((name) => ({ name, rtype: 'promise' }));
    window.Capacitor = {
      isNativePlatform: () => true,
      getPlatform: () => 'android',
      PluginHeaders: [
        { name: 'Preferences', methods: promise(['configure', 'get', 'set', 'remove', 'clear', 'keys', 'migrate', 'removeOld']) },
        { name: 'App', methods: [{ name: 'addListener' }, { name: 'removeListener' }, ...promise(['minimizeApp', 'exitApp', 'getInfo', 'getState', 'getLaunchUrl', 'removeAllListeners'])] },
      ],
      async nativePromise(plugin, method, o) {
        native.calls.push(`${plugin}.${method}`);
        if (plugin === 'Preferences' && method === 'keys') return { keys: Object.keys(native.store) };
        if (plugin === 'Preferences' && method === 'get') return { value: o.key in native.store ? native.store[o.key] : null };
        if (plugin === 'Preferences' && method === 'set') native.store[o.key] = o.value;
        if (plugin === 'Preferences' && method === 'remove') delete native.store[o.key];
        if (plugin === 'App' && method === 'minimizeApp') native.minimized++;
        return undefined;
      },
      nativeCallback(plugin, method, o, cb) {
        native.calls.push(`${plugin}.${method}`);
        if (method === 'addListener') (listeners[`${plugin}.${o.eventName}`] ||= []).push(cb);
        return Promise.resolve(`cb${native.calls.length}`);
      },
    };
  };
  /** seed：原生儲存裡原本有的；local：WebView 的 localStorage 裡原本有的 */
  const openApp = async (seed, local) => {
    // 這裡不擋 service worker：要確認 App 版自己不會去註冊
    const ctx = await browser.newContext({ viewport: { width: view.w, height: view.h }, deviceScaleFactor: view.dpr, isMobile: true, hasTouch: true, serviceWorkers: 'allow' });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => ok(false, `程式錯誤：${e.message}`));
    await page.addInitScript({ content: `(${fakeNative.toString()})(${JSON.stringify(seed)});` });
    await page.addInitScript((s) => {
      for (const [k, v] of Object.entries(s)) localStorage.setItem(k, v);
    }, local);
    await page.goto(URL);
    await page.waitForFunction(() => window.__sf && window.__sf.scene.isActive('SfTitle'), null, { timeout: 120000 });
    await page.waitForTimeout(500);
    return { ctx, page };
  };
  const native = (page) => page.evaluate(() => ({ store: { ...window.__native.store }, minimized: window.__native.minimized, calls: window.__native.calls.slice() }));
  const local = (page, keys) => page.evaluate((keys) => Object.fromEntries(keys.map((k) => [k, localStorage.getItem(k)])), keys);
  const isActive = (page, key) => page.evaluate((key) => window.__sf.scene.isActive(key), key);
  /** 按一下返回鍵。兩下之間要隔開：連按只算一次 */
  const back = async (page) => {
    await page.waitForTimeout(450);
    await page.evaluate(() => window.__native.back());
    await page.waitForTimeout(500);
  };
  const texts = (page, scene) =>
    page.evaluate((scene) => {
      const out = [];
      const walk = (o) => {
        if (o.type === 'Text') out.push(o.text);
        if (o.list) o.list.forEach(walk);
      };
      window.__sf.scene.getScene(scene).children.list.forEach(walk);
      return out;
    }, scene);

  // 1. WebView 的 localStorage 被清掉了（iOS 空間不足時會這樣），原生儲存裡還有：開機時搬回來，而且是在遊戲讀存檔之前
  const save1 = JSON.stringify({ lang: 'en', sfx: 0, music: 0, fast: true, stars: { m1: 3 }, tips: ALL_TIPS });
  const save2 = JSON.stringify({ stars: { m1: 2, m2: 3 }, tips: ALL_TIPS, upgrades: {} });
  let { ctx, page } = await openApp({ starfall_save_v1: save1, starfall_save_v1_2: save2, starfall_slot: '2', starfall_errors_v1: 'SEED', other_app_key: 'x' }, {});
  let { button, press } = ui(page);
  let l = await local(page, ['starfall_save_v1', 'starfall_save_v1_2', 'starfall_slot', 'starfall_errors_v1', 'other_app_key']);
  ok(l.starfall_save_v1_2 === save2 && l.starfall_slot === '2' && JSON.parse(l.starfall_save_v1 ?? '{}').stars?.m1 === 3, '原生儲存裡的存檔、目前用的存檔欄位都搬回 localStorage 了', l);
  ok(l.starfall_errors_v1 !== 'SEED' && l.other_app_key === null, '不是存檔的東西（錯誤紀錄、別的名字）不搬', l);
  ok(!!(await button('SfTitle', 'Settings')) && !(await button('SfTitle', '設定')), '搬回來的時間在遊戲讀設定之前：介面是存檔裡的英文');
  const regs = await page.evaluate(async () => ('serviceWorker' in navigator ? (await navigator.serviceWorker.getRegistrations()).length : 0));
  ok(regs === 0, 'App 版不註冊離線快取（檔案本來就在手機裡）', { regs });
  await page.screenshot({ path: path.join(OUT, 'app-title.png') });

  // 2. 返回鍵：標題畫面沒有上一頁，把 App 縮到背景
  await back(page);
  let n = await native(page);
  ok(n.minimized === 1 && (await isActive(page, 'SfTitle')), '標題畫面按返回鍵：App 縮到背景，畫面不變', { minimized: n.minimized });

  // 3. 設定頁：沒有全螢幕的開關、沒有雲端登入；改設定會同步寫一份到原生儲存；返回鍵關掉這一頁
  await press('SfTitle', 'Settings');
  ok(await isActive(page, 'SfSettings'), '設定頁開了');
  await page.waitForTimeout(400);
  let t = await texts(page, 'SfSettings');
  ok(!t.some((s) => s.includes('Fullscreen')) && !t.some((s) => s.includes('Google')), 'App 版的設定頁沒有全螢幕開關和 Google 登入', t.filter((s) => /Fullscreen|Google/.test(s)));
  await page.screenshot({ path: path.join(OUT, 'app-settings.png') });
  await press('SfSettings', 'English');
  await page.waitForTimeout(600);
  n = await native(page);
  ok(JSON.parse(n.store.starfall_save_v1).lang === 'zh' && n.calls.includes('Preferences.set'), '在設定頁換了語言：新的設定也寫進原生儲存', { lang: JSON.parse(n.store.starfall_save_v1).lang });
  ok(n.store.starfall_errors_v1 === 'SEED', '錯誤紀錄不寫進原生儲存（原本那一筆沒被動到）');
  await back(page);
  n = await native(page);
  ok(!(await isActive(page, 'SfSettings')) && (await isActive(page, 'SfTitle')) && n.minimized === 1, '設定頁按返回鍵：關掉這一頁回標題，App 沒有縮到背景', { minimized: n.minimized });

  // 4. 戰鬥：劇情對話中按返回鍵不反應（不會因為誤觸跳過劇情）；戰場上按返回鍵開選單，再按一次關掉
  await page.evaluate(() => {
    const g = window.__sf;
    for (const k of ['SfTitle', 'SfDialogue', 'SfHud']) g.scene.stop(k);
    g.scene.start('SfBattle', { missionId: 'm1' });
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfDialogue'), null, { timeout: 60000 });
  await page.waitForTimeout(600);
  await back(page);
  let d = await page.evaluate(() => ({ on: window.__sf.scene.isActive('SfDialogue'), i: window.__sf.scene.getScene('SfDialogue').i }));
  ok(d.on && d.i === 0, '劇情對話中按返回鍵：對話還在、停在同一句', d);
  await page.evaluate(() => window.__sf.scene.getScene('SfDialogue').finish());
  await page.waitForFunction(() => !window.__sf.scene.isActive('SfDialogue') && window.__sf.scene.isActive('SfHud'), null, { timeout: 30000 });
  await idle(page);
  await page.waitForTimeout(600);
  const menu = () => page.evaluate(() => !!window.__sf.scene.getScene('SfHud').menuOpen);
  await back(page);
  ok(await menu(), '戰場上按返回鍵：打開選單');
  await page.screenshot({ path: path.join(OUT, 'app-battle-menu.png') });
  await back(page);
  ok(!(await menu()) && (await isActive(page, 'SfBattle')), '選單開著再按一次：關掉選單，回到戰場');

  // 5. 說明頁：開的是公開網站上的那一份（App 裡自己的頁面沒有網址列和返回鍵，開了關不掉）
  await page.evaluate(() => {
    const g = window.__sf;
    for (const k of ['SfBattle', 'SfDialogue', 'SfHud']) g.scene.stop(k);
    g.scene.start('SfTitle');
  });
  await page.waitForFunction(() => window.__sf.scene.isActive('SfTitle'), null, { timeout: 30000 });
  await page.waitForTimeout(600);
  await press('SfTitle', '設定');
  await page.waitForTimeout(400);
  await press('SfSettings', '製作名單');
  await page.waitForFunction(() => window.__sf.scene.isActive('SfCredits'), null, { timeout: 15000 }).catch(() => undefined);
  await page.waitForTimeout(400);
  await press('SfCredits', '授權全文');
  const opened = await page.evaluate(() => window.__opened.slice());
  ok(opened.length === 1 && opened[0] === 'https://chiangclawd.github.io/web-srpg/legal/starfall-licenses.html', '「授權全文」開的是公開網站的網址', opened);
  await back(page);
  ok(!(await isActive(page, 'SfCredits')) && (await isActive(page, 'SfSettings')), '製作名單按返回鍵：回到設定頁');
  await ctx.close();

  // 6. 反過來：localStorage 裡有存檔、原生儲存是空的（第一次裝有這個功能的版本）：開機時補一份過去，不覆蓋本來的
  const mine = JSON.stringify({ lang: 'zh', sfx: 0, music: 0, fast: true, stars: { m1: 3, m2: 1 }, tips: ALL_TIPS });
  ({ ctx, page } = await openApp({}, { starfall_save_v1: mine, starfall_errors_v1: '[]' }));
  ({ button, press } = ui(page));
  await page.waitForTimeout(400);
  n = await native(page);
  l = await local(page, ['starfall_save_v1']);
  ok(n.store.starfall_save_v1 === mine && l.starfall_save_v1 === mine, '原生儲存是空的：把 localStorage 裡的存檔補一份過去，本來的不動', { native: Object.keys(n.store) });
  ok(!('starfall_errors_v1' in n.store), '錯誤紀錄不補過去', Object.keys(n.store));
  ok(!!(await button('SfTitle', '設定')), '遊戲照 localStorage 裡的設定開起來（中文）');
  await ctx.close();
}

(async () => {
  const sections = { click: clickThrough, hangar: hangarCheck, big: bigMapCheck, pick: pickCheck, codex: codexCheck, challenge: challengeCheck, offline: offlineCheck, report: reportCheck, faces: facesCheck, video: videoCheck, privacy: privacyCheck, cg: cgCheck, dlc: dlcCheck, app: appCheck };
  for (const m of ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10', 'm11', 'm12']) sections[m] = (browser) => autoPlay(browser, m);
  const all = Object.keys(sections);
  const parted = Object.values(PARTS).flat();
  const stray = [...all.filter((k) => !parted.includes(k)), ...parted.filter((k, i) => !all.includes(k) || parted.indexOf(k) !== i)];
  if (stray.length) throw new Error(`PARTS 和實際的段落對不上：${stray.join(', ')}`);
  // PART=ui 跑其中一份（CI 用）；ONLY=big,m10 只跑指定的幾段（開發時用）；都沒設就全部跑
  const { PART, ONLY } = process.env;
  if (PART && !PARTS[PART]) throw new Error(`沒有 ${PART} 這一份，只有 ${Object.keys(PARTS).join(', ')}`);
  const only = PART ? PARTS[PART] : ONLY ? ONLY.split(',') : all;
  const unknown = only.filter((k) => !all.includes(k));
  if (unknown.length) throw new Error(`沒有這幾段：${unknown.join(', ')}（有的是 ${all.join(', ')}）`);
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const k of all) {
    if (!only.includes(k)) continue;
    const t = Date.now();
    await sections[k](browser);
    // 每一段花的時間：CI 的機器快慢差到兩倍，哪一段變慢了看這裡
    console.log(`     ── ${k}：${Math.round((Date.now() - t) / 1000)} 秒`);
  }
  await browser.close();
  console.log(failed ? `${failed} 個問題（截圖在 ${OUT}）` : `全部通過（截圖在 ${OUT}）`);
  process.exit(failed ? 1 : 0);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
