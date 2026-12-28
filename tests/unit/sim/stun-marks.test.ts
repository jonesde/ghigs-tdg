/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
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

  it("stay off for enemies the shell killed or whose stun cap is used up", () => {
    const range = firingRange("cannon", 1, [1]);
    const killed = range.placeAt(60, 0);
    killed.hp = 1;
    const immune = range.placeAt(75, 0);
    immune.applyStun(10);
    immune.stunTimer = 0;
    range.fireAt(killed, 1);
    expect(killed.hp).toBeLessThanOrEqual(0);
    expect(markedIds(range)).toEqual([]);
  });

  it("stay off for sniper stuns", () => {
    const range = firingRange("sniper", 1, []);
    const struck = range.placeAt(60, 0);
    range.fireAt(struck, 1);
    expect(struck.stunTimer).toBeGreaterThan(0);
    expect(markedIds(range)).toEqual([]);
  });
});
