// @ts-nocheck
import { getGameContent } from "@/content/gameContent.js";
import { applyCommand } from "@/sim/applyCommand.js";
import type { Command } from "@/sim/Command.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { createDefaultPersistState, type PersistState } from "@/sim/PersistState.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { baseSelectionId } from "@/sim/towers/BaseDefense.js";
import type { Tower } from "@/sim/towers/Tower.js";
import { createTestThemeBundle, MockHostBindings } from "../helpers/mock-stores";

export type UnlockProfile = "fresh" | "mid" | "late" | "full";

export type BotCommand = Command extends infer Each ? (Each extends Command ? Omit<Each, "commandId"> : never) : never;

export interface BotContext {
  engine: GameEngine;
  // Applies a command through the same validation + dispatch the worker uses, and
  // books any gold drop it causes against the given spend category.
  issue(command: BotCommand, spendCategory?: SpendCategory): boolean;
}

export type SpendCategory = "build" | "upgrade" | "base" | "cache" | "other";

export interface BalanceBot {
  name: string;
  decide(context: BotContext): void;
}

export interface WaveMetrics {
  wave: number;
  waveSeconds: number;
  goldAtStart: number;
  goldEarned: number;
  goldSpent: Record<SpendCategory, number>;
  enemyHpSpawned: number;
  enemiesSpawned: number;
  towerPaperDps: number;
  basePaperDps: number;
  towerCount: number;
  meanTowerLevel: number;
  baseLevel: number;
  baseHealth: number;
  maxBaseHealth: number;
  baseDamageTaken: number;
}

export interface BalanceRunResult {
  bot: string;
  mapIndex: number;
  profile: UnlockProfile;
  difficultyTick: number;
  finalWave: number;
  victory: boolean;
  simSeconds: number;
  wallMs: number;
  waves: WaveMetrics[];
  towerMix: Record<string, number>;
  // Damage dealt over the whole run by each tower type (towers alive at the end).
  damageByType: Record<string, number>;
  baseDamageDealt: number;
}

export interface BalanceRunOptions {
  bot: BalanceBot;
  mapIndex: number;
  profile: UnlockProfile;
  difficultyTick?: number;
  maxWave?: number;
  decisionIntervalSeconds?: number;
  timeScale?: number;
  // 0 plays the map's own waves. Any other number draws other waves of the same size and level.
  waveSeedOffset?: number;
  // A campaign passes its own persist state so gems and unlocks carry between runs;
  // the unlock profile is then ignored.
  persist?: PersistState;
}

export function applyUnlockProfile(persist: PersistState, profile: UnlockProfile): void {
  if (profile === "fresh") return;
  // late: every tower and base level, first tier of the general add-ons; full: everything.
  const full = profile === "full" || profile === "late";
  for (const unlocks of Object.values(persist.unlocked)) {
    unlocks.levels = unlocks.levels.map((_, index) => full || index < 5);
    unlocks.variantA = unlocks.variantA.map((_, index) => full || index === 0);
    unlocks.variantB = unlocks.variantB.map((_, index) => full || index === 0);
    if (full) unlocks.addons = unlocks.addons.map(() => true);
  }
  persist.baseUnlocks.levels = persist.baseUnlocks.levels.map((_, index) => full || index < 5);
  if (!full) return;
  // Everything a finished skill tree holds, top tier of every general add-on included.
  const addons = persist.generalAddons;
  for (const key of [
    "extraHealth",
    "startingGold",
    "upgradeCostReduction",
    "terrainHeightBonus",
    "terrainHeightRangeBonus",
    "damageMilestoneBonus",
    "enemyWoundDamageReduction",
    "slowHealing",
  ]) {
    addons[key] = profile === "full" ? 2 : 0;
  }
}

export function towerPaperDps(tower: Tower): number {
  if (tower.isGhost) return 0;
  const stats = tower.stats;
  const chainTargets = 1 + (stats.chain ?? 0);
  return stats.damage * stats.fireRate * chainTargets;
}

function basePaperDps(engine: GameEngine): number {
  const defense = engine.baseDefense;
  if (!defense) return 0;
  const shortGun = defense.shortGun();
  const longGun = defense.longGun();
  const shortDps = shortGun ? shortGun.damage * shortGun.fireRate * defense.shortSentries.length : 0;
  const longDps = longGun ? longGun.damage * longGun.fireRate * defense.longSentries.length : 0;
  return shortDps + longDps;
}

function emptySpend(): Record<SpendCategory, number> {
  return { build: 0, upgrade: 0, base: 0, cache: 0, other: 0 };
}

export function runBalance(options: BalanceRunOptions): BalanceRunResult {
  const wallStartedAt = performance.now();
  const persist = options.persist ?? createDefaultPersistState();
  if (!options.persist) applyUnlockProfile(persist, options.profile);
  // BALANCE_LOCK_ADDONS=basic:2,basic:1 locks tower add-ons for ablation runs.
  for (const entry of (process.env.BALANCE_LOCK_ADDONS ?? "").split(",").filter(Boolean)) {
    const [towerType, index] = entry.split(":");
    persist.unlocked[towerType].addons[Number(index)] = false;
  }
  persist.difficulty.multiplierTick = options.difficultyTick ?? 0;
  const engine = new GameEngine(persist, createTestThemeBundle(), new MockHostBindings(), options.mapIndex);
  engine.loadMap(options.mapIndex);
  if (options.waveSeedOffset) {
    engine.waveManager.compositionSeed += options.waveSeedOffset;
    // Loading the map drew wave 1 for the preview already.
    engine.waveManager.upcoming = null;
  }

  const maxWave = options.maxWave ?? getGameContent().economy.victoryWave;
  const stepSeconds = stepSecondsForTimeScale(options.timeScale ?? 8);
  const decisionInterval = options.decisionIntervalSeconds ?? 1;
  let nextCommandId = 1;
  let spentThisWave = emptySpend();

  const context: BotContext = {
    engine,
    issue(command, spendCategory = "other") {
      const goldBefore = engine.runState.gold;
      const applied = applyCommand(engine, { ...command, commandId: nextCommandId++ } as Command);
      const spent = goldBefore - engine.runState.gold;
      if (spent > 0) spentThisWave[spendCategory] += spent;
      return applied;
    },
  };

  if (engine.runState.state === GameState.PAUSED) engine.togglePause();

  const waves: WaveMetrics[] = [];
  const seenEnemyIds = new Set<number>();
  let trackedWave = engine.runState.currentWave;
  let waveStartedAt = 0;
  let goldAtStart = engine.runState.gold;
  let goldEarned = 0;
  let enemyHpSpawned = 0;
  let enemiesSpawned = 0;
  let baseHealthAtStart = engine.runState.baseHealth;
  let simSeconds = 0;
  let sinceDecision = decisionInterval;

  const closeWave = (): void => {
    const towers = engine.towerManager?.towers ?? [];
    const towerDps = towers.reduce((sum, tower) => sum + towerPaperDps(tower), 0);
    waves.push({
      wave: trackedWave,
      waveSeconds: simSeconds - waveStartedAt,
      goldAtStart,
      goldEarned,
      goldSpent: spentThisWave,
      enemyHpSpawned,
      enemiesSpawned,
      towerPaperDps: towerDps,
      basePaperDps: basePaperDps(engine),
      towerCount: towers.length,
      meanTowerLevel: towers.length ? towers.reduce((sum, tower) => sum + tower.level, 0) / towers.length : 0,
      baseLevel: engine.baseDefense?.level ?? 1,
      baseHealth: engine.runState.baseHealth,
      maxBaseHealth: engine.runState.maxBaseHealth,
      baseDamageTaken: Math.max(0, baseHealthAtStart - engine.runState.baseHealth),
    });
    waveStartedAt = simSeconds;
    goldAtStart = engine.runState.gold;
    goldEarned = 0;
    enemyHpSpawned = 0;
    enemiesSpawned = 0;
    spentThisWave = emptySpend();
    baseHealthAtStart = engine.runState.baseHealth;
  };

  const terminal = (): boolean =>
    engine.runState.state === GameState.GAME_OVER || engine.runState.state === GameState.VICTORY;

  while (!terminal() && engine.runState.currentWave <= maxWave) {
    if (sinceDecision >= decisionInterval || engine.runState.bonusPicker || engine.progressivePlacementHold) {
      sinceDecision = 0;
      options.bot.decide(context);
    }
    if (engine.runState.state === GameState.PAUSED) {
      // A picker or placement hold the bot did not resolve would stall the run forever.
      if (engine.runState.bonusPicker) context.issue({ type: "action:dismissBonus" });
      else if (engine.progressivePlacementHold) break;
      else engine.togglePause();
      continue;
    }
    const goldBeforeStep = engine.runState.gold;
    engine.update(stepSeconds);
    simSeconds += stepSeconds;
    sinceDecision += stepSeconds;
    const goldDelta = engine.runState.gold - goldBeforeStep;
    if (goldDelta > 0) goldEarned += goldDelta;

    for (const enemy of engine.enemyManager?.enemies ?? []) {
      if (seenEnemyIds.has(enemy.id)) continue;
      seenEnemyIds.add(enemy.id);
      enemyHpSpawned += enemy.maxHp + (enemy.maxShield ?? 0);
      enemiesSpawned++;
    }
    if (engine.runState.currentWave !== trackedWave) {
      if (trackedWave > 0) closeWave();
      else waveStartedAt = simSeconds;
      trackedWave = engine.runState.currentWave;
    }
  }
  if (trackedWave > 0) closeWave();

  const towerMix: Record<string, number> = {};
  const damageByType: Record<string, number> = {};
  for (const tower of engine.towerManager?.towers ?? []) {
    const key = tower.variant ? `${tower.type}${tower.variant}` : tower.type;
    towerMix[key] = (towerMix[key] ?? 0) + 1;
    damageByType[tower.type] = (damageByType[tower.type] ?? 0) + tower.totalDamageDealt;
  }
  const result: BalanceRunResult = {
    bot: options.bot.name,
    mapIndex: options.mapIndex,
    profile: options.profile,
    difficultyTick: options.difficultyTick ?? 0,
    finalWave: engine.runState.currentWave,
    victory: engine.runState.state === GameState.VICTORY,
    simSeconds,
    wallMs: performance.now() - wallStartedAt,
    waves,
    towerMix,
    damageByType,
    baseDamageDealt: engine.baseDefense?.totalDamageDealt ?? 0,
  };
  engine.dispose();
  return result;
}

export { baseSelectionId };
