import { z } from "zod";

export const EconomyContentSchema = z
  .object({
    startingGoldByRegion: z.tuple([z.number(), z.number(), z.number()]),
    // Per entry beyond 1.
    progressiveGoldPerEntry: z.number().int().min(0),
    victoryWave: z.number(),
    // Each owned tower (except the exempt maze pieces) adds goldPerTower to the next build
    // price. A flat surcharge, not a percentage, so late builds of every type cost about
    // the same and cheap towers stop being the obvious way to fill the board.
    buildCostEscalation: z.object({ goldPerTower: z.number().min(0), exemptTypes: z.array(z.string()) }),
    // Paid when a wave is fully cleared (not when its timer expires): base + perWave * wave.
    waveClearGold: z.object({ base: z.number().min(0), perWave: z.number().min(0) }),
    // Calling the next wave once the current one has fully emitted pays this many wave
    // clears' worth of gold, scaled by the fraction of the wave timer still left.
    earlyCallClearGoldMult: z.number().min(0),
    milestoneWaves: z.tuple([z.number(), z.number(), z.number()]),
    milestoneGems: z.record(z.string(), z.number()),
    bonusGemBase: z.number(),
    betweenWavesTimer: z.number(),
    preEmptiveWaveTimer: z.number(),
    difficultyMultMin: z.number(),
    difficultyMultMax: z.number(),
    difficultyMultTick: z.number(),
    regionDifficultyMult: z.number(),
    // Waves over which a later region's HP multiplier ramps from 1 to full.
    regionRampWaves: z.number().positive(),
    // Kill gold scales by (region HP factor) ^ this, so tougher regions pay more but
    // not as much more as their enemies' health grows.
    regionBountyExponent: z.number().min(0),
    difficultyMultGemBase: z.number(),
    mapGemMultipliers: z.array(z.number()).length(36),
    firstTimeMilestoneMult: z.number(),
    // Times the gems of the run, paid on top of them: 2 makes the first full clear pay 3 times as much.
    firstFullClearBonusMult: z.number(),
    generalAddonGemCosts: z.object({
      extraHealth: z.tuple([z.number(), z.number(), z.number()]),
      startingGold: z.tuple([z.number(), z.number(), z.number()]),
      slowHealing: z.tuple([z.number(), z.number(), z.number()]),
      upgradeCostReduction: z.tuple([z.number(), z.number(), z.number()]),
      terrainHeightBonus: z.tuple([z.number(), z.number(), z.number()]),
      terrainHeightRangeBonus: z.tuple([z.number(), z.number(), z.number()]),
      damageMilestoneBonus: z.tuple([z.number(), z.number(), z.number()]),
      enemyWoundDamageReduction: z.tuple([z.number(), z.number(), z.number()]),
      progressiveThirdChoice: z.tuple([z.number()]),
    }),
    slowHealingPerRound: z.tuple([z.number(), z.number(), z.number()]),
    sellOptionGemCost: z.number(),
    sellDiscountPct: z.number(),
    terrainHeightBonusPct: z.tuple([z.number(), z.number(), z.number()]),
    // Share of an enemy's attack damage removed at 1 HP, by tier. Interpolated
    // against the fraction of its max health it has lost (see Enemy.effectiveAttackDamage).
    enemyWoundDamageReductionPct: z.tuple([z.number(), z.number(), z.number()]),
    terrainHeightRangeBonus: z.tuple([z.number(), z.number(), z.number()]),
    upgradeCostReductionPct: z.tuple([z.number(), z.number(), z.number()]),
    startingGoldBonus: z.tuple([z.number(), z.number(), z.number()]),
    startingHealthBonus: z.tuple([z.number(), z.number(), z.number()]),
    startingBaseHealth: z.number(),
    baseGoldCost: z.number(),
    baseLevelHealthMult: z.number(),
    milestoneBonusPct: z.tuple([
      z.tuple([z.number(), z.number()]),
      z.tuple([z.number(), z.number()]),
      z.tuple([z.number(), z.number()]),
    ]),
    milestoneThresholdPerLevelSquared: z.number(),
  })
  .superRefine((content, context) => {
    // GameEngine pays milestoneGems[wave] ?? 0, so a milestone wave with no key
    // silently pays zero gems for that milestone.
    const gemKeys = Object.keys(content.milestoneGems);
    content.milestoneWaves.forEach((milestoneWave, milestoneIndex) => {
      if (!gemKeys.includes(String(milestoneWave))) {
        context.addIssue({
          code: z.ZodIssueCode.custom,
          message: `milestoneGems has no entry for milestoneWaves[${milestoneIndex}] (${milestoneWave})`,
          path: ["milestoneGems"],
        });
      }
    });
  });

export type EconomyContent = z.infer<typeof EconomyContentSchema>;
