import { getGameContent } from "@/content/gameContent.js";
import type { Enemy } from "@/sim/enemies/Enemy.js";

// Single knockback protocol: impulse + ballistic window + motion-lock release. Every
// knockback caller routes through here so parked enemies can be knocked (the lock is
// cleared; ContactProcessor re-parks next step when the contact is still live) and
// every launch gets the same crowd-suppression window. Stacked impulses can carry a
// body past a wall in one step, so CCD is on for the window. Crowd velocity itself is
// restored on window expiry by CrowdManager.update falling through to the steering
// write. Ballistic seconds override is test-only; production passes the tuned value.
export function launchEnemy(
  enemy: Enemy,
  impulseX: number,
  impulseY: number,
  ballisticSeconds: number = getGameContent().enemies.knockbackBallisticSeconds,
): void {
  if (!enemy.body || enemy.removed) return;
  enemy.body.applyImpulse({ x: impulseX, y: impulseY }, true);
  enemy.ballisticTimer = Math.max(enemy.ballisticTimer, ballisticSeconds);
  enemy.motionLock = "none";
  enemy.body.enableCcd(true);
}

// Counts the ballistic window down and returns whether the body still belongs to the
// impulse. On the tick it ends, CCD goes back to what the walking speed needs.
export function tickBallisticWindow(enemy: Enemy, deltaSeconds: number): boolean {
  if (enemy.ballisticTimer <= 0) return false;
  enemy.ballisticTimer = Math.max(0, enemy.ballisticTimer - deltaSeconds);
  if (enemy.ballisticTimer > 0) return true;
  enemy.body?.enableCcd(enemy.walkingNeedsCcd);
  return false;
}
