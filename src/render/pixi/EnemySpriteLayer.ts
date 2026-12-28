import { Container, Graphics, Sprite, Text, type Texture } from "pixi.js";
import {
  enemyBarHeight,
  enemyBarTop,
  enemyBarWidth,
  enemyDeathSize,
  enemyDrawSize,
  enemyLabelBottom,
} from "@/render/enemyDrawSize.js";
import { attackFrameIndex, EnemyMotion, enemyFlies } from "@/render/enemyMotion.js";
import { bossAbilityLabel } from "@/sim/bossAbilities.js";
import type { EnemySnapshot } from "@/sim/SimulationSnapshot.js";
import { type GlowTextures, mixColor } from "./glowTextures.js";
import { MotionTrack } from "./interpolation.js";
import { createShadow, placeShadow, shadowAlpha } from "./spriteShadow.js";
import type { EnemyFrameSet, ThemeTextureSet } from "./themeTextures.js";

const slowTint = 0x8fc8ff;
const walkerShadowDistance = 2.2;
// Flying height shows only in the shadow: a higher flyer casts it further away, and fainter
// and wider, which reads as soft without a blur filter.
const flyerShadowBaseDistance = 4;
const flyerShadowDistancePerHeight = 2.2;
const flyerShadowFadePerHeight = 0.09;
const flyerShadowSpreadPerHeight = 0.025;

const deathPopSeconds = 0.35;
const shockwaveSeconds = 0.6;

interface RingPop {
  x: number;
  y: number;
  age: number;
  radius: number;
  color: number;
  seconds: number;
}

interface DeathClip {
  sprite: Sprite;
  age: number;
}

interface EnemyVisual {
  track: MotionTrack;
  motion: EnemyMotion;
  type: string;
  size: number;
  flyingHeight: number;
  sprite: Sprite;
  shadow: Sprite;
  seenAt: number;
}

function enemyTexture(enemy: EnemySnapshot, motion: EnemyMotion, frames: EnemyFrameSet | undefined): Texture | null {
  if (!frames) return null;
  const attackFrame = attackFrameIndex(enemy, frames.attackDuration, frames.attack.length);
  if (attackFrame >= 0) return frames.attack[attackFrame]!;
  return frames.walking[motion.walkFrameIndex(enemy, frames.walkingDuration, frames.walking.length)] ?? null;
}

// Draws every live enemy at its true position with its shadow, the composite health and
// shield bar, the boss label, and the clip or ring where one died.
export class EnemySpriteLayer {
  readonly groundShadows = new Container();
  readonly airShadows = new Container();
  readonly ground = new Container();
  readonly air = new Container();
  readonly deaths = new Container();
  readonly bars = new Graphics();
  readonly labels = new Container();
  // Expanding rings drawn additively over the field: the Last Stand, and deaths in a theme
  // without a death clip.
  readonly pops = new Graphics();
  private ringPops: RingPop[] = [];
  private deathClips: DeathClip[] = [];
  private visuals = new Map<number, EnemyVisual>();
  private labelPool: Text[] = [];
  private latest: EnemySnapshot[] = [];
  private generation = 0;

  constructor(
    private textures: ThemeTextureSet,
    private glow: GlowTextures,
  ) {
    this.pops.blendMode = "add";
  }

  // Called once per new snapshot: advances every track and retires the enemies
  // the snapshot no longer carries.
  ingest(enemies: EnemySnapshot[]): void {
    this.generation++;
    this.latest = enemies;
    for (const enemy of enemies) {
      let visual = this.visuals.get(enemy.id);
      if (!visual) {
        visual = this.createVisual(enemy);
        this.visuals.set(enemy.id, visual);
      } else {
        visual.track.push(enemy.x, enemy.y, enemy.angle);
      }
      visual.motion.observe(enemy);
      visual.seenAt = this.generation;
    }
    for (const [enemyId, visual] of this.visuals) {
      if (visual.seenAt === this.generation) continue;
      this.addDeath(visual);
      visual.sprite.destroy();
      visual.shadow.destroy();
      this.visuals.delete(enemyId);
    }
  }

  positionOf(enemyId: number, blend: number): { x: number; y: number; size: number } | null {
    const visual = this.visuals.get(enemyId);
    return visual ? { x: visual.track.x(blend), y: visual.track.y(blend), size: visual.size } : null;
  }

  draw(blend: number, animDt: number): void {
    this.drawRingPops(animDt);
    this.drawDeathClips(animDt);
    this.bars.clear();
    let labelIndex = 0;
    for (const enemy of this.latest) {
      const visual = this.visuals.get(enemy.id);
      if (!visual) continue;
      const x = visual.track.x(blend);
      const y = visual.track.y(blend);
      const sprite = visual.sprite;
      const texture = enemyTexture(enemy, visual.motion, this.textures.enemies.get(enemy.type));
      if (texture && sprite.texture !== texture) sprite.texture = texture;
      sprite.position.set(x, y);
      sprite.rotation = visual.track.angle(blend);
      sprite.scale.set((visual.size * visual.motion.hitScale(enemy.gameSeconds)) / sprite.texture.width);
      sprite.tint = enemy.slowFactor < 1 ? mixColor(0xffffff, slowTint, (1 - enemy.slowFactor) * 1.4) : 0xffffff;
      this.drawShadow(visual);

      this.drawBar(enemy, visual.size, x, y);
      if (enemy.type === "boss") labelIndex = this.drawBossLabel(enemy, visual.size, x, y, labelIndex);
    }
    for (let index = labelIndex; index < this.labelPool.length; index++) this.labelPool[index]!.visible = false;
  }

  // The base's Last Stand: one wide ring out to the ability's reach.
  addShockwave(x: number, y: number, radius: number): void {
    this.ringPops.push({ x, y, age: 0, radius, color: 0xffd84d, seconds: shockwaveSeconds });
  }

  dispose(): void {
    this.ringPops = [];
    for (const clip of this.deathClips) clip.sprite.destroy();
    this.deathClips = [];
    for (const visual of this.visuals.values()) {
      visual.sprite.destroy();
      visual.shadow.destroy();
    }
    this.visuals.clear();
    for (const label of this.labelPool) label.destroy();
    this.labelPool = [];
  }

  private createVisual(enemy: EnemySnapshot): EnemyVisual {
    const flyingHeight = enemy.flyingHeight ?? 0;
    const flies = enemyFlies(enemy);
    const sprite = new Sprite();
    sprite.anchor.set(0.5);
    const motion = new EnemyMotion(enemy);
    // A theme without frames for this type still gets a readable mark.
    sprite.texture = enemyTexture(enemy, motion, this.textures.enemies.get(enemy.type)) ?? this.glow.softDot;
    (flies ? this.air : this.ground).addChild(sprite);
    const shadow = createShadow(
      flies ? this.airShadows : this.groundShadows,
      shadowAlpha * (1 - flyerShadowFadePerHeight * flyingHeight),
    );
    return {
      track: new MotionTrack(enemy.x, enemy.y, enemy.angle),
      motion,
      type: enemy.type,
      size: enemyDrawSize(enemy.type),
      flyingHeight,
      sprite,
      shadow,
      seenAt: 0,
    };
  }

  private drawShadow(visual: EnemyVisual): void {
    const { sprite, shadow, flyingHeight } = visual;
    const distance =
      flyingHeight > 0 ? flyerShadowBaseDistance + flyerShadowDistancePerHeight * flyingHeight : walkerShadowDistance;
    placeShadow(shadow, sprite, sprite.texture, distance, 1 + flyerShadowSpreadPerHeight * flyingHeight);
  }

  private addDeath(visual: EnemyVisual): void {
    const { currentX, currentY, currentAngle } = visual.track;
    const deathSize = enemyDeathSize(visual.size);
    const { death, deathDuration } = this.textures.effects;
    const firstFrame = death[0];
    if (!firstFrame || deathDuration <= 0) {
      const color = visual.type === "boss" ? 0xffd84d : 0xfff2d6;
      this.ringPops.push({ x: currentX, y: currentY, age: 0, radius: deathSize / 2, color, seconds: deathPopSeconds });
      return;
    }
    const sprite = new Sprite(firstFrame);
    sprite.anchor.set(0.5);
    sprite.position.set(currentX, currentY);
    sprite.rotation = currentAngle;
    sprite.scale.set(deathSize / firstFrame.width);
    this.deaths.addChild(sprite);
    this.deathClips.push({ sprite, age: 0 });
  }

  private drawDeathClips(animDt: number): void {
    const { death, deathDuration } = this.textures.effects;
    this.deathClips = this.deathClips.filter((clip) => {
      if (clip.age >= deathDuration) {
        clip.sprite.destroy();
        return false;
      }
      clip.sprite.texture = death[Math.floor((clip.age / deathDuration) * death.length)]!;
      // Aged after the draw, like every effect, so a long step still shows the first frame.
      clip.age += animDt;
      return true;
    });
  }

  private drawRingPops(animDt: number): void {
    this.pops.clear();
    for (const pop of this.ringPops) {
      const progress = pop.age / pop.seconds;
      const radius = pop.radius * (0.35 + 0.65 * Math.sqrt(progress));
      this.pops
        .circle(pop.x, pop.y, radius)
        .stroke({ color: pop.color, width: 2 * (1 - progress) + 0.5, alpha: 0.7 * (1 - progress) });
      pop.age += animDt;
    }
    this.ringPops = this.ringPops.filter((pop) => pop.age < pop.seconds);
  }

  // One bar row per enemy: health fill in back, the cyan shield in front draining
  // to reveal it. A full-health unshielded enemy draws no bar at all.
  private drawBar(enemy: EnemySnapshot, size: number, x: number, y: number): void {
    const hasShield = enemy.shield > 0 && enemy.maxShield > 0;
    const hpFraction = enemy.maxHp > 0 ? Math.max(0, Math.min(1, enemy.hp / enemy.maxHp)) : 0;
    if (hpFraction >= 1 && !hasShield) return;
    const barWidth = enemyBarWidth(size);
    const left = x - barWidth / 2;
    const top = y + enemyBarTop(size);
    this.bars.rect(left - 0.5, top - 0.5, barWidth + 1, enemyBarHeight + 1).fill({ color: 0x000000, alpha: 0.6 });
    const hpColor = hpFraction > 0.5 ? 0x3ddc5a : hpFraction > 0.25 ? 0xf2d23c : 0xe8433a;
    this.bars.rect(left, top, barWidth * hpFraction, enemyBarHeight).fill(hpColor);
    if (hasShield) {
      const shieldFraction = Math.max(0, Math.min(1, enemy.shield / enemy.maxShield));
      this.bars.rect(left, top, barWidth * shieldFraction, enemyBarHeight).fill(0x4fe3ff);
    }
  }

  private drawBossLabel(enemy: EnemySnapshot, size: number, x: number, y: number, labelIndex: number): number {
    let label = this.labelPool[labelIndex];
    if (!label) {
      label = new Text({
        text: "",
        style: {
          fontFamily: "system-ui, sans-serif",
          fontSize: 7,
          fill: 0xffe9a8,
          fontWeight: "700",
          stroke: { color: 0x1a140c, width: 2 },
        },
        resolution: 4,
      });
      label.anchor.set(0.5, 1);
      this.labels.addChild(label);
      this.labelPool.push(label);
    }
    const bossName = enemy.bossAbility ? bossAbilityLabel(enemy.bossAbility) : "Boss";
    const text = `${bossName} ${Math.ceil(enemy.hp).toLocaleString()}`;
    if (label.text !== text) label.text = text;
    label.position.set(x, y + enemyLabelBottom(size));
    label.visible = true;
    return labelIndex + 1;
  }
}
