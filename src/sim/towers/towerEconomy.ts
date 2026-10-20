import { getGameContent } from "@/content/gameContent.js";

// Gold returned for a spent amount. sellActive is generalAddons.sellActive.
// The snapshot and the worker payout both call this.
export function cashOutAmount(paid: number, sellActive: string | null | undefined): number {
  if (sellActive === "refund") return paid;
  if (sellActive === "discount") return 0;
  return Math.round(paid * getGameContent().towers.tuning.sellValueRatio);
}

// Gold added to the next build given the towers already on the board. Exempt types
// (walls) neither pay it nor count toward it, so mazing is not taxed.
export function buildSurchargeFor(towerTypes: Iterable<string>): number {
  const escalation = getGameContent().economy.buildCostEscalation;
  let counted = 0;
  for (const towerType of towerTypes) if (!escalation.exemptTypes.includes(towerType)) counted++;
  return escalation.goldPerTower * counted;
}

// Gold charged to build one tower. The shop, the build preview, and the worker's
// charge all call this so the quoted price is the one deducted.
export function buildCost(towerType: string, sellActive: string | null | undefined, buildSurcharge: number): number {
  const meta = getGameContent().towers.meta[towerType];
  if (!meta) return Number.POSITIVE_INFINITY;
  const discount = sellActive === "discount" ? 1 - getGameContent().economy.sellDiscountPct : 1;
  const surcharge = getGameContent().economy.buildCostEscalation.exemptTypes.includes(towerType) ? 0 : buildSurcharge;
  return Math.floor((meta.cost + surcharge) * discount);
}

// Payable gold for a tower or base upgrade. Tier is generalAddons.upgradeCostReduction
// (null until Cheaper Upgrades is bought). The snapshot and the charge both call this
// so the button shows the amount the worker deducts.
export function applyUpgradeCostReduction(rawCost: number, tier: number | null | undefined): number {
  if (tier === null || tier === undefined) return rawCost;
  const reduction = getGameContent().economy.upgradeCostReductionPct[tier] || 0;
  return Math.floor(rawCost * (1 - reduction));
}
