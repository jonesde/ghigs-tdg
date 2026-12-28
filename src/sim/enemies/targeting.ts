export interface TargetingTower {
  tileX: number;
  tileY: number;
  health: number;
  enemyAttackImmune: boolean;
}

const ENGAGEMENT_POLICIES = new Set(["base", "nearest", "strongest", "weakest", "strongestAhead"]);

// Modes that replace the stuck auto-siege. Unknown strings and "default" (stored as null) do not.
export function isEngagementPolicy(mode: string | null): boolean {
  return mode !== null && ENGAGEMENT_POLICIES.has(mode);
}

function tileDistanceSquared(originX: number, originY: number, tileX: number, tileY: number): number {
  const deltaX = originX - tileX;
  const deltaY = originY - tileY;
  return deltaX * deltaX + deltaY * deltaY;
}

// Strictly nearer, then smaller tileY, then smaller tileX. Equal tiles keep the current choice.
function isNearerTieBreak<T extends TargetingTower>(
  enemyTileX: number,
  enemyTileY: number,
  candidate: T,
  current: T,
): boolean {
  const candidateDistance = tileDistanceSquared(enemyTileX, enemyTileY, candidate.tileX, candidate.tileY);
  const currentDistance = tileDistanceSquared(enemyTileX, enemyTileY, current.tileX, current.tileY);
  if (candidateDistance !== currentDistance) return candidateDistance < currentDistance;
  if (candidate.tileY !== current.tileY) return candidate.tileY < current.tileY;
  return candidate.tileX < current.tileX;
}

const orthogonalOffsets = [
  [0, -1],
  [0, 1],
  [-1, 0],
  [1, 0],
] as const;

// Steps to the base from a tower on a path tile. The walk field reads -1 on the tile itself,
// because the tower blocks it, so this is the smallest distance among the open tiles beside it.
// -1 when none of them reaches the base.
export function towerDistanceToBase(
  tileX: number,
  tileY: number,
  distanceAt: (tileX: number, tileY: number) => number,
): number {
  const ownDistance = distanceAt(tileX, tileY);
  if (ownDistance >= 0) return ownDistance;
  let smallest = -1;
  for (const [offsetX, offsetY] of orthogonalOffsets) {
    const distance = distanceAt(tileX + offsetX, tileY + offsetY);
    if (distance >= 0 && (smallest < 0 || distance < smallest)) smallest = distance;
  }
  return smallest;
}

// Picks the live tower an engagement policy sieges. "base", "default", and unknown modes return null
// (the caller paths to the base). strongestAhead requires both distances >= 0 and a tower no farther
// from the base than the enemy: beside its target an enemy can stand at the same distance.
// A terrain tower is immune to contact attacks, so sieging one would never end.
export function selectTargetingTower<T extends TargetingTower>(
  mode: string | null,
  enemyTileX: number,
  enemyTileY: number,
  enemyDistanceToBase: number,
  towers: readonly T[],
  towerDistanceAt: (tileX: number, tileY: number) => number,
): T | null {
  if (mode !== "nearest" && mode !== "strongest" && mode !== "weakest" && mode !== "strongestAhead") {
    return null;
  }
  let chosen: T | null = null;
  for (const tower of towers) {
    if (tower.enemyAttackImmune) continue;
    if (mode === "strongestAhead") {
      const towerDistance = towerDistanceAt(tower.tileX, tower.tileY);
      if (towerDistance < 0 || enemyDistanceToBase < 0 || towerDistance > enemyDistanceToBase) continue;
    }
    if (!chosen) {
      chosen = tower;
      continue;
    }
    if (mode === "strongest" || mode === "strongestAhead") {
      if (tower.health !== chosen.health) {
        if (tower.health > chosen.health) chosen = tower;
        continue;
      }
    } else if (mode === "weakest") {
      if (tower.health !== chosen.health) {
        if (tower.health < chosen.health) chosen = tower;
        continue;
      }
    }
    if (isNearerTieBreak(enemyTileX, enemyTileY, tower, chosen)) chosen = tower;
  }
  return chosen;
}
