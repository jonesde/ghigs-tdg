import type { GemBreakdown } from "./GameRunState.js";
import type { ProgressiveConfig, ProgressiveStamp } from "./grid/ProgressiveMap.js";
import type { MapBuildingSite, MapCacheSite, SupplyDropSite } from "./mapSites.js";
import type { RunBonuses } from "./runBonuses.js";
import type { SellOptionMode } from "./towers/SkillTree.js";

// A run saved at a wave boundary (after a full clear, before the next wave), so it
// holds no enemies, projectiles, or physics state: only what the player built and
// earned. Resuming loads the same map and replays the purchases onto it.
export const runCheckpointVersion = 1;

// The seed of a run that was not given one: tests, balance runs, and checkpoints from before
// runs had their own.
export const defaultRunSeed = 1;

export interface TowerCheckpoint {
  type: string;
  tileX: number;
  tileY: number;
  variant: "A" | "B" | null;
  // Gold paid for the build and each upgrade, in order. Replaying them restores the
  // level and the sell value; a level the save can no longer reach is refunded.
  levelCosts: number[];
  targeting: string;
  fixedAimDir: "N" | "E" | "S" | "W" | null;
  totalDamageDealt: number;
}

export interface SitesCheckpoint {
  supplyDrops: SupplyDropSite[];
  mapCaches: MapCacheSite[];
  mapBuildings: MapBuildingSite[];
  nextSiteId: number;
}

// A progressive board is the seeded start plus its stamp log, so the log rebuilds
// the layout. The offer stream state lets the next hold draw the same blocks the
// player would have seen without the reload.
export interface ProgressiveCheckpoint {
  config: ProgressiveConfig;
  stamps: ProgressiveStamp[];
  offerRngState: number;
}

// What the persist save already holds from this run. Boss and milestone rewards are
// saved as they are earned, so after a reload the save is ahead of the checkpoint.
export interface BankedRunRewards {
  gems: number;
  // Milestone waves this run claimed for the first time. Replaying one is still that first claim.
  firstTimeMilestones: number[];
}

export interface RunCheckpoint {
  version: number;
  // GameEngine.runSeed. Absent on older checkpoints, whose runs all had defaultRunSeed.
  runSeed?: number;
  themeId: string;
  mapIndex: number;
  randomMapParams: Record<string, unknown> | null;
  difficultyTick: number;
  wave: number;
  gold: number;
  baseHealth: number;
  baseLevelCosts: number[];
  baseTargeting: string;
  baseDamageDealt: number;
  towers: TowerCheckpoint[];
  runBonuses: RunBonuses;
  sites: SitesCheckpoint;
  milestoneRewardsClaimed: Record<number, boolean>;
  runGemsEarned: number;
  gemBreakdown: GemBreakdown;
  bossesKilledThisRun: number;
  bossesReachedBaseThisRun: number;
  bossesSpawned: number;
  totalGoldEarned: number;
  progressive?: ProgressiveCheckpoint;
  // Kept current by every persist flush after the checkpoint was stored. Absent on older checkpoints.
  banked?: BankedRunRewards;
  // The Sell Flexibility mode the run was played with, which binds it even when the purchase is
  // refunded later. Absent when it was not bought, and on older checkpoints.
  sellMode?: SellOptionMode;
  // What the run's gems pay at. An older checkpoint was played at difficultyTick throughout.
  lowestDifficultyTick?: number;
}
