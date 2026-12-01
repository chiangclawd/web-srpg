// 載入素材（3D 單位圖表、立繪、背景）並產生程序繪圖的紋理
import Phaser from 'phaser';
import { COL, VIEW_H, addText, setupCamera, viewW } from '../config';
import { imageUrl } from '../assets';
import { SIDE_PORTRAITS } from '../dlc';
import { T } from '../i18n';
import { loadFonts } from '../fonts';
import { PLAYER_SHEETS, loadSheets, makeAnims } from '../view/sheets';
import { TILE_ATLAS, makeTextures } from '../view/textures';

export class BootScene extends Phaser.Scene {
  constructor() {
    super('SfBoot');
  }

  preload(): void {
    setupCamera(this);
    const w = viewW(this);
    // 字型跟素材一起載；載入畫面的標題等字型好了才畫（先畫的話會是系統字型，等一下又跳成另一種）
    void loadFonts().then(() => {
      if (this.scene.isActive()) addText(this, w / 2, VIEW_H / 2 - 40, T('title'), { size: 44, strokeW: 0, color: COL.cyan }).setOrigin(0.5);
    });
    const g = this.add.graphics();
    const bw = 360;
    this.load.on('progress', (k: number) => {
      g.clear();
      g.lineStyle(2, COL.lineDim, 1).strokeRect(w / 2 - bw / 2, VIEW_H / 2 + 20, bw, 12);
      g.fillStyle(COL.line, 1).fillRect(w / 2 - bw / 2 + 2, VIEW_H / 2 + 22, (bw - 4) * k, 8);
    });
    loadSheets(this, PLAYER_SHEETS);
    // 地塊：Blender 渲染的一整張圖（scripts/art/tiles）
    this.load.atlas(TILE_ATLAS, 'assets/starfall/tiles.webp', 'assets/starfall/tiles.json');
    for (const p of ['kai', 'bruno', 'vey', 'echo', 'cantor', 'sparrow', 'hale', 'tomas', 'varga']) this.load.image(`pt_${p}`, `assets/starfall/pt_${p}.webp`);
    // 外傳的立繪：這一份建置有帶 DLC 才有（沒帶的話清單是空的，檔案也不在）
    for (const k of SIDE_PORTRAITS) this.load.image(k, imageUrl(k));
    for (const b of ['bg_ice', 'bg_hull', 'bg_bay', 'bg_reactor', 'bg_field', 'cg_ending', 'title']) this.load.image(b, `assets/starfall/${b}.webp`);
  }

  create(): void {
    makeTextures(this);
    makeAnims(this);
    // 字型好了才進標題：畫面上的字是畫在 canvas 上的，畫的當下沒有字型就會一直是系統字型
    void loadFonts().then(() => this.scene.start('SfTitle'));
  }
}
