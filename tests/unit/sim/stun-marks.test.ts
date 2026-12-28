/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { firingRange } from "../../helpers/firing-range.js";

const { iceBurstInterval } = getGameContent().towers.tuning;
const silent = { playSound() {} };

describe("stun marks", () => {
  function markedIds(range: ReturnType<typeof firingRange>): (number | undefined)[] {
    return range.projectileManager.getRenderVisualEffects().stuns.map((stun) => stun.targetId);
  }

  it("show on every enemy a Stun Shell stuns", () => {
    const range = firingRange("cannon", 1, [1]);
    const struck = range.placeAt(60, 0);
    const splashed = range.placeAt(75, 0);
    range.placeAt(-60, 0);
    range.fireAt(struck, 1);
    expect(markedIds(range)).toEqual([struck.id, splashed.id]);
  });

  it("show on every enemy an Ice Burst stuns", () => {
    const range = firingRange("ice", 1, [2]);
    const near = range.placeAt(40, 0);
    range.placeAt(200, 0);
    range.tower.update(iceBurstInterval, range.enemyManager, range.projectileManager, silent);
    expect(near.stunTimer).toBeGreaterThan(0);
    expect(markedIds(range)).toEqual([near.id]);
  });

  it("show on every enemy lightning stuns", () => {
    const range = firingRange("lightning", 1, []);
    const struck = range.placeAt(60, 0);
    const chained = range.placeAt(90, 0);
    range.fireAt(struck, 1);
    expect(markedIds(range)).toEqual([struck.id, chained.id]);
  });

  it("show on the enemy a Double Discharge stuns", () => {
    const range = firingRange("lightning", 1, [1]);
    range.tower.stats.doubleDischarge = 1;
    range.tower.stats.chain = 0;
    const struck = range.placeAt(60, 0);
    const second = range.placeAt(-60, 0);
    range.fireAt(struck, 1);
    expect(second.stunTimer).toBeGreaterThan(0);
    expect(markedIds(range)).toContain(second.id);
  });

  // At normal speed and at 8x.
  describe.each([1, 8].map(stepSecondsForTimeScale))("with a step of %f s", (stepSeconds) => {
    it.each([
      ["a shell", "cannon", [1]],
      ["lightning", "lightning", []],
    ])("stay off for enemies %s killed or whose stun cap is used up", (_label, towerType, addons) => {
      const range = firingRange(towerType, 1, addons);
      const killed = range.placeAt(60, 0);
      killed.hp = 1;
      const immune = range.placeAt(75, 0);
      immune.applyStun(10);
      while (immune.stunTimer > 0) immune.computeIntent(stepSeconds, null);
      immune.x = killed.x + 15;
      immune.y = killed.y;
      const hpBefore = immune.hp;
      range.fireAt(killed, 1);
      expect(killed.hp).toBeLessThanOrEqual(0);
      expect(immune.hp).toBeLessThan(hpBefore);
      expect(markedIds(range)).toEqual([]);
    });
  });

  it("stay off for sniper stuns", () => {
    const range = firingRange("sniper", 1, []);
    const struck = range.placeAt(60, 0);
    range.fireAt(struck, 1);
    expect(struck.stunTimer).toBeGreaterThan(0);
    expect(markedIds(range)).toEqual([]);
  });
});
