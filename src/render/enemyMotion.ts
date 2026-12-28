import { getGameContent } from "@/content/gameContent.js";
import { GRID_TILE_SIZE } from "@/content/gridConstants.js";
import type { EnemySnapshot } from "@/sim/SimulationSnapshot.js";

// How much backward movement forward movement has to make up for before the feet step again.
// Neighbors in a queue shake a body back and forth by less than this. After a longer way back
// the enemy walks it again, and must step while it does.
const longestStepDebt = GRID_TILE_SIZE / 4;
const hitDipSeconds = 0.12;
const hitDipDepth = 0.08;
// Rapid fire would otherwise turn the dip into a constant tremble.
const hitDipIntervalSeconds = 0.25;

export function enemyFlies(enemy: EnemySnapshot): boolean {
  return (enemy.flyingHeight ?? 0) > 0;
}

// Other bodies push a parked or stunned enemy around, and a second hit can throw one forward.
// Neither may look like walking.
function isMovedByOthers(enemy: EnemySnapshot): boolean {
  return enemy.parked || enemy.thrown || enemy.statusEffects.some((effect) => effect.kind === "stun");
}

function loopedFrameIndex(elapsedSeconds: number, duration: number, frameCount: number): number {
  if (duration <= 0 || frameCount <= 1) return 0;
  return Math.floor((elapsedSeconds / duration) * frameCount) % frameCount;
}

// The attack frame that shows now, or -1 while no attack plays.
export function attackFrameIndex(enemy: EnemySnapshot, duration: number, frameCount: number): number {
  const secondsSinceAttack = enemy.gameSeconds - enemy.attackAnimTime;
  if (frameCount === 0 || enemy.attackAnimTime <= 0 || secondsSinceAttack >= duration) return -1;
  return loopedFrameIndex(secondsSinceAttack, duration, frameCount);
}

// The walk and hit state of one enemy that a single snapshot cannot tell. The WebGL layer and
// the SVG fallback keep one per enemy id, so both animate by the same rules.
export class EnemyMotion {
  private lastX: number;
  private lastY: number;
  private stepDebt = 0;
  // Seconds of walking at the type's base speed, which is what the walking clip is timed for.
  private walkSeconds = 0;
  private hitDipStartedAt = Number.NEGATIVE_INFINITY;

  constructor(enemy: EnemySnapshot) {
    this.lastX = enemy.x;
    this.lastY = enemy.y;
  }

  // Call once for every new snapshot that carries the enemy.
  observe(enemy: EnemySnapshot): void {
    const deltaX = enemy.x - this.lastX;
    const deltaY = enemy.y - this.lastY;
    this.lastX = enemy.x;
    this.lastY = enemy.y;
    if (!isMovedByOthers(enemy)) {
      const forwardDistance = deltaX * Math.cos(enemy.angle) + deltaY * Math.sin(enemy.angle);
      const steppedDistance = Math.max(0, forwardDistance - this.stepDebt);
      this.stepDebt = Math.min(longestStepDebt, Math.max(0, this.stepDebt - forwardDistance));
      const baseSpeed = (getGameContent().enemies.types[enemy.type]?.speed ?? 1) * GRID_TILE_SIZE;
      this.walkSeconds += steppedDistance / baseSpeed;
    }
    if (enemy.hitAnimTime > 0 && enemy.hitAnimTime - this.hitDipStartedAt >= hitDipIntervalSeconds) {
      this.hitDipStartedAt = enemy.hitAnimTime;
    }
  }

  // Deepest at the hit itself: at 8x one snapshot step is longer than the whole dip, and a dip
  // that eases in would never show.
  hitScale(gameSeconds: number): number {
    const secondsSinceHit = gameSeconds - this.hitDipStartedAt;
    if (secondsSinceHit < 0 || secondsSinceHit >= hitDipSeconds) return 1;
    return 1 - hitDipDepth * (1 - secondsSinceHit / hitDipSeconds);
  }

  // Wings and rotors keep turning in place; only feet need ground to cover.
  walkFrameIndex(enemy: EnemySnapshot, duration: number, frameCount: number): number {
    return loopedFrameIndex(enemyFlies(enemy) ? enemy.gameSeconds : this.walkSeconds, duration, frameCount);
  }
}
