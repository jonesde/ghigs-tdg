import { z } from "zod";
import { getGameContent } from "@/content/gameContent.js";
import { MapStyleSchema } from "@/content/schemas/maps.js";
import { TowerIds } from "@/content/towerIds.js";
import { customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { buildingKinds } from "@/sim/mapSites.js";
import { bonusIds, keystoneIds } from "@/sim/runBonuses.js";
import { type RunCheckpoint, runCheckpointVersion } from "@/sim/runCheckpoint.js";
import { sellOptionModes } from "@/sim/towers/SkillTree.js";
import { towerTargetingModes } from "@/sim/validateCommand.js";

// Every field restoreCheckpoint reads. A missing one would throw inside the worker or
// leave NaN in the run, and the same save would fail again on each Continue.
const count = z.number().int().min(0);
const amount = z.number().min(0);
const tile = z.number().int();
const seed = z.number();
// The custom map dialogs have accepted fractions, and such a map plays.
const mapLevel = z.number().min(1);
const targeting = z.string().refine((mode) => towerTargetingModes.has(mode));
const perTowerType = z.partialRecord(z.enum(TowerIds), z.number());

const TowerCheckpointSchema = z.object({
  type: z.enum(TowerIds),
  tileX: tile,
  tileY: tile,
  variant: z.enum(["A", "B"]).nullable(),
  levelCosts: z.array(amount).min(1),
  targeting,
  fixedAimDir: z.enum(["N", "E", "S", "W"]).nullable(),
  totalDamageDealt: amount,
});

const RunBonusesSchema = z.object({
  damageMult: z.number(),
  fireRateMult: z.number(),
  healthMult: z.number(),
  rangeMult: z.number(),
  bountyMult: z.number(),
  slowMult: z.number(),
  armorMult: z.number(),
  typeDamageMult: perTowerType,
  typeFireRateMult: perTowerType,
  typeHealthMult: perTowerType,
  typeRangeMult: perTowerType,
  keystones: z.partialRecord(z.enum(keystoneIds), z.literal(true)),
});

const bonusId = z.enum(bonusIds);
const packageFields = {
  id: z.number().int(),
  tileX: tile,
  tileY: tile,
  offer: z.tuple([bonusId, bonusId, bonusId]),
  specialistType: z.enum(TowerIds).exactOptional(),
};

const SitesSchema = z.object({
  supplyDrops: z.array(z.object(packageFields)),
  mapCaches: z.array(z.object({ ...packageFields, hp: z.number(), maxHp: z.number(), unlocked: z.boolean() })),
  mapBuildings: z.array(
    z.object({ id: z.number().int(), kind: z.enum(buildingKinds), tileX: tile, tileY: tile, active: z.boolean() }),
  ),
  nextSiteId: z.number().int(),
});

const BreakdownEntrySchema = z.object({ base: amount, afterDiff: amount, afterRegion: amount, afterFirstTime: amount });

export const ProgressiveConfigSchema = z.object({
  regionId: z.number().int().min(0).max(2),
  level: mapLevel,
  entryCount: z.number().int().min(1).max(4),
  seed,
});

const ProgressiveCheckpointSchema = z.object({
  config: ProgressiveConfigSchema,
  stamps: z.array(
    z.object({ templateIndex: count, rotation: z.number().int(), blockX: tile, blockY: tile, fill: z.boolean() }),
  ),
  offerRngState: z.number(),
});

// The bounds are the ones the Generate Map dialog enforces.
export const RandomMapParamsSchema = z.looseObject({
  width: z.number().int().min(15).max(50),
  height: z.number().int().min(15).max(50),
  level: mapLevel,
  style: MapStyleSchema,
  regionId: z.number().int().min(0).max(2),
  seed,
});

export const RunCheckpointSchema = z
  .object({
    version: z.literal(runCheckpointVersion),
    runSeed: count.exactOptional(),
    themeId: z.string(),
    mapIndex: z.number().int().min(customProgressiveMapIndex),
    randomMapParams: RandomMapParamsSchema.nullable(),
    difficultyTick: amount,
    wave: count.max(getGameContent().economy.victoryWave - 1),
    gold: amount,
    baseHealth: z.number().positive(),
    baseLevelCosts: z.array(amount),
    baseTargeting: targeting,
    baseDamageDealt: amount,
    towers: z.array(TowerCheckpointSchema),
    runBonuses: RunBonusesSchema,
    sites: SitesSchema,
    milestoneRewardsClaimed: z.record(z.string(), z.boolean()),
    runGemsEarned: amount,
    gemBreakdown: z.object({
      bossKills: BreakdownEntrySchema,
      milestones: BreakdownEntrySchema,
      waveCompletion: BreakdownEntrySchema,
      firstClearBonus: amount,
    }),
    bossesKilledThisRun: count,
    bossesReachedBaseThisRun: count,
    bossesSpawned: count,
    totalGoldEarned: amount,
    progressive: ProgressiveCheckpointSchema.exactOptional(),
    banked: z.object({ gems: amount, firstTimeMilestones: z.array(count) }).exactOptional(),
    sellMode: z.enum(sellOptionModes).exactOptional(),
    lowestDifficultyTick: amount.exactOptional(),
  })
  .refine((checkpoint) => checkpoint.mapIndex !== customRandomMapIndex || checkpoint.randomMapParams !== null)
  .refine(
    (checkpoint) => checkpoint.mapIndex !== customProgressiveMapIndex || checkpoint.progressive !== undefined,
  ) satisfies z.ZodType<RunCheckpoint>;
