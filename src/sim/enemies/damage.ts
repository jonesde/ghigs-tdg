// How one application of damage interacts with an enemy's shield and armor. A
// projectile carries these fields itself, so the hot path passes the projectile
// straight through instead of allocating a modifier object per hit.
export interface DamageModifiers {
  // Skips the shield entirely (Ice Shatter, damage over time, instant kills).
  readonly shieldPiercing: boolean;
  // Fraction of flat armor ignored: 0 takes all of it, 1 ignores it.
  readonly armorPierce: number;
  // Multiplier on damage dealt to a shield; HP damage after the shield breaks is unscaled.
  readonly shieldBreaker: number;
  // One tick of a continuing effect, which draws no hit reaction.
  readonly overTime?: boolean;
}

export const plainHit: DamageModifiers = { shieldPiercing: false, armorPierce: 0, shieldBreaker: 1 };

// Shocks and reflected damage arrive in small, frequent packets that flat armor
// would erase entirely; they still hit the shield first.
export const armorIgnoringHit: DamageModifiers = { shieldPiercing: false, armorPierce: 1, shieldBreaker: 1 };

// Damage over time and instant kills: past both shield and armor, still reduced by resist.
export const trueDamage: DamageModifiers = { shieldPiercing: true, armorPierce: 1, shieldBreaker: 1 };

// Burn lands every tick. Counting each as a hit would hold the renderer in one endless hit reaction.
export const burnDamage: DamageModifiers = { ...trueDamage, overTime: true };

export function damageAfterArmor(amount: number, armor: number, armorPierce: number, minFraction: number): number {
  const effectiveArmor = armor * (1 - armorPierce);
  if (effectiveArmor <= 0) return amount;
  return Math.max(amount * minFraction, amount - effectiveArmor);
}
