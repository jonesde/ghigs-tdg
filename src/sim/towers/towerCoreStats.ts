import { applyVariantOps, type TowerVariantStats } from "@/content/applyVariantOps.js";
import { getGameContent } from "@/content/gameContent.js";
import type { TowerBase } from "@/content/schemas/towers.js";
import type { TowerId } from "@/content/towerIds.js";

// Shape of a tower's base config as stored on the Tower instance: the pack's
// towers.base entry plus `pierce`, which variants add rather than the pack declare.
export interface TowerBaseConfig extends TowerBase {
  pierce?: number | undefined;
}

export interface TowerCoreStats extends TowerVariantStats {
  groundOnly: boolean;
}

// Merges a tower's active variant `settings` over its base entry. This is the
// single source of truth for all base stat reads, so any variant can override
// any base field (knockback, damage, health, projSpeed, …) declaratively.
export function resolveEffectiveBase(base: TowerBaseConfig, type: TowerId, variant: "A" | "B" | null): TowerBaseConfig {
  const variantSettings = variant ? getGameContent().towers.variants[type]?.[variant]?.settings : undefined;
  if (!variantSettings) return base;
  return {
    ...base,
    ...variantSettings,
    range: variantSettings.range ?? base.range,
    damage: variantSettings.damage ?? base.damage,
    fireRate: variantSettings.fireRate ?? base.fireRate,
    health: variantSettings.health ?? base.health,
  };
}

// The rate ceiling keeps shots countable and readable; rate past it becomes damage per
// shot, so a fast tower keeps the value of every rate bonus instead of losing it.
export function foldRateOverflow(damage: number, fireRate: number, maxFireRate: number) {
  if (fireRate <= maxFireRate) return { damage, fireRate };
  return { damage: (damage * fireRate) / maxFireRate, fireRate: maxFireRate };
}

// Base + level scaling + specialization, with no add-on, terrain, milestone, or
// difficulty input. Tower._computeStats starts from this and layers the
// save-dependent bonuses on top; the help dialog reads it directly for the
// plain per-level progression.
export function computeTowerCoreStats(
  base: TowerBaseConfig,
  type: TowerId,
  level: number,
  variant: "A" | "B" | null,
): TowerCoreStats {
  const tuning = getGameContent().towers.tuning;
  const effectiveBase = resolveEffectiveBase(base, type, variant);
  let stats: TowerVariantStats = {
    range: effectiveBase.range * tuning.levelRangeMult ** (level - 1),
    damage: effectiveBase.damage * tuning.levelDmgMult ** (level - 1),
    fireRate: effectiveBase.fireRate * tuning.levelRateMult ** (level - 1),
    splash: (effectiveBase.splash || 0) * tuning.levelSplashMult ** (level - 1),
    chain: effectiveBase.chain || 0,
    stun: effectiveBase.stun || 0,
    pierce: effectiveBase.pierce || 0,
    pierceFalloff: effectiveBase.pierceFalloff || 0,
    slowAmt: effectiveBase.slowAmt || 0,
    slowDur: effectiveBase.slowDur || 0,
    executeThreshold: 0,
    napalm: false,
    stormcall: false,
    knockbackBase: effectiveBase.knockbackBase ?? 0,
    knockbackScale: effectiveBase.knockbackScale ?? 0,
    thornReflectPct: 0,
    fenceDamage: 0,
    fenceStun: 0,
    healthMult: 1,
    shieldPiercing: false,
    armorPierce: effectiveBase.armorPierce ?? 0,
    shieldBreaker: effectiveBase.shieldBreaker ?? 1,
  };

  if (level >= 5 && variant) {
    const variantConfig = getGameContent().towers.variants[type]?.[variant];
    if (variantConfig?.statOps?.length) stats = applyVariantOps(stats, variantConfig.statOps, level - 5);
  }

  // Hard ceiling after level scaling and variant ops. Help reads this value, so a
  // later level cannot advertise a rate the tower is not allowed to fire.
  const folded = foldRateOverflow(stats.damage, stats.fireRate, tuning.maxFireRate);
  stats.damage = folded.damage;
  stats.fireRate = folded.fireRate;
  stats.armorPierce = Math.min(1, stats.armorPierce);

  return { ...stats, groundOnly: effectiveBase.groundOnly ?? false };
}

// Health growth is tuned independently of the damage growth (levelHealthMult
// vs levelDmgMult). `healthMult` carries the variant multiplier (and, for the
// live Tower, any add-on multiplier layered on top of it).
export function computeTowerMaxHealth(
  base: TowerBaseConfig,
  type: TowerId,
  level: number,
  variant: "A" | "B" | null,
  healthMult: number,
): number {
  const effectiveBase = resolveEffectiveBase(base, type, variant);
  return effectiveBase.health * getGameContent().towers.tuning.levelHealthMult ** (level - 1) * healthMult;
}
