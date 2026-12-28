import { Container, Graphics, Sprite, type Texture } from "pixi.js";
import { getGameContent } from "@/content/gameContent.js";
import { GRID_TILE_SIZE } from "@/content/gridConstants.js";
import type { BaseSentrySnapshot, TowerSnapshot } from "@/sim/SimulationSnapshot.js";
import { colorToNumber, type GlowTextures } from "./glowTextures.js";
import { MotionTrack } from "./interpolation.js";
import type { ThemeTextureSet, TowerFrameSet } from "./themeTextures.js";

const towerSpriteSize = GRID_TILE_SIZE * 0.75;
const sentrySpriteSize = GRID_TILE_SIZE * 0.5;
const pipSilver = 0xc0c0c0;
const pipGold = 0xffd84d;
const pipGoldFirstIndex = 3;
const muzzleFlashSeconds = 0.09;
const towerBarWidth = 28;

// Frame of a one-shot fire animation `elapsed` seconds after it started, or the
// rest frame once it has played out.
function fireFrame(frames: TowerFrameSet | undefined, elapsed: number): number {
  if (!frames || frames.duration <= 0 || frames.frames.length === 0) return 0;
  if (elapsed >= frames.duration) return 0;
  return Math.floor((elapsed / frames.duration) * frames.frames.length);
}

class FiringSprite {
  readonly sprite = new Sprite();
  readonly flash: Sprite;
  readonly track: MotionTrack;
  private readonly dotTexture: Texture;
  private animationElapsed = Number.POSITIVE_INFINITY;
  private flashLife = 0;
  private lastFireAnimTime = 0;
  seenAt = 0;

  constructor(parent: Container, flashParent: Container, glow: GlowTextures, x: number, y: number, angle: number) {
    this.sprite.anchor.set(0.5);
    parent.addChild(this.sprite);
    this.dotTexture = glow.softDot;
    this.flash = new Sprite(glow.glow);
    this.flash.anchor.set(0.5);
    this.flash.blendMode = "add";
    this.flash.visible = false;
    flashParent.addChild(this.flash);
    this.track = new MotionTrack(x, y, angle);
  }

  // Starts the fire animation and muzzle flash when the worker stamps a new shot.
  noteFire(fireAnimTime: number): void {
    if (fireAnimTime > 0 && fireAnimTime !== this.lastFireAnimTime) {
      this.lastFireAnimTime = fireAnimTime;
      this.animationElapsed = 0;
      this.flashLife = muzzleFlashSeconds;
    }
  }

  draw(frames: TowerFrameSet | undefined, size: number, blend: number, animDt: number, color: number): void {
    const texture = frames?.frames[fireFrame(frames, this.animationElapsed)];
    // A type the theme has no art for draws a tinted dot. The texture goes on before
    // the scale is computed from its width.
    const drawnTexture = texture ?? this.dotTexture;
    if (this.sprite.texture !== drawnTexture) this.sprite.texture = drawnTexture;
    this.sprite.tint = texture ? 0xffffff : color;
    const x = this.track.x(blend);
    const y = this.track.y(blend);
    const angle = this.track.angle(blend);
    this.sprite.position.set(x, y);
    this.sprite.rotation = angle;
    this.sprite.scale.set(size / this.sprite.texture.width);

    if (this.flashLife > 0) {
      const reach = size * 0.5;
      this.flash.visible = true;
      this.flash.position.set(x + Math.cos(angle) * reach, y + Math.sin(angle) * reach);
      this.flash.tint = color;
      this.flash.alpha = 0.7 * (this.flashLife / muzzleFlashSeconds);
      this.flash.scale.set((size * 0.55) / 64);
    } else {
      this.flash.visible = false;
    }
    // Aged after the draw: at 8x one step is longer than the whole flash.
    this.animationElapsed += animDt;
    this.flashLife -= animDt;
  }

  destroy(): void {
    this.sprite.destroy();
    this.flash.destroy();
  }
}

// Towers and the base sentries: sprite with interpolated barrel rotation, the fire
// animation and a muzzle flash per shot, level pips, and a bar while damaged.
export class TowerSpriteLayer {
  readonly bodies = new Container();
  readonly flashes = new Container();
  readonly marks = new Graphics();
  private towers = new Map<string, FiringSprite>();
  private sentries: FiringSprite[] = [];
  private latestTowers: TowerSnapshot[] = [];
  private latestSentries: BaseSentrySnapshot[] = [];
  private baseLevel = 1;
  private baseCenter: { x: number; y: number } | null = null;
  private generation = 0;

  constructor(
    private textures: ThemeTextureSet,
    private glow: GlowTextures,
  ) {}

  setTextures(textures: ThemeTextureSet): void {
    this.textures = textures;
  }

  ingest(
    towers: TowerSnapshot[],
    sentries: BaseSentrySnapshot[],
    baseLevel: number,
    baseCenter: { x: number; y: number } | null,
  ): void {
    this.generation++;
    this.latestTowers = towers;
    this.latestSentries = sentries;
    this.baseLevel = baseLevel;
    this.baseCenter = baseCenter;
    for (const tower of towers) {
      let visual = this.towers.get(tower.id);
      if (!visual) {
        visual = new FiringSprite(this.bodies, this.flashes, this.glow, tower.x, tower.y, tower.angle || 0);
        this.towers.set(tower.id, visual);
      } else {
        visual.track.push(tower.x, tower.y, tower.angle || 0);
      }
      visual.noteFire(tower.fireAnimTime);
      visual.seenAt = this.generation;
    }
    for (const [towerId, visual] of this.towers) {
      if (visual.seenAt === this.generation) continue;
      visual.destroy();
      this.towers.delete(towerId);
    }
    while (this.sentries.length < sentries.length) {
      const sentry = sentries[this.sentries.length]!;
      this.sentries.push(new FiringSprite(this.bodies, this.flashes, this.glow, sentry.x, sentry.y, sentry.angle));
    }
    while (this.sentries.length > sentries.length) this.sentries.pop()?.destroy();
    sentries.forEach((sentry, index) => {
      const visual = this.sentries[index]!;
      visual.track.push(sentry.x, sentry.y, sentry.angle || 0);
      visual.noteFire(sentry.fireAnimTime);
    });
  }

  draw(blend: number, animDt: number): void {
    const ghostOpacity = getGameContent().towers.tuning.ghostOpacity;
    this.marks.clear();
    for (const tower of this.latestTowers) {
      const visual = this.towers.get(tower.id);
      if (!visual) continue;
      const color = colorToNumber(tower.color, 0x8fbc8f);
      visual.draw(this.textures.towers.get(tower.type), towerSpriteSize, blend, animDt, color);
      visual.sprite.alpha = tower.isGhost ? ghostOpacity : 1;
      this.drawPips(tower.x, tower.y + 12, tower.level - 1);
      this.drawTowerBar(tower);
    }
    this.latestSentries.forEach((sentry, index) => {
      const visual = this.sentries[index];
      if (!visual) return;
      visual.draw(this.textures.towers.get(sentry.sprite), sentrySpriteSize, blend, animDt, 0xffd84d);
    });
    if (this.baseCenter) {
      this.drawPips(this.baseCenter.x, this.baseCenter.y + GRID_TILE_SIZE * 1.5 + 4, this.baseLevel - 1);
    }
  }

  dispose(): void {
    for (const visual of this.towers.values()) visual.destroy();
    this.towers.clear();
    for (const visual of this.sentries) visual.destroy();
    this.sentries = [];
  }

  // Silver pips for levels 2-4, gold from level 5, so the fourth pip does not
  // repaint the first three.
  private drawPips(centerX: number, y: number, pipCount: number): void {
    for (let pipIndex = 0; pipIndex < pipCount; pipIndex++) {
      const pipX = centerX + (pipIndex - (pipCount - 1) / 2) * 5;
      this.marks
        .circle(pipX, y, 2)
        .fill(pipIndex >= pipGoldFirstIndex ? pipGold : pipSilver)
        .stroke({ color: 0x1a140c, width: 0.75 });
    }
  }

  private drawTowerBar(tower: TowerSnapshot): void {
    if (tower.maxHealth <= 0 || tower.health >= tower.maxHealth) return;
    const fraction = Math.max(0, tower.health / tower.maxHealth);
    const left = tower.x - towerBarWidth / 2;
    const top = tower.y - towerSpriteSize / 2 - 6;
    this.marks.rect(left - 0.5, top - 0.5, towerBarWidth + 1, 4).fill({ color: 0x000000, alpha: 0.6 });
    const color = fraction > 0.5 ? 0x3ddc5a : fraction > 0.25 ? 0xf2d23c : 0xe8433a;
    this.marks.rect(left, top, towerBarWidth * fraction, 3).fill(color);
  }
}
