// 外傳「四號小隊」（收費 DLC，src/starfall/dlc/）：十二關，分四幕。
// - 資料沒寫錯：地圖、機體、落點、劇本的編號和說話的人都對得上，用到的圖都在；
// - 跟主線分開：不佔主線的任務數、星數、零件，主線的規則（隊長是凱）沒有被動到；
// - 打得過：每一關至少有一種機器人打法贏；
// - 接得上主線：外傳結尾引用的那幾句，跟主線第一、二關寫的一字不差。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { Battle } from '../../src/starfall/sim/Battle';
import { BOT_STYLES, aiTakeTurn, autoPlay } from '../../src/starfall/sim/ai';
import { TERRAIN } from '../../src/starfall/sim/terrain';
import { imageUrl, musicUrl } from '../../src/starfall/assets';
import { MISSIONS, battleTrack, findMission, missionAfter } from '../../src/starfall/data/missions';
import { FACES, SPEAKERS, STORY, portraitKey } from '../../src/starfall/data/story';
import type { Speaker } from '../../src/starfall/data/story';
import { UNITS } from '../../src/starfall/data/units';
import { partsEarned } from '../../src/starfall/data/upgrades';
import { SIDE_CHAPTERS, SIDE_MISSIONS, SIDE_STORY, SIDE_UNITS, isSideChapter, sideMissionOpen, sideOpen, withSideUnits } from '../../src/starfall/dlc';
import { winFeats } from '../../src/starfall/records';
import type { SpawnDef } from '../../src/starfall/sim/types';

const defs = withSideUnits(UNITS);

test('外傳：十二關分四幕、每幕三關，編號不跟主線撞', () => {
  assert.deepEqual(SIDE_MISSIONS.map((m) => m.id), ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8', 's9', 's10', 's11', 's12']);
  assert.equal(MISSIONS.length, 12);
  SIDE_MISSIONS.forEach((m, i) => {
    assert.ok(!MISSIONS.some((x) => x.id === m.id));
    assert.equal(m.chapter, SIDE_CHAPTERS[Math.floor(i / 3)], `${m.id} 應該在第 ${Math.floor(i / 3) + 1} 幕`);
    assert.ok(isSideChapter(m.chapter));
    assert.equal(findMission(m.id), m);
    // 前四關隊長是薇；她離開之後是奧科羅士官長的堡壘
    assert.equal(m.leader, i < 4 ? 'vey_lt' : 'bastion_s');
  });
  for (const m of MISSIONS) assert.ok(!isSideChapter(m.chapter));
  assert.equal(missionAfter('s1'), 's2');
  assert.equal(missionAfter('s4'), 's5', '幕和幕之間照樣接下去');
  assert.equal(missionAfter('s12'), null, '外傳最後一關後面沒有下一關');
  assert.equal(missionAfter('m12'), null, '主線最後一關不會接到外傳');
  assert.equal(missionAfter('m3'), 'm4');
  for (const id of Object.keys(SIDE_UNITS)) assert.ok(!(id in UNITS), `外傳的機體 ${id} 跟主線的撞名`);
});

test('外傳：第一章打完才開放；外傳的星不算零件', () => {
  assert.equal(sideOpen({}), false);
  assert.equal(sideOpen({ m1: 3, m2: 3 }), false);
  assert.equal(sideOpen({ m1: 1, m2: 1, m3: 1 }), true);
  // 其餘的一關一關開，跨幕也是
  assert.equal(sideMissionOpen(0, { m3: 1 }), true);
  assert.equal(sideMissionOpen(1, { m3: 1 }), false);
  assert.equal(sideMissionOpen(3, { m3: 1, s1: 1, s2: 1, s3: 2 }), true);
  assert.equal(sideMissionOpen(4, { m3: 1, s1: 1, s2: 1, s3: 2 }), false);
  assert.equal(sideMissionOpen(11, { m3: 1, s11: 1 }), true);
  assert.equal(sideMissionOpen(12, { m3: 1, s12: 3 }), false);
  const base = { m1: 3, m2: 3, m3: 3 };
  assert.equal(partsEarned({ ...base, ...Object.fromEntries(SIDE_MISSIONS.map((m) => [m.id, 3])) }), partsEarned(base));
});

test('外傳：地圖、機體和落點都沒寫錯，用到的圖都在', () => {
  for (const m of SIDE_MISSIONS) {
    const b = new Battle(m, defs);
    const spots = new Set<string>();
    const all = [...m.units, ...(m.events ?? []).flatMap((e) => e.spawn ?? [])];
    for (const s of all) {
      const def = defs[s.unit];
      assert.ok(def, `${m.id}：沒有 ${s.unit} 這種機體`);
      assert.ok(b.inMap(s.x, s.y), `${m.id}：${s.unit} 放在地圖外 (${s.x},${s.y})`);
      assert.ok(TERRAIN[b.terrainAt(s.x, s.y)].cost > 0, `${m.id}：${s.unit} 放在不能站的格子 (${s.x},${s.y})`);
      assert.ok(fs.existsSync(`public/assets/starfall/units/${def.sprite}.webp`), `${m.id}：${def.sprite} 的圖表不在`);
    }
    // 開場的單位不能疊在同一格（增援出場時會自己找旁邊的空位）
    for (const s of m.units) {
      const k = `${s.x},${s.y}`;
      assert.ok(!spots.has(k), `${m.id}：兩個單位疊在 (${k})`);
      spots.add(k);
    }
    assert.ok(b.leader(), `${m.id}：隊長機沒有上場`);
    if (m.win.type === 'reach' || m.win.type === 'hold') {
      for (const z of m.win.zone) assert.ok(b.inMap(z.x, z.y) && TERRAIN[b.terrainAt(z.x, z.y)].cost > 0, `${m.id}：目標區域有站不上去的格子`);
      assert.ok(m.units.some((u) => u.unit === m.win.who && u.side === 'player'), `${m.id}：要走到目標的那一台沒有上場`);
    }
    for (const tag of m.protect ?? []) assert.ok(m.units.some((u) => u.tag === tag), `${m.id}：保護目標 ${tag} 沒有上場`);
    assert.ok(fs.existsSync(`public/${musicUrl(battleTrack(m))}`), `${m.id}：配樂 ${battleTrack(m)} 不在`);
  }
});

test('外傳：劇本的編號、說話的人和表情都對得上', () => {
  const used = new Set<string>();
  for (const m of SIDE_MISSIONS) {
    for (const id of [m.intro, m.outro, ...(m.events ?? []).map((e) => e.say)]) {
      if (!id) continue;
      assert.ok(SIDE_STORY[id]?.length, `${m.id}：劇本裡沒有 ${id}`);
      used.add(id);
    }
    assert.ok(m.intro && m.outro, `${m.id}：開場和結尾都要有`);
  }
  for (const [id, lines] of Object.entries(SIDE_STORY)) {
    assert.ok(used.has(id), `${id} 沒有任何任務用到`);
    assert.ok(!(id in STORY), `${id} 跟主線的劇本撞名`);
    for (const l of lines) {
      assert.ok(SPEAKERS[l.who], `${id}：沒有 ${l.who} 這個人`);
      assert.ok(l.zh.trim() && l.en.trim(), `${id}：有一句少了中文或英文`);
      if (l.face) {
        assert.ok(FACES[l.who]?.includes(l.face), `${id}：${l.who} 沒有「${l.face}」這個表情`);
        assert.ok(fs.existsSync(`public/${imageUrl(portraitKey(l) as string)}`));
      }
      // 插圖只用外傳自己的（細節在 dlc-art.test.ts）
      assert.ok(!l.cg || l.cg.startsWith('dlc_cg_'), `${id}：用了主線的插圖 ${l.cg}`);
    }
  }
});

test('外傳：引用主線的那幾句，跟主線寫的一字不差', () => {
  const same = (a: { zh: string; en: string }, b: { zh: string; en: string }): void => assert.deepEqual([a.zh, a.en], [b.zh, b.en]);
  // 第六關結尾：C-7 的燈全亮（主線第五關結尾）
  same(SIDE_STORY.s6_outro.find((l) => l.zh.includes('歌聲回來了'))!, STORY.m5_outro.find((l) => l.zh.includes('歌聲回來了'))!);
  // 第九關結尾：無線電裡的那一句是主線第九關合唱說的
  same(SIDE_STORY.s9_outro.find((l) => l.who === 'radio')!, STORY.m9_outro.find((l) => l.who === 'chorus')!);
  // 第九關開場聽到的名字，是主線第九關艾可念的前三個
  assert.ok(STORY.m9_intro.some((l) => l.who === 'echo' && l.zh.includes('凱・洛文。布魯諾・鐸爾。薇・桑德。')));
  assert.ok(SIDE_STORY.s9_intro.some((l) => l.zh.includes('凱・洛文。布魯諾・鐸爾。薇・桑德。')));
  // 第八關：少校轉述他在主線第七關結尾對薇說的話
  assert.ok(STORY.m7_outro.some((l) => l.zh.includes('證明我錯了一半')) && SIDE_STORY.s8_intro.some((l) => l.who === 'hale' && l.zh.includes('證明我錯了一半')));
  // 第十二關：元帥的命令是主線第十二關結尾的那一句
  assert.ok(STORY.m12_outro.some((l) => l.who === 'varga' && l.zh.includes('全軍，槍口朝下。')) && SIDE_STORY.s12_outro.some((l) => l.who === 'varga' && l.zh.includes('全軍，槍口朝下。')));
  // 第五關的切口，主線第四關的人看到了
  assert.ok(STORY.m4_intro.some((l) => l.zh.includes('切口很整齊')) && SIDE_STORY.s5_outro.some((l) => l.zh.includes('切口很整齊')));
  const end = SIDE_STORY.s4_outro;
  const radio = STORY.m1_outro.find((l) => l.who === 'radio')!;
  const call = end.find((l) => l.who === 'radio')!;
  assert.deepEqual([call.zh, call.en], [radio.zh, radio.en]);
  const arrive = STORY.m2_t3[0];
  const last = end.filter((l) => l.who === 'vey').pop()!;
  assert.deepEqual([last.zh, last.en], [arrive.zh, arrive.en]);
  // 她在第二關結尾對凱說的話，外傳裡是對少校說的
  assert.ok(STORY.m2_outro.some((l) => l.zh.includes('我不對睡著的人開槍')));
  assert.ok(SIDE_STORY.s3_outro.some((l) => l.who === 'vey' && l.zh.includes('我不對睡著的人開槍')));
});

test('外傳：隊長是薇，她的座機被擊破就失敗；主線的隊長還是凱', () => {
  const b = new Battle(SIDE_MISSIONS[0], defs);
  b.start();
  assert.equal(b.leader()?.def.id, 'vey_lt');
  const foe = b.alive('enemy')[0];
  const vey = b.leader()!;
  vey.hp = 1;
  // 把她搬到敵人旁邊挨一下
  vey.x = foe.x - 1;
  vey.y = foe.y;
  b.endPlayerPhase();
  for (let ev = b.stepEnemy((bb, e) => aiTakeTurn(bb, e)); ev !== null && !b.result; ev = b.stepEnemy((bb, e) => aiTakeTurn(bb, e)));
  assert.equal(b.result, 'lose');
  assert.equal(new Battle(MISSIONS[0], defs).leader()?.def.id, 'kai');
});

test('外傳：部下的機體被擊破算損失（少一顆星），無人的機體不算', () => {
  // 堡壘和破門者各有一個人開；槍騎兵有兩台，機型上只寫「有人」，是誰寫在落點上
  assert.ok(SIDE_UNITS.lancer_s.manned && !SIDE_UNITS.lancer_s.pilot);
  assert.deepEqual([SIDE_UNITS.bastion_s.pilot, SIDE_UNITS.breacher_s.pilot], ['okoro', 'voss']);
  for (const id of ['carrier', 'medevac', 'thunderer_s', 'charge']) assert.ok(!SIDE_UNITS[id].manned && !SIDE_UNITS[id].pilot, `${id} 沒有人坐在裡面`);
  const b = new Battle(SIDE_MISSIONS[0], defs);
  b.start();
  const mate = b.alive('player').find((u) => u.def.id === 'lancer_s')!;
  const foe = b.alive('enemy').find((u) => u.def.id === 'worker')!;
  mate.hp = 1;
  mate.x = foe.x - 1;
  mate.y = foe.y;
  b.endPlayerPhase();
  for (let ev = b.stepEnemy((bb, e) => aiTakeTurn(bb, e)); ev !== null && !b.result; ev = b.stepEnemy((bb, e) => aiTakeTurn(bb, e)));
  assert.equal(mate.alive, false);
  assert.equal(b.lost, 1);
});

test('外傳：每一關至少有一種機器人打法打得過', () => {
  for (const m of SIDE_MISSIONS) {
    const results = BOT_STYLES.map((style) => autoPlay(new Battle(m, defs), 40, undefined, style));
    assert.ok(results.some((r) => r.result === 'win'), `${m.id} 四種打法都輸：${results.map((r) => `${r.result}@${r.turns}`).join(' ')}`);
  }
});

test('外傳：第四關的哨位不離開崗位，追兵只有一台', () => {
  const m = findMission('s4')!;
  const posts = m.units.filter((u) => (u.side ?? 'enemy') === 'enemy');
  // 哨戒砲本來就不會動；其餘的都要是 hold，玩家才能照射程規劃路線
  for (const u of posts) assert.ok(u.ai === 'hold' || defs[u.unit].move === 0, `${u.unit} 會離開崗位`);
  const late = (m.events ?? []).flatMap((e) => e.spawn ?? []);
  assert.deepEqual(late.map((u) => u.unit), ['breacher']);
  // 海爾少校只在無線電裡出現：他要活到主線第五關
  assert.ok(![...posts, ...late].some((u) => u.unit === 'hale'));
});

test('外傳：後八關的隊伍和主線對得上', () => {
  const mine = (id: string): string[] => findMission(id)!.units.filter((u) => u.side === 'player').map((u) => u.unit);
  // 薇離開之後不再上場；沃斯從第五關加入
  for (const m of SIDE_MISSIONS.slice(4)) {
    assert.ok(!mine(m.id).includes('vey_lt'), `${m.id}：薇已經走了`);
    assert.ok(mine(m.id).includes('breacher_s'), `${m.id}：沃斯的破門者要在`);
  }
  // 少校只在第八關跟小隊並肩作戰（主線第七關結尾他守隧道，第八關他已經上去了）
  assert.deepEqual(SIDE_MISSIONS.filter((m) => mine(m.id).includes('hale_s')).map((m) => m.id), ['s8']);
  // 沒有任何一關讓玩家打到海爾或元帥：他們在主線都還活著
  for (const m of SIDE_MISSIONS) {
    const foes = [...m.units, ...(m.events ?? []).flatMap((e) => e.spawn ?? [])].filter((u) => (u.side ?? 'enemy') === 'enemy').map((u) => u.unit);
    assert.ok(!foes.includes('hale') && !foes.includes('tribunal'), `${m.id} 不該出現海爾或元帥的座機`);
  }
  // 艾可借來的機群只在第四幕出現（主線後日談她才做得到）
  for (const m of SIDE_MISSIONS) {
    const drones = [...m.units, ...(m.events ?? []).flatMap((e) => e.spawn ?? [])].some((u) => u.side === 'player' && u.unit === 'sentry');
    if (drones) assert.equal(m.chapter, SIDE_CHAPTERS[3], `${m.id}`);
  }
});

test('外傳：小隊的機體都有駕駛，兩台槍騎兵一台是迪茨、一台是林', () => {
  const pilotOf = (s: SpawnDef): string | undefined => s.pilot ?? defs[s.unit].pilot;
  for (const m of SIDE_MISSIONS) {
    const all = [...m.units, ...(m.events ?? []).flatMap((e) => e.spawn ?? [])];
    const mine = all.filter((s) => s.side === 'player');
    for (const s of mine) {
      const d = defs[s.unit];
      if (!d.manned && !d.pilot) {
        assert.equal(s.pilot, undefined, `${m.id}：${s.unit} 沒有人坐在裡面，不該寫駕駛`);
        continue;
      }
      // 資訊卡和技能特寫要拿這個人的立繪
      const who = pilotOf(s);
      const pt = who ? SPEAKERS[who as Speaker]?.portrait : undefined;
      assert.ok(pt, `${m.id}：${s.unit} 沒有寫駕駛，或駕駛沒有立繪`);
      assert.ok(fs.existsSync(`public/${imageUrl(pt)}`), `${m.id}：${pt} 不在`);
    }
    assert.deepEqual(mine.filter((s) => s.unit === 'lancer_s').map(pilotOf), ['dietz', 'lin'], `${m.id}：兩台槍騎兵先迪茨、後林`);
    const crew = mine.map(pilotOf).filter(Boolean);
    assert.equal(new Set(crew).size, crew.length, `${m.id}：同一個人開了兩台`);
    // 敵方的制式機不寫駕駛：外傳沒有讓玩家打到有名字的人
    for (const s of all.filter((x) => x.side !== 'player')) assert.equal(pilotOf(s), undefined, `${m.id}：敵方的 ${s.unit} 不該有駕駛`);
    // 戰鬥裡每一台都帶著自己的駕駛
    const b = new Battle(m, defs);
    assert.deepEqual(b.units.filter((u) => u.side === 'player').map((u) => u.pilot), m.units.filter((s) => s.side === 'player').map(pilotOf), m.id);
  }
  const crewOf = (id: string): (string | undefined)[] => findMission(id)!.units.filter((s) => s.side === 'player').map(pilotOf).filter(Boolean).sort();
  assert.deepEqual(crewOf('s1'), ['dietz', 'lin', 'okoro', 'vey']);
  assert.deepEqual(crewOf('s5'), ['dietz', 'lin', 'okoro', 'voss'], '薇走了，沃斯來了');
  assert.deepEqual(crewOf('s8'), ['dietz', 'hale', 'lin', 'okoro', 'voss']);
  assert.deepEqual(crewOf('s12'), ['dietz', 'lin', 'okoro', 'voss'], '借來的雷霆沒有人坐在裡面');
  // 主線的機體照舊：駕駛就是機型定義的那一位
  assert.deepEqual(new Battle(MISSIONS[0], defs).units.filter((u) => u.side === 'player').map((u) => u.pilot), ['kai', 'bruno', 'echo']);
  // 中斷再接回來，還是同一個人
  const b = new Battle(SIDE_MISSIONS[0], defs);
  b.start();
  const back = Battle.restore(SIDE_MISSIONS[0], defs, JSON.parse(JSON.stringify(b.snapshot())));
  assert.ok(back);
  assert.deepEqual(back.units.map((u) => u.pilot), b.units.map((u) => u.pilot));
});

test('外傳：過關成就照駕駛算；載具、砲塔和借來的砲不算艾可借的機群', () => {
  const won = (id: string): Battle => {
    const b = new Battle(findMission(id)!, defs);
    b.result = 'win';
    b.turn = 99;
    return b;
  };
  // 第二關：爆破載具活著過關，不是「有借有還」；小隊四台都滿耐久才是「完好歸隊」
  const a = won('s2');
  assert.deepEqual(winFeats(a), ['fullhp']);
  a.units.find((u) => u.pilot === 'lin')!.hp -= 1;
  assert.deepEqual(winFeats(a), [], '部下的機體受了傷就不算完好歸隊');
  // 第九關：我方的砲塔是議會軍的
  assert.ok(won('s9').units.some((u) => u.side === 'player' && u.def.id === 'turret'));
  assert.ok(!winFeats(won('s9')).includes('drones'));
  // 第十二關：艾可帶來的兩台哨兵才算，借來的雷霆不算
  const c = won('s12');
  assert.ok(winFeats(c).includes('drones') && winFeats(c).includes('fullhp'));
  const gun = c.units.find((u) => u.def.id === 'thunderer_s')!;
  gun.alive = false;
  gun.hp = 0;
  assert.ok(winFeats(c).includes('drones') && winFeats(c).includes('fullhp'), '借來的砲倒了，兩個成就都不受影響');
  const s = c.units.find((u) => u.side === 'player' && u.def.id === 'sentry')!;
  s.alive = false;
  s.hp = 0;
  assert.ok(!winFeats(c).includes('drones') && winFeats(c).includes('fullhp'), '機群倒了不影響完好歸隊');
});
