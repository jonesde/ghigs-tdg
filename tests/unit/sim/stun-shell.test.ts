/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { firingRange } from "../../helpers/firing-range.js";

const stunShell = 1;
const { splashStun } = getGameContent().towers.addonEffects.cannon![stunShell]!;

describe("Stun Shell", () => {
  it("stuns the hit enemy and the splash once each", () => {
    const { placeAt, fireAt } = firingRange("cannon", 1, [stunShell]);
    const struck = placeAt(60, 0);
    const beside = placeAt(75, 0);
    const farAway = placeAt(-60, 0);
    const stuns = [struck, beside, farAway].map((enemy) => vi.spyOn(enemy, "applyStun"));
    fireAt(struck, 1);
    expect(stuns.map((stun) => stun.mock.calls)).toEqual([[[splashStun]], [[splashStun]], []]);
  });

  it("stuns an enemy that stands alone", () => {
    const { placeAt, fireAt } = firingRange("cannon", 1, [stunShell]);
    const alone = placeAt(60, 0);
    fireAt(alone, 1);
    expect(alone.stunTimer).toBe(splashStun);
  });

  it("is what stuns: a cannon without it does not", () => {
    const { placeAt, fireAt } = firingRange("cannon", 1, []);
    const struck = placeAt(60, 0);
    fireAt(struck, 1);
    expect(struck.hp).toBeLessThan(struck.maxHp);
    expect(struck.stunTimer).toBe(0);
  });
});
