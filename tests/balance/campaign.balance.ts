// @ts-nocheck
import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import type { TowerId } from "@/content/towerIds.js";
import { createDefaultPersistState, type PersistState } from "@/sim/PersistState.js";
import { tryUnlock, tryUnlockBase, tryUnlockGeneral, unlockCost } from "@/sim/towers/SkillTree.js";
import { runBalance } from "./balanceRunner";
import { combatTowers, createGreedyBot, defaultVariants } from "./greedyBot";

// Plays the first region the way a new player meets it: map 1 with nothing unlocked,
// every map once in order (a run short of the first milestone wave is replayed, since
// that milestone is what unlocks the next map), and the gems from each run spent
// before the next one. The question it answers: what wave does the greedy bot reach
// on each map with the unlocks a single play-through can afford?

const unlockWave = 15;
const maxAttemptsPerMap = 4;
// First tiers a player picks up along the way when they are the cheapest thing left.
const generalAddonPicks = ["startingGold", "extraHealth", "upgradeCostReduction", "terrainHeightBonus"];

interface Purchase {
  label: string;
  cost: number;
  rank: number;
  buy(persist: PersistState): boolean;
}

function variantFor(towerType: TowerId, variants: Partial<Record<TowerId, "A" | "B">>): "A" | "B" {
  return variants[towerType] ?? "A";
}

// Cheapest next unlock among the tower types that did the most damage so far, plus
// the base ladder. A player spreads gems over the two or three towers they build.
function nextPurchases(
  persist: PersistState,
  focusTypes: TowerId[],
  variants: Partial<Record<TowerId, "A" | "B">>,
): Purchase[] {
  const purchases: Purchase[] = [];
  focusTypes.forEach((towerType, rank) => {
    const unlocks = persist.unlocked[towerType];
    const levelIndex = unlocks.levels.findIndex((unlocked, index) => index >= 2 && !unlocked);
    if (levelIndex >= 0) {
      purchases.push({
        label: `${towerType} L${levelIndex + 1}`,
        cost: unlockCost("level", levelIndex),
        rank,
        buy: (save) => tryUnlock(save, towerType, "level", levelIndex).ok,
      });
      return;
    }
    const variant = variantFor(towerType, variants);
    const tier = variant === "A" ? "variantA" : "variantB";
    const tierIndex = unlocks[tier].findIndex((unlocked) => !unlocked);
    if (tierIndex < 0) return;
    purchases.push({
      label: `${towerType}${variant} L${tierIndex + 5}`,
      cost: unlockCost(tier, tierIndex),
      rank,
      buy: (save) => tryUnlock(save, towerType, tier, tierIndex).ok,
    });
  });
  for (const key of generalAddonPicks) {
    if (persist.generalAddons[key] !== null) continue;
    purchases.push({
      label: `${key} I`,
      cost: getGameContent().economy.generalAddonGemCosts[key][0],
      rank: focusTypes.length + 1,
      buy: (save) => tryUnlockGeneral(save, key, 0).ok,
    });
  }
  const baseIndex = persist.baseUnlocks.levels.findIndex((unlocked) => !unlocked);
  if (baseIndex >= 0) {
    purchases.push({
      label: `base L${baseIndex + 1}`,
      cost: unlockCost("level", baseIndex),
      rank: focusTypes.length,
      buy: (save) => tryUnlockBase(save, baseIndex).ok,
    });
  }
  return purchases;
}

function spendGems(
  persist: PersistState,
  focusTypes: TowerId[],
  variants: Partial<Record<TowerId, "A" | "B">>,
): string[] {
  const bought: string[] = [];
  for (;;) {
    const affordable = nextPurchases(persist, focusTypes, variants)
      .filter((purchase) => purchase.cost <= persist.gems)
      .sort((left, right) => left.cost - right.cost || left.rank - right.rank);
    const purchase = affordable[0];
    if (!purchase?.buy(persist)) break;
    bought.push(purchase.label);
  }
  return bought;
}

it("plays the first region as a campaign", () => {
  const variantOverride = process.env.BALANCE_VARIANTS ?? "";
  const variants = { ...defaultVariants };
  for (const entry of variantOverride.split(",").filter(Boolean)) {
    const [towerType, variant] = entry.split(":");
    variants[towerType] = variant;
  }
  const focusCount = Number(process.env.BALANCE_FOCUS ?? 3);
  // BALANCE_CAMPAIGN_TOWERS=sniper,basic plays a player who leans on those types.
  const towerTypes = (process.env.BALANCE_CAMPAIGN_TOWERS ?? combatTowers.join(",")).split(",") as TowerId[];
  const lastMap = Number(process.env.BALANCE_LAST_MAP ?? 11);
  const firstMap = Number(process.env.BALANCE_FIRST_MAP ?? 0);
  const summaryName = process.env.BALANCE_SUMMARY ?? "campaign.txt";
  const outputDir = resolve(__dirname, "../../tmp/balance");
  mkdirSync(outputDir, { recursive: true });

  const persist = createDefaultPersistState();
  const damageTotals = new Map<string, number>();
  const rows: string[] = [];
  let gemsEarnedTotal = 0;
  for (let mapIndex = firstMap; mapIndex <= lastMap; mapIndex++) {
    for (let attempt = 1; attempt <= maxAttemptsPerMap; attempt++) {
      const bot = createGreedyBot({
        name: "greedy",
        towerTypes,
        variants,
        allowBase: true,
        baseLevelFloor: (wave) => 1 + Math.floor(wave / 12),
      });
      const gemsBefore = persist.gems;
      const result = runBalance({ bot, mapIndex, profile: "fresh", persist });
      const gemsEarned = persist.gems - gemsBefore;
      gemsEarnedTotal += gemsEarned;
      for (const [towerType, damage] of Object.entries(result.damageByType)) {
        damageTotals.set(towerType, (damageTotals.get(towerType) ?? 0) + damage);
      }
      const focusTypes = [...damageTotals.entries()]
        .sort((left, right) => right[1] - left[1])
        .slice(0, focusCount)
        .map(([towerType]) => towerType as TowerId);
      const bought = spendGems(persist, focusTypes, variants);
      const mix = Object.entries(result.towerMix)
        .map(([type, count]) => `${type}:${count}`)
        .join(" ");
      const row = [
        `map ${String(mapIndex + 1).padStart(2)}`,
        `try ${attempt}`,
        `wave ${String(result.finalWave).padStart(3)}${result.victory ? " WIN" : "    "}`,
        `gems +${String(gemsEarned).padStart(4)} (total ${gemsEarnedTotal})`,
        `${(result.wallMs / 1000).toFixed(1)}s`,
        mix,
        bought.length ? `| bought ${bought.join(", ")}` : "",
      ].join("  ");
      rows.push(row);
      console.log(row);
      if (result.finalWave >= unlockWave) break;
    }
  }
  writeFileSync(resolve(outputDir, summaryName), `${rows.join("\n")}\n`);
});
