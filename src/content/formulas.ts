import type { EnemiesContent } from "./schemas/enemies.js";

export function enemyLevelMult(level: number, coeffs: EnemiesContent["levelHpMult"]): number {
  return coeffs.intercept + coeffs.slopePerLevel * (level - 1);
}

// An enemy level is this wave term plus the map's level (ramped in over the first waves).
export function waveLevelTerm(wave: number): number {
  return Math.floor(wave / 3);
}

export function mapLevelOfEnemy(level: number, wave: number): number {
  return Math.max(1, level - waveLevelTerm(wave));
}

// The map's part of the level pays more than the wave's part: a harder map has to fund
// its extra HP from the first wave, while gold growth inside one run stays limited.
export function bountyLevelFactor(level: number, wave: number, enemies: EnemiesContent): number {
  const mapLevel = mapLevelOfEnemy(level, wave);
  return 1 + enemies.bountyLevelGrowth * (level - 1) + enemies.bountyMapLevelGrowth * (mapLevel - 1);
}

// laterWaveBountyMult applies only after bountyFullThroughWave, so the walk from the
// first boss to the second does not fund another level-2 army.
export function enemyBounty(baseBounty: number, level: number, wave: number, enemies: EnemiesContent): number {
  const waveFactor = wave <= enemies.bountyFullThroughWave ? 1 : enemies.laterWaveBountyMult;
  return Math.ceil(baseBounty * bountyLevelFactor(level, wave, enemies) * waveFactor);
}

export function formatEnemyLevelMult(coeffs: EnemiesContent["levelHpMult"]): string {
  return `${coeffs.intercept} + ${coeffs.slopePerLevel}*(level-1)`;
}
