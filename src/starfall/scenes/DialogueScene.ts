// 對話演出：立繪 + 對話框，逐字顯示；點一下顯示整句 / 下一句，右上角可以跳過。
// 劇本標了的句子會換成全螢幕插圖，或播一段過場動畫。動畫和插圖是接著用的：影片鋪在插圖上面，播完淡出、接到那張插圖
// （播不了的時候看到的就是插圖）
import Phaser from 'phaser';
import { COL, VIEW_H, addText, setupCamera, uiZoom, viewW } from '../config';
import { imageUrl, videoSoundUrl, videoUrl } from '../assets';
import { music, playClip, sfx } from '../audio';
import { L, T } from '../i18n';
import { CG_FOCUS, SPEAKERS, cgAt, cgKeys, cgLeaves, closingCg, portraitKey, videoAt } from '../data/story';
import type { Line } from '../data/story';
import { save } from '../save';
import { Button, drawPanel } from '../view/ui';

/** 影片等多久（真實時間，毫秒）還沒開始播就放棄 */
const VIDEO_WAIT = 4000;
/** 影片交給底下的插圖：淡出多久（毫秒） */
const HAND_OVER = 900;
/** 換句的時候收掉影片：淡出多久（毫秒） */
const DROP_FADE = 400;
/** 這一句有影片要播的時候，插圖晚這麼久才開始淡入：影片通常在這之前就蓋上來了，插圖不會搶先露出來 */
const CG_WAIT = 400;

let h264: boolean | null = null;
/**
 * 這個瀏覽器播不播得了我們的影片（H.264 的 MP4）。要先問：播不了的時候 Phaser 不會載入、也不會發任何事件，
 * 影片物件就一直空在那裡。問一次記起來。
 */
function canPlayVideo(): boolean {
  if (h264 === null) {
    const v = document.createElement('video');
    h264 = typeof v.canPlayType === 'function' && v.canPlayType('video/mp4; codecs="avc1.640028"') !== '';
  }
  return h264;
}

export class DialogueScene extends Phaser.Scene {
  private lines: Line[] = [];
  private onDone: () => void = () => undefined;
  private i = 0;
  private text!: Phaser.GameObjects.Text;
  private nameText!: Phaser.GameObjects.Text;
  private namePlate!: Phaser.GameObjects.Graphics;
  /** 對話框的底板和右下角的「點一下繼續」：每一句照有沒有過場動畫重排（show） */
  private panel!: Phaser.GameObjects.Graphics;
  private hint!: Phaser.GameObjects.Text;
  private portrait: Phaser.GameObjects.Image | null = null;
  /** 現在畫面上的立繪是誰的：同一個人接著說話時只換表情，不重新滑進來 */
  private portraitWho = '';
  /** 畫面上那張全螢幕插圖；cgKey 是劇本這一句要的那一張（圖還沒載好時兩個會不一樣） */
  private cg: Phaser.GameObjects.Image | null = null;
  private cgKey = '';
  /**
   * 畫面上那一段過場動畫（影片）；videoKey 是劇本這一句要的那一段。
   * 影片播不了、或設定裡關掉了，video 是 null：畫面就是底下的插圖（那一句沒有插圖就是平常的樣子）
   */
  private video: Phaser.GameObjects.Video | null = null;
  private videoKey = '';
  /** 影片播完了、停在最後一格。底下有插圖就交給插圖（settle）；沒有就一直停著 */
  private videoOver = false;
  /** 重排（視窗比例變了）的時候正在畫面上的那一段：不重播，留底下的插圖 */
  private videoSeen = '';
  private videoSound: ((fade?: number) => void) | null = null;
  /** 取消「等太久就放棄」的計時 */
  private videoWatch: (() => void) | null = null;
  /** 這一句的對話框是不是縮成字幕的樣子（過場動畫在播）。瀏覽器檢查會看 */
  strip = false;
  /** 對話框現在的左上角和大小（layout 算的） */
  private box = { x: 0, y: 0, w: 0, h: 0 };
  /** 視窗比例變了、從中間接著播 */
  private resumed = false;
  private full = '';
  private shown = 0;
  private timer: Phaser.Time.TimerEvent | null = null;
  private w = 1280;
  private boxH = 170;
  private boxW = 900;

  constructor() {
    super('SfDialogue');
  }

  init(data: { lines: Line[]; onDone: () => void; at?: number }): void {
    this.lines = data.lines;
    this.onDone = data.onDone;
    this.i = Phaser.Math.Clamp(data.at ?? 0, 0, Math.max(0, data.lines.length - 1));
    this.portrait = null;
    this.portraitWho = '';
    this.cg = null;
    this.cgKey = '';
    this.video = null;
    this.videoKey = '';
    this.videoOver = false;
    this.videoSound = null;
    this.videoWatch = null;
    this.videoSeen = data.at !== undefined ? videoAt(data.lines, this.i) : '';
    this.resumed = data.at !== undefined;
    this.timer = null;
  }

  create(): void {
    setupCamera(this);
    this.scene.bringToTop();
    this.w = viewW(this);
    const z = uiZoom();
    this.boxH = 150 * Math.min(z, 1.25) + 20;
    this.boxW = Math.min(this.w - 60, 1040);
    const dim = this.add.rectangle(this.w / 2, VIEW_H / 2, this.w, VIEW_H, 0x02060c, 0.55).setInteractive();
    dim.on('pointerup', () => this.advance());
    // 底板、名牌、字和提示的位置每一句都會重排（show），這裡只先建出來
    this.panel = this.add.graphics().setDepth(2);
    this.namePlate = this.add.graphics().setDepth(3);
    this.nameText = addText(this, 0, 0, '', { size: 20, strokeW: 0 }).setOrigin(0, 0.5).setDepth(4);
    this.text = addText(this, 0, 0, '', { size: 21, strokeW: 0, bold: false, wrap: this.boxW - 60, lineSpacing: 8 }).setDepth(4);
    this.hint = addText(this, 0, 0, `▼ ${T('tapNext')}`, { size: 13, strokeW: 0, color: COL.dim }).setOrigin(1, 1).setDepth(4);
    const skip = new Button(this, this.w - 16 - 55 * z, 14 + 24 * z, 110, 46, T('skip'), () => this.skip(), { color: 0x8fb0c8 });
    skip.setScale(z).setDepth(5);
    this.input.keyboard?.on('keydown-SPACE', () => this.advance());
    this.input.keyboard?.on('keydown-ENTER', () => this.advance());
    this.input.keyboard?.on('keydown-ESC', () => this.skip());
    // 這個場景不管怎麼結束，影片的聲音都要停
    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.dropVideo());
    // 表情差分和全螢幕插圖用到才載入（開機只載平常的立繪和結局圖）。
    // 還沒載好的那幾句：表情先用平常的那一張，插圖先不鋪；載好了就換上
    const need = new Set<string>();
    for (const l of this.lines) {
      const k = portraitKey(l);
      if (k && !this.textures.exists(k)) need.add(k);
    }
    for (const k of cgKeys(this.lines)) if (!this.textures.exists(k)) need.add(k);
    if (need.size) {
      for (const k of need) this.load.image(k, imageUrl(k));
      this.load.on(Phaser.Loader.Events.FILE_COMPLETE, (key: string) => {
        if (this.portrait && key === portraitKey(this.lines[this.i])) this.portrait.setTexture(key);
        if (key === this.cgKey) {
          this.syncCg(false);
          // 影片已經播完、在等這張圖
          this.settle();
        }
      });
      this.load.start();
    }
    // 從中間接著播（視窗比例變了重排）：畫面上本來有的全螢幕插圖直接鋪回去，不用淡入
    if (this.resumed) this.syncCg(true);
    this.show();
  }

  /** 視窗比例變了：照新的寬度重排，停在同一句 */
  resized(): void {
    this.scene.restart({ lines: this.lines, onDone: this.onDone, at: this.i });
  }

  private show(): void {
    const line = this.lines[this.i];
    const sp = SPEAKERS[line.who];
    // 先看影片：這一句有影片要播的話，插圖晚一點才淡入（syncCg）
    this.syncVideo();
    this.syncCg(false);
    if (line.music) music(line.music);
    // 旁白用淡色斜體，跟角色說的話區分
    const narr = line.who === 'sys';
    this.text.setColor(narr ? COL.dim : COL.text).setFontStyle(narr ? 'italic' : 'normal');
    // 先排好整句的換行，再逐字顯示，字才不會打到一半跳行
    this.text.setText(L(line));
    this.full = this.text.getWrappedText(L(line)).join('\n');
    this.shown = 0;
    const name = L(sp.name);
    this.nameText.setText(name).setColor(`#${sp.color.toString(16).padStart(6, '0')}`);
    this.layout();
    const { x: x0, y: y0 } = this.box;
    // 立繪：從對話框上緣往上長，換人說話時淡入。這一句有指定表情、圖也載好了就用那一張
    const want = portraitKey(line);
    const key = want && this.textures.exists(want) ? want : sp.portrait;
    // 有全螢幕插圖或過場動畫時不放立繪：人物已經在畫面裡了，名牌就夠分辨誰在說話
    const covered = !!this.cgKey || !!this.video;
    if (key && !covered && this.portrait && this.portraitWho === line.who) {
      // 同一個人接著說：表情差分跟原圖一樣大、身體一模一樣，原地換圖就只有臉在變
      this.portrait.setTexture(key);
    } else {
      this.portrait?.destroy();
      this.portrait = null;
      this.portraitWho = '';
      if (key && !covered) {
        const im = this.add.image(x0 + 150, y0 + 6, key).setOrigin(0.5, 1).setDepth(1);
        im.setScale(Math.min(430, y0 - 20) / im.height);
        im.setAlpha(0);
        this.tweens.add({ targets: im, alpha: 1, x: { from: x0 + 130, to: x0 + 150 }, duration: 180 });
        this.portrait = im;
        this.portraitWho = line.who;
      }
    }
    this.text.setText('');
    this.timer?.remove();
    this.timer = this.time.addEvent({
      delay: 22,
      loop: true,
      callback: () => {
        this.shown = Math.min(this.full.length, this.shown + 1);
        this.text.setText(this.full.slice(0, this.shown));
        if (this.shown % 3 === 0 && !narr) sfx('talk');
        if (this.shown >= this.full.length) this.timer?.remove();
      },
    });
  }

  /**
   * 對話框、名牌、字和「點一下繼續」排在哪裡。過場動畫在播的時候縮成一條字幕：只比字高一點、寬度跟著字數、半透明、置中
   * （平常的大框會蓋掉畫面下面將近三分之一，影片底下一句短短的旁白不需要那麼大）。
   * 每一句開始時排一次；影片播不了、放棄的時候再排一次，當場換回平常的大框。
   */
  private layout(): void {
    const line = this.lines[this.i];
    const sp = SPEAKERS[line.who];
    // 量整句的大小，量完把已經顯示的那幾個字放回去
    this.text.setText(this.full);
    const tw = this.text.width;
    const th = this.text.height;
    this.text.setText(this.full.slice(0, this.shown));
    const strip = !!this.video;
    // 字幕條的字是置中的：兩邊各留得下右下角那個提示的寬度，句尾才不會跟它疊在一起
    const side = Math.max(130, this.hint.width + 34);
    const w = strip ? Phaser.Math.Clamp(tw + side * 2, Math.min(460, this.boxW), this.boxW) : this.boxW;
    const h = strip ? th + 30 : this.boxH;
    const x = (this.w - w) / 2;
    const y = VIEW_H - h - (strip ? 10 : 14);
    this.strip = strip;
    this.box = { x, y, w, h };
    this.panel.clear();
    drawPanel(this.panel, x, y, w, h, strip ? { alpha: 0.72, cut: 10 } : { alpha: 0.95, cut: 16 });
    this.text.setPosition(strip ? (this.w - tw) / 2 : x + 30, y + (strip ? 15 : 30));
    this.hint.setPosition(x + w - (strip ? 14 : 20), y + h - (strip ? 8 : 12));
    this.nameText.setPosition(x + 34, y - 4);
    this.namePlate.clear();
    if (this.nameText.text) drawPanel(this.namePlate, x + 18, y - 22, this.nameText.width + 34, 36, { fill: 0x0a1626, alpha: 1, line: sp.color, cut: 8 });
  }

  /**
   * 全螢幕插圖：鋪在暗幕上面、對話框下面。照劇本這一句該有的那一張鋪上、換掉或收掉（cgAt）。
   * 圖還沒載好就先維持原樣，載好了（FILE_COMPLETE）再來一次。
   */
  private syncCg(instant: boolean): void {
    const want = cgAt(this.lines, this.i);
    this.cgKey = want;
    if (want === (this.cg?.texture.key ?? '')) return;
    if (want && !this.textures.exists(want)) return;
    const old = this.cg;
    this.cg = null;
    if (want) {
      const im = this.add.image(this.w / 2, VIEW_H / 2, want).setDepth(0.5);
      im.setScale(Math.max(this.w / im.width, VIEW_H / im.height));
      // 比畫面高的時候（寬螢幕）上下要裁：照 CG_FOCUS 決定留哪一段
      im.y += (0.5 - (CG_FOCUS[want] ?? 0.5)) * (im.displayHeight - VIEW_H);
      this.cg = im;
      if (instant) old?.destroy();
      else {
        im.setAlpha(0);
        this.tweens.add({ targets: im, alpha: 1, duration: 900, delay: this.video ? CG_WAIT : 0, onComplete: () => old?.destroy() });
      }
    } else if (old) {
      if (instant) old.destroy();
      // 這一句換成過場動畫（插圖收掉、影片接上）：等影片蓋上來再淡，中間才不會露出底下的戰場
      else this.tweens.add({ targets: old, alpha: 0, duration: 500, delay: this.video ? CG_WAIT : 0, onComplete: () => old.destroy() });
    }
  }

  /**
   * 過場動畫：照劇本這一句該有的那一段播、換掉或收掉（videoAt）。鋪在插圖上面，播完交給底下的插圖（handOver）；
   * 底下沒有插圖就停在最後一格。
   * 影片沒有聲音軌（手機才肯不經點擊就播），聲音是另一個檔，走音效的音量。
   * 瀏覽器不支援這種影片就不播；四秒內沒有開始播也放棄。放棄的那一段不再試，畫面就是底下的插圖。
   */
  private syncVideo(): void {
    const want = save().cutscenes ? videoAt(this.lines, this.i) : '';
    if (want === this.videoKey) return;
    // 換句的時候是淡出：底下的插圖要留的話就露出來，要收的話兩個一起淡掉
    this.dropVideo(true);
    this.videoKey = want;
    if (!want || want === this.videoSeen || !canPlayVideo()) return;
    const v = this.add.video(this.w / 2, VIEW_H / 2).setDepth(0.6).setAlpha(0);
    this.video = v;
    const fail = (): void => {
      if (this.video !== v) return;
      this.dropVideo();
      // 這一句的對話框已經排成字幕了：換回平常的大框
      if (this.strip) this.layout();
    };
    v.once(Phaser.GameObjects.Events.VIDEO_ERROR, fail);
    v.once(Phaser.GameObjects.Events.VIDEO_UNSUPPORTED, fail);
    v.once(Phaser.GameObjects.Events.VIDEO_LOCKED, fail);
    v.once(Phaser.GameObjects.Events.VIDEO_COMPLETE, () => {
      if (this.video !== v) return;
      this.videoOver = true;
      this.settle();
    });
    v.once(Phaser.GameObjects.Events.VIDEO_CREATED, (_v: unknown, width: number, height: number) => {
      // 跟插圖一樣鋪滿畫面；比畫面高的時候照 CG_FOCUS 決定留哪一段
      v.setScale(Math.max(this.w / width, VIEW_H / height));
      v.y = VIEW_H / 2 + (0.5 - (CG_FOCUS[want] ?? 0.5)) * (v.displayHeight - VIEW_H);
    });
    // 開始播了才淡入、才放聲音。第一格畫出來的時候 Phaser 發的是 VIDEO_PLAY（瀏覽器有 requestVideoFrameCallback 的時候），
    // 舊的路徑發的是 VIDEO_PLAYING：兩個都接，先來的算
    let started = false;
    const begin = (): void => {
      if (started || this.video !== v) return;
      started = true;
      this.tweens.add({ targets: v, alpha: 1, duration: 250 });
      this.videoSound = playClip(videoSoundUrl(want), () => v.getCurrentTime());
    };
    v.once(Phaser.GameObjects.Events.VIDEO_PLAY, begin);
    v.once(Phaser.GameObjects.Events.VIDEO_PLAYING, begin);
    v.loadURL(videoUrl(want), true);
    v.play(false);
    // 用真實時間算，不用場景的時鐘：畫面更新慢的機器上遊戲時鐘跟著變慢，四秒會拖成幾十秒
    const timer = window.setTimeout(() => {
      if (!started) fail();
    }, VIDEO_WAIT);
    this.videoWatch = () => window.clearTimeout(timer);
  }

  /** 影片播完了、底下的插圖也在畫面上：交給插圖。兩個條件哪一個後到，就由哪一邊來叫 */
  private settle(): void {
    if (this.videoOver && this.cgUnder()) this.handOver();
  }

  /** 影片底下是不是墊著劇本這一句要的那張插圖（圖還沒載好的時候不算） */
  private cgUnder(): boolean {
    return !!this.cgKey && this.cg?.texture.key === this.cgKey;
  }

  /**
   * 過場動畫交給底下的插圖：影片淡出，插圖露出來，之後的句子就是平常有插圖的樣子。videoKey 留著，同一段不會再播一次。
   * 影片播完的時候自己交（settle）；還在播、玩家就要翻到把插圖收掉的那一句，也先交（advance）。
   * 這一句的對話框維持字幕的樣子，下一句才換回大框：畫面在變的時候，框不要跟著跳。
   */
  private handOver(): void {
    const v = this.video;
    if (!v) return;
    this.videoWatch?.();
    this.videoWatch = null;
    // 播完的時候聲音本來就結束了；提早交的話，聲音跟著畫面一起收
    this.videoSound?.(HAND_OVER);
    this.videoSound = null;
    this.videoOver = false;
    this.video = null;
    this.tweens.add({ targets: v, alpha: 0, duration: HAND_OVER, onComplete: () => v.destroy() });
  }

  /** 收掉影片和它的聲音。fade：淡出（換句的時候）；不然是當場拿掉（播不了、對話結束） */
  private dropVideo(fade = false): void {
    this.videoWatch?.();
    this.videoWatch = null;
    this.videoSound?.(fade ? DROP_FADE : 0);
    this.videoSound = null;
    this.videoOver = false;
    const v = this.video;
    this.video = null;
    if (!v) return;
    if (fade && v.alpha > 0) this.tweens.add({ targets: v, alpha: 0, duration: DROP_FADE, onComplete: () => v.destroy() });
    else v.destroy();
  }

  private advance(): void {
    if (this.shown < this.full.length) {
      this.shown = this.full.length;
      this.text.setText(this.full);
      this.timer?.remove();
      return;
    }
    // 影片還在播，下一句就要把底下那張插圖收掉或換掉：先交給插圖、停在這一句，再點一下才翻。
    // 這樣不管玩家點得多快，動畫後面的那張插圖都會露一次面
    if (this.video && this.video.alpha > 0 && this.cgUnder() && cgLeaves(this.lines, this.i)) {
      this.handOver();
      return;
    }
    this.i++;
    if (this.i >= this.lines.length) this.finish();
    else this.show();
  }

  /** 還沒播到的句子裡最後一次換音樂（跳過時照樣要換，不然結局會配著戰鬥音樂） */
  private pendingMusic(from: number, to: number): void {
    const m = this.lines
      .slice(from, to)
      .map((l) => l.music)
      .filter((k) => !!k)
      .pop();
    if (m) music(m);
  }

  /** 跳過：後面還有留到最後的全螢幕插圖就先跳到那一句（結局圖不該被一鍵略過），沒有才直接結束 */
  private skip(): void {
    const next = closingCg(this.lines, this.i);
    if (next < 0) return this.finish();
    this.pendingMusic(this.i + 1, next);
    this.i = next;
    this.show();
  }

  private finish(): void {
    this.pendingMusic(this.i + 1, this.lines.length);
    this.timer?.remove();
    this.dropVideo();
    const done = this.onDone;
    this.scene.stop();
    done();
  }
}
