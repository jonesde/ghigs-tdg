// @ts-nocheck
import { getGameContent } from "@/content/gameContent.js";
import type { TowerId } from "@/content/towerIds.js";
import type { GameEngine } from "@/sim/GameEngine.js";
import { applyUpgradeCostReduction, buildCost as towerBuildCost } from "@/sim/towers/towerEconomy.js";
import { type BalanceBot, type BotContext, baseSelectionId, type SpendCategory } from "./balanceRunner";

export interface StrategyConfig {
  name: string;
  towerCycle: TowerId[];
  variants: Partial<Record<TowerId, "A" | "B">>;
  // Upgrade the base while its share of all gold spent stays under this fraction.
  baseShare: number;
  towerTarget(wave: number): number;
  pickCard?(engine: GameEngine): number;
}

interface TileScore {
  tileX: number;
  tileY: number;
  coverage: number;
  baseDistance: number;
}

function scoreTerrainTiles(engine: GameEngine, rangeTiles: number): TileScore[] {
  const grid = engine.grid!;
  const base = grid.getBase();
  const pathTiles: { x: number; y: number }[] = [];
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (grid.isPath(tileX, tileY) || grid.isSpawn(tileX, tileY)) pathTiles.push({ x: tileX, y: tileY });
    }
  }
  const rangeSquared = rangeTiles * rangeTiles;
  const scores: TileScore[] = [];
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (!grid.isTerrain(tileX, tileY) || !grid.canBuild(tileX, tileY)) continue;
      let coverage = 0;
      for (const pathTile of pathTiles) {
        const deltaX = pathTile.x - tileX;
        const deltaY = pathTile.y - tileY;
        if (deltaX * deltaX + deltaY * deltaY <= rangeSquared) coverage++;
      }
      if (coverage === 0) continue;
      scores.push({ tileX, tileY, coverage, baseDistance: Math.hypot(base.x - tileX, base.y - tileY) });
    }
  }
  scores.sort((left, right) => right.coverage - left.coverage || left.baseDistance - right.baseDistance);
  return scores;
}

function clickTile(context: BotContext, tileX: number, tileY: number, spendCategory?: SpendCategory): boolean {
  const world = context.engine.grid!.tileToWorld(tileX, tileY);
  return context.issue({ type: "input:click", worldX: world.x, worldY: world.y }, spendCategory);
}

function claimSites(context: BotContext, config: StrategyConfig): void {
  const engine = context.engine;
  const claimable = [
    ...engine.sites.supplyDrops.map((site) => ({ tileX: site.tileX, tileY: site.tileY })),
    ...engine.sites.mapCaches.filter((site) => site.hp <= 0).map((site) => ({ tileX: site.tileX, tileY: site.tileY })),
  ];
  for (const site of claimable) {
    clickTile(context, site.tileX, site.tileY);
    if (!engine.runState.bonusPicker) continue;
    const index = config.pickCard ? config.pickCard(engine) : 0;
    context.issue({ type: "action:pickBonus", index }, "other");
    if (engine.runState.bonusPicker) context.issue({ type: "action:dismissBonus" });
  }
}

function baseUpgradeCost(engine: GameEngine): number | null {
  const snapshot = engine.baseDefenseSnapshot();
  if (!snapshot?.canUpgrade) return null;
  return snapshot.upgradeCost;
}

function cheapestTowerUpgrade(
  engine: GameEngine,
  config: StrategyConfig,
): { towerId: string; cost: number; variant?: "A" | "B" } | null {
  let best: { towerId: string; cost: number; variant?: "A" | "B" } | null = null;
  for (const tower of engine.towerManager?.towers ?? []) {
    if (tower.isGhost) continue;
    const check = tower.canUpgrade(engine.persistState);
    let candidate: { towerId: string; cost: number; variant?: "A" | "B" } | null = null;
    if (check.needVariant) {
      const variant = config.variants[tower.type as TowerId] ?? "A";
      const unlocks = engine.persistState.unlocked[tower.type];
      const variantUnlocked = variant === "A" ? unlocks?.variantA[0] : unlocks?.variantB[0];
      if (!variantUnlocked) continue;
      const cost = applyUpgradeCostReduction(
        tower.upgradeCost(5),
        engine.persistState.generalAddons.upgradeCostReduction,
      );
      candidate = { towerId: String(tower.id), cost, variant };
    } else if (check.ok) {
      candidate = { towerId: String(tower.id), cost: engine.getUpgradeCost(tower) };
    }
    if (candidate && (!best || candidate.cost < best.cost)) best = candidate;
  }
  return best;
}

export function createStrategyBot(config: StrategyConfig): BalanceBot {
  const tileScoresByType = new Map<string, TileScore[]>();
  let cycleIndex = 0;
  let baseSpent = 0;
  let totalSpent = 0;

  const spend = (context: BotContext, amountBefore: number): void => {
    const spent = amountBefore - context.engine.runState.gold;
    if (spent > 0) totalSpent += spent;
  };

  return {
    name: config.name,
    decide(context) {
      const engine = context.engine;
      if (!engine.grid) return;
      claimSites(context, config);
      if (engine.runState.bonusPicker || engine.progressivePlacementHold) return;
      const wave = Math.max(1, engine.runState.currentWave);

      for (let actionIndex = 0; actionIndex < 24; actionIndex++) {
        const gold = engine.runState.gold;
        const baseCost = baseUpgradeCost(engine);
        if (
          baseCost !== null &&
          gold >= baseCost &&
          baseSpent + baseCost <= config.baseShare * (totalSpent + baseCost)
        ) {
          context.issue({ type: "action:selectTower", towerId: baseSelectionId });
          context.issue({ type: "action:upgradeSelected" }, "base");
          const spent = gold - engine.runState.gold;
          if (spent > 0) {
            baseSpent += spent;
            totalSpent += spent;
            continue;
          }
        }

        const towerCount = engine.towerManager?.towers.length ?? 0;
        const nextType = config.towerCycle[cycleIndex % config.towerCycle.length]!;
        const buildCost = towerBuildCost(
          nextType,
          engine.persistState.generalAddons.sellActive,
          engine.buildSurcharge(),
        );
        if (towerCount < config.towerTarget(wave) && gold >= buildCost) {
          let scores = tileScoresByType.get(nextType);
          if (!scores) {
            scores = scoreTerrainTiles(engine, getGameContent().towers.base[nextType].range);
            tileScoresByType.set(nextType, scores);
          }
          const site = scores.find((score) => engine.grid!.canBuild(score.tileX, score.tileY));
          if (site) {
            context.issue({ type: "action:selectBuildType", towerType: nextType });
            clickTile(context, site.tileX, site.tileY, "build");
            context.issue({ type: "action:cancelBuildMode" });
            spend(context, gold);
            if (engine.runState.gold < gold) {
              cycleIndex++;
              continue;
            }
          }
        }

        const upgrade = cheapestTowerUpgrade(engine, config);
        if (upgrade && gold >= upgrade.cost) {
          context.issue({ type: "action:selectTower", towerId: upgrade.towerId });
          if (upgrade.variant) context.issue({ type: "action:specialize", variant: upgrade.variant }, "upgrade");
          else context.issue({ type: "action:upgradeSelected" }, "upgrade");
          spend(context, gold);
          if (engine.runState.gold < gold) continue;
        }
        break;
      }
      context.issue({ type: "action:selectTower", towerId: null });
    },
  };
}

const allCombatTowers: TowerId[] = ["basic", "ice", "cannon", "sniper", "lightning", "railgun"];

export function standardBots(): BalanceBot[] {
  return [
    createStrategyBot({
      name: "baseRush",
      towerCycle: ["basic"],
      variants: { basic: "B" },
      baseShare: 0.85,
      towerTarget: (wave) => 2 + Math.floor(wave / 10),
    }),
    createStrategyBot({
      name: "sniperMarksman",
      towerCycle: ["sniper"],
      variants: { sniper: "A" },
      baseShare: 0.1,
      towerTarget: (wave) => 3 + Math.floor(wave / 4),
    }),
    createStrategyBot({
      name: "lightningOverload",
      towerCycle: ["lightning"],
      variants: { lightning: "A" },
      baseShare: 0.1,
      towerTarget: (wave) => 3 + Math.floor(wave / 4),
    }),
    createStrategyBot({
      name: "balanced",
      towerCycle: allCombatTowers,
      variants: { basic: "B", ice: "B", cannon: "B", sniper: "A", lightning: "A", railgun: "B" },
      baseShare: 0.15,
      towerTarget: (wave) => 4 + Math.floor(wave / 3),
    }),
  ];
}
