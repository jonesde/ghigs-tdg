import { Container, Graphics, Sprite } from "pixi.js";
import { enemyStunRadius } from "@/render/enemyDrawSize.js";
import type { RenderParticle } from "@/sim/ParticleSystem.js";
import type { ProjectileSnapshot } from "@/sim/SimulationSnapshot.js";
import { colorToNumber, type GlowTextures, mixColor } from "./glowTextures.js";
import { MotionTrack } from "./interpolation.js";
import type { ThemeTextureSet } from "./themeTextures.js";

const lightningLifeSeconds = 1 / 3;
const lightningSegments = 5;
const lightningPerpOffset = 6;
const lightningCap = 24;
// Fixed in every world: stuns also come from ice, shells and the base, not only from bolts.
const stunColor = 0x40a0ff;
const stunMarkSeconds = 0.3;
const stunArcSegments = 8;
// For a stun that names no enemy.
const defaultStunRadius = 14;
const stunWiggleRange = 4;
const stunCap = 50;
const particleCap = 400;
// Projectile trails reach back this many interpolation steps behind the glow. At 8x one step
// crosses several tiles, so without the limit every shot would drag a long bar.
const trailSteps = 1.6;
const longestTrail = 24;
const shotSizePerRadius = 4;
const softDotSizePerParticleSize = 2.4;
// Chips have hard edges where the soft dot fades out, so they look as large at a smaller size.
const chipSizePerParticleSize = 1.8;

export interface EnemyDrawPosition {
  x: number;
  y: number;
  size: number;
}

interface LightningSnapshot {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  simSeconds: number;
}

interface StunSnapshot {
  x: number;
  y: number;
  simSeconds: number;
  targetId?: number;
}

interface Bolt {
  startX: number;
  startY: number;
  endX: number;
  endY: number;
  life: number;
  seed: number;
}

interface StunMark {
  x: number;
  y: number;
  life: number;
  targetId: number | null;
  radius: number;
}

interface ProjectileVisual {
  track: MotionTrack;
  glow: Sprite;
  shot: Sprite | null;
  color: number;
  radius: number;
  seenAt: number;
}

// The same value in 0 to 1 for the same inputs, so a bolt keeps its shape while it fades and
// a particle keeps its rotation while it flies.
function seededUnit(seed: number, index: number): number {
  const value = Math.sin(seed * 12.9898 + index * 78.233) * 43758.5453;
  return value - Math.floor(value);
}

// Shots, particles, chain lightning, and stun marks. Additive glow keeps them
// bright against every theme without a red hit flash. Shot art blends normally, because
// adding would erase its dark outline.
export class CombatEffectsLayer {
  readonly trails = new Graphics();
  readonly projectileGlows = new Container();
  readonly shots = new Container();
  readonly particles = new Container();
  readonly arcs = new Graphics();
  private projectileVisuals = new Map<number, ProjectileVisual>();
  private particleSprites: Sprite[] = [];
  private bolts: Bolt[] = [];
  private stuns: StunMark[] = [];
  private stunClock = 0;
  private generation = 0;
  private nextBoltSeed = 1;

  constructor(
    private textures: ThemeTextureSet,
    private glow: GlowTextures,
    private boltColor: number,
  ) {
    this.trails.blendMode = "add";
    this.projectileGlows.blendMode = "add";
    this.arcs.blendMode = "add";
  }

  ingest(
    projectiles: ProjectileSnapshot[],
    lightning: LightningSnapshot[] | undefined,
    stuns: StunSnapshot[] | undefined,
    simSeconds: number,
  ): void {
    this.generation++;
    for (const projectile of projectiles) {
      let visual = this.projectileVisuals.get(projectile.id);
      if (!visual) {
        visual = this.createProjectileVisual(projectile);
        this.projectileVisuals.set(projectile.id, visual);
      } else {
        visual.track.push(projectile.x, projectile.y, projectile.angle);
      }
      visual.seenAt = this.generation;
    }
    for (const [projectileId, visual] of this.projectileVisuals) {
      if (visual.seenAt === this.generation) continue;
      visual.glow.destroy();
      visual.shot?.destroy();
      this.projectileVisuals.delete(projectileId);
    }

    // An effect whose visible life ran out while it waited in the worker's buffer
    // is dropped on arrival instead of replaying stale.
    for (const bolt of lightning ?? []) {
      const life = lightningLifeSeconds - Math.max(0, simSeconds - bolt.simSeconds);
      if (life <= 0) continue;
      if (this.bolts.length >= lightningCap) this.bolts.shift();
      this.bolts.push({
        startX: bolt.x1,
        startY: bolt.y1,
        endX: bolt.x2,
        endY: bolt.y2,
        life,
        seed: this.nextBoltSeed++,
      });
    }
    for (const stun of stuns ?? []) {
      const life = stunMarkSeconds - Math.max(0, simSeconds - stun.simSeconds);
      if (life <= 0) continue;
      // A chain stun refreshes the enemy's one mark instead of stacking brighter ones.
      // It moves to the end so the cap evicts marks that were not refreshed first.
      const existingIndex =
        stun.targetId === undefined ? -1 : this.stuns.findIndex((mark) => mark.targetId === stun.targetId);
      if (existingIndex >= 0) {
        const [existing] = this.stuns.splice(existingIndex, 1);
        this.stuns.push({ ...existing!, x: stun.x, y: stun.y, life: stunMarkSeconds });
        continue;
      }
      if (this.stuns.length >= stunCap) this.stuns.shift();
      this.stuns.push({ x: stun.x, y: stun.y, life, targetId: stun.targetId ?? null, radius: defaultStunRadius });
    }
  }

  // ingest already discounted the time an effect waited in the worker, so each draw
  // shows an effect first and ages it after. TowerSpriteLayer and EnemySpriteLayer
  // follow the same order.
  draw(
    blend: number,
    animDt: number,
    particles: RenderParticle[],
    enemyPosition: (enemyId: number) => EnemyDrawPosition | null,
  ): void {
    this.drawProjectiles(blend);
    this.drawParticles(particles);
    this.arcs.clear();
    this.drawLightning(animDt);
    this.drawStuns(animDt, enemyPosition);
  }

  dispose(): void {
    for (const visual of this.projectileVisuals.values()) {
      visual.glow.destroy();
      visual.shot?.destroy();
    }
    this.projectileVisuals.clear();
    for (const sprite of this.particleSprites) sprite.destroy();
    this.particleSprites = [];
    this.bolts = [];
    this.stuns = [];
  }

  private createProjectileVisual(projectile: ProjectileSnapshot): ProjectileVisual {
    const glow = new Sprite(this.glow.glow);
    glow.anchor.set(0.5);
    this.projectileGlows.addChild(glow);
    const shotTexture = this.textures.towers.get(projectile.shotType)?.shot;
    let shot: Sprite | null = null;
    if (shotTexture) {
      shot = new Sprite(shotTexture);
      shot.anchor.set(0.5);
      shot.scale.set((projectile.radius * shotSizePerRadius) / shotTexture.width);
      this.shots.addChild(shot);
    }
    return {
      track: new MotionTrack(projectile.x, projectile.y, projectile.angle),
      glow,
      shot,
      color: colorToNumber(projectile.color || "#ffffff"),
      radius: projectile.radius,
      seenAt: 0,
    };
  }

  private drawProjectiles(blend: number): void {
    this.trails.clear();
    for (const visual of this.projectileVisuals.values()) {
      const x = visual.track.x(blend);
      const y = visual.track.y(blend);
      const glowSize = visual.shot ? visual.radius * 2.4 : Math.max(5, visual.radius * 3.2);
      visual.glow.position.set(x, y);
      visual.glow.tint = visual.color;
      visual.glow.scale.set(glowSize / visual.glow.texture.width);
      if (visual.shot) {
        visual.shot.position.set(x, y);
        visual.shot.rotation = visual.track.angle(blend);
      }
      const stepX = visual.track.currentX - visual.track.previousX;
      const stepY = visual.track.currentY - visual.track.previousY;
      const stepLength = Math.hypot(stepX, stepY);
      const trailLength = Math.min(stepLength * trailSteps, longestTrail);
      if (trailLength > 0.5) {
        this.trails
          .moveTo(x - (stepX / stepLength) * trailLength, y - (stepY / stepLength) * trailLength)
          .lineTo(x, y)
          .stroke({ color: visual.color, width: Math.max(1, visual.radius * 0.9), alpha: 0.45, cap: "round" });
      }
    }
  }

  private drawParticles(particles: RenderParticle[]): void {
    const count = Math.min(particles.length, particleCap);
    const { chips } = this.textures.effects;
    while (this.particleSprites.length < count) {
      const sprite = new Sprite(this.glow.softDot);
      sprite.anchor.set(0.5);
      this.particles.addChild(sprite);
      this.particleSprites.push(sprite);
    }
    for (let index = 0; index < this.particleSprites.length; index++) {
      const sprite = this.particleSprites[index]!;
      const particle = particles[index];
      if (index >= count || !particle) {
        sprite.visible = false;
        continue;
      }
      // Neighbors in a burst have consecutive ids, so one burst mixes every shape. Both
      // choices follow the id and not the pool slot, which passes to another particle as
      // soon as an older one dies.
      const chip = chips[particle.id % chips.length];
      const texture = chip ?? this.glow.softDot;
      if (sprite.texture !== texture) sprite.texture = texture;
      sprite.visible = true;
      sprite.position.set(particle.x, particle.y);
      sprite.rotation = chip ? seededUnit(particle.id, 1) * Math.PI * 2 : 0;
      sprite.tint = colorToNumber(particle.color);
      sprite.alpha = particle.opacity;
      const drawnSize = particle.size * (chip ? chipSizePerParticleSize : softDotSizePerParticleSize);
      sprite.scale.set(drawnSize / texture.width);
    }
  }

  private drawLightning(animDt: number): void {
    const coreColor = mixColor(this.boltColor, 0xffffff, 0.8);
    for (const bolt of this.bolts) {
      const alpha = Math.max(0, bolt.life / lightningLifeSeconds);
      const deltaX = bolt.endX - bolt.startX;
      const deltaY = bolt.endY - bolt.startY;
      const length = Math.hypot(deltaX, deltaY) || 1;
      const normalX = -deltaY / length;
      const normalY = deltaX / length;
      const points: number[] = [bolt.startX, bolt.startY];
      for (let segment = 1; segment < lightningSegments; segment++) {
        const along = segment / lightningSegments;
        const offset = (seededUnit(bolt.seed, segment) * 2 - 1) * lightningPerpOffset;
        points.push(bolt.startX + deltaX * along + normalX * offset, bolt.startY + deltaY * along + normalY * offset);
      }
      points.push(bolt.endX, bolt.endY);
      this.arcs.poly(points, false).stroke({ color: this.boltColor, width: 5, alpha: 0.25 * alpha, join: "round" });
      this.arcs.poly(points, false).stroke({ color: coreColor, width: 1.6, alpha, join: "round" });
      bolt.life -= animDt;
    }
    this.bolts = this.bolts.filter((bolt) => bolt.life > 0);
  }

  private drawStuns(animDt: number, enemyPosition: (enemyId: number) => EnemyDrawPosition | null): void {
    for (const stun of this.stuns) {
      const target = stun.targetId === null ? null : enemyPosition(stun.targetId);
      const centerX = target?.x ?? stun.x;
      const centerY = target?.y ?? stun.y;
      // Kept on the mark, so the ring does not change size when its enemy dies first.
      if (target) stun.radius = enemyStunRadius(target.size);
      const lifeRatio = stun.life / stunMarkSeconds;
      const points: number[] = [];
      for (let segment = 0; segment <= stunArcSegments; segment++) {
        const baseAngle = (segment / stunArcSegments) * Math.PI * 2 - Math.PI / 2;
        const jitter = Math.sin(this.stunClock * 20 + segment * 3.7) * stunWiggleRange;
        const radius = stun.radius + jitter * 0.5;
        points.push(centerX + Math.cos(baseAngle) * radius, centerY + Math.sin(baseAngle) * radius);
      }
      this.arcs.poly(points, true).stroke({ color: stunColor, width: 2.5, alpha: 0.3 * lifeRatio });
      this.arcs.poly(points, true).stroke({ color: 0xffffff, width: 1, alpha: 0.5 * lifeRatio });
      stun.life -= animDt;
    }
    this.stuns = this.stuns.filter((stun) => stun.life > 0);
    this.stunClock += animDt;
  }
}
