// @ts-nocheck
import { getGameContent } from "@/content/gameContent.js";
import type { TowerId } from "@/content/towerIds.js";
import { damageAfterArmor } from "@/sim/enemies/damage.js";
import { computeEnemyWaveStats } from "@/sim/enemies/enemyWaveStats.js";
import type { GameEngine } from "@/sim/GameEngine.js";
import type { Tower } from "@/sim/towers/Tower.js";
import { applyUpgradeCostReduction, buildCost } from "@/sim/towers/towerEconomy.js";
import { rampedEnemyLevel } from "@/sim/waves/waveComposition.js";
import { type BalanceBot, type BotContext, baseSelectionId } from "./balanceRunner";

// A stand-in for a competent player: every decision buys the single option with the
// most expected damage per gold, where expected damage is paper DPS times the number
// of corridor tiles the shooter covers (a proxy for time an enemy spends in range).
// When the best option is not affordable yet, it saves instead of buying a worse one.

export interface GreedyConfig {
  name: string;
  towerTypes: TowerId[];
  variants: Partial<Record<TowerId, "A" | "B">>;
  allowBase: boolean;
  // Diminishing value per extra tower of one type keeps the mix from collapsing onto
  // whichever type has the best single-tower ratio when the player has several types.
  sameTypePenalty?: number;
  // An affordable option is bought when its value is at least this fraction of the best.
  saveThreshold?: number;
  // Base level the bot tops up to before anything else, the way a player shores up
  // the last line before boss waves. Omitted means no floor.
  baseLevelFloor?(wave: number): number;
}

interface Option {
  value: number;
  cost: number;
  apply(context: BotContext): void;
}

// Ground corridor plus a ring around the base: flyers cut straight to the base, so the
// base approach is the one place every enemy passes, the way a player reads the board.
const baseApproachTiles = 3;

function corridorTiles(engine: GameEngine): { x: number; y: number }[] {
  const grid = engine.grid!;
  const base = grid.getBase();
  const tiles: { x: number; y: number }[] = [];
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      const nearBase = Math.hypot(tileX - base.x, tileY - base.y) <= baseApproachTiles;
      if (grid.isPath(tileX, tileY) || grid.isSpawn(tileX, tileY) || nearBase) tiles.push({ x: tileX, y: tileY });
    }
  }
  return tiles;
}

function coverageAt(corridor: { x: number; y: number }[], tileX: number, tileY: number, rangeTiles: number): number {
  const rangeSquared = rangeTiles * rangeTiles;
  let coverage = 0;
  for (const tile of corridor) {
    const deltaX = tile.x - tileX;
    const deltaY = tile.y - tileY;
    if (deltaX * deltaX + deltaY * deltaY <= rangeSquared) coverage++;
  }
  return coverage;
}

function multiTargetFactor(stats: { chain?: number; splash?: number }): number {
  return (1 + 0.6 * (stats.chain ?? 0)) * (1 + 1.5 * (stats.splash ?? 0));
}

// Half the value is damage into the open crowd and half is damage into the hardest
// armored target the run will meet soon (the next boss), because bosses are what end
// runs and armor is what makes small hits useless against them.
let referenceArmor = 0;

function towerValue(stats: {
  damage: number;
  fireRate: number;
  chain?: number;
  splash?: number;
  armorPierce?: number;
}): number {
  const minFraction = getGameContent().enemies.armorMinDamageFraction;
  const armoredHit = damageAfterArmor(stats.damage, referenceArmor, stats.armorPierce ?? 0, minFraction);
  const crowd = stats.damage * stats.fireRate * multiTargetFactor(stats);
  return 0.5 * crowd + 0.5 * armoredHit * stats.fireRate;
}

function updateReferenceArmor(engine: GameEngine): void {
  const wave = Math.max(1, engine.runState.currentWave + 1);
  const mapLevel = engine.runState.map?.level ?? 1;
  const level = rampedEnemyLevel(wave, mapLevel);
  const boss = getGameContent().enemies.types.boss!;
  referenceArmor = computeEnemyWaveStats(boss, level, wave, engine.persistState.difficulty.multiplierTick).armor;
}

function statsAtNextLevel(tower: Tower, variant: "A" | "B" | null): ReturnType<Tower["_computeStats"]> {
  const savedLevel = tower.level;
  const savedVariant = tower.variant;
  tower.level = savedLevel + 1;
  if (variant) tower.variant = variant;
  tower.clearStatsCache();
  const stats = tower._computeStats();
  tower.level = savedLevel;
  tower.variant = savedVariant;
  tower.clearStatsCache();
  return stats;
}

function clickTile(context: BotContext, tileX: number, tileY: number, category?: "build"): void {
  const world = context.engine.grid!.tileToWorld(tileX, tileY);
  context.issue({ type: "input:click", worldX: world.x, worldY: world.y }, category);
}

function pickBestCard(engine: GameEngine): number {
  const offer = engine.runState.bonusPicker?.offer;
  const cards: string[] = offer ? [...offer] : [];
  const preference = ["typed", "sharpened", "quickHands", "largePurse", "bounty", "smallPurse"];
  for (const preferred of preference) {
    const index = cards.findIndex((id) => String(id).toLowerCase().includes(preferred.toLowerCase()));
    if (index >= 0) return index;
  }
  return 0;
}

function claimSites(context: BotContext): void {
  const engine = context.engine;
  const claimable = [
    ...engine.sites.supplyDrops.map((site) => ({ tileX: site.tileX, tileY: site.tileY })),
    ...engine.sites.mapCaches.filter((site) => site.hp <= 0).map((site) => ({ tileX: site.tileX, tileY: site.tileY })),
  ];
  for (const site of claimable) {
    clickTile(context, site.tileX, site.tileY);
    if (!engine.runState.bonusPicker) continue;
    context.issue({ type: "action:pickBonus", index: pickBestCard(engine) });
    if (engine.runState.bonusPicker) context.issue({ type: "action:dismissBonus" });
  }
}

export function createGreedyBot(config: GreedyConfig): BalanceBot {
  let corridor: { x: number; y: number }[] | null = null;
  const penalty = config.sameTypePenalty ?? 0.97;
  const saveThreshold = config.saveThreshold ?? 0;

  const collectOptions = (engine: GameEngine): Option[] => {
    const options: Option[] = [];
    const grid = engine.grid!;
    corridor ??= corridorTiles(engine);
    const towers = engine.towerManager?.towers ?? [];
    const countByType = new Map<string, number>();
    for (const tower of towers) countByType.set(tower.type, (countByType.get(tower.type) ?? 0) + 1);

    for (const towerType of config.towerTypes) {
      const base = getGameContent().towers.base[towerType];
      const cost = buildCost(towerType, engine.persistState.generalAddons.sellActive, engine.buildSurcharge());
      let bestTile: { tileX: number; tileY: number; coverage: number } | null = null;
      for (let tileY = 0; tileY < grid.height; tileY++) {
        for (let tileX = 0; tileX < grid.width; tileX++) {
          if (!grid.isTerrain(tileX, tileY) || !grid.canBuild(tileX, tileY)) continue;
          const coverage = coverageAt(corridor, tileX, tileY, base.range);
          if (!bestTile || coverage > bestTile.coverage) bestTile = { tileX, tileY, coverage };
        }
      }
      if (!bestTile || bestTile.coverage === 0) continue;
      const sameType = countByType.get(towerType) ?? 0;
      const value = (towerValue({ ...base, chain: base.chain ?? 0 }) * bestTile.coverage * penalty ** sameType) / cost;
      const tile = bestTile;
      options.push({
        value,
        cost,
        apply(context) {
          context.issue({ type: "action:selectBuildType", towerType });
          clickTile(context, tile.tileX, tile.tileY, "build");
          context.issue({ type: "action:cancelBuildMode" });
        },
      });
    }

    for (const tower of towers) {
      if (tower.isGhost) continue;
      const check = tower.canUpgrade(engine.persistState);
      let variant: "A" | "B" | null = null;
      let cost = 0;
      if (check.needVariant) {
        variant = config.variants[tower.type as TowerId] ?? "A";
        const unlocks = engine.persistState.unlocked[tower.type];
        if (!(variant === "A" ? unlocks?.variantA[0] : unlocks?.variantB[0])) continue;
        cost = applyUpgradeCostReduction(tower.upgradeCost(5), engine.persistState.generalAddons.upgradeCostReduction);
      } else if (check.ok) {
        cost = engine.getUpgradeCost(tower);
      } else {
        continue;
      }
      const current = tower.stats;
      const next = statsAtNextLevel(tower, variant);
      const gain =
        towerValue(next) * coverageAt(corridor, tower.tileX, tower.tileY, next.range) -
        towerValue(current) * coverageAt(corridor, tower.tileX, tower.tileY, current.range);
      const towerId = String(tower.id);
      const chosenVariant = variant;
      options.push({
        value: gain / cost,
        cost,
        apply(context) {
          context.issue({ type: "action:selectTower", towerId });
          if (chosenVariant) context.issue({ type: "action:specialize", variant: chosenVariant }, "upgrade");
          else context.issue({ type: "action:upgradeSelected" }, "upgrade");
        },
      });
    }

    if (config.allowBase) {
      const snapshot = engine.baseDefenseSnapshot();
      if (snapshot?.canUpgrade) {
        const defense = engine.baseDefense!;
        const baseTile = grid.getBase();
        const gunValue = (gun: { range: number; damage: number; fireRate: number } | null, count: number): number =>
          gun ? gun.damage * gun.fireRate * count * coverageAt(corridor!, baseTile.x, baseTile.y, gun.range) : 0;
        const currentValue =
          gunValue(defense.shortGun(), defense.shortSentries.length) +
          gunValue(defense.longGun(), defense.longSentries.length);
        const content = getGameContent().towers.baseDefense;
        const nextLevel = snapshot.nextLevel;
        const nextShort = content.shortRange[nextLevel - 1] ?? null;
        const nextLong = nextLevel >= 4 ? (content.longRange[nextLevel - 4] ?? null) : null;
        const levelSevenMult = nextLevel >= 7 ? content.levelSevenDamageMultiplier : 1;
        const scale = (gun) => (gun ? { ...gun, damage: gun.damage * levelSevenMult } : null);
        const nextValue = gunValue(scale(nextShort), 4) + gunValue(scale(nextLong), 4);
        options.push({
          value: (nextValue - currentValue) / snapshot.upgradeCost,
          cost: snapshot.upgradeCost,
          apply(context) {
            context.issue({ type: "action:selectTower", towerId: baseSelectionId });
            context.issue({ type: "action:upgradeSelected" }, "base");
          },
        });
      }
    }
    return options;
  };

  return {
    name: config.name,
    decide(context) {
      const engine = context.engine;
      if (!engine.grid) return;
      claimSites(context);
      if (engine.runState.bonusPicker || engine.progressivePlacementHold) return;
      updateReferenceArmor(engine);
      const floor = config.allowBase ? (config.baseLevelFloor?.(engine.runState.currentWave + 1) ?? 0) : 0;
      for (let topUp = 0; topUp < 3 && (engine.baseDefense?.level ?? 99) < floor; topUp++) {
        const snapshot = engine.baseDefenseSnapshot();
        if (!snapshot?.canUpgrade || engine.runState.gold < snapshot.upgradeCost) break;
        context.issue({ type: "action:selectTower", towerId: baseSelectionId });
        context.issue({ type: "action:upgradeSelected" }, "base");
      }
      for (let actionIndex = 0; actionIndex < 24; actionIndex++) {
        const options = collectOptions(engine).filter((option) => option.value > 0);
        if (options.length === 0) break;
        options.sort((left, right) => right.value - left.value);
        // Saving for the best option only pays when it is much better than what is
        // affordable now; otherwise waves outpace the savings.
        const gold = engine.runState.gold;
        const bestValue = options[0]!.value;
        const best = options.find((option) => option.cost <= gold && option.value >= saveThreshold * bestValue);
        if (!best) break;
        const goldBefore = engine.runState.gold;
        best.apply(context);
        if (engine.runState.gold >= goldBefore) break;
      }
      context.issue({ type: "action:selectTower", towerId: null });
    },
  };
}

export const combatTowers: TowerId[] = ["basic", "ice", "cannon", "sniper", "lightning", "railgun"];
export const defaultVariants: Partial<Record<TowerId, "A" | "B">> = {
  basic: "B",
  ice: "B",
  cannon: "B",
  sniper: "A",
  lightning: "A",
  railgun: "B",
};

export function greedyBots(variants = defaultVariants): BalanceBot[] {
  return [
    createGreedyBot({
      name: "greedy",
      towerTypes: combatTowers,
      variants,
      allowBase: true,
      baseLevelFloor: (wave) => 1 + Math.floor(wave / 12),
    }),
    createGreedyBot({ name: "greedyPureValue", towerTypes: combatTowers, variants, allowBase: true }),
    createGreedyBot({ name: "greedyNoBase", towerTypes: combatTowers, variants, allowBase: false }),
    ...combatTowers.map((towerType) =>
      createGreedyBot({
        name: `only-${towerType}`,
        towerTypes: [towerType],
        variants,
        allowBase: false,
        sameTypePenalty: 1,
      }),
    ),
  ];
}
