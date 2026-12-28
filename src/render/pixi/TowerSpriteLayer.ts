import { Container, Graphics, Sprite, type Texture } from "pixi.js";
import { getGameContent } from "@/content/gameContent.js";
import { GRID_TILE_SIZE } from "@/content/gridConstants.js";
import { fireClipFrameIndex, turretShadowFrameIndex } from "@/render/fireClip.js";
import type { BaseSentrySnapshot, TowerSnapshot } from "@/sim/SimulationSnapshot.js";
import { colorToNumber, type GlowTextures } from "./glowTextures.js";
import { MotionTrack } from "./interpolation.js";
import { createShadow, placeShadow } from "./spriteShadow.js";
import type { ThemeTextureSet, TowerFrameSet } from "./themeTextures.js";

const mountSize = GRID_TILE_SIZE;
// Half of it, 16.2 units, is where Tower.fire starts a projectile, so shots leave the muzzle.
const turretSize = GRID_TILE_SIZE * 0.9;
const sentrySize = GRID_TILE_SIZE * 0.5;
const mountShadowDistance = 2.5;
const turretShadowDistance = 2.5;
const pipOffsetY = 12;
const pipSilver = 0xc0c0c0;
const pipGold = 0xffd84d;
const pipGoldFirstIndex = 3;
const muzzleFlashSeconds = 0.09;
const towerBarWidth = 28;
// Fixed instead of following the sprite size: any higher and the bar covers the level pips
// of the tower one tile north.
const towerBarTop = -19.5;

interface TurretContainers {
  turrets: Container;
  turretShadows: Container;
  flashes: Container;
}

interface TurretDrawOptions {
  size: number;
  blend: number;
  animDt: number;
  color: number;
  // Stands in for a unit the theme has no art for at all.
  drawsMissingArtDot: boolean;
  opacity: number;
  castsShadow: boolean;
}

// The part of a tower or base sentry that aims and fires.
class TurretSprite {
  readonly sprite = new Sprite();
  readonly shadow: Sprite;
  readonly flash: Sprite;
  readonly track: MotionTrack;
  private readonly dotTexture: Texture;
  private animationElapsed = Number.POSITIVE_INFINITY;
  private flashLife = 0;
  private lastFireAnimTime = 0;

  constructor(containers: TurretContainers, glow: GlowTextures, x: number, y: number, angle: number) {
    this.sprite.anchor.set(0.5);
    containers.turrets.addChild(this.sprite);
    this.shadow = createShadow(containers.turretShadows);
    this.dotTexture = glow.softDot;
    this.flash = new Sprite(glow.glow);
    this.flash.anchor.set(0.5);
    this.flash.blendMode = "add";
    this.flash.visible = false;
    containers.flashes.addChild(this.flash);
    this.track = new MotionTrack(x, y, angle);
  }

  // Starts the fire animation and muzzle flash when the worker stamps a new shot.
  noteFire(fireAnimTime: number): void {
    if (fireAnimTime > 0 && fireAnimTime !== this.lastFireAnimTime) {
      this.lastFireAnimTime = fireAnimTime;
      // A tower aims and fires in one tick. Easing toward the new heading would show the
      // discharge pointing away from the shot that leaves it.
      this.track.reset(this.track.currentX, this.track.currentY, this.track.currentAngle);
      this.animationElapsed = 0;
      this.flashLife = muzzleFlashSeconds;
    }
  }

  draw(frames: TowerFrameSet | undefined, options: TurretDrawOptions): void {
    const { size, blend, animDt, color } = options;
    const frameCount = frames?.frames.length ?? 0;
    const frameIndex = fireClipFrameIndex(this.animationElapsed, frames?.duration ?? 0, frameCount);
    const texture = frames?.frames[frameIndex];
    const shadowTexture = frames?.frames[turretShadowFrameIndex(frameIndex, frameCount)];
    const x = this.track.x(blend);
    const y = this.track.y(blend);
    const angle = this.track.angle(blend);
    this.sprite.visible = texture !== undefined || options.drawsMissingArtDot;
    // The texture goes on before the scale is computed from its width.
    const drawnTexture = texture ?? this.dotTexture;
    if (this.sprite.texture !== drawnTexture) this.sprite.texture = drawnTexture;
    this.sprite.tint = texture ? 0xffffff : color;
    this.sprite.alpha = options.opacity;
    this.sprite.position.set(x, y);
    this.sprite.rotation = angle;
    this.sprite.scale.set(size / drawnTexture.width);

    this.shadow.visible = options.castsShadow && shadowTexture !== undefined;
    if (this.shadow.visible) {
      placeShadow(this.shadow, this.sprite, shadowTexture!, turretShadowDistance * (size / turretSize));
    }

    if (this.flashLife > 0) {
      const reach = size * 0.5;
      this.flash.visible = true;
      this.flash.position.set(x + Math.cos(angle) * reach, y + Math.sin(angle) * reach);
      this.flash.tint = color;
      this.flash.alpha = 0.7 * (this.flashLife / muzzleFlashSeconds);
      this.flash.scale.set((size * 0.45) / this.flash.texture.width);
    } else {
      this.flash.visible = false;
    }
    // Aged after the draw: at 8x one step is longer than the whole flash.
    this.animationElapsed += animDt;
    this.flashLife -= animDt;
  }

  destroy(): void {
    this.sprite.destroy();
    this.shadow.destroy();
    this.flash.destroy();
  }
}

interface TowerVisual {
  turret: TurretSprite;
  mount: Sprite | null;
  mountShadow: Sprite | null;
  seenAt: number;
}

// Towers and the base sentries: a fixed mount under a turret with interpolated rotation, the
// fire animation and a muzzle flash per shot, level pips, and a bar while damaged. Each part
// has its own container, so a shadow never lies on a neighboring mount.
export class TowerSpriteLayer {
  readonly mountShadows = new Container();
  readonly mounts = new Container();
  readonly turretShadows = new Container();
  readonly turrets = new Container();
  readonly flashes = new Container();
  readonly marks = new Graphics();
  private towers = new Map<string, TowerVisual>();
  private sentries: TurretSprite[] = [];
  private latestTowers: TowerSnapshot[] = [];
  private latestSentries: BaseSentrySnapshot[] = [];
  private baseLevel = 1;
  private baseCenter: { x: number; y: number } | null = null;
  private generation = 0;

  constructor(
    private textures: ThemeTextureSet,
    private glow: GlowTextures,
  ) {}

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
        visual = this.createTowerVisual(tower);
        this.towers.set(tower.id, visual);
      } else {
        visual.turret.track.push(tower.x, tower.y, tower.angle || 0);
      }
      visual.turret.noteFire(tower.fireAnimTime);
      visual.seenAt = this.generation;
    }
    for (const [towerId, visual] of this.towers) {
      if (visual.seenAt === this.generation) continue;
      this.destroyTowerVisual(visual);
      this.towers.delete(towerId);
    }
    while (this.sentries.length < sentries.length) {
      const sentry = sentries[this.sentries.length]!;
      this.sentries.push(new TurretSprite(this, this.glow, sentry.x, sentry.y, sentry.angle));
    }
    while (this.sentries.length > sentries.length) this.sentries.pop()?.destroy();
    sentries.forEach((sentry, index) => {
      const turret = this.sentries[index]!;
      turret.track.push(sentry.x, sentry.y, sentry.angle || 0);
      turret.noteFire(sentry.fireAnimTime);
    });
  }

  draw(blend: number, animDt: number): void {
    const ghostOpacity = getGameContent().towers.tuning.ghostOpacity;
    this.marks.clear();
    for (const tower of this.latestTowers) {
      const visual = this.towers.get(tower.id);
      if (!visual) continue;
      const opacity = tower.isGhost ? ghostOpacity : 1;
      this.drawMount(visual, tower, opacity);
      visual.turret.draw(this.textures.towers.get(tower.type), {
        size: turretSize,
        blend,
        animDt,
        color: colorToNumber(tower.color, 0x8fbc8f),
        drawsMissingArtDot: visual.mount === null,
        opacity,
        castsShadow: !tower.isGhost,
      });
      this.drawPips(tower.x, tower.y + pipOffsetY, tower.level - 1);
      this.drawTowerBar(tower);
    }
    this.latestSentries.forEach((sentry, index) => {
      this.sentries[index]?.draw(this.textures.towers.get(sentry.sprite), {
        size: sentrySize,
        blend,
        animDt,
        color: 0xffd84d,
        drawsMissingArtDot: true,
        opacity: 1,
        castsShadow: true,
      });
    });
    if (this.baseCenter) {
      this.drawPips(this.baseCenter.x, this.baseCenter.y + GRID_TILE_SIZE * 1.5 + 4, this.baseLevel - 1);
    }
  }

  dispose(): void {
    for (const visual of this.towers.values()) this.destroyTowerVisual(visual);
    this.towers.clear();
    for (const turret of this.sentries) turret.destroy();
    this.sentries = [];
  }

  private createTowerVisual(tower: TowerSnapshot): TowerVisual {
    const turret = new TurretSprite(this, this.glow, tower.x, tower.y, tower.angle || 0);
    const mountTexture = this.textures.towers.get(tower.type)?.mount;
    if (!mountTexture) return { turret, mount: null, mountShadow: null, seenAt: 0 };
    const mount = new Sprite(mountTexture);
    mount.anchor.set(0.5);
    mount.scale.set(mountSize / mountTexture.width);
    this.mounts.addChild(mount);
    return { turret, mount, mountShadow: createShadow(this.mountShadows), seenAt: 0 };
  }

  private drawMount(visual: TowerVisual, tower: TowerSnapshot, opacity: number): void {
    const { mount, mountShadow } = visual;
    if (!mount || !mountShadow) return;
    mount.position.set(tower.x, tower.y);
    mount.alpha = opacity;
    mountShadow.visible = !tower.isGhost;
    placeShadow(mountShadow, mount, mount.texture, mountShadowDistance);
  }

  private destroyTowerVisual(visual: TowerVisual): void {
    visual.turret.destroy();
    visual.mount?.destroy();
    visual.mountShadow?.destroy();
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
    const top = tower.y + towerBarTop;
    this.marks.rect(left - 0.5, top - 0.5, towerBarWidth + 1, 4).fill({ color: 0x000000, alpha: 0.6 });
    const color = fraction > 0.5 ? 0x3ddc5a : fraction > 0.25 ? 0xf2d23c : 0xe8433a;
    this.marks.rect(left, top, towerBarWidth * fraction, 3).fill(color);
  }
}
