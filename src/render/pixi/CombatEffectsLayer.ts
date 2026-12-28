import { Container, Graphics, Sprite } from "pixi.js";
import type { RenderParticle } from "@/sim/ParticleSystem.js";
import type { ProjectileSnapshot } from "@/sim/SimulationSnapshot.js";
import { colorToNumber, type GlowTextures } from "./glowTextures.js";
import { MotionTrack } from "./interpolation.js";

const lightningLifeSeconds = 1 / 3;
const lightningSegments = 5;
const lightningPerpOffset = 6;
const lightningColor = 0x40a0ff;
const lightningCap = 24;
const stunMarkSeconds = 0.3;
const stunArcSegments = 8;
const stunArcRadius = 14;
const stunWiggleRange = 4;
const stunCap = 50;
const particleCap = 400;
// Projectile trails reach back this many interpolation steps behind the glow.
const trailLength = 1.6;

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
}

interface ProjectileVisual {
  track: MotionTrack;
  glow: Sprite;
  color: number;
  radius: number;
  seenAt: number;
}

// Deterministic per-bolt jitter, so a bolt keeps its shape while it fades.
function seededUnit(seed: number, index: number): number {
  const value = Math.sin(seed * 12.9898 + index * 78.233) * 43758.5453;
  return value - Math.floor(value);
}

// Shots, particles, chain lightning, and stun marks. Additive glow keeps them
// bright against every theme without a red hit flash.
export class CombatEffectsLayer {
  readonly trails = new Graphics();
  readonly projectiles = new Container();
  readonly particles = new Container();
  readonly arcs = new Graphics();
  private projectileVisuals = new Map<number, ProjectileVisual>();
  private particleSprites: Sprite[] = [];
  private bolts: Bolt[] = [];
  private stuns: StunMark[] = [];
  private stunClock = 0;
  private generation = 0;
  private nextBoltSeed = 1;

  constructor(private glow: GlowTextures) {
    this.trails.blendMode = "add";
    this.projectiles.blendMode = "add";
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
        const glow = new Sprite(this.glow.glow);
        glow.anchor.set(0.5);
        this.projectiles.addChild(glow);
        visual = {
          track: new MotionTrack(projectile.x, projectile.y, 0),
          glow,
          color: colorToNumber(projectile.color || "#ffffff"),
          radius: projectile.radius,
          seenAt: 0,
        };
        this.projectileVisuals.set(projectile.id, visual);
      } else {
        visual.track.push(projectile.x, projectile.y, 0);
      }
      visual.seenAt = this.generation;
    }
    for (const [projectileId, visual] of this.projectileVisuals) {
      if (visual.seenAt === this.generation) continue;
      visual.glow.destroy();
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
      this.stuns.push({ x: stun.x, y: stun.y, life, targetId: stun.targetId ?? null });
    }
  }

  // ingest already discounted the time an effect waited in the worker, so each draw
  // shows an effect first and ages it after. TowerSpriteLayer and EnemySpriteLayer
  // follow the same order.
  draw(
    blend: number,
    animDt: number,
    particles: RenderParticle[],
    enemyPosition: (enemyId: number) => { x: number; y: number } | null,
  ): void {
    this.drawProjectiles(blend);
    this.drawParticles(particles);
    this.arcs.clear();
    this.drawLightning(animDt);
    this.drawStuns(animDt, enemyPosition);
  }

  dispose(): void {
    for (const visual of this.projectileVisuals.values()) visual.glow.destroy();
    this.projectileVisuals.clear();
    for (const sprite of this.particleSprites) sprite.destroy();
    this.particleSprites = [];
    this.bolts = [];
    this.stuns = [];
  }

  private drawProjectiles(blend: number): void {
    this.trails.clear();
    for (const visual of this.projectileVisuals.values()) {
      const x = visual.track.x(blend);
      const y = visual.track.y(blend);
      const size = Math.max(5, visual.radius * 3.2);
      visual.glow.position.set(x, y);
      visual.glow.tint = visual.color;
      visual.glow.scale.set(size / 64);
      const tailX = x - (visual.track.currentX - visual.track.previousX) * trailLength;
      const tailY = y - (visual.track.currentY - visual.track.previousY) * trailLength;
      if (Math.abs(tailX - x) + Math.abs(tailY - y) > 0.5) {
        this.trails
          .moveTo(tailX, tailY)
          .lineTo(x, y)
          .stroke({ color: visual.color, width: Math.max(1, visual.radius * 0.9), alpha: 0.45, cap: "round" });
      }
    }
  }

  private drawParticles(particles: RenderParticle[]): void {
    const count = Math.min(particles.length, particleCap);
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
      sprite.visible = true;
      sprite.position.set(particle.x, particle.y);
      sprite.tint = colorToNumber(particle.color);
      sprite.alpha = particle.opacity;
      sprite.scale.set((particle.size * 2.4) / 32);
    }
  }

  private drawLightning(animDt: number): void {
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
      this.arcs.poly(points, false).stroke({ color: lightningColor, width: 5, alpha: 0.25 * alpha, join: "round" });
      this.arcs.poly(points, false).stroke({ color: 0xdff1ff, width: 1.6, alpha, join: "round" });
      bolt.life -= animDt;
    }
    this.bolts = this.bolts.filter((bolt) => bolt.life > 0);
  }

  private drawStuns(animDt: number, enemyPosition: (enemyId: number) => { x: number; y: number } | null): void {
    for (const stun of this.stuns) {
      const target = stun.targetId === null ? null : enemyPosition(stun.targetId);
      const centerX = target?.x ?? stun.x;
      const centerY = target?.y ?? stun.y;
      const lifeRatio = stun.life / stunMarkSeconds;
      const points: number[] = [];
      for (let segment = 0; segment <= stunArcSegments; segment++) {
        const baseAngle = (segment / stunArcSegments) * Math.PI * 2 - Math.PI / 2;
        const jitter = Math.sin(this.stunClock * 20 + segment * 3.7) * stunWiggleRange;
        const radius = stunArcRadius + jitter * 0.5;
        points.push(centerX + Math.cos(baseAngle) * radius, centerY + Math.sin(baseAngle) * radius);
      }
      this.arcs.poly(points, true).stroke({ color: lightningColor, width: 2.5, alpha: 0.3 * lifeRatio });
      this.arcs.poly(points, true).stroke({ color: 0xffffff, width: 1, alpha: 0.5 * lifeRatio });
      stun.life -= animDt;
    }
    this.stuns = this.stuns.filter((stun) => stun.life > 0);
    this.stunClock += animDt;
  }
}
