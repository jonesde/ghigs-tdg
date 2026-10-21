import { enemyBounty, enemyLevelMult } from "@/content/formulas.js";
import { getGameContent } from "@/content/gameContent.js";

interface EnemyCombatMeta {
  baseHp: number;
  bounty: number;
  attackDamage: number;
  attackSpeed: number;
  shield?: number | undefined;
  armor?: number | undefined;
}

export interface EnemyWaveStats {
  maxHp: number;
  attackDamage: number;
  // Damage one hit deals to the base: the type's unscaled attack times difficulty and
  // region only, so base health reads as a count of leaks at every wave.
  baseAttackDamage: number;
  attackDps: number;
  bounty: number;
  shield: number;
  armor: number;
}

// Level growth keeps higher-level maps paid. laterWaveBountyMult applies only
// after bountyFullThroughWave, so the walk from the first boss to the second
// does not fund another level-2 army.
export function enemyLevelBounty(baseBounty: number, level: number, wave: number): number {
  return enemyBounty(
    baseBounty,
    level,
    wave,
    getGameContent().enemies.bountyLevelGrowth,
    getGameContent().enemies.bountyFullThroughWave,
    getGameContent().enemies.laterWaveBountyMult,
  );
}

// HP and damage scale independently: each has its own level coefficients
// (linear in level) and its own wave coefficient (linear in wave), times a late
// factor 1 + growth * (wave - lateWaveStartWave) that is exactly 1 through the start
// wave and continuous after it. Difficulty is a single shared multiplier over both.
// HP = baseHp * enemyLevelMult(level, enemies.levelHpMult) * (1 + enemies.waveHpMult*(wave-1)) * lateHpMult(wave) * diffMult
// Damage = attackDamage * enemyLevelMult(level, enemies.levelDamageMult) * (1 + enemies.waveDamageMult*(wave-1)) * lateDamageMult(wave) * diffMult
// Shield scales with exactly the same HP factors: shielded types carry a shield
// instead of health, so the shield:HP ratio is constant across the run.
export function lateHpMult(wave: number): number {
  const pastStart = Math.max(0, wave - getGameContent().enemies.lateWaveStartWave);
  return 1 + getGameContent().enemies.lateWaveHpGrowth * pastStart;
}

export function lateDamageMult(wave: number): number {
  const pastStart = Math.max(0, wave - getGameContent().enemies.lateWaveStartWave);
  return 1 + getGameContent().enemies.lateWaveDamageGrowth * pastStart;
}

export function computeEnemyWaveStats(
  meta: EnemyCombatMeta,
  level: number,
  wave: number,
  difficultyTick: number,
  regionFactor = 1,
): EnemyWaveStats {
  const waveHpMult = 1 + getGameContent().enemies.waveHpMult * (wave - 1);
  const waveDamageMult = 1 + getGameContent().enemies.waveDamageMult * (wave - 1);
  const economy = getGameContent().economy;
  const difficultyMult = (difficultyTick || 0) * economy.difficultyMultTick + 1;
  // A later region's multiplier eases in over its first regionRampWaves waves, so
  // its opening is learnable and its wall arrives sooner than the first region's.
  const regionRamp = Math.min(1, wave / economy.regionRampWaves);
  const effectiveRegion = 1 + ((regionFactor || 1) - 1) * regionRamp;
  const diffMult = difficultyMult * effectiveRegion;
  const levelHpMult = enemyLevelMult(level, getGameContent().enemies.levelHpMult);
  const hpMult = levelHpMult * waveHpMult * lateHpMult(wave) * diffMult;
  const attackDamage =
    meta.attackDamage *
    enemyLevelMult(level, getGameContent().enemies.levelDamageMult) *
    waveDamageMult *
    lateDamageMult(wave) *
    diffMult;
  return {
    maxHp: meta.baseHp * hpMult,
    attackDamage,
    // Leaks cost the same at every region, so base health means the same thing on
    // every map; difficulty still makes them hurt more.
    baseAttackDamage: meta.attackDamage * difficultyMult,
    attackDps: attackDamage * meta.attackSpeed,
    // Tougher regions pay more per kill, by a fractional power of their HP factor.
    bounty: Math.ceil(enemyLevelBounty(meta.bounty, level, wave) * effectiveRegion ** economy.regionBountyExponent),
    shield: meta.shield ? meta.shield * hpMult : 0,
    armor: meta.armor ? meta.armor * enemyLevelMult(level, getGameContent().enemies.levelArmorMult) : 0,
  };
}
