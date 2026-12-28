// World units each enemy type is drawn at. The WebGL renderer, the SVG fallback, and the
// overlays read this one table, so bars, labels, stun rings, and death clips fit the sprite.
// Collision radii live in enemies.json and are not affected. A lane is 36 units wide.
const enemyDrawSizes: Record<string, number> = {
  minion: 24,
  runner: 28,
  tank: 34,
  shielded: 29,
  healer: 27,
  mender: 34,
  boss: 45,
  flyer: 27,
  jet: 28,
  aegis: 31,
  skyhold: 38,
  broodwing: 38,
};

const fallbackDrawSize = 27;

export function enemyDrawSize(enemyType: string): number {
  return enemyDrawSizes[enemyType] ?? fallbackDrawSize;
}

export const enemyBarHeight = 3;

export function enemyBarWidth(drawSize: number): number {
  return Math.max(20, Math.min(36, drawSize * 0.9));
}

// Offset of the bar's top edge from the enemy's center.
export function enemyBarTop(drawSize: number): number {
  return -drawSize / 2 - 4;
}

export function enemyLabelBottom(drawSize: number): number {
  return enemyBarTop(drawSize) - 3;
}

export function enemyStunRadius(drawSize: number): number {
  return drawSize * 0.52;
}

export function enemyDeathSize(drawSize: number): number {
  return drawSize * 1.05;
}
