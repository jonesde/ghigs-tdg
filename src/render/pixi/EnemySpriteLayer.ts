import { Container, Graphics, Sprite, Text, type Texture } from "pixi.js";
import { bossAbilityLabel } from "@/sim/bossAbilities.js";
import type { EnemySnapshot } from "@/sim/SimulationSnapshot.js";
import { type GlowTextures, mixColor } from "./glowTextures.js";
import { MotionTrack } from "./interpolation.js";
import type { EnemyFrameSet, ThemeTextureSet } from "./themeTextures.js";

const enemySpriteSize = 27;
const barWidth = 24;
const barHeight = 3;
const slowTint = 0x8fc8ff;
// World units a flyer is drawn above its shadow per point of flying height.
const liftPerHeight = 2.2;
const liftBase = 4;

const deathPopSeconds = 0.35;
const shockwaveSeconds = 0.6;

interface DeathPop {
  x: number;
  y: number;
  age: number;
  radius: number;
  color: number;
  seconds: number;
}

interface EnemyVisual {
  track: MotionTrack;
  // World units the sprite is drawn above its ground point; 0 for walkers.
  lift: number;
  boss: boolean;
  sprite: Sprite;
  mendOverlay: Sprite | null;
  shadow: Sprite | null;
  seenAt: number;
}

function liftOf(enemy: EnemySnapshot): number {
  const flyingHeight = enemy.flyingHeight ?? 0;
  return flyingHeight > 0 ? liftBase + flyingHeight * liftPerHeight : 0;
}

function frameFor(textures: Texture[], elapsed: number, duration: number): Texture | null {
  if (textures.length === 0) return null;
  if (duration <= 0) return textures[0]!;
  return textures[Math.floor((elapsed / duration) * textures.length) % textures.length]!;
}

function enemyTexture(enemy: EnemySnapshot, frames: EnemyFrameSet | undefined): Texture | null {
  if (!frames) return null;
  const gameSeconds = enemy.gameSeconds;
  if (frames.hit.length > 0 && enemy.hitAnimTime > 0 && gameSeconds - enemy.hitAnimTime < frames.hitDuration) {
    return frameFor(frames.hit, gameSeconds - enemy.hitAnimTime, frames.hitDuration);
  }
  if (
    frames.attack.length > 0 &&
    enemy.attackAnimTime > 0 &&
    gameSeconds - enemy.attackAnimTime < frames.attackDuration
  ) {
    return frameFor(frames.attack, gameSeconds - enemy.attackAnimTime, frames.attackDuration);
  }
  return frameFor(frames.walking, gameSeconds, frames.walkingDuration);
}

// Draws every live enemy: its sprite at the interpolated position, a shadow and
// lift for flyers, the healer cycle behind a Mend boss, the composite health and
// shield bar, and the boss label.
export class EnemySpriteLayer {
  readonly shadows = new Container();
  readonly ground = new Container();
  readonly air = new Container();
  readonly bars = new Graphics();
  readonly labels = new Container();
  // Expanding rings where enemies died; drawn additively over the field.
  readonly pops = new Graphics();
  private deathPops: DeathPop[] = [];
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

  setTextures(textures: ThemeTextureSet): void {
    this.textures = textures;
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
      visual.lift = liftOf(enemy);
      visual.seenAt = this.generation;
    }
    for (const [enemyId, visual] of this.visuals) {
      if (visual.seenAt === this.generation) continue;
      this.deathPops.push({
        x: visual.track.currentX,
        y: visual.track.currentY - visual.lift,
        age: 0,
        radius: visual.boss ? 34 : 14,
        color: visual.boss ? 0xffd84d : 0xfff2d6,
        seconds: deathPopSeconds,
      });
      visual.sprite.destroy();
      visual.mendOverlay?.destroy();
      visual.shadow?.destroy();
      this.visuals.delete(enemyId);
    }
  }

  // Where the sprite is drawn, not the ground point under a flyer.
  positionOf(enemyId: number, blend: number): { x: number; y: number } | null {
    const visual = this.visuals.get(enemyId);
    return visual ? { x: visual.track.x(blend), y: visual.track.y(blend) - visual.lift } : null;
  }

  draw(blend: number, animDt: number): void {
    this.drawDeathPops(animDt);
    this.bars.clear();
    let labelIndex = 0;
    const healerFrames = this.textures.enemies.get("healer");
    for (const enemy of this.latest) {
      const visual = this.visuals.get(enemy.id);
      if (!visual) continue;
      const x = visual.track.x(blend);
      const groundY = visual.track.y(blend);
      const y = groundY - visual.lift;
      const angle = visual.track.angle(blend);
      const facingLeft = Math.cos(angle) < 0;
      const sprite = visual.sprite;
      const texture = enemyTexture(enemy, this.textures.enemies.get(enemy.type));
      if (texture && sprite.texture !== texture) sprite.texture = texture;
      sprite.position.set(x, y);
      sprite.rotation = facingLeft ? angle - Math.PI : angle;
      const scale = enemySpriteSize / sprite.texture.width;
      sprite.scale.set(facingLeft ? -scale : scale, scale);
      sprite.tint = enemy.slowFactor < 1 ? mixColor(0xffffff, slowTint, (1 - enemy.slowFactor) * 1.4) : 0xffffff;

      if (visual.shadow) {
        visual.shadow.position.set(x, groundY + 3);
        visual.shadow.alpha = 0.35 + 0.1 / (enemy.flyingHeight ?? 1);
      }

      const showMend = enemy.type === "boss" && enemy.bossAbility === "healAura" && !enemy.mendSuppressed;
      const mendTexture =
        showMend && healerFrames
          ? frameFor(healerFrames.walking, enemy.gameSeconds, healerFrames.walkingDuration)
          : null;
      if (mendTexture) {
        visual.mendOverlay ??= this.createOverlay(visual.sprite.parent as Container, visual.sprite);
        visual.mendOverlay.visible = true;
        visual.mendOverlay.texture = mendTexture;
        visual.mendOverlay.position.copyFrom(sprite.position);
        visual.mendOverlay.rotation = sprite.rotation;
        visual.mendOverlay.scale.copyFrom(sprite.scale);
      } else if (visual.mendOverlay) {
        visual.mendOverlay.visible = false;
      }

      this.drawBar(enemy, x, y);
      if (enemy.type === "boss") labelIndex = this.drawBossLabel(enemy, x, y, labelIndex);
    }
    for (let index = labelIndex; index < this.labelPool.length; index++) this.labelPool[index]!.visible = false;
  }

  // The base's Last Stand: one wide ring out to the ability's reach.
  addShockwave(x: number, y: number, radius: number): void {
    this.deathPops.push({ x, y, age: 0, radius, color: 0xffd84d, seconds: shockwaveSeconds });
  }

  private drawDeathPops(animDt: number): void {
    this.pops.clear();
    for (const pop of this.deathPops) {
      const progress = pop.age / pop.seconds;
      const radius = pop.radius * (0.35 + 0.65 * Math.sqrt(progress));
      this.pops
        .circle(pop.x, pop.y, radius)
        .stroke({ color: pop.color, width: 2 * (1 - progress) + 0.5, alpha: 0.7 * (1 - progress) });
      pop.age += animDt;
    }
    this.deathPops = this.deathPops.filter((pop) => pop.age < pop.seconds);
  }

  dispose(): void {
    this.deathPops = [];
    for (const visual of this.visuals.values()) {
      visual.sprite.destroy();
      visual.mendOverlay?.destroy();
      visual.shadow?.destroy();
    }
    this.visuals.clear();
    for (const label of this.labelPool) label.destroy();
    this.labelPool = [];
  }

  private createVisual(enemy: EnemySnapshot): EnemyVisual {
    const flying = liftOf(enemy) > 0;
    const sprite = new Sprite();
    sprite.anchor.set(0.5);
    const frames = this.textures.enemies.get(enemy.type);
    // A theme without frames for this type still gets a readable mark.
    sprite.texture = enemyTexture(enemy, frames) ?? this.glow.softDot;
    (flying ? this.air : this.ground).addChild(sprite);
    let shadow: Sprite | null = null;
    if (flying) {
      shadow = new Sprite(this.glow.shadow);
      shadow.anchor.set(0.5);
      shadow.tint = 0x000000;
      shadow.scale.set(enemySpriteSize / 32, (enemySpriteSize * 0.45) / 32);
      this.shadows.addChild(shadow);
    }
    return {
      track: new MotionTrack(enemy.x, enemy.y, enemy.angle),
      lift: 0,
      boss: enemy.type === "boss",
      sprite,
      mendOverlay: null,
      shadow,
      seenAt: 0,
    };
  }

  private createOverlay(parent: Container, beneath: Sprite): Sprite {
    const overlay = new Sprite();
    overlay.anchor.set(0.5);
    overlay.alpha = 0.65;
    parent.addChildAt(overlay, parent.getChildIndex(beneath));
    return overlay;
  }

  // One bar row per enemy: health fill in back, the cyan shield in front draining
  // to reveal it. A full-health unshielded enemy draws no bar at all.
  private drawBar(enemy: EnemySnapshot, x: number, y: number): void {
    const hasShield = enemy.shield > 0 && enemy.maxShield > 0;
    const hpFraction = enemy.maxHp > 0 ? Math.max(0, Math.min(1, enemy.hp / enemy.maxHp)) : 0;
    if (hpFraction >= 1 && !hasShield) return;
    const left = x - barWidth / 2;
    const top = y - 12;
    this.bars.rect(left - 0.5, top - 0.5, barWidth + 1, barHeight + 1).fill({ color: 0x000000, alpha: 0.6 });
    const hpColor = hpFraction > 0.5 ? 0x3ddc5a : hpFraction > 0.25 ? 0xf2d23c : 0xe8433a;
    this.bars.rect(left, top, barWidth * hpFraction, barHeight).fill(hpColor);
    if (hasShield) {
      const shieldFraction = Math.max(0, Math.min(1, enemy.shield / enemy.maxShield));
      this.bars.rect(left, top, barWidth * shieldFraction, barHeight).fill(0x4fe3ff);
    }
  }

  private drawBossLabel(enemy: EnemySnapshot, x: number, y: number, labelIndex: number): number {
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
    label.position.set(x, y - 15);
    label.visible = true;
    return labelIndex + 1;
  }
}
